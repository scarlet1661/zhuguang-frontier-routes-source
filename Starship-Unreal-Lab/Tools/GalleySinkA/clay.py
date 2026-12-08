"""Photograph the actual Blender meshes from working, side, rear and underside views."""
from pathlib import Path
import json
import sys
import bpy
import numpy as np
from mathutils import Vector

LAB=Path(__file__).resolve().parents[2]
OUT=LAB/"Automation/Evidence/K01GalleySinkStudy/fixed-a"
if "--first-fit" not in sys.argv:
    OUT=OUT/"fit-r2"
bpy.ops.wm.open_mainfile(filepath=str(OUT/"K01-Galley-Fixed-Tap-A.blend"))
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stock_cut import source_surface
stock={row["id"]:row for row in json.loads((LAB/"SourceData/import-manifest.json").read_bytes())["parts"]}
context_parts=[]
for n in (163,164,165,166):
    row=stock[f"part_{n:05d}"]
    triangles,ns,_=source_surface(LAB,row)
    vv,indices=np.unique(triangles.reshape(-1,3),axis=0,return_inverse=True)
    mesh=bpy.data.meshes.new("Stock counter "+row["id"])
    mesh.from_pydata(vv.tolist(),[],indices.reshape(-1,3).tolist())
    mesh.update()
    for poly in mesh.polygons: poly.use_smooth=True
    mesh.normals_split_custom_set(ns.reshape(-1,3).tolist())
    mat=bpy.data.materials.get("Stock counter") or bpy.data.materials.new("Stock counter")
    mesh.materials.append(mat)
    ob=bpy.data.objects.new(mesh.name,mesh)
    bpy.context.collection.objects.link(ob)
    context_parts.append(ob)
folder=OUT/"clay"
folder.mkdir(exist_ok=True)
scene=bpy.context.scene
scene.render.engine="CYCLES"
scene.cycles.device="CPU"
scene.cycles.samples=16
scene.cycles.use_denoising=True
scene.render.threads_mode="FIXED"
scene.render.threads=6
scene.render.resolution_x,scene.render.resolution_y=800,520
scene.render.resolution_percentage=100
scene.view_settings.view_transform="AgX"
scene.world=bpy.data.worlds.new("Neutral display")
scene.world.use_nodes=True
bg=scene.world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value=(.26,.26,.26,1)
bg.inputs["Strength"].default_value=.65
for m in bpy.data.materials:
    m.use_nodes=True
    shader=m.node_tree.nodes.get("Principled BSDF")
    tone=.39 if m.name=="mat_0002" else .24
    shader.inputs["Base Color"].default_value=(tone,tone,tone,1)
    shader.inputs["Metallic"].default_value=.25
    shader.inputs["Roughness"].default_value=.37
cam=bpy.data.objects.new("Orthographic detail camera",bpy.data.cameras.new("Lens"))
scene.collection.objects.link(cam)
cam.data.type="ORTHO"
cam.data.clip_end=1200
scene.camera=cam
lights=[]
for name,energy,size in [("Key",175000,70),("Fill",105000,68),("Rim",120000,64)]:
    light=bpy.data.lights.new(name,"AREA")
    light.energy,light.size=energy,size
    obj=bpy.data.objects.new(name,light)
    scene.collection.objects.link(obj)
    lights.append(obj)

def ship(xyz):
    return Vector((xyz[0],-xyz[1],xyz[2]))

def point(ob,pos):
    ob.rotation_euler=(pos-ob.location).to_track_quat("-Z","Y").to_euler()

requested={s for s in sys.argv[sys.argv.index("--")+1:] if s!="--first-fit"} if "--" in sys.argv else set()

def frame(name,visible,center,offset,span):
    if requested and name not in requested:
        return
    for n in [162,167,1331,1332,1333]:
        bpy.data.objects[f"part_{n:05d}"].hide_render=n not in visible and not (name=="installed" and n==162)
    center=ship(center)
    cam.location=center+ship(offset)
    point(cam,center)
    for ob in context_parts:
        ob.hide_render=name!="installed"
    if name!="outlet":
        basis=(center-cam.location).to_track_quat("-Z","Y")
        right,up=basis@Vector((1,0,0)),basis@Vector((0,1,0))
        points=[v.co-center for n in visible for v in bpy.data.objects[f"part_{n:05d}"].data.vertices]
        x=np.array([p.dot(right) for p in points]); y=np.array([p.dot(up) for p in points])
        shift=right*float((x.min()+x.max())/2)+up*float((y.min()+y.max())/2)
        center+=shift
        cam.location+=shift
        aspect=scene.render.resolution_x/scene.render.resolution_y
        span=max(float(np.ptp(x)),float(np.ptp(y))*aspect)*1.13
    cam.data.ortho_scale=span
    sign=1 if offset[1]>0 else -1
    for light,delta in zip(lights,[(-52,55*sign,67),(65,35*sign,35),(20,-65*sign,71)]):
        light.location=center+ship(delta)
        point(light,center)
    scene.render.filepath=str(folder/(name+".png"))
    bpy.ops.render.render(write_still=True)

frame("installed",{167,1331,1332,1333},(-30,-263,113),(40,87,120),102)
frame("side",{1332,1333},(-32,-273,126),(-106,21,19),68)
frame("back",{1332,1333},(-32,-275,126),(52,-100,50),71)
outlet=json.loads((OUT/"geometry.json").read_bytes())["clearance"]["outletShipCm"]
frame("outlet",{1332,1333},(outlet[0],outlet[1],outlet[2]+1.8),(-27,43,-28),24)
