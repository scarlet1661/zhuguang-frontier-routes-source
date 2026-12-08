"""Two oblique views of the delivery FBXs. Grey values distinguish existing material slots."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector
import numpy as np

lab=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(lab/"Tools"))
from K01Nozzle832.model import build as io

out=Path(sys.argv[sys.argv.index("--")+1]).resolve() if "--" in sys.argv else lab/"Automation/Evidence/K01LiftDeck957"
review=out/"review"
review.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
materials={}
for slot,tone in [(31,.30),(32,.50),(33,.38),(34,.16)]:
    mat=bpy.data.materials.new(str(slot));mat.use_nodes=True
    surface=mat.node_tree.nodes["Principled BSDF"]
    surface.inputs["Base Color"].default_value=(tone,tone,tone,1)
    surface.inputs["Roughness"].default_value=.46
    materials[f"mat_{slot:04d}"]=mat
for path in (out/"model").glob("*.fbx"):
    name=path.stem
    raw=io.source.batch_models(path,{name})[name]
    tri=io.source.triangles(raw)
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(raw["V"].tolist(),[],raw["corners"][tri].tolist())
    for slot in raw["slots"]:mesh.materials.append(materials[slot])
    mesh.polygons.foreach_set("material_index",np.repeat(raw["mat"],raw["sizes"]-2).astype(np.int32))
    mesh.polygons.foreach_set("use_smooth",np.ones(len(tri),dtype=bool))
    mesh.normals_split_custom_set(raw["N"][tri].reshape(-1,3).tolist())
    ob=bpy.data.objects.new(name,mesh);scene.collection.objects.link(ob)
    ob.location=(io.ORIGINS[name[-10:]]-io.ORIGINS["part_00494"])*[.01,-.01,.01]
cam=bpy.data.objects.new("Camera",bpy.data.cameras.new("Camera"));scene.collection.objects.link(cam)
scene.camera=cam;cam.data.type="ORTHO";cam.data.ortho_scale=2.70
scene.world=bpy.data.worlds.new("Studio");scene.world.color=(.07,.07,.07)
lights=[]
for name,power,size in [("Glancing strip",180,1.8),("Fill",88,2.8),("Rim",155,2.0)]:
    light=bpy.data.lights.new(name,"AREA");light.energy=power;light.size=size
    o=bpy.data.objects.new(name,light);scene.collection.objects.link(o);lights.append(o)
scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=16
scene.cycles.use_denoising=True
scene.render.resolution_x=800;scene.render.resolution_y=410;scene.render.resolution_percentage=100
for name,campos,direction in [("top",(1.75,-2.4,1.55),1),("underside",(2.4,-2.1,-1.40),-1)]:
    cam.location=campos;cam.rotation_euler=(-cam.location).to_track_quat("-Z","Y").to_euler()
    for light,(x,y,z) in zip(lights,[(-1.7,-1,1.8),(2,0,1.0),(.2,2,.7)]):
        light.location=(x,y,direction*z);light.rotation_euler=(-light.location).to_track_quat("-Z","Y").to_euler()
    scene.render.filepath=str(review/("grey-"+name+".png"))
    bpy.ops.render.render(write_still=True)
