"""Render two views of the actual exported meshes, with neutral materials."""
from pathlib import Path
import bpy
from mathutils import Vector

study = Path(__file__).resolve().parents[2]/"Automation/Evidence/K01BeddingStudy"
out = study/"shelf-and-ceiling-a"
bpy.ops.wm.open_mainfile(filepath=str(out/"K01-Berth-Manuals-and-Log.blend"))
s = bpy.context.scene
parts = [obj for obj in s.objects if obj.type == "MESH"]
with bpy.data.libraries.load(str(study/"bedside-wall-b/K01-Bedside-Continuous-B.blend"), link=False) as (sources, targets):
    targets.objects = [n for n in sources.objects if n == "part_00155"]
for obj in targets.objects:
    s.collection.objects.link(obj)
    parts.append(obj)
for obj in parts:
    obj.scale = (.01,)*3
s.render.engine = "CYCLES"
s.cycles.device = "CPU"
s.cycles.samples = 20
s.cycles.use_denoising = True
s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 960, 540, 100
s.view_settings.view_transform = "AgX"
for material in {slot.material for obj in parts for slot in obj.material_slots if slot.material}:
    material.use_nodes = True
    bs = material.node_tree.nodes.get("Principled BSDF")
    value = {"mat_0128":.64,"mat_0247":.21,"mat_0246":.13,"mat_0000":.10,"mat_0256":.32,
             "mat_0012":.33,"mat_0023":.29,"mat_0035":.23}.get(material.name, .36)
    bs.inputs["Base Color"].default_value = (value, value, value, 1)
    bs.inputs["Roughness"].default_value = .68 if material.name in ("mat_0128","mat_0035","mat_0006","mat_0012") else .45
s.world = bpy.data.worlds.new("Berth detail studio")
s.world.use_nodes = True
sky = s.world.node_tree.nodes["Background"]
sky.inputs["Color"].default_value = (.24,.25,.27,1)
sky.inputs["Strength"].default_value = .7


def cm(v):
    return Vector((v[0]/100, -v[1]/100, v[2]/100))


center = cm((248,-239,191))
for name, offset, energy, size in (("soft book side",(-.9,-1.1,1.4),145,1.1),
                                    ("rim",(.8,1.1,1.0),130,1.0),("cabinet fill",(1.3,-.6,.2),60,1.2)):
    light = bpy.data.lights.new(name, "AREA")
    light.energy, light.size = energy, size
    obj = bpy.data.objects.new(name, light)
    s.collection.objects.link(obj)
    obj.location = center+Vector(offset)
    obj.rotation_euler = (center-obj.location).to_track_quat("-Z","Y").to_euler()
camera = bpy.data.cameras.new("Detail camera")
camera.type = "ORTHO"
cam = bpy.data.objects.new("Detail camera",camera)
s.collection.objects.link(cam)
s.camera = cam
folder = out/"clay"
folder.mkdir(exist_ok=True)
for name, eye, target, span, visible in (
        ("manuals-front", (195,-131,264), (278,-281,198), .64, {"part_01310","part_01309","part_01308","part_01307"}),
        ("manuals-fore-edge", (349,-385,243), (278,-285,198), .58, {"part_01310","part_01309","part_01308","part_01307"}),
        ("log-rear-and-optic", (317,-284,240), (230,-218,183), 1.19, {"part_02638","part_02639"}),
        ("shelf-assembly", (96,-51,247), (252,-243,186), 1.64, {obj.name for obj in parts})):
    for obj in parts:
        obj.hide_render = obj.name not in visible
    cam.location = cm(eye)
    cam.rotation_euler = (cm(target)-cam.location).to_track_quat("-Z","Y").to_euler()
    camera.ortho_scale = span
    s.render.filepath = str(folder/(name+".png"))
    bpy.ops.render.render(write_still=True)
