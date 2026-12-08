"""Two neutral studio views of the exported paired lids with their installed neighbours."""
import json
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector

here = Path(__file__).resolve().parent
lab = here.parents[1]
sys.path.insert(0,str(lab/"Tools"))
from K01Nozzle832.model import build as io
ev = lab/"Automation/Evidence"
near_evidence = Path(sys.argv[sys.argv.index("--")+1]).resolve() if "--" in sys.argv else None
out = near_evidence or ev/here.name
dst = out/"review"
dst.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
def mesh(path, name, pivot):
    model = io.source.batch_models(path, {name})[name]
    indices = io.source.triangles(model)
    vertices = (model["V"]*[100,-100,100]+pivot-[337,0,314])*[.01,-.01,.01]
    faces = model["corners"][indices]
    data = bpy.data.meshes.new(name)
    data.from_pydata(vertices.tolist(), [], faces.tolist())
    data.update()
    obj = bpy.data.objects.new(name,data)
    scene.collection.objects.link(obj)
    for slot in model["slots"]:
        mat = bpy.data.materials.get(slot)
        if not mat:
            mat=bpy.data.materials.new(slot);mat.use_nodes=True
            v=.23 if any(s in slot.lower() for s in ("graphite","well","recess","liner","seal","overlap")) else .53
            mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=(v,v,v,1)
        data.materials.append(mat)
    data.polygons.foreach_set("material_index",np.repeat(model["mat"],model["sizes"]-2).astype(np.int32))
    data.polygons.foreach_set("use_smooth",np.ones(len(faces),bool))
    data.normals_split_custom_set(model["N"][indices].reshape(-1,3).tolist())
for directory,manifest in ((out/"model","hatches.json"),(ev/"K01Spine983/model","rail.json")):
    row=json.loads((directory/manifest).read_bytes())
    mesh(directory/row["fbx"],row["part"],row["pivot"])
ports=ev/"K01Port18Study/client-model-r1"
for key,row in json.loads((ports/"manifest.json").read_bytes())["parts"].items():
    if key!="part_02484":
        mesh(ports/row["fbx"],key,row["pivot"])
stock=json.loads((lab/"SourceData/import-manifest.json").read_bytes())
aerial=next(p for p in stock["parts"] if p["id"]=="part_01908")
mesh(lab/"SourceData/FBX"/aerial["fbx"],aerial["id"],aerial["origin"])
def aim(obj,target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat("-Z","Y").to_euler()
scene.render.engine="CYCLES";scene.cycles.samples=10;scene.cycles.use_denoising=True
scene.render.resolution_x=820;scene.render.resolution_y=410;scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new("Studio");scene.world.color=(.29,)*3
for loc,power,size in [((-5,3,8),1400,5),((2,-5,5),700,4)]:
    light=bpy.data.lights.new("Softbox","AREA");light.energy=power;light.size=size
    ob=bpy.data.objects.new("Softbox",light);scene.collection.objects.link(ob);ob.location=loc;aim(ob,(0,0,0))
cam=bpy.data.objects.new("Roof camera",bpy.data.cameras.new("Lens"));scene.collection.objects.link(cam);scene.camera=cam;cam.data.type="ORTHO"
views = (("grey-roof",(-4.7,-6,7.8),(0,0,0),12.),("grey-port",(3.8,6.7,3.),(.05,2.1,.0),5.7))
if near_evidence:
    views = (("grey-near",(-2.7,-5.9,2.8),(.60,-2.76,.10),3.25),
             ("grey-grazing",(2.1,-6.4,1.3),(.60,-2.76,.10),3.25))
for label,eye,target,width in views:
    cam.location=eye;cam.data.ortho_scale=width;aim(cam,target);scene.render.filepath=str(dst/(label+".png"));bpy.ops.render.render(write_still=True)
