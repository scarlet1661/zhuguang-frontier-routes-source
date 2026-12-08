# ART-GP-006-NPC engineer v1 (Claude): side-view frames of one clip on LOD0 for a gait contact sheet (Cycles CPU, orthographic, low samples).
# Ground ticks every 10 cm are moved with the ground (-v * t) so a planted boot stays on the same tick from frame to frame.
# Usage: blender -b Engineer_anim.blend --python g006_gait.py -- <out prefix> <action> <frames comma list> <ground speed cm/s> <clay|tex> [view yaw deg]
import bpy, sys, os, math, json
from mathutils import Vector, Euler
argv = sys.argv[sys.argv.index("--") + 1:]; PRE, ACT, FRAMES, V, MODE = argv[0], argv[1], [int(x) for x in argv[2].split(",")], float(argv[3]) / 100.0, argv[4]
YAW = float(argv[5]) if len(argv) > 5 else 90.0
SC = bpy.context.scene
bpy.context.preferences.addons["cycles"].preferences.compute_device_type = 'NONE'
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = max(2, (os.cpu_count() or 4) // 2)
SC.cycles.samples = 24 if MODE == "tex" else 12; SC.cycles.use_denoising = True; SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.denoising_use_gpu = False; SC.cycles.max_bounces = 3
SC.view_settings.view_transform = 'AgX'; SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGB'
RX, RY, OS = 300, 600, 1.9
SC.render.resolution_x, SC.render.resolution_y = RX, RY
for o in SC.objects:
    if o.type == 'MESH': o.hide_render = (o.name != "SK_Engineer_LOD0")
ob = bpy.data.objects["SK_Engineer_LOD0"]
if MODE == "clay":
    COL = [(0.24, 0.30, 0.34), (0.16, 0.19, 0.21), (0.75, 0.42, 0.15), (0.05, 0.05, 0.05), (0.03, 0.03, 0.03), (0.06, 0.06, 0.06), (0.30, 0.22, 0.12), (0.55, 0.55, 0.52),
           (0.62, 0.44, 0.34), (0.10, 0.11, 0.12), (0.10, 0.07, 0.05), (0.9, 0.9, 0.9), (0.45, 0.25, 0.22), (0.12, 0.13, 0.13)]
    mat = bpy.data.materials.new("clay_zones"); nt = mat.node_tree; bs = nt.nodes["Principled BSDF"]
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "zone"; at.attribute_type = 'GEOMETRY'
    mp = nt.nodes.new("ShaderNodeMath"); mp.operation = 'DIVIDE'; mp.inputs[1].default_value = 16.0; nt.links.new(at.outputs["Fac"], mp.inputs[0])
    cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.interpolation = 'CONSTANT'; els = cr.color_ramp.elements
    while len(els) < len(COL): els.new(0.5)
    for i, c in enumerate(COL): els[i].position = (i - 0.5) / 16.0 if i else 0.0; els[i].color = (*c, 1)
    nt.links.new(mp.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.7
    ob.data.materials.clear(); ob.data.materials.append(mat)
arm = bpy.data.objects.get("Armature") or bpy.data.objects["SK_Engineer"]; arm.animation_data_create(); act = bpy.data.actions[ACT]; arm.animation_data.action = act
if hasattr(arm.animation_data, "action_slot") and act.slots: arm.animation_data.action_slot = act.slots[0]
w = bpy.data.worlds.new("w"); SC.world = w; bg = w.node_tree.nodes["Background"]; bg.inputs[0].default_value = (0.55, 0.57, 0.6, 1); bg.inputs[1].default_value = 0.6
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", 'SUN')); SC.collection.objects.link(sun); sun.data.energy = 3.0; sun.rotation_euler = Euler((math.radians(50), 0, math.radians(-35)))
gm = bpy.data.materials.new("ground"); gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.42, 0.43, 0.45, 1)
tm = bpy.data.materials.new("ticks"); tm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.12, 0.12, 0.13, 1)
gp = bpy.data.meshes.new("ground"); gp.from_pydata([(-3, -3, -0.002), (3, -3, -0.002), (3, 3, -0.002), (-3, 3, -0.002)], [], [(0, 1, 2, 3)]); g = bpy.data.objects.new("ground", gp)
SC.collection.objects.link(g); g.data.materials.append(gm)
V_, F_ = [], []
for k in range(-12, 13):                                     # thin ground ticks every 10 cm across the walking strip
    x0 = k * 0.10; b = len(V_); V_ += [(x0 - 0.004, -0.6, -0.001), (x0 + 0.004, -0.6, -0.001), (x0 + 0.004, 0.6, -0.001), (x0 - 0.004, 0.6, -0.001)]; F_.append((b, b + 1, b + 2, b + 3))
tk = bpy.data.meshes.new("ticks"); tk.from_pydata(V_, [], F_); ticks = bpy.data.objects.new("ticks", tk); SC.collection.objects.link(ticks); ticks.data.materials.append(tm)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); SC.collection.objects.link(cam); SC.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = OS
a = math.radians(YAW); EL = math.radians(8.0)              # slight elevation so the ground ticks read
d = Vector((math.cos(a) * math.cos(EL), -math.sin(a) * math.cos(EL), math.sin(EL))); cam.location = Vector((0, 0, 0.92)) + d * 6; cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
for f in FRAMES:
    SC.frame_set(f); ticks.location.x = -((V * f / SC.render.fps) % 0.10)
    SC.render.filepath = "%s_f%03d.png" % (PRE, f); bpy.ops.render.render(write_still=True)
json.dump({"res": [RX, RY], "orthoScaleM": OS, "camCenterZ": 0.92, "elevationDeg": 8.0, "frames": FRAMES, "speedCmS": V * 100, "fps": SC.render.fps, "yaw": YAW}, open(PRE + "_meta.json", "w"))
print("G006_GAIT_OK", flush=True)
