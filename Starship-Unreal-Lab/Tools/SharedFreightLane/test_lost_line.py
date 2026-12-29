"""The line breaks as a ship leaves its berth, or for the whole jump.

The port has let the ship go and has not seen it since. Session, permit and
gate entry may all be gone when the next position arrives. The load aboard
still has to get there, once.
"""
import unittest
import test_haven_shelves,test_traffic
from test_joint import MarketCase,A,B,C,H,M,PAD
from district_channel import OUTSIDE,RESTART
D="d4"*16


class LostLine(MarketCase):
    restart=test_haven_shelves.Approaches.restart
    call=test_haven_shelves.Approaches.call
    depart=test_haven_shelves.Approaches.depart
    connect=test_haven_shelves.Approaches.connect
    at=test_traffic.Terminal.at
    land=test_traffic.Terminal.land

    def send(self,k,path,*code,**kw):
        if path=="position" and kw.get("pose"):
            p=kw["pose"]
            p.update(vessel="kestrel_k01",legDown=bool(p["flight"]["dock"]),approachRev=1)
        return super().send(k,path,*code,**kw)

    def out(self,k,z,**more):
        return self.pose(k,"",(0,0,z),**more)

    def gate(self,k):
        return self.g.db.execute("SELECT phase FROM district_haven WHERE pilot=?",(self.g.receipts.pilot_id(k),)).fetchone()

    def neighbour(self):
        self.assertEqual(self.connect(D)["homePier"],1)
        self.pose(D)

    def book(self,k=A):
        for phase in ("accept","load"):self.ship(k,phase)

    def books(self):
        db=self.g.db
        return (db.execute("SELECT order_id,status FROM freight_orders").fetchall(),
                db.execute("SELECT count(*),coalesce(sum(reward),0) FROM freight_receipts").fetchone(),
                db.execute("SELECT job,units,phase,posted FROM quay_cargo").fetchall(),
                self.q.row(H,"parts")[:2],self.q.row(M,"parts")[:2])

    def land_and_deliver(self,k,slot):
        x,y,z=self.g.berths.fix(slot)
        for _ in range(3):
            berth=self.pose(k,"",(PAD[0]+x,PAD[1]+y,PAD[2]+z),M)["clearance"]
        self.assertEqual(berth["phase"],"assigned")
        self.touch_down_and_deliver(k,berth)

    def touch_down_and_deliver(self,k,berth):
        self.assertTrue(self.drop(k,berth["offsetZ"],30)["clearance"]["descent"])
        self.assertEqual(self.drop(k,berth["offsetZ"],0,M)["clearance"]["phase"],"docked")
        self.assertEqual(self.books()[1:3],((0,0),[("BR-001",8,"aboard",0)]))
        ticket=self.ship(k,"deliver")
        for _ in range(3):self.assertEqual(self.ship(k,"deliver"),ticket)
        for upto in (4,8,8):
            self.drop(k,berth["offsetZ"],0,M,landed=dict(receipt=ticket["receiptId"],upto=upto))
        self.assertEqual(self.books(),([("BR-001","delivered")],(1,1540),[("BR-001",8,"done",8)],(24,0),(16,0)))

    # -- leaving the berth
    def test_known_again_outside_and_never_at_the_sill(self):
        for lost in ("session","server","both, much later"):
            with self.subTest(lost=lost):
                grant=self.call(A)["grant"]
                if lost!="session":self.restart()
                if lost.endswith("later"):self.now+=86400
                self.connect(A)
                for z in (-1,-20,1-OUTSIDE):self.depart(A,grant,z,expect=422)
                self.assertEqual(self.out(A,-OUTSIDE)["havenExit"]["phase"],"clearing")
                self.out(A,-80)
                self.assertIsNone(self.gate(A))
                self.pose(A)

    def test_departure_only_recovers_the_permitted_flight_once(self):
        self.book()
        self.call(A)
        self.restart()
        self.now+=100
        self.out(A,-100,serial=2,expect=422)
        self.assertEqual(self.g.db.execute("SELECT phase FROM lane_voyages").fetchall(),[("cleared",)])
        self.assertEqual(self.out(A,-100)["clearance"]["phase"],"departed")
        self.assertEqual(self.g.db.execute("SELECT count(*) FROM district_leave").fetchone(),(0,))

    def test_another_ship_cannot_reuse_the_departure(self):
        self.book()
        self.call(A)
        before=self.books()
        self.restart()
        self.now+=100
        # A different, otherwise valid hull on the same account and flight.
        f=dict(pos=[0,0,-100],dock="",yaw=0,pitch=0)
        pose=dict(frame=H,flight=f,pos=f['pos'],speed=0,q=[0,0,0,1],stage="available",
                  serial=1,visible=True,vessel="snowowl_c03",motion=[0]*6,approachRev=1)
        self.seq[A]+=1
        failure=MarketCase.send(self,A,"position",422,pose=pose,seq=self.seq[A])
        self.assertEqual(failure["error"],"haven-authorization")
        self.assertEqual(self.books(),before)
        self.assertEqual(self.out(A,-100)["clearance"]["phase"],"departed")

    def test_entry_given_to_the_next_ship_meanwhile(self):
        self.neighbour()
        self.call(A)
        self.now+=RESTART+1
        self.assertEqual(self.call(D)["phase"],"granted")
        self.assertIsNone(self.gate(A))
        self.connect(A)
        self.out(A,-OUTSIDE)
        # In sight again, so the door behind it closes until it is well away.
        self.assertEqual(self.call(D)["phase"],"queued")
        self.out(A,-170)
        self.assertEqual(self.call(D)["phase"],"granted")

    def test_nobody_is_out_who_was_not_let_go(self):
        self.neighbour()
        self.call(A)
        self.assertEqual(self.call(D)["phase"],"queued")
        for k in (B,D):
            self.connect(k)
            for z in (-1,-OUTSIDE,-300):self.out(k,z,expect=422)
            self.out(k,-100,transfer=True,expect=422)
            self.drop(k,180,120,expect=422)
            self.drop(k,0,0,M,expect=422)

    def test_leave_ends_in_the_berth(self):
        self.call(A)
        self.pose(A)                          # called off
        self.connect(A)
        self.out(A,-OUTSIDE,expect=422)
        self.depart(A,self.call(A)["grant"],-2)
        self.out(A,-80)
        self.pose(A)                          # been away, back again
        self.connect(A)
        self.out(A,-OUTSIDE,expect=422)
        self.neighbour()
        self.call(A)
        self.pose(D,"",(0,0,-130),expect=422)
        self.g.db.execute("DELETE FROM pilots WHERE id=?",(self.g.receipts.pilot_id(D),))
        self.g.db.commit()
        self.connect(D)
        self.pose(D,"",(0,0,-130))            # somebody comes in, the permit is taken back
        self.assertEqual(self.call(A)["phase"],"queued")
        self.connect(A)
        self.out(A,-OUTSIDE,expect=422)

    def test_failed_write_keeps_the_leave(self):
        self.call(A)
        self.connect(A)
        db=self.g.db
        db.execute("""CREATE TRIGGER lose BEFORE INSERT ON pilots
                      BEGIN SELECT RAISE(ABORT,'no space'); END""")
        self.out(A,-OUTSIDE,expect=503)
        self.assertEqual(self.gate(A),("granted",))
        db.execute("DROP TRIGGER lose")
        self.assertEqual(self.out(A,-OUTSIDE)["havenExit"]["phase"],"clearing")

    def test_ship_already_stuck_in_an_older_world(self):
        self.book()
        self.call(A)
        self.g.db.execute("DROP TABLE district_leave")
        self.g.db.commit()
        self.restart()
        self.assertEqual(self.out(A,-69.8)["clearance"]["phase"],"departed")

    # -- the goods
    def test_load_arrives_once_when_the_line_broke_at_the_berth(self):
        self.book()
        self.call(A)
        before=self.books()
        self.restart()
        self.now+=100
        self.out(A,-1,expect=422)
        way=self.out(A,-69.8)["clearance"]
        self.assertEqual((way["phase"],self.books()),("departed",before))
        self.out(A,-100,transfer=True)
        self.land_and_deliver(A,way["approachSlot"])

    def test_load_arrives_once_when_the_whole_jump_went_unseen(self):
        self.book()
        self.depart(A,self.call(A)["grant"],-2)
        way=self.out(A,-99)["clearance"]
        self.assertEqual(way["phase"],"departed")
        self.restart()
        self.now+=100
        self.land_and_deliver(A,way["approachSlot"])

    def test_flown_by_hand_and_seen_again_only_at_the_mine(self):
        # No shelf was filed then. The ship comes out on the middle line.
        self.book()
        self.call(A)
        self.restart()
        self.now+=100
        # To say it stands on the pad is not a landing.
        self.assertEqual(self.drop(A,0,0,M)["clearance"]["phase"],"departed")
        self.ship(A,"deliver",expect=409)
        self.assertEqual(self.drop(A,300,120)["clearance"]["phase"],"in-transit")
        self.assertEqual(self.drop(A,300,120)["clearance"]["phase"],"assigned")
        berth=self.drop(A,300,120)["clearance"]
        self.assertTrue(berth["locked"])
        self.touch_down_and_deliver(A,berth)

    def test_unseen_ship_does_not_keep_the_others_from_leaving(self):
        pads=[]
        for k in B,C:
            self.act(k,"passage-1","ballast_clear",serial=1)
            shelf=self.g.berths.fix(self.depart(k,self.call(k)["grant"],-99)["clearance"]["approachSlot"])
            for _ in range(2):self.at(k,shelf)
            pads.append(self.land(k,shelf))
        self.book()
        self.call(A)
        self.connect(A)
        for _ in range(2):wait=self.at(A,(0,120,300))
        self.assertEqual((wait["phase"],wait["queue"]),("approach",1))
        self.assertFalse(self.drop(B,pads[0],0)["clearance"]["launchReady"])
        self.at(A,self.g.berths.fix(wait["approachSlot"]))
        self.assertTrue(self.drop(B,pads[0],0)["clearance"]["launchReady"])

    def test_empty_passage_too(self):
        self.act(A,"passage-1","ballast_clear",serial=1)
        self.call(A)
        self.restart()
        way=self.out(A,-69.8)["clearance"]
        self.restart()
        self.now+=100
        x,y,z=self.g.berths.fix(way["approachSlot"])
        for _ in range(3):
            berth=self.pose(A,"",(PAD[0]+x,PAD[1]+y,PAD[2]+z),M)["clearance"]
        self.assertEqual(berth["phase"],"assigned")


if __name__=="__main__":unittest.main()
