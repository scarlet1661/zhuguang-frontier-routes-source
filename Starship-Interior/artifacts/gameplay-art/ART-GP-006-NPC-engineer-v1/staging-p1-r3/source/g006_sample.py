# ART-GP-006-NPC engineer v1 r2 (Claude, MAIN214): sample one source .blend in UE cm (unit-aware) for the r1 -> r2 transform comparison:
# rest bone heads / axes, rest vertices of the three LODs, every frame of the three clips (posed bone heads / axes, LOD0 bounds, radial
# extent, head-bone height) and the deformed vertices of all LODs on every 5th frame plus the last frame.
# Usage: blender -b <Engineer_source.blend> --python g006_sample.py -- <out .npz>
import bpy, sys, os
import numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]; OUT = argv[0]
SC = bpy.context.scene; F = round(SC.unit_settings.scale_length * 100.0, 6); UEC = np.array([F, -F, F])
arm = bpy.data.objects["Armature"]; NB = [b.name for b in arm.data.bones]; LOD = [bpy.data.objects["SK_Engineer_LOD%d" % i] for i in range(3)]
D = {"bones": np.array(NB), "cmPerUnit": np.array(F), "restHead": np.array([np.array(arm.data.bones[n].head_local) * UEC for n in NB]),
     "restRot": np.array([np.array(arm.data.bones[n].matrix_local)[:3, :3] for n in NB])}
for i, o in enumerate(LOD):
    v = np.zeros(len(o.data.vertices) * 3); o.data.vertices.foreach_get("co", v); D["restV%d" % i] = v.reshape(-1, 3) * UEC
arm.animation_data_create()
for clip in ("engineer_idle", "engineer_walk", "engineer_wait"):
    act = bpy.data.actions[clip]; arm.animation_data.action = act
    if hasattr(arm.animation_data, "action_slot") and act.slots: arm.animation_data.action_slot = act.slots[0]
    fr = act.frame_range; frames = list(range(int(round(fr[0])), int(round(fr[1])) + 1)); dv = sorted(set(frames[::5] + [frames[-1]]))
    H, R, BB, RAD, HZ = [], [], [], [], []; DV = {i: [] for i in range(3)}
    for f in frames:
        SC.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); ae = arm.evaluated_get(dg)
        H.append([np.array(ae.pose.bones[n].head) * UEC for n in NB]); R.append([np.array(ae.pose.bones[n].matrix)[:3, :3] for n in NB])
        for i, o in enumerate(LOD):
            me = o.evaluated_get(dg).to_mesh(); v = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get("co", v); o.evaluated_get(dg).to_mesh_clear(); v = v.reshape(-1, 3) * UEC
            if i == 0: BB.append(np.concatenate([v.min(0), v.max(0)])); RAD.append(float(np.hypot(v[:, 0], v[:, 1]).max()))
            if f in dv: DV[i].append(v.astype(np.float32))
        HZ.append(float(np.array(ae.pose.bones["head"].head)[2] * F))
    D[clip + "_frames"] = np.array(frames); D[clip + "_head"] = np.array(H); D[clip + "_rot"] = np.array(R); D[clip + "_bounds"] = np.array(BB)
    D[clip + "_radial"] = np.array(RAD); D[clip + "_headBoneZ"] = np.array(HZ); D[clip + "_dvFrames"] = np.array(dv)
    for i in range(3): D["%s_dv%d" % (clip, i)] = np.array(DV[i])
    arm.animation_data.action = None
np.savez_compressed(OUT, **D); print("G006_SAMPLE_OK", OUT, "cm/unit", F, flush=True)
