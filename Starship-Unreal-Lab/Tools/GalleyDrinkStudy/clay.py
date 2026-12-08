"""Four inspection views from the actual source of the isolated drink station."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

OUT = Path(__file__).resolve().parents[2] / "Automation/Evidence/K01GalleyDrinkStudy/cradles-b"
folder = OUT / "clay"
folder.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(OUT / "K01-Galley-Drink-B.blend"))
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 12
scene.cycles.use_denoising = True
scene.render.threads_mode = "FIXED"
scene.render.threads = 8
scene.render.resolution_x, scene.render.resolution_y = 760, 450
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = "AgX"
scene.world = bpy.data.worlds.new("Inspection studio")
scene.world.use_nodes = True
bg = scene.world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (.22,.23,.25,1)
bg.inputs["Strength"].default_value = .70
for name,value,metal,rough in (("mat_0000",.15,.04,.51),("mat_0002",.36,.53,.36),
                              ("mat_0131",.64,0,.29),("mat_0132",.19,0,.53)):
    material = bpy.data.materials[name]
    material.use_nodes = True
    p = material.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (value,value,value,1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal

def ue(xyz):
    return Vector((xyz[0],-xyz[1],xyz[2]))

def aim(obj, target):
    obj.rotation_euler = (target-obj.location).to_track_quat("-Z","Y").to_euler()

cam = bpy.data.objects.new("Inspection camera",bpy.data.cameras.new("Inspection lens"))
scene.collection.objects.link(cam)
cam.data.type = "ORTHO"
cam.data.clip_end = 1500
scene.camera = cam
lamps = []
for label,energy,size in (("Key",250000,95),("Bounce",130000,82),("Rear glint",190000,75)):
    light = bpy.data.lights.new(label,"AREA")
    light.energy, light.size = energy,size
    ob = bpy.data.objects.new(label,light)
    scene.collection.objects.link(ob)
    lamps.append(ob)

requested = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []

def frame(name, target, eye, width, loaded=True):
    if requested and name not in requested:
        return
    for number in (179,1343,1344,1345,1346,1347):
        bpy.data.objects[f"part_{number:05d}"].hide_render = not loaded
    center = ue(target)
    cam.location = center+ue(eye)
    aim(cam,center)
    cam.data.ortho_scale = width
    sign = 1 if eye[1]>0 else -1
    for lamp,ofs in zip(lamps,[(-66,92*sign,103),(90,30*sign,60),(14,-80*sign,104)]):
        lamp.location = center+ue(ofs)
        aim(lamp,center)
    scene.render.filepath = str(folder/(name+".png"))
    bpy.ops.render.render(write_still=True)

frame("front",(-94,-255,127),(-12,148,51),100)
frame("rear",(-94,-254,125),(60,-134,66),118)
frame("empty",(-94,-254,118),(20,92,112),122,False)
frame("cup-detail",(-75,-249,127),(55,107,62),71)
