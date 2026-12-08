"""Display the complete deployable assembly from exported stock and replacement FBXs."""
from pathlib import Path
import json
import sys
import bpy
import numpy as np
from mathutils import Vector

LAB=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(LAB/"Tools"))
from K01Nozzle832.model import build as io

ev=LAB/"Automation/Evidence"
out=ev/"K01Access954/review"
out.mkdir(exist_ok=True)
parts={v["id"]:v for v in json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]
       if any(s in v["sourcePath"] for s in ("/BoardingCassette/","/TransferGate/","/GateFrameHinge/"))
       and v["kind"]=="visual"}
stock={}
for batch in {p["fbx"] for p in parts.values()}:
    stock.update(io.source.batch_models(LAB/"SourceData/FBX"/batch,{k for k,p in parts.items() if p["fbx"]==batch}))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
mats={}
for slot,grey in [(31,.37),(32,.24),(33,.53),(34,.16)]:
    mat=bpy.data.materials.new(str(slot));mat.use_nodes=True
    bs=mat.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value=(grey,grey,grey,1)
    bs.inputs["Roughness"].default_value=.44
    mats[slot]=mat
for key,raw in stock.items():
    asset=Path(parts[key]["fbx"]).stem+"_"+key
    for folder in [ev/"K01Access954/model",ev/"K01Access953/model",LAB/"Tools/K01Access850/model"]:
        path=folder/(asset+".fbx")
        if path.is_file():
            raw=io.source.batch_models(path,{asset})[asset]
            break
    ix=io.source.triangles(raw)
    verts=raw["V"]+io.ORIGINS[key]*[.01,-.01,.01]
    m=bpy.data.meshes.new(key)
    m.from_pydata(verts.tolist(),[],raw["corners"][ix].tolist())
    for slot in raw["slots"]:
        m.materials.append(mats[int(slot[-4:])])
    m.polygons.foreach_set("material_index",np.repeat(raw["mat"],raw["sizes"]-2).astype(np.int32))
    if raw["N"] is not None:
        m.polygons.foreach_set("use_smooth",np.ones(len(ix),dtype=bool))
        m.normals_split_custom_set(raw["N"][ix].reshape(-1,3).tolist())
    obj=bpy.data.objects.new(key,m);scene.collection.objects.link(obj)
def cm(v):return Vector(np.asarray(v)*[.01,-.01,.01])
center=cm([140,490,-43])
camera=bpy.data.objects.new("Camera",bpy.data.cameras.new("Camera"));scene.collection.objects.link(camera)
scene.camera=camera;camera.data.type="ORTHO"
scene.world=bpy.data.worlds.new("Studio");scene.world.color=(.12,.12,.12)
for pos,power,size in [((280,820,285),690,4.5),((-160,330,345),440,4.0),((375,365,85),350,2.6)]:
    data=bpy.data.lights.new("Area","AREA");data.energy=power;data.size=size
    o=bpy.data.objects.new("Studio light",data);scene.collection.objects.link(o);o.location=cm(pos)
    o.rotation_euler=(center-o.location).to_track_quat("-Z","Y").to_euler()
scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=10;scene.cycles.use_denoising=True
scene.render.resolution_x=950;scene.render.resolution_y=600;scene.render.resolution_percentage=100
for name,pos,aim,size in [("grey-stair",(460,1200,260),(120,466,-36),6.5),
                           ("grey-flight",(500,720,140),(218,493,-62),3.55)]:
    camera.location=cm(pos);camera.rotation_euler=(cm(aim)-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.ortho_scale=size;scene.render.filepath=str(out/(name+".png"))
    bpy.ops.render.render(write_still=True)
