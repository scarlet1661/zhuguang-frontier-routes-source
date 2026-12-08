"""Confirm candidate sheet samples are visible from the proposed inspection camera."""
import numpy as np
from geometry import g,OUT,sources,surface
from pathlib import Path

def hull(rows):
    tris=[]; keys=[]
    for key,row in rows.items():
        if not (key.startswith(('part_024','part_025','batch_013_','SM_K01_ForwardShell','SM_K01_Roof','SM_K01_FlushSkin'))):continue
        try:m,v,t,n,a,rev=surface(row,key)
        except (AssertionError,KeyError):continue
        tris.append(v[t]);keys.extend([key]*len(t))
    return np.concatenate(tris),np.asarray(keys)
def hits(pts,keys,eye,target):
    d=np.asarray(target)-eye
    line=pts-eye
    lo,hi=line.min(1),line.max(1)
    e=d+1.e-12
    interval1=lo/e;interval2=hi/e
    mask=(np.minimum(interval1,interval2).max(1)<=np.maximum(interval1,interval2).min(1)+.000001)
    sel=np.flatnonzero(mask)
    tri=pts[sel]
    a,b,c=tri.transpose(1,0,2);ab=b-a;ac=c-a
    p=np.cross(d,ac); det=(ab*p).sum(1)
    ok=abs(det)>1.e-8
    den=np.where(ok,det,1)
    s=eye-a;u=(s*p).sum(1)/den
    q=np.cross(s,ab);v=q@d/den;depth=(ac*q).sum(1)/den
    ok&=(u>=-1.e-5)&(v>=-1.e-5)&(u+v<=1.00001)&(depth>0)
    ii=np.flatnonzero(ok)
    if not len(ii):return None
    first=ii[depth[ii].argmin()]
    return (keys[sel[first]],round(float((1-depth[first])*np.linalg.norm(d)),2))
if __name__=='__main__':
    rows=sources(); tri,keys=hull(rows)
    for key,face,version,direction in [
        ('part_02484',65309,'survey',[-.55,.85,1.2]),('part_02484',66475,'survey',[-.55,-.85,1.2]),
        ('part_02484',23117,'survey',[-1.,.05,-.5]),('part_02484',64460,'survey',[-1.,.6,1.2]),
        ('SM_K01_ForwardShell829',1664,'wide-survey',[.6,-1.,-.5]),('SM_K01_ForwardShell829',27158,'survey',[1.,.35,-.35]),
        ('part_02488',507,'wide-survey',[-.8,.8,.8]),('part_02488',9216,'survey',[-.8,.9,.35]),
        ('SM_K01_ForwardShell829',18333,'survey',[.05,1.,.25]),('SM_K01_ForwardShell829',70067,'wide-survey',[.16,-1.,.3])]:
        r=next(q for q in g.read(OUT/version/(key+'.json')) if q['face']==face)
        centre=np.asarray(r['point']); eye=centre+np.array(direction)*160
        print(key,face,r['point'],r['normal'],hits(tri,keys,eye,centre),flush=True)
