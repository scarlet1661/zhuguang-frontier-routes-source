# ART-GP-008-P1 (Claude): backdrop for the combined scale chart - the frozen GP007-P2 LOD0 (opened read only, never saved) in the open
# proposal pose, orthographic side view from starboard, Cycles on the CPU, transparent film.  Writes the PNG and the camera mapping
# (image x = +X, image y = -Z, px per cm) so gp008_previews.py can place the effect sprites at the P1 marker positions.
# Usage: blender -b <staging-p2 GP007_P2_visual.blend> --python gp008_scale_render.py -- <out dir> <P1 assembly.json>
import bpy, sys, os, json, math
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]; OUT, ASM = argv[0], argv[1]; os.makedirs(OUT, exist_ok=True); A = json.load(open(ASM, encoding="utf-8"))
SC = bpy.context.scene; SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 48; SC.cycles.use_denoising = True
SC.render.film_transparent = True; SC.view_settings.view_transform = 'Standard'; SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGBA'
W = bpy.data.worlds.new("w"); SC.world = W
if W.node_tree is None: W.use_nodes = True
W.node_tree.nodes["Background"].inputs["Color"].default_value = (0.32, 0.33, 0.35, 1); W.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.9
for o in list(bpy.data.objects):
    if o.type in ('LIGHT', 'CAMERA'): bpy.data.objects.remove(o, do_unlink=True)
for o in bpy.data.objects:
    if o.type == 'MESH': o.hide_render = not o.name.endswith("_LOD0")
for cid, sgn in (("weapon_door_l", 1), ("weapon_door_r", -1)): bpy.data.objects["SM_GP007_%s_LOD0" % cid].rotation_euler = (math.radians(90 * sgn), 0, 0)
t = A["components"]["weapon_barrels"]["localTransform"]["translationCm"]; bpy.data.objects["SM_GP007_weapon_barrels_LOD0"].location = (t[0] + A["hinges"]["weapon_barrels"]["rangeCm"][1], -t[1], t[2])
for name, rot, e in (("key", (math.radians(40), math.radians(-25), math.radians(-35)), 3.2), ("fill", (math.radians(110), math.radians(30), math.radians(150)), 0.8)):
    l = bpy.data.lights.new(name, 'SUN'); l.energy = e; o = bpy.data.objects.new(name, l); o.rotation_euler = rot; SC.collection.objects.link(o)
CX, CZ, SPAN, RW, RH = 125.0, -20.0, 2200.0, 2640, 700
cd = bpy.data.cameras.new("cam"); cd.type = 'ORTHO'; cd.ortho_scale = SPAN; cd.sensor_fit = 'HORIZONTAL'; cd.clip_end = 100000; cam = bpy.data.objects.new("cam", cd); SC.collection.objects.link(cam)
cam.location = (CX, -5000.0, CZ); cam.rotation_euler = Vector((0, 1, 0)).to_track_quat('-Z', 'Z').to_euler(); SC.camera = cam
SC.render.resolution_x, SC.render.resolution_y, SC.render.resolution_percentage = RW, RH, 100
SC.render.filepath = os.path.join(OUT, "gp007_p2_side_open.png"); bpy.ops.render.render(write_still=True)
json.dump({"image": "gp007_p2_side_open.png", "centreXCm": CX, "centreZCm": CZ, "pxPerCm": RW / SPAN, "size": [RW, RH], "view": "orthographic from starboard; image x = +X, image y = -Z",
           "pose": "GP007-P2 LOD0, doors 90 deg, barrels +99.83 cm (proposal pose)"}, open(os.path.join(OUT, "scale-camera.json"), "w"), indent=1)
print("GP008_SCALE_RENDER_OK", flush=True)
