"""Measure where the metal face appears on the chosen boarding view of A (660 by 512 crop)."""
from pathlib import Path
import sys
import json
import numpy as np
from mathutils import Vector
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from datum import prior, ray
from K01Brow852 import lip
from K01Recess854.visibility import overlay
scene=lip.parts()
overlay(scene,prior.old.HERE)
report={}
for case in ('K01Glazing856','K01Integral857'):
    folder=HERE.parent/case/'model'
    overlay(scene,folder)
    mesh,_,_,_=prior.old.door.load_mesh(folder,prior.KEY,np.zeros(3))
    tree=prior.old.geom.tre(list(scene.values()))
    shift=sum(len(scene[k]) for k in list(scene)[:list(scene).index(prior.KEY)])
    def metal(x,y):
        idx=tree.ray_cast((1266.193,2310.751,515.188),ray((x,y)),4000.)[2]
        return idx is not None and 0<=idx-shift<len(mesh.slots) and mesh.slots[idx-shift]==prior.METAL
    spans={}
    for y,lo,hi in ((215,108,220),(237,108,220),(252,108,220),(308,166,300),(345,215,360),(380,277,410),(400,315,397)):
        hits=[x for x in range(lo,hi) if metal(x,y)]
        spans[y]=[min(hits),max(hits)] if hits else None
    for x in (184,220,252,285,310):
        hits=[y for y in range(85,196) if metal(x,y)]
        spans['x'+str(x)]=[min(hits),max(hits)] if hits else None
    report[case]=spans
out=prior.old.geom.LAB/'Automation/Evidence'/HERE.name/'review/registered-outline.json'
out.write_text(json.dumps(report,indent=2),encoding='utf8')
print(report)

