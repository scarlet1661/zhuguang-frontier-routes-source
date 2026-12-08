"""Show the local cheek, its underbody turn and the single formed piece on its own."""
import sys
from pathlib import Path
import json

import bpy
import numpy as np
from mathutils import Vector

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01Nozzle832.model import build as io

out=Path(sys.argv[sys.argv.index("--")+1]) if "--" in sys.argv else here.parents[1]/"Automation/Evidence"/here.name
review=out/"review"
review.mkdir(exist_ok=True)
row=next(iter(json.loads((out/"model/manifest.json").read_bytes())["parts"].values()))
raw=io.source.batch_models(out/"model"/row["fbx"],{row["part"]})[row["part"]]
mesh=io.read_surface(raw,100,np.array(row["pivot"]))
faces=np.array(mesh.faces)
slots=np.array(mesh.slots)
idx=np.arange(len(faces))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine="CYCLES"
scene.cycles.samples=12
scene.cycles.use_denoising=True
scene.world=bpy.data.worlds.new("Studio")
scene.world.color=(.30,)*3
scene.render.resolution_x=540
scene.render.resolution_y=350
scene.render.resolution_percentage=100
origin=np.array([955,219,-3])
groups={}
for key,mask,shade in [
    ("stock",(idx<row["originalTriangles"])&(faces[:,:,0].max(axis=1)>780)&(faces[:,:,1].max(axis=1)>60)&(faces[:,:,2].min(axis=1)<110),.32),
    ("shoe",(idx>=row["shoes"][1]["first"])&(slots==3),.23),
    ("shoulder",(idx>=row["shoes"][1]["first"])&(slots==0),.32),
    ("recesses",(idx>=row["shoes"][1]["first"])&~np.isin(slots,[0,3]),.13)]:
    src=faces[mask]
    if not len(src):continue
    me=bpy.data.meshes.new(key)
    pts=(src[:,:,:3]-origin)/100.
    me.from_pydata(pts.reshape(-1,3).tolist(),[],np.arange(pts.shape[0]*3).reshape(-1,3).tolist())
    me.update()
    me.polygons.foreach_set("use_smooth",np.ones(len(src),bool))
    me.normals_split_custom_set(src[:,:,3:6].reshape(-1,3).tolist())
    ob=bpy.data.objects.new(key,me)
    scene.collection.objects.link(ob)
    mat=bpy.data.materials.new(key)
    mat.use_nodes=True
    shader=mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value=(shade,shade,shade,1)
    shader.inputs["Roughness"].default_value=.44
    mat.diffuse_color=(shade,shade,shade,1)
    ob.data.materials.append(mat)
    groups[key]=ob

def aim(obj, target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()

for pos,power,size in [((3,2,5),620,3),((-3,3,1),300,3),((1,3,-3),140,2)]:
    light=bpy.data.lights.new("Softbox","AREA")
    light.energy=power;light.size=size
    ob=bpy.data.objects.new("Softbox",light)
    scene.collection.objects.link(ob);ob.location=pos;aim(ob,(0,0,0))
cam=bpy.data.objects.new("Camera",bpy.data.cameras.new("Camera"))
scene.collection.objects.link(cam);scene.camera=cam;cam.data.type="ORTHO"
for tag,eye,target,scale in [
    ("side",(2.5,4,1.2),(0,0,.05),3.15),
    ("under",(2.8,3,-2),(.02,0,-.08),3.15),
    ("separate",(2.8,4,-1.4),(0,0,.04),2.75)]:
    groups["stock"].hide_render=tag=="separate"
    cam.location=eye;aim(cam,target);cam.data.ortho_scale=scale
    scene.render.filepath=str(review/("clay-"+tag+".png"))
    bpy.ops.render.render(write_still=True)
