"""Detect switches intruding into the existing hand controls at the pictured pose."""
from pathlib import Path
import json
import sys
import bpy
from mathutils.bvhtree import BVHTree

scene=bpy.context.scene
graph=bpy.context.evaluated_depsgraph_get()
def tree(o):
    e=o.evaluated_get(graph)
    m=e.to_mesh()
    verts=[e.matrix_world@v.co for v in m.vertices]
    faces=[tuple(f.vertices) for f in m.polygons]
    e.to_mesh_clear()
    return BVHTree.FromPolygons(verts,faces)

switches=[o for o in scene.objects if o.name.startswith("Page hardware |") and "plunger" in o.name]
targets=[o for o in scene.objects if o.type=="MESH" and not o.hide_render
         and o.name.startswith(("Throttle |","Throttle track |","Lever travel |","Friction trim |","K01 hand |"))]
obstacles=[(o.name,tree(o)) for o in targets]
intersections=[]
for o in switches:
    key=tree(o)
    intersections.extend([o.name,n] for n,t in obstacles if key.overlap(t))
result={"source":Path(bpy.data.filepath).name,"scope":"Visible button caps against native throttle and berth control; docked pose",
        "caps":len(switches),"existingParts":len(obstacles),"intersections":intersections}
if len(switches)!=4 or not obstacles:raise RuntimeError("Missing camera-state geometry")
Path(sys.argv[-1]).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
print(result,flush=True)
