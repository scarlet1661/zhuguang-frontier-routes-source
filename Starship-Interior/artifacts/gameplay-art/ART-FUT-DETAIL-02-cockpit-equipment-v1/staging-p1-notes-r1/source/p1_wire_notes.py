# ART-FUT-DETAIL-02 P1 notes r1 (Claude): readable wireframe pictures that replace the over-bright overlay of staging-p1
# previews/boards/board_wire_normal.png (Codex MAIN203). Two local spots only, at the delivered near cameras of p1_render.py:
# lower-left clip + handle foot, and the hood end with its gusset (LOD0 and LOD2), plus the originals at the same cameras.
# Target parts: dark solid base (diffuse 0.06) with light diffuse wire lines (Wireframe node, 1.2 px, no emission), lit by the usual
# rig; every other part plain mid grey without wire, so nothing shines through. 64 samples, no denoiser (it would smear the lines).
# The frozen staging-p1 .blend is opened read-only and never saved. Blender Cycles CPU, not an Unreal / GPU picture.
# Usage: blender -b --factory-startup <staging-p1/blend/K01_CockpitEquipment_P1.blend> --python p1_wire_notes.py -- <out dir>
import bpy, sys, os, json, math
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]; OUT = argv[0]; os.makedirs(OUT, exist_ok=True)
SC = bpy.context.scene; bpy.context.preferences.addons["cycles"].preferences.compute_device_type = 'NONE'
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = max(2, (os.cpu_count() or 4) // 2)
SC.cycles.samples = 64; SC.cycles.use_denoising = False; SC.cycles.filter_width = 1.0; SC.cycles.max_bounces = 3
SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0; SC.render.resolution_x, SC.render.resolution_y = 1280, 720
def B(ue): return Vector((ue[0] / 100.0, -ue[1] / 100.0, ue[2] / 100.0))
w = SC.world or bpy.data.worlds.new("World"); SC.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (0.030, 0.034, 0.040, 1)
for nm, ue, tg, sz, pw, col in (("L_ceiling", (790, 0, 235), (820, 0, 95), (1.6, 0.9), 70.0, (1.0, 0.97, 0.92)), ("L_pilot_fill", (690, 40, 150), (800, -40, 95), (0.8, 0.6), 22.0, (0.85, 0.92, 1.0)),
                                ("L_screen_rim", (900, 0, 140), (790, 0, 100), (1.2, 0.3), 14.0, (0.7, 0.85, 1.0))):
    ld = bpy.data.lights.new(nm, 'AREA'); ld.shape = 'RECTANGLE'; ld.size, ld.size_y = sz; ld.energy = pw; ld.color = col
    o = bpy.data.objects.new(nm, ld); SC.collection.objects.link(o); o.location = B(ue); o.rotation_euler = (B(tg) - o.location).to_track_quat('-Z', 'Y').to_euler()
def diffuse(name, v):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; [nt.nodes.remove(n) for n in list(nt.nodes)]
    out = nt.nodes.new("ShaderNodeOutputMaterial"); d = nt.nodes.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (v, v, v, 1); nt.links.new(d.outputs[0], out.inputs[0]); return m
def wire():
    m = bpy.data.materials.new("NOTES_wire"); m.use_nodes = True; nt = m.node_tree; [nt.nodes.remove(n) for n in list(nt.nodes)]
    out = nt.nodes.new("ShaderNodeOutputMaterial"); wf = nt.nodes.new("ShaderNodeWireframe"); wf.use_pixel_size = True; wf.inputs[0].default_value = 1.2
    base = nt.nodes.new("ShaderNodeBsdfDiffuse"); base.inputs[0].default_value = (0.06, 0.06, 0.065, 1); line = nt.nodes.new("ShaderNodeBsdfDiffuse"); line.inputs[0].default_value = (0.75, 0.72, 0.62, 1)
    mx = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(wf.outputs[0], mx.inputs[0]); nt.links.new(base.outputs[0], mx.inputs[1]); nt.links.new(line.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0]); return m
WIRE, GREY = wire(), diffuse("NOTES_grey", 0.25)
def objs(c): cc = bpy.data.collections.get(c); return list(cc.objects) if cc else []
GROUPS = {"before": objs("SRC_P1_Original"), "LOD0": objs("P1_LOD0"), "LOD1": objs("P1_LOD1"), "LOD2": objs("P1_LOD2")}; CTX = objs("SRC_Context")
for c in ("P1_LOD1", "P1_LOD2"): bpy.data.collections[c].hide_render = False
for o in objs("P1_BakeHigh"): o.hide_render = True
for o in CTX: o.data.materials.clear(); o.data.materials.append(GREY)
CAMS = {"near_clip_handle": ((793.6, -76, 124.5), (840.6, -68, 107.4)), "near_hood": ((818.1, 51, 177.3), (860.4, 66, 161.9))}   # = p1_render.py
LOG = {"renders": [], "note": "Cycles CPU, 64 samples, no denoiser; dark solid base + diffuse wire on the target parts only"}
for camname, (eye, tgt) in CAMS.items():
    cd = bpy.data.cameras.new(camname); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(40.0); cd.clip_start = 0.01
    c = bpy.data.objects.new(camname, cd); SC.collection.objects.link(c); c.location = B(eye); c.rotation_euler = (B(tgt) - c.location).to_track_quat('-Z', 'Y').to_euler(); SC.camera = c
    for v in (("before", "LOD0") if camname == "near_clip_handle" else ("before", "LOD0", "LOD2")):
        for g, ol in GROUPS.items():
            for o in ol: o.hide_render = g != v
        saved = {o.name: [s.material for s in o.material_slots] for o in GROUPS[v]}
        for o in GROUPS[v]:
            for s in o.material_slots: s.material = WIRE
        name = "wire_%s_%s" % (camname, "original" if v == "before" else v); SC.render.filepath = os.path.join(OUT, name + ".png"); bpy.ops.render.render(write_still=True)
        for o in GROUPS[v]:
            for s, mt in zip(o.material_slots, saved[o.name]): s.material = mt
        LOG["renders"].append({"file": name + ".png", "camera": camname, "eyeUeCm": eye, "targetUeCm": tgt, "hfovDeg": 40.0, "variant": v}); print("RENDER", name, flush=True)
json.dump(LOG, open(os.path.join(OUT, "render-log.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1); print("WIRE_NOTES_OK", flush=True)
