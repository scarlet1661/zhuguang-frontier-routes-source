"""Trace the exposed fixed carrier and metal pressing on three horizontal scan lines."""
from pathlib import Path
import json
import sys
import numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from K01Brow852 import lip
from K01Recess854.visibility import geom,overlay
from K01Retainer855.model.build import KEY,old
eye=Vector((1266.193,2310.751,515.188))
pitch,yaw=np.deg2rad((-8.435337,-120.825222))
forward=np.array([np.cos(pitch)*np.cos(yaw),np.cos(pitch)*np.sin(yaw),np.sin(pitch)])
right=np.array([-np.sin(yaw),np.cos(yaw),0.])
up=np.cross(forward,right)
scene=lip.parts()
overlay(scene,HERE.parent/'K01Recess854/model')
report={}
for variant in ('K01Retainer855',HERE.name):
    folder=HERE.parent/variant/'model'
    mesh,row,_,_=old.door.load_mesh(folder,KEY,np.zeros(3))
    overlay(scene,folder)
    tree=geom.tre(list(scene.values()))
    shift=sum(len(scene[k]) for k in list(scene)[:list(scene).index(KEY)])
    report[variant]={}
    for y in (535,541,547):
        slots={}
        for x in range(1296,1340):
            direction=Vector(forward+(right*(x+.5-960)+up*(540-y-.5))*np.tan(np.deg2rad(38))/960).normalized()
            index=tree.ray_cast(eye,direction,4000)[2]
            if index is not None and 0<=index-shift<len(mesh.slots):
                slots.setdefault(row['slots'][mesh.slots[index-shift]],[]).append(x)
        report[variant][y]=slots
out=geom.LAB/'Automation/Evidence'/HERE.name/'review/jamb-material-projection.json'
out.write_text(json.dumps(report,indent=2),encoding='utf8')
for variant,rows in report.items():
    for y,slots in rows.items():
        print(variant,y,{s:[min(p),max(p),len(p)] for s,p in slots.items()})


