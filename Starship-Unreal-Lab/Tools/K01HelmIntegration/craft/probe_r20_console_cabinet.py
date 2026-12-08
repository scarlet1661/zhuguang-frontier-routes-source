"""Identify R19/R20 cockpit-fitted native triangles at the two retained right-side camera positions."""
import json
import math
import sys
from pathlib import Path
import numpy as np
from mathutils import Vector

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'fit'))
import door_glass_clearance as fit
ev=here.parents[2]/'Automation/Evidence/K01HelmIntegration'
fit.NATIVE=ev/'native-r19'
camera_key='craft-r19/shipping/haven/1080'
hand='starboard-hand-clean'
side='starboard-screen-pillar'


def shoot():
    points={hand:[(715,161),(855,165),(958,230),(1078,269),(1200,293),(1305,327),(1390,364),(1500,395),(1570,430),(1690,430),
                (1614,150),(1800,410),(1770,550),(1630,565),(1660,640),(1350,240),(1540,510),(1665,470),(1830,710)],
            side:[(791,430),(810,399),(849,264),(911,310),(850,295),(860,182),(925,205),(808,918),(794,844),
                  (883,910),(965,882),(990,900),(1090,867),(1100,910),(1190,834),(1240,858),(1313,839),(1440,971),
                  (1270,261),(1450,475),(1410,495),(1230,509)]}
    z=json.loads((ev/camera_key/'phase-108.json').read_bytes())['presentationMetrics']['samples']
    import re
    def triple(s):return np.asarray([float(v) for v in re.findall(r'=([-+.\d]+)',s)])
    keys={};orient={}
    for cam,xy in points.items():
        rec=next(v for v in z if v['view']==cam);e=triple(rec['eye']);p,y,_=np.deg2rad(triple(rec['rotation']))
        f=np.array([np.cos(p)*np.cos(y),np.cos(p)*np.sin(y),np.sin(p)]);r=np.array([-np.sin(y),np.cos(y),0]);u=np.cross(f,r);s=960/np.tan(np.deg2rad(rec['fov']/2))
        orient[cam]=(e,f,r,u,s)
        for x,y in xy:keys[(cam,x,y)]=(e,fit.unit(f+(x+.5-960)/s*r+(540-y-.5)/s*u))
    hits={k:[] for k in keys}
    for row,tri in fit.candidate_triangles():
        bb=fit.bounds(tri);tree=None
        for k,(e,r) in keys.items():
            d=(bb-e)/r;low,high=np.minimum(*d),np.maximum(*d)
            if max(0,low.max())>high.min():continue
            if tree is None:tree=fit.tree(tri)
            pos,n,i,dd=tree.ray_cast(Vector(e),Vector(r))
            if i is None:continue
            cnt=0
            for mat,_,nc in row['primitiveRanges']:
                cnt+=nc
                if i<cnt:break
            hits[k].append((round(dd,2),row['object'],mat,[round(v,2) for v in pos]))
    return {str(k):sorted(points)[:4] for k,points in hits.items()},orient


if __name__=='__main__':
    out=ev/'craft-r20/inspection';out.mkdir(parents=True,exist_ok=True)
    hits,_=shoot();(out/'console-cabinet-probe-r19.json').write_text(json.dumps(hits,indent=2),encoding='utf8')
    for k,v in hits.items():print(k,v[:1])
