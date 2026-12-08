# ART-FUT-DETAIL-02 P3 / P4 (Claude): read-only checks of the exported FBX (LOD0..2) on raw file values (float64, no Blender).
# Helpers are the ones of shell_check.py (copied, unchanged). Checks (pivot / envelope / topology / normals on every LOD; support and
# coplanar on LOD0; atlas B: LOD0 UV overlap, pixel gap between islands, seen-face density per batch and anisotropy; LOD1/2: UVs inside
# 0..1, texel density against the nearest LOD0 triangle, largest two-way distance to LOD0):
#   pivot       each FBX model has the batch_000 transform of its source part; vertices relative to the contract origin
#   envelope    every vertex inside the part's own original box (0.05 cm export limit, design target 0)
#   topology    closed, consistent winding, no non-manifold edge; degenerate-removal reproduction, micro < 0.01 mm^2, slivers > 1000
#   normals     no zero normal; corner normals within 35 deg of their face (the smoothing angle of p34_build.py)
#   support     every pair (new part, neighbour) is compared with (original part, same neighbour): surface-to-surface distance, vertices
#               inside, edge crossings. Neighbours are the originals around plus the NEW P1 (staging-p1) and P2 (staging-p2) LOD0 parts where they
#               exist. Contact = embedded, face-on-face (coplanar) or <= 0.001 cm; 0.001 .. 0.05 cm is reported as an export-tolerance GAP,
#               never as a seat (MAIN204). Fails: a pair in contact before that is not any more (lost support), a new penetration where there
#               was none (except the addendum boot skirt: depth <= 0.01 cm checked), a neighbour that was fully enclosed (vertices inside share
#               1.0: the kept original boot rings) and is not any more. Gap changes are reported, not failed. Every LOD0 contact is measured
#               again at LOD1 and LOD2 (other new parts at the same LOD) and listed under lodContacts (reported, not failed).
#   bars        throttle head (MAIN204): per LOD and per bar 1289..1293 the signed gap bar bottom - head top, the bar footprint area seated on
#               the head top face (exact polygon clipping), both face normals and the sidedness of both materials. Fails: |gap| > 1e-4 cm or a
#               seated area that differs from the original's by more than 0.01 mm^2
#   coplanar    new parts against each other and the neighbours (parallel 0.5 deg, 0.005 cm), measured beside the same pair of originals:
#               only overlap ADDED over the original pair > 1 mm^2 fails; inherited contact faces (e.g. slats laid on the handle top) are listed
# Usage: python p34_check.py <Starship-Unreal-Lab dir> <fbx_raw dir> <p34 run dir> <staging-p1 fbx dir> <p2 fbx dir> <out json>
import sys, os, json, math, glob
import numpy as np
LAB, FBXRAW, RUN, P1FBX, P2FBX, OUTP = sys.argv[1:7]
sys.path.insert(0, FBXRAW); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
SD = os.path.join(LAB, "SourceData"); CON = json.load(open(os.path.join(LAB, "Docs", "ArtContracts", "ART-FUT-DETAIL-02-cockpit-equipment.json"), encoding="utf-8"))
REF = {p["id"]: p for p in CON["referenceParts"] + CON["protectedParts"]}; MAN = json.load(open(os.path.join(SD, "import-manifest.json"), encoding="utf-8")); PARTS = {p["id"]: p for p in MAN["parts"]}
ADD = json.load(open(os.path.join(LAB, "Docs", "ArtContracts", "ART-FUT-DETAIL-02-p34-addendum.json"), encoding="utf-8"))   # MAIN204 addendum
IDS = ADD["scope"]["P3ReplacementParts"] + ADD["scope"]["P4ReplacementParts"]; BLD = json.load(open(os.path.join(RUN, "data", "build-report.json"), encoding="utf-8"))["parts"]
P4IDS = set(ADD["scope"]["P4ReplacementParts"]); SKIRT = ADD["bootSkirt"]; BOXMIN = {SKIRT["part"]: SKIRT["candidateMinimumZCm"]}
AUTH = {(SKIRT["part"], "part_00133"): SKIRT["permittedEmbeddingCm"]}   # the one authorised new contact: boot skirt 0.01 cm into the plate top
CONTACT_CM = 1e-3                                           # contact = embedded or <= 0.001 cm; 0.001 .. 0.05 is an export-tolerance GAP, not a seat
FAIL = []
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
# ---- new parts (this batch) and new neighbours of the other batches (LOD0 only)
def lclT(m): return {k: [round(float(x), 4) for x in m["lcl"].get(k, [0, 0, 0] if k != "Lcl Scaling" else [1, 1, 1])] for k in ("Lcl Translation", "Lcl Rotation", "Lcl Scaling")}
def near(TR, P, pad):
    lo, hi = P.min(0) - pad, P.max(0) + pad; return TR[(TR.max(1) >= lo).all(1) & (TR.min(1) <= hi).all(1)]
def share_inside(P, TR): return round(float((winding(P, TR) > 0.5).mean()), 3) if 4 <= len(TR) <= 8000 else None
def crossings(V, T, TRb):
    if not len(TRb): return 0
    E = np.unique(np.sort(np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]), axis=1), axis=0); O, D = V[E[:, 0]], V[E[:, 1]] - V[E[:, 0]]; hits = 0
    e1, e2 = TRb[:, 1] - TRb[:, 0], TRb[:, 2] - TRb[:, 0]
    for i in range(0, len(E), 512):
        o, d = O[i:i + 512, None], D[i:i + 512, None]; pv = np.cross(d, e2[None]); det = (e1[None] * pv).sum(-1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
        tv = o - TRb[None, :, 0]; u = (tv * pv).sum(-1) * inv; qv = np.cross(tv, e1[None]); v = (qv * d).sum(-1) * inv; t = (e2[None] * qv).sum(-1) * inv
        hits += int((ok & (u > 1e-6) & (v > 1e-6) & (u + v < 1 - 1e-6) & (t > 1e-6) & (t < 1 - 1e-6)).sum())
    return hits
def relation(V, T, Vq, Tq):                                 # vertex distances miss face-on-face contact (no vertex on the other face),
    A_, B_ = near(Vq[Tq], V, 1.5), near(V[T], Vq, 1.5)      # so coplanar overlap counts as contact too
    if not len(A_) and not len(B_): return None
    # distance samples: vertices + triangle centres + edge midpoints, so faces lying over each other without a vertex there are measured
    def samples(P, TRn): return np.concatenate([P, TRn.mean(1), ((TRn + np.roll(TRn, -1, axis=1)) / 2).reshape(-1, 3)]) if len(TRn) else P
    d = min(float(closest_on_tris(samples(V, B_), A_).min()) if len(A_) else 99.0, float(closest_on_tris(samples(Vq, A_), B_).min()) if len(B_) else 99.0)
    inside_q = share_inside(Vq, V[T]); inside = share_inside(V, Vq[Tq]); cross = crossings(V, T, A_) + crossings(Vq, Tq, B_)
    face = round(sum(x["areaMm2"] for x in coplanar(near(V[T], Vq, 0.1), A_)), 3) if len(A_) else 0.0
    if face > 0.01: d = 0.0
    kind = ("embedded/intersecting" if (inside or 0) > 0 or (inside_q or 0) > 0 or cross else "face-on-face contact" if face > 0.01 else "touching (<= 0.001 cm)" if d <= CONTACT_CM
            else "gap %.3f cm (inside the 0.05 cm export tolerance, NOT a seat)" % d if d <= 0.05 else "gap %.2f cm" % d)
    return {"minDistCm": round(d, 5), "faceContactMm2": face, "partInsideNeighbourShare": inside, "neighbourInsidePartShare": inside_q, "edgeCrossings": cross, "kind": kind}
def cls(r): return "apart" if r is None else ("gap" if r["kind"].startswith("gap") else "contact")   # support class: contact = embedded, face-on-face or <= 0.001 cm
REP = {"method": "see the header of p34_check.py", "files": {}, "contacts": {}}; K = {}; N0 = {}; KL = {}
for pid in IDS:
    Vo, To, mo = src(pid)
    for lod in range(3):
        name = BLD[pid]["lods"]["LOD%d" % lod]["name"]; m = model_mesh(os.path.join(RUN, "fbx", name + ".fbx"), name); V = np.array(m["vertices"], float) * [100, -100, 100] + REF[pid]["origin"]
        T = np.array(m["polygons"], int); TR = V[T]
        r = {"part": pid, "sourceId": REF[pid]["sourceId"], "lod": lod, "batch": "P4" if pid in P4IDS else "P3", "triangles": len(T), "originalTriangles": len(To), "lcl": lclT(m), "lclSameAsBatch": lclT(m) == lclT(mo)}
        r.update(topo(V, T)); r.update(tri_stats(TR)); r["normals"] = normals_check(m, T, 35)
        lo, hi = np.array(REF[pid]["boundsMin"]), np.array(REF[pid]["boundsMax"])
        if pid in BOXMIN: lo = np.array([lo[0], lo[1], BOXMIN[pid]]); r["boxException"] = "addendum bootSkirt: min z %.8f" % BOXMIN[pid]
        exc = float(max((lo - V.min(0)).max(), (V.max(0) - hi).max(), 0)); r["outsideOwnBoxCm"] = round(exc, 4)
        uv = np.array(m["uvs"]["UVMap"]).reshape(-1, 3, 2); r["uvOutside01"] = int(((uv < -1e-6) | (uv > 1 + 1e-6)).any(axis=(1, 2)).sum())
        a3 = np.linalg.norm(np.cross(TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]), axis=1) / 2; e1, e2 = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]; au = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 2 * 2048 * 2048
        ok = a3 > 0.05; dens = np.sqrt(au / np.maximum(a3, 1e-30))
        if lod == 0:
            J = np.stack([e1, e2], 2)[ok]; Q, R_ = np.linalg.qr(np.stack([TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]], 2)[ok]); s2 = np.linalg.svd(np.einsum("tij,tjk->tik", J, np.linalg.inv(R_)), compute_uv=False)
            ani = s2[:, 0] / np.maximum(s2[:, 1], 1e-30); vis = dens > 0.6 * np.median(dens[ok])
            r["uvAnisotropy"] = {"median": round(float(np.median(ani)), 3), "p99": round(float(np.percentile(ani, 99)), 3)}
            r["texelDensitySeenFacesPxPerCm2048"] = round(float(np.median(dens[ok & vis])), 2); D0 = dens; TR0 = TR
        else:
            rat = dens[ok] / np.maximum(D0[closest_on_tris(TR[ok].mean(1), TR0, arg=True)], 1e-9); wa = a3[ok]; shr = rat < 0.05; badr = (~shr) & ((rat < 0.5) | (rat > 2.0))
            r["lodTexelRatio"] = {"areaShareWithin0.5to2": round(float(wa[~shr & ~badr].sum() / wa.sum()), 4), "areaShareShrunk": round(float(wa[shr].sum() / wa.sum()), 4), "areaShareOutside": round(float(wa[badr].sum() / wa.sum()), 4)}
            V0, T0_ = KL[(pid, 0)][:2]; dev = max(float(closest_on_tris(V, V0[T0_]).max()), float(closest_on_tris(V0, V[T]).max())); r["maxDeviationFromLOD0Cm"] = round(dev, 4)
            if lod == 1 and r["lodTexelRatio"]["areaShareOutside"] > 0.02: FAIL.append("%s: LOD1 texel density off LOD0 on %.1f %% of the area" % (name, 100 * r["lodTexelRatio"]["areaShareOutside"]))
        for bad, msg in ((r["open"], "open edges"), (r["nonManifold"], "non-manifold"), (r["inconsistentWinding"], "inconsistent winding"), (r["dropSimulated"], "degenerate triangles"),
                         (r["microBelow001mm2"], "micro triangles"), (r["aspectOver1000"], "slivers > 1000"), (r["normals"]["zeroNormals"], "zero normals"), (r["uvOutside01"], "UV outside 0..1"),
                         (r["normals"]["cornersOverLimit"], "corner normals over 35 deg"), (exc > 0.05, "outside its own box by %.3f cm" % exc), (not r["lclSameAsBatch"], "model transform differs from batch_000")):
            if bad: FAIL.append("%s: %s %s" % (name, bad if not isinstance(bad, bool) else "", msg))
        REP["files"][name] = r; KL[(pid, lod)] = (V, T, uv)
        if lod == 0: K[pid] = (V, T, Vo, To); N0[pid] = name
        print("FILE", name, {k: r[k] for k in ("triangles", "open", "dropSimulated", "aspectOver1000", "maxAspect", "outsideOwnBoxCm", "lclSameAsBatch")}, r["normals"]["cornersOverLimit"],
              r.get("texelDensitySeenFacesPxPerCm2048", r.get("lodTexelRatio")), r.get("maxDeviationFromLOD0Cm", ""), flush=True)
def raster_label(items, res=2048):                          # island label raster of all LOD0 UVs: overlap count and closest pixel distance between islands
    lab = np.full((res, res), -1, np.int32); cnt = np.zeros((res, res), np.int16); nid = 0
    for T, uv in items:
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
        _, isl = np.unique([root(t) for t in range(len(T))], return_inverse=True)
        for t in range(len(T)):
            q = uv[t] * res; lo = np.clip(np.floor(q.min(0)).astype(int), 0, res - 1); hi = np.clip(np.ceil(q.max(0)).astype(int), 0, res)
            xs, ys = np.meshgrid(np.arange(lo[0], hi[0]) + 0.5, np.arange(lo[1], hi[1]) + 0.5); P = np.stack([xs.ravel(), ys.ravel()], 1)
            a, b, c = q; den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
            if not len(P) or abs(den) < 1e-12: continue
            w0 = ((b[1] - c[1]) * (P[:, 0] - c[0]) + (c[0] - b[0]) * (P[:, 1] - c[1])) / den; w1 = ((c[1] - a[1]) * (P[:, 0] - c[0]) + (a[0] - c[0]) * (P[:, 1] - c[1])) / den
            ins = (w0 > 1e-4) & (w1 > 1e-4) & (1 - w0 - w1 > 1e-4); Q = P[ins].astype(int); cnt[Q[:, 1], Q[:, 0]] += 1; lab[Q[:, 1], Q[:, 0]] = nid + isl[t]
        nid += int(isl.max()) + 1
    gap = None
    for k in range(1, 9):
        hit = False
        for dy in range(-k, k + 1):
            for dx in (-k, k) if abs(dy) < k else range(-k, k + 1):
                s = np.roll(np.roll(lab, dy, 0), dx, 1); hit |= bool(((lab >= 0) & (s >= 0) & (lab != s)).any())
        if hit: gap = k; break
    return {"overlapPixels2048": int((cnt > 1).sum()), "coveredFraction": round(float((cnt > 0).mean()), 4), "islands": nid, "closestIslandsPx2048": gap if gap else ">8"}
REP["uvAtlasB"] = raster_label([(KL[(p, 0)][1], KL[(p, 0)][2]) for p in IDS])
for b_ in ("P3", "P4"): REP["uvAtlasB"]["seenDensityMedianPxPerCm_" + b_] = round(float(np.median([REP["files"][N0[p]]["texelDensitySeenFacesPxPerCm2048"] for p in IDS if (p in P4IDS) == (b_ == "P4")])), 2)
if REP["uvAtlasB"]["overlapPixels2048"]: FAIL.append("UV overlap between LOD0 parts in atlas B: %d px" % REP["uvAtlasB"]["overlapPixels2048"])
if REP["uvAtlasB"]["closestIslandsPx2048"] != ">8" and REP["uvAtlasB"]["closestIslandsPx2048"] < 4: FAIL.append("UV islands closer than 4 px: %s" % REP["uvAtlasB"]["closestIslandsPx2048"])
print("UVATLAS_B", REP["uvAtlasB"], flush=True)
NEWN = {}                                                    # new LOD0 of P1 / P2 by source name
for d in (P1FBX, P2FBX):
    for f in glob.glob(os.path.join(d, "*_LOD0.fbx")):
        n = os.path.splitext(os.path.basename(f))[0]; src_name = "_".join(n.split("_")[2:4]); pid = next((q for q, p in REF.items() if p["name"] == src_name), None)
        if pid: m = model_mesh(f, n); NEWN[pid] = (np.array(m["vertices"], float) * [100, -100, 100] + REF[pid]["origin"], np.array(m["polygons"], int))
LO = np.min([REF[p]["boundsMin"] for p in IDS], 0) - 10; HI = np.max([REF[p]["boundsMax"] for p in IDS], 0) + 10
AROUND = [q for q, p in PARTS.items() if (np.array(p["boundsMax"]) >= LO).all() and (np.array(p["boundsMin"]) <= HI).all() and q not in IDS
          and not p["sourcePath"].startswith(("Kestrel/ExteriorP2", "Kestrel/HullArmor", "Kestrel/Canopy", "Kestrel/CockpitLowerPressureSkin"))]
ORIG = {q: src(q)[:2] for q in AROUND}
for pid in IDS:
    V, T, Vo, To = K[pid]; rows = []; lo, hi = V.min(0) - 1.5, V.max(0) + 1.5
    for q in sorted(set(AROUND) | set(IDS) - {pid}):
        if q in IDS: Vq, Tq = K[q][0], K[q][1]; Vqo, Tqo = K[q][2], K[q][3]
        else: Vqo, Tqo = ORIG[q]; Vq, Tq = NEWN.get(q, ORIG[q])
        if (Vqo.min(0) > hi).any() or (Vqo.max(0) < lo).any(): continue
        rn, ro = relation(V, T, Vq, Tq), relation(Vo, To, Vqo, Tqo)
        if (rn is None or rn["minDistCm"] > 1.0) and (ro is None or ro["minDistCm"] > 1.0): continue
        kn, ko = (rn or {"kind": "apart"})["kind"], (ro or {"kind": "apart"})["kind"]; same = kn.split()[0] == ko.split()[0]
        rows.append({"with": q, "name": PARTS[q]["name"], "neighbourIsNew": q in IDS or q in NEWN, "new": rn, "original": ro, "kind": kn + (" (as before)" if same else " (was: %s)" % ko)})
        if cls(ro) == "contact" and cls(rn) != "contact": FAIL.append("%s ~ %s: contact lost: %s" % (N0[pid], PARTS[q]["name"], rows[-1]["kind"]))
        auth = AUTH.get((pid, q), AUTH.get((q, pid)))
        if auth is not None and rn and rn["kind"].startswith("embedded"):   # addendum-authorised seat: check the depth instead of failing
            boot, plate = (pid, q) if pid == SKIRT["part"] else (q, pid); depth = float(K[plate][0][:, 2].max() - K[boot][0][:, 2].min())
            rows[-1]["authorised"] = {"by": "addendum bootSkirt", "embeddingCm": round(depth, 5), "permittedCm": auth}
            if depth > auth + 1e-4: FAIL.append("%s ~ %s: skirt embedding %.4f cm over the permitted %.2f" % (N0[pid], PARTS[q]["name"], depth, auth))
        elif cls(ro) != "contact" and rn and rn["kind"].startswith("embedded"): FAIL.append("%s ~ %s: new penetration: %s" % (N0[pid], PARTS[q]["name"], rows[-1]["kind"]))
        if ro and ro["neighbourInsidePartShare"] == 1.0 and (rn is None or rn["neighbourInsidePartShare"] != 1.0): FAIL.append("%s no longer encloses %s" % (N0[pid], PARTS[q]["name"]))
    REP["contacts"][N0[pid]] = rows
    print("CONTACT", N0[pid], [(r["name"], r["kind"]) for r in rows], flush=True)
REP["lodContacts"] = {}                                      # every LOD0 contact again at LOD1 / LOD2 (new neighbours at the same LOD): reported, not failed
for lod in (1, 2):
    for pid in IDS:
        V, T = KL[(pid, lod)][:2]; out = []
        for r0 in REP["contacts"][N0[pid]]:
            if cls(r0["new"]) != "contact": continue
            q = r0["with"]; Vq, Tq = (KL[(q, lod)][0], KL[(q, lod)][1]) if q in IDS else NEWN.get(q, ORIG[q]); rn = relation(V, T, Vq, Tq)
            out.append({"with": r0["name"], "lod0": r0["new"]["kind"], "kind": (rn or {"kind": "apart"})["kind"], "minDistCm": (rn or {}).get("minDistCm"), "kept": cls(rn) == "contact"})
        REP["lodContacts"][BLD[pid]["lods"]["LOD%d" % lod]["name"]] = out
    print("LODCONTACT LOD%d lost" % lod, [(n, r["with"], r["kind"]) for n, rr in REP["lodContacts"].items() if n.endswith("LOD%d" % lod) for r in rr if not r["kept"]], flush=True)
cop, cop0 = {}, {}                                          # new pair and the same pair with the originals: only added overlap fails
for i, a in enumerate(IDS):
    TA, TA0 = K[a][0][K[a][1]], K[a][2][K[a][3]]
    for b in IDS[i + 1:]:
        k = "%s~%s" % (N0[a], N0[b]); cop[k] = coplanar(TA, near(K[b][0][K[b][1]], K[a][0], 0.1)); cop0[k] = coplanar(TA0, near(K[b][2][K[b][3]], K[a][2], 0.1))
    for q in AROUND:
        Vq, Tq = NEWN.get(q, ORIG[q]); Vqo, Tqo = ORIG[q]; k = "%s~%s" % (N0[a], PARTS[q]["name"])
        cop[k] = coplanar(TA, near(Vq[Tq], K[a][0], 0.1)); cop0[k] = coplanar(TA0, near(Vqo[Tqo], K[a][2], 0.1))
def tot(v): return round(sum(x["areaMm2"] for x in v), 3)
REP["coplanar"] = {k: {"pairs": len(v), "totalAreaMm2": tot(v), "originalPairTotalAreaMm2": tot(cop0.get(k, [])), "addedMm2": round(max(0.0, tot(v) - tot(cop0.get(k, []))), 3),
                       "inherited": bool(tot(cop0.get(k, [])) > 0.01), "sample": v[:3]} for k, v in cop.items() if v}
for k, v in REP["coplanar"].items():
    if v["addedMm2"] > 1.0: FAIL.append("coplanar %s: %.3f mm2 added over the original pair" % (k, v["addedMm2"]))
TS = ADD["throttleSupport"]; MATS = {m["id"]: m for m in MAN["materials"]}
def top_tris(V, T, zt, sign):                               # triangles lying in the plane z = zt with normal sign (+1 up / -1 down); file x (100, -100, 100)
    TR = V[T]; n = -np.cross(TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]); flat = (np.abs(TR[:, :, 2] - zt) < 1e-4).all(1) & (np.sign(n[:, 2]) == sign)   # mirrors y: negated cross
    return TR[flat], n[flat] / np.linalg.norm(n[flat], axis=1, keepdims=True)
def area2d(poly): return 0.5 * abs(sum(poly[q][0] * poly[q - 1][1] - poly[q - 1][0] * poly[q][1] for q in range(len(poly))))
def clip2d(sub, tri):                                       # Sutherland-Hodgman: polygon sub clipped by the triangle tri (both xy)
    if (tri[1][0] - tri[0][0]) * (tri[2][1] - tri[0][1]) - (tri[1][1] - tri[0][1]) * (tri[2][0] - tri[0][0]) < 0: tri = tri[::-1]
    poly = [tuple(p) for p in sub]
    for k in range(3):
        a, b = tri[k], tri[(k + 1) % 3]; inp, poly = poly, []
        side = lambda q: (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])
        for s in range(len(inp)):
            c, d = inp[s], inp[(s + 1) % len(inp)]; sc, sd = side(c), side(d)
            if sc >= 0: poly.append(c)
            if (sc >= 0) != (sd >= 0): t = sc / (sc - sd); poly.append((c[0] + t * (d[0] - c[0]), c[1] + t * (d[1] - c[1])))
        if not poly: break
    return poly
def bar_rows(VH, TH, label):                                # exact footprint: bar bottom triangles clipped by the head top triangles (no sampling grid)
    zt = float(VH[:, 2].max()); HT, HN = top_tris(VH, TH, zt, 1); rows = []
    for bpid in TS["protectedBarParts"]:
        VB, TB, _ = src(bpid); zb = float(VB[:, 2].min()); BT, BN = top_tris(VB, TB, zb, -1)
        bar_a = sum(area2d(t[:, :2].tolist()) for t in BT) * 100; seat_a = 0.0
        for bt in BT[:, :, :2]:
            for ht in HT[:, :, :2]:
                if (bt.min(0) > ht.max(0)).any() or (bt.max(0) < ht.min(0)).any(): continue
                pl = clip2d(bt.tolist(), ht.tolist()); seat_a += area2d(pl) * 100 if len(pl) >= 3 else 0.0
        rows.append({"bar": bpid, "name": PARTS[bpid]["name"], "barBottomZCm": round(zb, 8), "headTopZCm": round(zt, 8), "signedGapCm": round(zb - zt, 8),
                     "barBottomAreaMm2": round(bar_a, 3), "seatedOnHeadTopMm2": round(seat_a, 3), "overhangMm2": round(bar_a - seat_a, 3),
                     "headTopNormal": np.round(HN.mean(0), 4).tolist() if len(HN) else None, "barBottomNormal": np.round(BN.mean(0), 4).tolist() if len(BN) else None,
                     "barMaterial": {"id": PARTS[bpid]["slots"][0], "twoSided": MATS[PARTS[bpid]["slots"][0]].get("twoSided")}})
    return {"head": label, "headTopZCm": round(zt, 8), "bars": rows}
REP["throttleBars"] = {"original": bar_rows(K["part_00142"][2], K["part_00142"][3], "original part_00142 (mat_0017, twoSided %s)" % MATS["mat_0017"].get("twoSided")),
                       "candidate": {"LOD%d" % l: bar_rows(KL[("part_00142", l)][0], KL[("part_00142", l)][1], "new LOD%d (MI_K01_EquipB, one-sided opaque)" % l) for l in range(3)},
                       "restoreTopPlaneZCm": TS["restoreTopPlaneZCm"]}
for l, cand in REP["throttleBars"]["candidate"].items():
    for row, orow in zip(cand["bars"], REP["throttleBars"]["original"]["bars"]):
        if abs(row["signedGapCm"]) > 1e-4: FAIL.append("throttle %s: %s signed gap %.6f cm" % (l, row["name"], row["signedGapCm"]))
        if abs(row["seatedOnHeadTopMm2"] - orow["seatedOnHeadTopMm2"]) > 0.01: FAIL.append("throttle %s: %s seated area %.3f mm2 vs original %.3f" % (l, row["name"], row["seatedOnHeadTopMm2"], orow["seatedOnHeadTopMm2"]))
print("BARS", {l: [(r["name"], r["signedGapCm"], r["seatedOnHeadTopMm2"]) for r in c["bars"]] for l, c in REP["throttleBars"]["candidate"].items()}, "original", [(r["name"], r["seatedOnHeadTopMm2"]) for r in REP["throttleBars"]["original"]["bars"]], flush=True)
REP["triangles"] = {"byBatchAndLod": {b_: {str(l): sum(r["triangles"] for r in REP["files"].values() if r["batch"] == b_ and r["lod"] == l) for l in range(3)} for b_ in ("P3", "P4")},
                    "original": {b_: sum(REF[p]["triangles"] for p in IDS if (p in P4IDS) == (b_ == "P4")) for b_ in ("P3", "P4")}, "suiteBudget": CON["provisionalBudget"]}
REP["newNeighboursUsed"] = sorted(PARTS[q]["name"] for q in NEWN if q in AROUND)
REP["pass"] = not FAIL; REP["failures"] = FAIL
json.dump(REP, open(OUTP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("COPLANAR", {k: (v["totalAreaMm2"], "orig", v["originalPairTotalAreaMm2"]) for k, v in REP["coplanar"].items()}); print("TRIS", REP["triangles"]); print("NEWNEIGHBOURS", REP["newNeighboursUsed"])
print("P34_CHECK", "PASS" if not FAIL else "FAIL", FAIL)
