# ART-GP-006-NPC engineer v1 (Claude): working clay views of one LOD (front / side / three-quarter, orthographic, Cycles CPU, low samples)
# with the material zones tinted, for proportion checks only (not a delivery preview).
# Usage: blender -b <model.blend> --python g006_clay.py -- <out prefix> [lod name] [action blend path::action name::frame]
import bpy, sys, os, math
from mathutils import Vector, Euler
argv = sys.argv[sys.argv.index("--") + 1:]; PRE = argv[0]; LODN = argv[1] if len(argv) > 1 else "SK_Engineer_LOD0"
SC = bpy.context.scene
bpy.context.preferences.addons["cycles"].preferences.compute_device_type = 'NONE'
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = max(2, (os.cpu_count() or 4) // 2)
SC.cycles.samples = 16; SC.cycles.use_denoising = True; SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.denoising_use_gpu = False; SC.cycles.max_bounces = 3
SC.view_settings.view_transform = 'AgX'; SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGB'
SC.render.resolution_x, SC.render.resolution_y = 520, 900
for o in SC.objects:
    if o.type == 'MESH': o.hide_render = (o.name != LODN)
ob = bpy.data.objects[LODN]
COL = [(0.24, 0.30, 0.34), (0.16, 0.19, 0.21), (0.75, 0.42, 0.15), (0.05, 0.05, 0.05), (0.03, 0.03, 0.03), (0.06, 0.06, 0.06), (0.30, 0.22, 0.12), (0.55, 0.55, 0.52),
       (0.62, 0.44, 0.34), (0.10, 0.11, 0.12), (0.10, 0.07, 0.05), (0.9, 0.9, 0.9), (0.45, 0.25, 0.22), (0.12, 0.13, 0.13)]
mat = bpy.data.materials.new("clay_zones"); mat.use_nodes = True; nt = mat.node_tree; bs = nt.nodes["Principled BSDF"]
at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "zone"; at.attribute_type = 'GEOMETRY'
mp = nt.nodes.new("ShaderNodeMath"); mp.operation = 'DIVIDE'; mp.inputs[1].default_value = 16.0; nt.links.new(at.outputs["Fac"], mp.inputs[0])
cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.interpolation = 'CONSTANT'
els = cr.color_ramp.elements
while len(els) < len(COL): els.new(0.5)
for i, c in enumerate(COL): els[i].position = (i - 0.5) / 16.0 if i else 0.0; els[i].color = (*c, 1)
nt.links.new(mp.outputs[0], cr.inputs[0]); nt.links.new(cr.outputs[0], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.7
ob.data.materials.clear(); ob.data.materials.append(mat)
if len(argv) > 2:
    bp, an, fr = argv[2].split("::")
    if an in bpy.data.actions: act = bpy.data.actions[an]
    else:
        with bpy.data.libraries.load(bp, link=False) as (src, dst): dst.actions = [an]
        act = dst.actions[0]
    arm = bpy.data.objects["SK_Engineer"]; arm.animation_data_create(); arm.animation_data.action = act
    if hasattr(arm.animation_data, "action_slot") and act.slots: arm.animation_data.action_slot = act.slots[0]
    SC.frame_set(int(fr))
w = bpy.data.worlds.new("w"); SC.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.57, 0.6, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.6
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", 'SUN')); SC.collection.objects.link(sun); sun.data.energy = 3.0; sun.rotation_euler = Euler((math.radians(50), 0, math.radians(-35)))
gp = bpy.data.meshes.new("ground"); gp.from_pydata([(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], [], [(0, 1, 2, 3)]); g = bpy.data.objects.new("ground", gp); SC.collection.objects.link(g)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); SC.collection.objects.link(cam); SC.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = 2.0
for tag, yaw in (("front", 0), ("side", 90), ("tq", 35)):                     # yaw 0 = camera on +X (UE forward) looking back at the face
    a = math.radians(yaw); d = Vector((math.cos(a), -math.sin(a), 0)); cam.location = Vector((0, 0, 0.9)) + d * 6
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
    SC.render.filepath = PRE + "_" + tag + ".png"; bpy.ops.render.render(write_still=True)
print("G006_CLAY_OK", flush=True)
