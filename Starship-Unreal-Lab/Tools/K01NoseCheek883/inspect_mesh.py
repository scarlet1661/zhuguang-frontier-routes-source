"""Compare the as-exported window sight lines and render two neutral clay views."""
from pathlib import Path
import json,sys
import numpy as np
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'model'))
from survey_zone import scene,site,KEY
from K01HullJoints866 import clay
OUT=HERE.parents[1]/'Automation/Evidence'/HERE.name
def main():
    parts,piv=scene()
    old,oldlabels=site.make_tree(parts,piv)
    raw=site.fbx.batch_models(HERE/'model'/(KEY+'.fbx'),{KEY})[KEY]
    parts[KEY]=raw
    after,labels=site.make_tree(parts,piv)
    cam=site.measure.Camera('boarding')
    
    protected=changed=0
    for y in range(475,634):
        for x in range(1260,1510):
            ray=cam.ray(x+.5,y+.5)
            hit,_,i,_=old.ray_cast(cam.eye,ray)
            if hit is None:continue
            name,slot,_=oldlabels[i]
            if name not in ('part_01821','part_01822','part_01823') and not (name==KEY and slot in ('K01_PressFrame','K01_WindowSeal')):continue
            p,_,j,_=after.ray_cast(cam.eye,ray)
            protected+=1
            if j is None or labels[j][:2]!=(name,slot) or (p-hit).length>.018:
                changed+=1;print((x,y),name,slot,labels[j] if j is not None else None, np.round(hit,2), np.round(p,2))
    stats=dict(visibleWindowAndFramePixels=protected,changed=changed)
    (OUT/'window-sight.json').write_text(json.dumps(stats,indent=2));print(stats,flush=True)
    review=OUT/'review';review.mkdir(exist_ok=True)
    clip={k:r for k,r in parts.items() if np.max(r['V'][:,0]*100+piv[k][0])>640}
    clay.main((clip,piv),review,solid=True,views=[('three-quarter',(8.87,-2.19,1.05),(.56,-1.,.28),6.75),
                                                ('front',(9.35,-.48,.57),(1.,-.49,.24),7.7)])
    assert protected>9000 and changed==0,stats
if __name__=='__main__':main()

