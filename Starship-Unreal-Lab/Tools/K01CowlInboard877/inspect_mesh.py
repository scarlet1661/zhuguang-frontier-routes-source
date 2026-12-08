"""Check both connections on the re-read FBX and photograph their neutral clay assembly."""
from pathlib import Path
import json,sys
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scene import assembly,site,prior,BODY,OUT
from K01HullJoints866 import clay
def inspect():
    old,piv=assembly();new,_=assembly(True)
    trees=[site.make_tree(parts,piv) for parts in (old,new)]
    def roof(source,x,y):
        tree,labels=source
        p,n,i,_=tree.ray_cast((x,y,450),(0,0,-1))
        return (float(p.z),labels[i][:2]) if p else (-999.,None)
    audit={}
    for side in (1,-1):
        sections=[];old_void=0;new_void=0;maxstep=0.
        for x in np.arange(-1143.7,-1102.0,1.1):
            yy=np.arange(238.,323.,.5)
            b=[roof(trees[0],x,side*y) for y in yy]
            a=[roof(trees[1],x,side*y) for y in yy]
            # The old roof drops down to dark socket parts or open air between
            # the cowl and the tail. Count that independently of the new mesh.
            exposed=np.array([h<196. for h,label in b])&(yy<=315.)
            old_void+=int(exposed.sum())
            new_void+=sum(a[j][0]<196. for j in np.flatnonzero(exposed))
            at_tip=np.where((yy>=312.)&(yy<=321.))[0]
            maxstep=max(maxstep,max(abs(a[j+1][0]-a[j][0]) for j in at_tip))
            if exposed.any():
                assert all(a[j][1]==(BODY,'K01_Ivory') for j in np.flatnonzero(exposed)),(x,side)
                sections.append([round(float(x),2),round(float(yy[exposed][-1]-yy[exposed][0]+.5),2)])
        assert old_void>200 and new_void==0 and maxstep<1.,(side,old_void,new_void,maxstep)
        m0,s,_=prior.load('K01CowlCrown876',BODY);m1,_,_=prior.load('K01CowlInboard877',BODY)
        # Query the actual two surfaces at the buried root. The forward-facing
        # ray must first cross the real central casing ahead of the new root.
        f0=np.asarray(m0.faces);bvh=prior.tree(f0)
        f1=np.asarray(m1.faces);p=f1[:,:,:3]
        land=(side*p[:,:,1]).min(1)>0
        sel=land&(p[:,:,0].min(1)>-1165)&(p[:,:,0].max(1)<-1085)&(p[:,:,2].min(1)>185)
        cap=[v for v in p[sel] if np.all((side*v[:,1]>247.9)&(side*v[:,1]<250.7)) and (side*v[:,1]).min()<248.2]
        pts=np.unique(np.round(np.concatenate(cap),3),axis=0)
        cover=[]
        for x,y,z in pts:
            hit=bvh.ray_cast((-1450,y,z),(1,0,0))[0]
            assert hit is not None
            cover.append(float(x-hit.x))
        assert min(cover)>0,(side,min(cover),pts[np.argmin(cover)])
        # Preserve the outer crown and the nozzle above the silver sleeve.
        for x,y in [(-1136,349),(-1125,375),(-1094,391),(-1039,548),(-975,572)]:
            before,after=[roof(t,x,y*side) for t in trees]
            assert before[1]==after[1] and abs(before[0]-after[0])<.02,(before,after)
        audit[str(side)]=dict(formerGapRoofSamples=old_void,remainingOpenSamples=new_void,
                 maxOldWidthCm=max(w for _,w in sections),minRootBehindOriginalTailCm=round(min(cover),3),
                 maxStepAtCowlPer0_5Cm=round(maxstep,3))
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'joint-check.json').write_text(json.dumps(audit,indent=2));print(audit,flush=True)
    views=[('near',(-11.19,-3.00,2.32),(-1,-.62,.69),2.78),('axial',(-11.36,0,2.20),(-1,.035,.32),12.5)]
    for name,parts in [('before',old),('after',new)]:
        path=OUT/'review'/name;path.mkdir(parents=True,exist_ok=True)
        clay.main((parts,piv),path,solid=True,views=views)
if __name__=='__main__':inspect()
