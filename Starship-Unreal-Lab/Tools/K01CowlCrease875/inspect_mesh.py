"""Verify the new band on re-read FBXs, including the adjacent pocket and jamb."""
from pathlib import Path
import sys,json
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scene import assembled,site,OUT,prior
from K01HullJoints866 import clay

def run():
    old,piv=assembled();new,_=assembled(True)
    result={}
    for side,jamb in ((1,'part_02479'),(-1,'part_02478')):
        keys=('part_02484',jamb)
        def make(meshes):
            bvh,labs=site.make_tree({k:meshes[k] for k in keys},piv)
            def hit(x,v):
                p,_,i,_=bvh.ray_cast((x,side*(740+.5*v),740-.5*v),(0,-side,-1))
                assert p and i is not None,(side,x,v)
                return abs(p.y)+p.z,labs[i][1]
            return hit
        before,after=make(old),make(new)
        # Cross the old diagonal at 2-cm intervals, on both paint zones.
        peak=[]
        for fn in (before,after):
            grid=np.array([[fn(x,v)[0] for v in range(334,405,3)] for x in range(-1010,-975,2)])
            slopes=np.rad2deg(np.arctan(np.diff(grid,axis=0)/(np.sqrt(2)*2.)))
            turns=np.abs(np.diff(slopes,axis=0))
            peak.append(round(float(turns.max()),2))
        assert peak[1]<peak[0],peak
        moves=[]
        for x in np.arange(-1021.61,-934.2,2.):
            for v in np.arange(219.55,444.6,2.):
                h,_=before(x,v);n,label=after(x,v)
                assert label in ('K01_Ivory','K01_SageFrame'),(x,v,label)
                moves.append((n-h)/np.sqrt(2))
        # Protect the dark hardware and the rim outside the cut. Also sample
        # the upper jamb whose roll was selected in the preceding iteration.
        protected=[(-1040,306),(-1036,251),(-1031.5,290),(-1050,307),(-1072,307),
                   (-1024,325),(-914,344),(-893,360),(-880,397),(-837,382)]
        for x,v in protected:
            h,tag=before(x,v);n,newtag=after(x,v)
            assert tag==newtag and abs(h-n)<.015,(x,v,tag,newtag,h,n)
        result[jamb]=dict(maxTwoCmTurnDeg=peak,surfaceSamples=len(moves),maxInboardCm=round(-min(moves),3),
                           maxOutboardCm=round(max(moves),3),protectedSamples=len(protected))
    OUT.mkdir(exist_ok=True,parents=True)
    (OUT/'geometry.json').write_text(json.dumps(result,indent=2))
    print(result,flush=True)
    rev=OUT/'review';rev.mkdir(exist_ok=True)
    clay.main((new,piv),rev,solid=True,views=[('near',(-9.98,-6.02,2.83),(-1,-.79,.56),4.35),
                                             ('far',(-9.98,6.02,2.83),(-1,.86,.53),4.35)])
if __name__=='__main__':run()
