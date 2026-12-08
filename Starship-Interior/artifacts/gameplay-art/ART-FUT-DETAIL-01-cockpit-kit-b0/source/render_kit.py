# ART-FUT-DETAIL-01 cockpit kit b0 (Claude): same-camera / same-exposure CPU renders of the switch panel sample, before / after, near / mid / far,
# plus LOD1 / LOD2 at mid and far, wireframe and normal views up close. Cycles on CPU, background, the .blend is opened read-only (never saved).
# Lights / world / AgX are the console-shell rig (render_shell.py). Context materials are the manifest's Industrial Finish colour / metal /
# roughness without the detail textures, so the pictures compare shape and material tiers, not the final Unreal look.
# Usage: blender --background --factory-startup <K01_CockpitKit_b0_SwitchPanel.blend> --python render_kit.py -- <out dir> [--quick]
import bpy, sys, os, json, math, time
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]; OUT = argv[0]; QUICK = "--quick" in argv; os.makedirs(OUT, exist_ok=True)
SC = bpy.context.scene; T0 = time.time(); LOG = {"quick": QUICK, "renders": []}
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
LOG["lights"] = "console-shell rig: ceiling area 70 W, pilot-side fill 22 W, screen-side rim 14 W, world 0.03; AgX, exposure 0"
def cam(name, eye, target, hfov):
    cd = bpy.data.cameras.new(name); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(hfov); cd.clip_start = 0.01; cd.clip_end = 50
    o = bpy.data.objects.new(name, cd); SC.collection.objects.link(o); o.location = B(eye); o.rotation_euler = (B(target) - o.location).to_track_quat('-Z', 'Y').to_euler(); return o
CAMS = {"far": cam("CAM_far_seat", (725, 0, 187), (800, 0, 92), 76.0), "mid": cam("CAM_mid", (752, -28, 138), (803, 0, 101), 40.0),
        "near": cam("CAM_near", (780, -14, 116), (803, -2, 102), 34.0)}
LOG["cameras"] = {"far": "seat eye (725, 0, 187) -> (800, 0, 92), 76 deg", "mid": "(752, -28, 138) -> (803, 0, 101), 40 deg", "near": "(780, -14, 116) -> (803, -2, 102), 34 deg"}
def objs(cname): c = bpy.data.collections.get(cname); return list(c.objects) if c else []
GROUPS = {k: objs(k) for k in ("SRC_Context", "SRC_Replaced", "SRC_KeptMoving", "KIT_LOD0", "KIT_LOD1", "KIT_LOD2")}
for c in ("KIT_LOD1", "KIT_LOD2"): bpy.data.collections[c].hide_render = False
def state(variant):                                         # before = original parts; LODn = kit at that LOD; context and kept levers always on
    show = {"SRC_Context", "SRC_KeptMoving"} | ({"SRC_Replaced"} if variant == "before" else {"KIT_" + variant})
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
    lights = [o for o in SC.objects if o.type == 'LIGHT']
    for L in lights: L.hide_render = mode == "normal"
    bg.inputs[1].default_value = 0.0 if mode == "normal" else 1.0
    SC.camera = CAMS[camname]; SC.cycles.samples = (16 if QUICK else 128) if mode == "beauty" else (8 if QUICK else 16); SC.cycles.use_denoising = mode == "beauty"
    SC.render.resolution_x, SC.render.resolution_y = ((800, 450) if QUICK else ((1600, 900) if camname == "far" else (1280, 720))); SC.render.resolution_percentage = 100
    SC.render.filepath = os.path.join(OUT, name + ".png"); t = time.time(); bpy.ops.render.render(write_still=True); vl.material_override = None
    LOG["renders"].append({"file": name + ".png", "camera": camname, "variant": variant, "mode": mode, "seconds": round(time.time() - t, 1)}); print("RENDER", name, round(time.time() - t, 1), flush=True)
for camname in ("far", "mid"):
    for v in ("before", "LOD0", "LOD1", "LOD2"): render("beauty_%s_%s" % (camname, v), camname, v)
for v in ("before", "LOD0"): render("beauty_near_%s" % v, "near", v)
for v in ("before", "LOD0"): render("wire_near_%s" % v, "near", v, "wire"); render("normal_near_%s" % v, "near", v, "normal")
render("wire_mid_LOD0", "mid", "LOD0", "wire")
LOG["seconds"] = round(time.time() - T0, 1); json.dump(LOG, open(os.path.join(OUT, "render-log.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("RENDER_KIT_OK", LOG["seconds"], flush=True)
