# ART-FUT-DETAIL-02 display shells (Claude): same-camera / same-exposure CPU review renders of one shell batch (originals vs new LODs) with
# cameras derived from the batch's screen frame, so P2 (left display, instrument1) gets the views P1 got. Same light rig / AgX / exposure
# as p1_render.py (DETAIL-01 console-shell rig, unchanged); Blender Cycles CPU, background, the .blend is opened read-only (never saved).
#   beauty  originals vs LOD0 at the contract seat views (forward, review tilt 16:9 / 16:10, turned to this display), mid, two near views
#           (lower-left clip + handle foot, hood end + upper-right clip) and far; LOD1 / LOD2 at mid and far
#   wire    readable wireframe (Codex MAIN203 notes): target parts dark solid with light diffuse 1.2 px lines, everything else plain grey,
#           64 samples, no denoiser; near views, originals / LOD0, hood view also LOD2
#   normal  geometry normals as colour, near clip view, originals / LOD0
# --grey renders every new part with one neutral clay material (greybox review before textures exist). Not Unreal and not GPU pictures.
# Usage: blender --background --factory-startup <K01_CockpitEquipment_<B>.blend> --python shell_render.py -- <out dir> <P1|P2> [--quick] [--grey]
import bpy, sys, os, json, math, time
import numpy as np
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]; OUT, BATCH = argv[0], argv[1]; QUICK, GREY = "--quick" in argv, "--grey" in argv; os.makedirs(OUT, exist_ok=True)
SC = bpy.context.scene; T0 = time.time(); LOG = {"batch": BATCH, "quick": QUICK, "grey": GREY, "renders": [], "note": "Blender Cycles CPU review renders, not Unreal / GPU passes"}
bpy.context.preferences.addons["cycles"].preferences.compute_device_type = 'NONE'
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = max(2, (os.cpu_count() or 4) // 2)
SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.denoising_use_gpu = False; SC.cycles.max_bounces = 4
SC.view_settings.view_transform = 'AgX'; SC.view_settings.look = 'None'; SC.view_settings.exposure = 0.0; SC.view_settings.gamma = 1.0
SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGB'; SC.render.film_transparent = False
def B(ue): return Vector((ue[0] / 100.0, -ue[1] / 100.0, ue[2] / 100.0))
w = SC.world or bpy.data.worlds.new("World"); SC.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (0.030, 0.034, 0.040, 1); bg.inputs[1].default_value = 1.0
def area(name, ue, target_ue, size, power, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, 'AREA'); ld.shape = 'RECTANGLE'; ld.size, ld.size_y = size; ld.energy = power; ld.color = color
    o = bpy.data.objects.new(name, ld); SC.collection.objects.link(o); o.location = B(ue); o.rotation_euler = (B(target_ue) - o.location).to_track_quat('-Z', 'Y').to_euler()
area("L_ceiling", (790, 0, 235), (820, 0, 95), (1.6, 0.9), 70.0, (1.0, 0.97, 0.92))
area("L_pilot_fill", (690, 40, 150), (800, -40, 95), (0.8, 0.6), 22.0, (0.85, 0.92, 1.0))
area("L_screen_rim", (900, 0, 140), (790, 0, 100), (1.2, 0.3), 14.0, (0.7, 0.85, 1.0))
LOG["lights"] = "console-shell rig: ceiling area 70 W, pilot-side fill 22 W, screen-side rim 14 W, world 0.03; AgX, exposure 0 for every picture"
CON = json.load(open(os.path.join(os.path.dirname(bpy.data.filepath), "..", "data", "build-report.json"), encoding="utf-8")) if os.path.exists(os.path.join(os.path.dirname(bpy.data.filepath), "..", "data", "build-report.json")) else None
if CON is None: CON = json.load(open(os.path.join(os.path.dirname(bpy.data.filepath), "..", "..", "data", "build-report.json"), encoding="utf-8"))   # final/blend -> run/data
S, A, U, N = (np.array(CON["frame"][k]) for k in ("origin", "a", "u", "n")); H = CON["halfSizes"]
def P(a, u, n): return tuple(S + a * A + u * U + n * N)
def cam(name, eye, target, hfov):
    cd = bpy.data.cameras.new(name); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(hfov); cd.clip_start = 0.01; cd.clip_end = 50
    o = bpy.data.objects.new(name, cd); SC.collection.objects.link(o); o.location = B(eye); o.rotation_euler = (B(target) - o.location).to_track_quat('-Z', 'Y').to_euler()
    LOG.setdefault("cameras", {})[name] = {"eyeUeCm": [round(float(x), 2) for x in eye], "targetUeCm": [round(float(x), 2) for x in target], "hfovDeg": hfov}; return o
EYE = (725.0, 0.0, 187.0); BA, BU = H["BA"], H["BU"]
lc, hc = P(-(BA + 0.5), -(BU - 7.5), 0), P(BA - 2.0, BU - 2.0, 0)   # lower-left clip + handle foot, upper-right clip + hood end
d_mid = 1.15 * H["HA"] / math.tan(math.radians(27.5))                # mid: whole shell in a 55 deg view
CAMS = {"seat_fwd": (cam("seat_fwd", EYE, (1000, 0, 187), 76.0), (1600, 900)), "seat_down_169": (cam("seat_down_169", EYE, (846, 0, 94), 76.0), (1600, 900)),
        "seat_down_1610": (cam("seat_down_1610", EYE, (846, 0, 94), 76.0), (1440, 900)), "seat_at_screen": (cam("seat_at_screen", EYE, tuple(S), 76.0), (1600, 900)),
        "mid": (cam("mid", P(-0.3 * H["HA"], 0.25 * H["HU"], d_mid), tuple(S), 55.0), (1280, 720)),
        "near_clip_handle": (cam("near_clip_handle", tuple(np.array(lc) + 50 * N + 10 * A), lc, 40.0), (1280, 720)),   # from the inboard side (P2 sits by the wall)
        "near_hood": (cam("near_hood", tuple(np.array(hc) + 45 * N - 15 * A), hc, 40.0), (1280, 720)),
        "far": (cam("far", (650.0, float(S[1]) * 0.5, 205.0), tuple(S), 60.0), (1280, 720))}
def objs(cname): c = bpy.data.collections.get(cname); return list(c.objects) if c else []
GROUPS = {k: objs(k) for k in ("SRC_Context", "SRC_%s_Original" % BATCH, "%s_LOD0" % BATCH, "%s_LOD1" % BATCH, "%s_LOD2" % BATCH, "%s_BakeHigh" % BATCH)}
for c in ("%s_LOD1" % BATCH, "%s_LOD2" % BATCH): bpy.data.collections[c].hide_render = False
def key(variant): return "SRC_%s_Original" % BATCH if variant == "before" else "%s_%s" % (BATCH, variant)
def state(variant):                                         # before = the 9 original parts; LODn = the new parts at that LOD; context always on
    show = {"SRC_Context", key(variant)}
    for g, ol in GROUPS.items():
        for o in ol: o.hide_render = g not in show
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
if GREY:                                                    # one neutral clay for the new parts only; the originals keep their manifest colours
    clay = bpy.data.materials.new("VIEW_clay"); clay.use_nodes = True; bs = clay.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (0.42, 0.43, 0.44, 1); bs.inputs["Roughness"].default_value = 0.6
    for g in ("%s_LOD0" % BATCH, "%s_LOD1" % BATCH, "%s_LOD2" % BATCH):
        for o in GROUPS[g]: o.data.materials[0] = clay
    ORIGMAT = {o.name: [s.material for s in o.material_slots] for ol in GROUPS.values() for o in ol}
def paint(mode, variant):                                   # wire: target dark solid + lines, context grey; otherwise back to the stored materials
    for g, ol in GROUPS.items():
        for o in ol:
            for i, s in enumerate(o.material_slots):
                s.material = (WIRE if g == key(variant) else GREYM) if mode == "wire" else ORIGMAT[o.name][i]
def render(name, camname, variant, mode="beauty"):
    state(variant); paint(mode, variant); vl = bpy.context.view_layer; vl.material_override = NORMAL if mode == "normal" else None
    for L in [o for o in SC.objects if o.type == 'LIGHT']: L.hide_render = mode == "normal"
    bg.inputs[1].default_value = 0.0 if mode == "normal" else 1.0
    c, res = CAMS[camname]; SC.camera = c
    SC.cycles.samples = (16 if QUICK else 96) if mode == "beauty" else (64 if mode == "wire" else 16); SC.cycles.use_denoising = mode == "beauty"; SC.cycles.filter_width = 1.0 if mode == "wire" else 1.5
    SC.render.resolution_x, SC.render.resolution_y = (res[0] // 2, res[1] // 2) if QUICK else res; SC.render.resolution_percentage = 100
    SC.render.filepath = os.path.join(OUT, name + ".png"); t = time.time(); bpy.ops.render.render(write_still=True); vl.material_override = None; paint("beauty", variant)
    LOG["renders"].append({"file": name + ".png", "camera": camname, "variant": variant, "mode": mode, "samples": SC.cycles.samples, "seconds": round(time.time() - t, 1)})
    print("RENDER", name, round(time.time() - t, 1), flush=True)
for camname in ("seat_down_169", "seat_down_1610", "seat_fwd", "seat_at_screen", "mid", "near_clip_handle", "near_hood", "far"):
    for v in ("before", "LOD0"): render("beauty_%s_%s" % (camname, v), camname, v)
for camname in ("mid", "far"):
    for v in ("LOD1", "LOD2"): render("beauty_%s_%s" % (camname, v), camname, v)
if not QUICK:
    for v in ("before", "LOD0"): render("wire_near_clip_handle_%s" % ("original" if v == "before" else v), "near_clip_handle", v, "wire")
    for v in ("before", "LOD0", "LOD2"): render("wire_near_hood_%s" % ("original" if v == "before" else v), "near_hood", v, "wire")
    for v in ("before", "LOD0"): render("normal_near_clip_handle_%s" % ("original" if v == "before" else v), "near_clip_handle", v, "normal")
LOG["seconds"] = round(time.time() - T0, 1); json.dump(LOG, open(os.path.join(OUT, "render-log.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("SHELL_RENDER_OK", BATCH, LOG["seconds"], flush=True)
