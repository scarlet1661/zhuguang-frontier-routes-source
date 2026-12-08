# ART-FUT-DETAIL-02 P3 / P4 greybox (Claude): same-camera / same-exposure CPU pictures, originals vs greybox LOD0 in one neutral clay.
# Same light rig / AgX / exposure as the other review renders; Blender Cycles CPU, background, .blend opened read-only. The other originals
# keep their manifest colours. Greybox review only: not a material read, not an Unreal / GPU picture.
# Usage: blender -b --factory-startup <K01_CockpitEquipment_P34_greybox.blend> --python p34_grey_render.py -- <out dir>
import bpy, sys, os, json, math
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]; OUT = argv[0]; os.makedirs(OUT, exist_ok=True)
SC = bpy.context.scene; bpy.context.preferences.addons["cycles"].preferences.compute_device_type = 'NONE'
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = max(2, (os.cpu_count() or 4) // 2)
SC.cycles.samples = 24; SC.cycles.use_denoising = True; SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.denoising_use_gpu = False
SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0; SC.render.resolution_x, SC.render.resolution_y = 960, 540
def B(ue): return Vector((ue[0] / 100.0, -ue[1] / 100.0, ue[2] / 100.0))
w = SC.world or bpy.data.worlds.new("World"); SC.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (0.030, 0.034, 0.040, 1)
for nm, ue, tg, sz, pw, col in (("L_ceiling", (790, 0, 235), (820, 0, 95), (1.6, 0.9), 70.0, (1.0, 0.97, 0.92)), ("L_pilot_fill", (690, 40, 150), (800, -40, 95), (0.8, 0.6), 22.0, (0.85, 0.92, 1.0)),
                                ("L_screen_rim", (900, 0, 140), (790, 0, 100), (1.2, 0.3), 14.0, (0.7, 0.85, 1.0))):
    ld = bpy.data.lights.new(nm, 'AREA'); ld.shape = 'RECTANGLE'; ld.size, ld.size_y = sz; ld.energy = pw; ld.color = col
    o = bpy.data.objects.new(nm, ld); SC.collection.objects.link(o); o.location = B(ue); o.rotation_euler = (B(tg) - o.location).to_track_quat('-Z', 'Y').to_euler()
clay = bpy.data.materials.new("VIEW_clay"); clay.use_nodes = True; bs = clay.node_tree.nodes["Principled BSDF"]; bs.inputs["Base Color"].default_value = (0.42, 0.43, 0.44, 1); bs.inputs["Roughness"].default_value = 0.6
NEW = list(bpy.data.collections["P34_LOD0"].objects); OLD = list(bpy.data.collections["SRC_P34_Original"].objects)
for o in NEW: o.data.materials[0] = clay
VIEWS = {"seat": ((725, 0, 187), (800, 0, 105), 76), "right_stack": ((735, 150, 160), (782, 113, 122), 45), "left_stack": ((735, -150, 160), (784, -113, 116), 45),
         "left_keys": ((745, -150, 140), (777, -150, 108), 40), "centre_strip": ((760, 0, 140), (803, 0, 99), 50), "inserts_overview": ((700, 0, 200), (815, 0, 100), 75)}
for name, (eye, tgt, fov) in VIEWS.items():
    cd = bpy.data.cameras.new(name); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(fov); cd.clip_start = 0.01
    c = bpy.data.objects.new(name, cd); SC.collection.objects.link(c); c.location = B(eye); c.rotation_euler = (B(tgt) - c.location).to_track_quat('-Z', 'Y').to_euler(); SC.camera = c
    for variant in ("before", "greybox"):
        for o in NEW: o.hide_render = variant == "before"
        for o in OLD: o.hide_render = variant != "before"
        SC.render.filepath = os.path.join(OUT, "%s_%s.png" % (name, variant)); bpy.ops.render.render(write_still=True); print("RENDER", name, variant, flush=True)
json.dump({"views": VIEWS, "samples": 24, "note": "Cycles CPU greybox review, not Unreal / GPU"}, open(os.path.join(OUT, "render-log.json"), "w"), indent=1)
print("P34_GREY_RENDER_OK", flush=True)
