"""Render the exported nozzle mesh and its actual liner faces in studio grey."""
import json
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

lab=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(lab/"Tools"))
from K01Nozzle832.model import build as io

out=lab/"Automation/Evidence/K01Nozzle975"
review=out/"review"
review.mkdir(exist_ok=True)
name="batch_013_part_02516"
row=json.loads((out/"model/manifest.json").read_bytes())["parts"][name]
raw=io.source.batch_models(out/"model"/row["fbx"],{name})[name]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine="CYCLES"
scene.cycles.samples=12
scene.cycles.use_denoising=True
scene.render.resolution_x=530
scene.render.resolution_y=390
scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new("Studio")
scene.world.color=(.24,)*3
tris=io.source.triangles(raw)
slots=np.repeat(raw["mat"],raw["sizes"]-2)
objects=[]
for i,title in enumerate(("Throat","Six liners")):
    sel=tris[slots==i]
    m=bpy.data.meshes.new(title)
    m.from_pydata(raw["V"].tolist(),[],raw["corners"][sel].tolist())
    m.update()
    m.polygons.foreach_set("use_smooth",np.ones(len(sel),bool))
    m.normals_split_custom_set(raw["N"][sel].reshape(-1,3).tolist())
    obj=bpy.data.objects.new(title,m)
    scene.collection.objects.link(obj)
    mat=bpy.data.materials.new(title)
    grey=(.19,.42)[i]
    mat.diffuse_color=(grey,grey,grey,1)
    obj.data.materials.append(mat)
    objects.append(obj)

def aim(obj):
    obj.rotation_euler=(-obj.location).to_track_quat("-Z","Y").to_euler()

for loc,power,size in [((-3,-2,4),570,3),((-2,3,.3),220,2)]:
    light=bpy.data.lights.new("Softbox","AREA")
    light.energy=power
    light.size=size
    obj=bpy.data.objects.new("Softbox",light)
    scene.collection.objects.link(obj)
    obj.location=loc
    aim(obj)
cam=bpy.data.objects.new("Camera",bpy.data.cameras.new("Camera"))
scene.collection.objects.link(cam)
scene.camera=cam
cam.data.type="ORTHO"
cam.data.ortho_scale=3.55
for tag,loc,isolated in (("clay-front",(-5,0,0),False),("clay-oblique",(-4,-2.7,1.1),False),
                         ("clay-separated",(-2.5,-3.6,.8),True)):
    objects[0].hide_render=isolated
    cam.location=loc
    aim(cam)
    scene.render.filepath=str(review/(tag+".png"))
    bpy.ops.render.render(write_still=True)
