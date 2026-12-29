"""The spectator sees only completed, local make-up runs, never sales or promises."""
import unittest
import relief_world
from relief_world import A, B, D, E, F, H


class PressFromBerth(unittest.TestCase):
    def setUp(self):
        self.w=relief_world.World()
        self.addCleanup(self.w.doCleanups)
        self.w.start(depot=False)

    def read(self, client=F):
        return self.w.pose(client,apronView=H,pressView=True)["apronView"]

    def test_regular_view_does_not_acquire_any_new_fields(self):
        w=self.w
        self.assertNotIn('press',self.read())
        w.build()
        self.assertNotIn('apronView',w.pose(E,pressView=True))
        self.assertNotIn('press',w.drop(A,210,120,apronView=True,pressView=True)['apronView'])
        for malformed in (0,1,'yes',{},[True]):
            self.assertNotIn('press',w.pose(F,apronView=H,pressView=malformed)['apronView'])
        self.assertNotIn('press',w.pose(F,apronView=H)['apronView'])
        self.assertEqual(self.read()['press'],dict(fed=0,made=0,kept=0,full=False))

    def prepare(self):
        w=self.w
        w.build()
        w.take(E,'ore',4)
        w.wait(40)
        n=next(c['number'] for c in w.look(E)['relief']['calls'] if c['port']==H)
        w.call(E,'relief_stock',batch=n,units=4)
        v=self.read()
        self.assertEqual(v["relief"]["calls"][0]['ready'],4)
        self.assertEqual(v['press'],dict(fed=0,made=0,kept=0,full=False))
        return v['shift']

    def test_private_return_not_in_public_delta(self):
        w=self.w
        before=self.prepare()
        w.wait(1)
        v=self.read()
        self.assertEqual(v['shift'],before+1)
        mark=dict(fed=4,made=6,kept=6,full=False)
        self.assertEqual(v['press'],mark)
        self.assertEqual(w.look(E)['parts']['held'],6)
        for k in (B,D,E,F):
            self.assertEqual(self.read(k)['press'],mark)
        w.restart()
        self.assertEqual(self.read()['press'],mark)
        w.wait(1)
        self.assertEqual(self.read()['press'],dict(fed=0,made=0,kept=0,full=False))
        w.ledger()

    def test_outbound_or_full_storage_is_not_a_new_batch(self):
        w=self.w
        self.prepare()
        n,res,cap,*_=w.q.row(H,'parts')
        w.q.change(H,'parts',cap-res-n)
        # No room for a set, so even a running intake must stop.
        v=self.read()
        self.assertEqual(v['press'],dict(fed=0,made=0,kept=0,full=True))
        self.assertEqual(v['relief']['calls'][0]['ready'],4)
        w.wait(1)
        v=self.read()
        self.assertEqual(v['press']['made'],0)
        self.assertEqual(w.look(E)['parts']['held'],0)
        self.assertEqual(v['relief']['calls'][0]['ready'],4)
        w.q.change(H,'parts',-10)
        self.assertFalse(self.read()['press']['full'])
        w.wait(1)
        self.assertEqual(self.read()['press']['fed'],4)
        self.assertEqual(w.look(E)['parts']['held'],6)


if __name__=="__main__":unittest.main()
