"""Check real leaf, shoe, fork and terrain triangles for the entire travel."""
import json,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from model import OUT,gear,pose,bay,PARAMS
def main():
    OUT.mkdir(exist_ok=True,parents=True)
    groups=gear();terrain={k:(bay.bounds(t),bay.tree(t)) for k,t in bay.surroundings().items()}
    bad={};ground=999;pinerror=0;stowed=None;strokes=[]
    def hit(k,j,i,points):
        r=bad.setdefault(k+' / '+j,{'first':i,'last':i,'example':np.round(points,1).tolist(),'samples':0})
        r['last']=i;r['samples']+=1
    for i in range(201):
        land=i/200
        poses=pose(land);scene={k:t@poses[k][0].T+poses[k][1] for k,(t,m) in groups.items()}
        v={k:(bay.bounds(t),bay.tree(t)) for k,t in scene.items()}
        ground=min(ground,v['Shoe'][0][0,2])
        if i==0:
            mv=bay.bounds(np.concatenate([t for k,t in scene.items() if k!='Mount' and not k.startswith('Door')]))
            door=max(v[k][0][1,2] for k in ('DoorIn','DoorOut'))
            stowed=dict(min=mv[0].tolist(),max=mv[1].tolist(),aboveDoorRibs=float(mv[0,2]-door),
                    belowWellCeiling=float(-38.5-mv[1,2]))
        for k,(box,tr) in v.items():
            for j,(other,ht) in terrain.items():
                if k=='Mount' and j=='part_02484':continue
                if bay.overlap(box,other) and (pairs:=tr.overlap(ht)):
                    hit(k,j,i,scene[k][pairs[0][0]].mean(0))
        # Group-to-group overlaps only inside the named working joints are acceptable.
        joints=[]
        for key,(ax,dx,L,M,sgn,yu,yl,ry) in PARAMS.items():
            up=key+'Upper';lo=key+'Lower';bar=key+'Barrel';rod=key+'Rod'
            def point(body,coord):return np.array(coord)@poses[body][0].T+poses[body][1]
            tip=point(lo,[M,0,0]);root=point(up,[0,0,0]);el=point(up,[L,0,0])
            pinerror=max(pinerror,np.linalg.norm(tip-point('Shoe',[dx,0,0])),np.linalg.norm(el-point(lo,[0,0,0])))
            for aa,bb,loc,rad in [('Mount',up,root,6),(up,lo,el,5.7),(lo,'Shoe',tip,5.6),
                                  (up,bar,point(bar,[0,0,0]),4),(lo,rod,point(rod,[0,0,0]),4)]:
                joints.append((set((aa,bb)),loc[[0,2]],rad))
            strokes.append(np.linalg.norm(poses[bar][1]-poses[rod][1]))
        keys=list(v)
        for n,k in enumerate(keys):
            box,tr=v[k]
            for j in keys[n+1:]:
                ob,ot=v[j]
                if not bay.overlap(box,ob):continue
                pairs=tr.overlap(ot)
                if not pairs:continue
                # Use both source triangle centroids for conservatively locating
                # shaft/eye contacts. Check unrelated group pairs without exemptions.
                joint=next(((q,r) for pair,q,r in joints if pair=={k,j}),None)
                ids=np.asarray(pairs)
                p=scene[k][ids[:,0]].mean(1);q=scene[j][ids[:,1]].mean(1)
                if joint:
                    x,r=joint
                    dist=np.minimum(np.linalg.norm(p[:,[0,2]]-x,axis=1),np.linalg.norm(q[:,[0,2]]-x,axis=1))
                    if np.all(dist<=r):continue
                    index=int(np.argmax(dist));example=p[index]
                else:example=p[0]
                hit(k,j,i,example)
    shoeTranslation=pose(1)['Shoe'][1]
    nums=dict(samples=201,stowed=stowed,groundMin=ground,soleCentreShipCm=[shoeTranslation[0],180.,ground],
              maxPivotError=pinerror,ramEyeDistanceRange=[min(strokes),max(strokes)],unexpected=bad)
    (OUT/'sweep.json').write_text(json.dumps(nums,indent=2))
    print(json.dumps(nums),flush=True)
    assert not bad and stowed['aboveDoorRibs']>0 and stowed['belowWellCeiling']>0 and ground>=-163.501 and pinerror<1e-6
if __name__=='__main__':main()
