"""CPU first-hit, installed seat-track/endstop and entry clearance report for the R9 authoring source."""
from collections import Counter
from pathlib import Path
import json
import math
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import r9_after_cabin

scene=bpy.context.scene
rear,rail=r9_after_cabin.build()
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
def bounds(objects):
    corners=[o.matrix_world@Vector(v) for o in objects for v in o.bound_box]
    return [[round(op(p[k] for p in corners),4) for k in range(3)] for op in (min,max)]
def sample(name,eye,target,hfov,stride=22):
    eye=Vector(eye)
    f=(Vector(target)-eye).normalized()
    r=Vector((0,0,1)).cross(f).normalized()
    up=f.cross(r).normalized()
    span=2*math.tan(math.radians(hfov/2))
    first=Counter()
    groups={o.name:grp.name for grp in (rear,rail) for o in grp.objects}
    for y in range(0,1080,stride):
        for x in range(0,1920,stride):
            ray=(f+r*((x+.5)/1920-.5)*span+up*(.5-(y+.5)/1080)*span*1080/1920).normalized()
            h,_,_,_,o,_=scene.ray_cast(dg,eye,ray,distance=1200)
            if h and o.name in groups:
                first[o.name]+=1
    return dict(name=name,eye=list(eye),target=target,hfov=hfov,stridePx=stride,
                firstHitSamples=sum(first.values()),objects=dict(first))
views=[sample("return-from-pilot", (636,0,167),(451,-129,131),84),
       sample("door-to-seat", (462,-40,163),(695,0,35),84),
       sample("seat-rail-low",(595,-62,92),(681,1,29),62),
       sample("electrical-cover", (557,22,164),(451,145,130),84),
       sample("walk-in", (590,0,168),(838,0,118),76)]
rears=[o for o in rear.objects if "kick-shelf" not in o.name]
doorTravel=json.loads((Path(bpy.data.filepath).parent/'door-glass-clearance.json').read_text(encoding='utf8'))
doorX=max(v['continuousSweptBoundsCm'][1][0] for v in doorTravel['doors'].values())
low=min(abs((o.matrix_world@v.co).y) for o in rears for v in o.data.vertices)
trackStart=bounds([bpy.data.objects["Seat rail | floor carriage"]])[0][0]
stopEnd=max(bounds([o])[1][0] for o in rail.objects if "end cushion" in o.name)
result=dict(source=bpy.data.filepath,groups={c.name:dict(objects=len(c.objects),boundsCm=bounds(c.objects)) for c in (rear,rail)},
            doorSweepEndsAtX=doorX,rearFittingsMinX=bounds(rear.objects)[0][0],
            lateralApertureEdgeCm=92,rearServiceFittingsMinAbsY=low,carriageGapToAftStopCm=round(trackStart-stopEnd,3),
            views=views)
assert [v["firstHitSamples"] for v in views[:4]].count(0)==0,result
assert low>92 and bounds(rear.objects)[0][0]>doorX and trackStart-stopEnd>10,result
out=Path(sys.argv[sys.argv.index('--')+1]);out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps(result,indent=2),encoding='utf-8')
print(result['groups'],[(v['name'],v['firstHitSamples']) for v in views],flush=True)
