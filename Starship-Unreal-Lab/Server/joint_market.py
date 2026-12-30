"""Local co-op pilot. One SQLite connection, one lane lock, one dock ledger.

The operating float is a non-transferable lease at the current station.
A freight receipt pays the campaign, never this second account. Storehouse
orders cannot move items between stations by moving the camera or ship.
"""
from __future__ import annotations

import json
import math
from lane_berths import PAD
import re
import sqlite3
import time

import quay_stock as qs
from quay_costs import CostLots, SupplyBook
from cargo_watch import CargoWatch
import quay_works
from quay_arrivals import Arrivals

PORTS = ("haven", "mine_surface")
GOODS = ("parts", "ore")
SEED = {
    ("haven", "parts"): (32, 96), ("haven", "ore"): (12, 96),
    ("mine_surface", "parts"): (8, 32), ("mine_surface", "ore"): (28, 36),
}
STEP = 120
SLOT = 8
FLOAT = 600
ROOT = "/v1/lane/quay/"
PATHS = frozenset(ROOT + s for s in ("board", "order"))


def prices(port, good, qty, capacity):
    # A productive dock consumes inputs. Tight stocks raise both halves of the spread.
    base = {("haven","parts"):70, ("haven","ore"):80,
            ("mine_surface","parts"):97, ("mine_surface","ore"):49}[port,good]
    bid = base + 18 - 32*qty//capacity
    return bid+12, bid


class Quay:
    def __init__(self, db, clock=time.time):
        self.db, self.clock = db, clock
        self.depot = None  # opt in only on the named, independent shared world
        self.passage = None
        self.relief = None  # make-up shifts, only beside the shared world's depot
        self.baton = None  # the three stage project that follows the depot
        self.sql = db.execute
        with db:
            self.sql("BEGIN IMMEDIATE")
            qs.setup(db)
            for schema in (
                "quay_clock(singleton INTEGER PRIMARY KEY CHECK(singleton=1),epoch INTEGER,turn INTEGER)",
                "quay_cargo(pilot TEXT,job TEXT,origin TEXT,target TEXT,good TEXT,units INTEGER,"
                    "phase TEXT,receipt TEXT UNIQUE,posted INTEGER NOT NULL DEFAULT 0,PRIMARY KEY(pilot,job),"
                    "CHECK(posted>=0 AND posted<=units))",
                "quay_moving(ticket TEXT PRIMARY KEY,due INTEGER NOT NULL)",
                "quay_counters(port TEXT PRIMARY KEY,made INTEGER NOT NULL DEFAULT 0,spent INTEGER NOT NULL DEFAULT 0)",
                "quay_requests(pilot TEXT,op TEXT,request TEXT,answer TEXT,PRIMARY KEY(pilot,op))",
                "quay_board_lots(no INTEGER PRIMARY KEY AUTOINCREMENT,host TEXT,port TEXT,good TEXT,"
                    "units INTEGER,price INTEGER,status TEXT,taker TEXT,turn INTEGER)",
            ):
                self.sql("CREATE TABLE IF NOT EXISTS "+schema)
            self.arrivals=Arrivals(self)
            self.costs=CostLots(db)
            self.supply=SupplyBook(self)
            self.watch=CargoWatch(self)
            self.yard=quay_works.JointYard(self)
            self.sql("INSERT OR IGNORE INTO quay_clock VALUES(1,?,0)", (int(clock()),))
            for port in PORTS:
                self.sql("INSERT OR IGNORE INTO quay_counters(port) VALUES(?)",(port,))
            for (port,good),(qty,cap) in SEED.items():
                if not self.row(port,good):
                    qs.seed_port(db,port,good,qty,cap,*prices(port,good,qty,cap))

    def row(self,port,good):
        return self.sql("SELECT qty,reserved_in,capacity,revision,ask,bid FROM port_markets WHERE port=? AND good=?",
                        (port,good)).fetchone()

    def change(self,port,good,move=0,incoming=0):
        qty,res,cap,_,ask,bid=self.row(port,good)
        qty+=move
        res+=incoming
        if qty<0:raise qs.InsufficientStockError("stock")
        if res<0 or qty+res>cap:raise qs.InsufficientCapacityError("warehouse")
        ask,bid=prices(port,good,qty,cap)
        self.sql("UPDATE port_markets SET qty=?,reserved_in=?,ask=?,bid=?,revision=revision+1 WHERE port=? AND good=?",
                 (qty,res,ask,bid,port,good))

    def _account(self,pilot,port):
        account=pilot+"@"+port
        self.sql("INSERT OR IGNORE INTO quay_accounts VALUES(?,?,?)",(account,FLOAT,SLOT))
        return account

    def _tick(self,turn):
        # The two towns consume a local input. Mine sorting needs engineering
        # parts and the yard needs ore. A full output rack stalls, never erases.
        made=False
        dry=[]; running=[]
        for port,(feed,need,out) in quay_works.RECIPES.items():
            # A private batch uses the same equipment and takes this shift.
            if self.yard.settle(port,turn):
                made=True
                continue
            yield_u=3
            count=self.row(port,feed)[0]
            qty,res,cap,*_=self.row(port,out)
            if count>=need and cap-qty-res>=yield_u:
                made=True
                self.change(port,feed,-need)
                self.change(port,out,yield_u)
                self.sql("UPDATE quay_counters SET spent=spent+?,made=made+? WHERE port=?",
                         (need,yield_u,port))
                running.append(port)
            elif count<need and cap-qty-res>=yield_u:
                # No parts missing on account of a full output rack. A
                # personal batch occupying the machine isn't a missed run either.
                dry.append(port)
        if self.relief is not None and self.relief.shift(turn,dry,running):made=True
        if self.baton is not None and self.baton.tick(turn):made=True
        self.sql("UPDATE quay_clock SET turn=? WHERE singleton=1",(turn,))
        return made

    def _finish(self,now):
        for ticket,account,port,good,units,kind,price in self.sql(
                "SELECT ticket,pilot,port,good,units,kind,unit_price FROM tickets JOIN quay_moving USING(ticket)"
                " WHERE due<=? AND status='open' ORDER BY due,seq",(now,)).fetchall():
            if kind=="sell":before=self.row(port,good)[0]
            qs.post(self.db,account,"landing:"+ticket,ticket,units)
            if kind=="sell":
                self.change(port,good)
                self.arrivals.record("sale",ticket,account,port,good,units,units,units,before)
            else:self.costs.receive(account,good,units,price)
            self.sql("DELETE FROM quay_moving WHERE ticket=?",(ticket,))

    def advance(self):
        now=int(self.clock())
        epoch,turn=self.sql("SELECT epoch,turn FROM quay_clock").fetchone()
        # Catch up as ticks, not as incoming requests. No operation is allowed
        # to put goods from the future into an already completed shift.
        target=max(turn,(now-epoch)//STEP)
        while turn<target:
            turn+=1
            self._finish(epoch+turn*STEP)
            if not self._tick(turn) and turn<target and not self.sql("SELECT 1 FROM quay_moving").fetchone():
                if self.relief is not None:self.relief.skip(turn,target)
                if self.baton is not None:self.baton.settle(target)
                turn=target
                self.sql("UPDATE quay_clock SET turn=? WHERE singleton=1",(turn,))
        self._finish(now)
        if self.baton is not None:self.baton.finish(now,turn)
        return turn

    def dispatch(self,store,owner,path,body,credential,berths,pilot):
        import lane_order_api
        pose=owner.get("pose")
        ready=(time.monotonic()-owner["at"]<=4 and self.dock(pose,berths.current(pilot)))
        try:
            def transition(phase,receipt):
                # Only called for new transitions, inside the receipt transaction.
                terms=lane_order_api.ROUTES[body["route"]]
                if ready!=terms[1 if phase=="deliver" else 0]:
                    raise qs.ForbiddenError("dock")
                self.advance()
                self.freight(pilot,body["order"],terms,phase,receipt)
            code,result=lane_order_api.transact(store,owner,path,body,credential,berths,transition)
            if code==200 and "receiptId" in result:
                if self.rack_mark(pilot,result["receiptId"]) is not None:
                    result["quayRack"]=True
            return code,result
        except qs.QuayError as exc:
            return failure(exc)
        except sqlite3.Error:
            return 503,{"error":"quay-storage"}

    def freight(self,pilot,job,route,phase,receipt=None):
        """Inside the owning freight commit, never a second save or payment."""
        row=self.sql("SELECT phase FROM quay_cargo WHERE pilot=? AND job=?",(pilot,job)).fetchone()
        if phase=="register":
            origin,target,_,units,_=route
            good="parts" if target=="mine_surface" else "ore"
            if self.sql("SELECT 1 FROM quay_cargo WHERE pilot=? AND phase!='done'",(pilot,)).fetchone():
                raise qs.ConflictError("awaiting-rack")
            if self.watch.is_helper(pilot):raise qs.ConflictError("on-watch")
            # Replacement cannot exceed either the pre-booking procurement
            # price or demand after ALL inbound reservations, including this job.
            count,reserved,cap,*_=self.row(target,good)
            rate=min(self.row(origin,good)[4],prices(target,good,count+reserved+units,cap)[1])
            self.change(origin,good,-units)
            self.change(target,good,0,units)
            self.sql("INSERT INTO quay_cargo VALUES(?,?,?,?,?,?,'booked',NULL,0)",
                     (pilot,job,origin,target,good,units))
            self.supply.book(pilot,job,rate)
            if self.passage is not None and origin=="haven":
                self.passage.cancel_unflown(pilot)
            return
        if not row:return  # An older signed contract never held common stock.
        expected,nxt=("booked","aboard") if phase=="load" else ("aboard","paid")
        if row!=(expected,):raise qs.InvalidStateError("manifest")
        if phase=="load":self.watch.loaded(pilot,job)
        else:self.watch.receiving(pilot,job)
        self.sql("UPDATE quay_cargo SET phase=?,receipt=? WHERE pilot=? AND job=?",(nxt,receipt,pilot,job))

    def landed(self,pilot,account_berth,confirmed):
        """Campaign reports a cumulative handling mark tied to the server receipt."""
        if type(confirmed) is not dict or set(confirmed)!={"receipt","upto"}:
            return
        uid,units=confirmed["receipt"],confirmed["upto"]
        if type(uid) is not str or type(units) is not int or units%4:return
        row=self.sql("SELECT target,good,units,posted FROM quay_cargo "
                     "WHERE pilot=? AND receipt=? AND phase='paid'",(pilot,uid)).fetchone()
        if not row:return self.rack_mark(pilot,uid)
        target,good,total,posted=row
        if target!=account_berth or units<=posted or units>total:return posted
        rack=units-posted-(self.relief.receive(pilot,uid,posted,units) if self.relief is not None else 0)
        # An order has a place in one of the two at most, so only one of them ever takes anything.
        if self.baton is not None:
            rack-=self.baton.receive(pilot,uid,posted,units,self.sql("SELECT turn FROM quay_clock").fetchone()[0])
        before=self.row(target,good)[0]
        self.change(target,good,rack,-rack)
        self.arrivals.record("hold",uid,pilot+"@"+target,target,good,units-posted,units,rack,before)
        self.sql("UPDATE quay_cargo SET posted=?,phase=? WHERE pilot=? AND receipt=?",
                 (units,"done" if units==total else "paid",pilot,uid))
        if units==total:
            self.watch.stocked(pilot,uid)
            self.supply.pay(pilot,uid)

        return units

    def rack_mark(self,pilot,uid):
        row=self.sql("SELECT posted FROM quay_cargo WHERE pilot=? AND receipt=?",(pilot,uid)).fetchone()
        return row[0] if row else None

    def _escrow(self,account,good):
        return self.sql("SELECT coalesce(sum(units),0) FROM quay_board_lots "
                        "WHERE host=? AND good=? AND status='open'",(account,good)).fetchone()[0]

    def _desk(self,account,port,good):
        data=qs.snapshot(self.db,account,port,good)
        data.pop("pilot")
        reserved=self.yard.reserved(account)
        if data["pilot_hold_free"]<reserved:raise sqlite3.IntegrityError("yard reservation")
        data["pilot_hold_used"]+=reserved
        data["pilot_hold_free"]-=reserved
        data["listed"]=self._escrow(account,good)
        data["held"]=data.pop("pilot_good_held")
        data["buying"]=data.pop("pilot_good_in_transit_buy")
        data["selling"]=data.pop("pilot_good_in_transit_sell")
        data.pop("open_tickets")
        data["costs"]=self.costs.quotes(account,good,data["held"]-data["listed"])
        return data

    def remote_account(self,pilot,here,site):
        """A completed two-port watch opens that origin's desk to its own crew.
        No seed funds, no directory of other pilots and no shifting cargo between ledgers."""
        if type(site) is not str or site not in quay_works.RECIPES or site==here:return None
        user=pilot+"@"+site
        ready=self.sql("""SELECT 1 FROM dock_watch w
            JOIN quay_cargo c ON c.pilot=w.captain AND c.job=w.job
            JOIN dock_handoff h ON h.no=w.no
            WHERE w.origin=? AND c.target=? AND w.phase='done' AND h.state='paid'
              AND c.phase='done' AND c.posted=c.units AND (w.captain=? OR w.partner=?)
              AND EXISTS(SELECT 1 FROM quay_accounts WHERE pilot=?) LIMIT 1""",
            (site,here,pilot,pilot,user)).fetchone()
        return user if ready else None

    def other_line(self,pilot,here,site,turn):
        account=self.remote_account(pilot,here,site)
        if not account:return None
        output=quay_works.RECIPES[site][2]
        stock=self._desk(account,site,output)
        # Only the export line, its actual headroom and this company's own
        # disposition are available. No general remote shopping or flight authority.
        result=dict(port=site,shift=turn,works=self.yard.board(account,site,turn),
                    blocked=max(0,3-stock["capacity"]+stock["reserved_in"]+stock["available"]))
        result[output]={k:stock[k] for k in ("bid","ask","pilot_balance","pilot_hold_free",
                        "held","listed","selling","capacity","available","reserved_in","revision")}
        listing=self.sql("SELECT no,units,price FROM quay_board_lots "
            "WHERE host=? AND port=? AND good=? AND status='open'",(account,site,output)).fetchone()
        if listing:
            number,units,price=listing
            result["listing"]=dict(number=number,units=units,price=price)
        sold=self.costs.latest(account)
        if sold and sold.get("good")==output:result["sale"]=sold
        return result

    def direct_line(self,pilot,here,op,req,turn):
        site=req["branch"]
        account=self.remote_account(pilot,here,site)
        if not account:raise qs.ForbiddenError("no-remote-desk")
        kind=req["kind"]
        local={k:v for k,v in req.items() if k!="branch"}
        local["port"]=site
        if kind in quay_works.ACTIONS:
            return self.yard.change(account,site,local,turn)
        product=quay_works.RECIPES[site][2]
        if kind=="withdraw":
            # A recall names an actual listing at that factory, never another local sale.
            if type(req.get("number")) is not int or not 0<req["number"]<2147483647:
                raise qs.InvalidInputError("number")
            if not self.sql("SELECT 1 FROM quay_board_lots WHERE no=? AND host=? AND port=? AND good=?",
                            (req["number"],account,site,product)).fetchone():
                raise qs.ForbiddenError("not-your-product")
        elif kind not in ("sell","offer") or req.get("good")!=product:
            raise qs.ForbiddenError("production-only")
        return self._book(account,site,op,local,turn)

    def snapshot(self,pilot,port,turn,arrival_query=None):
        account=self._account(pilot,port)
        board=dict(port=port,shift=turn,arrivalLog=True)
        if arrival_query is not None:
            data=self.arrivals.page(pilot,port,arrival_query)
            if data is not None:board["arrivals"]=data
        other,export=(("mine_surface","parts") if port=="haven" else ("haven","ore"))
        stock,reserved,cap,*_=self.row(other,export)
        board["room"]=cap-stock-reserved
        board["free"]=self.row(port,export)[0]
        for good in GOODS:
            board[good]=self._desk(account,port,good)
        lots=self.sql("SELECT no,host,good,units,price FROM quay_board_lots "
                      "WHERE port=? AND status='open' ORDER BY no",(port,)).fetchall()
        last=self.sql("SELECT answer FROM quay_requests WHERE pilot=? ORDER BY rowid DESC LIMIT 1",(pilot,)).fetchone()
        if last:
            ack=json.loads(last[0])
            if ack.get("port")==port:
                board["last"]=ack
        board["offers"]=[dict(number=n,own=a==account,good=g,units=u,price=price) for n,a,g,u,price in lots]
        board["made"],board["spent"]=self.sql("SELECT made,spent FROM quay_counters WHERE port=?",(port,)).fetchone()
        board["sale"]=self.costs.latest(account)
        load=self.supply.view(pilot,port)
        if load:board["supply"]=load
        board["crew"]=self.watch.snapshot(pilot,port)
        board["works"]=self.yard.board(account,port,turn)
        if self.depot is not None:
            site=self.depot.progress(pilot,port)
            if site["online"]:site["yards"]=self.depot.yards()
            board["depot"]=site
        if self.relief is not None:
            board["relief"]=self.relief.board(pilot,port,turn)
            board["localUse"]=self.relief.consumption(port)
        if self.baton is not None:
            project=self.baton.board(pilot,port,turn)
            if project:board["baton"]=project
        branch=self.other_line(pilot,port,other,turn)
        if branch:board["branch"]=branch
        epoch=self.sql("SELECT epoch FROM quay_clock").fetchone()[0]
        board["remaining"]=max(0,min(STEP,epoch+(turn+1)*STEP-int(self.clock())))
        board["sent"],board["sentCR"]=self.sql(
            "SELECT coalesce(sum(units),0),coalesce(sum(units*price),0) FROM quay_board_lots "
            "WHERE host=? AND status='sold'",(account,)).fetchone()
        output=board[export]
        board["blocked"]=max(0,3-(output["capacity"]-output["available"]-output["reserved_in"]))
        board["missing"]=max(0,(2 if port=="haven" else 1)-board["ore" if port=="haven" else "parts"]["available"])
        board["receipt"]=self.sql("SELECT coalesce(sum(posted),0) FROM quay_cargo WHERE pilot=? AND target=?",
                                  (pilot,port)).fetchone()[0]
        return board

    def _book(self,account,port,op,request,turn):
        action=request["kind"]
        if action in ("buy","sell","offer"):
            good=request.get("good")
            units=request.get("units")
            revision=request.get("revision")
            fields={"port","kind","good","units","revision"}
            if action=="offer" and "basis" in request:
                fields.add("basis")
                if request["basis"] not in ("bid","mid","ask"):
                    raise qs.InvalidInputError("offer-basis")
            if (set(request)!=fields or good not in GOODS or
                type(units) is not int or not 1<=units<=SLOT or type(revision) is not int or revision<1):
                raise qs.InvalidInputError("quantity")
            data=self._desk(account,port,good)
            if data["revision"]!=revision:
                raise qs.RevisionConflictError("quote")
            if action=="buy" and units>data["pilot_hold_free"]:raise qs.InsufficientCapacityError("bin")
            if action!="buy" and units>data["held"]-data["listed"]:
                raise qs.InsufficientStockError("held")
            if action=="offer":
                if data["listed"]:raise qs.ConflictError("already-listed")
                # The captain selects a position in the current spread. Only
                # the revision-checked quote here sets the signed CR amount.
                mid=(data["bid"]+data["ask"])//2
                price={"bid":data["bid"],"mid":mid,"ask":data["ask"]}[request.get("basis","mid")]
                seq=self.sql("INSERT INTO quay_board_lots(host,port,good,units,price,status,turn) "
                             "VALUES(?,?,?,?,?,'open',?)",(account,port,good,units,price,turn)).lastrowid
                self.costs.reserve(account,good,units,seq)
                return dict(number=seq,total=units*price)
            slip=qs.trade(self.db,account,op,port,good,action=="buy",units,revision)
            if action=="sell":self.costs.sell(account,good,units,slip["total_cr"])
            self.sql("INSERT INTO quay_moving VALUES(?,?)",(slip["ticket"],int(self.clock())+2*units))
            # Preserve the signed deal. Only the next quote reacts.
            self.change(port,good)
            return dict(ticket=slip["ticket"],total=slip["total_cr"])
        if action not in ("claim","withdraw") or set(request)!={"port","kind","number"}:
            raise qs.InvalidInputError("action")
        n=request["number"]
        if type(n) is not int or not 0<n<2147483647:raise qs.InvalidInputError("number")
        row=self.sql("SELECT host,good,units,price FROM quay_board_lots "
                     "WHERE no=? AND port=? AND status='open'",(n,port)).fetchone()
        if not row:raise qs.ConflictError("already-taken")
        other,good,units,price=row
        if (action=="withdraw")!=(account==other):raise qs.ForbiddenError("owner")
        if action=="withdraw":
            self.costs.cancel(account,good,units,n)
            self.sql("UPDATE quay_board_lots SET status='withdrawn' WHERE no=?",(n,))
            return dict(number=n)
        total=units*price
        own=self._desk(account,port,good)
        if total>own["pilot_balance"]:raise qs.InsufficientFundsError("float")
        if units>own["pilot_hold_free"]:raise qs.InsufficientCapacityError("bin")
        self.costs.sell(other,good,units,total,n)
        self.costs.receive(account,good,units,price)
        # Transfer title at the existing depot. Nothing crosses a port boundary.
        self.sql("UPDATE pilot_holdings SET held=held-? WHERE pilot=? AND good=?",(units,other,good))
        self.sql("INSERT INTO pilot_holdings VALUES(?,?,?) ON CONFLICT(pilot,good) "
                 "DO UPDATE SET held=held+excluded.held",(account,good,units))
        self.sql("UPDATE quay_accounts SET balance=balance-? WHERE pilot=?",(total,account))
        self.sql("UPDATE quay_accounts SET balance=balance+? WHERE pilot=?",(total,other))
        self.sql("UPDATE quay_board_lots SET taker=?,status='sold' WHERE no=?",(account,n))
        return dict(number=n,total=total,units=units,good=good)

    def order(self,pilot,port,payload,turn,pose=None):
        # No balance, cost or stock adjustment is ever read from the network.
        req={k:v for k,v in payload.items() if k not in {"session","op"}}
        op=payload.get("op")
        if not isinstance(op,str) or not re.fullmatch(r"[A-Za-z0-9_-]{8,64}",op):
            raise qs.InvalidInputError("operation")
        canonical=json.dumps(req,allow_nan=False,sort_keys=True,separators=(",",":"))
        prior=self.sql("SELECT request,answer FROM quay_requests WHERE pilot=? AND op=?",
                       (pilot,op)).fetchone()
        if prior:
            if prior[0]!=canonical:raise qs.IdempotencyMismatchError("changed-order")
            return {**json.loads(prior[1]), "duplicate":True}
        if not port or port!=req.get("port"):raise qs.ForbiddenError("not-docked")
        if "depotRate" in req:
            # A purchase opened from the public works page may race a delivery.
            # This guards only the purchase at commit. It never reserves a share.
            if self.depot is None:raise qs.ForbiddenError("no-project")
            if (req.get("kind")!="buy" or "branch" in req or type(req["depotRate"]) is not int or
                    type(req.get("units")) is not int or not 1<=req["units"]<=SLOT):
                raise qs.InvalidInputError("depot-intent")
            site=self.depot.progress(pilot,port)
            if req.get("good")!=site["good"]:raise qs.InvalidInputError("material")
            if req.pop("depotRate")!=site["price"] or req["units"]>site["space"]:
                raise qs.RevisionConflictError("project")
            stock=self._desk(self._account(pilot,port),port,site["good"])
            if stock["buying"] or stock["held"]>stock["listed"]:
                raise qs.ConflictError("already-supplied")
            # The idempotency key above still covers the original intent. The
            # unmodified market order below checks its own price and inventory.
        if "branch" in req:
            result=self.direct_line(pilot,port,op,req,turn)
        elif req.get("kind") in ("hire","through","reteam","decline","join","stop","run","cancel","clear","defer","release"):
            result=self.watch.change(pilot,port,req)
        elif req.get("kind")=="supply":
            result=self.supply.commit(pilot,port,req)
        elif req.get("kind")=="ballast_clear":
            if self.passage is None:raise qs.ForbiddenError("no-district")
            result=self.passage.request_passage(pilot,port,req,pose,self)
        elif req.get("kind")=="build_depot":
            if self.depot is None:raise qs.ForbiddenError("no-project")
            result=self.depot.submit(pilot,port,req,turn)
        elif req.get("kind") in ("relief_haul","relief_stock","relief_release"):
            if self.relief is None:raise qs.ForbiddenError("no-depot")
            result=self.relief.change(pilot,port,req,turn)
        elif req.get("kind") in ("baton_drill","baton_haul","baton_mill","baton_release"):
            if self.baton is None:raise qs.ForbiddenError("no-baton")
            result=self.baton.change(pilot,port,req,turn)
        elif req.get("kind") in quay_works.ACTIONS:
            result=self.yard.change(self._account(pilot,port),port,req,turn)
        else:
            result=self._book(self._account(pilot,port),port,op,req,turn)
        ack=dict(op=op,port=req.get("branch",port),kind=req["kind"],**result)
        if "good" in req:ack.update(good=req["good"],units=req["units"])
        self.sql("INSERT INTO quay_requests VALUES(?,?,?,?)",(pilot,op,canonical,json.dumps(ack)))
        return {**ack, "duplicate":False}

    def dock(self,pose,clearance):
        if not pose or pose["speed"]<0 or pose["speed"]>=.5 or pose["serial"]<1:return None
        f=pose["flight"]
        if pose["frame"]!=f["dock"] or f.get("stellar_transfer") or f.get("interstellar_transfer"):return None
        if f["dock"]=="haven":
            target=(0.,0.,0.)
        elif f["dock"]=="mine_surface" and clearance and clearance["phase"]=="docked":
            target=(*PAD[:2],PAD[2]+clearance["offsetZ"])
        else:
            return None
        if math.dist(f["pos"],target)>.101:return None
        return f["dock"]

    def request(self,pilot,pose,clearance,path,body):
        port=self.dock(pose,clearance)
        try:
            with self.db:
                self.sql("BEGIN IMMEDIATE")
                turn=self.advance()
                if path==ROOT+"board":
                    if not port or body.get("port")!=port:raise qs.ForbiddenError("not-docked")
                    return 200,self.snapshot(pilot,port,turn,body.get("arrivals"))
                result=self.order(pilot,port,body,turn,pose)
                if port:result["board"]=self.snapshot(pilot,port,turn)
                return 200,result
        except qs.QuayError as exc:
            return failure(exc)
        except (ValueError,RecursionError):
            return 400,{"error":"quay-format"}
        except sqlite3.Error:
            return 503,{"error":"quay-storage"}


def failure(exc):
    status=400 if isinstance(exc,qs.InvalidInputError) else 403 if isinstance(exc,qs.ForbiddenError) else 409
    return status,{"error":"quay-"+exc.code.lower().replace("_","-")}
