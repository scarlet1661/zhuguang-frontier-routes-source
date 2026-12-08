# ART-GP-006-NPC engineer v1 r3 (Claude, MAIN216 E216-01): torso weight repair of the three LODs in the frozen r2 source, nothing else.
# Reads staging-p1-r2/source/Engineer_source.blend, runs g006_weights.apply_blender on SK_Engineer_LOD0/1/2 (vertex groups only) and saves the
# r3 source. Proves on the way that vertex positions, topology, UVs, face zone / shell attributes, materials, the skeleton and every action
# are unchanged (digests before / after), that the stored weights equal the computed ones, at most 4 influences, normalised, and that every
# vertex outside the changed set keeps its r2 weights bit for bit. The hidden subdivision cage (not exported) is left as in r2.
# Usage: blender -b <staging-p1-r2/source/Engineer_source.blend> --python g006_r3.py -- <r3 textures dir (absolute)> <out r3 .blend> <out report json>
import bpy, sys, os, json, hashlib
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import g006_weights as GW
argv = sys.argv[sys.argv.index("--") + 1:]; TEX, OUTB, REPP = argv[0], argv[1], argv[2]
SC = bpy.context.scene
assert abs(SC.unit_settings.scale_length - 0.01) < 1e-7, "source is not the native-cm r2 source"
arm = bpy.data.objects["Armature"]; NB = [b.name for b in arm.data.bones]; F = round(SC.unit_settings.scale_length * 100.0, 6); UEC = np.array([F, -F, F])
assert np.allclose(np.array(arm.data.bones["root"].matrix_local), np.eye(4), atol=1e-7) and np.allclose(np.array(arm.matrix_world), np.eye(4), atol=1e-9)
H = {n: np.array(arm.data.bones[n].head_local) * UEC for n in NB}; T = {n: np.array(arm.data.bones[n].tail_local) * UEC for n in NB}
def arr(coll, attr, n, dt): a = np.zeros(n, dt); coll.foreach_get(attr, a); return a
def mesh_digest(o):
    me = o.data; h = hashlib.sha256()
    for a in (arr(me.vertices, "co", len(me.vertices) * 3, np.float32), arr(me.edges, "vertices", len(me.edges) * 2, np.int32), arr(me.loops, "vertex_index", len(me.loops), np.int32),
              arr(me.polygons, "loop_start", len(me.polygons), np.int32), arr(me.polygons, "loop_total", len(me.polygons), np.int32),
              arr(me.polygons, "use_smooth", len(me.polygons), bool), arr(me.polygons, "material_index", len(me.polygons), np.int32)):
        h.update(a.tobytes())
    for uv in me.uv_layers: h.update(uv.name.encode()); h.update(arr(uv.data, "uv", len(me.loops) * 2, np.float32).tobytes())
    for an in sorted(a.name for a in me.attributes if not a.name.startswith(".")):
        at = me.attributes[an]
        if at.data_type in ('INT', 'FLOAT', 'BOOLEAN') and an not in ("position",):
            h.update(an.encode()); h.update(arr(at.data, "value", len(at.data), {'INT': np.int32, 'FLOAT': np.float32, 'BOOLEAN': bool}[at.data_type]).tobytes())
    h.update(repr([m.name if m else None for m in me.materials]).encode()); h.update(np.array(o.matrix_world, np.float64).tobytes())
    return h.hexdigest()
def skel_digest():
    h = hashlib.sha256()
    for b in arm.data.bones: h.update(b.name.encode()); h.update((b.parent.name if b.parent else "").encode()); h.update(np.array(b.matrix_local, np.float32).tobytes()); h.update(np.array(b.tail_local, np.float32).tobytes())
    return h.hexdigest()
def act_digest():
    out = {}
    for act in bpy.data.actions:
        curves = act.fcurves if hasattr(act, "fcurves") else [c for l in act.layers for st in l.strips for cb in st.channelbags for c in cb.fcurves]; h = hashlib.sha256()
        for fc in sorted(curves, key=lambda c: (c.data_path, c.array_index)):
            h.update(("%s[%d]" % (fc.data_path, fc.array_index)).encode())
            for a in ("co", "handle_left", "handle_right"): h.update(arr(fc.keyframe_points, a, len(fc.keyframe_points) * 2, np.float32).tobytes())
        out[act.name] = h.hexdigest()
    return out
def dense(o):
    W = np.zeros((len(o.data.vertices), len(NB)), np.float64); gi = {g.index: NB.index(g.name) for g in o.vertex_groups}
    for v in o.data.vertices:
        for g in v.groups: W[v.index, gi[g.group]] = g.weight
    return W
REP = {"task": "MAIN216 E216-01", "source": "staging-p1-r2/source/Engineer_source.blend", "params": GW.P_DEF, "skeletonDigestBefore": skel_digest(), "actionDigestBefore": act_digest(), "lods": {}}
LIMB = [NB.index(n) for n in NB if n.startswith(("upperarm", "lowerarm", "thigh", "calf"))]
for i in range(3):
    o = bpy.data.objects["SK_Engineer_LOD%d" % i]; d0 = mesh_digest(o)
    rep, W0, Wn, P, body = GW.apply_blender(o, NB, H, T, UEC)
    d1 = mesh_digest(o); assert d0 == d1, o.name + " mesh changed"
    Wr = dense(o); ch = np.zeros(len(P), bool); ch[rep["changedIndices"]] = True
    assert np.abs(Wr - Wn).max() < 1e-6, "stored weights differ from the computed ones"
    assert (Wr[~ch] == W0[~ch]).all(), "an unchanged vertex moved"
    ninf = np.array([len([g for g in v.groups if g.weight > 0]) for v in o.data.vertices]); nall = np.array([len(v.groups) for v in o.data.vertices])
    box = body & (P[:, 0] < -5) & (np.abs(P[:, 1]) < 12) & (P[:, 2] > 105) & (P[:, 2] < 142)
    REP["lods"][o.name] = {"vertices": len(P), "bodyVertices": int(body.sum()), "changedVertices": int(ch.sum()), "changedIndices": rep["changedIndices"],
                           "meshDigest": d1, "meshUnchanged": True, "unchangedVerticesBitIdentical": True,
                           "maxInfluences": int(ninf.max()), "maxGroupEntries": int(nall.max()), "weightSumAbsErrMax": float(np.abs(Wr.sum(1) - 1).max()),
                           "maxAbsWeightChange": float(np.abs(Wr - W0).max()), "harmonicLastStep": rep["harmonicLastStep"],
                           "diagnosticBackRegion": {"rule": "body shell, x < -5, |y| < 12, 105 < z < 142 (UE cm)", "vertices": int(box.sum()),
                                                    "limbWeightSumMaxR2": float(W0[box][:, LIMB].sum(1).max()), "limbWeightSumMaxR3": float(Wr[box][:, LIMB].sum(1).max())}}
    print("G006_R3", o.name, {k: v for k, v in REP["lods"][o.name].items() if k != "changedIndices"}, flush=True)
assert skel_digest() == REP["skeletonDigestBefore"] and act_digest() == REP["actionDigestBefore"], "skeleton or actions changed"
REP["skeletonUnchanged"] = True; REP["actionsUnchanged"] = True
for im in bpy.data.images:
    if im.source == 'FILE': im.filepath = os.path.join(TEX, os.path.basename(bpy.path.abspath(im.filepath)))
bpy.context.preferences.filepaths.save_version = 0
os.makedirs(os.path.dirname(OUTB), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=OUTB, compress=True, relative_remap=False); bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile(compress=True)
REP["images"] = [i.filepath for i in bpy.data.images if i.source == 'FILE']
json.dump(REP, open(REPP, "w", encoding="utf-8"), indent=1); print("G006_R3_OK", OUTB, REP["images"], flush=True)
