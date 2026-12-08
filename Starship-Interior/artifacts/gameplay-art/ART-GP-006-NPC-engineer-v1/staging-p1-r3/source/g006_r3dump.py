# ART-GP-006-NPC engineer v1 r3 (Claude, MAIN216 E216-01): dump one source .blend for the numpy skinning checks. Per LOD: rest vertices
# (float32 as stored), loop triangles, edges, loop vertex indices, UVs, face zone / shell, the dense 22-bone weight matrix and the number of
# stored influences; the bone rest matrices and the armature-space pose matrices of every frame of the three clips; a digest of every action
# curve; Blender's own deformed LODs on the MAIN216 probe frame (engineer_idle 27) so the numpy linear blend skinning can be proved equal to
# the armature modifier. Read-only: never saves the .blend.
# Usage: blender -b <Engineer_source.blend> --python g006_r3dump.py -- <out .npz>
import bpy, sys, json, hashlib
import numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]; OUT = argv[0]
SC = bpy.context.scene; F = round(SC.unit_settings.scale_length * 100.0, 6)
arm = bpy.data.objects["Armature"]; NB = [b.name for b in arm.data.bones]; LOD = [bpy.data.objects["SK_Engineer_LOD%d" % i] for i in range(3)]
D = {"bones": np.array(NB), "cmPerUnit": np.array(F), "armWorld": np.array(arm.matrix_world), "restM": np.array([np.array(arm.data.bones[n].matrix_local) for n in NB]),
     "restTail": np.array([np.array(arm.data.bones[n].tail_local) for n in NB]), "boneParent": np.array([NB.index(arm.data.bones[n].parent.name) if arm.data.bones[n].parent else -1 for n in NB])}
MODS = {}
for i, o in enumerate(LOD):
    me = o.data; n = len(me.vertices); me.calc_loop_triangles()
    v = np.zeros(n * 3, np.float32); me.vertices.foreach_get("co", v); D["v%d" % i] = v.reshape(-1, 3)
    lt = np.zeros(len(me.loop_triangles) * 3, np.int64); me.loop_triangles.foreach_get("vertices", lt); D["tri%d" % i] = lt.reshape(-1, 3)
    e = np.zeros(len(me.edges) * 2, np.int64); me.edges.foreach_get("vertices", e); D["edge%d" % i] = e.reshape(-1, 2)
    lv = np.zeros(len(me.loops), np.int64); me.loops.foreach_get("vertex_index", lv); D["loopV%d" % i] = lv
    ps = np.zeros(len(me.polygons), np.int64); me.polygons.foreach_get("loop_start", ps); D["polyStart%d" % i] = ps
    uv = np.zeros(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get("uv", uv); D["uv%d" % i] = uv.reshape(-1, 2)
    for an in ("zone", "shell"):
        a = me.attributes[an]; assert a.domain == 'FACE'; x = np.zeros(len(me.polygons), np.int64); a.data.foreach_get("value", x); D["%s%d" % (an, i)] = x
    gi = {g.index: NB.index(g.name) for g in o.vertex_groups if g.name in NB}; assert len(gi) == len(o.vertex_groups), [g.name for g in o.vertex_groups]
    W = np.zeros((n, len(NB)), np.float32); C = np.zeros(n, np.int64)
    for vt in me.vertices:
        for g in vt.groups: W[vt.index, gi[g.group]] = g.weight; C[vt.index] += 1
    D["w%d" % i] = W; D["nInf%d" % i] = C; D["vgNames%d" % i] = np.array([g.name for g in o.vertex_groups])
    MODS[o.name] = [{"type": m.type, "object": m.object.name if getattr(m, "object", None) else None, "preserveVolume": getattr(m, "use_deform_preserve_volume", None),
                     "vertexGroups": getattr(m, "use_vertex_groups", None), "envelopes": getattr(m, "use_bone_envelopes", None)} for m in o.modifiers]
    D["objWorld%d" % i] = np.array(o.matrix_world)
D["modifiers"] = np.array(json.dumps(MODS))
arm.animation_data_create(); DIG = {}
for clip in ("engineer_idle", "engineer_walk", "engineer_wait"):
    act = bpy.data.actions[clip]; arm.animation_data.action = act
    if hasattr(arm.animation_data, "action_slot") and act.slots: arm.animation_data.action_slot = act.slots[0]
    curves = act.fcurves if hasattr(act, "fcurves") else [c for l in act.layers for st in l.strips for cb in st.channelbags for c in cb.fcurves]
    h = hashlib.sha256()
    for fc in sorted(curves, key=lambda c: (c.data_path, c.array_index)):
        k = np.zeros(len(fc.keyframe_points) * 2, np.float32); fc.keyframe_points.foreach_get("co", k)
        hl = np.zeros(len(fc.keyframe_points) * 2, np.float32); fc.keyframe_points.foreach_get("handle_left", hl)
        hr = np.zeros(len(fc.keyframe_points) * 2, np.float32); fc.keyframe_points.foreach_get("handle_right", hr)
        h.update(("%s[%d]" % (fc.data_path, fc.array_index)).encode()); h.update(k.tobytes()); h.update(hl.tobytes()); h.update(hr.tobytes())
    DIG[clip] = {"curves": len(curves), "sha256": h.hexdigest(), "frameRange": [float(act.frame_range[0]), float(act.frame_range[1])]}
    fr = act.frame_range; frames = list(range(int(round(fr[0])), int(round(fr[1])) + 1)); P = []
    for f in frames:
        SC.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); ae = arm.evaluated_get(dg); P.append([np.array(ae.pose.bones[n].matrix) for n in NB])
        if clip == "engineer_idle" and f == 27:
            for i, o in enumerate(LOD):
                me = o.evaluated_get(dg).to_mesh(); x = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", x); o.evaluated_get(dg).to_mesh_clear(); D["blendIdle27_v%d" % i] = x.reshape(-1, 3)
    D[clip + "_frames"] = np.array(frames); D[clip + "_pose"] = np.array(P)
    arm.animation_data.action = None
D["actionDigest"] = np.array(json.dumps(DIG))
np.savez_compressed(OUT, **D); print("G006_R3DUMP_OK", OUT, "cm/unit", F, {o.name: len(o.data.vertices) for o in LOD}, DIG, flush=True)
