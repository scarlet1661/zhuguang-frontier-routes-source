"""Neutral, same-geometry inspection views. An exploded view separates the original vertex groups."""
from pathlib import Path
import bpy
import bmesh
from mathutils import Vector

LAB=Path(__file__).resolve().parents[2]
OUT=LAB/"Automation/Evidence/K01CockpitSideCabinetStudy/paddle-a"
import sys
if "--" in sys.argv and sys.argv[-1]=="stock-paint":
    OUT=OUT/"paint-match"
gallery=OUT/"clay"
gallery.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(OUT/"K01-StarboardLocker-A.blend"))
door, latch = (bpy.data.objects[n] for n in ("part_02273","part_01213"))

def neutral(obj, value):
    mat=bpy.data.materials.new("Neutral inspection")
    mat.use_nodes=True
    node=mat.node_tree.nodes.get("Principled BSDF")
    node.inputs["Base Color"].default_value=(value,value,value,1)
    node.inputs["Metallic"].default_value=.18
    node.inputs["Roughness"].default_value=.39
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    for f in obj.data.polygons:
        f.material_index=0
neutral(door,.47)
neutral(latch,.39)
scene=bpy.context.scene
scene.render.engine="CYCLES"
scene.cycles.device="CPU"
scene.cycles.samples=20
scene.cycles.use_denoising=True
scene.render.resolution_x=840
scene.render.resolution_y=530
scene.render.resolution_percentage=100
scene.view_settings.view_transform="AgX"
scene.world=bpy.data.worlds.new("Neutral wall")
scene.world.use_nodes=True
world=scene.world.node_tree.nodes["Background"]
world.inputs["Color"].default_value=(.19,.205,.217,1)
world.inputs["Strength"].default_value=.66
def world_pt(p):
    return Vector((p[0],-p[1],p[2]))
def aim_at(obj, target):
    obj.rotation_euler=(world_pt(target)-obj.location).to_track_quat("-Z","Y").to_euler()
for name,xyz,power,size in [
    ("Large left strip",(570,38,230),530000,94),("Raking strip",(796,104,116),210000,64),
    ("Return light",(718,280,180),380000,84)]:
    light=bpy.data.lights.new(name,"AREA")
    light.energy=power
    light.shape="DISK"
    light.size=size
    obj=bpy.data.objects.new(name,light)
    bpy.context.collection.objects.link(obj)
    obj.location=world_pt(xyz)
    aim_at(obj,(690,171,65))
camdata=bpy.data.cameras.new("Inspection")
camdata.type="ORTHO"
camdata.clip_end=3000
cam=bpy.data.objects.new("Inspection",camdata)
bpy.context.collection.objects.link(cam)
scene.camera=cam
def shoot(name,eye,target,scale):
    cam.location=world_pt(eye)
    aim_at(cam,target)
    camdata.ortho_scale=scale
    scene.render.filepath=str(gallery/(name+".png"))
    bpy.ops.render.render(write_still=True)
shoot("door-quarter",(613,-25,113),(691,171,58),111)
shoot("paddle",(643,62,104),(691,171,72.5),27.8)
shoot("rear-hem",(588,323,132),(691,172,57.5),108)
# Explode the model only in this inspection scene. Parts are direct copies of
# the mesh which was exported for the client.
door.hide_render=True
latch.hide_render=True
def group_copy(name, predicate, offset):
    item=latch.copy()
    item.data=latch.data.copy()
    item.name=name
    bpy.context.collection.objects.link(item)
    wanted={g.index for g in item.vertex_groups if predicate(g.name)}
    assert wanted,name
    discard={v.index for v in item.data.vertices if not any(g.group in wanted for g in v.groups)}
    bm=bmesh.new()
    bm.from_mesh(item.data)
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if v.index in discard],context="VERTS")
    bm.to_mesh(item.data)
    bm.free()
    item.location+=world_pt(offset)
    item.hide_render=False
group_copy("Paddle and spindle",lambda n: not any(w in n for w in ("flange","cup")),(-14,-5,1))
group_copy("Outer flange",lambda n:"flange" in n,(0,0,0))
group_copy("Cup",lambda n:"cup" in n,(14,5,-1))
shoot("exploded",(643,50,105),(691,171,72.5),64)
