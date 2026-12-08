"""Test the visible defects from native game pixels against the edited ship-space parts."""
import bpy, hashlib, json, math, sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
here=Path(__file__).resolve().parent
sys.path.insert(0, str(here))
from r14_brow_fit import apply

out=here.parents[2]/"Automation/Evidence/K01HelmIntegration/craft-r14"
out.mkdir(exist_ok=True)
d=json.loads((out.parent/"craft-r13/inspection/detail-first-surfaces.json").read_bytes())
eye=Vector((833,105,178))
forward=(Vector((919.83665,109.00784,128.56992))-eye).normalized()
right=forward.cross(Vector((0,0,1))).normalized()
up=right.cross(forward).normalized()
slope=math.tan(math.radians(66)/2)
names=["Binnacle | moulded brow end return","Instrument joint | sill joint underlap.001"]
def probe():
    g=bpy.context.evaluated_depsgraph_get()
    trees={name:BVHTree.FromObject(bpy.data.objects[name],g) for name in names}
    result={}
    for label, stack in d.items():
        if not label.startswith("cheek ") or not stack or stack[0][1] not in names:continue
        x,y=map(int,label.split("(")[1][:-1].split(","))
        ray=(forward+right*((2*(x+.5)/1920-1)*slope)+up*((1-2*(y+.5)/1080)*1080/1920*slope)).normalized()
        name=stack[0][1]; ob=bpy.data.objects[name];inv=ob.matrix_world.inverted();p=trees[name].ray_cast(inv@eye, inv.to_3x3()@ray)[0]
        hit=(ob.matrix_world@p-eye).length if p is not None else None
        behind=next(row for row in stack if row[1] not in names)
        result[f"{x},{y}"]={"asset":name,"nativeBeforeCm":stack[0][0],"first": name if hit is not None and hit<behind[0] else behind[1],
                             "modifiedPartHitCm":hit,"backgroundCm":behind[0]}
    return result

evidence=out/"demist-player-pixels.json"
if "r13.blend" in bpy.data.filepath:
    old=probe()
    apply()
else:
    old=json.loads(evidence.read_bytes())["base"]
bpy.context.view_layer.update()
new=probe()
for pixel in ("1651,941","1655,950","1671,945","1703,997","1708,1001","1709,1002","1105,907","1100,911"):
    if old[pixel]["first"]!=old[pixel]["asset"] or new[pixel]["first"]==old[pixel]["asset"]:
        raise ValueError(("Exposed tip survived at",pixel))
for pixel in ("1732,973","1740,982"):
    if old[pixel]["first"]!=new[pixel]["first"]:
        raise ValueError(("The retained brow root has moved",pixel))
with Path(bpy.data.filepath).open("rb") as f:
    fingerprint=hashlib.file_digest(f,'sha256').hexdigest()
checks = {"sourceFile":bpy.data.filepath,"sha256":fingerprint,"originalCamera":{"eye":[833,-105,178],"horizontalFov":66},"base":old,"candidate":new}
evidence.write_text(json.dumps(checks,indent=2))
for k,v in new.items():print(k,old[k]["first"],"->",v["first"])

