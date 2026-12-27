"""Exercise the real lane transaction at four handover boundaries.
Only synthetic identities, temporary SQLite databases and stepped travel.
"""
import unittest
import test_joint as jt
import test_relief_release as rr
import relief_world as rw

A,B,C,H,M = jt.A,jt.B,jt.C,jt.H,jt.M


def inspect(t, view, expected):
    card=view["handover"]
    t.assertEqual(tuple(card[k] for k in ("waiting","moving","posted","settled")),expected)
    t.assertEqual(sum(expected[:3]),card["units"])
    t.assertLessEqual(expected[3],card["units"])
    return card


class ReturnDuty(jt.MarketCase):
    def book(self, single=False):
        self.ship(A,"accept")
        self.pose(A,stage="loading",work=dict(boat="BR-001",bins=[0]*5,step=0))
        self.pose(B,work={})
        self.act(A,"hire-seat","hire" if single else "through",job="BR-001")
        row=self.board(B)["crew"]["jobs"][0]
        self.assertNotIn("handover",row)
        self.assertNotIn("job",row)
        return dict(number=row["number"],revision=row["revision"])

    def active(self,pilot=A,port=H):
        return self.board(pilot,port)["crew"]["active"]

    def ticket(self,seat):
        return dict(number=seat["number"],revision=seat["revision"],
                    seenPosted=seat["handover"]["posted"])

    def totals(self):
        return self.q.sql("SELECT balance FROM quay_accounts WHERE pilot LIKE '%@haven' ORDER BY balance").fetchall()

    def ledger(self):
        return (self.q.sql("SELECT job,units,phase,posted FROM quay_cargo ORDER BY job").fetchall(),
                self.q.row(H,"parts")[:2],self.q.row(M,"parts")[:2],
                self.q.sql("SELECT count(*),sum(reward) FROM freight_receipts").fetchone())

    def exit_twice(self,pilot,port,action,stamp,cold):
        initial=self.ledger()
        def attempt(op,expect=200):
            return self.act(pilot,op,action,expect,port,**stamp)
        self.assertFalse(attempt("give-once")["duplicate"])
        self.assertTrue(attempt("give-once")["duplicate"])
        attempt("give-again",409)
        self.assertEqual(initial,self.ledger())
        self.restart()
        self.pose(B,work={})
        if cold:self.drop(A,0,0,M)
        else:self.pose(A)
        self.assertTrue(attempt("give-once")["duplicate"])
        attempt("new-after",409)
        self.assertEqual(initial,self.ledger())
        self.assertNotIn("active",self.board(pilot,port)["crew"])

    def check_cost(self,card,back,kept):
        self.assertEqual((card["refund"],card["retained"]),(back,kept))
        self.assertEqual(card["refund"]+card["retained"],80)

    def test_first_of_two_pallets_excludes_other_bays(self):
        # Exercise a verified return load. A private stack in bay 04 must
        # never turn into this job's already signed cargo.
        self.freight_leg(1,30)
        self.drop(A,0,0,M,serial=2)
        self.ship(A,"accept","mine_ore","BR-002")
        self.ship(A,"load","mine_ore","BR-002")
        pilot=self.g.receipts.pilot_id(A)
        marks=[(2,2,12,8,[0,0,0,8,0],(4,8,0,0)),
               (2,3,4,0,[8,0,0,8,0],(4,8,0,0)),
               (1,2,4,4,[8,0,0,8,0],(0,12,0,0))]
        for legs,step,left,cart,bins,totals in marks:
            pose=dict(serial=2,vessel="kestrel_k01",flight=dict(dock=M),stage="loading")
            sample=dict(boat="BR-002",bins=bins,step=step,limits=[8,8,0,8,0],capacity=24,
                        deck=True,carrying=cart,travel=[legs,step,7420000,0,left,0,0])
            self.q.watch.heartbeat(pilot,M,pose,sample)
            bill=self.q.watch.handover(pilot,"BR-002",12,M,H,"aboard",0)
            inspect(self,dict(handover=bill),totals)
            self.assertEqual(bill["cart"],cart)
        self.q.watch.heartbeat(pilot,M,pose,{**sample,"travel":None})
        split=self.q.watch.handover(pilot,"BR-002",12,M,H,"aboard",0)
        self.assertTrue(split["unsplit"])
        self.assertNotIn("cart",split)
        self.assertEqual(self.ledger()[0][-1],("BR-002",12,"aboard",0))

    def test_open_retract_and_cold_replay(self):
        self.book()
        seat=self.active()
        self.check_cost(inspect(self,seat,(8,0,0,0)),80,0)
        self.exit_twice(A,H,"cancel",self.ticket(seat),False)
        self.assertEqual(self.board(A)["parts"]["pilot_balance"],600)
        self.ship(A,"load")
        self.assertEqual(self.q.sql("SELECT phase FROM quay_cargo").fetchone(),("aboard",))

    def test_already_on_fork_only_returns_tail(self):
        offer=self.book()
        self.act(B,"seat-joining","join",**offer)
        before=self.ticket(self.active(B))
        self.ship(A,"load")
        jt.Market.negotiate(self,A)
        self.seq[A]+=1
        f=dict(pos=[0.,0.,0.],dock=H,yaw=0,pitch=0)
        data=dict(visible=False,frame=H,flight=f,pos=f["pos"],speed=0,
                  q=[0,0,0,1],stage="rendezvous",serial=1,vessel="kestrel_k01")
        work=dict(boat="BR-001",bins=[0,0,0,0,0],step=2,limits=[8,8,0,8,0],
                  deck=True,capacity=24,carrying=8,travel=[1,2,8000000,0,8,0,0])
        self.send(A,"position",seq=self.seq[A],pose=data,work=work)
        self.act(B,"old-before","release",409,**before)
        seat=self.active(B)
        card=inspect(self,seat,(0,8,0,0))
        self.assertEqual(card["cart"],8)
        self.check_cost(card,40,40)
        self.exit_twice(B,H,"release",self.ticket(seat),False)
        self.assertEqual(self.totals(),[(560,),(640,)])
        self.assertEqual(self.q.sql("SELECT phase FROM quay_cargo").fetchone(),("aboard",))

    def test_load_only_prior_fee_kept(self):
        offer=self.book(True)
        self.act(B,"one-only","join",**offer)
        self.ship(A,"load")
        seat=self.active()
        card=seat["handover"]
        self.assertEqual((card["refund"],card["retained"]),(0,40))
        self.exit_twice(A,H,"release",self.ticket(seat),False)
        self.assertEqual(self.board(A)["parts"]["pilot_balance"],560)
        self.assertEqual(self.board(B)["parts"]["pilot_balance"],640)

    def test_signed_before_actual_receipt(self):
        jt.Market.through(self)
        uid=jt.Market.receive_through(self)
        seat=self.active(A,M)
        self.check_cost(inspect(self,seat,(0,8,0,8)),40,40)
        self.exit_twice(A,M,"release",self.ticket(seat),True)
        self.finish_delivery(uid,40)

    def finish_delivery(self,uid,paid):
        self.assertEqual(self.ship(A,"deliver")["receiptId"],uid)
        seen=0
        for k in (4,0,4,8,8):
            ack=self.drop(A,0,0,M,landed=dict(receipt=uid,upto=k))
            seen=max(k,seen)
            self.assertEqual(ack["landed"],seen)
        self.assertEqual(self.ledger()[0],[("BR-001",8,"done",8)])
        self.assertEqual(self.ledger()[2],(16,0))
        self.assertEqual(self.ledger()[3],(1,1540))
        self.assertEqual(self.board(B)["parts"]["pilot_balance"],600+paid)
        self.assertEqual(self.totals(),[(600-paid,),(600+paid,)])

    def test_partial_post_invalidates_unchanged_seat_then_full(self):
        position=jt.Market.through(self)
        self.act(B,"clear-once","clear",**position)
        uid=jt.Market.receive_through(self)
        old=self.ticket(self.active(A,M))
        self.drop(A,0,0,M,landed=dict(receipt=uid,upto=4))
        before=self.ledger()
        self.act(A,"stale-new","release",409,M,**old)
        seat=self.active(B)
        fresh=self.ticket(seat)
        self.assertEqual(fresh["revision"],old["revision"])
        self.assertEqual((old["seenPosted"],fresh["seenPosted"]),(0,4))
        self.assertEqual(before,self.ledger())
        self.check_cost(inspect(self,seat,(0,4,4,8)),0,80)
        self.act(B,"no-bools","release",400,**dict(fresh,seenPosted=True))
        self.act(B,"no-money","release",400,**dict(fresh,refund=80))
        self.act(C,"not-yours","release",403,**fresh)
        self.exit_twice(B,H,"release",fresh,True)
        self.assertEqual(self.board(B)["parts"]["pilot_balance"],640)
        self.finish_delivery(uid,80)
        self.act(B,"all-done","release",409,**fresh)

    def test_stale_continue_without_return(self):
        position=jt.Market.through(self)
        self.act(B,"clear-once","clear",**position)
        uid=jt.Market.receive_through(self)
        old=self.ticket(self.active(B))
        self.drop(A,0,0,M,landed=dict(receipt=uid,upto=4))
        for op in ("outdated1","outdated2"):
            self.act(B,op,"release",409,**old)
        self.restart();self.pose(B,work={});self.drop(A,0,0,M)
        self.assertTrue(self.active(B)["cleared"])
        self.finish_delivery(uid,80)
        self.assertNotIn("active",self.board(B)["crew"])


class ShiftHandback(unittest.TestCase):
    def test_separate_production_and_12u_freight(self):
        t=rr.GiveWay("runTest")
        self.addCleanup(t.doCleanups)
        t.setUp()
        w=t.w
        key=rw.A
        offer=t.quote()
        self.assertNotIn("handover",w.look(rw.D)["relief"])
        inspect(self,w.look(key)["relief"],(12,0,0,0))
        w.leave(key);w.now+=rw.LEG
        self.assertTrue(w.arrive(key))
        ticket=w.unload(key,8)
        self.assertEqual(ticket["net"],1827)
        for n in range(2):
            bill=inspect(self,w.look(key)["relief"],(0,4,8,12))
            self.assertEqual(bill["lot"],offer["lot"])
            w.call(key,"relief_release",expect=409,**offer)
            self.assertNotIn("release",w.look(key)["relief"])
            self.assertEqual(w.ship(key,"deliver","mine_ore",bill["job"]),ticket)
            w.restart();w.stand(key)
        w.stand(key,landed=dict(receipt=ticket["receiptId"],upto=12))
        inspect(self,w.look(key)["relief"],(0,0,12,12))
        w.ledger()


if __name__=="__main__":unittest.main()
