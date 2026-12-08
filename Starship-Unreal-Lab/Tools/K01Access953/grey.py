"""Render both finished joints from the actual overlay FBXs and surrounding stock."""
import sys,json
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

lab=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(lab/"Tools"))
from K01Nozzle832.model import build as io
out=lab/"Automation/Evidence/K01Access953"
review=out/"review";review.mkdir(exist_ok=True)
models=out/"model"
rows=json.loads((models/"manifest.json").read_bytes())["parts"]
src=lab/"SourceData/FBX/batch_002.fbx"
keys={f"part_{n:05d}" for n in (281,284,287,375,378,382,385,389,392,396,399,403,406,409,413,416,420,423,426,
                                   429,433,436,440,443,446,455,458,461,464,467,470)}
stock=io.source.batch_models(src,keys)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
def coords(v):return np.asarray(v)*[.01,-.01,.01]
clays=[]
for name,t in [("Cast aluminium",.42),("Steel pivot",.21),("Tread",.30)]:
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(t,t,t,1)
    mat.use_nodes=True
    shader=mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value=(t,t,t,1)
    shader.inputs["Roughness"].default_value=.44
    clays.append(mat)
for k,src in stock.items():
    asset="batch_002_"+k
    if asset in rows:
        r=rows[asset]
        src=io.source.batch_models(models/r["fbx"],{asset})[asset]
    elif (lab/"Tools/K01Access850/model"/(asset+".fbx")).is_file():
        src=io.source.batch_models(lab/"Tools/K01Access850/model"/(asset+".fbx"),{asset})[asset]
    v=src["V"]*[100,-100,100]+io.ORIGINS[k]
    ids=src["corners"][io.source.triangles(src)]
    mesh=bpy.data.meshes.new(k);mesh.from_pydata(coords(v).tolist(),[],ids.tolist())
    mesh.materials.append(clays[0 if k=="part_00281" else 1 if k in ("part_00409","part_00429") else 2])
    obj=bpy.data.objects.new(k,mesh);sc.collection.objects.link(obj)
sc.render.engine="CYCLES";sc.cycles.device="CPU";sc.cycles.samples=8;sc.cycles.use_denoising=True
sc.render.resolution_percentage=100;sc.render.resolution_x=800;sc.render.resolution_y=480
sc.world=bpy.data.worlds.new("Studio");sc.world.color=(.09,.09,.09)
aim=Vector(coords([100,505,-2]))
for pos,energy,size in [((148,690,285),155,3.5),((340,370,95),85,2.5),((95,585,-138),48,2.0)]:
    light=bpy.data.lights.new("Light","AREA");light.energy=energy;light.size=size
    obj=bpy.data.objects.new("Light",light);sc.collection.objects.link(obj);obj.location=Vector(coords(pos))
    obj.rotation_euler=(aim-obj.location).to_track_quat("-Z","Y").to_euler()
camera=bpy.data.objects.new("Eye",bpy.data.cameras.new("Eye"));sc.collection.objects.link(camera);sc.camera=camera
camera.data.type="ORTHO"
for label,eye,point,width in [("grey-pair",(335,655,73),(96,478,0),2.7),
                              ("grey-under",(149,740,-69),(95,548,-3),.88)]:
    camera.location=Vector(coords(eye));target=Vector(coords(point))
    camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler()
    camera.data.ortho_scale=width;sc.render.filepath=str(review/(label+".png"))
    bpy.ops.render.render(write_still=True)
