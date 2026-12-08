"""Form the two panel recesses directly in the exterior sheet using a signed edge distance."""
import numpy as np
from fairing import clip
from mathutils import Vector
CHEEK=[(692,61),(859,58.5),(872,62),(874,92),(810,132),(725,164.5),(694,170)]
ARMOR=[(852,-29),(868,-32),(988,-17),(1015,-9),(1047,20),(1045,31),(927,69),(919,67)]
def border(points,r):
    p=np.array(points,float);out=[]
    for a,b,c in zip(np.roll(p,1,axis=0),p,np.roll(p,-1,axis=0)):
        d,e=a-b,c-b;k=min(r,np.linalg.norm(d)*.3,np.linalg.norm(e)*.3)
        start=b+d/np.linalg.norm(d)*k;end=b+e/np.linalg.norm(e)*k
        out.extend((1-t)**2*start+2*t*(1-t)*b+t*t*end for t in (0,.35,.7,1))
    q=np.asarray(out);e=np.roll(q,-1,axis=0)-q;n=np.column_stack((-e[:,1],e[:,0]))/np.linalg.norm(e,axis=1)[:,None]
    n*=np.sign(np.median(np.sum((q.mean(0)-q)*n,axis=1)))
    return q,n
def split(poly,d):
    pos=[];neg=[]
    for i,a in enumerate(poly):
        j=(i+1)%len(poly);b=poly[j]
        if d[i]>=-1e-10:pos.append(a)
        if d[i]<=1e-10:neg.append(a)
        if d[i]*d[j]<-1e-18:
            p=a+(b-a)*d[i]/(d[i]-d[j]);pos.append(p);neg.append(p)
    return np.asarray(pos),np.asarray(neg)
def inset(mesh,poly,side,spec,outline,r):
    q,n=border(outline,r);lo=q.min(0);hi=q.max(0)
    f=np.array(mesh.faces);slots=np.array(mesh.slots)
    coords=f[:,:,[0,2]]
    sel=(coords.max(1)>=lo).all(1)&(coords.min(1)<=hi).all(1)&((f[:,:,1]*side).min(1)>125)
    out=type(mesh)();out.faces=list(f[~sel]);out.slots=list(slots[~sel])
    dists=np.array([r[0] for r in spec]);heights=np.array([r[1] for r in spec])
    def emit(p,sl,move=True):
        if len(p)<3:return
        p=p.copy()
        if move:
            distances=np.min(np.einsum('ijk,jk->ij',p[:,None,[0,2]]-q,n),axis=1)
            h=np.interp(distances,dists,heights)
            # Offset only in the ship's transverse direction: a shared 2-D
            # chart edge maps to the exact same 3-D edge on adjoining facets.
            p[:,1]+=side*h
        for j in range(1,len(p)-1):
            t=p[[0,j,j+1]].copy()
            a=np.cross(t[1,:3]-t[0,:3],t[2,:3]-t[0,:3])
            if np.linalg.norm(a)<1.e-7:continue
            if move and sl in (1,3) and np.ptp(t[:,1])>.35 and np.min(distances)<dists[-1]:
                a*=np.sign(a[1]*side);t[:,3:6]=a/np.linalg.norm(a)
            out.add(t,int(sl))
    for i in np.flatnonzero(sel):
        p=f[i];dst=slots[i]
        for j,(depth,_,material) in enumerate(spec):
            if len(p)<3:break
            side_slot=dst if j==0 else spec[j-1][2]
            for v,normal in zip(q,n):
                if len(p)<3:break
                d=(p[:,[0,2]]-v)@normal-depth
                if d.min()>=-1.e-9:continue
                if d.max()<=1.e-9:
                    emit(p,side_slot,j!=0);p=[];break
                p,rem=split(p,d);emit(rem,side_slot,j!=0)
        if len(p)>=3:emit(p,spec[-1][2])
    return out

