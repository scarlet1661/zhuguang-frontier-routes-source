"""Check the authored R9 additions against the original live display apertures and controls."""
from collections import Counter
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


fit=Path(bpy.data.filepath).parent
geometry=fit.parent
dg=bpy.context.evaluated_depsgraph_get()
objects=[o for col in bpy.data.collections if col.name.startswith("R9 |") for o in col.objects if o.type=="MESH"]
def tree(objects):
    points,faces,owners=[],[],[]
    for src in objects:
        o=src.evaluated_get(dg)
        mesh=o.to_mesh()
        mesh.calc_loop_triangles()
        off=len(points)
        points.extend(o.matrix_world@p.co for p in mesh.vertices)
        for tri in mesh.loop_triangles:
            faces.append(tuple(i+off for i in tri.vertices))
            owners.append(src.name)
        o.to_mesh_clear()
    return BVHTree.FromPolygons(points,faces,all_triangles=True),owners

new,names=tree(objects)
planes=json.loads((geometry/"native-r8/screen-planes.json").read_bytes())
camera=json.loads((geometry.parent/"K01HelmClayOptions/k01-line-cockpit/day/cameras.json").read_bytes())
eye=Vector(camera["pilot-workspace"]["eye"])
screens={}
for role,points in planes.items():
    a,b,c,d=map(Vector,points)
    count=0
    hits=Counter()
    for j in range(41):
        for i in range(85):
            x=.002+.996*i/84
            y=.002+.996*j/40
            ray=a.lerp(b,x).lerp(d.lerp(c,x),y)-eye
            hit,_,idx,_=new.ray_cast(eye,ray.normalized(),ray.length)
            if hit is not None:
                hits[names[idx]]+=1
            count+=1
    screens[role]={"samples":count,"newForegroundHits":dict(hits)}

moving=[o for o in bpy.data.objects if o.type=="MESH" and not o.hide_render and
        o.name.startswith(("Rocker station | crowned paddle","Rocker paddle | moulded touch ridge",
                           "Navigation | thumb-cupped wheel","Sidestick | tapered deployment bellows",
                           "Sidestick | short socketed control shaft","Entry key |",
                           "K01 pedals | moulded sole tread","K01 pedals | flanged footplate"))]
existing,other_names=tree(moving)
# The retaining band is designed to capture the fixed rubber bellows' bottom flange.
pairs=Counter((names[a],other_names[b]) for a,b in new.overlap(existing))
contacts=[{"new":n,"retained":m,"trianglePairs":k} for (n,m),k in pairs.items()]
unexpected=[p for p in contacts if not ("lower bellows retaining band" in p["new"] and
                                        "deployment bellows" in p["retained"])]
report={"source":str(bpy.data.filepath),"eye":list(eye),"screens":screens,
        "R9parts":len(objects),"originalControlMeshes":len(moving),
        "controlRestingPoseContacts":contacts,"unexpectedContacts":unexpected}
dst=geometry/"craft-r9/visible-controls.json"
dst.write_text(json.dumps(report,indent=1),encoding="utf-8")
print(screens,unexpected[:10],flush=True)
if unexpected or any(v["newForegroundHits"] for v in screens.values()):
    raise ValueError("Unexpected obstruction; inspect the named part")
