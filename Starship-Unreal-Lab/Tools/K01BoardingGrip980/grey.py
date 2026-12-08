"""Photograph the installed, exported mesh in neutral clay, including the hidden side."""
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from K01BoardingGrip980.model import out,baseline,axes,key,f
import json
read=lambda p:json.loads(p.read_bytes())
mesh=f.batch_models(out/(key+".fbx"),{key})[key]
count=read(baseline/"manifest.json")["parts"][key]["triangles"]
xyz=mesh["V"]*axes
tri=mesh["corners"].reshape(-1,3)
normals=mesh["N"].reshape(-1,3,3)*[1,-1,1]
points=xyz[tri]
local=(points[:,:,0].max(1)>110)&(points[:,:,0].min(1)<166)&(points[:,:,2].max(1)>87)&(points[:,:,2].min(1)<174)&(points[:,:,1].max(1)>350)
scene=bpy.context.scene
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete()
def build(label,mask,gray):
    pp=points[mask][:,::-1,:]
    mesh_data=bpy.data.meshes.new(label)
    vv,ix=np.unique(pp.reshape(-1,3),axis=0,return_inverse=True)
    mesh_data.from_pydata(((vv-[140,369,130])*.01).tolist(),[],ix.reshape(-1,3).tolist())
    mesh_data.update()
    mesh_data.polygons.foreach_set("use_smooth",np.ones(len(pp),bool))
    mesh_data.normals_split_custom_set(normals[mask][:,::-1,:].reshape(-1,3).tolist())
    ob=bpy.data.objects.new(label,mesh_data);scene.collection.objects.link(ob)
    material=bpy.data.materials.new(label);material.diffuse_color=(gray,gray,gray,1);mesh_data.materials.append(material)
    return ob
installed=np.arange(len(tri))<count
wall=build("fixed pillar",local&installed,.32)
for slot,shade in (("K01_FootSteel",.48),("K01_WindowSeal",.19)):
    build(slot,(~installed)&(mesh['mat']==mesh['slots'].index(slot)),shade)
def aim(obj,pt=(0,.035,0)):
    obj.rotation_euler=(Vector(pt)-obj.location).to_track_quat("-Z","Y").to_euler()
scene.render.engine="CYCLES"; scene.cycles.samples=12;scene.cycles.use_denoising=True
scene.render.resolution_x=435;scene.render.resolution_y=410;scene.render.resolution_percentage=100
scene.world.color=(.30,)*3
for where,power,size in [((-1,1.5,1.8),90,.8),((1.2,.6,.7),45,.65)]:
    data=bpy.data.lights.new("softbox","AREA");data.energy=power;data.size=size
    ob=bpy.data.objects.new("softbox",data);scene.collection.objects.link(ob);ob.location=where;aim(ob)
cam=bpy.data.objects.new("camera",bpy.data.cameras.new("lens"));scene.collection.objects.link(cam);scene.camera=cam
cam.data.type="ORTHO";cam.data.ortho_scale=.82
review=out.parent/"review";review.mkdir(exist_ok=True)
for tag,eye,hide in [("face",(-.15,1.5,.15),False),("oblique",(-.95,1.1,.24),False),("back",(1.4,-.8,.22),True)]:
    wall.hide_render=hide;cam.location=eye;aim(cam);scene.render.filepath=str(review/("grey-"+tag+".png"));bpy.ops.render.render(write_still=True)
