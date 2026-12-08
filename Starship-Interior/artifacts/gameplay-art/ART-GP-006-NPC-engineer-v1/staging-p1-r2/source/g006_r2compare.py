# ART-GP-006-NPC engineer v1 r2 (Claude, MAIN214 E214-01): r1 -> r2 transform comparison. Inputs are the two g006_sample.py dumps (both in UE cm)
# and the six FBX of each package read raw (fbx_raw.py, no Blender). Proves the re-expression is mechanical: same rest bones (root axes excepted),
# same vertices, same posed bones and deformed vertices on the sampled frames, same bounds / radial extent / head height, while the FBX unit
# factor, the root node and the root curves change to cm / identity.
# Usage: python g006_r2compare.py <sample_r1.npz> <sample_r2.npz> <r1 fbx dir> <r2 fbx dir> <out json>
import sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import fbx_raw
A, B = np.load(sys.argv[1]), np.load(sys.argv[2]); F1, F2, OUTP = sys.argv[3], sys.argv[4], sys.argv[5]
names = list(A["bones"]); assert names == list(B["bones"]); ri = names.index("root"); nr = [i for i in range(len(names)) if i != ri]
def mx(x): return round(float(np.abs(x).max()), 6)
R = {"bones": len(names), "restHeadMaxDiffCm": mx(A["restHead"] - B["restHead"]), "restAxesMaxDiffNonRoot": mx(A["restRot"][nr] - B["restRot"][nr]),
     "rootRestAxesR1": A["restRot"][ri].round(6).tolist(), "rootRestAxesR2": B["restRot"][ri].round(6).tolist(),
     "lodRestVertexMaxDiffCm": [mx(A["restV%d" % i] - B["restV%d" % i]) for i in range(3)],
     "lodRestHeightCm": {"r1": [round(float(A["restV%d" % i][:, 2].max() - A["restV%d" % i][:, 2].min()), 4) for i in range(3)],
                         "r2": [round(float(B["restV%d" % i][:, 2].max() - B["restV%d" % i][:, 2].min()), 4) for i in range(3)]}, "clips": {}}
for c in ("engineer_idle", "engineer_walk", "engineer_wait"):
    assert (A[c + "_frames"] == B[c + "_frames"]).all() and (A[c + "_dvFrames"] == B[c + "_dvFrames"]).all()
    R["clips"][c] = {"frames": int(len(A[c + "_frames"])), "posedHeadMaxDiffCm": mx(A[c + "_head"] - B[c + "_head"]),
                     "posedAxesMaxDiffNonRoot": mx(A[c + "_rot"][:, nr] - B[c + "_rot"][:, nr]),
                     "rootPosedAxesR2MaxDevFromIdentity": mx(B[c + "_rot"][:, ri] - np.eye(3)), "rootPosedHeadR2MaxCm": mx(B[c + "_head"][:, ri]),
                     "deformedFramesCompared": [int(x) for x in A[c + "_dvFrames"]],
                     "deformedVertexMaxDiffCmPerLOD": [mx(A["%s_dv%d" % (c, i)] - B["%s_dv%d" % (c, i)]) for i in range(3)],
                     "lod0BoundsMaxDiffCm": mx(A[c + "_bounds"] - B[c + "_bounds"]),
                     "maxRadialCm": {"r1": round(float(A[c + "_radial"].max()), 4), "r2": round(float(B[c + "_radial"].max()), 4)},
                     "lod0TopZRangeCm": {"r1": [round(float(A[c + "_bounds"][:, 5].min()), 3), round(float(A[c + "_bounds"][:, 5].max()), 3)],
                                         "r2": [round(float(B[c + "_bounds"][:, 5].min()), 3), round(float(B[c + "_bounds"][:, 5].max()), 3)]},
                     "headBoneZRangeCm": {"r1": [round(float(A[c + "_headBoneZ"].min()), 3), round(float(A[c + "_headBoneZ"].max()), 3)],
                                          "r2": [round(float(B[c + "_headBoneZ"].min()), 3), round(float(B[c + "_headBoneZ"].max()), 3)]}}
def raw(p):
    t = fbx_raw.parse_fbx(p); o = fbx_raw.find(t, "Objects")[0][2]; gs = fbx_raw.props70(fbx_raw.find(t, "GlobalSettings")[0]); usf = gs["UnitScaleFactor"][-1]
    out = {"UnitScaleFactor": usf}; ids = {}
    for m in fbx_raw.find(o, "Model"):
        nm = m[1][1].split(b"\x00")[0].decode(); ids[m[1][0]] = nm
        if nm in ("Armature", "root", "pelvis"):
            p70 = fbx_raw.props70(m); g = lambda k, d: [round(float(x), 6) for x in p70.get(k, d)[-3:]]
            out[nm] = {"T": g("Lcl Translation", [0, 0, 0]), "R": g("Lcl Rotation", [0, 0, 0]), "S": g("Lcl Scaling", [1, 1, 1])}
    out["pelvisRestHeightCm"] = round(out["pelvis"]["T"][2] * usf, 4) if abs(out["pelvis"]["T"][2]) > 1e-9 else round(out["pelvis"]["T"][1] * usf, 4)
    conns = [c[1] for c in fbx_raw.find(fbx_raw.find(t, "Connections")[0][2], "C")]; rid = [k for k, v in ids.items() if v == "root"][0]
    curves = {c[1][0]: c for c in fbx_raw.find(o, "AnimationCurve")}; rc = {}
    for cn in [c for c in conns if c[0] == b"OP" and c[2] == rid]:
        for cc in [c for c in conns if c[0] == b"OP" and c[2] == cn[1] and c[1] in curves]:
            v = fbx_raw.find(curves[cc[1]][2], "KeyValueFloat")[0][1][0]; rc["%s %s" % (cn[3].decode()[4:], cc[3].decode()[-1])] = [round(min(v), 6), round(max(v), 6)]
    if rc: out["rootCurvesMinMax"] = rc
    return out
R["fbx"] = {}
for fn in ["SK_Engineer_LOD%d.fbx" % i for i in range(3)] + ["engineer_idle.fbx", "engineer_walk.fbx", "engineer_wait.fbx"]:
    R["fbx"][fn] = {"r1": raw(os.path.join(F1, fn)), "r2": raw(os.path.join(F2, fn))}
R["fbxNote"] = ("Lcl values are in file units (cm x UnitScaleFactor). The Armature Null keeps Rotation Z 180 from the -Y forward / Z up axis conversion in both "
                "revisions; Unreal's r1 import showed it cancelled by the axis conversion (top bone root, no extra bone, root rotation came only from the root bone).")
crit = {"restHeadMaxDiffCm": R["restHeadMaxDiffCm"] <= 1e-3, "restAxesNonRoot": R["restAxesMaxDiffNonRoot"] <= 1e-5, "lodVertices": max(R["lodRestVertexMaxDiffCm"]) <= 1e-3,
        "posedHeads": all(v["posedHeadMaxDiffCm"] <= 1e-3 for v in R["clips"].values()), "posedAxesNonRoot": all(v["posedAxesMaxDiffNonRoot"] <= 1e-5 for v in R["clips"].values()),
        "deformedVertices": all(max(v["deformedVertexMaxDiffCmPerLOD"]) <= 1e-3 for v in R["clips"].values()),
        "rootIdentityR2": all(v["rootPosedAxesR2MaxDevFromIdentity"] <= 1e-6 and v["rootPosedHeadR2MaxCm"] <= 1e-6 for v in R["clips"].values()),
        "fbxUnitR2": all(v["r2"]["UnitScaleFactor"] == 1.0 for v in R["fbx"].values()),
        "fbxRootR2": all(v["r2"]["root"] == {"T": [0, 0, 0], "R": [0, 0, 0], "S": [1, 1, 1]} for v in R["fbx"].values()),
        "rootCurvesR2": all(all((k.startswith("Scaling") and mm == [1.0, 1.0]) or (not k.startswith("Scaling") and mm == [0.0, 0.0]) for k, mm in v["r2"].get("rootCurvesMinMax", {}).items()) for v in R["fbx"].values())}
R["criteria"] = crit; R["pass"] = all(crit.values())
json.dump(R, open(OUTP, "w", encoding="utf-8"), indent=1); print("G006_R2COMPARE", "PASS" if R["pass"] else "FAIL", {k: v for k, v in crit.items() if not v})
