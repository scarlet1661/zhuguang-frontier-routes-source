"""A freight reservation must survive loss of the cockpit, not gain a second shift."""
import unittest
import relief_world
from relief_world import A,B,H,M,SHIFT


class FreightClock(unittest.TestCase):
    def setUp(self):
        w=self.w=relief_world.World().start()
        self.addCleanup(w.doCleanups)
        w.wait(62)
        self.offer=w.sign(A)["relief"]["haul"]
        w.call(A,"relief_haul",**w.quote(self.offer))
        board=w.look(A)
        own=board["relief"]["freight"]
        self.deadline=w.now+board["remaining"]+(own["left"]-1)*SHIFT
        self.item=dict(job=own["job"],port=M)

    def again(self,key=A,**extra):
        w=self.w
        before=w.q.sql("SELECT epoch,turn FROM quay_clock").fetchone()
        status,out=w.g.handle("/v1/lane/join",dict(quay=1,**extra),key)
        self.assertEqual(status,200)
        self.assertEqual(before,w.q.sql("SELECT epoch,turn FROM quay_clock").fetchone())
        w.session[key],w.seq[key]=out["session"],0
        return out

    def test_readout_belongs_only_to_the_signed_pilot(self):
        for opt in ({},{"dueRev":True},{"dueRev":"1"},{"dueRev":2}):
            self.assertNotIn("dueClock",self.again(**opt))
        self.assertEqual(self.again(B,dueRev=1,pilot=A)["dueClock"],{})
        self.assertEqual(self.again(dueRev=1)["dueClock"],dict(self.item,seconds=self.deadline-self.w.now))

    def test_one_deadline_in_motion_after_rejoin_or_server_restart(self):
        w=self.w
        w.leave(A)
        for remaining in [330,270,270,1]:
            w.now=self.deadline-remaining
            if remaining==1:w.restart()
            self.assertEqual(self.again(dueRev=1)["dueClock"],dict(self.item,seconds=remaining))
        # The booked load is due on disk until production next advances.
        w.now+=1
        self.assertEqual(self.again(dueRev=1)["dueClock"],{})
        self.assertEqual(self.again(dueRev=1)["dueEnded"],dict(self.item,seconds=0))
        self.assertNotIn("dueEnded",self.again(B,dueRev=1))
        w.now+=60
        self.assertEqual(self.again(dueRev=1)["dueClock"],{})
        self.assertEqual(self.again(dueRev=1)["dueEnded"],dict(self.item,seconds=0))
        self.assertTrue(w.arrive(A))
        self.assertEqual(w.unload(A)["net"],1540)
        self.assertNotIn("dueEnded",self.again(dueRev=1))
        self.assertEqual(self.again(dueRev=1)["dueClock"],{})

    def test_release_drops_clock_but_not_the_order(self):
        w=self.w
        offer=w.q.relief.releasable(w.id(A),H)
        self.assertTrue(offer)
        w.call(A,"relief_release",**{key:offer[key] for key in ("job","units","batch","lot")})
        self.assertEqual(self.again(dueRev=1)["dueClock"],{})
        self.assertNotIn("dueEnded",self.again(dueRev=1))
        w.leave(A)
        w.now+=80
        self.assertTrue(w.arrive(A))
        self.assertEqual(w.unload(A)["net"],1540)
        self.assertNotIn("dueEnded",self.again(dueRev=1))


if __name__=="__main__":unittest.main()
