# ART-K01-01 (Claude, MAIN406): whole-ship CPU comparison scene (Cycles, CPU only - a design comparison, not Unreal / GPU evidence).
# Every manifest part (1496, all 15 FBX batches, each parsed once with k1_fbx) is placed at its manifest origin with its own per-corner normals,
# UV0 / UV1 and per-polygon slots; slots use the in-game M_Industrial rebuild (k1_mat). 'before' draws the source parts; 'after' swaps the
# MAIN406 parts for the candidate FBX + private materials listed in <cand>/data/candidate.json. Cameras, lights and colour management are
# fixed in k1_views.json, so before / after differ only by the swapped parts.
# Usage: blender -b --factory-startup --python k1_scene.py -- <游戏 root> <source dir> <out dir> <before|after|mask> <cand dir|-> <WxH> <samples> <views,..> [tag]
import bpy, sys, os, json, math, time
import numpy as np
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]; G, SRC, OUT, MODE, CAND, RES, SAMPLES, VIEWS = argv[:8]; TAG = argv[8] if len(argv) > 8 else MODE
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx, k1_mat
T0 = time.time(); os.makedirs(OUT, exist_ok=True)
SD = os.path.join(G, "Starship-Unreal-Lab", "SourceData"); MAN = json.load(open(os.path.join(SD, "import-manifest.json"), encoding="utf-8"))
VIEW = json.load(open(os.path.join(SRC, "k1_views.json"), encoding="utf-8")); MATS = {m["id"]: m for m in MAN["materials"]}
CJ = json.load(open(os.path.join(CAND, "data", "candidate-geo.json" if MODE == "aftergeo" else "candidate.json"), encoding="utf-8")) if CAND != "-" else None
SWAP = set(CJ["parts"]) if (CJ and MODE in ("after", "aftergeo", "mask")) else set()   # aftergeo: candidate meshes with the source slot materials
SC = bpy.context.scene; bpy.context.preferences.addons["cycles"].preferences.compute_device_type = 'NONE'
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.use_denoising = True; SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.denoising_use_gpu = False
SC.cycles.max_bounces = 6; SC.cycles.transparent_max_bounces = 8
cv = VIEW["colour"]; SC.view_settings.view_transform = cv["viewTransform"]; SC.view_settings.look = cv["look"]; SC.view_settings.exposure = cv["exposure"]; SC.view_settings.gamma = cv["gamma"]
w, h = (int(v) for v in RES.split("x")); SC.render.resolution_x, SC.render.resolution_y, SC.render.resolution_percentage = w, h, 100; SC.cycles.samples = int(SAMPLES)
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
OBJ, stats = {}, {"parts": 0, "triangles": 0, "batches": 0}
byfbx = {}
for p in MAN["parts"]:
    if p.get("fbx") and p.get("slots") and p["id"] not in SWAP: byfbx.setdefault(p["fbx"], []).append(p)
for fb, plist in sorted(byfbx.items()):
    models = k1_fbx.batch_models(os.path.join(SD, "FBX", fb), wanted={p["id"] for p in plist}); stats["batches"] += 1
    for p in plist:
        mm = models.get(p["id"])
        if mm is None: continue
        assert mm["slots"] == p["slots"], (p["id"], mm["slots"], p["slots"])
        OBJ[p["id"]] = build(p["id"], mm, p["origin"], [mat_for(s) for s in p["slots"]]); stats["parts"] += 1; stats["triangles"] += int((mm["sizes"] - 2).sum())
if SWAP:                                                                                   # candidate parts: own FBX + private materials
    if MODE != "aftergeo":
        imgs = {k: bpy.data.images.load(os.path.join(CAND, v)) for k, v in CJ["textures"].items()}
        PM = {k: k1_mat.candidate("CAND_" + k, imgs) for k in CJ["materials"]}
    PARTS = {p["id"]: p for p in MAN["parts"]}
    for pid, r in CJ["parts"].items():
        mm = k1_fbx.batch_models(os.path.join(CAND, r["fbx"]), wanted={pid})[pid]
        assert mm["slots"] == PARTS[pid]["slots"], (pid, mm["slots"])
        mats = [mat_for(s) for s in mm["slots"]] if MODE == "aftergeo" else [PM[r["slotMaterials"][s]] for s in mm["slots"]]
        OBJ[pid] = build(pid, mm, PARTS[pid]["origin"], mats); stats["parts"] += 1; stats["triangles"] += int((mm["sizes"] - 2).sum())
stats["buildSeconds"] = round(time.time() - T0, 1); print("K1_SCENE built", json.dumps(stats), flush=True)
# ---------------------------------------------------------------- lights, world, cameras (fixed)
L = VIEW["lights"]; w0 = SC.world or bpy.data.worlds.new("World"); SC.world = w0; w0.use_nodes = True
bg = next(n for n in w0.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = tuple(L["world"]) + (1,); bg.inputs[1].default_value = 1.0
for key in ("sun", "fill"):
    s = L[key]; ld = bpy.data.lights.new(key, 'SUN'); ld.energy = s["strength"]; ld.angle = math.radians(s["angleDeg"]); ld.color = s["color"]
    o = bpy.data.objects.new(key, ld); SC.collection.objects.link(o); d = B([v * 100 for v in s["from"]]).normalized(); o.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
MASKCOL = {}
if MODE == "mask":                                                                          # role masks: one flat colour per MAIN406 part, everything else held out
    HOLD = k1_mat.holdout(); pal = [(1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 0), (1, 0, 1), (0, 1, 1), (1, .5, 0), (.5, 0, 1), (1, 1, 1), (.5, 1, .5), (.5, .5, 1), (1, .5, .5)]
    roles = sorted(CJ["parts"]) if CJ else []
    for o in OBJ.values():
        for i in range(len(o.data.materials)): o.data.materials[i] = HOLD
    for k, pid in enumerate(roles):
        em = k1_mat.emit("MASK_" + pid, pal[k]); MASKCOL[pid] = pal[k]
        for i in range(len(OBJ[pid].data.materials)): OBJ[pid].data.materials[i] = em
    SC.cycles.samples = 1; SC.cycles.use_denoising = False; SC.cycles.filter_width = 0.01; SC.view_settings.view_transform = 'Standard'
log = {"mode": MODE, "tag": TAG, "res": [w, h], "samples": SC.cycles.samples, "stats": stats, "swapped": sorted(SWAP), "maskColours": MASKCOL, "frames": []}
for vk in VIEWS.split(","):
    v = VIEW["views"][vk]; cd = bpy.data.cameras.new(vk); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(v["fovH"]); cd.clip_start = 0.05; cd.clip_end = 400
    c = bpy.data.objects.new(vk, cd); SC.collection.objects.link(c); c.location = B(v["eye"]); c.rotation_euler = (B(v["target"]) - c.location).to_track_quat('-Z', 'Y').to_euler(); SC.camera = c
    t = time.time(); SC.render.filepath = os.path.join(OUT, "%s_%s.png" % (TAG, vk)); bpy.ops.render.render(write_still=True)
    log["frames"].append({"view": vk, "file": "%s_%s.png" % (TAG, vk), "seconds": round(time.time() - t, 1)}); print("K1_SCENE frame", vk, round(time.time() - t, 1), flush=True)
log["totalSeconds"] = round(time.time() - T0, 1)
json.dump(log, open(os.path.join(OUT, "%s-log.json" % TAG), "w"), indent=1)
print("K1_SCENE_OK", json.dumps(log["frames"]), flush=True)
