# ART-FUT-DETAIL-03 (Claude): same-camera / same-exposure CPU review renders of one group, originals vs the new parts (LOD0; LOD1 / LOD2
# at the walking-distance views), readable wireframes (dark solid base + light 1.2 px diffuse lines on the target parts, everything else
# plain grey, 64 samples, no denoiser) and normals. Workbay rig of d03_survey_render.py (ceiling area light over the service aisle,
# aisle-side fill, rear rim), AgX, exposure 0. Cameras: the contract cameras, normal walking distance at standing eye height 168 cm (2 m
# front, forward and aft obliques, ~3.5 m far) and close details. Blender Cycles CPU, background, the textured .blend is opened read-only
# (never saved). Not Unreal and not GPU pictures.
# Usage: blender -b --factory-startup <D03_Workbay_<TAG>.blend> --python d03_render.py -- <Starship-Unreal-Lab dir> <TAG> <out dir>
import bpy, sys, os, json, math, time
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]; LAB, TAG, OUT = argv[:3]; os.makedirs(OUT, exist_ok=True)
CON = json.load(open(os.path.join(LAB, "Docs", "ArtContracts", "ART-FUT-DETAIL-03-workbay-cargo-equipment.json"), encoding="utf-8"))
SC = bpy.context.scene; T0 = time.time(); LOG = {"renders": [], "note": "Blender Cycles CPU review renders, not Unreal / GPU passes"}
bpy.context.preferences.addons["cycles"].preferences.compute_device_type = 'NONE'
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = max(2, (os.cpu_count() or 4) // 2)
SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.denoising_use_gpu = False; SC.cycles.max_bounces = 4
SC.view_settings.view_transform = 'AgX'; SC.view_settings.look = 'None'; SC.view_settings.exposure = 0.0; SC.view_settings.gamma = 1.0
SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGB'
def B(ue): return Vector((ue[0] / 100.0, -ue[1] / 100.0, ue[2] / 100.0))
w = SC.world or bpy.data.worlds.new("World"); SC.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (0.030, 0.034, 0.040, 1)
RIG = (("L_aisle_ceiling", (-860, -110, 245), (-865, -205, 100), (2.4, 0.8), 160.0, (1.0, 0.97, 0.92)), ("L_aisle_fill", (-760, 40, 175), (-865, -204, 110), (1.0, 0.6), 45.0, (0.85, 0.92, 1.0)),
       ("L_rear_rim", (-990, -120, 210), (-865, -205, 110), (1.0, 0.4), 30.0, (0.9, 0.95, 1.0)))
for nm, ue, tg, sz, pw, col in RIG:
    ld = bpy.data.lights.new(nm, 'AREA'); ld.shape = 'RECTANGLE'; ld.size, ld.size_y = sz; ld.energy = pw; ld.color = col
    o = bpy.data.objects.new(nm, ld); SC.collection.objects.link(o); o.location = B(ue); o.rotation_euler = (B(tg) - o.location).to_track_quat('-Z', 'Y').to_euler()
LOG["lights"] = "workbay rig of d03_survey_render.py: aisle ceiling area 160 W, aisle fill 45 W, rear rim 30 W, world 0.03; AgX, exposure 0 for every picture"
VIEWS = {c["name"]: (c["eyeCm"], c["targetCm"], c["fov"], (1600, 900)) for c in CON["cameras"] if c["name"] in ("service_aisle", "service_rear")}
VIEWS.update({"walk_front_2m": ((-860, -10, 168), (-865, -205, 105), 60, (1600, 900)), "walk_oblique_fwd": ((-720, -60, 168), (-860, -205, 110), 60, (1600, 900)),
              "walk_oblique_aft": ((-935, -40, 168), (-870, -205, 110), 60, (1600, 900)), "walk_far": ((-640, 40, 168), (-865, -205, 110), 60, (1600, 900)),
              "canister_close": ((-800, -150, 135), (-840, -204, 115), 45, (1280, 720)), "top_close": ((-860, -150, 200), (-865, -205, 150), 50, (1280, 720)),
              "plinth_close": ((-790, -130, 40), (-820, -210, 10), 50, (1280, 720)), "rail_close": ((-770, -120, 120), (-805, -204, 110), 45, (1280, 720))})
CAMS = {}
for name, (eye, tgt, fov, res) in VIEWS.items():
    cd = bpy.data.cameras.new(name); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(fov); cd.clip_start = 0.01; cd.clip_end = 60
    c = bpy.data.objects.new(name, cd); SC.collection.objects.link(c); c.location = B(eye); c.rotation_euler = (B(tgt) - c.location).to_track_quat('-Z', 'Y').to_euler(); CAMS[name] = (c, res)
    LOG.setdefault("cameras", {})[name] = {"eyeUeCm": eye, "targetUeCm": tgt, "hfovDeg": fov}
def objs(c): cc = bpy.data.collections.get(c); return list(cc.objects) if cc else []
GROUPS = {k: objs(k) for k in ("SRC_Context", "SRC_%s_Original" % TAG, "%s_LOD0" % TAG, "%s_LOD1" % TAG, "%s_LOD2" % TAG, "%s_BakeHigh" % TAG)}
for c in ("%s_LOD1" % TAG, "%s_LOD2" % TAG): bpy.data.collections[c].hide_render = False
def key(v): return "SRC_%s_Original" % TAG if v == "before" else "%s_%s" % (TAG, v)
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
    for v in ("before", "LOD0"): render("beauty_%s_%s" % (camname, v), camname, v)
for camname in ("walk_front_2m", "walk_far", "service_aisle"):
    for v in ("LOD1", "LOD2"): render("beauty_%s_%s" % (camname, v), camname, v)
for camname in ("walk_front_2m", "canister_close"):
    for v in ("before", "LOD0"): render("wire_%s_%s" % (camname, "original" if v == "before" else v), camname, v, "wire")
render("wire_walk_front_2m_LOD2", "walk_front_2m", "LOD2", "wire")
for v in ("before", "LOD0"): render("normal_walk_front_2m_%s" % ("original" if v == "before" else v), "walk_front_2m", v, "normal")
LOG["seconds"] = round(time.time() - T0, 1); json.dump(LOG, open(os.path.join(OUT, "render-log.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("D03_RENDER_OK", LOG["seconds"], flush=True)
