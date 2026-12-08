"""Two neutral views of the exported flange and its carrier, using the FBX coordinates."""
import json
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
from K01HullSkin951.model import out,model,part,axes,f
mesh=f.batch_models(out/(part+".fbx"),{part})[part]
pivot=json.loads((model/"manifest.json").read_bytes())["parts"][part]["pivotCm"]
world=mesh["V"]*axes+pivot
idx=f.triangles(mesh)
all_faces=mesh["corners"][idx]
tri=world[all_faces]
mask=((tri.max(1)>[55,250,214])&(tri.min(1)<[600,405,340])).all(1)
old_count=json.loads((out/"check.json").read_bytes())["added"]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine="CYCLES"
sc.cycles.device="CPU"
sc.cycles.samples=8
sc.cycles.use_denoising=True
sc.view_settings.exposure=-1.8
sc.render.resolution_x,sc.render.resolution_y,sc.render.resolution_percentage=940,380,100
sc.world=bpy.data.worlds.new("Studio")
sc.world.color=(.31,.31,.31)
def coord(p):
    return np.asarray(p)*[.01,-.01,.01]
for is_new in (False,True):
    pick=mask&((np.arange(len(idx))>=len(idx)-old_count)==is_new)
    vi,ii=np.unique(all_faces[pick],return_inverse=True)
    geo=bpy.data.meshes.new("Sheet" if is_new else "Hull")
    geo.from_pydata(coord(world[vi]).tolist(),[],ii.reshape(-1,3).tolist())
    geo.update()
    geo.polygons.foreach_set("use_smooth",np.ones(len(geo.polygons),dtype=bool))
    geo.normals_split_custom_set(mesh["N"][idx[pick]].reshape(-1,3).tolist())
    ob=bpy.data.objects.new(geo.name,geo)
    sc.collection.objects.link(ob)
    mat=bpy.data.materials.new("Clay "+geo.name)
    mat.diffuse_color=(.43,.43,.43,1)
    geo.materials.append(mat)
cam=bpy.data.objects.new("Camera",bpy.data.cameras.new("Camera"))
sc.collection.objects.link(cam)
sc.camera=cam
cam.data.type="ORTHO"
focus=Vector(coord([333,333,284]))
for i,(p,w) in enumerate([(([145,560,620]),780),(([590,480,430]),320)]):
    lamp=bpy.data.lights.new("Softbox","AREA")
    lamp.energy=w
    lamp.shape="DISK"
    lamp.size=3
    ob=bpy.data.objects.new(lamp.name,lamp)
    sc.collection.objects.link(ob)
    ob.location=Vector(coord(p))
    ob.rotation_euler=(focus-ob.location).to_track_quat("-Z","Y").to_euler()
folder=out.parent/"review"
folder.mkdir(exist_ok=True)
for name,target,eye,width in [("grey-side",[337,330,280],[392,915,409],5.02),
                              ("grey-end",[530,309,278],[753,658,521],1.7)]:
    cam.location=Vector(coord(eye))
    cam.rotation_euler=(Vector(coord(target))-cam.location).to_track_quat("-Z","Y").to_euler()
    cam.data.ortho_scale=width
    sc.render.filepath=str(folder/(name+".png"))
    bpy.ops.render.render(write_still=True)
