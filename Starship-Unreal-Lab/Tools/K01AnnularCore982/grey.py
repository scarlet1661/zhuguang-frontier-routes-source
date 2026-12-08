"""Neutral front, assembled oblique and longitudinal half-section of the exported starboard core."""
import json
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Vector

lab=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(lab/"Tools"))
from K01Nozzle832.model import build as io

ev=lab/"Automation/Evidence"
out=ev/"K01AnnularCore982"
review=out/"review"
review.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
full=[];half=[]
for directory, ids in ((ev/"K01Nozzle975/model",[2516]),(out/"model",[2512,2514,2518,2520])):
    rows=json.loads((directory/"manifest.json").read_bytes())["parts"]
    for ident in ids:
        key=f"batch_013_part_{ident:05}"
        row=rows[key]
        data=io.source.batch_models(directory/row["fbx"],{key})[key]
        p=(data["V"]*[100,-100,100]+row["pivotCm"]-[-1200,470,78])*[.01,-.01,.01]
        tris=io.source.triangles(data)
        idx=data["corners"][tris]
        mats=np.repeat(data["mat"],data["sizes"]-2)
        # Case outer jacket is excluded from the detached cutaway, so the bore and cap are visible.
        for tag,target in (("whole",full),("cut",half)):
            keep=np.ones(len(idx),bool) if tag=="whole" else p[idx][:,:,1].mean(axis=1)>0
            if ident==2512:
                keep &= (np.linalg.norm(p[idx][:,:,1:],axis=2).min(axis=1)<.48)
            mesh=bpy.data.meshes.new(key+tag)
            mesh.from_pydata(p.tolist(),[],idx[keep].tolist())
            mesh.update()
            ob=bpy.data.objects.new(mesh.name,mesh);scene.collection.objects.link(ob)
            for j,slot in enumerate(data["slots"]):
                mat=bpy.data.materials.new(slot)
                v= .63 if ident==2514 else .14 if ident==2518 and j==1 else .32 if ident==2516 else .24
                mat.diffuse_color=(v,v,v,1)
                mesh.materials.append(mat)
            mesh.polygons.foreach_set("material_index",np.array(mats[keep],np.int32))
            mesh.polygons.foreach_set("use_smooth",np.ones(keep.sum(),bool))
            mesh.normals_split_custom_set(data["N"][tris[keep]].reshape(-1,3).tolist())
            target.append(ob)
scene.render.engine="CYCLES";scene.cycles.samples=16;scene.cycles.use_denoising=True
scene.render.resolution_x=580;scene.render.resolution_y=435;scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new("Studio");scene.world.color=(.25,)*3
def aim(obj,point=(0,0,0)):
    obj.rotation_euler=(Vector(point)-obj.location).to_track_quat("-Z","Y").to_euler()
for loc,power,size in [((-3,-2,3.4),480,3.2),((-2.2,3,.4),210,2),((1,-2,1.5),95,1.5)]:
    lamp=bpy.data.lights.new("Softbox","AREA");lamp.energy=power;lamp.size=size
    ob=bpy.data.objects.new("Softbox",lamp);scene.collection.objects.link(ob);ob.location=loc;aim(ob)
cam=bpy.data.objects.new("Camera",bpy.data.cameras.new("Lens"));scene.collection.objects.link(cam);scene.camera=cam
cam.data.type="ORTHO";cam.data.ortho_scale=3.15
for label,eye,cutaway in (("axial",(-4,0,.08),False),("oblique",(-3.6,-2.1,1.15),False),("section",(-.7,-4,.95),True)):
    for ob in full:ob.hide_render=cutaway
    for ob in half:ob.hide_render=not cutaway
    cam.location=eye;aim(cam,(-.13,0,0))
    scene.render.filepath=str(review/("grey-"+label+".png"));bpy.ops.render.render(write_still=True)
