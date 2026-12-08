# ART-FUT-DETAIL-01 console-shell-v1-r2 (Claude): pair a candidate triangle with its v1 counterpart and test UV consistency directly.
# The counterpart is the v1 triangle (same LOD) with the most shared corner positions, ties broken by normal agreement. Then the v1
# triangle's own position -> UV0 map (affine on its plane, which is exactly how a planar chart projects) is applied to the candidate's
# corners (projected onto the v1 plane): if those UVs equal the candidate's UVs, both use the same chart and the same placement.
# Usage: python pair_faces.py <out json> <v1 fbx dir> <label>=<candidate fbx>|<v1 lod name>|<tri>[,<tri>...] ...
import sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
OUTP, V1 = sys.argv[1:3]
def load(path):
    n = os.path.splitext(os.path.basename(path))[0]; m = model_mesh(path, n); V = np.array(m["vertices"]); T = np.array(m["polygons"])
    return V[T], np.array(m["uvs"]["UVMap"]).reshape(-1, 3, 2)
def nrm(t): n = np.cross(t[1] - t[0], t[2] - t[0]); return n / max(np.linalg.norm(n), 1e-30)
def affine_uv(t, uv, p):                                  # UV of point p through triangle t's plane map (barycentric, extrapolated)
    n = nrm(t); p = p - n * ((p - t[0]) @ n); v0, v1, v2 = t[1] - t[0], t[2] - t[0], p - t[0]
    d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; den = d00 * d11 - d01 * d01
    w1 = (d11 * d20 - d01 * d21) / den; w2 = (d00 * d21 - d01 * d20) / den; return (1 - w1 - w2) * uv[0] + w1 * uv[1] + w2 * uv[2]
out = {"method": "counterpart = v1 triangle sharing most corners (1e-6 m), then normal; candidate corners mapped through the counterpart's plane UV map", "pairs": {}}
for spec in sys.argv[3:]:
    label, rest = spec.split("=", 1); path, v1n, idxs = rest.split("|"); CT, CU = load(path); VT, VU = load(os.path.join(V1, v1n + ".fbx"))
    for ti in [int(x) for x in idxs.split(",")]:
        t, uv, n = CT[ti], CU[ti], nrm(CT[ti])
        shared = np.array([sum(1 for p in t if np.min(np.linalg.norm(VT[j] - p, axis=1)) < 1e-6) for j in range(len(VT))])
        align = np.array([float(nrm(VT[j]) @ n) for j in range(len(VT))])
        j = int(max(range(len(VT)), key=lambda k: (shared[k], align[k])))
        moved = [round(float(np.min(np.linalg.norm(VT[j] - p, axis=1)) * 1000), 5) for p in t]
        pred = np.array([affine_uv(VT[j], VU[j], p) for p in t]); du = np.linalg.norm(pred - uv, axis=1) * 2048
        out["pairs"]["%s tri %d" % (label, ti)] = {"candidateTri": ti, "v1Tri": j, "sharedCorners": int(shared[j]), "cornerDistanceToV1CornersMm": moved,
                                                   "normalAngleDeg": round(float(np.degrees(np.arccos(min(1.0, align[j])))), 4),
                                                   "candidateUV": uv.round(6).tolist(), "v1MapAtCandidateCornersUV": pred.round(6).tolist(), "cornerUvDiffTexels": du.round(4).tolist()}
        print("PAIR", label, ti, "<-> v1", j, "shared", int(shared[j]), "corner shift mm", moved, "angle", round(float(np.degrees(np.arccos(min(1.0, align[j])))), 4), "corner UV diff texels", du.round(4).tolist())
json.dump(out, open(OUTP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
