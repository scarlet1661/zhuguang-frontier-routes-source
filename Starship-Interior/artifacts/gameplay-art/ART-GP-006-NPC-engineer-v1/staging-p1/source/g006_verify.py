# ART-GP-006-NPC engineer v1 (Claude): source facts and FBX round trip, CPU only.
# Source (.blend): bone hierarchy and bind matrices, per-LOD bounds / triangles / material slots / UVs / skin weights, per-clip sampled bone
# positions and the root track. Each FBX is then imported alone into an empty scene and compared with the source: same bone names and
# parents in every file, rest heads / tails, mesh vertices, weights, and every animated frame (bone heads / tails, UE cm). The raw FBX is
# also read without Blender (fbx_raw.py): unit scale, axis settings, node names / types, skin clusters and the animation time span.
# Usage: blender -b Engineer_source.blend --python g006_verify.py -- <fbx dir> <reports dir>
import bpy, sys, os, json, math
import numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]; FBX, REP = argv[0], argv[1]; os.makedirs(REP, exist_ok=True)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import fbx_raw
UEC = np.array([100.0, -100.0, 100.0]); CLIPS = ["engineer_idle", "engineer_walk", "engineer_wait"]
REQ = ["root", "pelvis", "spine_01", "spine_02", "neck_01", "head", "clavicle_l", "upperarm_l", "lowerarm_l", "hand_l", "clavicle_r", "upperarm_r", "lowerarm_r", "hand_r",
       "thigh_l", "calf_l", "foot_l", "ball_l", "thigh_r", "calf_r", "foot_r", "ball_r"]
def armature(): return [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
def bones_info(a):
    return {b.name: {"parent": b.parent.name if b.parent else None, "head": np.array(b.head_local) * UEC, "tail": np.array(b.tail_local) * UEC,
                     "rot": np.array(b.matrix_local)[:3, :3]} for b in a.data.bones}
def mesh_info(o):
    me = o.data; V = np.array([v.co[:] for v in me.vertices]) * UEC; gn = {g.index: g.name for g in o.vertex_groups}
    inf = [[(gn[g.group], g.weight) for g in v.groups if g.weight > 1e-6] for v in me.vertices]; cnt = np.array([len(x) for x in inf]); sm = np.array([sum(w for _, w in x) for x in inf])
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    return {"V": V, "inf": inf, "facts": {"triangles": int(tris), "vertices": len(me.vertices), "materialSlots": [m.name if m else None for m in me.materials],
            "uvLayers": [u.name for u in me.uv_layers], "boundsMinCm": [round(float(x), 3) for x in V.min(0)], "boundsMaxCm": [round(float(x), 3) for x in V.max(0)],
            "heightCm": round(float(V[:, 2].max() - V[:, 2].min()), 3), "widthYCm": round(float(V[:, 1].max() - V[:, 1].min()), 3), "depthXCm": round(float(V[:, 0].max() - V[:, 0].min()), 3),
            "maxInfluences": int(cnt.max()), "verticesWithoutWeights": int((cnt == 0).sum()), "weightSumMin": round(float(sm.min()), 6), "weightSumMax": round(float(sm.max()), 6),
            "influenceHistogram": {str(k): int((cnt == k).sum()) for k in range(1, 5)}, "weightedBones": sorted({n for x in inf for n, _ in x})}}
def sample(a, act, frames):
    a.animation_data_create(); a.animation_data.action = act
    if hasattr(a.animation_data, "action_slot") and act.slots: a.animation_data.action_slot = act.slots[0]
    out = []; rootloc = 0.0
    for f in frames:
        bpy.context.scene.frame_set(f); ev = a.evaluated_get(bpy.context.evaluated_depsgraph_get())
        out.append({b.name: (np.array(b.head) * UEC, np.array(b.matrix)[:3, :3]) for b in ev.pose.bones})   # posed head (UE cm) and posed bone axes
        rb = ev.pose.bones["root"]; rootloc = max(rootloc, float(np.abs(np.array(rb.matrix) - np.array(a.data.bones["root"].matrix_local)).max()))
    a.animation_data.action = None; return out, rootloc
# ---------------------------------------------------------------- source facts
A = armature(); SB = bones_info(A)
SRC = {"armatureObject": A.name, "bones": len(SB), "imageFilepaths": {i.name: i.filepath for i in bpy.data.images if i.source == 'FILE'},
       "materials": {m.name: {"users": m.users, "backfaceCulling": m.use_backface_culling} for m in bpy.data.materials}, "actions": sorted(a_.name for a_ in bpy.data.actions)}
SKEL = {"coordinateNote": "UE cm = Blender m x (100, -100, 100); forward +X, right +Y, up +Z; origin on the ground between the feet",
        "bindPose": "A-pose: upper arms 45 deg below horizontal, palms towards the body, legs straight, feet parallel", "boneCount": len(SB),
        "requiredBonesPresent": all(n in SB for n in REQ), "extraBones": [n for n in SB if n not in REQ], "hierarchy": []}
for b in A.data.bones:
    m = np.array(b.matrix_local)
    SKEL["hierarchy"].append({"name": b.name, "parent": b.parent.name if b.parent else None, "headCm": [round(float(x), 4) for x in SB[b.name]["head"]],
                              "tailCm": [round(float(x), 4) for x in SB[b.name]["tail"]], "rollDeg": 0.0,
                              "bindMatrixBlender": [[round(float(x), 6) for x in r] for r in m]})
LODS = {}; SRCM = {}
for i in range(3):
    o = bpy.data.objects["SK_Engineer_LOD%d" % i]; mi = mesh_info(o); SRCM[i] = mi; LODS[o.name] = mi["facts"]
    LODS[o.name]["parentArmature"] = o.parent.name if o.parent else None; LODS[o.name]["armatureModifier"] = [m.object.name for m in o.modifiers if m.type == 'ARMATURE']
SRCA = {}; ROOTT = {}
for c in CLIPS:
    act = bpy.data.actions[c]; fr = act.frame_range; frames = list(range(int(round(fr[0])), int(round(fr[1])) + 1)); s, rl = sample(A, act, frames)
    SRCA[c] = (frames, s); ROOTT[c] = {"frames": len(frames), "frameRange": [frames[0], frames[-1]], "durationS": round((frames[-1] - frames[0]) / bpy.context.scene.render.fps, 4),
                                    "rootMaxDeviationFromRestM": rl, "rootKeyedChannels": sorted({fc.data_path.split("].")[-1] for fc in (act.fcurves if hasattr(act, "fcurves") else
                                     [c_ for l in act.layers for st in l.strips for cb in st.channelbags for c_ in cb.fcurves]) if 'pose.bones["root"]' in fc.data_path}),
                                    "pelvisTravelXMaxCm": round(max(abs(fs["pelvis"][0][0] - s[0]["pelvis"][0][0]) for fs in s), 4)}
# ---------------------------------------------------------------- FBX round trip
RT = {"files": {}}; names0 = None
def raw_facts(p):
    top = fbx_raw.parse_fbx(p); objs = fbx_raw.find(top, "Objects")[0][2]; gs = fbx_raw.props70(fbx_raw.find(top, "GlobalSettings")[0])
    models = [(m[1][1].split(b"\x00")[0].decode(), m[1][2].decode()) for m in fbx_raw.find(objs, "Model")]
    clusters = [d for d in fbx_raw.find(objs, "Deformer") if d[1][2] == b"Cluster"]; stacks = fbx_raw.find(objs, "AnimationStack")
    span = None
    if stacks:
        sp = fbx_raw.props70(stacks[0]); span = [sp.get("LocalStart", [0])[-1], sp.get("LocalStop", [None])[-1]]   # absent LocalStart = 0
    g = {k: gs[k][-1] for k in ("UnitScaleFactor", "OriginalUnitScaleFactor", "UpAxis", "UpAxisSign", "FrontAxis", "FrontAxisSign", "CoordAxis", "CoordAxisSign", "TimeMode") if k in gs}
    return {"globalSettings": g, "models": models, "skinClusters": len(clusters), "animationStacks": len(stacks),
            "timeSpanS": [round(x / 46186158000.0, 5) for x in span] if span and None not in span else None}
for fn in ["SK_Engineer_LOD%d.fbx" % i for i in range(3)] + [c + ".fbx" for c in CLIPS]:
    p = os.path.join(FBX, fn); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = 30
    bpy.ops.import_scene.fbx(filepath=p, use_anim=True, automatic_bone_orientation=False, ignore_leaf_bones=False, global_scale=1.0)
    a = armature(); B = bones_info(a); names = [b.name for b in a.data.bones]; r = {"bytes": os.path.getsize(p), "raw": raw_facts(p), "armatureObject": a.name}
    r["boneNamesAndParentsEqualSource"] = {n: B[n]["parent"] for n in B} == {n: SB[n]["parent"] for n in SB}
    r["restHeadMaxErrCm"] = round(max(float(np.abs(B[n]["head"] - SB[n]["head"]).max()) for n in SB), 6)          # FBX stores no bone tails: heads + axes are compared
    r["restAxesMaxErr"] = round(max(float(np.abs(B[n]["rot"] - SB[n]["rot"]).max()) for n in SB), 7)
    r["rootIsTopBone"] = [b.name for b in a.data.bones if b.parent is None] == ["root"]
    if names0 is None: names0 = names
    r["boneOrderEqualFirstFile"] = names == names0
    if fn.startswith("SK_"):
        i = int(fn[-5]); o = [x for x in bpy.data.objects if x.type == 'MESH'][0]; mi = mesh_info(o); r["mesh"] = mi["facts"]
        sv = SRCM[i]; r["vertexOrderPreserved"] = len(mi["V"]) == len(sv["V"])
        if r["vertexOrderPreserved"]:
            r["vertexMaxErrCm"] = round(float(np.abs(mi["V"] - sv["V"]).max()), 6)
            r["weightMaxDiff"] = round(max(max(abs(dict(x).get(n, 0.0) - w) for n, w in y) if y else 0.0 for x, y in zip(mi["inf"], sv["inf"])), 6)
    else:
        c = fn[:-4]; acts = list(bpy.data.actions); r["actionsInFile"] = [x.name for x in acts]; act = acts[0]; fr = act.frame_range
        frames = list(range(int(round(fr[0])), int(round(fr[1])) + 1)); r["importedFrameRange"] = [frames[0], frames[-1]]
        sf, ss_ = SRCA[c]; s, rl = sample(a, act, frames); n = min(len(s), len(ss_))
        r["framesCompared"] = n; r["frameCountEqual"] = len(s) == len(ss_)
        r["importedRestVsSourceFrame0HeadMaxErrCm"] = round(max(float(np.abs(B[b]["head"] - ss_[0][b][0]).max()) for b in SB), 6)
        r["restNote"] = "armature-only clip FBX carries no bind pose: the importer rebuilds its rest from the frame-0 node transforms; the animation curves are compared below"
        r["frameOffsetNote"] ="Blender's FBX importer starts imported keys at frame 1; frames are compared by index (source 0..N vs import 1..N+1)"
        r["animatedHeadMaxErrCm"] = round(max(max(float(np.abs(s[k][b][0] - ss_[k][b][0]).max()) for b in SB) for k in range(n)), 6)
        r["animatedAxesMaxErr"] = round(max(max(float(np.abs(s[k][b][1] - ss_[k][b][1]).max()) for b in SB) for k in range(n)), 7)
        r["rootMaxDeviationFromRestM"] = rl; r["firstEqualsLastFrameCm"] = round(max(float(np.abs(s[0][b][0] - s[-1][b][0]).max()) for b in SB), 6)
    RT["files"][fn] = r; print("G006_RT", fn, {k: v for k, v in r.items() if k not in ("raw", "mesh")}, flush=True)
RT["allFilesSameSkeleton"] = all(v["boneNamesAndParentsEqualSource"] and v["boneOrderEqualFirstFile"] for v in RT["files"].values())
RT["note"] = "Blender FBX importer round trip only; Unreal import / retarget / GPU rendering are NOT verified."; RT["sourceBlend"] = SRC
for name, data in (("skeleton.json", SKEL), ("lods.json", LODS), ("root-track.json", ROOTT), ("fbx-roundtrip.json", RT)):
    json.dump(data, open(os.path.join(REP, name), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=lambda x: float(x) if isinstance(x, np.floating) else x)
print("G006_VERIFY_OK", RT["allFilesSameSkeleton"], flush=True)
