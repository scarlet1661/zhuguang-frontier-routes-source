"""Test the built meshes through the complete reciprocal deployment on the measured hull."""
import json,sys
from pathlib import Path
import numpy as np
from mathutils import Vector,geometry
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from assembly import OUT,build,motion,bay,MAIN_X,MAIN_Y,BRACE_X,Z,HEEL,ANKLE,ARM,LINK
def checked():
    OUT.mkdir(parents=True,exist_ok=True)
    groups=build();terrain={k:(bay.bounds(t),bay.tree(t)) for k,t in bay.surroundings().items()}
    bad={}; joints=0.;ground=999.;stroke=[];overlaps=[]
    def record(pair,i,tri,extra=None):
        key=' / '.join(pair)
        e=bad.setdefault(key,dict(first=i,last=i,example=np.round(tri.mean(0),2).tolist(),count=0))
        e['last']=i;e['count']+=1
    for i in range(201):
        f=motion(i/200);g={k:t@f[k][0].T+f[k][1] for k,(t,_) in groups.items()}
        v={k:(bay.bounds(t),bay.tree(t)) for k,t in g.items()}
        if i==0:
            x=bay.bounds(np.concatenate([t for k,t in g.items() if k not in ('DoorIn','DoorOut','Mount')]))
            door=max(v[k][0][1,2] for k in ('DoorIn','DoorOut'))
            packed=dict(min=x[0].tolist(),max=x[1].tolist(),aboveDoorRibs=x[0,2]-door,belowCeiling=-38.5-x[1,2])
        if i==200:sole=[f['Shoe'][1][0],180.,v['Shoe'][0][0,2]]
        ground=min(ground,v['Shoe'][0][0,2])
        def at(k,x):return (np.array([x,0,0])@f[k][0].T+f[k][1])[[0,2]]
        dist=np.linalg.norm(at('Shock',0)-at('Box',0));drive=np.linalg.norm(at('Slide',0)-at('Box',0))
        overlaps.append([51-(drive-1.5),drive+46-(dist-40.5)])
        a=at('Shock',0);h=at('DragLower',LINK);kn=at('DragUpper',ARM)
        joints=max(joints,np.linalg.norm(a-at('Shoe',ANKLE)),np.linalg.norm(h-at('Shoe',HEEL)),np.linalg.norm(kn-at('DragLower',0)))
        allowed=[('Box','Mount',at('Box',0),6.),('Shock','Shoe',a,6),('DragLower','Shoe',h,5),('DragUpper','Mount',at('DragUpper',0),6),('DragUpper','DragLower',kn,7)]
        for k,(b,tr) in v.items():
            for j,(b2,tr2) in terrain.items():
                if k=='Mount' and j=='part_02484':continue
                if bay.overlap(b,b2) and (hit:=tr.overlap(tr2)):record([k,j],i,g[k][hit[0][0]])
        keys=list(v)
        for n,k in enumerate(keys):
            b,tr=v[k]
            for j in keys[n+1:]:
                b2,tr2=v[j]
                if not bay.overlap(b,b2) or not (pairs:=tr.overlap(tr2)):continue
                match=next(((p,r) for aa,bb,p,r in allowed if {aa,bb}=={k,j}),None)
                ids=np.asarray(pairs);a1=g[k][ids[:,0]].mean(1);a2=g[j][ids[:,1]].mean(1)
                if match:
                    p,r=match
                    ds=np.minimum(np.linalg.norm(a1[:,[0,2]]-p,axis=1),np.linalg.norm(a2[:,[0,2]]-p,axis=1))
                    if ds.max()<r:continue
                    index=ds.argmax()
                else:index=0
                record([k,j],i,g[k][ids[index,0]])
        stroke.append(dist)
    nums=dict(samples=201,packed=packed,minimumSoleZ=ground,landingContact=sole,unexpected=bad,jointError=joints,
              minSlideOverlap=np.min(overlaps,axis=0).tolist(),mainPinDistance=[min(stroke),max(stroke)])
    (OUT/'geometry.json').write_text(json.dumps(nums,indent=2))
    print(json.dumps(nums),flush=True)
    assert not bad and joints<1e-5 and ground>=-163.501 and min(packed['aboveDoorRibs'],packed['belowCeiling'])>0
    assert min(nums['minSlideOverlap'])>3.5 and np.allclose(sole,[445,180,-163.5],atol=.001)
if __name__=='__main__':checked()
