"""Measure the finished fittings against the frozen Blender assembly, CM, no client or GPU."""
from collections import Counter
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
import r8_seat_entry


sc=bpy.context.scene
source=Path(bpy.data.filepath)
out=Path(sys.argv[sys.argv.index("--")+1])
door=json.loads((source.parent/"door-glass-clearance.json").read_text(encoding="utf8"))
chair,roof=r8_seat_entry.build()
bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get()
roofverts=[o.matrix_world@v.co for o in roof.objects for v in o.data.vertices]
door_x=max(d["continuousSweptBoundsCm"][1][0] for d in door["doors"].values())
frame=bpy.data.objects["Entry frame and tread | batch_005_part_01041"]
fixed_x=max((frame.matrix_world@Vector(v)).x for v in frame.bound_box)
clear_x=min(p.x for p in roofverts)

def surface_x(name,y,z,start,direction):
    obj=bpy.data.objects[name].evaluated_get(dg)
    iv=obj.matrix_world.inverted()
    ok,p,_,_=obj.ray_cast(iv@Vector((start,y,z)),iv.to_3x3()@Vector((direction,0,0)))
    if not ok:raise ValueError((name,y,z))
    return (obj.matrix_world@p).x

base="Back | pressed access pan between hinge rails"
lip="Seat back | turned lift edge for released cover"
lip_separation=[]
for y in (-4,-2,0,2,4):
    # The independent rear-facing ray finds the inside of the hollow tool lip.
    x=surface_x(base,y,146.55,650,1)
    lip_separation.append(round(x-surface_x(lip,y,146.55,x-.001,-1),4))
guide_gaps=[]
for ext in ("",".001"):
    pin=bpy.data.objects["Head | height adjustment post"+ext]
    wiper=bpy.data.objects["Seat back | upper guide wiper"+ext]
    ps=[pin.matrix_world@v.co for v in pin.data.vertices]
    centre=(max(v.x for v in ps)+min(v.x for v in ps))/2,(max(v.y for v in ps)+min(v.y for v in ps))/2
    radial=lambda v: math.hypot(v.x-centre[0],v.y-centre[1])
    guide_gaps.append(round(min(radial(wiper.matrix_world@v.co) for v in wiper.data.vertices)-max(map(radial,ps)),4))

def hits(eye,target,hfov,objects):
    eye=Vector(eye);f=(Vector(target)-eye).normalized()
    r=Vector((0,0,1)).cross(f).normalized();up=f.cross(r).normalized()
    focal=960/math.tan(math.radians(hfov/2))
    test=set(); names={o.name for o in objects}
    for o in objects:
        pts=[o.matrix_world@v.co-eye for v in o.data.vertices]
        uv=[(960+p.dot(r)*focal/p.dot(f),540-p.dot(up)*focal/p.dot(f)) for p in pts if p.dot(f)>1]
        if not uv:continue
        left,right=[fn(x for x,y in uv) for fn in (min,max)]
        top,bottom=[fn(y for x,y in uv) for fn in (min,max)]
        test.update((x,y) for x in range(max(0,math.floor(left/4)*4),min(1920,math.ceil(right)+4),4)
                    for y in range(max(0,math.floor(top/4)*4),min(1080,math.ceil(bottom)+4),4))
    by=Counter()
    for x,y in test:
        direction=(f+r*((x+.5-960)/focal)+up*((540-y-.5)/focal)).normalized()
        h,p,n,i,o,m=sc.ray_cast(dg,eye,direction)
        if h and o.name in names:by[o.name]+=1
    return {"eye":list(eye),"target":target,"hfov":hfov,"stridePx":4,"firstHits":dict(by)}

views={"walk-in":hits((590,0,168),(838,0,118),76,chair.objects)}
for s in (-1,1):
    views[f"entry-look-up-{s}"]=hits((480,0,168),(556,s*161,237),85,roof.objects)
if len(views['walk-in']['firstHits'])<5 or any(not v["firstHits"] for v in views.values()):
    raise ValueError(views)
if clear_x-door_x<23 or min(lip_separation)<1.2 or min(guide_gaps)<.065:
    raise ValueError((clear_x-door_x,lip_separation,guide_gaps))
report={"source":source.name,"units":"cm","entryMinX":clear_x,
        "doorFullTravelProjectedXSeparation":clear_x-door_x,"fixedDoorFrameSeparationX":clear_x-fixed_x,
        "minZOfRoofReturn":min(p.z for p in roofverts),"liftLipOpenClearDepthAtZ146_55":lip_separation,
        "postToSoftWiperRadialGap":guide_gaps,"views":views,
        "basis":"Complete editable source ray first-hits at 1920x1080; not Shipping photos."}
out.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
print(report,flush=True)
