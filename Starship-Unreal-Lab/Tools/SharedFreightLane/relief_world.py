"""District participants for isolated production-logic tests.
Adapted from the ZG-FRONTIER-RELIEF-59 replay. All imports refer directly to the live project.
"""
import heapq
import test_district as td
from pathlib import Path
import relief
assert Path(relief.__file__).resolve()==Path(__file__).resolve().parents[2]/"Server/relief.py"


A,B,C,D,H,M=td.A,td.B,td.C,td.D,td.H,td.M
E,F="5"*32,"6"*32
SHIFT=120
LEG=240      # seconds in flight, as in the project's own freight tests
FEED={H:("ore",2,"parts"),M:("parts",1,"ore")}


class World(td.District):
    """Quacks like the project's test case, driven as a world instead of one test."""
    crew=(A,B,C,D,E,F)

    def restart(self):
        super().restart()
        for k in self.crew:
            if k not in self.session:self.connect(k)

    def start(self,depot=True):
        self.setUp()
        for k in self.crew:self.pose(k)
        self.serial=dict.fromkeys(self.crew,0)
        self.op=0
        self.where=dict.fromkeys(self.crew,(H,0))
        if depot:self.build()
        return self

    def runTest(self):pass

    def id(self,k):return self.g.receipts.pilot_id(k)
    @staticmethod
    def quote(offer):
        return {key:offer[key] for key in ("job","batch","units")}
    def call(self,k,kind,expect=200,port=None,op=None,**kw):
        self.op+=1
        return self.act(k,op or "op-%06d"%self.op,kind,expect,port or self.where[k][0],**kw)
    def turn(self):return (self.now-14400)//SHIFT
    def look(self,k):
        self.stand(k)
        return self.board(k,self.where[k][0])
    def stand(self,k,**kw):
        port,z=self.where[k]
        serial=max(1,self.serial[k])
        return self.pose(k,serial=serial,**kw) if port==H else self.drop(k,z,0,M,serial,**kw)

    # One flight, split where the clock may run.
    def sign(self,k):
        port,z=self.where[k]
        self.serial[k]+=1
        self.stand(k)
        self.ship(k,"accept",*self.route(k))
        return self.look(k)
    def route(self,k):return ("mine_supply" if self.where[k][0]==H else "mine_ore","BR-%03d"%self.serial[k])
    def leave(self,k,load=True):
        port,z=self.where[k];n=self.serial[k]
        self.stand(k)
        if load:self.ship(k,"load",*self.route(k))
        if port==H:
            self.pose(k,"",(0,0,-30),serial=n)
            self.pose(k,"",(0,0,-100),serial=n,transfer=True)
        else:
            self.drop(k,z,120,"",n)
            self.drop(k,z,126,"",n,transfer=True)
            self.pose(k,"",(0,0,-130),serial=n)
    def arrive(self,k):
        """False while both pads at Stone Ridge are taken."""
        port,_=self.where[k];n=self.serial[k]
        if port==M:
            self.where[k]=(H,0)
            self.pose(k,serial=n)
            return True
        pad=self.drop(k,180,120,"",n)["clearance"]
        if pad["phase"]!="assigned":return False
        z=pad["offsetZ"]
        self.drop(k,z,30,"",n)
        self.assertEqual("docked",self.drop(k,z,0,M,n)["clearance"]["phase"])
        self.where[k]=(M,z)
        return True
    def unload(self,k,upto=None):
        port=self.where[k][0]
        name,units=("mine_ore",12) if port==H else ("mine_supply",8)
        self.stand(k)
        ack=self.ship(k,"deliver",name,"BR-%03d"%self.serial[k])
        for n in range(4,(upto or units)+1,4):
            self.assertEqual(n,self.stand(k,landed=dict(receipt=ack["receiptId"],upto=n))["landed"])
        return ack
    def ballast(self,k):
        self.serial[k]+=1
        self.stand(k)
        self.call(k,"ballast_clear",serial=self.serial[k])

    def take(self,k,good,n):
        while n:
            row=self.look(k)[good];some=min(n,8)
            self.call(k,"buy",good=good,units=some,revision=row["revision"])
            self.now+=2*some;n-=some
        return self.look(k)[good]

    def build(self):
        """Three residents finish the depot with bought material, as the project's own test does."""
        def put(k,good,n):
            self.take(k,good,n)
            self.call(k,"build_depot",good=good,units=n,revision=self.look(k)["depot"]["revision"])
        put(A,"parts",4);put(B,"parts",2)
        for k,n in ((B,2),(C,4)):
            self.sign(k);self.leave(k);self.now+=LEG
            assert self.arrive(k)
            self.unload(k);put(k,"ore",n)
            self.ballast_home(k)
        assert self.look(D)["depot"]["online"]

    def ballast_home(self,k):
        """Lift off empty. Haven needs no clearance."""
        port,z=self.where[k];n=self.serial[k]
        self.drop(k,z,120,"",n)
        self.pose(k,"",(0,0,-130),serial=n)
        self.where[k]=(H,0)
        self.stand(k)

    def wait(self,shifts):
        self.now+=SHIFT*shifts
        return self.look(D)

    def ledger(self):
        """Every unit that exists, and every promise made about it."""
        sql=self.q.sql
        for port,(feed,need,out) in FEED.items():
            baton=self.q.baton.state() if self.q.baton is not None else (0,)*6
            for good in (feed,out):
                qty,res,cap,*_=self.q.row(port,good)
                booked=sql("SELECT coalesce(sum(units-posted),0) FROM quay_cargo WHERE target=? AND good=? AND phase!='done'",(port,good)).fetchone()[0]
                selling=sql("SELECT coalesce(sum(units-posted),0) FROM tickets WHERE port=? AND good=? AND kind='sell' AND status='open'",(port,good)).fetchone()[0]
                hopper=sql("SELECT coalesce(sum(landed-used),0) FROM relief_lot WHERE port=?",(port,)).fetchone()[0] if good==feed else 0
                if (port,good)==(H,"ore"):hopper+=baton[3]-baton[4]      # landed for the project, not milled yet
                self.assertEqual(res,booked+selling+hopper,(port,good))
                self.assertLessEqual(qty+res,cap)
            claimed=sql("SELECT count(*) FROM relief_shift WHERE port=? AND lot IS NOT NULL",(port,)).fetchone()[0]
            owed=sql("SELECT coalesce(sum(units-used),0) FROM relief_lot WHERE port=? AND phase IN ('due','in')",(port,)).fetchone()[0]
            self.assertEqual(claimed*need,owed,port)
            made=sql("SELECT made FROM quay_counters WHERE port=?",(port,)).fetchone()[0]
            self.assertLessEqual(made,3*sql("SELECT turn FROM quay_clock").fetchone()[0],"more than a line that never stopped")
        for owner,good,held in sql("SELECT pilot,good,held FROM pilot_holdings").fetchall():
            self.assertEqual(held,sql("SELECT count(*) FROM quay_basis WHERE owner=? AND kind=?",(owner,good)).fetchone()[0])
        return self.goods()

    def goods(self):
        """All units of both goods, plus what the recipes used, minus what they made. Constant unless the depot is built."""
        sql=self.q.sql
        total=sum(self.q.row(p,g)[0] for p in (H,M) for g in ("parts","ore"))
        total+=sql("SELECT coalesce(sum(held),0) FROM pilot_holdings").fetchone()[0]
        total+=sql("SELECT coalesce(sum(units-posted),0) FROM quay_cargo WHERE phase!='done'").fetchone()[0]
        total+=sql("SELECT coalesce(sum(units-posted),0) FROM tickets WHERE status='open'").fetchone()[0]
        total+=sql("SELECT coalesce(sum(landed-used),0) FROM relief_lot").fetchone()[0]
        total+=sql("SELECT sum(sent) FROM relief_line").fetchone()[0]
        if self.q.baton is not None:total+=self.q.baton.state()[3]      # in the hopper, or built into the racks
        return total+sql("SELECT sum(spent)-sum(made) FROM quay_counters").fetchone()[0]

    def fly(self,plans,until):
        """Independent pilots on one clock. Each plan yields the seconds until its next step."""
        queue=[(self.now,i,p) for i,p in enumerate(plans)]
        heapq.heapify(queue)
        while queue:
            at,i,plan=heapq.heappop(queue)
            if at>until:continue
            self.now=max(self.now,at)
            try:heapq.heappush(queue,(self.now+next(plan),i,plan))
            except StopIteration:pass
        self.now=until
        self.look(D)

    def freighter(self,k,rest=0,helps=True,log=None,trips=10**9,leg=LEG,ore_only=False):
        """An ordinary hauler. Takes whatever load the two racks allow, and offers it to a call when asked."""
        yield rest
        idle=0
        while trips>0:
            port,other=self.where[k][0],(M if self.where[k][0]==H else H)
            size=8 if port==H else 12
            view=self.look(k)
            loaded=min(view["free"],view["room"])>=size and not (ore_only and port==H)
            if loaded:
                view=self.sign(k)
                offer=view.get("relief",{}).get("haul")
                if helps and offer:
                    self.call(k,"relief_haul",**self.quote(offer))
            elif port==H and self.q.row(M,"ore")[0]>=12:self.ballast(k)
            elif port==H or idle<3:
                idle+=1
                yield SHIFT
                continue
            idle=0      # from Stone Ridge an empty ship simply goes home
            self.leave(k,loaded)
            yield leg
            while not self.arrive(k):yield 5
            if loaded:
                self.unload(k)
                if log is not None:log.append((self.turn(),k,self.where[k][0]))
            trips-=1
            yield 60      # ground time
