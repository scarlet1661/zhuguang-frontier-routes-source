# ART-FUT-DETAIL-01 console-shell-v1-r2 (Claude): trace named triangles of a candidate B LOD against the frozen v1 B LOD, on raw FBX values.
# The nearest-face comparison of uv_continuity.py only looks at one v1 face near the centroid; this traces the whole triangle:
#   - a 21 x 21 barycentric grid of sample points on the triangle
#   - for every sample: the true closest point on the v1 mesh (all triangles), its distance, the v1 triangle index, the v1 UV0 there
#     (barycentric) and the candidate's own UV0 at the sample; difference in texels of 2048
#   - the B maps sampled at both UVs (BaseColor / Normal / ORM, 0..255): the visual size of any difference
#   - the triangle's shape (edges, altitude, area, normal) and every v1 triangle it overlaps, with that triangle's normal and area
# Usage: python trace_faces.py <out json> <v1 fbx dir> <v1 textures dir> <label>=<candidate fbx>|<v1 lod name>|<tri index>[,<tri>...] ...
import sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
from PIL import Image
OUTP, V1, TEX = sys.argv[1:4]
def load(path):
    n = os.path.splitext(os.path.basename(path))[0]; m = model_mesh(path, n); V = np.array(m["vertices"]); T = np.array(m["polygons"])
    return V[T], np.array(m["uvs"]["UVMap"]).reshape(-1, 3, 2)
MAPS = {k: np.asarray(Image.open(os.path.join(TEX, "T_ConsoleShell_B_%s.png" % k)).convert("RGB")).astype(np.int16) for k in ("BaseColor", "Normal", "ORM")}
def texel(k, uv): x = min(max(int(uv[0] * 2048), 0), 2047); y = min(max(int((1 - uv[1]) * 2048), 0), 2047); return MAPS[k][y, x]
def closest(p, T):                                         # closest point on a triangle soup: (point, triangle index, barycentric)
    A, B, C = T[:, 0], T[:, 1], T[:, 2]; ab, ac, ap = B - A, C - A, p - A
    d1, d2 = (ab * ap).sum(1), (ac * ap).sum(1); bp = p - B; d3, d4 = (ab * bp).sum(1), (ac * bp).sum(1); cp = p - C; d5, d6 = (ab * cp).sum(1), (ac * cp).sum(1)
    va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2; den = va + vb + vc; den = np.where(np.abs(den) < 1e-30, 1e-30, den)
    w = np.stack([1 - vb / den - vc / den, vb / den, vc / den], 1)
    def put(mask, ww):
        nonlocal w; w = np.where(mask[:, None], ww, w)
    sd = lambda a, b: a / np.where(np.abs(b) < 1e-30, 1e-30, b)
    t = sd(d4 - d3, (d4 - d3) + (d5 - d6)); put((va <= 0) & (d4 - d3 >= 0) & (d5 - d6 >= 0), np.stack([0 * t, 1 - t, t], 1))
    t = sd(d2, d2 - d6); put((vb <= 0) & (d2 >= 0) & (d6 <= 0), np.stack([1 - t, 0 * t, t], 1))
    t = sd(d1, d1 - d3); put((vc <= 0) & (d1 >= 0) & (d3 <= 0), np.stack([1 - t, t, 0 * t], 1))
    one = np.ones_like(d1); zero = 0 * d1
    put((d6 >= 0) & (d5 <= d6), np.stack([zero, zero, one], 1)); put((d3 >= 0) & (d4 <= d3), np.stack([zero, one, zero], 1)); put((d1 <= 0) & (d2 <= 0), np.stack([one, zero, zero], 1))
    q = (w[:, :, None] * T).sum(1); dist = np.linalg.norm(q - p, axis=1); j = int(np.argmin(dist)); return q[j], j, w[j], float(dist[j])
def ue(p): return [round(float(x), 4) for x in np.asarray(p) * [100, -100, 100]]
def nrm(t): n = np.cross(t[1] - t[0], t[2] - t[0]); return n / max(np.linalg.norm(n), 1e-30)
out = {"method": "21x21 barycentric samples; true closest point on the whole v1 mesh of the given LOD; UV0 in texels of 2048; B maps sampled at both UVs", "traces": {}}
for spec in sys.argv[4:]:
    label, rest = spec.split("=", 1); path, v1n, idxs = rest.split("|"); CT, CU = load(path); VT, VU = load(os.path.join(V1, v1n + ".fbx"))
    for ti in [int(x) for x in idxs.split(",")]:
        t, uv = CT[ti], CU[ti]; e = [float(np.linalg.norm(t[(k + 1) % 3] - t[k]) * 1000) for k in range(3)]; area = float(np.linalg.norm(np.cross(t[1] - t[0], t[2] - t[0])) / 2 * 1e6)
        rows, hit = [], {}
        for a in range(21):
            for b in range(21 - a):
                w = np.array([a / 20, b / 20, 1 - a / 20 - b / 20]); p = (w[:, None] * t).sum(0); puv = (w[:, None] * uv).sum(0)
                q, j, wq, d = closest(p, VT); vuv = (wq[:, None] * VU[j]).sum(0)
                du = float(np.linalg.norm(puv - vuv) * 2048); dt = {k: int(np.abs(texel(k, puv) - texel(k, vuv)).max()) for k in MAPS}
                rows.append((d * 1000, du, dt)); hit[j] = hit.get(j, 0) + 1
        dist = np.array([r[0] for r in rows]); du = np.array([r[1] for r in rows])
        out["traces"]["%s tri %d" % (label, ti)] = {
            "candidateFbx": os.path.basename(path), "triangle": ti, "cornersUE": [ue(x) for x in t], "uv": uv.round(6).tolist(), "edgesMm": [round(x, 4) for x in sorted(e)],
            "areaMm2": round(area, 5), "altitudeToLongestMm": round(2 * area / max(e), 5), "normalUE": [round(float(x), 4) for x in nrm(t) * [1, -1, 1]],
            "samples": len(rows), "distToV1SurfaceMm": {"max": round(float(dist.max()), 5), "median": round(float(np.median(dist)), 5)},
            "uvDiffTexels": {"min": round(float(du.min()), 4), "median": round(float(np.median(du)), 4), "max": round(float(du.max()), 4), "samplesOver0p5": int((du > 0.5).sum())},
            "texelValueDiffMax": {k: max(r[2][k] for r in rows) for k in MAPS},
            "v1TrianglesTouched": [{"index": int(j), "samples": n, "areaMm2": round(float(np.linalg.norm(np.cross(VT[j][1] - VT[j][0], VT[j][2] - VT[j][0])) / 2 * 1e6), 4),
                                    "normalUE": [round(float(x), 4) for x in nrm(VT[j]) * [1, -1, 1]], "uv": VU[j].round(6).tolist()} for j, n in sorted(hit.items(), key=lambda kv: -kv[1])]}
        r = out["traces"]["%s tri %d" % (label, ti)]
        print("TRACE", label, ti, "area", r["areaMm2"], "alt", r["altitudeToLongestMm"], "edges", r["edgesMm"], "dist", r["distToV1SurfaceMm"], "uvDiff", r["uvDiffTexels"], "texelDiff", r["texelValueDiffMax"],
              "v1 tris", [(x["index"], x["samples"]) for x in r["v1TrianglesTouched"]])
json.dump(out, open(OUTP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
