"""Cut the existing rail at a surveyed transverse section and form a scarf into the cheek."""
import numpy as np
from fairing import clip
def append_join(mesh,faces,slots,carrier,side):
    cut=828.;count=0;seated=[]
    def emit(v,sl):
        if len(v)<3:return
        for j in range(1,len(v)-1):
            q=v[[0,j,j+1]].copy()
            n=np.cross(q[1,:3]-q[0,:3],q[2,:3]-q[0,:3])
            if np.linalg.norm(n)<1e-7:continue
            if np.dot(n,q[:,3:6].mean(0))<0:n=-n
            q[:,3:6]=n/np.linalg.norm(n);mesh.add(q,int(sl))
    for f,s in zip(faces,slots):
        x=f[:,0]
        if x.max()<=cut:mesh.add(f,s);continue
        if x.min()>=cut:continue
        keep=clip(f,0,cut,-1);emit(keep,s)
        ends=keep[np.abs(keep[:,0]-cut)<.001]
        if len(ends)!=2:continue
        count+=1
        def at(a,t):
            q=a.copy();z=a[2]
            endx=852+(np.clip(z,-29,67)+29)*(919-852)/96+2.0
            xx=cut+t*(endx-cut);y0=carrier.ray_cast((cut,side*680,z),(0,-side,0))[0]
            hit=carrier.ray_cast((xx,side*680,z),(0,-side,0))[0]
            if hit is None or y0 is None:
                # The underside of the existing black beam already runs inside
                # the belly. Retain its inboard profile through the join.
                depth=a[1]*side-.15*(xx-cut)
            else:
                start=a[1]*side-y0.y*side
                u=np.clip((t-.56)/.44,0,1);u=u*u*(3-2*u)
                depth=hit.y*side+start*(1-u)-1.15*u
                if t==1:seated.append(depth-hit.y*side)
            q[:3]=[xx,side*depth,z]
            return q
        last=ends
        for t in (.16,.34,.50,.62,.74,.84,.91,.96,1.):
            new=np.array([at(a,t) for a in ends])
            emit(np.array([last[0],last[1],new[1],new[0]]),s);last=new
    assert count and seated
    return [count,round(float(max(seated)),3)]

