# ART-FUT-DETAIL-01 console-shell-v1 (Claude): READ-ONLY CPU pre-analysis of LOD switching for the frozen v1 package (MAIN-195 note:
# "check seam / tangent-normal continuity at LOD transitions"). Reads staging/ only; writes one JSON next to this script. No resource is
# changed or rebuilt; this is an expectation for Codex's native comparison, not a native or GPU result.
#   1. geometric jump between consecutive LODs (both directions; vertices, edge midpoints, centroids) and the distance at which it falls
#      under one pixel at 1080p, horizontal FOV 76 degrees (the seat camera of ArtRequests)
#   2. UV0 agreement: flat LOD1 / LOD2 triangles vs the coplanar LOD0 triangle under the same point, in texels of the 2048 set
#   3. what is left of the 9 panel seams on LOD2 (no groove geometry): B texture contrast on the groove line vs 1 cm beside it
# Usage: python lod_continuity.py <staging dir> <out json>
import sys, os, json, math
import numpy as np
ST, OUTP = sys.argv[1], sys.argv[2]; sys.path.insert(0, os.path.join(ST, "source")); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
from PIL import Image
def load(n): m = model_mesh(os.path.join(ST, "fbx", n + ".fbx"), n); V = np.array(m["vertices"]); T = np.array(m["polygons"]); return V[T], np.array(m["uvs"]["UVMap"]).reshape(-1, 3, 2)
L = {k: load("SM_ConsoleShell_B_" + k) for k in ("LOD0", "LOD1", "LOD2")}
def closest(P, T, chunk=256):                             # distance from points to a triangle soup (Ericson), chunked
    out = np.empty(len(P))
    for s in range(0, len(P), chunk):
        p = P[s:s + chunk, None, :]; A, B, C = T[None, :, 0], T[None, :, 1], T[None, :, 2]; ab, ac = B - A, C - A
        ap, bp, cp = p - A, p - B, p - C; d1, d2 = (ab * ap).sum(-1), (ac * ap).sum(-1); d3, d4 = (ab * bp).sum(-1), (ac * bp).sum(-1); d5, d6 = (ab * cp).sum(-1), (ac * cp).sum(-1)
        va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2; den = np.where(np.abs(va + vb + vc) < 1e-30, 1e-30, va + vb + vc)
        q = A + ab * (vb / den)[..., None] + ac * (vc / den)[..., None]
        sd = lambda a, b: a / np.where(np.abs(b) < 1e-30, 1e-30, b)
        q = np.where(((va <= 0) & (d4 - d3 >= 0) & (d5 - d6 >= 0))[..., None], B + (C - B) * sd(d4 - d3, (d4 - d3) + (d5 - d6))[..., None], q)
        q = np.where(((vb <= 0) & (d2 >= 0) & (d6 <= 0))[..., None], A + ac * sd(d2, d2 - d6)[..., None], q)
        q = np.where(((vc <= 0) & (d1 >= 0) & (d3 <= 0))[..., None], A + ab * sd(d1, d1 - d3)[..., None], q)
        q = np.where(((d6 >= 0) & (d5 <= d6))[..., None], np.broadcast_to(C, q.shape), q); q = np.where(((d3 >= 0) & (d4 <= d3))[..., None], np.broadcast_to(B, q.shape), q)
        q = np.where(((d1 <= 0) & (d2 <= 0))[..., None], np.broadcast_to(A, q.shape), q); out[s:s + chunk] = np.linalg.norm(q - p, axis=2).min(1)
    return out
def samples(T): return np.unique(np.concatenate([T.reshape(-1, 3), T.mean(1), (T[:, 0] + T[:, 1]) / 2, (T[:, 1] + T[:, 2]) / 2, (T[:, 2] + T[:, 0]) / 2]), axis=0)
PX_RAD = math.radians(76.0) / 1920                          # one pixel at 1080p, horizontal FOV 76
REP = {"method": __doc__ if __doc__ else "see header", "pixelModel": "1080p, horizontal FOV 76 deg: 1 px = distance x %.3g" % math.tan(PX_RAD), "jumps": {}}
for a, b in (("LOD0", "LOD1"), ("LOD1", "LOD0"), ("LOD1", "LOD2"), ("LOD2", "LOD1"), ("LOD0", "LOD2"), ("LOD2", "LOD0")):
    S = samples(L[a][0]); d = closest(S, L[b][0]) * 100; i = int(np.argmax(d))
    REP["jumps"]["%s->%s" % (a, b)] = {"samples": len(S), "maxCm": round(float(d.max()), 4), "p99Cm": round(float(np.percentile(d, 99)), 4),
                                         "maxAtUE": [round(float(x), 2) for x in S[i] * [100, -100, 100]],
                                         "subPixelBeyondCm": round(float(d.max()) / math.tan(PX_RAD), 0)}
# UV0 agreement on flat triangles: LOD1 / LOD2 centroid vs the coplanar LOD0 triangle containing it
T0, U0 = L["LOD0"]; n0 = np.cross(T0[:, 1] - T0[:, 0], T0[:, 2] - T0[:, 0]); a0 = np.linalg.norm(n0, axis=1); n0 = n0 / np.maximum(a0, 1e-30)[:, None]
REP["uvAgreement"] = {}
for k in ("LOD1", "LOD2"):
    T, U = L[k]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n = n / np.maximum(np.linalg.norm(n, axis=1), 1e-30)[:, None]; diffs = []
    for i in range(len(T)):
        c = T[i].mean(0); cand = np.where(((n0 @ n[i]) > 0.999999) & (np.abs(((c - T0[:, 0]) * n0).sum(1)) < 1e-6) & (a0 > 1e-12))[0]
        for j in cand:
            A, B, C = T0[j]; v0, v1, v2 = B - A, C - A, c - A; d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
            den = d00 * d11 - d01 * d01; w1 = (d11 * d20 - d01 * d21) / den; w2 = (d00 * d21 - d01 * d20) / den; w0 = 1 - w1 - w2
            if min(w0, w1, w2) >= -1e-9:
                diffs.append(np.linalg.norm((w0 * U0[j, 0] + w1 * U0[j, 1] + w2 * U0[j, 2]) - U[i].mean(0)) * 2048); break
    diffs = np.array(diffs); REP["uvAgreement"][k] = {"flatTrianglesMatched": len(diffs), "of": len(T), "maxTexels": round(float(diffs.max()), 4) if len(diffs) else None}
# seams on LOD2: sample the B maps at the groove centre line and 1 cm beside it, through LOD2's own UVs
TEX = {k: np.asarray(Image.open(os.path.join(ST, "textures", "T_ConsoleShell_B_%s.png" % k)).convert("RGB")).astype(float) / 255 for k in ("BaseColor", "Normal", "ORM")}
grooves = json.load(open(os.path.join(ST, "data", "build-report.json"), encoding="utf-8"))["grooves"]
T2, U2 = L["LOD2"]
def uv_at(p):                                             # p in file metres; LOD2 triangle containing it (on the surface)
    for j in range(len(T2)):
        A, B, C = T2[j]; nn = np.cross(B - A, C - A); ln = np.linalg.norm(nn)
        if ln < 1e-12 or abs((p - A) @ (nn / ln)) > 1e-5: continue
        v0, v1, v2 = B - A, C - A, p - A; d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; den = d00 * d11 - d01 * d01
        w1 = (d11 * d20 - d01 * d21) / den; w2 = (d00 * d21 - d01 * d20) / den; w0 = 1 - w1 - w2
        if min(w0, w1, w2) >= -1e-9: return w0 * U2[j, 0] + w1 * U2[j, 1] + w2 * U2[j, 2]
    return None
def px(k, uv): x, y = int(uv[0] * 2048), int((1 - uv[1]) * 2048); return TEX[k][min(max(y, 0), 2047), min(max(x, 0), 2047)]
def F(ue): return np.array([ue[0] / 100, -ue[1] / 100, ue[2] / 100])
REP["lod2Seams"] = []
for g in grooves:
    a, b = F(g["fromUE"]), F(g["toUE"]); t = (b - a) / np.linalg.norm(b - a)
    nrm = {"front": np.array([-1.0, 0, 0]), "centre": np.array([-1.0, 0, 0]), "sideL": np.array([0, 1.0, 0]), "sideR": np.array([0, -1.0, 0])}[g["plane"]]
    side = np.cross(nrm, t); on, off = [], []
    for f in np.linspace(0.1, 0.9, 9):
        p = a + (b - a) * f; u1, u2 = uv_at(p), uv_at(p + side * 0.01)
        if u1 is None or u2 is None: continue
        on.append((0.2126 * px("BaseColor", u1) @ [1, 0, 0] + 0.7152 * px("BaseColor", u1)[1] + 0.0722 * px("BaseColor", u1)[2], px("ORM", u1)[0], np.degrees(np.arccos(np.clip((px("Normal", u1) * 2 - 1)[2], -1, 1)))))
        off.append((0.2126 * px("BaseColor", u2)[0] + 0.7152 * px("BaseColor", u2)[1] + 0.0722 * px("BaseColor", u2)[2], px("ORM", u2)[0], np.degrees(np.arccos(np.clip((px("Normal", u2) * 2 - 1)[2], -1, 1)))))
    on, off = np.array(on), np.array(off)
    REP["lod2Seams"].append({"id": g["id"], "samples": len(on), "lumaOnLine": round(float(on[:, 0].mean()), 4), "lumaBeside": round(float(off[:, 0].mean()), 4),
                             "aoOnLine": round(float(on[:, 1].mean()), 4), "aoBeside": round(float(off[:, 1].mean()), 4),
                             "normalTiltDegOnLine": round(float(on[:, 2].mean()), 2), "normalTiltDegBeside": round(float(off[:, 2].mean()), 2)})
REP["method"] = "read-only; see script header"
json.dump(REP, open(OUTP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(REP, ensure_ascii=False, indent=1))
