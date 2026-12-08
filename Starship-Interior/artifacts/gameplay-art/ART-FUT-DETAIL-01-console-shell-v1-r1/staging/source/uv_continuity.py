# ART-FUT-DETAIL-01 console-shell-v1-r1 (Claude): UV0 continuity between the r1 meshes and the frozen v1 B meshes, on the raw FBX values.
# r1 reuses the v1 texture set unchanged, which is only valid if every r1 surface point keeps the UV0 that v1 gave the same point. For each
# r1 triangle the centroid is located on a v1 triangle (v1 LOD0, LOD1 or LOD2) that is parallel (normal dot > 0.9999) and holds the point
# (plane distance <= 2e-5 m, inside with barycentric tolerance); the UV0 at that point is compared with the r1 UV0 (in texels of 2048).
# Usage: python uv_continuity.py <out json> <v1 fbx dir> <r1 fbx dir>
import sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
OUTP, V1, R1 = sys.argv[1:4]
def load(d, n):
    m = model_mesh(os.path.join(d, n + ".fbx"), n); V = np.array(m["vertices"]); T = np.array(m["polygons"]); TR = V[T]
    return TR, np.array(m["uvs"]["UVMap"]).reshape(-1, 3, 2)
REF = [load(V1, "SM_ConsoleShell_B_" + k) for k in ("LOD0", "LOD1", "LOD2")]
RT = np.concatenate([r[0] for r in REF]); RU = np.concatenate([r[1] for r in REF])
RN = np.cross(RT[:, 1] - RT[:, 0], RT[:, 2] - RT[:, 0]); RA = np.linalg.norm(RN, axis=1); RN = RN / np.maximum(RA, 1e-30)[:, None]
out = {"method": "centroid of each r1 triangle located on a parallel v1 B triangle (LOD0 / LOD1 / LOD2); UV0 difference in texels at 2048", "meshes": {}}
for k in ("LOD0", "LOD1"):
    T, U = load(R1, "SM_ConsoleShell_B_" + k); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n = n / np.maximum(np.linalg.norm(n, axis=1), 1e-30)[:, None]
    diffs, unmatched = [], []
    for i in range(len(T)):
        c = T[i].mean(0); cand = np.where(((RN @ n[i]) > 0.9999) & (np.abs(((c - RT[:, 0]) * RN).sum(1)) <= 2e-5) & (RA > 1e-14))[0]; best = None
        for j in cand:
            A, B, C = RT[j]; v0, v1, v2 = B - A, C - A, c - A; d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
            den = d00 * d11 - d01 * d01
            if abs(den) < 1e-30: continue
            w1 = (d11 * d20 - d01 * d21) / den; w2 = (d00 * d21 - d01 * d20) / den; w0 = 1 - w1 - w2
            if min(w0, w1, w2) >= -1e-6:
                dd = np.linalg.norm((w0 * RU[j, 0] + w1 * RU[j, 1] + w2 * RU[j, 2]) - U[i].mean(0)) * 2048
                best = dd if best is None else min(best, dd)
        if best is None:                                  # no exactly parallel v1 face (needle whose vertex moved <= 0.1 mm): nearest v1 face with normal > 0.99
            ok = np.where(((RN @ n[i]) > 0.99) & (RA > 1e-14))[0]; dist = np.abs(((c - RT[ok, 0]) * RN[ok]).sum(1)) + np.linalg.norm(RT[ok].mean(1) - c, axis=1) * 0
            near = ok[np.argsort(np.linalg.norm(RT[ok].mean(1) - c, axis=1))[:40]]; fb = None
            for j in near:
                A, B, C = RT[j]; nn = RN[j]; p = c - nn * ((c - A) @ nn); v0, v1, v2 = B - A, C - A, p - A
                d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; den = d00 * d11 - d01 * d01
                if abs(den) < 1e-30: continue
                w1 = (d11 * d20 - d01 * d21) / den; w2 = (d00 * d21 - d01 * d20) / den; w0 = 1 - w1 - w2
                if min(w0, w1, w2) >= -1e-2: fb = np.linalg.norm((w0 * RU[j, 0] + w1 * RU[j, 1] + w2 * RU[j, 2]) - U[i].mean(0)) * 2048; break
            unmatched.append({"tri": i, "centreUE": [round(float(x), 3) for x in c * [100, -100, 100]], "areaMm2": round(float(np.linalg.norm(np.cross(T[i, 1] - T[i, 0], T[i, 2] - T[i, 0])) / 2 * 1e6), 4),
                              "nearestV1DiffTexels": None if fb is None else round(float(fb), 4)})
        else: diffs.append(best)
    d = np.array(diffs); fbd = [u["nearestV1DiffTexels"] for u in unmatched if u["nearestV1DiffTexels"] is not None]
    out["meshes"][k] = {"triangles": len(T), "matched": len(d), "maxTexels": round(float(d.max()), 4), "p99Texels": round(float(np.percentile(d, 99)), 4),
                        "over0p5Texel": int((d > 0.5).sum()), "unmatched": unmatched, "unmatchedNearestMaxTexels": round(max(fbd), 4) if fbd else None}
    print("UVCONT", k, len(T), "matched", len(d), "max", round(float(d.max()), 4), "texels; >0.5 texel", int((d > 0.5).sum()), "unmatched", len(unmatched),
          "nearest-fallback max", out["meshes"][k]["unmatchedNearestMaxTexels"], "no fallback", sum(1 for u in unmatched if u["nearestV1DiffTexels"] is None))
json.dump(out, open(OUTP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
