"""The second public project: three crews, one after the other. Called inside Quay's single transaction.

The depot only added up material, so everybody could bring the same crate. Here every stage is fed by
what the stage before it has really finished: metal measured in a core, ore landed from a signed order,
ore put through the depot's benches. The three totals can only follow each other. The table itself
refuses anything else, so no order of requests, retry or restart can skip a stage.

A claim keeps a place, never the work. Whoever goes silent loses the part that is not done yet. What is
done stays counted and paid, and any other pilot can take the rest.

The survey adds no ore to the world. It says how much of the mine's ore the project accepts. The ore
itself leaves the mine's rack with an ordinary order. Freight contracts, their pay and their receipts are
never touched. A pilot who wants no part in this flies exactly as before.
"""
import sqlite3
import time

import quay_stock as qs
from quay_works import RECIPES
from relief import BENCHES

NEED = 24                                   # U through every stage: two full ore ships
QUOTA = 24                                  # U one pilot may take on over all three stages, so it takes three crews
GRADE = 5000                                # metal the benches accept, in hundredths of a percent
RATE = {"pick":14, "haul":30, "mill":30}    # CR for every U that got through
BUDGET = NEED*sum(RATE.values())
HOLD = {"pick":3, "haul":10, "mill":3}      # shifts a claim keeps its place after its last progress
TRAY = 12                                   # U of landed ore one claim may take
PACE = 4                                    # U one crew keeps on the benches per shift
EXTRA = 12                                  # U added to both feed racks for good
TOTAL = {"pick":"picked", "haul":"hauled", "mill":"milled"}
PAID_AT = {"pick":"mine_surface", "haul":"haven", "mill":"haven"}
ACTIONS = ("baton_drill","baton_haul","baton_mill","baton_release")


def face(rock,access,line):
    """ZGAssay::face of the client, integer for integer: units, metal, waste, hardness, seconds of drilling."""
    seed=((access+1)*2654435761+(rock+7)*134775813)&0xffffffff
    seed^=seed>>13
    seed=seed*2246822519&0xffffffff
    seed^=seed>>16
    units=(8,5,6,8)[rock]-(seed>>5)%3
    metal=(3850,7870,6170,4680)[rock]+seed%1301-650
    waste=min(9700-metal,(2700,510,1870,3100)[rock]+(seed>>12)%491)
    far=abs(line-2-(seed>>19)%5)
    wet=max(0,3-abs(line-1-(seed>>14)%7))
    spread=abs(1+(seed>>7)%7-line)
    units=min(8,max(2,units+2-min(4,spread)-(far==0)))
    metal=min(9080,max(1300,metal+1320-665*far-110*wet))
    waste=min(9750-metal,max(100,waste-475+440*wet))
    hard=min(4,max(1,(2,3,2,1)[rock]+(far==0)-(wet==3)))
    return units,metal,waste,hard,3+(945,1054,1475,1649)[rock]//380+hard


class Baton:
    def __init__(self,quay,lane):
        self.q,self.sql,self.lane=quay,quay.sql,lane
        for schema in (
            "baton_project(id INTEGER PRIMARY KEY CHECK(id=1),need INTEGER NOT NULL,face INTEGER,"
                "picked INTEGER NOT NULL DEFAULT 0,hauled INTEGER NOT NULL DEFAULT 0,milled INTEGER NOT NULL DEFAULT 0,"
                "budget INTEGER NOT NULL CHECK(budget>=0),opened INTEGER,"
                "CHECK(0<=milled AND milled<=hauled AND hauled<=picked AND picked<=need),"
                "CHECK((opened IS NOT NULL)=(milled=need)))",
            # place: the mine face for a rig, the order number for a ship
            "baton_claim(no INTEGER PRIMARY KEY AUTOINCREMENT,stage TEXT NOT NULL CHECK(stage IN ('pick','haul','mill')),"
                "pilot TEXT NOT NULL,place TEXT,units INTEGER NOT NULL,done INTEGER NOT NULL DEFAULT 0,turn INTEGER NOT NULL,"
                "phase TEXT NOT NULL DEFAULT 'open' CHECK(phase IN ('open','late','done','freed')),"
                "CHECK(0<=done AND done<=units))",
            "baton_core(no INTEGER PRIMARY KEY AUTOINCREMENT,claim INTEGER NOT NULL REFERENCES baton_claim(no),"
                "pilot TEXT NOT NULL,site INTEGER NOT NULL,line INTEGER NOT NULL,ready INTEGER NOT NULL,"
                "units INTEGER NOT NULL,metal INTEGER NOT NULL,used INTEGER,UNIQUE(site,line))",
            "baton_work(no INTEGER PRIMARY KEY AUTOINCREMENT,claim INTEGER NOT NULL REFERENCES baton_claim(no),"
                "stage TEXT NOT NULL,pilot TEXT NOT NULL,units INTEGER NOT NULL CHECK(units>0),"
                "paid INTEGER NOT NULL CHECK(paid>0),turn INTEGER NOT NULL)",
        ):
            self.sql("CREATE TABLE IF NOT EXISTS "+schema)
        self.sql("CREATE UNIQUE INDEX IF NOT EXISTS baton_one_place ON baton_claim(stage,place) "
                 "WHERE stage='pick' AND phase='open'")
        self.sql("CREATE UNIQUE INDEX IF NOT EXISTS baton_one_each ON baton_claim(pilot,stage) WHERE phase='open'")
        self.sql("CREATE UNIQUE INDEX IF NOT EXISTS baton_one_job ON baton_claim(pilot,place) WHERE stage='haul'")
        self.sql("CREATE INDEX IF NOT EXISTS baton_by_owner ON baton_work(pilot,stage)")
        self.sql("INSERT OR IGNORE INTO baton_project(id,need,budget) VALUES(1,?,?)",(NEED,BUDGET))

    # -- the ledger -----------------------------------------------------------

    def state(self):
        """need, face, picked, hauled, milled, opened. Refuses to work on totals that nobody has earned."""
        need,face_no,picked,hauled,milled,budget,opened=self.sql(
            "SELECT need,face,picked,hauled,milled,budget,opened FROM baton_project WHERE id=1").fetchone()
        done={stage:(units,paid) for stage,units,paid in
              self.sql("SELECT stage,sum(units),sum(paid) FROM baton_work GROUP BY stage")}
        if ((picked,hauled,milled)!=tuple(done.get(k,(0,0))[0] for k in TOTAL) or
                budget+sum(paid for _,paid in done.values())!=BUDGET):
            raise sqlite3.IntegrityError("baton ledger mismatch")
        return need,face_no,picked,hauled,milled,opened

    def promised(self,stage):
        return self.sql("SELECT coalesce(sum(units-done),0) FROM baton_claim WHERE stage=? AND phase='open'",
                        (stage,)).fetchone()[0]

    def left(self,pilot):
        """What this pilot may still take on. Promises count, so nobody can hold more than one share."""
        done,=self.sql("SELECT coalesce(sum(units),0) FROM baton_work WHERE pilot=?",(pilot,)).fetchone()
        due,=self.sql("SELECT coalesce(sum(units-done),0) FROM baton_claim WHERE pilot=? AND phase='open'",
                      (pilot,)).fetchone()
        return max(0,QUOTA-done-due)

    def post(self,claim,stage,pilot,units,turn):
        """One piece of finished work. Total, claim, pay and the opening move together or not at all."""
        booked=self.sql("SELECT units-done FROM baton_claim WHERE no=? AND pilot=? AND stage=?",
                        (claim,pilot,stage)).fetchone()
        if not booked or units<=0 or units>self.left(pilot)+booked[0]:
            raise sqlite3.IntegrityError("baton share")
        paid,total=RATE[stage]*units,TOTAL[stage]
        if self.sql("UPDATE baton_project SET "+total+"="+total+"+?,budget=budget-?,"
                    "opened=CASE WHEN milled+?=need THEN ? END WHERE id=1 AND opened IS NULL",
                    (units,paid,units if stage=="mill" else 0,turn)).rowcount!=1:
            raise sqlite3.IntegrityError("baton is closed")
        self.sql("INSERT INTO baton_work(claim,stage,pilot,units,paid,turn) VALUES(?,?,?,?,?,?)",
                 (claim,stage,pilot,units,paid,turn))
        self.sql("UPDATE baton_claim SET done=done+?,units=max(units,done+?),turn=? WHERE no=?",
                 (units,units,turn,claim))
        account=self.q._account(pilot,PAID_AT[stage])
        if self.sql("UPDATE quay_accounts SET balance=balance+? WHERE pilot=?",(paid,account)).rowcount!=1:
            raise sqlite3.IntegrityError("baton account")

    def close(self,where,args=()):
        """End claims. The unfinished part is free again, the finished part stays."""
        self.sql("UPDATE baton_claim SET units=done,phase=CASE WHEN done>0 THEN 'done' ELSE 'freed' END WHERE "+where,args)

    # -- the clock ------------------------------------------------------------

    def finish(self,now,turn):
        """Cores that are up by now. A bore ends on its own, with or without its pilot."""
        face_no,opened=self.sql("SELECT face,opened FROM baton_project WHERE id=1").fetchone()
        if face_no is None:
            if self.q.relief is None or not self.q.relief.ready():return
            at=turn//4      # ZGAssay::lease. Any face that could run out of good ore is left alone.
            while sum(u for u,metal,*_ in (face(r,at,n) for r in range(4) for n in range(1,8)) if metal>=GRADE)<NEED*3//2:
                at+=1
            self.sql("UPDATE baton_project SET face=? WHERE id=1",(at,))
        for no,claim,pilot,units,metal in self.sql("SELECT no,claim,pilot,units,metal FROM baton_core WHERE used IS NULL "
                                                   "AND ready<=? ORDER BY ready,no",(now,)).fetchall():
            gap,=self.sql("SELECT need-picked FROM baton_project WHERE id=1").fetchone()
            count=min(units,gap,self.left(pilot)) if metal>=GRADE and opened is None else 0
            self.sql("UPDATE baton_core SET used=? WHERE no=?",(count,no))
            if count:self.post(claim,"pick",pilot,count,turn)
            if count==gap:self.close("stage='pick' AND phase='open'")

    def tick(self,turn):
        """The depot's benches, once the make-up shifts have had theirs."""
        from joint_market import STEP
        made=False
        epoch,=self.sql("SELECT epoch FROM quay_clock WHERE singleton=1").fetchone()
        crews=[]
        if turn==(int(self.q.clock())-epoch)//STEP:     # nobody was there for a shift that is only caught up on
            crews=self.sql("SELECT no,pilot,units-done FROM baton_claim WHERE stage='mill' AND phase='open' ORDER BY no").fetchall()
        if crews:
            feed,need,_=RECIPES["haven"]
            spare=BENCHES-self.taken(turn)
            for no,pilot,rest in crews:
                if not self.present(pilot):continue
                runs=min(PACE//need,(rest+need-1)//need,spare)
                if not runs:      # waiting beside a full hall is not silence
                    self.sql("UPDATE baton_claim SET turn=? WHERE no=?",(turn,no))
                    continue
                spare-=runs
                # Each remaining half still occupies a whole bench. The other
                # unit stays reserved inside the hopper until somebody works it.
                units=min(rest,runs*need)
                self.q.change("haven",feed,0,-units)
                self.post(no,"mill",pilot,units,turn)
                self.close("no=? AND done=units",(no,))
                made=True
            if made and self.state()[-1] is not None:self.commission()
        self.settle(turn)
        return made

    def taken(self,turn):
        """Benches that had work in this shift, for the town or for the project."""
        town,=self.sql("SELECT count(*) FROM relief_allocation a JOIN relief_lot l ON l.no=a.lot "
                       "WHERE a.turn=? AND l.port='haven'",(turn,)).fetchone()
        size=RECIPES["haven"][1]
        own,=self.sql("SELECT coalesce(sum((units+?-1)/?),0) FROM baton_work WHERE stage='mill' AND turn=?",
                      (size,size,turn)).fetchone()
        return town+own

    def settle(self,turn):
        """Silence frees a place. A ship that is only late may still bring what is open when it lands."""
        for stage,hold in HOLD.items():
            if stage=="haul":
                self.sql("UPDATE baton_claim SET units=done,phase='late' WHERE stage='haul' AND phase='open' AND turn<?",
                         (turn-hold,))
            else:self.close("stage=? AND phase='open' AND turn<?",(stage,turn-hold))

    def present(self,pilot):
        """Tied up at Haven and heard from within the lane's own timeout."""
        seat=self.lane.sessions.get(pilot)
        return bool(seat and seat["pose"] and time.monotonic()-seat["at"]<=self.lane.timeout
                    and self.q.dock(seat["pose"],None)=="haven")

    def commission(self):
        for port,(feed,_,_) in RECIPES.items():
            if self.sql("UPDATE port_markets SET capacity=capacity+? WHERE port=? AND good=?",(EXTRA,port,feed)).rowcount!=1:
                raise sqlite3.IntegrityError("missing feed rack")
            self.q.change(port,feed)      # one new quote. Signed contracts keep their price
        self.close("phase IN ('open','late')")

    # -- freight --------------------------------------------------------------

    def holds(self,pilot,job):
        """True while this order has a place here. It cannot be promised to a make-up shift as well."""
        return bool(self.sql("SELECT 1 FROM baton_claim WHERE stage='haul' AND pilot=? AND place=? AND phase IN ('open','late')",
                             (pilot,job)).fetchone())

    def open_load(self,pilot):
        """This pilot's own signed ore for Haven, as far as the project has qualified ore for it."""
        need,_,picked,hauled,_,opened=self.state()
        if opened is not None:return None
        row=self.sql("SELECT job,units FROM quay_cargo WHERE pilot=? AND target='haven' AND good='ore' AND origin='mine_surface' AND phase IN ('booked','aboard') "
                     "AND posted=0 ORDER BY rowid DESC LIMIT 1",(pilot,)).fetchone()
        if (not row or self.sql("SELECT 1 FROM baton_claim WHERE stage='haul' AND pilot=? AND place=?",(pilot,row[0])).fetchone()
                or self.sql("SELECT 1 FROM relief_lot WHERE pilot=? AND job=? AND phase IN ('due','late','in')",
                            (pilot,row[0])).fetchone()):return None
        units=min(row[1],picked-hauled-self.promised("haul"),self.left(pilot))
        return dict(job=row[0],load=row[1],units=units) if units>0 else None

    def receive(self,pilot,receipt,posted,upto,turn):
        """Units of this landing that go to the project's hopper instead of the town's rack."""
        row=self.sql("SELECT r.no,r.units-r.done,c.units FROM baton_claim r JOIN quay_cargo c ON c.pilot=r.pilot AND c.job=r.place "
                     "WHERE r.stage='haul' AND r.phase IN ('open','late') AND c.pilot=? AND c.receipt=?",(pilot,receipt)).fetchone()
        if not row:return 0
        no,firm,load=row
        _,_,picked,hauled,_,_=self.state()
        # Ore that qualified after the order was signed, or that someone gave back, fits on the same ship.
        spare=min(self.left(pilot),picked-hauled-self.promised("haul"))
        kept=min(upto-posted,firm+spare)
        if kept:self.post(no,"haul",pilot,kept,turn)
        if upto==load:self.close("no=?",(no,))
        return kept

    # -- pilots ---------------------------------------------------------------

    def bench(self,pilot):
        _,_,_,hauled,milled,opened=self.state()
        if opened is not None or self.sql("SELECT 1 FROM baton_claim WHERE pilot=? AND stage='mill' AND phase='open'",
                                          (pilot,)).fetchone():return 0
        # A pair of rails needs two *landed* units. The crew may split the
        # two sides if a pilot has just 1 U left or a mate already took one.
        # Never round up a claim, a transaction or a credit.
        ready=hauled-hauled%2-milled-self.promised("mill")
        room=min(TRAY,ready,self.left(pilot))
        return room if room==1 else room//2*2

    def change(self,pilot,port,req,turn):
        need,face_no,picked,_,_,opened=self.state()
        if face_no is None:raise qs.ForbiddenError("no-baton")
        kind=req["kind"]
        fields={"baton_drill":("site","line"),"baton_haul":("job","units"),"baton_mill":("units",),"baton_release":("claim",)}[kind]
        if (set(req)!={"port","kind",*fields} or
                any(type(req[k]) is not (str if k=="job" else int) for k in fields)):raise qs.InvalidInputError("baton")
        if kind=="baton_release":
            if not 1<=req["claim"]<2**63:raise qs.InvalidInputError("baton")
            row=self.sql("SELECT units-done FROM baton_claim WHERE no=? AND pilot=? AND phase='open'",(req["claim"],pilot)).fetchone()
            if not row:raise qs.ConflictError("no-claim")
            self.close("no=?",(req["claim"],))
            return dict(claim=req["claim"],freed=row[0])
        if opened is not None:raise qs.ConflictError("baton-done")
        if kind=="baton_drill":
            site,line=req["site"],req["line"]
            if not 0<=site<4 or not 1<=line<=7:raise qs.InvalidInputError("bore")
            if port!="mine_surface":raise qs.ForbiddenError("not-at-the-face")
            if picked==need or not self.left(pilot):raise qs.ConflictError("no-share")
            if self.sql("SELECT 1 FROM baton_core WHERE (site=? AND line=?) OR (pilot=? AND used IS NULL)",
                        (site,line,pilot)).fetchone():raise qs.ConflictError("bore-taken")
            rig=self.sql("SELECT no,pilot FROM baton_claim WHERE stage='pick' AND place=? AND phase='open'",(str(site),)).fetchone()
            if rig and rig[1]!=pilot:raise qs.ConflictError("rig-taken")
            if rig:
                no=rig[0]
                self.sql("UPDATE baton_claim SET turn=? WHERE no=?",(turn,no))
            else:
                self.close("stage='pick' AND pilot=? AND phase='open'",(pilot,))      # one rig each
                no=self.sql("INSERT INTO baton_claim(stage,pilot,place,units,turn) VALUES('pick',?,?,0,?)",
                            (pilot,str(site),turn)).lastrowid
            units,metal,_,_,seconds=face(site,face_no,line)
            self.sql("INSERT INTO baton_core(claim,pilot,site,line,ready,units,metal) VALUES(?,?,?,?,?,?,?)",
                     (no,pilot,site,line,int(self.q.clock())+seconds,units,metal))
            return dict(claim=no,seconds=seconds)
        if kind=="baton_haul":
            if port!="mine_surface":raise qs.ForbiddenError("not-at-the-mine")
            load=self.open_load(pilot)
            # Another number than the one on offer also changes the pay. Never decide that for the pilot.
            if not load or (load["job"],load["units"])!=(req["job"],req["units"]):raise qs.ConflictError("no-share")
            no=self.sql("INSERT INTO baton_claim(stage,pilot,place,units,turn) VALUES('haul',?,?,?,?)",
                        (pilot,load["job"],load["units"],turn)).lastrowid
            return dict(claim=no,count=load["units"])
        units=req["units"]
        if port!="haven":raise qs.ForbiddenError("not-at-the-benches")
        offered=self.bench(pilot)
        if units==1 and offered!=1:raise qs.InvalidInputError("baton")
        if units!=1 and (units<2 or units%2 or units>TRAY):raise qs.InvalidInputError("baton")
        if units>offered:raise qs.ConflictError("no-share")
        no=self.sql("INSERT INTO baton_claim(stage,pilot,units,turn) VALUES('mill',?,?,?)",(pilot,units,turn)).lastrowid
        return dict(claim=no,count=units)

    # -- what a pilot may see ---------------------------------------------------

    def board(self,pilot,port,turn):
        """Totals, this pilot's own claims, and what is open to them right here. No names, orders or positions of others."""
        need,face_no,picked,hauled,milled,opened=self.state()
        if face_no is None:return {}
        data=dict(need=need,picked=picked,hauled=hauled,milled=milled,online=opened is not None,extra=EXTRA,
                  crew=self.sql("SELECT count(DISTINCT pilot) FROM baton_work").fetchone()[0])
        mine={k:0 for k in TOTAL};paid=0
        for stage,units,cr in self.sql("SELECT stage,sum(units),sum(paid) FROM baton_work WHERE pilot=? GROUP BY stage",(pilot,)):
            mine[stage],paid=units,paid+cr
        data["mine"]=dict(mine,paid=paid)
        if opened is not None:return data
        data.update(coming=self.promised("haul"),running=self.promised("mill"),rates=RATE,hold=HOLD,left=self.left(pilot))
        data["claims"]=[dict(number=no,stage=stage,units=units,done=done,phase=phase,left=max(0,at+HOLD[stage]+1-turn),
                             **({"job":place} if stage=="haul" else {"site":int(place)} if stage=="pick" else {}))
                        for no,stage,place,units,done,phase,at in self.sql(
                            "SELECT no,stage,place,units,done,phase,turn FROM baton_claim WHERE pilot=? AND phase IN ('open','late') "
                            "ORDER BY no",(pilot,))]
        load=self.open_load(pilot) if port=="mine_surface" else None
        if load:data["haul"]=load
        if port=="haven":
            # busy: every bench was taken in the last shift and none of them worked for this pilot
            data.update(bench=self.bench(pilot),pace=PACE,busy=self.taken(turn)>=BENCHES and not self.sql(
                "SELECT 1 FROM baton_work WHERE stage='mill' AND pilot=? AND turn=?",(pilot,turn)).fetchone())
        else:
            epoch,=self.sql("SELECT epoch FROM quay_clock WHERE singleton=1").fetchone()
            rigs=[dict(site=n,cores=[]) for n in range(4)]
            for place,owner in self.sql("SELECT place,pilot FROM baton_claim WHERE stage='pick' AND phase='open'"):
                rigs[int(place)]["held"]="mine" if owner==pilot else "other"
            for site,line,units,metal,used,ready,owner in self.sql(
                    "SELECT site,line,units,metal,used,ready,pilot FROM baton_core ORDER BY site,line"):
                # A core that is still in the ground tells nobody anything. until: seconds of world time, not a countdown
                rigs[site]["cores"].append(dict(line=line,until=ready-epoch,own=owner==pilot) if used is None else
                                           dict(line=line,metal=metal,units=units if metal>=GRADE else 0,credited=used))
            data.update(face=face_no,grade=GRADE,rigs=rigs)
        return data
