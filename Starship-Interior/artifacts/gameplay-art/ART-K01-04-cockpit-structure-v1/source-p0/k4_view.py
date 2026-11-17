# ART-K01-04 (Claude, MAIN604): same-camera, same-light grey comparison scene. Blender background, Cycles on CPU only.
# Every opaque part gets ONE uniform grey material (back faces see-through like the one-sided game materials), so only shape and depth can
# differ between "before" and "after". Cameras are the MAIN603 ordinary views: eye (725, 0, 187), left target (810, -128, 112), centre target
# (846, 0, 94), horizontal FOV 76, 1280 x 720. These are CPU pictures for judging form, not Unreal or GPU results.
# Usage: blender --background --factory-startup --python k4_view.py -- <ctx npz> <variant json> <out dir>
#   variant json: {"tag": "before", "hide": [part ids], "add": [npz ...], "views": ["left"], "idmap": true, "samples": 64}
import bpy, sys, os, json, math, time
import numpy as np
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]; CTX, VAR, OUT = argv[:3]; SPEC = json.load(open(VAR, encoding="utf-8")); os.makedirs(OUT, exist_ok=True); TAG = SPEC["tag"]
SC = bpy.context.scene; T0 = time.time()
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.context.preferences.addons["cycles"].preferences.compute_device_type = 'NONE'
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4
SC.cycles.samples = int(SPEC.get("samples", 64)); SC.cycles.use_denoising = True; SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.denoising_use_gpu = False; SC.cycles.max_bounces = 4; SC.cycles.transparent_max_bounces = 16
SC.view_settings.view_transform = 'Standard'; SC.view_settings.look = 'None'; SC.view_settings.exposure = 0.0; SC.view_settings.gamma = 1.0
SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGB'; SC.render.film_transparent = False; SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.render.resolution_percentage = 100
def B(ue): return Vector((ue[0] / 100.0, -ue[1] / 100.0, ue[2] / 100.0))
w = SC.world or bpy.data.worlds.new("World"); SC.world = w; w.use_nodes = True
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (0.05, 0.055, 0.06, 1); bg.inputs[1].default_value = 1.0
def grey(name, two_sided):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; [nt.nodes.remove(n) for n in list(nt.nodes)]
    out = nt.nodes.new("ShaderNodeOutputMaterial"); d = nt.nodes.new("ShaderNodeBsdfPrincipled"); d.inputs["Base Color"].default_value = (0.42, 0.42, 0.42, 1); d.inputs["Roughness"].default_value = 0.62; d.inputs["Metallic"].default_value = 0.0
    if two_sided: nt.links.new(d.outputs[0], out.inputs[0]); return m
    g = nt.nodes.new("ShaderNodeNewGeometry"); t = nt.nodes.new("ShaderNodeBsdfTransparent"); mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(g.outputs["Backfacing"], mix.inputs[0]); nt.links.new(d.outputs[0], mix.inputs[1]); nt.links.new(t.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], out.inputs[0]); return m
M1 = grey("GREY_one_sided", False); M2 = grey("GREY_two_sided", True)
OBJ = {}
def add_npz(path, hide=()):
    z = np.load(path, allow_pickle=False); meta = json.loads(str(z["meta"]))
    for k, mt in enumerate(meta):
        if mt["id"] in hide: continue
        V = z["v%d" % k]; T = z["t%d" % k]; me = bpy.data.meshes.new("%s_%s" % (mt["id"], mt["name"])); me.from_pydata([tuple(v) for v in V], [], [tuple(int(i) for i in t) for t in T]); me.update()
        if ("n%d" % k) in z.files:
            N = z["n%d" % k].reshape(-1, 3); me.normals_split_custom_set([tuple(float(c) for c in n) for n in N])
        me.materials.append(M2 if mt.get("twoSided") else M1); o = bpy.data.objects.new(me.name, me); SC.collection.objects.link(o); o["part"] = mt["id"]; o["two"] = bool(mt.get("twoSided")); OBJ.setdefault(mt["id"], []).append(o)
add_npz(CTX, hide=set(SPEC.get("hide", [])))
for p in SPEC.get("add", []): add_npz(p)
def area(name, ue, target_ue, size, power, color=(1, 1, 1)):
    ld = bpy.data.lights.new(name, 'AREA'); ld.shape = 'RECTANGLE'; ld.size, ld.size_y = size; ld.energy = power; ld.color = color
    o = bpy.data.objects.new(name, ld); SC.collection.objects.link(o); o.location = B(ue); o.rotation_euler = (B(target_ue) - o.location).to_track_quat('-Z', 'Y').to_euler()
def spot(name, ue, target_ue, power, angle_deg, radius):
    ld = bpy.data.lights.new(name, 'SPOT'); ld.energy = power; ld.spot_size = math.radians(angle_deg); ld.spot_blend = 0.3; ld.shadow_soft_size = radius
    o = bpy.data.objects.new(name, ld); SC.collection.objects.link(o); o.location = B(ue); o.rotation_euler = (B(target_ue) - o.location).to_track_quat('-Z', 'Y').to_euler()
# one fixed rig for every picture: cabin ceiling, a fill from the pilot side, and a high station lamp through the canopy (direction of the
# MAIN205 high-bay lamp) that gives the walls a raking key like the ordinary client
LP = dict({"ceiling": 9.0, "fill": 4.0, "sun": 1.6}, **SPEC.get("lights", {}))
area("L_ceiling", (760, -40, 240), (790, -150, 120), (1.6, 0.9), LP["ceiling"], (1.0, 0.97, 0.92))
area("L_pilot_fill", (690, 60, 170), (790, -180, 120), (0.9, 0.7), LP["fill"], (0.85, 0.92, 1.0))
sd = bpy.data.lights.new("L_station", 'SUN'); sd.energy = LP["sun"]; sd.angle = math.radians(1.0); so = bpy.data.objects.new("L_station", sd); SC.collection.objects.link(so)
so.rotation_euler = Vector((-0.4097, -0.2897, -0.8650)).to_track_quat('-Z', 'Y').to_euler()   # direction of the MAIN205 high-bay lamp (UE forward -0.41, 0.29, -0.865)
def cam(name, eye, target, hfov):
    cd = bpy.data.cameras.new(name); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(hfov); cd.clip_start = 0.02; cd.clip_end = 80
    o = bpy.data.objects.new(name, cd); SC.collection.objects.link(o); o.location = B(eye); o.rotation_euler = (B(target) - o.location).to_track_quat('-Z', 'Y').to_euler(); return o
EYE = (725, 0, 187); CAMS = {"left": cam("left", EYE, (810, -128, 112), 76.0), "centre": cam("centre", EYE, (846, 0, 94), 76.0)}
bpy.context.view_layer.update(); LOG = {"tag": TAG, "objects": len(bpy.data.objects), "renders": []}
for v in SPEC.get("views", ["left"]):
    SC.camera = CAMS[v]; SC.render.filepath = os.path.join(OUT, "%s_%s.png" % (TAG, v)); t = time.time(); bpy.ops.render.render(write_still=True); LOG["renders"].append({"view": v, "file": os.path.basename(SC.render.filepath), "seconds": round(time.time() - t, 1)}); print("RENDER", v, LOG["renders"][-1]["seconds"], flush=True)
if SPEC.get("idmap"):
    # first visible front face per pixel (back faces of one-sided parts are passed through): part id and triangle index
    W, H = SPEC.get("idsize", [640, 360]); dg = bpy.context.evaluated_depsgraph_get(); names = sorted(OBJ); idx = {n: i for i, n in enumerate(names)}
    for v in SPEC.get("idviews", ["left"]):
        c = CAMS[v]; mw = c.matrix_world; o = mw.translation; f = W / 2 / math.tan(math.radians(38.0)); part = np.full((H, W), -1, np.int32); face = np.full((H, W), -1, np.int32); dep = np.zeros((H, W), np.float32); t = time.time()
        for y in range(H):
            for x in range(W):
                d = (mw.to_3x3() @ Vector(((x + 0.5 - W / 2) / f, (H / 2 - y - 0.5) / f, -1.0))).normalized(); p = o.copy(); far = 0.0
                for _ in range(24):
                    hit, loc, nor, fi, ob, _m = SC.ray_cast(dg, p, d, distance=60.0)
                    if not hit: break
                    far += (loc - p).length
                    if nor.dot(d) > 0 and not ob.original.get("two"): p = loc + d * 1e-4; far += 1e-4; continue
                    part[y, x] = idx[ob.original["part"]]; face[y, x] = fi; dep[y, x] = far; break
        np.savez_compressed(os.path.join(OUT, "%s_%s_id.npz" % (TAG, v)), part=part, face=face, depth=dep, names=np.array(json.dumps(names))); print("IDMAP", v, round(time.time() - t, 1), flush=True)
LOG["seconds"] = round(time.time() - T0, 1); json.dump(LOG, open(os.path.join(OUT, "%s_log.json" % TAG), "w"), indent=1); print("DONE", LOG["seconds"])
