# ART-K01-01 starboard section (Claude, MAIN412): whole-ship CPU comparison scene (Cycles, CPU only - a design comparison, not Unreal / GPU evidence).
# Copied from the frozen port scene source-port/k2_scene.py (all 1496 manifest parts at their manifest origins, per-corner normals, UV0 / UV1,
# per-polygon slots, M_Industrial rebuild for source slots). MAIN412 changes:
#   - the MAIN411 installed state is the base of every mode: k4_views.json installedBase swaps in the three port candidates with MI_K01Port;
#   - candidate materials carry their own textures: candidate.json materials {key: {bc, orm}} (paths relative to the candidate directory), so
#     the rebuilt shoulder uses its own page and the mirrored cowl the reused port page;
#   - cameras / lights / colour from k4_views.json (the starboard mirror of the port setup).
# Modes: before - installed state; after - this candidate swapped in; roles - candidate parts in flat role colours (data/roles.json);
#        mask - one flat colour per candidate part, everything else held out (pixel coverage).
# Usage: blender -b --factory-startup --python k4_scene.py -- <游戏 root> <source dir> <out dir> <mode> <cand dir|-> <WxH> <samples> <views,..> [tag]
import bpy, sys, os, json, math, time
import numpy as np
from mathutils import Vector
argv = sys.argv[sys.argv.index("--") + 1:]; G, SRC, OUT, MODE, CAND, RES, SAMPLES, VIEWS = argv[:8]; TAG = argv[8] if len(argv) > 8 else MODE
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx, k1_mat
T0 = time.time(); os.makedirs(OUT, exist_ok=True)
SD = os.path.join(G, "Starship-Unreal-Lab", "SourceData"); MAN = json.load(open(os.path.join(SD, "import-manifest.json"), encoding="utf-8"))
VIEW = json.load(open(os.path.join(SRC, "k4_views.json"), encoding="utf-8")); MATS = {m["id"]: m for m in MAN["materials"]}; BASE = VIEW["installedBase"]
CJ = json.load(open(os.path.join(CAND, "data", "candidate.json"), encoding="utf-8")) if CAND != "-" else None
SWAP = set(CJ["parts"]) if (CJ and MODE in ("after", "roles", "mask")) else set()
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
def build(name, mm, origin, mats, mat_index=None):
    me = bpy.data.meshes.new(name); V = mm["V"]
    me.vertices.add(len(V)); me.vertices.foreach_set("co", V.astype(np.float32).ravel())
    me.loops.add(len(mm["corners"])); me.loops.foreach_set("vertex_index", mm["corners"].astype(np.int32))
    me.polygons.add(len(mm["starts"])); me.polygons.foreach_set("loop_start", mm["starts"].astype(np.int32))
    me.update(calc_edges=True)
    for nm, key in (("UV0", "UVMap"), ("UV1", "SourceProjection")):
        if key in mm["UV"]: L = me.uv_layers.new(name=nm); L.data.foreach_set("uv", mm["UV"][key].astype(np.float32).ravel())
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set("material_index", (mm["mat"] if mat_index is None else mat_index).astype(np.int32))
    if mm["N"] is not None and len(mm["N"]) == len(me.loops): me.normals_split_custom_set(mm["N"].astype(np.float32).reshape(-1, 3).tolist())
    me.validate(verbose=False)
    o = bpy.data.objects.new(name, me); SC.collection.objects.link(o); o.location = B(origin); return o
PARTS = {p["id"]: p for p in MAN["parts"]}
OBJ, stats = {}, {"parts": 0, "triangles": 0, "batches": 0, "installedBase": sorted(BASE["parts"])}
byfbx = {}
for p in MAN["parts"]:
    if p.get("fbx") and p.get("slots") and p["id"] not in SWAP and p["id"] not in BASE["parts"]: byfbx.setdefault(p["fbx"], []).append(p)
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
for pid, r in sorted(BASE["parts"].items()):                                               # the installed MAIN411 port candidates
    mm = k1_fbx.batch_models(os.path.join(G, r["fbx"].replace("/", os.sep)), wanted={pid})[pid]
    OBJ[pid] = build(pid, mm, PARTS[pid]["origin"], [mat_for(s) if r["slotMaterials"][s] == "SRC" else BM[r["slotMaterials"][s]] for s in mm["slots"]])
    stats["parts"] += 1; stats["triangles"] += int((mm["sizes"] - 2).sum())
ROLECOL = {"hullPaint": (0.62, 0.62, 0.60), "coat": (0.30, 0.30, 0.29), "structure": (0.07, 0.08, 0.09), "bare": (0.55, 0.56, 0.58), "seal": (0.03, 0.03, 0.03),
           "module": (0.17, 0.27, 0.29), "source": (0.9, 0.2, 0.9)}
if SWAP:                                                                                   # candidate parts: own FBX + their private materials
    if MODE == "after": PM = {k: textured(k, v, CAND) for k, v in CJ["materials"].items()}
    if MODE == "roles":
        RL = json.load(open(os.path.join(CAND, "data", "roles.json"), encoding="utf-8")); RM = {}
        for r_, c in ROLECOL.items():
            m = bpy.data.materials.new("ROLE_" + r_); m.use_nodes = True; bs = m.node_tree.nodes["Principled BSDF"]
            bs.inputs["Base Color"].default_value = c + (1,); bs.inputs["Roughness"].default_value = 0.5; RM[r_] = m
    for pid, r in CJ["parts"].items():
        mm = k1_fbx.batch_models(os.path.join(CAND, r["fbx"]), wanted={pid})[pid]
        src_slots = PARTS[pid]["slots"]; assert mm["slots"] == src_slots, (pid, mm["slots"])
        if MODE == "roles":
            names = sorted(RM); idx = np.array([names.index(x) for x in RL[pid]], np.int32); assert len(idx) == len(mm["starts"]), (pid, len(idx), len(mm["starts"]))
            OBJ[pid] = build(pid, mm, PARTS[pid]["origin"], [RM[n] for n in names], idx)
        elif MODE == "mask": OBJ[pid] = build(pid, mm, PARTS[pid]["origin"], [mat_for(s) for s in mm["slots"]])
        else: OBJ[pid] = build(pid, mm, PARTS[pid]["origin"], [PM[r["slotMaterials"][s]] for s in mm["slots"]])
        stats["parts"] += 1; stats["triangles"] += int((mm["sizes"] - 2).sum())
stats["buildSeconds"] = round(time.time() - T0, 1); print("K4_SCENE built", json.dumps(stats), flush=True)
# ---------------------------------------------------------------- lights, world, cameras (fixed)
L = VIEW["lights"]; w0 = SC.world or bpy.data.worlds.new("World"); SC.world = w0; w0.use_nodes = True
bg = next(n for n in w0.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = tuple(L["world"]) + (1,); bg.inputs[1].default_value = 1.0
for key in ("sun", "fill"):
    s = L[key]; ld = bpy.data.lights.new(key, 'SUN'); ld.energy = s["strength"]; ld.angle = math.radians(s["angleDeg"]); ld.color = s["color"]
    o = bpy.data.objects.new(key, ld); SC.collection.objects.link(o); d = B([v * 100 for v in s["from"]]).normalized(); o.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
MASKCOL = {}
if MODE == "mask":
    HOLD = k1_mat.holdout(); pal = [(1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 0), (1, 0, 1), (0, 1, 1)]
    for o in OBJ.values():
        for i in range(len(o.data.materials)): o.data.materials[i] = HOLD
    for k, pid in enumerate(sorted(SWAP)):
        em = k1_mat.emit("MASK_" + pid, pal[k]); MASKCOL[pid] = pal[k]
        for i in range(len(OBJ[pid].data.materials)): OBJ[pid].data.materials[i] = em
    SC.cycles.samples = 1; SC.cycles.use_denoising = False; SC.cycles.filter_width = 0.01; SC.view_settings.view_transform = 'Standard'
log = {"mode": MODE, "tag": TAG, "res": [w, h], "samples": SC.cycles.samples, "stats": stats, "swapped": sorted(SWAP), "maskColours": MASKCOL, "frames": []}
for vk in VIEWS.split(","):
    v = VIEW["views"][vk]; cd = bpy.data.cameras.new(vk); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(v["fovH"]); cd.clip_start = 0.05; cd.clip_end = 400
    c = bpy.data.objects.new(vk, cd); SC.collection.objects.link(c); c.location = B(v["eye"]); c.rotation_euler = (B(v["target"]) - c.location).to_track_quat('-Z', 'Y').to_euler(); SC.camera = c
    t = time.time(); SC.render.filepath = os.path.join(OUT, "%s_%s.png" % (TAG, vk)); bpy.ops.render.render(write_still=True)
    log["frames"].append({"view": vk, "file": "%s_%s.png" % (TAG, vk), "seconds": round(time.time() - t, 1)}); print("K4_SCENE frame", vk, round(time.time() - t, 1), flush=True)
log["totalSeconds"] = round(time.time() - T0, 1)
json.dump(log, open(os.path.join(OUT, "%s-log.json" % TAG), "w"), indent=1)
print("K4_SCENE_OK", json.dumps(log["frames"]), flush=True)
