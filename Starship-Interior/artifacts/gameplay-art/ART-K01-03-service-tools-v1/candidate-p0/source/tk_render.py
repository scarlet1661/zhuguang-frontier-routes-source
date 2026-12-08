# ART-K01-03 service tools candidate-p0 (Claude, MAIN595): same-camera / same-exposure CPU review pictures at the two contract cameras
# (rear, board; 1280 x 720, horizontal FOV from the contract). ART-K01-02 sp_render.py with the MAIN595 contract and tk_config: the
# DETAIL-03 workbay rig plus its rear-wall key and fill, AgX, exposure 0, 96 samples, CPU denoiser.
# Variants (the two groups are judged separately, so each "after" changes one group only):
#   before        all originals            main    new tools LOD0 + original handwheel        backup   original tools + handwheel preview
#   mainLOD1 / mainLOD2                    the lower LODs in place (review only)
# For every camera a first-hit id map (one ray per pixel in a box around the parts, geometry only) is written per variant:
# <camera>_<variant>_ids.npz with the object-name table, so the metrics count the pixels each group really shows.
# The textured .blend is opened read-only (never saved). Blender Cycles CPU, background: not Unreal and not GPU pictures.
# Usage: run_bl.ps1 -Blend <K0103_ServiceTools.blend> -Script tk_render.py -ScriptArgs "<Starship-Unreal-Lab dir>|<out dir>|<variant,...>[|<cameras to render>[|<cameras with id map only>]]"
import bpy, sys, os, json, math, time
import numpy as np
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]; LAB, OUT = argv[:2]; WANT = argv[2].split(",") if len(argv) > 2 else ["before", "main", "backup"]; ONLY = argv[3].split(",") if len(argv) > 3 else []; IDONLY = argv[4].split(",") if len(argv) > 4 else []; os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import tk_config as C
CON = json.load(open(os.path.join(LAB, "Docs", "ArtContracts", C.CONTRACT), encoding="utf-8"))
SC = bpy.context.scene; T0 = time.time(); LOG = {"renders": [], "note": "Blender Cycles CPU review renders, not Unreal / GPU pictures"}
bpy.context.preferences.addons["cycles"].preferences.compute_device_type = 'NONE'
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4
SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.denoising_use_gpu = False; SC.cycles.max_bounces = 4; SC.cycles.samples = 96; SC.cycles.use_denoising = True; SC.cycles.seed = 0
SC.view_settings.view_transform = 'AgX'; SC.view_settings.look = 'None'; SC.view_settings.exposure = 0.0; SC.view_settings.gamma = 1.0
SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGB'; RES = (1280, 720)
def B(ue): return Vector((ue[0] / 100.0, -ue[1] / 100.0, ue[2] / 100.0))
w = SC.world or bpy.data.worlds.new("World"); SC.world = w; w.use_nodes = True; bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (0.030, 0.034, 0.040, 1)
for nm, ue, tg, sz, pw, col in C.WORKBAY_RIG:
    ld = bpy.data.lights.new(nm, 'AREA'); ld.shape = 'RECTANGLE'; ld.size, ld.size_y = sz; ld.energy = pw; ld.color = col
    o = bpy.data.objects.new(nm, ld); SC.collection.objects.link(o); o.location = B(ue); o.rotation_euler = (B(tg) - o.location).to_track_quat('-Z', 'Y').to_euler()
LOG["lights"] = {"rig": C.WORKBAY_RIG, "note": "area lights (name, UE position, target, size m, W, colour), world 0.03; AgX, exposure 0 for every picture"}
CAMS = {}
for c in CON["cameras"]:
    cd = bpy.data.cameras.new(c["name"]); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(c["fov"]); cd.clip_start = 0.01; cd.clip_end = 60
    co = bpy.data.objects.new(c["name"], cd); SC.collection.objects.link(co); co.location = B(c["eyeCm"]); co.rotation_euler = (B(c["targetCm"]) - co.location).to_track_quat('-Z', 'Y').to_euler(); CAMS[c["name"]] = co
    LOG.setdefault("cameras", {})[c["name"]] = {"eyeUeCm": c["eyeCm"], "targetUeCm": c["targetCm"], "hfovDeg": c["fov"], "resolution": RES}
def objs(c): cc = bpy.data.collections.get(c); return list(cc.objects) if cc else []
NAMES = ["SRC_Context", "SRC_Labels"] +["SRC_%s_Original" % g for g in C.TAGS.values()] + ["%s_LOD%d" % (g, l) for g in C.TAGS.values() for l in range(3)]; GR = {k: objs(k) for k in NAMES}
for k in NAMES:
    if bpy.data.collections.get(k): bpy.data.collections[k].hide_render = False; bpy.data.collections[k].hide_viewport = False
def shown(v):
    s = {"SRC_Context", "SRC_Labels"}; m = "LOD0"; g = v
    for l in ("LOD1", "LOD2"):
        if v.endswith(l): m = l; g = v[:-4]
    s.add("MAIN_%s" % m if g == "main" else "SRC_MAIN_Original"); s.add("BACKUP_%s" % m if g == "backup" else "SRC_BACKUP_Original"); return s
lo = np.min([p["boundsMin"] for p in CON["parts"]], 0) - 3; hi = np.max([p["boundsMax"] for p in CON["parts"]], 0) + 3
CORNERS = [B((x, y, z)) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
def idmap(camname, tag):                                    # first hit per pixel inside the screen box of the contract parts (viewport visibility = this variant)
    cam = CAMS[camname]; SC.camera = cam; bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); W, H = RES
    fr = [cam.matrix_world @ v for v in cam.data.view_frame(scene=SC)]; tr, br, bl, tl = fr; eye = cam.matrix_world.translation; mi = cam.matrix_world.inverted(); xs, ys = [], []
    for p in CORNERS:
        q = mi @ p; f = cam.data.view_frame(scene=SC); s = -f[0].z / -q.z; xs.append((q.x * s - f[2].x) / (f[0].x - f[2].x) * W); ys.append((f[0].y - q.y * s) / (f[0].y - f[1].y) * H)
    x0, x1 = max(0, int(min(xs))), min(W, int(max(xs)) + 1); y0, y1 = max(0, int(min(ys))), min(H, int(max(ys)) + 1)
    if any((mi @ p).z > -0.05 for p in CORNERS): x0, y0, x1, y1 = 0, 0, W, H   # a corner of the parts' box lies behind the camera: its projection is meaningless, take the whole frame
    ids = np.full((y1 - y0, x1 - x0), -1, np.int32); table = {}
    for y in range(y0, y1):
        ty = (y + 0.5) / H; L = tl.lerp(bl, ty); Rr = tr.lerp(br, ty)
        for x in range(x0, x1):
            d = (L.lerp(Rr, (x + 0.5) / W) - eye).normalized(); hit, _, _, _, ob, _ = SC.ray_cast(dg, eye, d)
            if hit: ids[y - y0, x - x0] = table.setdefault(ob.name, len(table))
    np.savez_compressed(os.path.join(OUT, "%s_%s_ids.npz" % (camname, tag)), ids=ids, box=np.array([x0, y0, x1, y1])); json.dump({v: k for k, v in table.items()}, open(os.path.join(OUT, "%s_%s_ids-names.json" % (camname, tag)), "w"))
for v in WANT:
    show = shown(v)
    for g, ol in GR.items():
        for o in ol: o.hide_render = g not in show; o.hide_viewport = g not in show
    for camname, cam in CAMS.items():
        if camname in IDONLY: t = time.time(); idmap(camname, v); LOG["renders"].append({"file": None, "camera": camname, "variant": v, "shown": sorted(show), "idMapSeconds": round(time.time() - t, 1)}); continue
        if ONLY and camname not in ONLY: continue
        SC.camera = cam; SC.render.resolution_x, SC.render.resolution_y = RES; SC.render.resolution_percentage = 100; name = "TK_%s_%s_720" % (camname, v)
        SC.render.filepath = os.path.join(OUT, name + ".png"); t = time.time(); bpy.ops.render.render(write_still=True); dt = round(time.time() - t, 1); t = time.time(); idmap(camname, v)
        LOG["renders"].append({"file": name + ".png", "camera": camname, "variant": v, "shown": sorted(show), "samples": SC.cycles.samples, "seconds": dt, "idMapSeconds": round(time.time() - t, 1)}); print("RENDER", name, dt, flush=True)
LOG["seconds"] = round(time.time() - T0, 1); json.dump(LOG, open(os.path.join(OUT, "render-log-%s.json" % "-".join(WANT)), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("TK_RENDER_OK", LOG["seconds"], flush=True)
