# ART-GP-006-NPC engineer v1 (Claude): the single full-body three-quarter preview of LOD0 with the delivered texture set
# (Cycles CPU, one camera, one frame of a clip). Not an Unreal or GPU picture.
# Usage: blender -b Engineer_source.blend --python g006_preview.py -- <out png> <action> <frame>
import bpy, sys, os, math
from mathutils import Vector, Euler
argv = sys.argv[sys.argv.index("--") + 1:]; OUTP, ACT, FR = argv[0], argv[1], int(argv[2])
SC = bpy.context.scene
bpy.context.preferences.addons["cycles"].preferences.compute_device_type = 'NONE'
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = max(2, (os.cpu_count() or 4) // 2)
SC.cycles.samples = 48; SC.cycles.use_denoising = True; SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.denoising_use_gpu = False; SC.cycles.max_bounces = 4
SC.view_settings.view_transform = 'AgX'; SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGB'
SC.render.resolution_x, SC.render.resolution_y = 900, 1400
for o in SC.objects:
    if o.type == 'MESH': o.hide_render = (o.name != "SK_Engineer_LOD0")
arm = bpy.data.objects["Armature"]; arm.animation_data_create(); act = bpy.data.actions[ACT]; arm.animation_data.action = act
if hasattr(arm.animation_data, "action_slot") and act.slots: arm.animation_data.action_slot = act.slots[0]
SC.frame_set(FR)
w = bpy.data.worlds.new("w"); SC.world = w; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.50, 0.53, 0.57, 1); bg.inputs[1].default_value = 0.55
key = bpy.data.objects.new("key", bpy.data.lights.new("key", 'SUN')); SC.collection.objects.link(key); key.data.energy = 3.2; key.data.angle = math.radians(6)
key.rotation_euler = Euler((math.radians(52), 0, math.radians(-50)))
rim = bpy.data.objects.new("rim", bpy.data.lights.new("rim", 'SUN')); SC.collection.objects.link(rim); rim.data.energy = 1.4; rim.rotation_euler = Euler((math.radians(60), 0, math.radians(150)))
gm = bpy.data.materials.new("floor"); gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.30, 0.31, 0.32, 1); gm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.8
gp = bpy.data.meshes.new("floor"); gp.from_pydata([(-4, -4, 0), (4, -4, 0), (4, 4, 0), (-4, 4, 0)], [], [(0, 1, 2, 3)]); g = bpy.data.objects.new("floor", gp); SC.collection.objects.link(g); g.data.materials.append(gm)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); SC.collection.objects.link(cam); SC.camera = cam; cam.data.lens = 60
a = math.radians(35); d = Vector((math.cos(a), -math.sin(a), 0.16)).normalized(); tgt = Vector((0, 0, 0.88)); cam.location = tgt + d * 4.3
cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
SC.render.filepath = OUTP; bpy.ops.render.render(write_still=True); print("G006_PREVIEW_OK", OUTP, flush=True)
