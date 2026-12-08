"""Measure folded components in foot-local coordinates to lay out the cast shoe and its recesses."""
from pathlib import Path
import sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01ForeFoot908 import assembly as prior
OUT=prior.OUT.parent/HERE.name
FLOOR=-11.5

def measure():
    xs=np.arange(-49,49.51,.5);ys=np.arange(138,222.51,.5)
    height=np.full((len(ys),len(xs)),16.)
    groups=prior.build()
    for i in range(201):
        f=prior.motion(i/200);shoe=f['Shoe'][1]
        for name,(tri,_) in groups.items():
            if name in ('Shoe','DoorIn','DoorOut'):continue
            r,p=f[name];t=tri@r.T+p-shoe
            lo,hi=prior.base.bay.bounds(t)
            if lo[2]>FLOOR+16 or hi[2]<FLOOR:continue
            tree=prior.base.bay.tree(t)
            ix=np.flatnonzero((xs>=lo[0])&(xs<=hi[0]))
            iy=np.flatnonzero((ys>=lo[1])&(ys<=hi[1]))
            for y in iy:
                for x in ix:
                    _,_,face,d=tree.ray_cast((xs[x],ys[y],FLOOR),(0,0,1),16)
                    if face is not None:height[y,x]=min(height[y,x],d)
    OUT.mkdir(exist_ok=True,parents=True)
    np.savez_compressed(OUT/'well.npz',xs=xs,ys=ys,height=height)

if __name__=='__main__':measure()
