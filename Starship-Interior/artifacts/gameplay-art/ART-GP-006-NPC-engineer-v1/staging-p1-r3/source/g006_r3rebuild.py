# ART-GP-006-NPC engineer v1 r3 (Claude, MAIN216 E216-01): does the patched generator (g006_model.py -> g006_weights.py) reproduce the delivered
# r3 weights? Reads a fresh g006_model.py build (metres, the r1 chain before g006_cm.py) and compares its three LODs with the r3 dump: same
# vertex count / order / loops, positions in UE cm, and the per-bone weights. Read-only.
# Usage: blender -b <rebuild/blend/Engineer_model.blend> --python g006_r3rebuild.py -- <dump_r3.npz> <out json>
import bpy, sys, json
import numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]; D = np.load(argv[0]); OUTP = argv[1]; NB = list(D["bones"]); UEC = np.array([1.0, -1.0, 1.0]) * float(D["cmPerUnit"])
OUT = {"note": "fresh g006_model.py build (metre scene, x100 to UE cm) against the delivered r3 source", "lods": {}}
for i in range(3):
    o = bpy.data.objects["SK_Engineer_LOD%d" % i]; me = o.data; n = len(me.vertices)
    co = np.zeros(n * 3); me.vertices.foreach_get("co", co); P = co.reshape(-1, 3) * [100.0, -100.0, 100.0]
    lv = np.zeros(len(me.loops), np.int64); me.loops.foreach_get("vertex_index", lv)
    W = np.zeros((n, len(NB))); gi = {g.index: NB.index(g.name) for g in o.vertex_groups}
    for v in me.vertices:
        for g in v.groups: W[v.index, gi[g.group]] = g.weight
    same = n == len(D["v%d" % i]) and np.array_equal(lv, D["loopV%d" % i])
    r = {"vertices": n, "sameVertexCountAndLoops": bool(same)}
    if same:
        Pr = D["v%d" % i].astype(np.float64) * UEC; Wr = D["w%d" % i].astype(np.float64); d = np.abs(W - Wr).max(1)
        r.update({"positionMaxDiffCm": round(float(np.abs(P - Pr).max()), 6), "weightMaxAbsDiff": float(d.max()), "verticesWeightDiffOver1e-3": int((d > 1e-3).sum()),
                  "influenceSetsEqual": int(((W > 0) == (Wr > 0)).all(1).sum())})
    OUT["lods"][o.name] = r; print("G006_R3REBUILD", o.name, r, flush=True)
OUT["pass"] = all(v["sameVertexCountAndLoops"] and v["weightMaxAbsDiff"] < 1e-3 for v in OUT["lods"].values())
json.dump(OUT, open(OUTP, "w", encoding="utf-8"), indent=1); print("G006_R3REBUILD", "PASS" if OUT["pass"] else "FAIL", flush=True)
