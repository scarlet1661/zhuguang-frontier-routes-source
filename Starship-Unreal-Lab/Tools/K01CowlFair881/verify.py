"""Re-read both meshes, probe the small repair and its perimeter in ship units."""
from pathlib import Path
import json,sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from surface import BASE,BODY,OUT,prior,project,sample
from K01CowlFair881.model.build import CENTER,RADII,BOUND
def main():
    refs=[prior.load(key,BODY) for key in (BASE,HERE.name)]
    fs=[np.array(m.faces) for m,_,_ in refs];ts=[prior.tree(f) for f in fs]
    assert refs[0][1]['slotAssets']==refs[1][1]['slotAssets'] and refs[0][1]['pivotCm']==refs[1][1]['pivotCm']
    footprint=[];outer=[];angles=[[],[]]
    for u in range(194,323,2):
        for v in range(225,300,2):
            r=np.linalg.norm((np.array([u,v])-CENTER)/RADII)
            if r>1.16:continue
            pair=[sample(t,f,u,v) for t,f in zip(ts,fs)]
            mats=[list(rec['slotAssets'])[m.slots[idx]] for (m,rec,_),(_,idx) in zip(refs,pair)]
            assert mats[0]==mats[1],(u,v,mats)
            delta=float(np.linalg.norm(pair[1][0][:3]-pair[0][0][:3]))
            if r<.96:footprint.append(delta)
            elif r>1.006:outer.append(delta)
            if r<.5:
                for j in range(2):
                    n=pair[j][0][3:6]
                    for du,dv in [(2,0),(0,2)]:
                        nb=sample(ts[j],fs[j],u+du,v+dv)[0][3:6]
                        angles[j].append(float(np.degrees(np.arccos(np.clip(n@nb,-1,1)))))
    perimeter=[]
    for i,start in enumerate(BOUND):
        for t in np.linspace(.01,.99,12):
            xy=start*(1-t)+BOUND[(i+1)%len(BOUND)]*t
            p=[sample(tree,f,*xy)[0][:3] for tree,f in zip(ts,fs)]
            err=float(np.linalg.norm(p[1]-p[0]))
            if err>.12:
                direction=(xy-CENTER)/np.linalg.norm(xy-CENTER)
                side_errors=[]
                for off in (-.1,-.005,.005,.1):
                    test=xy+off*direction
                    pp=[sample(tree,f,*test)[0][:3] for tree,f in zip(ts,fs)]
                    side_errors.append(round(float(np.linalg.norm(pp[1]-pp[0])),4))
                print('Boundary mismatch',i,round(t,3),np.round(xy,2),round(err,3),side_errors,flush=True)
            perimeter.append(err)
    stats=dict(interiorRays=len(footprint),maximumSurfaceMoveCm=round(max(footprint),3),
        exteriorWitnesses=len(outer),maximumExteriorErrorCm=round(max(outer),4),boundaryRays=len(perimeter),
        maximumBoundaryErrorCm=round(max(perimeter),4),normalChangeP95DegPerTwoPixels=[round(float(np.percentile(v,95)),3) for v in angles])
    print(stats,flush=True)
    assert max(footprint)<2.5 and max(outer)<.04 and max(perimeter)<.12,stats
    assert stats['normalChangeP95DegPerTwoPixels'][1]<stats['normalChangeP95DegPerTwoPixels'][0]
    (OUT/'local-surface-check.json').write_text(json.dumps(stats,indent=2))
if __name__=='__main__':main()
