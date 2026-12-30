"""Checks against the real fixed-price order, delivery, arrival journal and project."""
import unittest

from test_baton import World, A, B, C, H, M, LEG, NEED, QUOTA, RATE, BUDGET, EXTRA


class ProjectBooks(unittest.TestCase):
    def fresh(self):
        w=World().start()
        self.addCleanup(w.doCleanups)
        return w

    def test_no_retroactive_claim_after_flying_or_payment(self):
        w=self.fresh()
        w.fly_empty(A,B)
        w.pick(A,NEED)
        offer=w.sign(B)["baton"]["haul"]
        w.leave(B)
        w.now+=LEG
        w.arrive(B)
        for paid in (False,True):
            if paid:
                delivered=w.ship(B,"deliver","mine_ore",offer["job"])
            self.assertNotIn("haul",w.view(B))
            before=w.tables()
            w.call(B,"baton_haul",403,job=offer["job"],units=offer["units"])
            self.assertEqual(w.tables(),before)
        for n in (4,8,12):
            self.assertEqual(w.stand(B,landed=dict(receipt=delivered["receiptId"],upto=n))["landed"],n)
        self.assertEqual(w.totals()[:3],(NEED,0,0))
        self.assertEqual(w.view(B)["mine"]["paid"],0)

    def test_rich_core_only_earns_remaining_share(self):
        w=self.fresh()
        w.fly_empty(A)
        self.assertEqual(w.pick(A,8),8)
        self.assertEqual(w.haul(A),8)
        w.mill(A,6)
        w.stay(3,A)
        w.ballast(A)
        w.leave(A,False)
        w.now+=LEG
        self.assertTrue(w.arrive(A))
        self.assertEqual(w.view(A)["left"],2)
        units,site,line=w.good_bores()[0]
        self.assertEqual(units,8)
        before=w.money(A,M)
        w.drill(A,site,line)
        state=w.view(A)
        paid=state["mine"]
        self.assertEqual(sum(paid[s] for s in RATE),QUOTA)
        self.assertEqual(w.money(A,M)-before,2*RATE["pick"])
        core,=[v for v in state["rigs"][site]["cores"] if v["line"]==line]
        self.assertEqual((core["credited"],core["units"]),(2,8))
        self.assertEqual(state["left"],0)
        w.drill(A,*w.good_bores()[0][1:],409)

    def test_landing_receipt_tracks_physical_split_only_once(self):
        w=self.fresh()
        opening=w.goods()
        w.fly_empty(A,B)
        self.assertEqual(w.pick(A,8),8)
        self.assertEqual(w.claim_ore(B),8)
        w.leave(B)
        w.now+=LEG
        self.assertTrue(w.arrive(B))
        note=w.unload(B,4)
        def history(owner,mine=True):
            return w.q.arrivals.page(w.id(owner),H,dict(before=0,mine=mine))["entries"]
        current=history(B)[0]
        self.assertEqual((current["qty"],current["workshop"],current["before"],current["after"]),
                         (4,4,current["before"],current["before"]))
        first=current["ticket"]
        before=w.totals()
        self.assertEqual(before[:3],(8,4,0))
        w.restart()
        w.stand(B)
        def stamp(n):
            return w.stand(B,landed=dict(receipt=note["receiptId"],upto=n))["landed"]
        self.assertEqual(stamp(4),4)
        self.assertEqual(w.totals(),before)
        self.assertEqual(stamp(8),8)
        self.assertEqual(stamp(12),12)
        self.assertEqual(stamp(8),12)
        self.assertEqual(stamp(12),12)
        items=[e for e in history(B) if e["ticket"]==first]
        self.assertEqual([(r["qty"],r["workshop"],r["total"],r["after"]-r["before"])for r in items],
                         [(4,0,12,4),(4,4,12,0),(4,4,12,0)])
        self.assertEqual(w.totals()[:3],(8,8,0))
        self.assertEqual(w.view(B)["mine"]["paid"],8*RATE["haul"])
        self.assertFalse(any(r["mine"] for r in history(C,False) if r["ticket"]==first))
        self.assertEqual(w.ledger(),opening)

    def test_last_pair_is_shared_without_rounding_up_even_across_restart(self):
        w=self.fresh()
        start=w.goods()
        opening=(w.q.row(M,"parts")[2],w.q.row(H,"ore")[2])
        w.fly_empty(A,B)
        w.drill(A,1,7)
        self.assertEqual(w.view(A)["mine"]["pick"],5)
        self.assertEqual(w.pick(B,19),19)
        w.ballast_home(A)
        w.ballast_home(B)
        for _ in range(2):
            w.fly_empty(C)
            self.assertEqual(w.haul(C),12)
        for pilot,n in [(A,12),(A,6),(B,4)]:
            w.mill(pilot,n)
            w.stay(3,pilot)
        self.assertEqual(w.totals(),(24,24,22,60,None))
        self.assertEqual([w.view(k)["bench"] for k in (A,B,C)],[1,1,0])
        w.mill(A,1)
        w.stay(1,A)
        self.assertEqual(w.totals(),(24,24,23,30,None))
        self.assertEqual((w.q.row(M,"parts")[2],w.q.row(H,"ore")[2]),opening)
        w.restart()
        w.stand(B)
        self.assertEqual(w.view(B)["bench"],1)
        w.mill(B,1)
        w.stay(1,B)
        end=w.totals()
        self.assertEqual(end[:4],(24,24,24,0))
        self.assertIsNotNone(end[4])
        w.restart()
        w.stay(3,A,B,C)
        self.assertEqual(w.totals(),end)
        self.assertEqual((w.q.row(M,"parts")[2],w.q.row(H,"ore")[2]),tuple(x+EXTRA for x in opening))
        self.assertEqual(sum(w.view(k)["mine"]["paid"] for k in (A,B,C)),BUDGET)
        self.assertEqual(w.ledger(),start)

    def test_unpaired_landing_needs_new_ore_before_a_second_pair(self):
        w=self.fresh()
        saved=w.goods()
        w.fly_empty(A,B)
        w.drill(A,1,7)
        self.assertEqual(w.haul(B),5)
        w.mill(C,4)
        w.stay(1,C)
        self.assertEqual(w.totals()[:3],(5,5,4))
        self.assertEqual(w.view(C)["bench"],0)
        before=w.tables()
        w.mill(C,1,400)
        w.mill(C,2,409)
        self.assertEqual(w.tables(),before)
        w.drill(A,2,3)
        w.fly_empty(B)
        self.assertEqual(w.claim_ore(B),5)
        self.assertEqual(w.view(C)["bench"],0)
        w.leave(B)
        w.now+=LEG
        self.assertTrue(w.arrive(B))
        w.unload(B)
        self.assertEqual(w.view(C)["bench"],6)
        w.mill(C,6)
        w.stay(2,C)
        self.assertEqual(w.totals()[:3],(10,10,10))
        self.assertEqual(w.ledger(),saved)

    def test_invalid_release_does_not_move_a_paid_batch(self):
        w=self.fresh()
        w.fly_empty(A)
        w.pick(A,8)
        counts=w.tables()
        for value in (False,0,-1,2**64):
            w.call(A,"baton_release",400,claim=value)
        self.assertEqual(counts,w.tables())


def load_tests(loader,tests,pattern):
    return loader.loadTestsFromTestCase(ProjectBooks)


if __name__=="__main__":
    unittest.main()
