# ART-FUT-DETAIL-02 cockpit equipment v1, batch P1 (Claude): same-camera / same-exposure CPU renders, original 9 parts vs the new P1 at
# LOD0 (and LOD1 / LOD2 at mid / far), plus wireframe and normal views up close. Cycles on CPU, background; the textured .blend is opened
# read-only (never saved). These are Blender CPU pictures for shape and material tiers, not Unreal or GPU passes: the context keeps the
# manifest colour / metal / roughness without detail textures, the screen faces show their manifest material, the runtime text planes
# (instrument0/1) do not exist here. Lights / world / AgX are the console-shell rig of DETAIL-01 (render_shell.py), unchanged.
# Cameras follow the contract: seated eye (725, 0, 187), horizontal FOV 76 deg, forward and the review tilt to (846, 0, 94) at 16:9 and
# 16:10, left / right; then mid, two near views (lower-left clip + handle foot, hood + upper clip) and a far view from behind the seat.
# Usage: blender --background --factory-startup <K01_CockpitEquipment_P1.blend> --python p1_render.py -- <out dir> [--quick]
import bpy, sys, os, json, math, time
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]; OUT = argv[0]; QUICK = "--quick" in argv; os.makedirs(OUT, exist_ok=True)
SC = bpy.context.scene; T0 = time.time(); LOG = {"quick": QUICK, "renders": [], "note": "Blender Cycles CPU review renders, not Unreal / GPU passes"}
bpy.context.preferences.addons["cycles"].preferences.compute_device_type = 'NONE'
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = max(2, (os.cpu_count() or 4) // 2)
SC.cycles.use_denoising = True; SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.denoising_use_gpu = False; SC.cycles.max_bounces = 4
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
def cam(name, eye, target, hfov):
    cd = bpy.data.cameras.new(name); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(hfov); cd.clip_start = 0.01; cd.clip_end = 50
    o = bpy.data.objects.new(name, cd); SC.collection.objects.link(o); o.location = B(eye); o.rotation_euler = (B(target) - o.location).to_track_quat('-Z', 'Y').to_euler()
    LOG.setdefault("cameras", {})[name] = {"eyeUeCm": eye, "targetUeCm": target, "hfovDeg": hfov}; return o
EYE = (725, 0, 187)
CAMS = {"seat_fwd": (cam("seat_fwd", EYE, (1000, 0, 187), 76.0), (1600, 900)), "seat_down_169": (cam("seat_down_169", EYE, (846, 0, 94), 76.0), (1600, 900)),
        "seat_down_1610": (cam("seat_down_1610", EYE, (846, 0, 94), 76.0), (1440, 900)), "seat_left": (cam("seat_left", EYE, (850, -75, 125), 76.0), (1600, 900)),
        "seat_right": (cam("seat_right", EYE, (850, 75, 125), 76.0), (1600, 900)), "mid": (cam("mid", (720, -70, 165), (851, 0, 130), 55.0), (1280, 720)),
        # near views: 50 cm in front of the screen plane (screen-frame offsets), aimed at the lower-left clip + handle foot and at the hood end + upper-right clip
        "near_clip_handle": (cam("near_clip_handle", (793.6, -76, 124.5), (840.6, -68, 107.4), 40.0), (1280, 720)),
        "near_hood": (cam("near_hood", (818.1, 51, 177.3), (860.4, 66, 161.9), 40.0), (1280, 720)), "far": (cam("far", (650, 0, 205), (850, 0, 120), 60.0), (1280, 720))}
def objs(cname): c = bpy.data.collections.get(cname); return list(c.objects) if c else []
GROUPS = {k: objs(k) for k in ("SRC_Context", "SRC_P1_Original", "P1_LOD0", "P1_LOD1", "P1_LOD2", "P1_BakeHigh")}
for c in ("P1_LOD1", "P1_LOD2"): bpy.data.collections[c].hide_render = False
def state(variant):                                         # before = the 9 original parts; LODn = the new P1 at that LOD; context always on
    show = {"SRC_Context"} | ({"SRC_P1_Original"} if variant == "before" else {"P1_" + variant})
    for g, ol in GROUPS.items():
        for o in ol: o.hide_render = g not in show
def mat_wire():
    m = bpy.data.materials.new("VIEW_wire"); m.use_nodes = True; nt = m.node_tree; [nt.nodes.remove(n) for n in list(nt.nodes)]
    out = nt.nodes.new("ShaderNodeOutputMaterial"); wf = nt.nodes.new("ShaderNodeWireframe"); wf.use_pixel_size = True; wf.inputs[0].default_value = 1.0
    d = nt.nodes.new("ShaderNodeBsdfDiffuse"); d.inputs[0].default_value = (0.32, 0.34, 0.36, 1); e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (1.0, 0.55, 0.1, 1); e.inputs[1].default_value = 3.0
    mx = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(wf.outputs[0], mx.inputs[0]); nt.links.new(d.outputs[0], mx.inputs[1]); nt.links.new(e.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], out.inputs[0]); return m
def mat_normal():
    m = bpy.data.materials.new("VIEW_normal"); m.use_nodes = True; nt = m.node_tree; [nt.nodes.remove(n) for n in list(nt.nodes)]
    out = nt.nodes.new("ShaderNodeOutputMaterial"); g = nt.nodes.new("ShaderNodeNewGeometry"); vm = nt.nodes.new("ShaderNodeVectorMath"); vm.operation = 'MULTIPLY_ADD'
    nt.links.new(g.outputs["Normal"], vm.inputs[0]); vm.inputs[1].default_value = (0.5, 0.5, 0.5); vm.inputs[2].default_value = (0.5, 0.5, 0.5)
    e = nt.nodes.new("ShaderNodeEmission"); nt.links.new(vm.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], out.inputs["Surface"]); return m
VIEW = {"wire": mat_wire(), "normal": mat_normal()}
def render(name, camname, variant, mode="beauty"):
    state(variant); vl = bpy.context.view_layer; vl.material_override = VIEW.get(mode)
    for L in [o for o in SC.objects if o.type == 'LIGHT']: L.hide_render = mode == "normal"
    bg.inputs[1].default_value = 0.0 if mode == "normal" else 1.0
    c, res = CAMS[camname]; SC.camera = c; SC.cycles.samples = (16 if QUICK else 96) if mode == "beauty" else (4 if QUICK else 16); SC.cycles.use_denoising = mode == "beauty"
    SC.render.resolution_x, SC.render.resolution_y = (res[0] // 2, res[1] // 2) if QUICK else res; SC.render.resolution_percentage = 100
    SC.render.filepath = os.path.join(OUT, name + ".png"); t = time.time(); bpy.ops.render.render(write_still=True); vl.material_override = None
    LOG["renders"].append({"file": name + ".png", "camera": camname, "variant": variant, "mode": mode, "samples": SC.cycles.samples, "seconds": round(time.time() - t, 1)})
    print("RENDER", name, round(time.time() - t, 1), flush=True)
for camname in ("seat_down_169", "seat_down_1610", "seat_fwd", "seat_left", "seat_right", "mid", "near_clip_handle", "near_hood", "far"):
    for v in ("before", "LOD0"): render("beauty_%s_%s" % (camname, v), camname, v)
for camname in ("mid", "far"):
    for v in ("LOD1", "LOD2"): render("beauty_%s_%s" % (camname, v), camname, v)
for camname in ("near_clip_handle", "near_hood"):
    for v in ("before", "LOD0"): render("wire_%s_%s" % (camname, v), camname, v, "wire")
for v in ("before", "LOD0"): render("normal_near_clip_handle_%s" % v, "near_clip_handle", v, "normal")
LOG["seconds"] = round(time.time() - T0, 1); json.dump(LOG, open(os.path.join(OUT, "render-log.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("P1_RENDER_OK", LOG["seconds"], flush=True)
