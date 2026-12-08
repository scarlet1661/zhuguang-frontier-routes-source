# ART-FUT-DETAIL-02 P3 / P4 (Claude): survey pictures of the ORIGINAL control modules and insert pads before modelling (CPU, read-only .blend).
# Each view twice: as imported (manifest colours) and coded: whitelist targets orange, non-whitelist parts they carry or hold blue,
# everything else grey. Same light rig / AgX / exposure as the review renders. Survey only: not a comparison and not a GPU / Unreal picture.
# Usage: blender -b --factory-startup <any P1/P2 build .blend with SRC_Context> --python p34_survey_render.py -- <inventory json> <out dir>
import bpy, sys, os, json, math
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]; INV = json.load(open(argv[0], encoding="utf-8")); OUT = argv[1]; os.makedirs(OUT, exist_ok=True)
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
for o in SC.objects:                                         # originals only: hide every new candidate and bake helper
    if o.type == 'MESH': o.hide_render = not o.name.startswith("SRC_")
targets = set(INV["parts"]); carried = {c["part"] for r in INV["parts"].values() for c in r["carries"]} | {s["into"] for r in INV["parts"].values() for s in r["sinksInto"]}
carried -= targets
def flat(name, rgb):
    m = bpy.data.materials.new(name); m.use_nodes = True; bs = m.node_tree.nodes["Principled BSDF"]; bs.inputs["Base Color"].default_value = rgb + (1,); bs.inputs["Roughness"].default_value = 0.7; return m
CODE = {"t": flat("CODE_target", (0.9, 0.35, 0.05)), "c": flat("CODE_carried", (0.1, 0.35, 0.9)), "o": flat("CODE_other", (0.35, 0.36, 0.37))}
orig = {o.name: [s.material for s in o.material_slots] for o in SC.objects if o.type == 'MESH'}
def coded(on):
    for o in SC.objects:
        if o.type != 'MESH' or not o.name.startswith("SRC_"): continue
        pid = "_".join(o.name.split("_")[1:3]); k = "t" if pid in targets else ("c" if pid in carried else "o")
        for i, s in enumerate(o.material_slots): s.material = CODE[k] if on else orig[o.name][i]
VIEWS = {"right_stack": ((735, 150, 160), (782, 113, 122), 45), "left_stack": ((735, -150, 160), (784, -113, 116), 45),
         "left_buttons": ((745, -150, 140), (777, -150, 108), 40), "right_buttons": ((745, 150, 140), (777, 150, 108), 40),
         "centre_strip": ((760, 0, 140), (803, 0, 99), 50), "inserts_overview": ((700, 0, 200), (815, 0, 100), 75)}
for name, (eye, tgt, fov) in VIEWS.items():
    cd = bpy.data.cameras.new(name); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(fov); cd.clip_start = 0.01
    c = bpy.data.objects.new(name, cd); SC.collection.objects.link(c); c.location = B(eye); c.rotation_euler = (B(tgt) - c.location).to_track_quat('-Z', 'Y').to_euler(); SC.camera = c
    for on in (False, True):
        coded(on); SC.render.filepath = os.path.join(OUT, "survey_%s_%s.png" % (name, "coded" if on else "plain")); bpy.ops.render.render(write_still=True); print("SURVEY", name, on, flush=True)
json.dump({"views": VIEWS, "targets": sorted(targets), "carriedOrHolding": sorted(carried)}, open(os.path.join(OUT, "survey-log.json"), "w"), indent=1)
print("SURVEY_OK", flush=True)
