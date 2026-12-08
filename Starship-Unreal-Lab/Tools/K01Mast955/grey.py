"""Orthographic assembly and joint details from the actual exported meshes."""
import json
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector

lab=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(lab/"Tools"))
from K01Nozzle832.model import build as io
out=lab/"Automation/Evidence/K01Mast955"
rev=out/"review"
rev.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
mats={}
for slot,value in [("mat_0034",.21),("mat_0032",.40),("mat_0031",.30),("mat_0033",.47)]:
    mat=bpy.data.materials.new(slot)
    mat.use_nodes=True
    bs=mat.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value=(value,value,value,1)
    bs.inputs["Roughness"].default_value=.45
    mats[slot]=mat

def cm(p):
    return Vector(np.array(p)*[.01,-.01,.01])

def place(key,r,pivot):
    tri=io.source.triangles(r)
    me=bpy.data.meshes.new(key)
    me.from_pydata(r["V"].tolist(),[],r["corners"][tri].tolist())
    for slot in r["slots"]:me.materials.append(mats[slot])
    me.polygons.foreach_set("material_index",np.repeat(r["mat"],r["sizes"]-2).astype(np.int32))
    me.polygons.foreach_set("use_smooth",np.ones(len(tri),dtype=bool))
    me.normals_split_custom_set(r["N"][tri].reshape(-1,3).tolist())
    ob=bpy.data.objects.new(key,me)
    scene.collection.objects.link(ob)
    ob.location=cm(pivot)

assembly="--platform" in sys.argv
for folder in (["model","guards"] if assembly else ["model"]):
    for key,row in json.loads((out/folder/"manifest.json").read_bytes())["parts"].items():
        if not assembly and row["pivot"][0]<0:continue
        place(key,io.source.batch_models(out/folder/row["fbx"],{key})[key],row["pivot"])
if assembly:
    for key,r in io.source.batch_models(lab/"SourceData/FBX/batch_002.fbx",
        {"part_00497","part_00500"}).items():
        place(key,r,io.ORIGINS[key])

camera=bpy.data.objects.new("Review camera",bpy.data.cameras.new("Camera"))
scene.collection.objects.link(camera)
scene.camera=camera
camera.data.type="ORTHO"
scene.world=bpy.data.worlds.new("World")
scene.world.color=(.12,.13,.14)
center=cm([130,637,-50])
for pos,energy,size in [((260,880,225),250,2.8),((-30,700,100),195,2.2),((380,440,-30),250,2.0)]:
    l=bpy.data.lights.new("area","AREA");l.energy=energy;l.shape="DISK";l.size=size
    ob=bpy.data.objects.new("White light",l);scene.collection.objects.link(ob)
    ob.location=cm(pos);ob.rotation_euler=(center-ob.location).to_track_quat("-Z","Y").to_euler()
scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=12;scene.cycles.use_denoising=True
scene.render.resolution_percentage=100
views=[
    ("whole",(345,771,4),(125,636,-52),2.44,410,650),
    ("fork",(195,678,80),(130,628,38),.58,520,360),
    ("saddle",(220,737,-96),(105,651,-151),.72,520,360)]
if assembly:
    views=[("platform",(370,930,90),(0,645,-53),3.78,650,510)]
for key,eye,aim,scale,w,h in views:
    camera.location=cm(eye)
    camera.rotation_euler=(cm(aim)-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.ortho_scale=scale
    scene.render.resolution_x=w;scene.render.resolution_y=h
    scene.render.filepath=str(rev/("grey-"+key+".png"))
    bpy.ops.render.render(write_still=True)
