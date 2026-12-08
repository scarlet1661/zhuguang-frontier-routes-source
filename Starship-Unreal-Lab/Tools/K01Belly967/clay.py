"""Two views of the local mounting detail, from the re-read saddle and shoulder FBX."""
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from seat import g,shoulder

out=g.out.parent/"K01Belly967"
dest=out/"review";dest.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene;sc.render.engine="CYCLES";sc.cycles.samples=12;sc.cycles.use_denoising=True
sc.render.resolution_x=560;sc.render.resolution_y=360;sc.render.resolution_percentage=100
sc.world=bpy.data.worlds.new("Grey studio");sc.world.color=(.25,)*3
target=np.array([-156.6,356.75,-42.5])

def add(name,tri,grey):
    pts=(tri.reshape(-1,3)-target)*[.01,-.01,.01]
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(pts.tolist(),[],np.arange(len(pts)).reshape(-1,3).tolist());mesh.update()
    ob=bpy.data.objects.new(name,mesh);sc.collection.objects.link(ob)
    mat=bpy.data.materials.new(name);mat.diffuse_color=(grey,grey,grey,1)
    ob.data.materials.append(mat)

add("Shoulder",shoulder(),.52)
name="batch_003_part_00719"
raw=g.k1_fbx.batch_models(out/"model"/(name+".fbx"),{name})[name]
tri=(raw["V"]*[100,-100,100])[raw["corners"][g.k1_fbx.triangles(raw)]]
add("Compression seat",tri,.26)
def aim(o):
    o.rotation_euler=(-o.location).to_track_quat("-Z","Y").to_euler()
for pos,power,size in [((.9,-.8,.4),42,.65),((.4,.6,-.5),25,.55)]:
    light=bpy.data.lights.new("Studio","AREA");light.energy=power;light.size=size
    ob=bpy.data.objects.new("Studio",light);sc.collection.objects.link(ob);ob.location=pos;aim(ob)
cam=bpy.data.objects.new("Camera",bpy.data.cameras.new("Camera"));sc.collection.objects.link(cam);sc.camera=cam
cam.data.type="ORTHO";cam.data.ortho_scale=.64
for key,eye in (("saddle-a",(.72,-.82,-.34)),("saddle-b",(.69,.80,-.39))):
    cam.location=eye;aim(cam);sc.render.filepath=str(dest/(key+".png"));bpy.ops.render.render(write_still=True)
