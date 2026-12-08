"""Render the actual cabinet meshes at the closed, bypassed and isolated hardware poses."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

LAB = Path(__file__).resolve().parents[2]
OUT = LAB / "Automation/Evidence/K01BeddingStudy/underbunk-fronts/sliding-e"
return_pull="--return-pull" in sys.argv
if return_pull:
    OUT=OUT.with_name("sliding-e-return")
scene_name="K01-Bunk-E-Return.blend" if return_pull else "K01-Bunk-Bypass-E.blend"
bpy.ops.wm.open_mainfile(filepath=str(OUT / scene_name))
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 16
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = 920, 480, 100
scene.view_settings.view_transform = "AgX"
scene.world = bpy.data.worlds.new("Cabinet studio")
scene.world.use_nodes = True
environment = scene.world.node_tree.nodes["Background"]
environment.inputs["Color"].default_value = (.30,.33,.36,1)
environment.inputs["Strength"].default_value = .65
parts = [ob for ob in scene.objects if ob.type == "MESH"]
for ob in parts:
    ob.scale = (.01,)*3
greys = {"mat_0018":.48, "mat_0000":.065, "mat_0002":.27, "mat_0003":.10, "mat_0004":.25}
mats = {s.material for ob in parts for s in ob.material_slots if s.material}
for m in mats:
    value = greys.get(m.name, .29)
    m.use_nodes = True
    s = m.node_tree.nodes.get("Principled BSDF")
    s.inputs["Base Color"].default_value = (value, value, value, 1)
    s.inputs["Metallic"].default_value = .3 if m.name in ("mat_0000","mat_0002") else .12
    s.inputs["Roughness"].default_value = .47

def cm(x,y,z):
    return Vector((x/100,-y/100,z/100))

center = cm(218,-189,35)
for name, delta, watts, size in (("From aisle",(-1.3,-1.4,1.3),175,1.45),
                                  ("Cross light",(1.9,-.7,.48),85,1.00),
                                  ("Rim",(-.1,1.30,1.50),125,1.00)):
    data = bpy.data.lights.new(name,"AREA")
    data.energy, data.size = watts, size
    light = bpy.data.objects.new(name,data)
    scene.collection.objects.link(light)
    light.location = center+Vector(delta)
    light.rotation_euler = (center-light.location).to_track_quat("-Z","Y").to_euler()

data = bpy.data.cameras.new("Inspection")
data.type = "ORTHO"
cam = bpy.data.objects.new("Inspection",data)
scene.collection.objects.link(cam)
scene.camera = cam
folder = OUT / "clay"
folder.mkdir(exist_ok=True)
shots=(
        ("closed", (254,60,110),(220,-202,37),2.57,0,False),
        ("open", (254,60,110),(220,-202,37),2.57,.98,False),
        ("track", (333,-47,86),(266,-185,34),1.28,.59,True))
if return_pull:
    shots=(("closed-edge",(331,-46,75),(314,-187,35),.70,0,False),
           ("overlap",(269,-68,76),(223,-186,35),.68,-.98,False),
           ("isolated-cup",(255,-147,55),(225.63,-186.5,34.75),.29,-.98,True))
moving=("part_00149","part_01299") if return_pull else ("part_00151","part_01300")
for name, eye, aim, span, dx, isolated in shots:
    for ob in parts:
        ob.location.x = dx if ob.name in moving else 0
        ob.hide_render = isolated and (ob.name not in moving if return_pull else ob.name in ("part_00146","part_00148"))
    cam.location = cm(*eye)
    cam.rotation_euler = (cm(*aim)-cam.location).to_track_quat("-Z","Y").to_euler()
    data.ortho_scale = span
    scene.render.filepath = str(folder/(name+".png"))
    bpy.ops.render.render(write_still=True)
print("Cabinet grey views saved",folder)
