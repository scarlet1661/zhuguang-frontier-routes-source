"""Verify the opaque service recess from the cabin and at oblique angles."""
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0,str(Path(__file__).resolve().parent))
from r12_service_well import build

base=("Sidewall service |","Starboard | gasper panel","Starboard | inner liner",
      "Cabin air |","Captive quarter turn |")
objects=[o for o in bpy.data.objects if o.type=="MESH" and o.name.startswith(base)
         and min((o.matrix_world@Vector(p)).y for p in o.bound_box)<-209]
group=build()
bpy.context.view_layer.update()
graph=bpy.context.evaluated_depsgraph_get()

def inner_tree(objs):
    verts,faces,owners=[],[],[]
    for obj in objs:
        evaluated=obj.evaluated_get(graph)
        mesh=evaluated.to_mesh()
        start=len(verts)
        verts.extend(evaluated.matrix_world@v.co for v in mesh.vertices)
        mesh.calc_loop_triangles()
        for tri in mesh.loop_triangles:
            faces.append(tuple(start+i for i in tri.vertices))
            owners.append(obj.name)
        evaluated.to_mesh_clear()
    return BVHTree.FromPolygons(verts,faces,all_triangles=True),owners

def foremost(surfaces,reference,direction):
    tree,owners=surfaces
    ray=Vector(direction).normalized()
    start=Vector(reference)-ray*20.
    for _ in range(40):
        p,normal,index,_=tree.ray_cast(start,ray,38)
        if p is None or p.y<-230.:
            return None
        if normal.dot(ray)<-.001:
            return owners[index]
        start=p+ray*.0004
    raise ValueError("Unexpected number of surfaces along a ray")

prior=inner_tree(objects)
final=inner_tree([*objects,*group.objects])
rays=[(0,-1,0),(.75,-1,0),(-.75,-1,0),(.72,-1,.45),(-.72,-1,-.45)]
data=[]
for ray in rays:
    before=0;after=0;sample=0
    for u in range(104):
        for v in range(44):
            pt=(652.24+u*.5,-221.09,146.24+v*.5)
            before+=foremost(prior,pt,ray) is None
            after+=foremost(final,pt,ray) is None
            sample+=1
    data.append(dict(direction=ray,sampled=sample,unbackedBefore=before,unbackedAfter=after))
centres=[]
for x in (666.2,689.8):
    hits=[foremost(final,(x+offset,-221.09,157.06),(0,-1,0)) for offset in (.18,2.66,5.6)]
    assert all(label in str(name) for name,label in zip(hits,("dark throat","aimable gasper","retaining bezel"))),hits
    centres.append(hits)
out=Path(sys.argv[sys.argv.index("--")+1]);out.parent.mkdir(exist_ok=True,parents=True)
rec=dict(source=str(Path(bpy.data.filepath)),collection=group.name,objects=[o.name for o in group.objects],
         gasperCentresCm=[[666.2,157],[689.8,157]],centreSpacingCm=23.6,
         facingGaugeRangeCm=[.045,.125],viewRays=data,nozzleFirstHits=centres)
out.write_text(json.dumps(rec,ensure_ascii=False,indent=2),encoding="utf8")
print(rec)
assert any(r["unbackedBefore"] for r in data) and all(r["unbackedAfter"]==0 for r in data),data

