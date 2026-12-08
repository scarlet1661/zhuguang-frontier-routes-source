"""Build the detail pass from the reviewed B worktop without regenerating or overwriting it."""
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parent))
from forms import LAB,BASE,OUT,MIRROR
from station import refine_tray, refine_spout
from vessels import carafe, mug


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stock_key(n):
    return f"part_{n:05d}"


def merged_triangles(objects):
    pts=[]
    tris=[]
    for ob in objects:
        mesh=ob.data
        mesh.calc_loop_triangles()
        start=len(pts)
        pts.extend(v.co.copy() for v in mesh.vertices)
        tris.extend(tuple(start+i for i in f.vertices) for f in mesh.loop_triangles)
    return pts,tris


def bvh(points,triangles):
    return BVHTree.FromPolygons(points,triangles,all_triangles=True,epsilon=0.)


def fit(objects):
    fixed=bvh(*merged_triangles([objects[n] for n in (178,179,1343,1344,1348)]))
    points,tris=merged_triangles([objects[n] for n in (1345,1346,1347)])
    poses=[(0,.1+i*.3) for i in range(28)]+[(y,8.2) for y in range(1,32)]
    for y,z in poses:
        shift=Vector((0,-y,z))
        collisions=bvh([p+shift for p in points],tris).overlap(fixed)
        assert not collisions,("cup extraction intersects hardware",y,z,collisions[:4])
    # A small upward displacement excludes the designed contact on the two seat planes.
    hardware=bvh(*merged_triangles([objects[n] for n in (178,1345,1346,1347,1348)]))
    p,t=merged_triangles([objects[n] for n in (179,1343,1344)])
    assert not bvh([v+Vector((0,0,.06)) for v in p],t).overlap(hardware),"carafe clips the seat"
    rim=max(v.co.z for v in objects[1345].data.vertices)
    liquid=max(v.co.z for v in objects[1346].data.vertices)
    return dict(cupLiftCm=8.2,pullTowardsAisleCm=31,sampledCupPositions=len(poses),surfaceIntersections=0,
                carafeSeatHasNoPenetration=True,cupRimCm=round(rim,3),liquidHighestCm=round(liquid,3),
                liquidBelowRimCm=round(rim-liquid,3),cupHandleBearingDeg=28,carafeHandleBearingDeg=148)


source=BASE/"K01-Galley-Drink-B.blend"
assert sha(source)==json.loads((BASE/"review.json").read_bytes())["renderSource"]
bpy.ops.wm.open_mainfile(filepath=str(source))
bpy.context.preferences.filepaths.save_version=0
(OUT/"fbx").mkdir(parents=True,exist_ok=True)
rows={r["id"]:r for r in json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]}
actors={r["actor"]:r for r in json.loads((LAB/"SourceData/runtime-bindings.json").read_bytes())["actors"]}
ids=(178,179,1343,1344,1345,1346,1347,1348)
originals={n:bpy.data.objects[stock_key(n)] for n in ids}
for n,ob in originals.items():
    ob.name="B_"+stock_key(n)
    ob.data.name="B_"+stock_key(n)
body,cap,lug=carafe(originals[179])
cup,coffee,grip=mug()
objects={178:refine_tray(originals[178],originals[179]),179:body,1343:cap,1344:lug,
         1345:cup,1346:coffee,1347:grip,1348:refine_spout(originals[1348])}
for n in (179,1343,1344,1345,1346,1347):
    bpy.data.objects.remove(originals[n],do_unlink=True)
checks=fit(objects)
assert 2.35 < checks["liquidBelowRimCm"] < 2.6
info={}
for n,ob in objects.items():
    part=stock_key(n)
    ob.name=ob.data.name=part
    ob.data.calc_loop_triangles()
    faces=ob.data.loop_triangles
    assert min(f.area for f in faces)>1e-7,(part,"degenerate")
    assert len(ob.data.uv_layers)==2 and ob.matrix_world.is_identity
    row=rows[part]
    assert not actors[part]["collisionEnabled"] and not actors[part]["mechanism"]
    slots=[m.name for m in ob.data.materials]
    assert slots[0]==row["slots"][0] and len(slots)==len(set(slots)),(part,slots)
    asset="/Game/Wayfarer/Meshes/"+Path(row["fbx"]).stem+"_"+part
    xyz=np.array([tuple(v.co) for v in ob.data.vertices])*MIRROR-row["origin"]
    info[part]=dict(asset=asset,sourceTriangles=row["triangles"],triangles=len(faces),slots=slots,uvChannels=2,
                    pivot=row["origin"],bounds=[xyz.min(0).tolist(),xyz.max(0).tolist()])
(OUT/"geometry.json").write_text(json.dumps(dict(assets=info,clearance=checks,
    baseBlendSHA256=sha(source)),indent=2),encoding="utf8")
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"K01-Galley-Drink-B-Detail.blend"))
for n,ob in objects.items():
    item=info[stock_key(n)]
    shift=np.array(item["pivot"])*MIRROR
    for v in ob.data.vertices:
        v.co=(np.asarray(v.co)-shift)/100
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active=ob
    bpy.ops.export_scene.fbx(filepath=str(OUT/"fbx"/(Path(item["asset"]).name+".fbx")),use_selection=True,
                             object_types={"MESH"},axis_forward="-Y",axis_up="Z",apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_UNITS",mesh_smooth_type="OFF",bake_anim=False)
print("Eight detailed station meshes",sum(r["triangles"] for r in info.values()),"triangles",checks,flush=True)
