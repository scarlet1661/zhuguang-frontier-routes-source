"""Busy Stone Ridge: real freight ledgers, accelerated positions, same-machine TLS.
The UI protocol never creates a new ship, retargets a save or holds a pad while waiting.
"""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from io import StringIO
import unittest
import test_joint as tj
import test_storage as park
import test_sector as ts
from test_joint import A,B,C,M
from private_room import STORAGE,RoomError
from room_entry import manage_guest


class Busy(park.Routines,tj.MarketCase):
    start=park.Parking.start
    restart=park.Parking.restart
    state=park.Parking.state
    act_as=park.Parking.act_as
    logout=park.Parking.logout

    def inspect(self,k=A):
        return self.act_as(k,dict(action="inspect"))

    def account(self,k=A):
        pilot=self.g.receipts.pilot_id(k)
        return [self.g.db.execute("SELECT * FROM "+tb+" WHERE "+col+"=? ORDER BY rowid",(pilot,)).fetchall()
                for tb,col in (("freight_orders","pilot_id"),("quay_cargo","pilot"),("freight_receipts","pilot_id"))]

    def ready(self):
        snapshot=self.inspect()
        self.assertEqual(snapshot["state"],"ready")
        return dict(action="claim",voyage=snapshot["voyage"],berth=snapshot["berth"])

    def enter(self,where,case):
        a=self.enter_gate(A,True)
        self.assertEqual(a["berth"],"02")
        if where!="approach":
            self.assertTrue(self.drop(A,0,39)["clearance"]["descent"])
        if where=="park":
            self.drop(A,0,0,M)
            self.seat(A,stage="rendezvous")
        self.assertEqual(self.inspect()["state"],dict(approach="approach",final="final",park="held")[where])
        # Occupy the other pad permanently and leave a third craft waiting for this one.
        self.assertEqual(self.land(B)["berth"],"01")
        self.assertEqual(self.enter_gate(C)["phase"],"approach")
        account=self.account()
        self.assertTrue(account[0] and account[1] and not account[2])
        old_session=self.session[A]
        self.now+=12 if case=="short" else 120
        if case=="restart":
            self.start()
            self.connect(B);self.connect(C)
            self.now+=29
            self.assertEqual(self.drop(C,180,120)["clearance"]["phase"],"approach")
            self.now+=1
        # The test clock advances without a heartbeat from A.
        waiting=self.drop(C,180,120)["clearance"]
        expired=where=="approach" and case!="short"
        if expired:
            self.assertEqual(waiting["berth"],"02")
            for i in range(2):
                self.assertEqual(self.inspect(),dict(state="taken",berth="02",voyage=a["voyage"]))
            self.assertEqual(self.state(A)["lostPad"],"02")
            self.assertTrue(self.state(A)["taken"])
            if case=="restart":
                self.start()
                self.connect(C);self.connect(B)
                self.assertEqual(self.inspect()["state"],"taken")
        else:
            self.assertEqual(waiting["phase"],"approach")
        back=self.connect(A)
        self.assertEqual(back["voyage"],a["voyage"])
        self.assertEqual(back["berth"],"" if expired else "02")
        self.assertEqual(self.account(),account)
        code,raw=self.g.handle("/v1/lane/position",dict(session=old_session,seq=500,pose=None),A)
        self.assertEqual((code,raw["error"]),(409,"session-replaced"))
        if expired:
            self.assertEqual(self.drop(A,180,120)["clearance"]["phase"],"approach")
            self.drop(C,0,38);self.drop(C,0,0,M);self.seat(C)
            self.assertTrue(self.act_as(C,self.logout(C))["stored"])
            self.assertEqual(self.inspect()["state"],"expired")
            back=self.drop(A,180,120)["clearance"]
            self.assertEqual(back["berth"],"02")
        if where!="park":
            self.drop(A,0,28)
            self.assertEqual(self.drop(A,0,0,M)["clearance"]["phase"],"docked")
        self.seat(A,stage="rendezvous")
        self.assertEqual(self.account(),account)
        self.assertEqual(self.inspect()["state"],"held")
        self.assertEqual(self.g.db.execute("SELECT count(*),count(distinct berth) FROM lane_voyages "
                         "WHERE phase in ('assigned','docked')").fetchone(),(2,2))
        receipt=self.ship(A,"deliver")["receiptId"]
        self.drop(A,0,0,M,landed=dict(receipt=receipt,upto=8))
        self.seat(A,stage="settled")
        self.assertEqual(self.ship(A,"deliver")["receiptId"],receipt)
        self.assertEqual(len(self.account()[2]),1)
        self.assertEqual(self.board(A,M)["receipt"],8)
        self.assertIsNone(self.drop(A,0,120)["clearance"])
        self.assertIsNone(self.state(A))
        self.assertEqual(self.inspect(),{"state":"none"})

    def test_store_wait_claim_and_race(self):
        self.land(A,True)
        receipt=self.ship(A,"deliver")["receiptId"]
        self.drop(A,0,0,M,landed=dict(receipt=receipt,upto=8))
        self.seat(A,stage="settled")
        self.assertTrue(self.act_as(A,self.logout(A))["stored"])
        claim=self.ready()
        book=self.account()
        start=self.g.db.total_changes
        for _ in range(12):self.assertEqual(self.ready(),claim)
        self.assertEqual(self.g.db.total_changes,start)
        self.land(B)
        self.act_as(A,claim,409)
        self.assertEqual(self.inspect()["state"],"busy")
        self.start();self.connect(B)
        self.assertEqual(self.inspect()["state"],"busy")
        self.seat(B)
        self.assertTrue(self.act_as(B,self.logout(B))["stored"])
        self.act_as(A,dict(claim,berth="01"),409)
        self.act_as(A,dict(claim,voyage="1"*32),409)
        self.act_as(B,claim,409)
        self.act_as(A,dict(action="inspect",pilot=B),400)
        self.assertEqual(self.ready(),claim)
        with ThreadPoolExecutor(max_workers=2) as pool:
            replies=list(pool.map(lambda _:self.g.handle(STORAGE,claim,A),range(2)))
        self.assertEqual(sorted(c for c,_ in replies),[200,409])
        key=next(res['token'] for c,res in replies if c==200)
        self.assertEqual(self.connect(A)["voyage"],claim["voyage"])
        self.act_as(A,dict(action="cancel",token=key),409)
        self.assertEqual(self.account(),book)
        self.seat(A,stage="settled")
        self.assertIsNone(self.drop(A,0,120)["clearance"])

for stop in ("park","approach","final"):
    for duration in ("short","long","restart"):
        setattr(Busy,"test_"+stop+"_"+duration,lambda self,p=stop,c=duration:self.enter(p,c))


class Launcher(park.Routines,tj.MarketCase):
    setUp=ts.Sector.setUp
    authority=ts.Sector.authority
    enter=ts.Sector.enter
    run_app=park.ProductionLauncher.run_app

    def test_cancel_wait_and_recheck_real_local_gateway(self):
        def first():self.connect(A);self.land(A)
        self.assertEqual(self.run_app(A,"1",first),["READY -","PARK 02"])
        self.enter(B,2);self.land(B)
        def check(lines,spawn=None,observe=None):
            events=[]
            def report(v):
                events.append(v)
                if observe:observe(v)
            @contextmanager
            def game(root,port,profile):
                self.assertIsNotNone(spawn)
                owner=(profile/"lane-pilot.key").read_text("ascii")
                self.g.people[A]=(None,port,owner)
                spawn()
                class Child:
                    def wait(self,timeout):return 0
                yield Child()
            manage_guest(self.path,ts.REV,self.code,StringIO(lines),report,start=game,slot="1")
            return events
        self.assertEqual(check("CHECK\nCHECK\nBACK\n"),["READY -","PAD BUSY 02","PAD BUSY 02","BACK"])
        self.assertEqual(check("CHECK\nBOARD\n"),["READY -","PAD BUSY 02","BACK"])
        self.assertEqual(self.g.people[B][0].after_play(True),"02")
        self.assertEqual(check("CHECK\nBACK\n"),["READY -","PAD READY 02","BACK"])
        def race(event):
            if event=="PAD READY 02":
                v=self.g.people[B][0];v.before_play();self.connect(B);self.seat(B)
        self.assertEqual(check("CHECK\nBOARD\nBACK\n",observe=race),["READY -","PAD READY 02","PAD BUSY 02","BACK"])
        self.assertEqual(self.g.people[B][0].after_play(True),"02")
        def fail():raise OSError("failed start")
        with self.assertRaisesRegex(RoomError,"client"):check("CHECK\nBOARD\n",fail)
        def play():
            self.assertEqual(self.connect(A)["berth"],"02")
            self.seat(A)
        self.assertEqual(check("CHECK\nBOARD\n",play),["READY -","PAD READY 02","BOARD 02","PARK 02"])

if __name__=="__main__":unittest.main()
