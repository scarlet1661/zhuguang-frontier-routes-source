# ART-FUT-DETAIL-02 display shells (Claude): read-only checks of the exported FBX of one shell batch (P1 centre / P2 left) on raw file values
# (float64, no Blender), against the contract. Derived from p1_check.py of the delivered staging-p1 (frozen there); same rules:
#   pivot       each FBX model has the batch_000 transform of its source part (no translation, same Lcl Rotation); vertices are relative
#               to the contract origin, so origin + vertices must land inside the part's own box
#   envelope    every vertex inside the part's own original box; 0.05 cm is the export limit, the design target is 0
#   display     (a) no candidate vertex in front of the screen face (n > -0.35 cm in the screen frame) inside the face rectangle (+-FA / +-FU),
#               (b) eye (725, 0, 187) -> 21 x 11 points of the batch's text rectangle (instrument0 / instrument1): no candidate triangle hit,
#               (c) the screen face corners / edge midpoints are not inside any candidate solid
#   topology    closed, consistent winding, no non-manifold edge; degenerate-removal reproduction, micro < 0.01 mm^2, slivers > 1000
#   normals     no zero normal; corner normals within the part's smoothing angle of their face
#   UV          UVMap inside 0..1 and inside the batch's half of atlas A (P1 u <= 0.5, P2 u >= 0.5); LOD0 islands do not overlap; density
#   contacts    every candidate against the other candidates of the batch, the screen face and the originals around: surface-to-surface
#               distance, vertices inside, edge crossings, beside the same numbers for the original part (inherited vs new)
#   coplanar    LOD0 candidates against each other, the screen face and the originals around: parallel 0.5 deg, 0.005 cm, overlap > 1 mm^2 fails
#   LOD / budget triangles per LOD against the batch share and the suite budget; largest LODn <-> LOD0 surface distance
# Usage: python shell_check.py <Starship-Unreal-Lab dir> <fbx_raw dir> <fbx dir> <out json> <P1|P2>
import sys, os, json, math, glob
import numpy as np
LAB, FBXRAW, KIT, OUTP, BATCH = sys.argv[1:6]
sys.path.insert(0, FBXRAW); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
CFG = {"P1": {"group": "P1_centre_display_shell", "plane": 0, "face": "part_00088", "FA": 65.0, "FU": 32.5, "H0": 0.0},
       "P2": {"group": "P2_left_display_shell", "plane": 1, "face": "part_00121", "FA": 33.5, "FU": 17.0, "H0": 0.5}}[BATCH]
SD = os.path.join(LAB, "SourceData"); CON = json.load(open(os.path.join(LAB, "Docs", "ArtContracts", "ART-FUT-DETAIL-02-cockpit-equipment.json"), encoding="utf-8"))
REF = {p["id"]: p for p in CON["referenceParts"] + CON["protectedParts"]}; BYNAME = {REF[p]["name"]: p for p in CON["groups"][CFG["group"]]}
MAN = json.load(open(os.path.join(SD, "import-manifest.json"), encoding="utf-8")); PARTS = {p["id"]: p for p in MAN["parts"]}
T0 = CON["displayTextPlanes"][CFG["plane"]]; S = np.array(T0["position"]); N = np.array(T0["normal"]); U = np.array(T0["up"])
A = np.array([0.0, 1.0, 0.0]) if BATCH == "P1" else np.cross(N, U) / np.linalg.norm(np.cross(N, U)); H0 = CFG["H0"]
EYE = np.array(CON["camera"]["seatedEyeCm"], float); FAIL = []; SMOOTH = {"Housing": 35, "Bezel": 35, "Hood": 35}
def src(pid):
    p = PARTS[pid]; m = model_mesh(os.path.join(SD, "FBX", p["fbx"]), pid); return np.array(m["vertices"], float) * [100, -100, 100] + p["origin"], np.array(m["polygons"], int), m
def closest_on_tris(P, TR, arg=False):                     # min distance per point (or the index of the nearest triangle)
    out = []
    for i in range(0, len(P), 256):
        Q = P[i:i + 256]; A_, Bv, C = TR[None, :, 0], TR[None, :, 1], TR[None, :, 2]; p = Q[:, None, :]
        ab, ac, ap = Bv - A_, C - A_, p - A_; d1, d2 = (ab * ap).sum(-1), (ac * ap).sum(-1)
        bp = p - Bv; d3, d4 = (ab * bp).sum(-1), (ac * bp).sum(-1); cp = p - C; d5, d6 = (ab * cp).sum(-1), (ac * cp).sum(-1)
        va = d3 * d6 - d5 * d4; vb = d5 * d2 - d1 * d6; vc = d1 * d4 - d3 * d2
        den = va + vb + vc; den = np.where(np.abs(den) < 1e-30, 1e-30, den); v = vb / den; w = vc / den
        q = A_ + ab * v[..., None] + ac * w[..., None]
        def safe(n, d): return np.where(np.abs(d) < 1e-30, 0, n / np.where(np.abs(d) < 1e-30, 1, d))
        for mask, val in (((va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0), Bv + (C - Bv) * safe(d4 - d3, (d4 - d3) + (d5 - d6))[..., None]),
                          ((vb <= 0) & (d2 >= 0) & (d6 <= 0), A_ + ac * safe(d2, d2 - d6)[..., None]), ((vc <= 0) & (d1 >= 0) & (d3 <= 0), A_ + ab * safe(d1, d1 - d3)[..., None]),
                          ((d6 >= 0) & (d5 <= d6), np.broadcast_to(C, q.shape)), ((d3 >= 0) & (d4 <= d3), np.broadcast_to(Bv, q.shape)), ((d1 <= 0) & (d2 <= 0), np.broadcast_to(A_, q.shape))):
            q = np.where(mask[..., None], val, q)
        dd = np.linalg.norm(q - p, axis=2); out.append(dd.argmin(1) if arg else dd.min(1))
    return np.concatenate(out)
def winding(P, TR):
    out = []
    for i in range(0, len(P), 256):
        Q = P[i:i + 256]; a, b, c = (TR[None, :, k, :] - Q[:, None, :] for k in range(3)); la, lb, lc = (np.linalg.norm(x, axis=2) for x in (a, b, c))
        det = np.einsum("ijk,ijk->ij", a, np.cross(b, c)); div = la * lb * lc + np.einsum("ijk,ijk->ij", a, b) * lc + np.einsum("ijk,ijk->ij", b, c) * la + np.einsum("ijk,ijk->ij", c, a) * lb
        out.append(np.abs((2 * np.arctan2(det, div)).sum(1) / (4 * math.pi)))
    return np.concatenate(out)
def seg_hit(o, d, TR):
    e1, e2 = TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]; pv = np.cross(d, e2); det = (e1 * pv).sum(1); ok = np.abs(det) > 1e-12
    inv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = o - TR[:, 0]; u = (tv * pv).sum(1) * inv; qv = np.cross(tv, e1); v = (qv * d[None]).sum(1) * inv
    t = (e2 * qv).sum(1) * inv; return bool((ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-6) & (t < 1 - 1e-6)).any())
def topo(V, T):
    key = {}; Wi = np.array([key.setdefault(tuple(np.round(v, 5)), len(key)) for v in V]); TT = Wi[T]; und, dire = {}, {}
    for t in TT:
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            und[(min(a, b), max(a, b))] = und.get((min(a, b), max(a, b)), 0) + 1; dire[(a, b)] = dire.get((a, b), 0) + 1
    return {"open": sum(1 for c in und.values() if c == 1), "nonManifold": sum(1 for c in und.values() if c > 2), "inconsistentWinding": sum(1 for c in dire.values() if c > 1)}
def tri_stats(TR):
    c = np.cross(TR[:, 1] - TR[:, 2], TR[:, 0] - TR[:, 2]); area = np.linalg.norm(c, axis=1) / 2
    L = np.linalg.norm(TR - np.roll(TR, -1, axis=1), axis=2).max(1); asp = L * L / (2 * np.maximum(area, 1e-30))
    TRf = TR.astype(np.float32); cf = np.cross(TRf[:, 1] - TRf[:, 2], TRf[:, 0] - TRf[:, 2]).astype(np.float64); c2f = (cf ** 2).sum(1)
    return {"minAreaMm2": round(float(area.min() * 100), 5), "microBelow001mm2": int((area * 100 < 0.01).sum()), "aspectOver1000": int((asp > 1000).sum()),
            "maxAspect": round(float(asp.max()), 1), "dropSimulated": int((c2f < 1e-8).sum())}
def normals_check(m, T, lim):
    Vf = np.array(m["vertices"], float); TR = Vf[T]; Nn = np.array(next(iter(m["normals"].values()))).reshape(-1, 3, 3); ln = np.linalg.norm(Nn, axis=2)
    fn = np.cross(TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-30)
    dev = np.degrees(np.arccos(np.clip(np.einsum("tij,tj->ti", Nn / np.maximum(ln[..., None], 1e-30), fn), -1, 1)))
    return {"zeroNormals": int((ln < 1e-6).sum()), "maxCornerToFaceDeg": round(float(dev.max()), 3), "cornersOverLimit": int((dev > lim + 0.01).sum()), "limitDeg": lim}
def raster(uvs, res):
    grid = np.zeros((res, res), np.int16)
    for t in uvs * res:
        lo = np.clip(np.floor(t.min(0)).astype(int), 0, res - 1); hi = np.clip(np.ceil(t.max(0)).astype(int), 0, res)
        xs, ys = np.meshgrid(np.arange(lo[0], hi[0]) + 0.5, np.arange(lo[1], hi[1]) + 0.5); P = np.stack([xs.ravel(), ys.ravel()], 1)
        if not len(P): continue
        a, b, c = t; den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-12: continue
        w0 = ((b[1] - c[1]) * (P[:, 0] - c[0]) + (c[0] - b[0]) * (P[:, 1] - c[1])) / den; w1 = ((c[1] - a[1]) * (P[:, 0] - c[0]) + (a[0] - c[0]) * (P[:, 1] - c[1])) / den
        ins = (w0 > 1e-4) & (w1 > 1e-4) & (1 - w0 - w1 > 1e-4); Q = P[ins].astype(int); grid[Q[:, 1], Q[:, 0]] += 1
    return grid
def coplanar(TA, TB, tol_d=0.005, tol_n=math.cos(math.radians(0.5))):
    def nrm(TR): n = np.cross(TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-30)
    nA, nB = nrm(TA), nrm(TB); out = []; loB, hiB = TB.min(1), TB.max(1)
    for i in range(len(TA)):
        lo, hi = TA[i].min(0), TA[i].max(0)
        cand = np.where((np.abs(nB @ nA[i]) > tol_n) & (np.abs(((TB[:, 0] - TA[i, 0]) * nA[i]).sum(1)) < tol_d) & (loB <= hi + tol_d).all(1) & (hiB >= lo - tol_d).all(1))[0]
        if not len(cand): continue
        n = nA[i]; u = np.cross(n, [0, 0, 1] if abs(n[2]) < 0.9 else [1, 0, 0]); u /= np.linalg.norm(u); w = np.cross(n, u)
        Pp = [(p @ u, p @ w) for p in TA[i]]
        if (Pp[1][0] - Pp[0][0]) * (Pp[2][1] - Pp[0][1]) - (Pp[1][1] - Pp[0][1]) * (Pp[2][0] - Pp[0][0]) < 0: Pp = Pp[::-1]
        for j in cand:
            poly = [(p @ u, p @ w) for p in TB[j]]
            for k in range(3):
                a, b = Pp[k], Pp[(k + 1) % 3]; inp, poly = poly, []
                side = lambda q: (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])
                for s in range(len(inp)):
                    c, d = inp[s], inp[(s + 1) % len(inp)]; sc, sd = side(c), side(d)
                    if sc >= 0: poly.append(c)
                    if (sc >= 0) != (sd >= 0): t = sc / (sc - sd); poly.append((c[0] + t * (d[0] - c[0]), c[1] + t * (d[1] - c[1])))
                if not poly: break
            if len(poly) >= 3:
                ar = 0.5 * abs(sum(poly[q][0] * poly[q - 1][1] - poly[q - 1][0] * poly[q][1] for q in range(len(poly)))) * 100
                if ar > 0.01: out.append({"areaMm2": round(ar, 4), "centreCm": [round(float(x), 2) for x in TA[i].mean(0)]})
    return out
# ---- load candidates
REP = {"method": "see the header of shell_check.py", "batch": BATCH, "files": {}}; K = {}
def lclT(m): return {k: [round(float(x), 4) for x in m["lcl"].get(k, [0, 0, 0] if k != "Lcl Scaling" else [1, 1, 1])] for k in ("Lcl Translation", "Lcl Rotation", "Lcl Scaling")}
batch_lcl = {pid: lclT(src(pid)[2]) for pid in BYNAME.values()}
for f in sorted(glob.glob(os.path.join(KIT, "*.fbx"))):
    name = os.path.splitext(os.path.basename(f))[0]; srcname = "_".join(name.split("_")[2:4]); role = name.split("_")[4]; lod = int(name[-1]); pid = BYNAME[srcname]
    m = model_mesh(f, name); Vf = np.array(m["vertices"], float); V = Vf * [100, -100, 100] + REF[pid]["origin"]; T = np.array(m["polygons"], int); TR = V[T]
    r = {"part": pid, "sourceId": REF[pid]["sourceId"], "role": role, "lod": lod, "triangles": len(T), "materials": m["materials"], "uvLayers": list(m["uvs"]),
         "lcl": lclT(m), "batchLcl": batch_lcl[pid], "lclSameAsBatch": lclT(m) == batch_lcl[pid]}
    r.update(topo(V, T)); r.update(tri_stats(TR)); r["normals"] = normals_check(m, T, SMOOTH.get(role, 50))
    lo, hi = np.array(REF[pid]["boundsMin"]), np.array(REF[pid]["boundsMax"]); exc = float(max((lo - V.min(0)).max(), (V.max(0) - hi).max(), 0)); r["outsideOwnBoxCm"] = round(exc, 4)
    uv = np.array(m["uvs"]["UVMap"]).reshape(-1, 3, 2); r["uvOutside01"] = int(((uv < -1e-6) | (uv > 1 + 1e-6)).any(axis=(1, 2)).sum()); r["uvOutsideOwnHalf"] = int(((uv[..., 0] > H0 + 0.5 + 1e-6) | (uv[..., 0] < H0 - 1e-6)).any(1).sum())
    a3 = np.linalg.norm(np.cross(TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]), axis=1) / 2; e1, e2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]; au = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 2 * 2048 * 2048
    ok = a3 > 0.05; dens = np.sqrt(au[ok] / a3[ok]); r["texelDensityPxPerCm2048"] = {"min": round(float(dens.min()), 2), "median": round(float(np.median(dens)), 2), "max": round(float(dens.max()), 2)}
    if lod == 0:
        J = np.stack([e1, e2], 2); g3 =np.stack([TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]], 2)[ok]
        # anisotropy of the UV map per triangle: singular values of (3D edge frame -> UV), square texels -> 1
        Q, R_ = np.linalg.qr(g3); M = np.einsum("tij,tjk->tik", J[ok], np.linalg.inv(R_)); s2 = np.linalg.svd(M, compute_uv=False); ani = s2[:, 0] / np.maximum(s2[:, 1], 1e-30)
        r["uvAnisotropy"] = {"median": round(float(np.median(ani)), 3), "p99": round(float(np.percentile(ani, 99)), 3), "max": round(float(ani.max()), 3)}
        TR0, D0 = TR, np.sqrt(au / np.maximum(a3, 1e-30))   # per LOD0 triangle (unseen faces carry a quarter of the density on purpose)
        vis = D0 > 0.6 * np.median(D0[ok]); r["texelDensitySeenFacesPxPerCm2048"] = round(float(np.median(D0[ok & vis])), 2)
        r["texelDensityUnseenFacesPxPerCm2048"] = round(float(np.median(D0[ok & ~vis])), 2) if (ok & ~vis).any() else None
    else:                                                   # LOD UVs against the density of the nearest LOD0 triangle: shrunk far triangles (ratio < 0.05) apart
        rat = dens / D0[closest_on_tris(TR[ok].mean(1), TR0, arg=True)]; w = a3[ok]; shr = rat < 0.05; bad = (~shr) & ((rat < 0.5) | (rat > 2.0))
        r["lodTexelRatio"] = {"areaShareWithin0.5to2": round(float(w[~shr & ~bad].sum() / w.sum()), 4), "areaShareShrunk": round(float(w[shr].sum() / w.sum()), 4),
                              "areaShareOutside": round(float(w[bad].sum() / w.sum()), 4)}
        if lod == 1 and r["lodTexelRatio"]["areaShareOutside"] > 0.02: FAIL.append("%s: LOD1 texel density off LOD0 on %.1f %% of the area" % (name, 100 * r["lodTexelRatio"]["areaShareOutside"]))
    REP["files"][name] = r; K[name] = (V, T, uv)
    for bad, msg in ((r["open"], "open edges"), (r["nonManifold"], "non-manifold"), (r["inconsistentWinding"], "inconsistent winding"), (r["dropSimulated"], "degenerate triangles"),
                     (r["microBelow001mm2"], "micro triangles"), (r["aspectOver1000"], "slivers > 1000"), (r["normals"]["zeroNormals"], "zero normals"), (r["normals"]["cornersOverLimit"], "corner normals over the smoothing angle"),
                     (r["uvOutside01"], "UV outside 0..1"), (r["uvOutsideOwnHalf"], "UV outside the batch's half"), (exc > 0.05, "outside its own box by %.3f cm" % exc), (not r["lclSameAsBatch"], "model transform differs from batch_000")):
        if bad: FAIL.append("%s: %s %s" % (name, bad if not isinstance(bad, bool) else "", msg))
    print("FILE", name, {k: r[k] for k in ("triangles", "open", "dropSimulated", "aspectOver1000", "maxAspect", "outsideOwnBoxCm", "lclSameAsBatch")}, r["normals"]["cornersOverLimit"], r["texelDensityPxPerCm2048"], r.get("uvAnisotropy", r.get("lodTexelRatio")), flush=True)
L0 = {n: v for n, v in K.items() if n.endswith("LOD0")}
# ---- display protection
def sf(P): return np.stack([(P - S) @ A, (P - S) @ U, (P - S) @ N], 1)
front = {n: int(((np.abs(sf(V)[:, 0]) < CFG["FA"]) & (np.abs(sf(V)[:, 1]) < CFG["FU"]) & (sf(V)[:, 2] > -0.35)).sum()) for n, (V, T, uv) in K.items()}
right = np.cross(U, N); right /= np.linalg.norm(right)
pts = [S + right * (i / 20 - .5) * T0["width"] + U * (j / 10 - .5) * T0["height"] for i in range(21) for j in range(11)]
allTR = np.concatenate([V[T] for V, T, uv in L0.values()]); ray = sum(seg_hit(EYE, (p - EYE) * 0.999, allTR) for p in pts)
fV, fT, _ = src(CFG["face"]); fpts = np.concatenate([fV, (fV[fT][:, [0, 1, 2]].mean(1))]); inside = {n: int((winding(fpts, V[T]) > 0.5).sum()) for n, (V, T, uv) in L0.items()}
REP["display"] = {"verticesInFrontOfFace": {n: c for n, c in front.items() if c}, "textRaysBlocked": int(ray), "textRays": len(pts), "screenFacePointsInsideCandidates": {n: c for n, c in inside.items() if c}}
if any(front.values()) or ray or any(inside.values()): FAIL.append("display protection: %s" % REP["display"])
# ---- UV overlap across the nine LOD0 parts
grid = raster(np.concatenate([uv for V, T, uv in L0.values()]), 2048); REP["uvAtlas"] = {"overlapPixels2048": int((grid > 1).sum()), "coveredFractionOfHalf": round(float((grid[:, int(H0 * 2048):int(H0 * 2048) + 1024] > 0).mean()), 4)}
if REP["uvAtlas"]["overlapPixels2048"]: FAIL.append("UV overlap between LOD0 parts: %d px" % REP["uvAtlas"]["overlapPixels2048"])
def uv_islands(T, uv):                                      # triangles joined across an edge when both corner UVs agree
    par = list(range(len(T))); seen = {}
    def root(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    for t in range(len(T)):
        for k in range(3):
            a, b = T[t, k], T[t, (k + 1) % 3]; key = (min(a, b), max(a, b)); here = {a: uv[t, k], b: uv[t, (k + 1) % 3]}
            if key in seen:
                t2, there = seen[key]
                if all(np.abs(here[v] - there[v]).max() < 1e-6 for v in key): par[root(t)] = root(t2)
            else: seen[key] = (t, here)
    return np.array([root(t) for t in range(len(T))])
lab = np.full((2048, 2048), -1, np.int32); nid = 0
for V, T, uv in L0.values():
    isl = uv_islands(T, uv); _, isl = np.unique(isl, return_inverse=True)
    for t in range(len(T)):
        q = uv[t] * 2048; lo = np.clip(np.floor(q.min(0)).astype(int), 0, 2047); hi = np.clip(np.ceil(q.max(0)).astype(int), 0, 2048)
        xs, ys = np.meshgrid(np.arange(lo[0], hi[0]) + 0.5, np.arange(lo[1], hi[1]) + 0.5); P = np.stack([xs.ravel(), ys.ravel()], 1)
        a, b, c = q; den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if not len(P) or abs(den) < 1e-12: continue
        w0 = ((b[1] - c[1]) * (P[:, 0] - c[0]) + (c[0] - b[0]) * (P[:, 1] - c[1])) / den; w1 = ((c[1] - a[1]) * (P[:, 0] - c[0]) + (a[0] - c[0]) * (P[:, 1] - c[1])) / den
        ins = (w0 >= 0) & (w1 >= 0) & (1 - w0 - w1 >= 0); Q = P[ins].astype(int); lab[Q[:, 1], Q[:, 0]] = nid + isl[t]
    nid += isl.max() + 1
gap = None
for k in range(1, 9):                                       # smallest pixel distance (Chebyshev) between texels of two different islands
    hit = False
    for dy in range(-k, k + 1):
        for dx in (-k, k) if abs(dy) < k else range(-k, k + 1):
            s = np.roll(np.roll(lab, dy, 0), dx, 1); hit |= bool(((lab >= 0) & (s >= 0) & (lab != s)).any())
    if hit: gap = k; break
REP["uvAtlas"].update({"islands": int(nid), "closestIslandsPx2048": gap if gap else ">8"})
if gap is not None and gap < 4: FAIL.append("UV islands closer than 4 px at 2048: %d px" % gap)
# ---- contacts: candidate vs original, against the other P1 parts / screen face / ConsoleBridge / originals around
GLO = np.min([REF[p]["boundsMin"] for p in BYNAME.values()], 0) - 10.0; GHI = np.max([REF[p]["boundsMax"] for p in BYNAME.values()], 0) + 10.0   # batch box + 10 cm
around = [pid for pid, p in PARTS.items() if (np.array(p["boundsMax"]) >= GLO).all() and (np.array(p["boundsMin"]) <= GHI).all()
          and pid not in BYNAME.values() and not any(s in p["name"] for s in ("ExteriorP2", "HullArmor", "Canopy", "CockpitLowerPressureSkin"))]
OR = {pid: src(pid)[:2] for pid in set(around) | set(BYNAME.values())}
def near(TR, P, pad):
    lo, hi = P.min(0) - pad, P.max(0) + pad; return TR[(TR.max(1) >= lo).all(1) & (TR.min(1) <= hi).all(1)]
def share_inside(P, TR): return round(float((winding(P, TR) > 0.5).mean()), 3) if 4 <= len(TR) <= 8000 else None
def crossings(V, T, TRb):                                   # edges of mesh (V, T) passing through triangles TRb
    if not len(TRb): return 0
    E = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1), axis=0); O, D = V[E[:, 0]], V[E[:, 1]] - V[E[:, 0]]; hits = 0
    e1, e2 = TRb[:, 1] - TRb[:, 0], TRb[:, 2] - TRb[:, 0]
    for i in range(0, len(E), 512):
        o, d = O[i:i + 512, None], D[i:i + 512, None]; pv = np.cross(d, e2[None]); det = (e1[None] * pv).sum(-1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
        tv = o - TRb[None, :, 0]; u = (tv * pv).sum(-1) * inv; qv = np.cross(tv, e1[None]); v = (qv * d).sum(-1) * inv; t = (e2[None] * qv).sum(-1) * inv
        hits += int((ok & (u > 1e-6) & (v > 1e-6) & (u + v < 1 - 1e-6) & (t > 1e-6) & (t < 1 - 1e-6)).sum())
    return hits
def relation(V, T, Vq, Tq):                                 # surface-to-surface: min distance both ways, vertices inside, edge crossings both ways
    A_, B_ = near(Vq[Tq], V, 1.5), near(V[T], Vq, 1.5)
    if not len(A_) and not len(B_): return None
    d = min(float(closest_on_tris(V, A_).min()) if len(A_) else 99.0, float(closest_on_tris(Vq, B_).min()) if len(B_) else 99.0)
    inside = share_inside(V, Vq[Tq]); cross = crossings(V, T, A_) + crossings(Vq, Tq, B_)
    kind = "embedded/intersecting" if (inside or 0) > 0 or cross else ("touching (<= 0.05 cm)" if d <= 0.05 else "gap %.2f cm" % d)
    return {"minDistCm": round(d, 3), "verticesInsideShare": inside, "edgeCrossings": cross, "kind": kind}
REP["contacts"] = {}; byPid0 = {REP["files"][n]["part"]: n for n in L0}
for n, (V, T, uv) in L0.items():
    pid = REP["files"][n]["part"]; Vo, To = OR[pid]; rows = []
    for q in sorted(set(around) | set(BYNAME.values()) - {pid}):
        if q in BYNAME.values(): Vq, Tq = K[byPid0[q]][0], K[byPid0[q]][1]; Vqo, Tqo = OR[q]
        else: Vq, Tq = OR[q]; Vqo, Tqo = Vq, Tq
        rn, ro = relation(V, T, Vq, Tq), relation(Vo, To, Vqo, Tqo)
        if (rn is None or rn["minDistCm"] > 1.0) and (ro is None or ro["minDistCm"] > 1.0): continue
        kn, ko = (rn or {"kind": "apart"})["kind"], (ro or {"kind": "apart"})["kind"]; same = kn.split()[0] == ko.split()[0]
        rows.append({"with": q, "name": PARTS[q]["name"], "new": rn, "original": ro, "kind": kn + (" (as before)" if same else " (was: %s)" % ko)})
    REP["contacts"][n] = rows
# ---- coplanar
cop = {}; names0 = sorted(L0)
for i, a in enumerate(names0):
    TA = L0[a][0][L0[a][1]]
    for b in names0[i + 1:]: cop["%s~%s" % (a, b)] = coplanar(TA, near(L0[b][0][L0[b][1]], L0[a][0], 0.1))
    for q in sorted(set(around)): cop["%s~%s" % (a, PARTS[q]["name"])] = coplanar(TA, near(OR[q][0][OR[q][1]], L0[a][0], 0.1))
REP["coplanar"] = {k: {"pairs": len(v), "maxAreaMm2": max(x["areaMm2"] for x in v), "totalAreaMm2": round(sum(x["areaMm2"] for x in v), 4), "sample": v[:3]} for k, v in cop.items() if v}
for k, v in REP["coplanar"].items():
    if v["maxAreaMm2"] > 1.0: FAIL.append("coplanar %s: %.3f mm2" % (k, v["maxAreaMm2"]))
# ---- LOD and budget
REP["lod"] = {}; tot = {0: 0, 1: 0, 2: 0}
for n0 in names0:
    V0, T0_, _ = L0[n0]; row = {"LOD0": len(T0_)}; tot[0] += len(T0_)
    for li in (1, 2):
        n = n0[:-1] + str(li)
        if n not in K: continue
        V, T, _ = K[n]; d = max(float(closest_on_tris(V, V0[T0_]).max()), float(closest_on_tris(V0, V[T]).max())); tot[li] += len(T)
        row["LOD%d" % li] = len(T); row["LOD%dMaxDeviationCm" % li] = round(d, 4); row["LOD%dSubPixelBeyondCm" % li] = round(d / math.tan(math.radians(76.0) / 1920), 0)
    REP["lod"][n0] = row
REP["triangles"] = {"batch": BATCH, "byLod": tot, "suiteBudget": CON["provisionalBudget"], "original": sum(REF[p]["triangles"] for p in BYNAME.values())}
REP["pass"] = not FAIL; REP["failures"] = FAIL
json.dump(REP, open(OUTP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("DISPLAY", REP["display"]); print("UVATLAS", REP["uvAtlas"]); print("COPLANAR", {k: (v["pairs"], v["maxAreaMm2"]) for k, v in REP["coplanar"].items()})
print("TRIS", REP["triangles"]["byLod"], "original", REP["triangles"]["original"])
for n, rows in REP["contacts"].items(): print("CONTACT", n, [(r["name"], r["kind"]) for r in rows])
print("SHELL_CHECK", BATCH, "PASS" if not FAIL else "FAIL", FAIL)
