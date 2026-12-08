"""Review two sides of the exported deck, with the original edge markings in place."""
from pathlib import Path
import json
import sys
import bpy
import numpy as np
from mathutils import Vector

lab=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(lab/"Tools"))
from K01Nozzle832.model import build as io
out=lab/"Automation/Evidence/K01LiftDeck956"
review=out/"review"
review.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
materials={}
for slot,tone in [("mat_0031",.31),("mat_0032",.46),("mat_0033",.36),("mat_0034",.15)]:
    m=bpy.data.materials.new(slot);m.use_nodes=True
    sh=m.node_tree.nodes["Principled BSDF"];sh.inputs["Base Color"].default_value=(tone,tone,tone,1)
    sh.inputs["Roughness"].default_value=.58 if slot=="mat_0034" else .38
    materials[slot]=m
key="batch_002_part_00494"
parts=io.source.batch_models(lab/"SourceData/FBX/batch_002.fbx",{"part_00497","part_00500"})
parts[key]=io.source.batch_models(out/"model"/(key+".fbx"),{key})[key]
center=io.ORIGINS["part_00494"]
for name,raw in parts.items():
    tri=io.source.triangles(raw)
    m=bpy.data.meshes.new(name)
    m.from_pydata(raw["V"].tolist(),[],raw["corners"][tri].tolist())
    for slot in raw["slots"]:m.materials.append(materials[slot])
    m.polygons.foreach_set("material_index",np.repeat(raw["mat"],raw["sizes"]-2).astype(np.int32))
    m.polygons.foreach_set("use_smooth",np.ones(len(tri),dtype=bool))
    m.normals_split_custom_set(raw["N"][tri].reshape(-1,3).tolist())
    ob=bpy.data.objects.new(name,m);scene.collection.objects.link(ob)
    ob.location=(io.ORIGINS[name[-10:]]-center)*[.01,-.01,.01]
camera=bpy.data.objects.new("Camera",bpy.data.cameras.new("Camera"))
scene.collection.objects.link(camera);scene.camera=camera;camera.data.type="ORTHO";camera.data.ortho_scale=2.78
scene.world=bpy.data.worlds.new("World");scene.world.color=(.13,.13,.13)
lights=[]
for watt,size in [(180,2.8),(60,2.5),(95,1.8)]:
    a=bpy.data.lights.new("Softbox","AREA");a.energy=watt;a.size=size
    ob=bpy.data.objects.new("Softbox",a);scene.collection.objects.link(ob);lights.append(ob)
scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=16;scene.cycles.use_denoising=True
scene.render.resolution_x=680;scene.render.resolution_y=470;scene.render.resolution_percentage=100
for key,sign in [("top",1),("underside",-1)]:
    camera.location=(1.3,-2.4,sign*2.25);camera.rotation_euler=(-camera.location).to_track_quat("-Z","Y").to_euler()
    for ob,(x,y,z) in zip(lights,[(-1.3,.5,.98),(1.4,.6,1.8),(0,-2,2.4)]):
        ob.location=(x,y,sign*z);ob.rotation_euler=(-ob.location).to_track_quat("-Z","Y").to_euler()
    scene.render.filepath=str(review/("grey-"+key+".png"))
    bpy.ops.render.render(write_still=True)
