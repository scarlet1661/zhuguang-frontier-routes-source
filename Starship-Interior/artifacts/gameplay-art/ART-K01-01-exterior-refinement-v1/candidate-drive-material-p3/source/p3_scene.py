# ART-K01-01 candidate-drive-material-p3 (Claude, MAIN577 drive material): h1_scene.py (= MAIN547 i547_scene.py) with ONE change - a candidate part that is not in
# k6_views installedBase (here the drive casings part_02511 / part_02512) is skipped in the batch load and built from the candidate FBX with its slot materials.
# ART-K01-01 candidate-identity-p0 (Claude, MAIN547): verbatim copy of the frozen MAIN416 scene source-starboard-hull/k6_scene.py except that Cycles
# runs on a fixed 2 threads (MAIN547 budget). "before" = mode after with the MAIN416 candidate dir (the installed page), "after" = mode after with
# the MAIN547 work candidate dir (same FBX, new BC). Original header follows.
# ART-K01-01 starboard fore hull (Claude, MAIN416): whole-ship CPU comparison scene (Cycles, CPU only - a design comparison, not Unreal / GPU evidence).
# Copied from the frozen starboard scene source-starboard/k4_scene.py (all 1496 manifest parts at their manifest origins, per-corner normals,
# UV0 / UV1, per-polygon slots, M_Industrial rebuild for source slots). MAIN416 changes:
#   - the MAIN416 installed state is the base of every mode: k6_views.json installedBase swaps in the three port and the two starboard candidates;
#   - the candidate part mixes materials per slot: 'SRC' = the shared source material, an installedBase key = that installed private material,
#     otherwise the candidate's own material (candidate.json materials {key: {bc, orm}}, paths relative to the candidate directory);
#   - cameras = the two engineering capture cameras (k6_views.json), lights / colour as the frozen starboard comparison.
# Modes: before - installed state; after - this candidate's Hull_Main swapped in; mask - the faces on the candidate's new slot in one flat
#        colour, everything else held out (pixel coverage of the changed faces).
# Usage: blender -b --factory-startup --python k6_scene.py -- <游戏 root> <source dir> <out dir> <mode> <cand dir|-> <WxH> <samples> <views,..> [tag]
import bpy, sys, os, json, math, time
import numpy as np
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]; G, SRC, OUT, MODE, CAND, RES, SAMPLES, VIEWS = argv[:8]; TAG = argv[8] if len(argv) > 8 else MODE
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx, k1_mat
T0 = time.time(); os.makedirs(OUT, exist_ok=True)
SD = os.path.join(G, "Starship-Unreal-Lab", "SourceData"); MAN = json.load(open(os.path.join(SD, "import-manifest.json"), encoding="utf-8"))
VIEW = json.load(open(os.path.join(SRC, "k6_views.json"), encoding="utf-8")); MATS = {m["id"]: m for m in MAN["materials"]}; BASE = VIEW["installedBase"]
CJ = json.load(open(os.path.join(CAND, "data", "candidate.json"), encoding="utf-8")) if CAND != "-" else None
SWAP = set(CJ["parts"]) if (CJ and MODE in ("after", "mask")) else set(); EXTRA = SWAP - set(BASE["parts"])
SC = bpy.context.scene; bpy.context.preferences.addons["cycles"].preferences.compute_device_type = 'NONE'
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.use_denoising = True; SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.denoising_use_gpu = False
SC.cycles.max_bounces = 6; SC.cycles.transparent_max_bounces = 8
cv = VIEW["colour"]; SC.view_settings.view_transform = cv["viewTransform"]; SC.view_settings.look = cv["look"]; SC.view_settings.exposure = cv["exposure"]; SC.view_settings.gamma = cv["gamma"]
w, h = (int(v) for v in RES.split("x")); SC.render.resolution_x, SC.render.resolution_y, SC.render.resolution_percentage = w, h, 100; SC.cycles.samples = int(SAMPLES); SC.render.threads_mode = 'FIXED'; SC.render.threads = 2   # MAIN547: 2 threads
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
    me.validate(verbose=False)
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
NEWSLOT = {}
for pid, r in sorted(BASE["parts"].items()):                                               # the installed candidates; this candidate's part replaces its base
    if pid in SWAP: r = CJ["parts"][pid]; path = os.path.join(CAND, r["fbx"]); NEWSLOT[pid] = [s for s, k in r["slotMaterials"].items() if k in PM and k not in BM]
    else: path = os.path.join(G, r["fbx"].replace("/", os.sep))
    mm = k1_fbx.batch_models(path, wanted={pid})[pid]; assert mm["slots"] == list(r["slotMaterials"]), (pid, mm["slots"], list(r["slotMaterials"]))
    OBJ[pid] = build(pid, mm, PARTS[pid]["origin"], [resolve(s, r["slotMaterials"][s]) for s in mm["slots"]])
    stats["parts"] += 1; stats["triangles"] += int((mm["sizes"] - 2).sum())
for pid in sorted(EXTRA):                                                                  # candidate parts outside the installed base (drive casings)
    r = CJ["parts"][pid]; mm = k1_fbx.batch_models(os.path.join(CAND, r["fbx"]), wanted={pid})[pid]; assert mm["slots"] == list(r["slotMaterials"]) == PARTS[pid]["slots"], (pid, mm["slots"])
    NEWSLOT[pid] = [s for s, k in r["slotMaterials"].items() if k in PM]; OBJ[pid] = build(pid, mm, PARTS[pid]["origin"], [resolve(s, r["slotMaterials"][s]) for s in mm["slots"]])
    stats["parts"] += 1; stats["triangles"] += int((mm["sizes"] - 2).sum())
stats["candidateExtraParts"] = sorted(EXTRA)
stats["buildSeconds"] = round(time.time() - T0, 1); print("K6_SCENE built", json.dumps(stats), flush=True)
# ---------------------------------------------------------------- lights, world, cameras (fixed)
L = VIEW["lights"]; w0 = SC.world or bpy.data.worlds.new("World"); SC.world = w0; w0.use_nodes = True
bg = next(n for n in w0.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = tuple(L["world"]) + (1,); bg.inputs[1].default_value = 1.0
for key in ("sun", "fill"):
    s = L[key]; ld = bpy.data.lights.new(key, 'SUN'); ld.energy = s["strength"]; ld.angle = math.radians(s["angleDeg"]); ld.color = s["color"]
    o = bpy.data.objects.new(key, ld); SC.collection.objects.link(o); d = B([v * 100 for v in s["from"]]).normalized(); o.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
MASKCOL = {}
if MODE == "mask":
    HOLD = k1_mat.holdout(); em = k1_mat.emit("MASK_new_slot", (1, 0, 0))
    for pid, o in OBJ.items():
        for i in range(len(o.data.materials)): o.data.materials[i] = HOLD
        for s in NEWSLOT.get(pid, []): o.data.materials[list(CJ["parts"][pid]["slotMaterials"]).index(s)] = em; MASKCOL[pid + ":" + s] = (1, 0, 0)
    SC.cycles.samples = 1; SC.cycles.use_denoising = False; SC.cycles.filter_width = 0.01; SC.view_settings.view_transform = 'Standard'
log = {"mode": MODE, "tag": TAG, "res": [w, h], "samples": SC.cycles.samples, "stats": stats, "swapped": sorted(SWAP), "maskColours": MASKCOL, "frames": []}
for vk in VIEWS.split(","):
    v = VIEW["views"][vk]; cd = bpy.data.cameras.new(vk); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(v["fovH"]); cd.clip_start = 0.05; cd.clip_end = 400
    c = bpy.data.objects.new(vk, cd); SC.collection.objects.link(c); c.location = B(v["eye"]); c.rotation_euler = (B(v["target"]) - c.location).to_track_quat('-Z', 'Y').to_euler(); SC.camera = c
    t = time.time(); SC.render.filepath = os.path.join(OUT, "%s_%s.png" % (TAG, vk)); bpy.ops.render.render(write_still=True)
    log["frames"].append({"view": vk, "file": "%s_%s.png" % (TAG, vk), "seconds": round(time.time() - t, 1)}); print("K6_SCENE frame", vk, round(time.time() - t, 1), flush=True)
log["totalSeconds"] = round(time.time() - T0, 1)
json.dump(log, open(os.path.join(OUT, "%s-log.json" % TAG), "w"), indent=1)
print("K6_SCENE_OK", json.dumps(log["frames"]), flush=True)
