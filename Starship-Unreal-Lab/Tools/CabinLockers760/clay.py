"""Render neutral inspection views directly from the assembled asset meshes."""
from pathlib import Path
from mathutils import Vector
import bpy
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from scope import OUT,FRONTS,part
bpy.ops.wm.open_mainfile(filepath=str(OUT/"K01-CabinetFronts-A.blend"))
folder=OUT/"clay"
folder.mkdir(exist_ok=True)
sc=bpy.context.scene
sc.render.engine="CYCLES"
sc.cycles.device="CPU"
sc.cycles.samples=12
sc.cycles.use_denoising=True
sc.render.resolution_x=840
sc.render.resolution_y=530
sc.render.resolution_percentage=100
sc.view_settings.view_transform="AgX"
sc.world=bpy.data.worlds.new("Inspection ambient")
sc.world.use_nodes=True
bg=sc.world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value=(.19,.205,.217,1)
bg.inputs["Strength"].default_value=.68
def mat(label,value):
    m=bpy.data.materials.new(label)
    m.use_nodes=True
    p=m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value=(value,value,value,1)
    p.inputs["Metallic"].default_value=.22
    p.inputs["Roughness"].default_value=.36
    return m
body=mat("Door neutral",.47)
hardware=mat("Paddle neutral",.33)
ids={part(i) for f in FRONTS for i in (f.panel,f.handle)}
for ob in sc.objects:
    if ob.type!="MESH":continue
    ob.hide_render=True
    if ob.name not in ids:continue
    ob.data.materials.clear()
    ob.data.materials.append(hardware if ob.name in {part(f.handle) for f in FRONTS} else body)
    for face in ob.data.polygons:face.material_index=0
def point(v):return Vector((v[0],-v[1],v[2]))
def aim(ob,at):ob.rotation_euler=(at-ob.location).to_track_quat("-Z","Y").to_euler()
camera=bpy.data.cameras.new("Camera")
camera.type="ORTHO"
camera.clip_end=4000
cam=bpy.data.objects.new("Cabinet camera",camera)
sc.collection.objects.link(cam)
sc.camera=cam
lamps=[]
for name,energy,size in (("Key",460000,95),("Fill",240000,75),("Rim",350000,72)):
    item=bpy.data.lights.new(name,"AREA")
    item.shape="DISK"
    item.energy=energy
    item.size=size
    lamp=bpy.data.objects.new(name,item)
    sc.collection.objects.link(lamp)
    lamps.append(lamp)
def shoot(name,rows,at,eyedelta,span):
    show={part(i) for f in rows for i in (f.panel,f.handle)}
    for key in ids:bpy.data.objects[key].hide_render=key not in show
    at=point(at)
    cam.location=at+point(eyedelta)
    aim(cam,at)
    side=1 if eyedelta[1]>0 else -1
    for lamp,pos in zip(lamps,[(-70,side*135,130),(100,side*60,55),(35,-side*100,116)]):
        lamp.location=at+point(pos)
        aim(lamp,at)
    camera.ortho_scale=span
    sc.render.filepath=str(folder/(name+".png"))
    bpy.ops.render.render(write_still=True)
import json
geo=json.loads((OUT/"geometry.json").read_bytes())["fronts"]
def at(i):return geo[i]["center"]
shoot("bunk-pair",FRONTS[4:6],(230,at(4)[1],34),(-46,205,55),244)
shoot("galley-upper",FRONTS[8:10],(-63,at(8)[1],182),(32,197,37),167)
shoot("life-box",FRONTS[10:],(320,at(10)[1],165),(-73,-207,85),120)
shoot("upper-end-latch",[FRONTS[8]],at(8),(-58,160,34),29)

