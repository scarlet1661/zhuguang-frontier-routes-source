"""Compare physically clear lines to the four pieces of glass in the two saved decks."""
from pathlib import Path
import json
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import argparse
import sys

base=Path(bpy.data.filepath).parent
def visible():
    scene=bpy.context.scene; deps=bpy.context.evaluated_depsgraph_get()
    eye=bpy.data.objects["K01 normal seated view"].matrix_world.translation.copy()
    names=("Transparency | front laminated pane","mfd-0-attitude","mfd-1-systems","mfd-2-nav")
    verts=[];faces=[];obj_ids=[];obj_names=[]
    for obj in scene.objects:
        if obj.type not in {"MESH","FONT","CURVE"} or obj.hide_render or obj.name in names:continue
        eval_obj=obj.evaluated_get(deps)
        if obj.name.startswith("Side transparency |"):continue
        bb=np.array([eval_obj.matrix_world@Vector(c) for c in eval_obj.bound_box])
        if bb[:,0].max()<eye.x-.1 or bb[:,0].min()>915 or bb[:,1].min()>211 or bb[:,1].max()<-211:continue
        m=eval_obj.to_mesh()
        if m is None:continue
        try:
            n=len(verts)
            pts=np.empty(len(m.vertices)*3,dtype=np.float32);m.vertices.foreach_get("co",pts)
            tr=np.array(eval_obj.matrix_world);verts.extend((pts.reshape(-1,3)@tr[:3,:3].T+tr[:3,3]).tolist())
            m.calc_loop_triangles();tris=np.empty(len(m.loop_triangles)*3,dtype=np.int32)
            m.loop_triangles.foreach_get("vertices",tris)
            faces.extend((tris.reshape(-1,3)+n).tolist());obj_ids.extend([len(obj_names)]*len(m.loop_triangles))
            obj_names.append(obj.name)
        finally: eval_obj.to_mesh_clear()
    tree=BVHTree.FromPolygons(verts,faces,all_triangles=True)
    results={};objects={}
    for name in names:
        obj=bpy.data.objects[name];world=[obj.matrix_world@v.co for v in obj.data.vertices]
        corners={tuple(round(a,4) for a in pt):pt for pt in world}
        q=list(corners.values())
        assert len(q)==4,(name,len(q))
        middle=sum(q,Vector((0,0,0)))/4
        horizontal=(q[0]-middle).normalized()
        normal=(q[1]-q[0]).cross(q[2]-q[0]).normalized()
        vertical=normal.cross(horizontal)
        q.sort(key=lambda pt:np.arctan2((pt-middle).dot(vertical),(pt-middle).dot(horizontal)))
        count=(370,205) if name==names[0] else (23,13)
        mask=[];hit_names=[]
        for j in range(count[1]):
            t=(j+.5)/count[1];a=q[0].lerp(q[3],t);b=q[1].lerp(q[2],t)
            for i in range(count[0]):
                target=a.lerp(b,(i+.5)/count[0]);d=target-eye
                hit=tree.ray_cast(eye,d.normalized(),d.length-.015)
                mask.append(hit[0] is None)
                hit_names.append(None if hit[0] is None else obj_names[obj_ids[hit[2]]])
        results[name]=np.array(mask)
        objects[name]=hit_names
    return results,objects,list(eye)

parser=argparse.ArgumentParser()
parser.add_argument("--before",type=Path, default=base.parent/"flightdeck-reviewed/K01-E2-flightdeck.blend")
args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
before_file=args.before.resolve()
candidate=Path(bpy.data.filepath)
after,who,eye=visible()
bpy.ops.wm.open_mainfile(filepath=str(before_file))
before,_,old_eye=visible()
assert old_eye==eye
results={}
for n in after:
    lost=before[n]&~after[n]; culprits={}
    for i in np.where(lost)[0]:
        obj=who[n][i];culprits[obj]=culprits.get(obj,0)+1
    results[n]={"sampled":len(after[n]),"clearBefore":int(before[n].sum()),
                "clearAfter":int(after[n].sum()),"newlyCovered":int(lost.sum()),"occluders":culprits}
print(json.dumps(results))
(base/"sightcheck.json").write_text(json.dumps({"baseline":before_file.name,"model":candidate.name,
      "eyeCm":eye,"test":"physical rays to glass, frontmost solids in each reopened model","rays":results},indent=2))
