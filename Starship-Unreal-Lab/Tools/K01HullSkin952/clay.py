"""Neutral side and raking views of the same mesh used in Shipping."""
import json
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from K01HullSkin952.model import axes,f,out,model,part

m=f.batch_models(out/(part+".fbx"),{part})[part]
pivot=json.loads((model/"manifest.json").read_bytes())["parts"][part]["pivotCm"]
p=m["V"]*axes+pivot
idx=f.triangles(m)
faces=m["corners"][idx]
side=np.asarray(m["slots"])[m["mat"]]=="mat_k01starboardhull"
assert np.all(p[faces[side],1]>200.)
ids,corners=np.unique(faces[side].ravel(),return_inverse=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine="CYCLES"
sc.cycles.device="CPU"
sc.cycles.samples=10
sc.cycles.use_denoising=True
sc.render.resolution_percentage=100
sc.render.resolution_x,sc.render.resolution_y=900,480
sc.world=bpy.data.worlds.new("Grey studio")
sc.world.color=(.13,.13,.13)
def coords(v):
    return np.asarray(v)*[.01,-.01,.01]
geo=bpy.data.meshes.new("Numbered skin")
geo.from_pydata(coords(p[ids]).tolist(),[],corners.reshape(-1,3).tolist())
geo.update()
geo.polygons.foreach_set("use_smooth",np.ones(len(geo.polygons),dtype=bool))
geo.normals_split_custom_set(m["N"][idx[side]].reshape(-1,3).tolist())
sc.collection.objects.link(bpy.data.objects.new("Numbered skin",geo))
target=Vector(coords([394,350,154]))
for i,(location,energy) in enumerate([([240,680,740],390),([650,600,280],100)]):
    light=bpy.data.lights.new("Area","AREA")
    light.energy=energy
    light.size=3
    ob=bpy.data.objects.new(f"Softbox {i}",light)
    sc.collection.objects.link(ob)
    ob.location=Vector(coords(location))
    ob.rotation_euler=(target-ob.location).to_track_quat("-Z","Y").to_euler()
cam=bpy.data.objects.new("Camera",bpy.data.cameras.new("Camera"))
sc.collection.objects.link(cam)
sc.camera=cam
cam.data.type="ORTHO"
folder=out.parent/"review"
folder.mkdir(exist_ok=True)
for name,eye,width in [("side",[430,1150,200],6.05),("quarter",[1100,835,380],5.03)]:
    cam.location=Vector(coords(eye))
    cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.ortho_scale=width
    sc.render.filepath=str(folder/("grey-"+name+".png"))
    bpy.ops.render.render(write_still=True)
