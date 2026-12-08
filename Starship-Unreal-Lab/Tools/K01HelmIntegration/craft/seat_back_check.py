"""Walk-in eye first-hit check on fitted source, after adding the independent finish."""
from collections import Counter
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import seat_back_detail

out=Path(sys.argv[sys.argv.index("--")+1]).resolve()
s=bpy.context.scene
group=bpy.data.collections.get(seat_back_detail.GROUP) or seat_back_detail.build()
bpy.context.view_layer.update()
eye=Vector((590,0,168))
f=(Vector((838,0,118))-eye).normalized()
r=Vector((0,1,0))
up=f.cross(r).normalized()
focal=960/math.tan(math.radians(38))

def direction(x,y):
    return (f+r*((x+.5-960)/focal)+up*((540-y-.5)/focal)).normalized()

names={o.name for o in group.objects}
per_object=Counter()
by_host=Counter()
samples={}
dg=bpy.context.evaluated_depsgraph_get()
# Stride two on the 1920x1080 image. Restrict to each added part's projected
# bounds; rays query the entire occupied cabin, including original occluders.
tested=set()
for ob in group.objects:
    pts=[ob.matrix_world@v.co-eye for v in ob.data.vertices]
    uv=[(960+p.dot(r)*focal/p.dot(f),540-p.dot(up)*focal/p.dot(f)) for p in pts]
    xmin,xmax=[fn(q[0] for q in uv) for fn in (min,max)]
    ymin,ymax=[fn(q[1] for q in uv) for fn in (min,max)]
    tested.update((x,y) for x in range(math.floor(xmin/2)*2,math.ceil(xmax)+2,2)
                  for y in range(math.floor(ymin/2)*2,math.ceil(ymax)+2,2))
for x,y in tested:
    h,p,n,i,o,m=s.ray_cast(dg,eye,direction(x,y))
    if h and o.name in names:
        per_object[o.name]+=1
        samples[x,y]=o.name
s.collection.children.unlink(group)
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
allowed=("Harness | ","Head | ")
for (x,y),name in samples.items():
    h,p,n,i,o,m=s.ray_cast(dg,eye,direction(x,y))
    by_host[o.name if h else "EMPTY"]+=1
s.collection.children.link(group)
if set(per_object)!=names:
    raise ValueError(f"Occluded from walk-in: {names-set(per_object)}")
outside={k:v for k,v in by_host.items() if not k.startswith(allowed)}
if outside:
    raise ValueError(f"New detail outside seat face: {outside}")
result={"basis":"R6 fitted, editable native source. Geometry first hits; not a Shipping render.",
        "eyeCm":list(eye),"lookAtCm":[838,0,118],"horizontalFov":76,
        "pixelGrid":[1920,1080],"stridePx":2,"firstHits":dict(per_object),
        "originalSurfaceBehind":dict(by_host),"uncoveredBackgroundSamples":0}
out.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
print("First hits",per_object,"original surfaces",by_host,flush=True)
