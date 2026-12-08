"""Render neutral views directly from the exported installed-scale shoulder model."""
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from K01ShoulderPump981 import model as pump

model=pump.out
fit=pump.read(model/"fit.json")
row=pump.read(model/"manifest.json")["parts"][pump.key]
raw=pump.io.source.batch_models(model/row["fbx"],{pump.key})[pump.key]
face=raw["corners"].reshape(-1,3)
pos=raw["V"]*[100,-100,100]+row["pivotCm"]
points=pos[face]
normals=raw["N"].reshape(-1,3,3)*[1,-1,1]
added=np.arange(len(face))>=fit["keptTriangles"]
context=~added
hand=np.array([1.,-1.,1.])
target=np.array([-816.,608.,61.])
out=model.parent/"review"
out.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
def build(label,mask):
    choose=np.flatnonzero(mask)
    q=points[choose].reshape(-1,3)
    vv,ix=np.unique(q.round(6),axis=0,return_inverse=True)
    data=bpy.data.meshes.new(label)
    data.from_pydata(((vv-target)*hand*.01).tolist(),[],ix.reshape(-1,3).tolist())
    data.update()
    ob=bpy.data.objects.new(label,data);scene.collection.objects.link(ob)
    for j,s in enumerate(raw["slots"]):
        mat=bpy.data.materials.get(s)
        if mat is None:
            mat=bpy.data.materials.new(s)
            v={4:.20,5:.37,7:.35,8:.53}.get(j,.35)
            mat.diffuse_color=(v,v,v,1)
            mat.use_nodes=True
            principled=mat.node_tree.nodes.get("Principled BSDF")
            principled.inputs["Base Color"].default_value=(v,v,v,1)
            principled.inputs["Roughness"].default_value=.52
        data.materials.append(mat)
    data.polygons.foreach_set("material_index",np.asarray(raw["mat"][choose],np.int32))
    data.polygons.foreach_set("use_smooth",np.ones(len(choose),bool))
    data.normals_split_custom_set((normals[choose].reshape(-1,3)*hand).tolist())
    return ob
build("pump B",added)
mount=build("bay and retained elbow",context)
def aim(ob,at):
    ob.rotation_euler=(Vector(at)-ob.location).to_track_quat("-Z","Y").to_euler()
scene.render.engine="CYCLES";scene.cycles.samples=18;scene.cycles.use_denoising=True
scene.render.resolution_x=595;scene.render.resolution_y=420;scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new("Studio");scene.world.color=(.28,.28,.28)
for loc,power,size in [((-1.8,2.1,2.3),210,2.),((1.6,.4,1.3),105,1.4),((0,-1.5,1),120,1.3)]:
    light=bpy.data.lights.new("Softbox","AREA");light.energy=power;light.size=size
    ob=bpy.data.objects.new("Softbox",light);scene.collection.objects.link(ob);ob.location=np.array(loc)*hand;aim(ob,(0,0,0))
cam=bpy.data.objects.new("Camera",bpy.data.cameras.new("Lens"));scene.collection.objects.link(cam);scene.camera=cam
cam.data.type="ORTHO"
for label,eye,at,scale,isolated in [
    ("mounted",(.22,2.6,.47),(0,0,.17),2.02,False),
    ("inlet",(-1.05,1.95,.75),(-.16,.06,-.06),1.78,False),
    ("back",(.77,-1.91,-.65),(-.03,-.03,-.10),1.70,True)]:
    mount.hide_render=isolated;cam.location=np.array(eye)*hand;aim(cam,np.array(at)*hand);cam.data.ortho_scale=scale
    scene.render.filepath=str(out/("grey-"+label+".png"));bpy.ops.render.render(write_still=True)
