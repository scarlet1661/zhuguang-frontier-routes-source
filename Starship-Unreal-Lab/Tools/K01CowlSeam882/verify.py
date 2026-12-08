"""Check the re-read FBX from the player's camera and across the cut perimeter."""
import json,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01CowlSeam882.model.build import BASE,BODY,OUT,CASE,prior,probe,RIM,E,CENTER
from K01CowlRoot878.scene import site
def main():
    refs=[prior.load(c,BODY) for c in [BASE,CASE]]
    fs=[np.asarray(m.faces) for m,_,_ in refs];trees=[prior.tree(f) for f in fs]
    assert refs[0][1]['slotAssets']==refs[1][1]['slotAssets']
    cam=site.measure.Camera('stern')
    reverse=[0,0];dots=[[],[]];count=0
    for x in np.arange(717.25,739.,.5):
        for y in np.arange(601.25,608.5,.5):
            d=cam.ray(x,y);count+=1
            for k,(t,(m,s,_)) in enumerate(zip(trees,refs)):
                p,n,i,_=t.ray_cast(cam.eye,d)
                assert p is not None and s['slots'][m.slots[i]]=='K01_Ivory'
                dots[k].append(float(np.asarray(n)@(-d/np.linalg.norm(d))))
                reverse[k]+=int(dots[k][-1]<0)
    outside=[];perimeter=[]
    for p,e in zip(RIM,E):
        for tau in np.linspace(.02,.98,10):
            xy=p+tau*e
            for scale,deltas in [(1,perimeter),(1.07,outside)]:
                a=[probe(t,f,CENTER+scale*(xy-CENTER))[0][:3] for t,f in zip(trees,fs)]
                err=float(np.linalg.norm(a[0]-a[1]))
                if err>.17:
                    print("rim",np.round(xy,2),round(err,3), "adjacent", [round(float(np.linalg.norm(probe(trees[0],fs[0],CENTER+(scale+off)*(xy-CENTER))[0][:3]-probe(trees[1],fs[1],CENTER+(scale+off)*(xy-CENTER))[0][:3])),2) for off in (-.002,-.00005,.00005,.002)])
                deltas.append(err)
    info=dict(targetHitsPerVersion=count,backFacingHits=reverse,worstIncidenceCosine=[min(v) for v in dots],boundaryPoints=len(perimeter),maximumBoundaryDeltaCm=max(perimeter),outsidePoints=len(outside),maximumOutsideDeltaCm=max(outside))
    print(info,flush=True)
    assert reverse[0]>0 and reverse[1]==0 and max(perimeter)<.18 and max(outside)<.01
    (OUT/'seam-check.json').write_text(json.dumps(info,indent=2))
if __name__=='__main__':main()

