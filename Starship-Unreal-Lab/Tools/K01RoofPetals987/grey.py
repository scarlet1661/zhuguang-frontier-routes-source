"""Photograph the final FBX inserts, seated and then separated from the socket."""
from pathlib import Path
import json
import sys
import math
import bpy
import numpy as np
from mathutils import Vector

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01Nozzle832.model import build as io

ev=here.parents[1]/"Automation/Evidence"
out=ev/here.name
review=out/"review"
review.mkdir(exist_ok=True)
read=lambda p:json.loads(p.read_bytes())
new=read(out/"model/manifest.json")
old_dir=ev/"K01Port18Study/client-model-r1"
old=read(old_dir/"manifest.json")["parts"]
hull_dir=ev/"K01RoofFair986/model"
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
def local_mesh(directory,row,origin):
    data=io.source.batch_models(directory/row["fbx"],{row["part"]})[row["part"]]
    vertices=(data["V"]*[100,-100,100]+row["pivot"]-origin)*[.01,-.01,.01]
    indices=io.source.triangles(data);tri=data["corners"][indices]
    near=np.min(np.max(abs(vertices[tri]),axis=2),axis=1)<1.0
    used,idx=np.unique(tri[near],return_inverse=True)
    m=bpy.data.meshes.new(row["part"]);m.from_pydata(vertices[used].tolist(),[],idx.reshape(-1,3).tolist());m.update()
    ob=bpy.data.objects.new(row["part"],m);scene.collection.objects.link(ob)
    values={"Well":.032,"Overlap":.155,"NoseEdge":.52,"Skirt":.32,"Throat":.10,"Seat":.21,"Return":.19}
    for slot in data["slots"]:
        mat=bpy.data.materials.get(slot)
        if not mat:
            mat=bpy.data.materials.new(slot);mat.use_nodes=True
            p=mat.node_tree.nodes.get("Principled BSDF");v=values.get(slot,.55)
            p.inputs["Base Color"].default_value=(v,v,v,1);p.inputs["Roughness"].default_value=.48
        m.materials.append(mat)
    m.polygons.foreach_set("material_index",np.repeat(data["mat"],data["sizes"]-2)[near].astype(np.int32))
    m.polygons.foreach_set("use_smooth",np.ones(near.sum(),bool))
    m.normals_split_custom_set(data["N"][indices[near]].reshape(-1,3).tolist())
    return ob

def point(o,target):
    o.rotation_euler=(Vector(target)-o.location).to_track_quat("-Z","Y").to_euler()
scene.render.engine="CYCLES";scene.cycles.samples=16;scene.cycles.use_denoising=True
scene.render.resolution_x=640;scene.render.resolution_y=420;scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new("Studio");scene.world.color=(.28,)*3
for pos,power,size in [((-1.2,-2,2.8),160,1.5),((2,1.7,2),100,1.2)]:
    light=bpy.data.lights.new("Softbox","AREA");light.energy=power;light.size=size
    o=bpy.data.objects.new("Softbox",light);scene.collection.objects.link(o);o.location=pos;point(o,(0,0,0))
cam=bpy.data.objects.new("Detail",bpy.data.cameras.new("Detail"));scene.collection.objects.link(cam)
scene.camera=cam;cam.data.type="ORTHO"
origin=np.array(new["stations"]["fore-starboard-upper"]["exit"])
fixed=[local_mesh(hull_dir,read(hull_dir/"hatches.json"),origin)]
for n in ("part_02526","part_02530"):fixed.append(local_mesh(old_dir,old[n],origin))
local_mesh(out/"model",new["parts"]["batch_013_part_02528"],origin)
for name,eye,width,unseat in (("assembled",(-.94,-.86,.68),.84,False),
                               ("insert",(.26,-.36,1.12),.68,True)):
    for ob in fixed:ob.hide_render=unseat
    cam.location=eye;cam.data.ortho_scale=width;point(cam,(0,0,-.022))
    scene.render.filepath=str(review/(name+".png"));bpy.ops.render.render(write_still=True)
