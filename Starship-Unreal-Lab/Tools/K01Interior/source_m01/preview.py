"""CPU/GPU preview of the aft bay from client camera positions (author preview, not the client)."""
import sys
from pathlib import Path
import bpy
from mathutils import Vector
out = Path(sys.argv[sys.argv.index("--") + 1]); out.mkdir(parents=True, exist_ok=True)
hide_new = "--base" in sys.argv
Z = 165
VIEWS = {"aft-800-look-aft": ([-780, 0, Z], [-1000, 0, 150], 80), "aft-850-port": ([-850, 30, Z], [-860, -300, 140], 85),
         "aft-850-starboard": ([-850, -30, Z], [-860, 300, 140], 85), "aft-look-fwd": ([-940, 0, Z], [-700, 0, 140], 85),
         "aft-fwd-corner-port": ([-900, 60, Z], [-739, -200, 120], 75), "aft-aft-corner-stbd": ([-800, -60, Z], [-970, 170, 130], 75)}
f = lambda p: Vector((p[0], -p[1], p[2]))
scene = bpy.context.scene
for o in bpy.data.objects:
    if o.name.startswith("M01 |"): o.hide_render = hide_new
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x, scene.render.resolution_y = 1280, 720
world = bpy.data.worlds.new("w"); scene.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs[1].default_value = 0.35
for p, e in (((-870, 0, 225), 6000), ((-870, -140, 205), 2500), ((-870, 140, 205), 2500), ((-760, 0, 200), 2000)):
    d = bpy.data.lights.new("l", "POINT"); d.energy = e * 100; d.shadow_soft_size = 12
    o = bpy.data.objects.new("l", d); o.location = f(p); scene.collection.objects.link(o)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); scene.collection.objects.link(cam); scene.camera = cam
cam.data.clip_start, cam.data.clip_end = 2, 5000; cam.data.sensor_fit = "HORIZONTAL"
import math
for name, (eye, aim, fov) in VIEWS.items():
    cam.location = f(eye); cam.rotation_euler = (f(aim) - f(eye)).to_track_quat("-Z", "Y").to_euler()
    cam.data.angle = math.radians(fov)
    scene.render.filepath = str(out / (name + ".png")); bpy.ops.render.render(write_still=True); print("RENDERED", name)
