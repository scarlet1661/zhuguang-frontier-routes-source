"""Sweep the actual triangles; only the fixed roof feet may touch the hull."""
import sys,json,itertools
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
from assembly import build,motion,bay,OUT,ANKLE,HEEL
def main(build=build,motion=motion,output=OUT):
    groups=build();hull={k:(bay.bounds(t),bay.tree(t)) for k,t in bay.surroundings().items()};bad={}
    clearance=[];minfloor=999.;bearing_error=0.;min_overlap=[999.,999.]
    for i in range(201):
        f=motion(i/200);g={k:t@f[k][0].T+f[k][1] for k,(t,_) in groups.items()}
        v={k:(bay.bounds(t),bay.tree(t)) for k,t in g.items()}
        def pt(k,x):
            return np.array([x,0,0])@f[k][0].T+f[k][1]
        if i==0:
            b=bay.bounds(np.concatenate([t for k,t in g.items() if k not in ('Mount','DoorIn','DoorOut')]))
            clearance=[float(b[0,2]-max(v[k][0][1,2] for k in ('DoorIn','DoorOut'))),float(-38.5-b[1,2])]
        minfloor=min(minfloor,v['Shoe'][0][0,2])
        for a,b,x,y in [('Carrier','Box',55,0),('RearCarrier','Brace',51,0),('Fork','Shoe',0,ANKLE),('BraceSlide','Shoe',0,HEEL)]:
            bearing_error=max(bearing_error,np.linalg.norm(pt(a,x)-pt(b,y)))
        bearing_error=max(bearing_error,np.linalg.norm(pt('Fork',-32)-pt('Rocker',0)),np.linalg.norm(pt('Rocker',32.5)-pt('SlideBlock',0)))
        for n,(a,b,face,insert) in enumerate([('Box','Fork',61.5,60),('Brace','BraceSlide',53.,55.5)]):
            min_overlap[n]=min(min_overlap[n],face+insert-np.linalg.norm(pt(a,0)-pt(b,0)))
        def compare(k,j,w):
            b,tr=v[k];bb,tt=w
            if bay.overlap(b,bb) and (hits:=tr.overlap(tt)):
                ids=np.array(hits);t=g[k][ids[0,0]];q=g[j][ids[0,1]] if j in g else np.array([])
                row=bad.setdefault(k+'/'+j,dict(first=i,last=i,position=t.mean(0).round(2).tolist(),other=q.mean(0).round(2).tolist() if len(q) else None))
                row['last']=i
        for k in v:
            for j,w in hull.items():
                if k=='Mount' and j=='part_02484':continue
                compare(k,j,w)
        for k,j in itertools.combinations(v,2):compare(k,j,v[j])
    result=dict(samples=201,unplanned=bad,clearDoorRoofCm=clearance,minSlideOverlapCm=min_overlap,
                minFootZ=minfloor,footDown=pt('Shoe',0)[[0,2]].tolist(),jointError=bearing_error)
    output.mkdir(parents=True,exist_ok=True);(output/'geometry.json').write_text(json.dumps(result,indent=2));print(json.dumps(result),flush=True)
    assert not bad and min(clearance)>0 and min(min_overlap)>3.5 and minfloor>=-163.501 and abs(minfloor+163.5)<.001 and bearing_error<1e-6
if __name__=='__main__':main()

