"""Read back local mount fits and check new hand controls against existing solid geometry."""
import bpy
import json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

scene=bpy.context.scene
deps=bpy.context.evaluated_depsgraph_get()
group=bpy.data.collections["K01 original | berth selector and structural tongue"]
local=[o for o in group.objects if o.name.startswith(("K01 selector | folded tapered","K01 selector | elastomer palm","K01 selector | soft ribbed","K01 selector | concave accept"))]
def bounds(o):
    corners=[o.matrix_world@Vector(p) for p in o.bound_box]
    return ([min(v[i] for v in corners) for i in range(3)],[max(v[i] for v in corners) for i in range(3)])
def box_intersects(a,b):
    return all(a[0][i]<=b[1][i] and b[0][i]<=a[1][i] for i in range(3))
def tree(o):
    ev=o.evaluated_get(deps);me=ev.to_mesh()
    try:
        vs=[ev.matrix_world@v.co for v in me.vertices];me.calc_loop_triangles()
        return BVHTree.FromPolygons(vs,[tuple(t.vertices) for t in me.loop_triangles],all_triangles=True)
    finally:ev.to_mesh_clear()
lchecks={o.name:(bounds(o),tree(o)) for o in local}
hits={}
groups={g.name for g in bpy.data.collections if g.get("inspectionBatch")}
for o in scene.objects:
    if o.hide_render or o.type != 'MESH' or any(g.name in groups for g in o.users_collection):continue
    bb=bounds(o);cs=[n for n,(b,t) in lchecks.items() if box_intersects(b,bb)]
    if not cs:continue
    old=tree(o)
    for n in cs:
        k=len(old.overlap(lchecks[n][1]))
        if k:hits[n+" / "+o.name]=k
def centres(prefix):
    return sorted([bounds(o) for o in scene.objects if o.name.startswith(prefix) and not o.hide_render],
                  key=lambda box:box[0][1])
a=centres("K01 selector | bolt-down heel")
b=centres("Bridge | machined island mating land")
contact=[{"centreY":round((x[0][1]+x[1][1])/2,3),"verticalGapCm":round(x[0][2]-y[1][2],6),
          "inPlaneOverlapCm":[round(min(x[1][i],y[1][i])-max(x[0][i],y[0][i]),3) for i in (0,1)]}
          for x,y in zip(a,b)]
result={"carrierPads":contact,"handControlIntersectionsWithExisting":hits,
        "thumbwheelCentreCM":list(group["thumbwheelCentreCM"]),
        "check":"evaluated triangles of control carrier, palm support, wheel and key vs visible baseline meshes; pad footprints before edge bevel"}
(Path(bpy.data.filepath).parent/"control-fit.json").write_text(json.dumps(result,indent=2),encoding="utf8")
print(json.dumps(result))
