"""Display the exported FBXs, including the seal normally hidden by the door skin."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

lab=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(lab/"Tools"))
from K01Nozzle832.model import build as io

out=lab/"Automation/Evidence/K01DoorLeaf974"
review=out/"review"
review.mkdir(exist_ok=True)
rows=json.loads((out/"model/manifest.json").read_bytes())["parts"]
stock=json.loads((lab/"SourceData/import-manifest.json").read_bytes())["parts"]
parts={r["id"]:r for r in stock if r["kind"]=="visual" and "/BoardingPressureDoor/" in r["sourcePath"]}
raw=io.source.batch_models(lab/"SourceData/FBX/batch_005.fbx",set(parts))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine="CYCLES"
scene.cycles.samples=12
scene.cycles.use_denoising=True
scene.render.resolution_x=500
scene.render.resolution_y=390
scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new("Studio")
scene.world.color=(.30,)*3
mirror=np.array([.01,-.01,.01])
objects={}
for short,r in parts.items():
    name="batch_005_"+short
    orig=raw[short]
    if name in rows:
        orig=io.source.batch_models(out/"model"/rows[name]["fbx"],{name})[name]
    tris=io.source.triangles(orig)
    xyz=orig["V"]+(np.array(r["origin"])-[0,335,137])*mirror
    m=bpy.data.meshes.new(short)
    m.from_pydata(xyz.tolist(),[],orig["corners"][tris].tolist())
    m.update()
    m.polygons.foreach_set("use_smooth",np.ones(len(tris),bool))
    m.normals_split_custom_set(orig["N"][tris].reshape(-1,3).tolist())
    obj=bpy.data.objects.new(short,m)
    scene.collection.objects.link(obj)
    obj.location.x=-.45 if int(short[5:])<1102 else .45
    mat=bpy.data.materials.new(short)
    grey=.16 if short in ("part_01095","part_01106") else .44 if short in ("part_01090","part_01102") else .56
    mat.diffuse_color=(grey,grey,grey,1.)
    obj.data.materials.append(mat)
    objects[short]=obj

def aim(obj,xyz):
    obj.rotation_euler=(Vector(xyz)-obj.location).to_track_quat("-Z","Y").to_euler()

for loc,power,size in [((-2,-4,3),430,3),((3,-1,.4),110,1.5)]:
    data=bpy.data.lights.new("Softbox","AREA")
    data.energy=power
    data.size=size
    obj=bpy.data.objects.new("Softbox",data)
    scene.collection.objects.link(obj)
    obj.location=loc
    aim(obj,(0,0,0))
cam=bpy.data.objects.new("View",bpy.data.cameras.new("View"))
scene.collection.objects.link(cam)
scene.camera=cam
cam.data.type="ORTHO"
for file,eye,at,span in [("clay-closed",(1.1,-5,.15),(0,0,0),3.85),
                         ("clay-opening",(2.1,-4,-.50),(0,0,-.25),2.4),
                         ("clay-return",(.8,-2.2,-1.75),(0,-.06,-1.22),.7)]:
    if file=="clay-opening":
        for ob in objects.values():
            ob.location.x+=np.sign(ob.location.x)*.045125
    cam.data.ortho_scale=span
    cam.location=eye
    aim(cam,at)
    scene.render.filepath=str(review/(file+".png"))
    bpy.ops.render.render(write_still=True)
