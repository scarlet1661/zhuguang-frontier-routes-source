# ART-K01-01 candidate-hood-surface-p6 (Claude, MAIN588 hood surface): the MAIN587 n5_scene.py with the view file renamed (h6_views.json) and its log tags; nothing else changed.
# ART-K01-01 candidate-nose-surface-p5 (Claude, MAIN587 nose surface): whole-ship CPU comparison scene (Cycles, CPU only - a design comparison, not Unreal / GPU
# evidence). Derived from the frozen MAIN577 p3_scene.py (all 1496 manifest parts at their manifest origins, per-corner normals, UV0 / UV1, per-polygon slots,
# M_Industrial rebuild for source slots, installedBase swaps). MAIN587 changes:
#   - camera = the MAIN584 ordinary approach pose in the ship frame (h6_views.json front587: eye / forward / up / FOV verbatim), sun = the site sun in the ship frame;
#   - a candidate part outside the installed base may carry slots appended after its manifest slots (here mat_k01nose): the manifest slots must stay first, in order;
#   - optional 'ids' pass: per-pixel first-hit ray casts (geometry only, no image render) inside a pixel box -> object and polygon seen in each pixel
#     (<tag>_ids.npz), used for the visible-pixel counts and the region metrics;
#   - Cycles on a fixed 4 threads.
# Modes: before - installed state (candidate ignored); after - the candidate's parts swapped in.
# Usage: run_bl.ps1 -Script h6_scene.py -ScriptArgs "<游戏 root>|<source dir>|<out dir>|<mode>|<cand dir|->|<WxH>|<samples>|<view>|<tag>[|ids:x0,y0,x1,y1][|norender]"
import bpy, sys, os, json, math, time
import numpy as np
from mathutils import Vector, Matrix
argv = sys.argv[sys.argv.index("--") + 1:]; G, SRC, OUT, MODE, CAND, RES, SAMPLES, VK, TAG = argv[:9]; OPT = argv[9:]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx, k1_mat
T0 = time.time(); os.makedirs(OUT, exist_ok=True)
SD = os.path.join(G, "Starship-Unreal-Lab", "SourceData"); MAN = json.load(open(os.path.join(SD, "import-manifest.json"), encoding="utf-8"))
VIEW = json.load(open(os.path.join(SRC, "h6_views.json"), encoding="utf-8")); MATS = {m["id"]: m for m in MAN["materials"]}; BASE = VIEW["installedBase"]
CJ = json.load(open(os.path.join(CAND, "data", "candidate.json"), encoding="utf-8")) if CAND != "-" else None
SWAP = set(CJ["parts"]) if (CJ and MODE == "after") else set(); EXTRA = SWAP - set(BASE["parts"])
SC = bpy.context.scene; bpy.context.preferences.addons["cycles"].preferences.compute_device_type = 'NONE'
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.use_denoising = True; SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.denoising_use_gpu = False
SC.cycles.max_bounces = 6; SC.cycles.transparent_max_bounces = 8
cv = VIEW["colour"]; SC.view_settings.view_transform = cv["viewTransform"]; SC.view_settings.look = cv["look"]; SC.view_settings.exposure = cv["exposure"]; SC.view_settings.gamma = cv["gamma"]
w, h = (int(v) for v in RES.split("x")); SC.render.resolution_x, SC.render.resolution_y, SC.render.resolution_percentage = w, h, 100; SC.cycles.samples = int(SAMPLES); SC.render.threads_mode = 'FIXED'; SC.render.threads = 4
SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_depth = '8'; SC.render.image_settings.color_mode = 'RGB'
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
DET = bpy.data.images.load(os.path.join(SD, "Textures", "tex_011.png")); DET.colorspace_settings.name = 'Non-Color'
MC = {}
def mat_for(mid):
    if mid not in MC: MC[mid] = k1_mat.from_manifest(mid, MATS[mid], DET)
    return MC[mid]
def B(ue): return Vector((ue[0] / 100.0, -ue[1] / 100.0, ue[2] / 100.0))
def build(name, mm, origin, mats):
    me = bpy.data.meshes.new(name); V = mm["V"]
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(len(mm["corners"])); me.loops.foreach_set("vertex_index", mm["corners"].astype(np.int32))
    me.polygons.add(len(mm["starts"])); me.polygons.foreach_set("loop_start", mm["starts"].astype(np.int32))
    me.update(calc_edges=True)
    for nm, key in (("UV0", "UVMap"), ("UV1", "SourceProjection")):
        if key in mm["UV"]: L = me.uv_layers.new(name=nm); L.data.foreach_set("uv", mm["UV"][key].astype(np.float32).ravel())
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set("material_index", mm["mat"].astype(np.int32))
    if mm["N"] is not None and len(mm["N"]) == len(me.loops): me.normals_split_custom_set(mm["N"].astype(np.float32).reshape(-1, 3).tolist())
    npoly = len(me.polygons); me.validate(verbose=False); assert len(me.polygons) == npoly, (name, 'validate removed polygons')
    o = bpy.data.objects.new(name, me); SC.collection.objects.link(o); o.location = B(origin); return o
PARTS = {p["id"]: p for p in MAN["parts"]}
OBJ, stats = {}, {"parts": 0, "triangles": 0, "batches": 0, "installedBase": sorted(BASE["parts"])}
byfbx = {}
for p in MAN["parts"]:
    if p.get("fbx") and p.get("slots") and p["id"] not in BASE["parts"] and p["id"] not in EXTRA: byfbx.setdefault(p["fbx"], []).append(p)
for fb, plist in sorted(byfbx.items()):
    models = k1_fbx.batch_models(os.path.join(SD, "FBX", fb), wanted={p["id"] for p in plist}); stats["batches"] += 1
    for p in plist:
        mm = models.get(p["id"])
        if mm is None: continue
        assert mm["slots"] == p["slots"], (p["id"], mm["slots"], p["slots"])
        OBJ[p["id"]] = build(p["id"], mm, p["origin"], [mat_for(s) for s in p["slots"]]); stats["parts"] += 1; stats["triangles"] += int((mm["sizes"] - 2).sum())
def textured(key, spec, root):
    imgs = {k: bpy.data.images.load(os.path.normpath(os.path.join(root, spec[k].replace("/", os.sep)))) for k in ("bc", "orm")}; return k1_mat.candidate("CAND_" + key, imgs)
BM = {k: textured(k, v, G) for k, v in BASE["materials"].items()}
PM = {k: textured(k, v, CAND) for k, v in CJ["materials"].items()} if SWAP else {}
def resolve(slot, key): return mat_for(slot) if key == "SRC" else BM[key] if key in BM else PM[key]
for pid, r in sorted(BASE["parts"].items()):                                               # the installed candidates (never swapped by this task)
    assert pid not in SWAP; path = os.path.join(G, r["fbx"].replace("/", os.sep))
    mm = k1_fbx.batch_models(path, wanted={pid})[pid]; assert mm["slots"] == list(r["slotMaterials"]), (pid, mm["slots"], list(r["slotMaterials"]))
    OBJ[pid] = build(pid, mm, PARTS[pid]["origin"], [resolve(s, r["slotMaterials"][s]) for s in mm["slots"]])
    stats["parts"] += 1; stats["triangles"] += int((mm["sizes"] - 2).sum())
for pid in sorted(EXTRA):                                                                  # this candidate's parts: manifest slots first (unchanged order), appended private slot(s) after
    r = CJ["parts"][pid]; mm = k1_fbx.batch_models(os.path.join(CAND, r["fbx"]), wanted={pid})[pid]; n0 = len(PARTS[pid]["slots"])
    assert mm["slots"] == list(r["slotMaterials"]) and mm["slots"][:n0] == PARTS[pid]["slots"] and all(r["slotMaterials"][s] == "SRC" for s in mm["slots"][:n0]) and all(r["slotMaterials"][s] in PM for s in mm["slots"][n0:]), (pid, mm["slots"])
    OBJ[pid] = build(pid, mm, PARTS[pid]["origin"], [resolve(s, r["slotMaterials"][s]) for s in mm["slots"]]); stats["parts"] += 1; stats["triangles"] += int((mm["sizes"] - 2).sum())
stats["candidateParts"] = sorted(EXTRA)
stats["buildSeconds"] = round(time.time() - T0, 1); print("H6_SCENE built", json.dumps(stats), flush=True)
# ---------------------------------------------------------------- lights, world, camera (fixed)
L = VIEW["lights"]; w0 = SC.world or bpy.data.worlds.new("World"); SC.world = w0; w0.use_nodes = True
bg = next(n for n in w0.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = tuple(L["world"]) + (1,); bg.inputs[1].default_value = 1.0
for key in ("sun", "fill"):
    s = L[key]; ld = bpy.data.lights.new(key, 'SUN'); ld.energy = s["strength"]; ld.angle = math.radians(s["angleDeg"]); ld.color = s["color"]
    o = bpy.data.objects.new(key, ld); SC.collection.objects.link(o); d = B([v * 100 for v in s["from"]]).normalized(); o.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
v = VIEW["views"][VK]; cd = bpy.data.cameras.new(VK); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(v["fovH"]); cd.clip_start = 0.05; cd.clip_end = 400
c = bpy.data.objects.new(VK, cd); SC.collection.objects.link(c); c.location = B(v["eye"]); fb = Vector((v["forward"][0], -v["forward"][1], v["forward"][2])); ub = Vector((v["up"][0], -v["up"][1], v["up"][2]))
c.rotation_mode = 'QUATERNION'; c.rotation_quaternion = Matrix((fb.cross(ub), ub, -fb)).transposed().to_quaternion(); SC.camera = c
log = {"mode": MODE, "tag": TAG, "view": VK, "res": [w, h], "samples": SC.cycles.samples, "threads": 4, "stats": stats, "swapped": sorted(SWAP), "frames": []}
if "norender" not in OPT:
    t = time.time(); SC.render.filepath = os.path.join(OUT, "%s_%s.png" % (TAG, VK)); bpy.ops.render.render(write_still=True)
    log["frames"].append({"view": VK, "file": "%s_%s.png" % (TAG, VK), "seconds": round(time.time() - t, 1)}); print("H6_SCENE frame", VK, round(time.time() - t, 1), flush=True)
ids = [o_ for o_ in OPT if o_.startswith("ids:")]
if ids:                                                                                    # first-hit ray cast per pixel of the box: which part / polygon is seen
    x0, y0, x1, y1 = (int(q) for q in ids[0][4:].split(",")); bpy.context.view_layer.update(); deps = bpy.context.evaluated_depsgraph_get()
    eye = B(v["eye"]); rb = fb.cross(ub); FOC = (w / 2) / math.tan(math.radians(v["fovH"] / 2)); names = ["nothing"]; nidx = {"nothing": 0}
    PA = np.zeros((y1 - y0, x1 - x0), np.int32); FA = np.full((y1 - y0, x1 - x0), -1, np.int32)
    for y in range(y0, y1):
        for x in range(x0, x1):
            d = (fb * FOC + rb * (x + 0.5 - w / 2) + ub * (h / 2 - (y + 0.5))).normalized(); hit, loc, nr, idx, hob, mtx = SC.ray_cast(deps, eye, d)
            if hit:
                if hob.name not in nidx: nidx[hob.name] = len(names); names.append(hob.name)
                PA[y - y0, x - x0] = nidx[hob.name]; FA[y - y0, x - x0] = idx
    np.savez_compressed(os.path.join(OUT, "%s_ids.npz" % TAG), part=PA, face=FA, box=np.array([x0, y0, x1, y1])); json.dump(names, open(os.path.join(OUT, "%s_ids-names.json" % TAG), "w"))
    log["ids"] = {"box": [x0, y0, x1, y1], "objects": len(names) - 1}; print("H6_SCENE ids", len(names) - 1, flush=True)
log["totalSeconds"] = round(time.time() - T0, 1)
json.dump(log, open(os.path.join(OUT, "%s-log.json" % TAG), "w"), indent=1)
print("H6_SCENE_OK", json.dumps(log["frames"]), flush=True)
