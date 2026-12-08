"""Compare the installed terminal and the corrected moulding from the recorded demist view."""
import bpy, json, math, sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

here=Path(__file__).resolve().parent;sys.path.insert(0,str(here))
from r15_boot_terminal import NAME,apply

ev=here.parents[2]/"Automation/Evidence/K01HelmIntegration"
out=ev/"craft-r15";out.mkdir(exist_ok=True)
rows=json.loads((ev/"craft-r13/inspection/detail-first-surfaces-r14.json").read_bytes())
eye=Vector((833,105,178));f=(Vector((919.83665,109.00784,128.56992))-eye).normalized()
r=f.cross(Vector((0,0,1))).normalized();u=r.cross(f).normalized()
def sample():
    bpy.context.view_layer.update()
    g=bpy.context.evaluated_depsgraph_get();ob=bpy.data.objects[NAME]
    tr=BVHTree.FromObject(ob,g); mat=ob.matrix_world;inv=mat.inverted()
    hits={}
    for label,stack in rows.items():
        if not label.startswith("endcap") or stack[0][1]!=NAME:continue
        x,y=map(int,label.split("(")[1][:-1].split(","))
        ray=(f+math.tan(math.radians(33))*((2*(x+.5)/1920-1)*r+(1080-2*(y+.5))/1920*u)).normalized()
        p,_,_,_=tr.ray_cast(inv@eye,inv.to_3x3()@ray)
        d=(mat@p-eye).length if p is not None else 1e8
        next_hit=next(row for row in stack if row[1]!=NAME)
        hits[f"{x},{y}"]=NAME if d<next_hit[0] else next_hit[1]
    return hits

base=sample()
if bpy.data.filepath.endswith("r14.blend"):apply()
new=sample()
caps=[];mesh=bpy.data.objects[NAME].data
for face in list(mesh.polygons)[-2:]:
    points=[mesh.vertices[i].co for i in face.vertices]
    caps.append({"spreadYcm":max(p.y for p in points)-min(p.y for p in points),"flatShading":not face.use_smooth})
rec={"beforeIfStartingFromR14":base,"after":new,"endCaps":caps}
for pixel in ("1778,678","1777,677","1776,675"):
    if new[pixel]==NAME: raise ValueError(("A corner barb is still exposed",pixel))
if not all(c['spreadYcm']<1e-5 and c['flatShading'] for c in caps):raise ValueError(caps)
(out/"boot-edge-check.json").write_text(json.dumps(rec,indent=2))
print(rec)

