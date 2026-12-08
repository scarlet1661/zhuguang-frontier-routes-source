"""Measure the change in surface depth across the former doorpost shelf."""
from pathlib import Path
import json
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01JambBlend890.model.build import KEY,BASE,OUT,prior,site,assembly
from K01HullJoints866 import clay


def top_profile(tr,xs,zs):
    rows=[]
    for x in xs:
        depth=[]
        for z in zs:
            hit=tr.ray_cast((float(x),500.,float(z)),(0,-1,0),190.)[0]
            assert hit is not None,(x,z)
            depth.append(hit.y)
        rows.append(depth)
    return np.array(rows)


def main():
    depths=[]; protected=[];report={}
    for case in (BASE,HERE.name):
        raw,_,_=prior.load(case,KEY)
        tr=prior.tree(np.array(raw.faces))
        xs=np.arange(128,147,1.)
        depths.append(top_profile(tr,xs,np.arange(36,79.1,.5)))
        protected.append([top_profile(tr,np.arange(127,168,1.),[-8.,-6.]),
                          top_profile(tr,np.arange(171,217,1.),[34.,40.,55.])])
        values=abs(np.diff(depths[-1],axis=1)).max(axis=1)
        report[case]=dict(lines=len(xs),stepZCm=.5,maxLateralStepCm=float(max(values)),
                          medianLineWorstCm=float(np.median(values)),byX=np.round(values,4).tolist())
    errors=[float(np.max(abs(a-b))) for a,b in zip(*protected)]
    print('Base and long-rail surface deviations (cm)',errors,flush=True)
    report['maxMeasuredBaseAndLongRailErrorsCm']=errors
    (OUT/'depth.json').write_text(json.dumps(report,indent=2))
    for case in (BASE,HERE.name):print(case,report[case]['maxLateralStepCm'],report[case]['medianLineWorstCm'],flush=True)
    parts,piv=assembly()
    parts[KEY]=site.fbx.batch_models(HERE/'model'/(KEY+'.fbx'),{KEY})[KEY]
    dest=OUT/'review';dest.mkdir(exist_ok=True)
    clay.main((parts,piv),dest,solid=True,views=[('after-side',(1.59,-3.61,.51),(.10,-1.,.18),2.55),
        ('after-oblique',(1.58,-3.59,.50),(-.55,-1.,.28),2.55)])
if __name__=='__main__':main()
