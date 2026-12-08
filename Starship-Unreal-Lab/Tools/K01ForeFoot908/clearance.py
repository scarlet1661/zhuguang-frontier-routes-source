"""Measure space above the pad and interference at the cylinder head in pad coordinates."""
import sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE.parent))
from K01ForeFoot908 import assembly as a
g=a.build()
xs=np.arange(-44,45,2);ys=np.arange(145,216,2)
height=np.full((len(ys),len(xs)),20.)
for i in range(121):
    f=a.motion(i/120);shoe=f['Shoe'][1]
    for name,(tri,_) in g.items():
        if name=='Shoe':continue
        r,p=f[name];t=tri@r.T+p-shoe
        lo,hi=a.base.bay.bounds(t)
        if lo[2]>0 or hi[2]<-7.98:continue
        tree=a.base.bay.tree(t)
        for iy in np.flatnonzero((ys>=lo[1])&(ys<=hi[1])):
            for ix in np.flatnonzero((xs>=lo[0])&(xs<=hi[0])):
                _,_,face,d=tree.ray_cast((xs[ix],ys[iy],-7.99),(0,0,1),12)
                if face is not None:height[iy,ix]=min(height[iy,ix],d)
    if i%20==0:
        for k,j in [('Box','SlideBlock'),('Shoe','DoorOut')]:
            rk,pk=f[k];rj,pj=f[j]
            t=g[k][0];other=(g[j][0]@rj.T+pj-pk)@rk
            contacts=a.base.bay.tree(t).overlap(a.base.bay.tree(other))
            if contacts:
                pts=t[np.unique(np.array(contacts)[:,0])].reshape(-1,3)
                print(i,k,j,pts.min(0),pts.max(0))
for y,row in zip(ys,height):
    print(y,''.join(' ' if d>6 else str(int(max(0,d))) for d in row))
print('x starts at -44, spacing 2cm')
