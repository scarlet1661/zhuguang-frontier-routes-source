"""Photograph the checked B2 left flange alone and trace its overlap in the repair view."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import hashlib
import json
import math
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


LAB = Path(__file__).resolve().parents[2]
EVIDENCE = LAB / "Automation/Evidence"
FIRST = EVIDENCE / "PumpFlanges742"
B2 = FIRST / "relief-radius"
OUT = B2 / "occlusion-views"
sys.dont_write_bytecode = True
sys.path.insert(0, str(LAB.parent / "Starship-Interior/artifacts/gameplay-art/ART-K01-02-service-pump-v1/candidate-casing-p1/source"))
import fbx_raw

fbx_raw.parse_fbx = lru_cache(maxsize=7)(fbx_raw.parse_fbx)
read = lambda path: json.loads(path.read_bytes())
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
rows = {p["id"]: p for p in read(LAB / "SourceData/import-manifest.json")["parts"]}
flange = "part_01711"
center = np.array(rows[flange]["origin"])
to_bl = np.array([.01, -.01, .01])
eye = np.array([-819., -90., 169.])
target = np.array([-873., -177., 146.])
roi = (825, 488, 867, 551)  # Encloses the tip and both sides of the dark band in Shipping.
frame = (640, 440, 982, 727)
meshes, trees, inputs, groups = {}, {}, {}, {}


def from_fbx(path, node):
    fb = fbx_raw.model_mesh(str(path), node)
    faces = np.asarray(fb["polygons"], dtype=int)
    assert faces.shape[1] == 3
    points = np.asarray(fb["vertices"])[faces] * [100, -100, 100]
    normals = np.array(next(iter(fb["normals"].values()))).reshape(-1, 3, 3) * [1, -1, 1]
    return points, normals


def clay(name, value, metallic):
    material = bpy.data.materials.new(name)
    material.diffuse_color = (value, value, value, 1)
    material.use_nodes = True
    node = material.node_tree.nodes.get("Principled BSDF")
    node.inputs["Base Color"].default_value = (value, value, value, 1)
    node.inputs["Metallic"].default_value = metallic
    node.inputs["Roughness"].default_value = .43
    return material


def add_part(key, corners, normals, group, material):
    local = (corners + np.array(rows[key]["origin"]) - center) * to_bl
    verts, indices = np.unique(local.reshape(-1, 3), axis=0, return_inverse=True)
    faces = indices.reshape(-1, 3)
    mesh = bpy.data.meshes.new(key)
    mesh.from_pydata(verts.tolist(), [], faces.tolist())
    mesh.materials.append(material)
    if key == flange:
        mesh.materials.append(seal)
    for i, polygon in enumerate(mesh.polygons):
        polygon.use_smooth = True
        if key == flange and np.allclose(np.hypot(corners[i, :, 1], corners[i, :, 2]), 9.4, atol=.005):
            polygon.material_index = 1
    loop_normals = normals.reshape(-1, 3) * [1, -1, 1]
    mesh.normals_split_custom_set(loop_normals.tolist())
    mesh.update()
    ob = bpy.data.objects.new(key, mesh)
    bpy.context.collection.objects.link(ob)
    groups[key], meshes[key] = group, ob
    trees[key] = BVHTree.FromPolygons(verts.tolist(), faces.tolist(), all_triangles=True)
    if key == flange:
        edges = np.concatenate((faces[:, [0,1]], faces[:, [1,2]], faces[:, [2,0]]))
        edge, count = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
        fgeom = np.cross(verts[faces[:,1]]-verts[faces[:,0]], verts[faces[:,2]]-verts[faces[:,0]])
        return dict(triangles=len(faces), weldedVertices=len(verts), edges=len(edge),
                    openEdges=int((count==1).sum()), nonManifoldEdges=int((count!=2).sum()),
                    zeroAreaTriangles=int((np.linalg.norm(fgeom,axis=1)<1e-12).sum()),
                    eulerCharacteristic=len(verts)-len(edge)+len(faces))


def aim(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat("-Z", "Y").to_euler()


def set_light(name, pos, dest, power, size):
    lamp = bpy.data.lights.new(name, "AREA")
    lamp.energy, lamp.shape, lamp.size = power, "DISK", size
    ob = bpy.data.objects.new(name, lamp)
    bpy.context.collection.objects.link(ob)
    ob.location = pos
    aim(ob, dest)


def set_camera(pos, look):
    cam.location = pos
    aim(cam, look)
    bpy.context.view_layer.update()


def save_view(name):
    if selected_views and name not in selected_views:
        return
    scene.render.filepath = str(OUT / (name+".png"))
    bpy.ops.render.render(write_still=True)


def join_tree(keys):
    points, faces, owner = [], [], []
    for k in keys:
        mesh = meshes[k].data
        n = len(points)
        points.extend(v.co[:] for v in mesh.vertices)
        faces.extend(tuple(i+n for i in p.vertices) for p in mesh.polygons)
        owner.extend([k]*len(mesh.polygons))
    return BVHTree.FromPolygons(points, faces, all_triangles=True), owner


def trace_tip():
    assembly, owner = join_tree(meshes)
    with_no_can, unclamped_owner = join_tree(k for k in meshes if groups[k] != "canister")
    with_no_upper, no_upper_owner = join_tree(k for k in meshes if k != "part_01586")
    x0,y0,x1,y1 = roi
    pos = Vector((eye-center)*to_bl)
    fw=(target-eye)/np.linalg.norm(target-eye)
    right=np.cross([0,0,1],fw); right/=np.linalg.norm(right)
    up=np.cross(fw,right)
    focal=960/math.tan(math.radians(38))
    hidden, all_hits, after, revealed_by_upper, samples = Counter(), Counter(), Counter(), Counter(), []
    for y in range(y0,y1):
        for x in range(x0,x1):
            ray=Vector((fw+right*(x+.5-960)/focal+up*(540-y-.5)/focal)*to_bl).normalized()
            full = assembly.ray_cast(pos,ray)
            if full[2] is None:
                continue
            key = owner[full[2]]
            all_hits[key]+=1
            if key=="part_01586":
                behind=with_no_upper.ray_cast(pos,ray)
                if behind[2] is not None:
                    revealed_by_upper[no_upper_owner[behind[2]]]+=1
            bare = with_no_can.ray_cast(pos,ray)
            if bare[2] is None:
                continue
            after[unclamped_owner[bare[2]]]+=1
            if unclamped_owner[bare[2]]==flange and key!=flange:
                hidden[key]+=1
                samples.append((x,y,key,round((bare[3]-full[3])*100,3)))
    proof = {}
    for key, pixels in hidden.items():
        points = [p for p in samples if p[2]==key]
        proof[key] = dict(pixels=pixels, representative=points[len(points)//2],
                          separationAlongSightCm=[min(p[3] for p in points),max(p[3] for p in points)])
    return dict(region1080=roi,fullFirstHit=all_hits,firstHitWithCanisterHidden=after,
                foregroundWithFlangeBehind=proof, nextHitAfterHidingUpperClamp=revealed_by_upper)


def cross_contacts():
    result={}
    verts = [v.co.copy() for v in meshes[flange].data.vertices]
    for key in ("part_01582","part_01585","part_01586"):
        tree=trees[key]
        overlap=trees[flange].overlap(tree)
        # Count flange vertices strictly inside the canister shell by ray parity. A non-axis
        # direction avoids coplanar surfaces; a second direction checks the deepest witness.
        direction=Vector((.337,.851,.402)).normalized()
        def inside(point, ray):
            pos, crossings=point.copy(), 0
            while True:
                hit=tree.ray_cast(pos,ray)
                if hit[0] is None:
                    return bool(crossings%2)
                crossings+=1
                pos=hit[0]+ray*.000001
        intruding=[(tree.find_nearest(v)[3],i) for i,v in enumerate(verts)
                   if inside(v,direction) and tree.find_nearest(v)[3]>.00001]
        record = dict(intersectingTrianglePairs=len(overlap),flangeVerticesInside=len(intruding))
        if intruding:
            distance,index=max(intruding)
            assert inside(verts[index], Vector((-.621,.199,.758)).normalized())
            record.update(deepestSampleToCanisterSurfaceCm=round(distance*100,3),
                          sampleShipCm=np.round(np.array(verts[index])/to_bl+center,3).tolist())
        result[key]=record
    return result


OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
metal, fastener, seal = clay("Grey casting",.34,.24), clay("Grey hardware",.39,.23), clay("Gasket",.10,.04)
housing, can, collar = clay("Pump and elbow",.29,.12), clay("Neighbour canister",.23,.11), clay("Canister clamp",.16,.13)
modified=read(B2/"geometry.json")["parts"]
first=read(FIRST/"geometry.json")["parts"]
b2detail = None
for key in [flange]+["part_%05d"%i for i in range(1713,1719)]:
    root = B2 if key==flange else FIRST
    p = (modified if key==flange else first)[key]["lods"][0]
    f = root/"fbx"/p["file"]
    assert sha(f)==p["sha256"]
    inputs[key]=dict(file=str(f.relative_to(LAB)),sha256=p["sha256"])
    stats=add_part(key,*from_fbx(f,f.stem),"flange",metal if key==flange else fastener)
    if key==flange:
        b2detail=stats

product = read(EVIDENCE/"Workbay589/production-assets.json")["assets"]
with np.load(EVIDENCE/"Workbay589/expected.npz") as z:
    for num in range(1582,1587):
        key=f"part_{num:05d}"
        path=f"Content/Wayfarer/Inspection589/Workbay/Meshes/{key}.uasset"
        assert sha(LAB/path)==product[path]
        inputs[key]=dict(file=path,sha256=product[path],meshReference="Workbay589/expected.npz")
        add_part(key,z[key+"_0_p"],z[key+"_0_n"],"canister",can if num==1582 else collar)
for num in [1587,1588,1589,*range(1590,1596),1710,1712]:
    key=f"part_{num:05d}"
    f=LAB/"SourceData/FBX"/rows[key]["fbx"]
    add_part(key,*from_fbx(f,key),"canister" if num<1600 else "pump",housing if num==1710 else can)
    inputs[key]=dict(file=str(f.relative_to(LAB)),node=key)
cas=read(EVIDENCE/"PumpShoulder741/neck-r2/geometry.json")["lods"][0]
f=Path(cas["file"]); assert sha(f)==cas["sha256"]
inputs["part_01700"]=dict(file=str(f.relative_to(LAB)),sha256=cas["sha256"])
add_part("part_01700",*from_fbx(f,f.stem),"pump",housing)

record=dict(scope="MAIN742 isolated B2; C is a design image only",inputs=inputs,topology=b2detail,
            sourceCapture=str((B2/"shipping/1080/pump-withdraw.png").relative_to(LAB)),
            camera=dict(eye=eye.tolist(),target=target.tolist(),horizontalFOV=76,renderCrop=frame),
            occlusion=trace_tip(),contacts=cross_contacts())
old_asset="Content/Wayfarer/Meshes/batch_009_part_01711.uasset"
stock_digest=read(FIRST/"native-ready.json")["inputs"]["bindings"][old_asset]
assert sha(LAB/old_asset)==stock_digest
old_corners,_ = from_fbx(LAB/"SourceData/FBX"/rows[flange]["fbx"],flange)
verts,ind=np.unique((old_corners*to_bl).reshape(-1,3),axis=0,return_inverse=True)
old_tree=BVHTree.FromPolygons(verts.tolist(),ind.reshape(-1,3).tolist(),all_triangles=True)
record["originalDesktopFlange"]=dict(nativeOriginalSha256=stock_digest,triangles=len(old_corners),
    trianglePairsWithUpperClamp=len(old_tree.overlap(trees["part_01586"])))
assert record["topology"]["nonManifoldEdges"]==0 and record["topology"]["zeroAreaTriangles"]==0
(OUT/"geometry-and-sightline.json").write_text(json.dumps(record,indent=2)+"\n",encoding="utf-8")
print("ORIGINAL CAMERA",json.dumps(record["occlusion"]),flush=True)
print("MESH INTERSECTIONS",json.dumps(record["contacts"]),flush=True)

scene=bpy.context.scene
selected_views=set(sys.argv[sys.argv.index("--")+1:]) if "--" in sys.argv else set()
scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=20
scene.cycles.use_denoising=True
scene.render.threads_mode="FIXED";scene.render.threads=6
scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new("Grey studio")
scene.world.use_nodes=True
world=scene.world.node_tree.nodes.get("Background")
world.inputs[0].default_value=(.18,.19,.20,1);world.inputs[1].default_value=.48
set_light("Large key",(.32,-.42,.70),(0,0,0),9,.47)
set_light("Rear softbox",(-.36,.29,.39),(0,0,0),5,.35)
set_light("Low fill",(-.40,-.28,.08),(0,0,0),1.3,.32)
cd=bpy.data.cameras.new("Inspection lens")
cam=bpy.data.objects.new("Inspection lens",cd)
bpy.context.collection.objects.link(cam);scene.camera=cam
cd.clip_start=.006;cd.clip_end=15
cd.sensor_fit="HORIZONTAL";cd.sensor_width=36;cd.lens=18/math.tan(math.radians(38))
set_camera((eye-center)*to_bl,(target-center)*to_bl)
scene.render.resolution_x,scene.render.resolution_y=1920,1080
scene.render.use_border=scene.render.use_crop_to_border=True
scene.render.border_min_x,scene.render.border_max_x=frame[0]/1920,frame[2]/1920
scene.render.border_min_y,scene.render.border_max_y=1-frame[3]/1080,1-frame[1]/1080
save_view("clay-assembly")
meshes["part_01586"].hide_render=True
save_view("clay-hide-upper-clamp")
for k,ob in meshes.items():
    if groups[k]=="canister": ob.hide_render=True
save_view("clay-hide-canister")
for k,ob in meshes.items():
    ob.hide_render=groups[k]!="flange"
scene.render.use_border=scene.render.use_crop_to_border=False
scene.render.resolution_x,scene.render.resolution_y=560,480
cd.type="ORTHO";cd.ortho_scale=.282
for name,pos in (("front",(.65,0,0)),("front-three-quarter",(.50,-.49,.22)),
                 ("edge",(0,-.6,.01)),("rear",(-.65,-.19,.09))):
    set_camera(pos,(0,0,0))
    save_view("grey-"+name)
