"""Two neutral studio views of the delivered boarding-side geometry."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE=Path(__file__).resolve().parent
LAB=HERE.parents[1]
shared_corner="--junction" in sys.argv
shallow="--shallow" in sys.argv or shared_corner
curved_frame="--curved-frame" in sys.argv or shallow
drive_joint="--drive-joint" in sys.argv or curved_frame
repair="--shoulder-joint" in sys.argv or drive_joint
flush="--flush" in sys.argv or repair
case="K01Boarding846" if drive_joint else "K01Boarding845" if repair else "K01Boarding844" if flush else "K01Boarding843"
if curved_frame:
    case="K01Boarding849" if shared_corner else "K01Boarding848" if shallow else "K01Boarding847"
OUT=LAB/"Automation/Evidence"/case/"review"
sys.path.insert(0,str(HERE.parent/"K01FacetedShell828"))
from review_model import fbx, tri_data

model=HERE.parent/case/"model"
report=json.loads((model/"manifest.json").read_bytes())
parts=dict(report["parts"])
if curved_frame and not shared_corner:
    donor=HERE.parent/"K01Boarding846/model"
    drive=json.loads((donor/"manifest.json").read_bytes())["parts"]["part_02488"]
    parts["part_02488"]={**drive,"fbx":str(donor/drive["fbx"])}
if drive_joint:
    donor=HERE.parent/"K01Boarding845/model"
    for key,row in json.loads((donor/"manifest.json").read_bytes())["parts"].items():
        if key not in parts:
            parts[key]={**row,"fbx":str(donor/row["fbx"])}
if flush and not repair:
    body=json.loads((HERE/"model/manifest.json").read_bytes())["parts"]["part_02484"]
    parts["part_02484"]={**body,"fbx":str(HERE/"model"/body["fbx"])}
rows={r["id"]:r for r in json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]}
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
OUT.mkdir(exist_ok=True,parents=True)
material=bpy.data.materials.new("Unpainted cast surface")
material.use_nodes=True
bs=material.node_tree.nodes.get("Principled BSDF")
bs.inputs["Base Color"].default_value=(.36,.36,.36,1)
bs.inputs["Roughness"].default_value=.64
def add(key, part, changed):
    faces,corners=tri_data(part)
    xyz=part["V"]+np.array(rows.get(key,{}).get("origin",[0,0,0]))*[.01,-.01,.01]
    for isolated,mask in ((True,changed),(False,~changed)):
        if not mask.any():continue
        mesh=bpy.data.meshes.new(key)
        mesh.from_pydata(xyz.tolist(),[],faces[mask].tolist())
        mesh.materials.append(material)
        mesh.update()
        if part["N"] is not None:
            mesh.polygons.foreach_set("use_smooth",np.ones(mask.sum(),bool))
            mesh.normals_split_custom_set(part["N"][corners[mask]].reshape(-1,3).tolist())
        obj=bpy.data.objects.new(key,mesh)
        scene.collection.objects.link(obj)
        obj["isolate"]=isolated
for key,spec in parts.items():
    part=fbx.batch_models(model/spec["fbx"],{key})[key]
    faces,_=tri_data(part)
    if key=="part_02484":
        # The numbered panel is stamped into the parent hull. Isolate only
        # the actual doorway assembly rather than slicing that hull into
        # an artificial panel along triangle boundaries.
        delta=np.zeros(len(faces),bool)
    elif key.startswith("batch_005_"):
        delta=np.full(len(faces),not drive_joint,bool)
    elif key=="part_02488":
        delta=np.zeros(len(faces),bool) if curved_frame and not shared_corner else (np.arange(len(faces))>=report["driveJointStart"])
    else:
        ids=np.arange(len(faces))
        delta=(ids>=report["doorStart"])&(ids<report["doorStart"]+report["doorFrameAdded"])
    add(key,part,delta)
fixed=["part_01114","part_00281"] if flush else ["part_01114","part_01126","part_01128","part_00281"]
for batch in sorted({rows[k]["fbx"] for k in fixed}):
    for key,p in fbx.batch_models(LAB/"SourceData/FBX"/batch,{k for k in fixed if rows[k]["fbx"]==batch}).items():
        add(key,p,np.zeros(len(tri_data(p)[0]),bool))
aim=Vector((2.4,-3.65,1.42))
if flush:
    aim=Vector((0,-3.62,1.26))
    key="part_02488"
    if not drive_joint:
        part=fbx.batch_models(HERE.parent/"K01Service838/model/part_02488.fbx",{key})[key]
        add(key,part,np.zeros(len(tri_data(part)[0]),bool))
if drive_joint:
    aim=Vector((-1.64,-3.83,1.50))
if curved_frame:
    aim=Vector((0,-3.62,1.50))
if shared_corner:
    aim=Vector((-1.50,-3.68,2.65))
for loc,power,size in [((2,-7,9),2500,5.0),((-3,-8,4),680,4.5),((7,1,6),1200,3)]:
    light=bpy.data.lights.new("Softbox","AREA")
    light.energy=power
    light.shape="DISK"
    light.size=size
    o=bpy.data.objects.new("Softbox",light)
    scene.collection.objects.link(o)
    o.location=loc
    o.rotation_euler=(aim-o.location).to_track_quat("-Z","Y").to_euler()
scene.world=bpy.data.worlds.new("Studio")
scene.world.use_nodes=True
scene.world.node_tree.nodes["Background"].inputs[0].default_value=(.12,.13,.14,1)
cam=bpy.data.objects.new("Camera",bpy.data.cameras.new("Camera"))
scene.collection.objects.link(cam)
scene.camera=cam
cam.data.type="ORTHO"
cam.data.ortho_scale=8.9 if drive_joint else 7.45 if repair else 6.15 if flush else 9.05
if curved_frame:
    cam.data.ortho_scale=7.35
if shared_corner:
    cam.data.ortho_scale=3.85
scene.render.engine="CYCLES"
scene.cycles.device="CPU"
scene.cycles.samples=5
scene.cycles.use_denoising=True
scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=890,470,100
for name,dir in [("boarding",(.22,-1,.18)),("fore",(.84,-1,.40))]:
    cam.location=aim+Vector(dir).normalized()*29
    cam.rotation_euler=(aim-cam.location).to_track_quat("-Z","Y").to_euler()
    for isolated in (False,True):
        for obj in scene.objects:
            if obj.type=="MESH":obj.hide_render=isolated and not obj["isolate"]
        scene.render.filepath=str(OUT/(name+("-parts" if isolated else "-assembly")+".png"))
        bpy.ops.render.render(write_still=True)
