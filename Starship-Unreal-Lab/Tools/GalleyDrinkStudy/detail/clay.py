"""Show the actual galley meshes and the joints that are hidden when assembled."""
from pathlib import Path
import sys

import bpy
from mathutils import Vector

OUT = Path(__file__).resolve().parents[3] / "Automation/Evidence/K01GalleyDrinkStudy/cradles-b/detail-r1"
bpy.ops.wm.open_mainfile(filepath=str(OUT / "K01-Galley-Drink-B-Detail.blend"))
destination = OUT / "clay"
destination.mkdir(exist_ok=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 16
scene.cycles.use_denoising = True
scene.render.threads_mode = "FIXED"
scene.render.threads = 6
scene.render.resolution_x = 800
scene.render.resolution_y = 504
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = "AgX"
scene.world = bpy.data.worlds.new("Neutral studio")
scene.world.use_nodes = True
background = scene.world.node_tree.nodes["Background"]
background.inputs["Color"].default_value = (.21, .22, .23, 1)
background.inputs["Strength"].default_value = .72

for name, grey, metal, rough in [
    ("mat_0000", .17, .05, .49), ("mat_0002", .46, .53, .32),
    ("mat_0020", .31, .02, .46), ("mat_0131", .66, 0, .28),
    ("mat_0132", .12, .02, .22),
]:
    material = bpy.data.materials.get(name)
    if material:
        material.use_nodes = True
        shader = material.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = (grey, grey, grey, 1)
        shader.inputs["Metallic"].default_value = metal
        shader.inputs["Roughness"].default_value = rough

def ue(xyz):
    return Vector((xyz[0], -xyz[1], xyz[2]))

def aim(obj, target):
    obj.rotation_euler = (target - obj.location).to_track_quat("-Z", "Y").to_euler()

camera = bpy.data.objects.new("Model inspection", bpy.data.cameras.new("Orthographic"))
scene.collection.objects.link(camera)
camera.data.type = "ORTHO"
camera.data.clip_end = 1000
scene.camera = camera
lights = []
for label, energy, size in [("Broad key", 250000, 84), ("Fill", 94000, 69), ("Rim", 170000, 65)]:
    source = bpy.data.lights.new(label, "AREA")
    source.energy, source.size = energy, size
    light = bpy.data.objects.new(label, source)
    scene.collection.objects.link(light)
    lights.append(light)

carafe = {179, 1343, 1344}
cup = {1345, 1346, 1347}
hardware = {178, 1348}
all_parts = carafe | cup | hardware
requested = set(sys.argv[sys.argv.index("--")+1:]) if "--" in sys.argv else set()
def frame(name, visible, target, eye, width):
    if requested and name not in requested:
        return
    for number in all_parts:
        bpy.data.objects[f"part_{number:05d}"].hide_render = number not in visible
    center = ue(target)
    camera.location = center + ue(eye)
    aim(camera, center)
    camera.data.ortho_scale = width
    side = 1 if eye[1] > 0 else -1
    for light, offset in zip(lights, [(-60, 69*side, 92), (68, 22*side, 48), (17, -70*side, 83)]):
        light.location = center + ue(offset)
        aim(light, center)
    scene.render.filepath = str(destination / (name + ".png"))
    bpy.ops.render.render(write_still=True)

frame("assembled", all_parts, (-93, -253, 126.5), (12, 122, 52), 97)
frame("carafe", carafe, (-114, -265, 130.0), (-62, 108, 73), 75)
frame("cup", cup, (-72, -245, 123.4), (28, 91, 87), 45)
frame("empty-back", hardware, (-93, -253, 119), (17, -105, 91), 105)
