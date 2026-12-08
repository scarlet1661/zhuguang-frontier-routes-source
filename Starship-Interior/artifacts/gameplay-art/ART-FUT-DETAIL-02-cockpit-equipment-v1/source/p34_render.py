# ART-FUT-DETAIL-02 P3 / P4 (Claude): same-camera / same-exposure CPU review renders, originals vs the new parts (LOD0, LOD1 / LOD2 at the
# overview views), readable wireframes (dark solid base + light 1.2 px diffuse lines on the target parts, everything else plain grey,
# 64 samples, no denoiser) and normals. Same light rig / AgX / exposure as all review renders of this request; Blender Cycles CPU,
# background, the textured .blend is opened read-only (never saved). Not Unreal and not GPU pictures.
# Usage: blender -b --factory-startup <K01_CockpitEquipment_P34.blend> --python p34_render.py -- <out dir>
import bpy, sys, os, json, math, time
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]; OUT = argv[0]; os.makedirs(OUT, exist_ok=True)
SC = bpy.context.scene; T0 = time.time(); LOG = {"renders": [], "note": "Blender Cycles CPU review renders, not Unreal / GPU passes"}
bpy.context.preferences.addons["cycles"].preferences.compute_device_type = 'NONE'
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = max(2, (os.cpu_count() or 4) // 2)
SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.denoising_use_gpu = False; SC.cycles.max_bounces = 4
SC.view_settings.view_transform = 'AgX'; SC.view_settings.look = 'None'; SC.view_settings.exposure = 0.0; SC.view_settings.gamma = 1.0
SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGB'
def B(ue): return Vector((ue[0] / 100.0, -ue[1] / 100.0, ue[2] / 100.0))
w = SC.world or bpy.data.worlds.new("World"); SC.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (0.030, 0.034, 0.040, 1)
for nm, ue, tg, sz, pw, col in (("L_ceiling", (790, 0, 235), (820, 0, 95), (1.6, 0.9), 70.0, (1.0, 0.97, 0.92)), ("L_pilot_fill", (690, 40, 150), (800, -40, 95), (0.8, 0.6), 22.0, (0.85, 0.92, 1.0)),
                                ("L_screen_rim", (900, 0, 140), (790, 0, 100), (1.2, 0.3), 14.0, (0.7, 0.85, 1.0))):
    ld = bpy.data.lights.new(nm, 'AREA'); ld.shape = 'RECTANGLE'; ld.size, ld.size_y = sz; ld.energy = pw; ld.color = col
    o = bpy.data.objects.new(nm, ld); SC.collection.objects.link(o); o.location = B(ue); o.rotation_euler = (B(tg) - o.location).to_track_quat('-Z', 'Y').to_euler()
LOG["lights"] = "console-shell rig: ceiling area 70 W, pilot-side fill 22 W, screen-side rim 14 W, world 0.03; AgX, exposure 0 for every picture"
EYE = (725, 0, 187)
VIEWS = {"seat_fwd": (EYE, (1000, 0, 187), 76, (1600, 900)), "seat_down_169": (EYE, (846, 0, 94), 76, (1600, 900)), "seat_down_1610": (EYE, (846, 0, 94), 76, (1440, 900)),
         "right_stack": ((735, 150, 160), (782, 113, 122), 45, (1280, 720)), "left_stack": ((735, -150, 160), (784, -113, 116), 45, (1280, 720)),
         "left_keys": ((745, -150, 140), (777, -150, 108), 40, (1280, 720)), "right_keys": ((745, 150, 140), (777, 150, 108), 40, (1280, 720)),
         "centre_strip": ((760, 0, 140), (803, 0, 99), 50, (1280, 720)), "inserts_overview": ((700, 0, 200), (815, 0, 100), 75, (1280, 720)),
         # MAIN204 local evidence of the throttle head support face under the five bars: from above, grazing at bar height, from below the plane
         "throttle_above": ((785.52, -112.98, 160), (785.5, -113, 129), 30, (960, 540)), "throttle_grazing": ((745, -113, 129.3), (785.5, -113, 129.0), 18, (960, 540)),
         "throttle_below": ((765, -140, 125), (785.5, -113, 129), 30, (960, 540))}
CAMS = {}
for name, (eye, tgt, fov, res) in VIEWS.items():
    cd = bpy.data.cameras.new(name); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(fov); cd.clip_start = 0.01; cd.clip_end = 50
    c = bpy.data.objects.new(name, cd); SC.collection.objects.link(c); c.location = B(eye); c.rotation_euler = (B(tgt) - c.location).to_track_quat('-Z', 'Y').to_euler(); CAMS[name] = (c, res)
    LOG.setdefault("cameras", {})[name] = {"eyeUeCm": eye, "targetUeCm": tgt, "hfovDeg": fov}
def objs(c): cc = bpy.data.collections.get(c); return list(cc.objects) if cc else []
GROUPS = {k: objs(k) for k in ("SRC_Context", "SRC_P34_Original", "P34_LOD0", "P34_LOD1", "P34_LOD2", "P34_BakeHigh")}
for c in ("P34_LOD1", "P34_LOD2"): bpy.data.collections[c].hide_render = False
def key(v): return "SRC_P34_Original" if v == "before" else "P34_" + v
def flat(name, v):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; [nt.nodes.remove(n) for n in list(nt.nodes)]
    out = nt.nodes.new("ShaderNodeOutputMaterial"); d = nt.nodes.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (v, v, v, 1); nt.links.new(d.outputs[0], out.inputs[0]); return m
def wire():
    m = bpy.data.materials.new("VIEW_wire"); m.use_nodes = True; nt = m.node_tree; [nt.nodes.remove(n) for n in list(nt.nodes)]
    out = nt.nodes.new("ShaderNodeOutputMaterial"); wf = nt.nodes.new("ShaderNodeWireframe"); wf.use_pixel_size = True; wf.inputs[0].default_value = 1.2
    base = nt.nodes.new("ShaderNodeBsdfDiffuse"); base.inputs[0].default_value = (0.06, 0.06, 0.065, 1); line = nt.nodes.new("ShaderNodeBsdfDiffuse"); line.inputs[0].default_value = (0.75, 0.72, 0.62, 1)
    mx = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(wf.outputs[0], mx.inputs[0]); nt.links.new(base.outputs[0], mx.inputs[1]); nt.links.new(line.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0]); return m
def normal_mat():
    m = bpy.data.materials.new("VIEW_normal"); m.use_nodes = True; nt = m.node_tree; [nt.nodes.remove(n) for n in list(nt.nodes)]
    out = nt.nodes.new("ShaderNodeOutputMaterial"); g = nt.nodes.new("ShaderNodeNewGeometry"); vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = 'MULTIPLY_ADD'
    nt.links.new(g.outputs["Normal"], vm.inputs[0]); vm.inputs[1].default_value = (0.5, 0.5, 0.5); vm.inputs[2].default_value = (0.5, 0.5, 0.5)
    e = nt.nodes.new("ShaderNodeEmission"); nt.links.new(vm.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], out.inputs["Surface"]); return m
WIRE, GREYM, NORMAL = wire(), flat("VIEW_grey", 0.25), normal_mat()
ORIGMAT = {o.name: [s.material for s in o.material_slots] for ol in GROUPS.values() for o in ol}
def render(name, camname, v, mode="beauty"):
    show = {"SRC_Context", key(v)}
    for g, ol in GROUPS.items():
        for o in ol:
            o.hide_render = g not in show
            for i, s in enumerate(o.material_slots): s.material = (WIRE if g == key(v) else GREYM) if mode == "wire" else ORIGMAT[o.name][i]
    vl = bpy.context.view_layer; vl.material_override = NORMAL if mode == "normal" else None
    for L in [o for o in SC.objects if o.type == 'LIGHT']: L.hide_render = mode == "normal"
    bg.inputs[1].default_value = 0.0 if mode == "normal" else 1.0
    c, res = CAMS[camname]; SC.camera = c; SC.cycles.samples = 96 if mode == "beauty" else (64 if mode == "wire" else 16); SC.cycles.use_denoising = mode == "beauty"
    SC.cycles.filter_width = 1.0 if mode == "wire" else 1.5; SC.render.resolution_x, SC.render.resolution_y = res; SC.render.resolution_percentage = 100
    SC.render.filepath = os.path.join(OUT, name + ".png"); t = time.time(); bpy.ops.render.render(write_still=True); vl.material_override = None
    LOG["renders"].append({"file": name + ".png", "camera": camname, "variant": v, "mode": mode, "samples": SC.cycles.samples, "seconds": round(time.time() - t, 1)}); print("RENDER", name, round(time.time() - t, 1), flush=True)
for camname in VIEWS:
    for v in (("before", "LOD0", "LOD1", "LOD2") if camname.startswith("throttle_") else ("before", "LOD0")): render("beauty_%s_%s" % (camname, v), camname, v)
for camname in ("right_stack", "left_stack", "inserts_overview"):
    for v in ("LOD1", "LOD2"): render("beauty_%s_%s" % (camname, v), camname, v)
for camname in ("right_stack", "left_stack", "left_keys"):
    for v in ("before", "LOD0"): render("wire_%s_%s" % (camname, "original" if v == "before" else v), camname, v, "wire")
render("wire_right_stack_LOD2", "right_stack", "LOD2", "wire")
for v in ("before", "LOD0"): render("normal_right_stack_%s" % ("original" if v == "before" else v), "right_stack", v, "normal")
LOG["seconds"] = round(time.time() - T0, 1); json.dump(LOG, open(os.path.join(OUT, "render-log.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("P34_RENDER_OK", LOG["seconds"], flush=True)
