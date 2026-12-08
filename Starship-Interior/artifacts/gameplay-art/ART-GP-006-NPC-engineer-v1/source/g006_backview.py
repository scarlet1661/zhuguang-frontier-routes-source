# ART-GP-006-NPC engineer v1 r3 (Claude, MAIN216 E216-01): before / after CPU renders for the back-weight repair. Renders one source .blend
# (r2 or r3, read-only, never saved) with the delivered texture set: Cycles CPU, about the player's view distance (2.6 m, eye height 1.6 m),
# one image per shot. Not an Unreal or GPU picture. Unit-aware (the r2 / r3 sources are native centimetres).
# Shot = clip:frame:azimuth:lod, azimuth in degrees around the character in UE axes (0 = in front, 180 = behind, 215 = behind-left).
# Usage: blender -b <Engineer_source.blend> --python g006_backview.py -- <out dir> <prefix> <shot,shot,...>
import bpy, sys, os, math
from mathutils import Vector, Euler
argv = sys.argv[sys.argv.index("--") + 1:]; OUT, PRE, SHOTS = argv[0], argv[1], [s.split(":") for s in argv[2].split(",")]; os.makedirs(OUT, exist_ok=True)
SC = bpy.context.scene; U = 1.0 / (SC.unit_settings.scale_length * 100.0)              # Blender units per cm
bpy.context.preferences.addons["cycles"].preferences.compute_device_type = 'NONE'
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = max(2, (os.cpu_count() or 4) // 2)
SC.cycles.samples = 32; SC.cycles.use_denoising = True; SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.denoising_use_gpu = False; SC.cycles.max_bounces = 4
SC.view_settings.view_transform = 'AgX'; SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGB'
SC.render.resolution_x, SC.render.resolution_y = 480, 720
w = bpy.data.worlds.new("w"); SC.world = w; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.50, 0.53, 0.57, 1); bg.inputs[1].default_value = 0.55
for nm, en, rot in (("key", 3.0, (52, 0, 160)), ("fill", 1.2, (60, 0, -60)), ("rim", 1.0, (65, 0, 30))):
    L = bpy.data.objects.new(nm, bpy.data.lights.new(nm, 'SUN')); SC.collection.objects.link(L); L.data.energy = en; L.data.angle = math.radians(6); L.rotation_euler = Euler([math.radians(a) for a in rot])
gm = bpy.data.materials.new("floor"); gm.use_nodes = True; gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.30, 0.31, 0.32, 1)
gp = bpy.data.meshes.new("floor"); s = 400 * U; gp.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)]); g = bpy.data.objects.new("floor", gp); SC.collection.objects.link(g); g.data.materials.append(gm)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); SC.collection.objects.link(cam); SC.camera = cam; cam.data.lens = 42; cam.data.clip_start = 1 * U; cam.data.clip_end = 2000 * U
arm = bpy.data.objects["Armature"]; arm.animation_data_create()
for clip, fr, az, lod in SHOTS:
    for o in SC.objects:
        if o.type == 'MESH' and o.name.startswith(("SK_Engineer", "SM_Engineer")): o.hide_render = (o.name != "SK_Engineer_LOD%s" % lod)
    act = bpy.data.actions[clip]; arm.animation_data.action = act
    if hasattr(arm.animation_data, "action_slot") and act.slots: arm.animation_data.action_slot = act.slots[0]
    SC.frame_set(int(fr)); a = math.radians(float(az)); tgt = Vector((0, 0, 100 * U))
    cam.location = Vector((260 * math.cos(a) * U, -260 * math.sin(a) * U, 160 * U))      # UE (x, y) -> Blender (x, -y)
    cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    SC.render.filepath = os.path.join(OUT, "%s_%s_f%03d_az%s_lod%s.png" % (PRE, clip[9:], int(fr), az, lod)); bpy.ops.render.render(write_still=True)
    print("G006_BACKVIEW", SC.render.filepath, flush=True)
print("G006_BACKVIEW_OK", len(SHOTS), flush=True)
