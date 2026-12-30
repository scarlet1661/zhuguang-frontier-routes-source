"""Make-up shifts at the finished depot. Called inside Quay's single transaction.

A town line that had no feed lost that shift. While the lost shift is still
recent, real feed can win it back: a load landed from the other port, or units
a pilot already keeps at this one. One lost shift is made up at most once, so a
port never produces more than a line that had not stopped.

Finished goods also need somewhere to go. Without any use for them all four
racks fill up and both freight routes stop for good. Even before the depot opens,
local workshops use surplus above three quarters of a rack. No pilot is paid for that.

No cash fund, no head count, no timer that refills a target. Output comes from
the ordinary recipe. Contracts, freight pay and receipts are never touched.
"""
import json
import sqlite3

import quay_stock as qs
from quay_works import RECIPES

LOADS = {"haven":12, "mine_surface":8}   # feed units one ship lands per trip
WINDOW = 24    # shifts before customers stop waiting for a lost one
HOLD = 10      # shifts a promised load keeps its place
BENCHES = 6    # one recipe in each cassette of the depot, per shift
YIELD = 3
OUTBOUND = {"haven":2, "mine_surface":1}   # what a running pair of lines makes beyond its own use
SHARE = {"haul":1, "stock":3}   # of 3 made. Hauled feed belongs to the town.
ACTIONS = ("relief_haul","relief_stock","relief_release")


class Relief:
    def __init__(self, quay):
        self.q,self.sql=quay,quay.sql
        for schema in (
            "relief_call(no INTEGER PRIMARY KEY AUTOINCREMENT,port TEXT NOT NULL,opened INTEGER NOT NULL,"
                "closed INTEGER,made INTEGER NOT NULL DEFAULT 0,faded INTEGER NOT NULL DEFAULT 0)",
            "relief_lot(no INTEGER PRIMARY KEY AUTOINCREMENT,call INTEGER NOT NULL REFERENCES relief_call(no),"
                "pilot TEXT NOT NULL,port TEXT NOT NULL,kind TEXT NOT NULL CHECK(kind IN ('haul','stock')),"
                "job TEXT,turn INTEGER NOT NULL,units INTEGER NOT NULL CHECK(units>0),"
                "landed INTEGER NOT NULL DEFAULT 0,used INTEGER NOT NULL DEFAULT 0,cost INTEGER,"
                "kept INTEGER NOT NULL DEFAULT 0,sold INTEGER NOT NULL DEFAULT 0,paid INTEGER NOT NULL DEFAULT 0,"
                "phase TEXT NOT NULL CHECK(phase IN ('due','late','in','done','missed')),"
                "CHECK(0<=used AND used<=landed AND landed<=units))",
            "relief_estimate(lot INTEGER PRIMARY KEY REFERENCES relief_lot(no),"
                "units INTEGER NOT NULL,free INTEGER NOT NULL,room INTEGER NOT NULL,"
                "keep INTEGER NOT NULL,sell INTEGER NOT NULL,CHECK(free>=0 AND room>=free AND keep>=0 AND sell>=0))",
            "relief_allocation(no INTEGER PRIMARY KEY AUTOINCREMENT,lot INTEGER NOT NULL REFERENCES relief_lot(no),"
                "piece INTEGER NOT NULL,turn INTEGER NOT NULL,free INTEGER NOT NULL,kept INTEGER NOT NULL,"
                "sold INTEGER NOT NULL,bid INTEGER NOT NULL,UNIQUE(lot,piece),"
                "CHECK(free>=0 AND kept>=0 AND sold>=0 AND kept<=free AND kept+sold IN (1,3) AND bid>0))",
            "relief_release(lot INTEGER PRIMARY KEY REFERENCES relief_lot(no),turn INTEGER NOT NULL)",
            "relief_shift(port TEXT NOT NULL,turn INTEGER NOT NULL,lot INTEGER REFERENCES relief_lot(no),"
                "PRIMARY KEY(port,turn))",
            "relief_line(port TEXT PRIMARY KEY,fed INTEGER NOT NULL,sent INTEGER NOT NULL DEFAULT 0)",
        ):
            self.sql("CREATE TABLE IF NOT EXISTS "+schema)
        self.sql("CREATE UNIQUE INDEX IF NOT EXISTS relief_one_call ON relief_call(port) WHERE closed IS NULL")
        self.sql("CREATE UNIQUE INDEX IF NOT EXISTS relief_one_job ON relief_lot(pilot,job) WHERE job IS NOT NULL")
        self.sql("CREATE INDEX IF NOT EXISTS relief_live ON relief_lot(port,phase,no)")
        self.sql("CREATE INDEX IF NOT EXISTS relief_by_call ON relief_lot(call,pilot,no)")
        self.sql("CREATE INDEX IF NOT EXISTS relief_by_owner ON relief_lot(pilot,no)")
        self.sql("CREATE INDEX IF NOT EXISTS relief_by_turn ON relief_allocation(turn,lot,kept)")

        for port in RECIPES:self.sql("INSERT OR IGNORE INTO relief_line(port,fed) VALUES(?,1)",(port,))
        # An old save can have unassigned losses still on the books after
        # someone released them during the last turn. Reopen at that turn,
        # without advancing the market or touching another captain's cargo.
        current=self.sql("SELECT turn FROM quay_clock WHERE singleton=1").fetchone()[0]
        stale=self.sql("SELECT DISTINCT port FROM relief_shift WHERE lot IS NULL AND turn<=?",
                       (current-WINDOW,)).fetchall()
        for (site,) in stale:self.expire(site,current)

    # -- production clock ---------------------------------------------------

    def ready(self):
        row=self.sql("SELECT opened FROM depot_project WHERE id=1").fetchone()
        return bool(row and row[0] is not None)

    def missed(self,port,turn):
        # After make-up work the town's own line must be fed once before new losses
        # count. Nobody can keep a port dry and be paid for it over and over.
        if self.ready() and self.sql("SELECT fed FROM relief_line WHERE port=?",(port,)).fetchone()[0]:
            self.sql("INSERT OR IGNORE INTO relief_shift VALUES(?,?,NULL)",(port,turn))

    def skip(self,last,target):
        """The clock jumps over shifts in which nothing can change. Same result as stepping them."""
        if not self.ready():return
        ports=[p for p, in self.sql("SELECT port FROM relief_shift WHERE turn=?",(last,))]
        near=min(target,last+WINDOW+HOLD+2)      # every promise and old loss has run out by then
        for turn in range(last+1,near+1):
            for port in ports:self.missed(port,turn)
            for port in RECIPES:self.settle(port,turn)
        rest=target-near
        if not rest:return
        for port in ports:
            count=self.sql("DELETE FROM relief_shift WHERE port=? AND lot IS NULL",(port,)).rowcount
            for turn in range(target-count+1,target+1):self.missed(port,turn)
            self.sql("UPDATE relief_call SET faded=faded+? WHERE port=? AND closed IS NULL",(rest,port))

    def shift(self,turn,dry,running):
        """dry: ports whose own line had too little feed. A full output rack does not count."""
        made=0
        for port in RECIPES:
            if port in dry:self.missed(port,turn)
            elif port in running:self.sql("UPDATE relief_line SET fed=1 WHERE port=? AND fed=0",(port,))
            made+=self.run(port,turn)+self.outbound(port)
            self.settle(port,turn)
        return made>0

    def consumption(self,port):
        total,=self.sql("SELECT sent FROM relief_line WHERE port=?",(port,)).fetchone()
        item=RECIPES[port][2]
        return dict(item=item,units=total,reserve=self.q.row(port,item)[2]*3//4)

    def outbound(self,port):
        # Existing public residents also need a market before there are
        # three builders. Workshops collect only actual public stock.
        # Do not touch escrow, inbound bookings, cargo or personal holdings.
        output=RECIPES[port][2]
        qty,_,cap,*_=self.q.row(port,output)
        count=min(OUTBOUND[port],qty-cap*3//4)
        if count<=0:return 0
        self.q.change(port,output,-count)
        self.sql("UPDATE relief_line SET sent=sent+? WHERE port=?",(count,port))
        return count

    def run(self,port,turn):
        feed,need,output=RECIPES[port]
        done=0
        while done<BENCHES:
            lot=self.sql("SELECT no,call,pilot,kind,units,landed,used,cost FROM relief_lot WHERE port=? "
                         "AND phase IN ('due','in') AND landed-used>=? ORDER BY no LIMIT 1",(port,need)).fetchone()
            qty,res,cap,_,_,bid=self.q.row(port,output)
            if not lot or cap-qty-res<YIELD:break   # a full rack waits for ships, the feed stays put
            no,call,pilot,kind,units,landed,used,cost=lot
            account=self.q._account(pilot,port)
            share=SHARE[kind]
            free=qs.snapshot(self.q.db,account,port,output)["pilot_hold_free"]-self.q.yard.reserved(account)
            keep=max(0,min(free,share))
            sell=share-keep      # an absent pilot never blocks the bench: ordinary sale at today's bid
            basis=self.basis(cost,units//need*share,used//need*share,share)
            if keep:
                self.sql("INSERT INTO pilot_holdings VALUES(?,?,?) ON CONFLICT(pilot,good) "
                         "DO UPDATE SET held=held+excluded.held",(account,output,keep))
                for price in basis[:keep]:self.q.costs.receive(account,output,1,price)
            if sell:
                self.sql("UPDATE quay_accounts SET balance=balance+? WHERE pilot=?",(sell*bid,account))
                part=basis[keep:]
                self.sql("INSERT INTO quay_sales(owner,kind,units,proceeds,cost,source) VALUES(?,?,?,?,?,-2)",
                         (account,output,sell,sell*bid,None if None in part else sum(part)))
            # Same transaction as payment, goods and shift consumption. Price can change
            # on the very next bench, including two posts in the same shift.
            self.sql("INSERT INTO relief_allocation(lot,piece,turn,free,kept,sold,bid) VALUES(?,?,?,?,?,?,?)",
                     (no,used//need+1,turn,free,keep,sell,bid))
            self.q.change(port,feed,0,-need)
            if keep<YIELD:self.q.change(port,output,YIELD-keep)
            self.sql("UPDATE quay_counters SET spent=spent+?,made=made+? WHERE port=?",(need,YIELD,port))
            self.sql("DELETE FROM relief_shift WHERE port=? AND turn=(SELECT min(turn) FROM relief_shift WHERE lot=?)",
                     (port,no))
            self.sql("UPDATE relief_call SET made=made+1 WHERE no=?",(call,))
            self.sql("UPDATE relief_line SET fed=0 WHERE port=?",(port,))
            self.sql("UPDATE relief_lot SET used=used+?,kept=kept+?,sold=sold+?,paid=paid+?,"
                     "phase=CASE WHEN used+?=units THEN 'done' ELSE phase END WHERE no=?",
                     (need,keep,sell,sell*bid,need,no))
            done+=1
        return done

    @staticmethod
    def basis(cost,pieces,before,count):
        """Split a known purchase cost over its output without losing a credit."""
        if cost is None:return [None]*count
        edge=[cost*(before+i)//pieces for i in range(count+1)]
        return [b-a or None for a,b in zip(edge,edge[1:])]

    def expire(self,port,turn):
        gone=self.sql("DELETE FROM relief_shift WHERE port=? AND lot IS NULL AND turn<=?",
                      (port,turn-WINDOW)).rowcount
        call=self.call(port)
        if call:self.sql("UPDATE relief_call SET faded=faded+? WHERE no=?",(gone,call))

    def settle(self,port,turn):
        """Late promises give up their place, stale losses are gone, then the call opens or closes."""
        _,need,_=RECIPES[port]
        for no,landed,used in self.sql("SELECT no,landed,used FROM relief_lot WHERE port=? AND phase='due' "
                                       "AND turn<?",(port,turn-HOLD)).fetchall():
            if not landed:
                self.sql("UPDATE relief_lot SET phase='late' WHERE no=?",(no,))
            else:
                self.sql("UPDATE relief_lot SET units=landed,phase=? WHERE no=?",
                         ("done" if used==landed else "in",no))
            self.sql("UPDATE relief_shift SET lot=NULL WHERE lot=? AND turn NOT IN "
                     "(SELECT turn FROM relief_shift WHERE lot=? ORDER BY turn LIMIT ?)",
                     (no,no,(landed-used)//need))
        self.expire(port,turn)
        call=self.call(port)
        total=self.sql("SELECT count(*) FROM relief_shift WHERE port=?",(port,)).fetchone()[0]
        big=total*need>LOADS[port]       # more than one ship can land in a trip
        if not call and big:
            self.sql("INSERT INTO relief_call(port,opened) VALUES(?,?)",(port,turn))
        elif call and not big and not self.sql(
                "SELECT 1 FROM relief_lot WHERE call=? AND phase IN ('due','in')",(call,)).fetchone():
            self.sql("UPDATE relief_call SET closed=? WHERE no=?",(turn,call))

    # -- pilots ---------------------------------------------------------------

    def call(self,port):
        row=self.sql("SELECT no FROM relief_call WHERE port=? AND closed IS NULL",(port,)).fetchone()
        return row[0] if row else None

    def short(self,port):
        if not self.call(port):return 0
        return RECIPES[port][1]*self.sql("SELECT count(*) FROM relief_shift WHERE port=? AND lot IS NULL",
                                         (port,)).fetchone()[0]

    def claim(self,no,port,units):
        count=units//RECIPES[port][1]
        if self.sql("UPDATE relief_shift SET lot=? WHERE port=? AND turn IN (SELECT turn FROM relief_shift "
                    "WHERE port=? AND lot IS NULL ORDER BY turn LIMIT ?)",(no,port,port,count)).rowcount!=count:
            raise sqlite3.IntegrityError("relief shifts")

    def open_load(self,pilot):
        """This pilot's own signed cargo, not yet on the rack, bound for a port that is short."""
        row=self.sql("SELECT job,target,good,units FROM quay_cargo WHERE pilot=? AND phase!='done' "
                     "AND posted=0 ORDER BY rowid DESC LIMIT 1",(pilot,)).fetchone()
        if not row or RECIPES[row[1]][0]!=row[2]:return None
        if self.sql("SELECT 1 FROM relief_lot WHERE pilot=? AND job=?",(pilot,row[0])).fetchone():return None
        if self.q.baton is not None and self.q.baton.holds(pilot,row[0]):return None
        units=min(row[3],self.short(row[1]))
        return dict(job=row[0],port=row[1],good=row[2],load=row[3],units=units,
                    batch=self.call(row[1])) if units else None

    def releasable(self,pilot,port):
        # The origin steward owns the loading ledger. A recent pose, silence
        # or a countdown on someone else's client cannot cancel this promise.
        row=self.sql("""SELECT l.no,l.call,l.job,l.units FROM relief_lot l
            JOIN quay_cargo c ON c.pilot=l.pilot AND c.job=l.job AND c.target=l.port
            JOIN relief_call r ON r.no=l.call AND r.port=l.port
            WHERE l.pilot=? AND c.origin=? AND c.phase='booked' AND c.posted=0
              AND c.receipt IS NULL AND r.closed IS NULL AND l.kind='haul'
              AND l.phase='due' AND l.landed=0 AND l.used=0""",(pilot,port)).fetchone()
        if not row or self.q.watch.active(pilot):return None
        return dict(zip(("lot","batch","job","units"),row))

    def release(self,pilot,port,req,turn):
        if (set(req)!={"port","kind","job","batch","units","lot"} or type(req["job"]) is not str or
                type(req["lot"]) is not int or req["lot"]<1):
            raise qs.InvalidInputError("relief")
        quote=self.releasable(pilot,port)
        if not quote or not all(req[k]==v for k,v in quote.items()):
            raise qs.ConflictError("no-relief-load")
        lot=quote["lot"]
        at,=self.sql("SELECT port FROM relief_lot WHERE no=?",(lot,)).fetchone()
        # Leave the lot in the bill index. The same pilot cannot immediately
        # grab the slot again with the old quote or receive two shares later.
        if self.sql("UPDATE relief_lot SET phase='missed' WHERE no=? AND phase='due'",(lot,)).rowcount!=1:
            raise sqlite3.IntegrityError("release lot")
        self.sql("INSERT INTO relief_release(lot,turn) VALUES(?,?)",(lot,turn))
        freed=self.sql("UPDATE relief_shift SET lot=NULL WHERE port=? AND lot=?",(at,lot)).rowcount
        if freed*RECIPES[at][1]!=quote["units"]:
            raise sqlite3.IntegrityError("release count")
        # Returning a protected loss does not reset when the line stopped.
        # Retire its aged rows before producing the acknowledgement or letting
        # another ship book. Keep the original receipt quantity for retries.
        self.expire(at,turn)
        return dict(returned=quote["units"],site=at,lot=lot,job=quote["job"])

    def estimate(self,pilot,port,kind,units):
        """Offer from this port's private hold. Looking ahead cannot open a remote account."""
        from joint_market import SLOT
        account=pilot+"@"+port
        row=self.sql("SELECT capacity FROM quay_accounts WHERE pilot=?",(account,)).fetchone()
        free=SLOT if not row else row[0]-qs._pilot_hold_used(self.q.db,account)-self.q.yard.reserved(account)
        if free<0:raise sqlite3.IntegrityError("negative room at mill")
        # Only contributing one's own stock releases personal space.
        room=free+(units if kind=="stock" else 0)
        count=units//RECIPES[port][1]*SHARE[kind]
        return dict(units=units,free=free,room=room,keep=min(count,room),sell=max(0,count-room))

    def remember(self,lot,plan):
        self.sql("INSERT INTO relief_estimate(lot,units,free,room,keep,sell) VALUES(?,?,?,?,?,?)",
                 (lot,plan["units"],plan["free"],plan["room"],plan["keep"],plan["sell"]))

    def statements(self,pilot):
        # Up to 8 recent lots, each with at most 8 postings. Preserve the whole
        # history on disk, never send another pilot's balance, feed or receipts.
        rows=self.sql("""
            SELECT l.no,l.port,l.kind,l.used,l.kept,l.sold,l.paid,l.phase,l.call,
                   e.units,e.free,e.room,e.keep,e.sell
            FROM relief_lot l LEFT JOIN relief_estimate e ON e.lot=l.no
            WHERE l.pilot=? AND l.used>0 ORDER BY l.no DESC LIMIT 8""",(pilot,)).fetchall()
        if not rows:return []
        bills={}
        for lot,site,kind,used,kept,sold,paid,phase,batch,*plan in rows:
            quantity=used//RECIPES[site][1]*SHARE[kind]
            if kept+sold!=quantity:raise sqlite3.IntegrityError("lot quantity")
            bill=dict(lot=lot,port=site,kind=kind,used=used,earned=quantity,kept=kept,sold=sold,
                      paid=paid,phase=phase,batch=batch,lines=[])
            if plan[0] is not None:bill["estimate"]=dict(zip(("units","free","room","keep","sell"),plan))
            bills[lot]=bill
        for lot,no,turn,free,kept,sold,bid in self.sql(
                "SELECT lot,no,turn,free,kept,sold,bid FROM relief_allocation "
                "WHERE lot IN ("+",".join("?"*len(bills))+") ORDER BY lot,no",tuple(bills)):
            row=dict(number=no,turn=turn,free=free,kept=kept,sold=sold)
            if sold:row.update(bid=bid,paid=bid*sold,reason="hold-full")
            bills[lot]["lines"].append(row)
        for bill in bills.values():
            lines=bill["lines"]
            delta=[bill[k]-sum(x.get(k,0) for x in lines) for k in ("kept","sold","paid")]
            if any(delta):
                if min(delta)<0 or "estimate" in bill:raise sqlite3.IntegrityError("lot receipt")
                # An older world stored totals only. Do not invent a price for it.
                bill["legacy"]=dict(zip(("kept","sold","paid"),delta))
        return list(bills.values())

    def change(self,pilot,port,req,turn):
        if not self.ready():raise qs.ForbiddenError("no-depot")
        batch=req.get("batch")
        n=req.get("units")
        if type(batch) is not int or batch<1 or type(n) is not int or n<1:raise qs.InvalidInputError("relief")
        if req["kind"]=="relief_release":return self.release(pilot,port,req,turn)
        if req["kind"]=="relief_haul":
            if set(req)!={"port","kind","job","batch","units"} or type(req["job"]) is not str:
                raise qs.InvalidInputError("relief")
            load=self.open_load(pilot)
            # Quoting fewer units also changes the payout. Never decide for the pilot.
            if not load or (load["job"],load["batch"],load["units"])!=(req["job"],batch,n):
                raise qs.ConflictError("no-relief-load")
            no=self.sql("INSERT INTO relief_lot(call,pilot,port,kind,job,turn,units,phase) VALUES(?,?,?,'haul',?,?,?,'due')",
                        (self.call(load["port"]),pilot,load["port"],load["job"],turn,load["units"])).lastrowid
            self.remember(no,self.estimate(pilot,load["port"],"haul",n))
            self.claim(no,load["port"],load["units"])
            return dict(job=load["job"],site=load["port"],lot=no,count=load["units"])
        feed,need,output=RECIPES[port]
        if set(req)!={"port","kind","units","batch"} or n>8 or n%need:
            raise qs.InvalidInputError("relief")
        if batch!=self.call(port) or n>self.short(port):raise qs.ConflictError("relief-full")
        account=self.q._account(pilot,port)
        desk=self.q._desk(account,port,feed)
        if desk["held"]-desk["listed"]<n:raise qs.InsufficientStockError("held")
        plan=self.estimate(pilot,port,"stock",n)
        self.q.change(port,feed,0,n)     # the hopper is rack space, not new storage
        if self.sql("UPDATE pilot_holdings SET held=held-? WHERE pilot=? AND good=? AND held>=?",
                    (n,account,feed,n)).rowcount!=1:raise sqlite3.IntegrityError("relief stock")
        cost=self.q.costs.take(account,feed,n)
        no=self.sql("INSERT INTO relief_lot(call,pilot,port,kind,turn,units,landed,cost,phase) "
                    "VALUES(?,?,?,'stock',?,?,?,?,'in')",(self.call(port),pilot,port,turn,n,n,cost)).lastrowid
        self.remember(no,plan)
        self.claim(no,port,n)
        result=dict(site=port,lot=no,count=n)
        if cost is not None:result["cost"]=cost
        return result

    def late_room(self,site,call,units):
        # A lapsed promise can still help its original mill run. It never
        # silently signs this bill up for a later call at the same destination.
        return min(units,self.short(site)) if self.call(site)==call else 0

    def receive(self,pilot,receipt,posted,upto):
        """Units of this landing that stay reserved for the benches instead of the town rack."""
        row=self.sql("SELECT l.no,l.port,l.units,l.phase,l.call FROM relief_lot l JOIN quay_cargo c "
                     "ON c.pilot=l.pilot AND c.job=l.job WHERE c.pilot=? AND c.receipt=? "
                     "AND l.phase IN ('due','late')",(pilot,receipt)).fetchone()
        if not row:return 0
        no,port,units,phase,call=row
        if phase=="late":
            units=self.late_room(port,call,units)
            if not units:
                self.sql("UPDATE relief_lot SET phase='missed' WHERE no=?",(no,))
                return 0
            turn=self.sql("SELECT turn FROM quay_clock").fetchone()[0]
            self.sql("UPDATE relief_lot SET phase='due',units=?,turn=? WHERE no=?",(units,turn,no))
            self.claim(no,port,units)
        kept=min(upto,units)-min(posted,units)
        self.sql("UPDATE relief_lot SET landed=landed+?,phase=CASE WHEN landed+?=units THEN 'in' ELSE 'due' END "
                 "WHERE no=?",(kept,kept,no))
        return kept

    # -- what a pilot may see ---------------------------------------------------

    def share(self,pilot,no,port,turn):
        # Several batches may be in the same hopper at once. A lapsed promise
        # doesn't occupy a slot and can't erase the receipt for an earlier one.
        row=self.sql("SELECT sum(units),sum(landed),sum(used),sum(kept),sum(sold),sum(paid),"
                     "min(CASE WHEN phase='due' THEN turn END) FROM relief_lot "
                     "WHERE call=? AND pilot=? AND phase IN ('in','due','done')",(no,pilot)).fetchone()
        if row[0] is None:return None
        item=dict(zip(("units","landed","used","kept","sold","paid"),row))
        item.update(call=no,port=port,phase="in" if row[1]>row[2] else "done")
        if row[6] is not None:
            item.update(phase="due",left=max(0,row[6]+HOLD+1-turn))
        return item

    def journeys(self,no,viewer):
        # A promise holds space. Only a matching loaded ship that has actually
        # left the pad is in transit. Never send a pilot's pose or job to peers.
        totals=dict(awaiting=0,flying=0,receiving=0)
        own=None
        for pilot,remaining,job,phase,target,pose in self.sql("""
            SELECT l.pilot,l.units-l.landed,l.job,c.phase,c.target,p.pose
            FROM relief_lot l JOIN quay_cargo c ON c.pilot=l.pilot AND c.job=l.job
            LEFT JOIN pilots p ON p.id=l.pilot
            WHERE l.call=? AND l.phase='due'""",(no,)):
            dispatch="booked"
            if phase=="paid":
                dispatch="receiving"
            elif phase=="aboard":
                sample=(json.loads(pose) if pose else None) or {}
                if job==f"BR-{sample.get('serial',0):03d}":
                    dock=sample["flight"]["dock"]
                    dispatch="flying" if not dock else "receiving" if dock==target else "apron"
                else:
                    dispatch="apron"
            totals[dispatch if dispatch in ("flying","receiving") else "awaiting"]+=remaining
            if pilot==viewer:own=dispatch
        return totals,own

    def press(self, turn):
        """This shift's settled make-up runs. No lot, order or identity on the apron."""
        runs, kept = self.sql(
            "SELECT count(*),coalesce(sum(a.kept),0) FROM relief_allocation a "
            "JOIN relief_lot l ON l.no=a.lot WHERE a.turn=? AND l.port='haven'",
            (turn,)).fetchone()
        if not 0 <= runs <= BENCHES or not 0 <= kept <= YIELD*runs:
            raise sqlite3.IntegrityError("invalid press production")
        # Do not infer production from a stock change. A sale, pickup, reservation
        # or local consumption may happen in the very same shift.
        stock, inbound, capacity, *_ = self.q.row("haven", RECIPES["haven"][2])
        return dict(fed=runs*RECIPES["haven"][1], made=runs*YIELD, kept=kept,
                    full=capacity-stock-inbound < YIELD)

    def racks(self,site):
        # Physical counters that a pilot on approach may see. Locked space
        # travels with the order. It never puts a crate on the rack.
        feed,_,output=RECIPES[site]
        due,ready=self.sql("SELECT coalesce(sum(CASE WHEN phase='due' THEN units-landed END),0),"
                           "coalesce(sum(landed-used),0) FROM relief_lot WHERE port=? AND phase IN ('due','in')",
                           (site,)).fetchone()
        qty,res,cap,*_=self.q.row(site,output)
        return dict(port=site,good=feed,ready=ready,due=due,short=self.short(site),
                    blocked=cap-qty-res<YIELD)

    def _haul(self,pilot):
        return self.sql("""SELECT l.no,l.call,c.job,c.units,c.origin,c.target,c.phase,c.posted,
                l.phase,l.units,l.turn,EXISTS(SELECT 1 FROM relief_release x WHERE x.lot=l.no)
            FROM relief_lot l JOIN quay_cargo c ON c.pilot=l.pilot AND c.job=l.job
            WHERE l.pilot=? AND l.kind='haul' AND c.target=l.port
            ORDER BY l.no DESC LIMIT 1""",(pilot,)).fetchone()

    def due_clock(self,pilot):
        """Read only this pilot's unfilled berth on a shift. Never tick or rebook on login."""
        from joint_market import STEP
        bill=self._haul(pilot)
        if not bill:return {}
        _,_,job,_,_,port,phase,posted,status,units,start,given=bill
        if given or status not in ("due","late") or posted>=units or phase=="done":return {}
        epoch,turn=self.sql("SELECT epoch,turn FROM quay_clock WHERE singleton=1").fetchone()
        end=epoch+(start+HOLD+1)*STEP
        left=end-max(int(self.q.clock()),epoch+turn*STEP)
        return dict(job=job,port=port,seconds=max(0,left) if status=="due" else 0)

    def board(self,pilot,port,turn):
        if not self.ready():return {}
        calls=[]
        own_dispatch={}
        for no,site,made in self.sql("SELECT no,port,made FROM relief_call WHERE closed IS NULL ORDER BY no").fetchall():
            source="mine_surface" if site=="haven" else "haven"
            entry=self.racks(site)
            first=self.sql("SELECT min(turn) FROM relief_shift WHERE port=? AND lot IS NULL",(site,)).fetchone()[0]
            crew,to_pilots=self.sql("SELECT count(DISTINCT pilot),coalesce(sum(kept),0) FROM relief_lot "
                                    "WHERE call=? AND landed>0",(no,)).fetchone()
            entry.update(number=no,load=LOADS[site],stock=self.q.row(source,entry["good"])[0],
                         made=made,crew=crew)
            # Paid overflow is purchased by the port and joins its public shelf.
            entry.update(toPilots=to_pilots,toPort=made*YIELD-to_pilots)
            if first is not None:entry["fades"]=max(0,first+WINDOW-turn)
            share=self.share(pilot,no,site,turn)
            movement,dispatch=self.journeys(no,pilot)
            entry.update(movement)
            if dispatch:
                own_dispatch[no]=dispatch
                share["dispatch"]=dispatch
            if share:entry["share"]=share
            calls.append(entry)
        data=dict(calls=calls,holdTurns=HOLD,lossTurns=WINDOW)
        load=self.open_load(pilot)
        if load:
            data["haul"]=load
            data["haulEstimate"]=self.estimate(pilot,load["port"],"haul",load["units"])
        bills=self.statements(pilot)
        if bills:data["statements"]=bills
        release=self.releasable(pilot,port)
        if release:data["release"]=release
        # A call can aggregate many shifts. Quote only this pilot's own
        # freight lot, never a personal account, trade stack or public total.
        bill=self._haul(pilot)
        if bill:
            lot,call,job,units,origin,target,phase,posted,status,pledged,start,given=bill
            if phase!="done":
                # Use this exact bill, even if a later private stock lot is
                # now first in the captain's history or a new call is open.
                state="released" if given else status
                open_units=self.late_room(target,call,pledged) if state=="late" else 0
                reserved=max(0,pledged-posted) if state=="due" else 0
                data["freight"]=dict(job=job,lot=lot,batch=call,port=target,phase=state,
                        booked=reserved,possible=open_units,remaining=units-posted,
                        left=max(0,start+HOLD+1-turn) if reserved else 0)
            card=self.q.watch.handover(pilot,job,units,origin,target,phase,posted)
            card.update(lot=lot,batch=call,port=target)
            data["handover"]=card
        feed,need,_=RECIPES[port]
        if self.short(port):
            desk=self.q._desk(self.q._account(pilot,port),port,feed)
            room=desk["capacity"]-desk["reserved_in"]-desk["available"]
            own=min(desk["held"]-desk["listed"],self.short(port),room)//need*need
            if own:
                data["stock"]=dict(good=feed,units=own,step=need)
                data["stockEstimates"]=[self.estimate(pilot,port,"stock",n) for n in range(need,min(8,own)+1,need)]
        row=self.sql("SELECT port,kind,units,landed,used,kept,sold,paid,phase,turn,call,no FROM relief_lot WHERE pilot=? "
                     "ORDER BY no DESC LIMIT 1",(pilot,)).fetchone()
        if row:
            mine=dict(zip(("port","kind","units","landed","used","kept","sold","paid","phase"),row))
            if row[8]=="due":mine["left"]=max(0,row[9]+HOLD+1-turn)
            # The original bill can still land later. Its stock ledger cannot
            # tell a voluntary release apart from a missed factory shift.
            if row[8]=="missed" and self.sql("SELECT 1 FROM relief_release WHERE lot=?",(row[11],)).fetchone():
                mine["phase"]="released"
            mine["call"]=row[10]
            if row[8]=="due" and row[10] in own_dispatch:mine["dispatch"]=own_dispatch[row[10]]
            data["mine"]=mine
        row=self.sql("SELECT c.port,c.made,c.faded,c.no,(SELECT count(DISTINCT pilot) FROM relief_lot l WHERE l.call=c.no "
                     "AND l.used>0) FROM relief_call c WHERE c.closed IS NOT NULL ORDER BY c.closed DESC,c.no DESC "
                     "LIMIT 1").fetchone()
        if row:
            last=dict(zip(("port","made","faded","number","crew"),row))
            share=self.share(pilot,row[3],row[0],turn)
            if share:last["share"]=share
            data["last"]=last
        return data
