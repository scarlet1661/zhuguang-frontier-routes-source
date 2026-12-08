"""Measure the visible rear pressure strip in the actual boarding-side camera projection."""
from pathlib import Path
import json
import sys
import numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Brow852 import lip
from K01Recess854.visibility import overlay,geom
from K01Recess854.model.build import KEY,door
e=Vector((1266.193,2310.751,515.188))
pitch,yaw=np.deg2rad((-8.435337,-120.825222))
f=np.array([np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),np.sin(pitch)])
r=np.array([-np.sin(yaw),np.cos(yaw),0.]);u=np.cross(f,r)
result={}
for case in ('K01Flush853','K01Recess854'):
    folder=HERE.parent/case/'model'
    parts=lip.parts()
    overlay(parts,folder)
    mesh,row,_,_=door.load_mesh(folder,KEY,np.zeros(3))
    tree=geom.tre(list(parts.values()))
    start=sum(len(parts[k]) for k in list(parts)[:list(parts).index(KEY)])
    end=start+len(mesh.slots)
    result[case]={}
    for y in (535,541,547):
        xs=[]
        for x in range(1295,1342):
            ray=Vector(f+(r*(x+.5-960)+u*(540-y-.5))*np.tan(np.deg2rad(38))/960).normalized()
            _,_,idx,_=tree.ray_cast(e,ray,4000)
            if idx is not None and start<=idx<end and mesh.slots[idx-start]==door.frame.PRESS:xs.append(x)
        result[case][str(y)]=dict(visibleMetalPixels=len(xs),columns=xs)
print(result)
out=geom.LAB/'Automation/Evidence'/HERE.name/'review'
(out/'rear-jamb-projection.json').write_text(json.dumps(result,indent=2),encoding='utf8')

