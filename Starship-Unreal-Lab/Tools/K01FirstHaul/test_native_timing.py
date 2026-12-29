"""Regression for unobserved gaps, true game pauses, audio drift and muxed time."""
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest
import numpy as np
from native_timing import interruptions,schedule,wave_delay,validate

class ClockTests(unittest.TestCase):
    def test_unobserved(self):
        imgs=[(12,23),(17.05874,24)]
        for f in [np.empty((0,3)),np.arange(10,19,.02).reshape(-1,1)]:
            self.assertTrue(interruptions(imgs,f,30)[0]['reject'])
        self.assertEqual(schedule(12,0,12,17.05874,30),(1,152))

    def test_discontinuity(self):
        f=np.array([[1.0],[1.32],[1.34]])
        self.assertTrue(interruptions([(1,88),(1.32,90)],f,30)[0]['reject'])
        self.assertFalse(interruptions([(1,88),(1.32,89)],f,30)[0]['reject'])
        self.assertTrue(interruptions([(1.34,88),(1.75,89)],f,30)[0]['reject'])
        self.assertRaises(ValueError,schedule,1.,1,1.1,1.1,30)

    def test_audio(self):
        ref=np.random.default_rng(1).normal(size=8000)
        self.assertEqual(wave_delay(ref,np.pad(ref, (5600,1200)),300,7200),(5300,1.))
        self.assertRaises(ValueError,wave_delay,np.zeros(130),ref,1,10)

    def test_wrong_packets(self):
        v=np.array([[0.,.1],[.1,.1]])
        s=np.array([[1,1],[1.1,2]])
        self.assertEqual(validate(v,v,10,[0,1],s,s),0)
        self.assertRaises(ValueError,validate,v,v+.11,10,[0,1],s,s)
        self.assertRaises(ValueError,validate,v+.11,v,10,[0,1],s,s)

    def record(self,folder,skip,known,master=True):
        from native_movie import NativeMovie
        f=NativeMovie(folder,30)
        snd=np.random.default_rng(46).normal(0,.03,(100,960,2)).astype('<f4')
        if master:
            for i,s in enumerate(snd):f.put_sound(s.tobytes(),2,48000,15+.03277+i*.02)
        frames=[i for i in range(60) if not (22<=i<22+skip)]
        if known:np.save(folder/'frameclock.npy',np.array([[15+i/30]for i in frames]))
        for i,j in enumerate(frames):
            f.put_frame((15+j/30,i+1,400,240,1,bytes([j]*4)*(400*240)))
        f.finish()

    def test_mux(self):
        for cut in [0,9]:
            with self.subTest(cut=cut),TemporaryDirectory() as tmp:
                folder=Path(tmp).resolve()
                self.record(folder,cut,True)
                ledger=json.loads((folder/'capture.json').read_bytes())
                self.assertTrue(ledger['accepted'])
                self.assertEqual(ledger['heldTicks'],cut)
                self.assertEqual(ledger['frames'],60-cut)
                self.assertEqual(ledger['cfrRepeats'],0)
                self.assertEqual(ledger['duration'],2)
                self.assertEqual([e['lagSamples']for e in ledger['endpoints']],[0,0])
                with np.load(folder/'clock-map.npz') as data:
                    self.assertAlmostEqual(data['video'][22,0],(22+cut)/30,places=5)
                self.assertTrue((folder/'continuous.mp4').exists())
                self.assertFalse(any(folder.glob('*.f32')))

    def test_invalid(self):
        for cut,master in [(9,True),(0,False)]:
            with self.subTest(cut=cut),TemporaryDirectory() as tmp:
                folder=Path(tmp).resolve()
                with self.assertRaises((ValueError,RuntimeError)):self.record(folder,cut,False,master)
                self.assertFalse(json.loads((folder/'capture.json').read_bytes())['accepted'])
                self.assertFalse(any(folder.glob('*.mp4')))
                self.assertFalse(any(folder.glob('*.f32')))
if __name__=='__main__':unittest.main()
