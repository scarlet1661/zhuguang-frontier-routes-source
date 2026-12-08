# ART-FUT-DETAIL-01 console-shell-v1 (Claude): contract checks on the RAW exported FBX values in float64 (no Blender import).
#   export: same GlobalSettings / Lcl transform as batch_000.fbx, one Mesh model, no UCX_/UBX_/USP_/UCP_ collision, no textures, slots <= 2
#   geometry: triangles and budget, closed and consistently wound, no degenerate triangle, coplanar overlap (any orientation, > 1 mm^2,
#             within the piece and against the six context parts), envelope vs contract bounds, every vertex / edge midpoint / centroid
#             at most 0.05 cm outside the original solid (generalized winding number) and at most 0.3 cm inside its surface
#   A: vertices, triangle indices, normals and SourceProjection equal to batch_000 part_00076
#   supports: rays onto the faces the inserts, screen frame, returns, pedestal and sill rest on hit the candidate where they hit the original
#   UV: UVMap inside [0, 1], no overlapping UV0 triangles (pixel-centre raster at the texture size), texel density
#   textures: size <= 2048, one set per variant, normal / ORM ranges
# Usage: python check_shell.py <batch_000.fbx> <import-manifest.json> <contract.json> <candidate dir> <out json>
import sys, os, json, math, hashlib, glob, collections
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
from fbx_raw import parse_fbx, find, props70, model_mesh
from PIL import Image
FBX0, MANP, CONP, CAND, OUTP = sys.argv[1:6]
MAN = {p["id"]: p for p in json.load(open(MANP, encoding="utf-8"))["parts"]}; CON = json.load(open(CONP, encoding="utf-8"))
FAIL = []
REP = {"method": "raw binary FBX values in float64; file metres -> Unreal cm = 100 (x, -y, z) with Lcl Rotation (0, 0, 180) as in batch_000.fbx",
       "files": {}, "failures": FAIL}
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def ue(P): return np.stack([P[:, 0] * 100, -P[:, 1] * 100, P[:, 2] * 100], 1)
def fail(msg): FAIL.append(msg); print("FAIL", msg, flush=True)
GS_KEYS = ("UpAxis", "UpAxisSign", "FrontAxis", "FrontAxisSign", "CoordAxis", "CoordAxisSign", "OriginalUpAxis", "OriginalUpAxisSign", "UnitScaleFactor", "OriginalUnitScaleFactor")
GS0 = {k: v for k, v in props70(find(parse_fbx(FBX0), "GlobalSettings")[0]).items() if k in GS_KEYS}
O = model_mesh(FBX0, "part_00076"); OV = np.array(O["vertices"], np.float64); OT = np.array(O["polygons"], np.int64); OTRI = OV[OT]
def tris_of(m): V = np.array(m["vertices"], np.float64); return V, np.array([p for p in m["polygons"]], np.int64)
# ---------------------------------------------------------------- geometry helpers (vectorized)
def winding(P, T):
    a, b, c = (T[None, :, k, :] - P[:, None, :] for k in range(3)); la, lb, lc = (np.linalg.norm(x, axis=2) for x in (a, b, c))
    det = np.einsum("ijk,ijk->ij", a, np.cross(b, c)); div = la * lb * lc + np.einsum("ijk,ijk->ij", a, b) * lc + np.einsum("ijk,ijk->ij", b, c) * la + np.einsum("ijk,ijk->ij", c, a) * lb
    return (2 * np.arctan2(det, div)).sum(1) / (4 * math.pi)
def pt_tri_dist(P, T):                                   # Ericson closest point, all points x all triangles, returns min distance per point
    A, Bv, C = T[None, :, 0], T[None, :, 1], T[None, :, 2]; p = P[:, None, :]
    ab, ac, ap = Bv - A, C - A, p - A; d1, d2 = (ab * ap).sum(-1), (ac * ap).sum(-1)
    bp = p - Bv; d3, d4 = (ab * bp).sum(-1), (ac * bp).sum(-1); cp = p - C; d5, d6 = (ab * cp).sum(-1), (ac * cp).sum(-1)
    va = d3 * d6 - d5 * d4; vb = d5 * d2 - d1 * d6; vc = d1 * d4 - d3 * d2
    den = va + vb + vc; den = np.where(np.abs(den) < 1e-30, 1e-30, den); v = vb / den; w = vc / den
    q = A + ab * v[..., None] + ac * w[..., None]                                            # interior
    def sel(mask, val):
        nonlocal q; q = np.where(mask[..., None], val, q)
    t_ab = np.where(np.abs(d1 - d3) < 1e-30, 0, d1 / np.where(np.abs(d1 - d3) < 1e-30, 1, d1 - d3))
    t_ac = np.where(np.abs(d2 - d6) < 1e-30, 0, d2 / np.where(np.abs(d2 - d6) < 1e-30, 1, d2 - d6))
    t_bc = np.where(np.abs((d4 - d3) + (d5 - d6)) < 1e-30, 0, (d4 - d3) / np.where(np.abs((d4 - d3) + (d5 - d6)) < 1e-30, 1, (d4 - d3) + (d5 - d6)))
    sel((va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0), Bv + (C - Bv) * t_bc[..., None])
    sel((vb <= 0) & (d2 >= 0) & (d6 <= 0), A + ac * t_ac[..., None])
    sel((vc <= 0) & (d1 >= 0) & (d3 <= 0), A + ab * t_ab[..., None])
    sel((d6 >= 0) & (d5 <= d6), np.broadcast_to(C, q.shape)); sel((d3 >= 0) & (d4 <= d3), np.broadcast_to(Bv, q.shape)); sel((d1 <= 0) & (d2 <= 0), np.broadcast_to(A, q.shape))
    dist = np.linalg.norm(q - p, axis=2); return (dist.min(1), dist.argmin(1)) if ARGMIN else dist.min(1)
ARGMIN = False
def first_hit(Ro, Rd, T, chunk=256):                      # Moller-Trumbore, nearest positive t per ray (inf when missed); chunked to bound memory
    if len(Ro) > chunk: return np.concatenate([first_hit(Ro[i:i + chunk], Rd[i:i + chunk], T, chunk) for i in range(0, len(Ro), chunk)])
    e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; h = np.cross(Rd[:, None, :], e2[None]); a = (e1[None] * h).sum(-1)
    ok = np.abs(a) > 1e-14; f = np.where(ok, 1 / np.where(ok, a, 1), 0); s = Ro[:, None, :] - T[None, :, 0]
    u = f * (s * h).sum(-1); qv = np.cross(s, e1[None]); v = f * (Rd[:, None, :] * qv).sum(-1); t = f * (e2[None] * qv).sum(-1)
    hit = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 1e-9); return np.where(hit, t, np.inf).min(1)
def clip2(s, c):
    for i in range(3):
        a, q = c[i], c[(i + 1) % 3]; inp, s = s, []
        if not inp: break
        side = lambda p: (q[0] - a[0]) * (p[1] - a[1]) - (q[1] - a[1]) * (p[0] - a[0])
        for j in range(len(inp)):
            p, r = inp[j], inp[(j + 1) % len(inp)]; sp, sr = side(p), side(r)
            if sr >= 0:
                if sp < 0: t = sp / (sp - sr); s.append((p[0] + t * (r[0] - p[0]), p[1] + t * (r[1] - p[1])))
                s.append(r)
            elif sp >= 0: t = sp / (sp - sr); s.append((p[0] + t * (r[0] - p[0]), p[1] + t * (r[1] - p[1])))
    return s
def area2(p): return .5 * abs(sum(p[i][0] * p[i - 1][1] - p[i - 1][0] * p[i][1] for i in range(len(p)))) if len(p) > 2 else 0.0
def coplanar_pairs(groups):
    # groups: {label: triangles (n,3,3) metres}; triangles on one plane (|n.n'| > 1 - 1e-9, offsets within 1e-6 m) are clipped pairwise
    items = []
    for lab, T in groups.items():
        for i, t in enumerate(T):
            n = np.cross(t[1] - t[0], t[2] - t[0]); ln = np.linalg.norm(n)
            if ln < 1e-14: continue
            n = n / ln; k = next(c for c in range(3) if abs(n[c]) > 0.1); n = n if n[k] > 0 else -n; items.append((lab, i, n, float(n @ t[0]), t))
    hits, pairs = [], 0
    allit = items; byk = collections.defaultdict(list)                                 # coarse direction key, exact tests below
    for idx, it in enumerate(allit): byk[(tuple(np.round(it[2], 4)))].append(idx)
    for dirk, idxs in byk.items():
        idxs.sort(key=lambda i: allit[i][3])
        for x in range(len(idxs)):
            i = allit[idxs[x]]
            for y in range(x + 1, len(idxs)):
                j = allit[idxs[y]]
                if j[3] - i[3] > 1e-6: break
                if abs(i[2] @ j[2]) < 1 - 1e-9 or (i[0] == j[0] and i[1] == j[1]): continue
                n = i[2]; u = np.cross(n, [1, 0, 0] if abs(n[0]) < 0.9 else [0, 1, 0]); u /= np.linalg.norm(u); v = np.cross(n, u)
                a = [(float(p @ u), float(p @ v)) for p in i[4]]; b = [(float(p @ u), float(p @ v)) for p in j[4]]
                if max(p[0] for p in a) <= min(p[0] for p in b) or max(p[0] for p in b) <= min(p[0] for p in a): continue
                if max(p[1] for p in a) <= min(p[1] for p in b) or max(p[1] for p in b) <= min(p[1] for p in a): continue
                ccw = lambda t: t if (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[1][1] - t[0][1]) * (t[2][0] - t[0][0]) > 0 else [t[0], t[2], t[1]]
                pairs += 1; ar = area2(clip2(list(ccw(a)), ccw(b)))
                if ar > 1e-6: hits.append({"a": [i[0], i[1]], "b": [j[0], j[1]], "area_mm2": round(ar * 1e6, 4)})
    return pairs, hits
# context parts in file metres (placed at their manifest origin; file y = -Unreal y)
CTXT = {}
for pid in ("part_00077", "part_00079", "part_00089", "part_00100", "part_00095", "part_00106"):
    m = model_mesh(FBX0, pid); V, T = tris_of(m); o = MAN[pid]["origin"]; V = V + np.array([o[0] / 100, -o[1] / 100, o[2] / 100]); CTXT[pid] = V[T]
# inside sign of the original solid (file space is mirrored relative to Unreal)
probe = np.array([[8.00, 1.30, 0.90], [8.40, 0.0, 0.86]]); W0 = winding(probe, OTRI); assert np.all(np.abs(np.abs(W0) - 1) < 1e-6), W0; SIGN = float(np.sign(W0[0]))
def raw_coplanar_baseline():
    p, h = coplanar_pairs(dict({"part_00076": OTRI}, **CTXT)); return {"pairsClipped": p, "positiveAreaPairs": len(h), "hits": h}
REP["originalCoplanar"] = raw_coplanar_baseline()
# support rays (file metres): zone -> origin grid on a footprint + direction
def grid(a0, a1, b0, b1, step=0.02, inset=0.005):
    A = np.arange(a0 + inset, a1 - inset + 1e-9, step); Bb = np.arange(b0 + inset, b1 - inset + 1e-9, step); return np.array([(x, y) for x in A for y in Bb])
def box_file(lo_ue, hi_ue, pad=0.005):                   # Unreal cm box -> file metres box, +0.5 cm
    a = np.array([lo_ue[0], -hi_ue[1], lo_ue[2]]) / 100 - pad; b = np.array([hi_ue[0], -lo_ue[1], hi_ue[2]]) / 100 + pad; return a, b
def zone_rays():
    # rays cross each footprint; only rays whose ORIGINAL hit point lies inside the part's box (+0.5 cm) count as resting / contact faces
    Z = {}
    for pid in ("part_00089", "part_00100", "part_00077", "part_00079"):
        lo, hi = MAN[pid]["boundsMin"], MAN[pid]["boundsMax"]; g = grid(lo[0] / 100, hi[0] / 100, -hi[1] / 100, -lo[1] / 100)
        Z[pid + " " + MAN[pid]["name"]] = (np.c_[g, np.full(len(g), 1.15)], np.array([0, 0, -1.0]), box_file(lo, hi))
    g = grid(8.065, 8.835, -0.735, 0.735); Z["n00075 pedestal (from below)"] = (np.c_[g, np.full(len(g), 0.70)], np.array([0, 0, 1.0]), box_file((806.5, -73.5, 8.5), (883.5, 73.5, 80)))
    g = grid(-2.25, 2.25, -0.03, 1.00); Z["n01179 sill (from the bow side)"] = (np.c_[np.full(len(g), 9.20), g], np.array([-1.0, 0, 0]), box_file((887.5, -225, -3), (912.5, 225, 100)))
    for pid, y0, d in (("part_00095", 2.30, -1.0), ("part_00106", -2.30, 1.0)):
        lo, hi = MAN[pid]["boundsMin"], MAN[pid]["boundsMax"]; g = grid(lo[0] / 100, hi[0] / 100, lo[2] / 100, hi[2] / 100)
        Z[pid + " " + MAN[pid]["name"] + " (side)"] = (np.c_[g[:, 0], np.full(len(g), y0), g[:, 1]], np.array([0, d, 0]), box_file(lo, hi))
    return Z
ZONES = zone_rays(); ZHIT0 = {}
for k, (o, d, (bl, bh)) in ZONES.items():
    t0 = first_hit(o, np.broadcast_to(d, o.shape).copy(), OTRI); hp = o + d * np.where(np.isfinite(t0), t0, 0)[:, None]
    ZHIT0[k] = np.where(np.isfinite(t0) & np.all((hp >= bl) & (hp <= bh), axis=1), t0, np.inf)
# ---------------------------------------------------------------- per file
BUDGET = {"SM_ConsoleShell_A": CON["originalTriangles"], "SM_ConsoleShell_B_LOD0": CON["initialDeliveryBudget"]["lod0TrianglesMax"],
          "SM_ConsoleShell_B_LOD1": CON["initialDeliveryBudget"]["lod1TrianglesMax"], "SM_ConsoleShell_B_LOD2": CON["initialDeliveryBudget"]["lod2TrianglesMax"]}
RES = 2048
for path in sorted(glob.glob(os.path.join(CAND, "fbx", "*.fbx"))):
    name = os.path.splitext(os.path.basename(path))[0]; r = {"sha256": sha(path), "bytes": os.path.getsize(path)}; REP["files"][name] = r
    top = parse_fbx(path); objs = find(top, "Objects")[0][2]
    r["objectNodes"] = sorted(collections.Counter(n[0] for n in objs).items())
    models = find(objs, "Model"); r["models"] = [(m[1][1].split(b"\x00")[0].decode(), m[1][2].decode()) for m in models]
    if len(models) != 1 or models[0][1][2] != b"Mesh": fail("%s: expected exactly one Mesh model, got %s" % (name, r["models"]))
    if any(n.upper().startswith(("UCX_", "UBX_", "USP_", "UCP_")) for n, _ in r["models"]): fail("%s: collision model inside" % name)
    if find(objs, "Texture") or find(objs, "Video"): fail("%s: texture / video nodes inside the FBX" % name)
    gs = {k: v for k, v in props70(find(top, "GlobalSettings")[0]).items() if k in GS_KEYS}; r["globalSettingsEqual"] = gs == GS0
    if gs != GS0: fail("%s: GlobalSettings differ %s vs %s" % (name, gs, GS0))
    m = model_mesh(path, r["models"][0][0]); lcl = {k: list(v) for k, v in m["lcl"].items() if k.startswith("Lcl")}; r["lcl"] = lcl
    if lcl != {k: list(v) for k, v in O["lcl"].items() if k.startswith("Lcl")}:
        fail("%s: Lcl transform %s differs from batch_000 part_00076 %s" % (name, lcl, {k: v for k, v in O["lcl"].items() if k.startswith("Lcl")}))
    r["materials"] = m["materials"]
    if not 1 <= len(m["materials"]) <= CON["initialDeliveryBudget"]["materialSlotsMax"]: fail("%s: %d material slots" % (name, len(m["materials"])))
    V, P = np.array(m["vertices"], np.float64), m["polygons"]
    if any(len(p) != 3 for p in P): fail("%s: non-triangle polygons" % name)
    T = np.array(P, np.int64); TR = V[T]; r["triangles"] = len(T); r["vertices"] = len(V)
    if len(T) > BUDGET[name] or (name == "SM_ConsoleShell_A" and len(T) != BUDGET[name]): fail("%s: %d triangles vs %d" % (name, len(T), BUDGET[name]))
    # closed, consistently wound, no degenerate triangle
    keyv = {}; vid = np.array([keyv.setdefault(tuple(v), len(keyv)) for v in V.tolist()]); TT = vid[T]; dire = collections.Counter()
    for a, b, c in TT.tolist(): dire.update([(a, b), (b, c), (c, a)])
    und = collections.Counter(); [und.update([tuple(sorted(e))]) for e in dire.elements()]
    r["weldedVertices"] = len(keyv); r["openOrNonManifoldEdges"] = sum(1 for e, n in und.items() if n != 2); r["inconsistentlyWoundEdges"] = sum(1 for e, n in dire.items() if n != 1 or dire.get((e[1], e[0]), 0) != 1)
    if r["openOrNonManifoldEdges"] or r["inconsistentlyWoundEdges"]: fail("%s: not a closed consistently wound solid %s/%s" % (name, r["openOrNonManifoldEdges"], r["inconsistentlyWoundEdges"]))
    ar = 0.5 * np.linalg.norm(np.cross(TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]), axis=1); r["minTriangleAreaMm2"] = round(float(ar.min()) * 1e6, 5)
    if ar.min() < 1e-10: fail("%s: degenerate triangle" % name)
    vol = float(np.einsum("ij,ij->i", TR[:, 0], np.cross(TR[:, 1], TR[:, 2])).sum() / 6); r["volumeLitres"] = round(abs(vol) * 1000, 4)
    r["windingSameAsOriginal"] = bool(np.sign(vol) == np.sign(np.einsum("ij,ij->i", OTRI[:, 0], np.cross(OTRI[:, 1], OTRI[:, 2])).sum()))
    if not r["windingSameAsOriginal"]: fail("%s: winding flipped against the original" % name)
    # envelope vs contract (Unreal cm)
    U = ue(V); lo, hi = U.min(0), U.max(0); cmin, cmax = np.array(CON["referenceBoundsMinCm"]), np.array(CON["referenceBoundsMaxCm"])
    r["boundsMinCm"], r["boundsMaxCm"] = lo.round(5).tolist(), hi.round(5).tolist()
    r["envelopeOutsideCm"] = round(float(max(0, (cmin - lo).max(), (hi - cmax).max())), 6); r["envelopeInsetCm"] = (np.maximum(lo - cmin, cmax - hi)).round(5).tolist()
    if r["envelopeOutsideCm"] > CON["maxOutsideReferenceCm"]: fail("%s: envelope %.4f cm outside" % (name, r["envelopeOutsideCm"]))
    # every vertex, edge midpoint and centroid against the original solid
    S = np.unique(np.concatenate([V, TR.mean(1), (TR[:, 0] + TR[:, 1]) / 2, (TR[:, 1] + TR[:, 2]) / 2, (TR[:, 2] + TR[:, 0]) / 2]), axis=0)
    d = pt_tri_dist(S, OTRI); w = SIGN * winding(S, OTRI); outside = (w < 0.5) & (d > 1e-9)
    r["samples"] = len(S); r["maxOutsideOriginalCm"] = round(float(d[outside].max() * 100) if outside.any() else 0.0, 6)
    if outside.any(): r["maxOutsideAtUE"] = ue(S[outside][[int(np.argmax(d[outside]))]])[0].round(3).tolist(); r["samplesOutsideOver0p01Cm"] = int((d[outside] > 1e-4).sum())
    r["maxInsideDepthCm"] = round(float(d[~outside].max() * 100), 6)
    if r["maxOutsideOriginalCm"] > CON["maxOutsideReferenceCm"]: fail("%s: %.4f cm outside the original solid" % (name, r["maxOutsideOriginalCm"]))
    if r["maxInsideDepthCm"] > CON["maxLocalInwardDetailCm"] + 1e-4: fail("%s: detail %.4f cm deep" % (name, r["maxInsideDepthCm"]))
    # folded faces: triangle normal against the normal of the nearest original triangle (groove walls sit at ~0 and pass)
    ARGMIN = True; _, near = pt_tri_dist(TR.mean(1), OTRI); ARGMIN = False
    on = np.cross(OTRI[:, 1] - OTRI[:, 0], OTRI[:, 2] - OTRI[:, 0]); on /= np.linalg.norm(on, axis=1)[:, None]
    tn = np.cross(TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]); tn /= np.maximum(np.linalg.norm(tn, axis=1), 1e-30)[:, None]
    fd = (tn * on[near]).sum(1); r["foldedTriangles"] = int((fd < -0.3).sum()); r["minNormalAgreement"] = round(float(fd.min()), 4)
    if r["foldedTriangles"]: fail("%s: %d folded triangles" % (name, r["foldedTriangles"]))
    # triangles parallel to their nearest original face (agreement > 0.999999: flat faces, groove floors) must export their exact face
    # normal at every corner
    cn = np.array(m["normals"][""], np.float64).reshape(-1, 3, 3); cn /= np.linalg.norm(cn, axis=2)[..., None]
    flat = fd > 0.999999; dev = np.degrees(np.arccos(np.clip((cn[flat] * tn[flat][:, None, :]).sum(2), -1, 1)))
    r["flatTriangles"] = int(flat.sum()); r["flatNormalMaxDeviationDeg"] = round(float(dev.max()) if flat.any() else 0.0, 4)
    if r["flatNormalMaxDeviationDeg"] > 0.5: fail("%s: flat-face corner normals deviate up to %.2f deg" % (name, r["flatNormalMaxDeviationDeg"]))
    # A: stored data untouched
    if name == "SM_ConsoleShell_A":
        r["verticesBitIdentical"] = bool(np.array_equal(V, OV)); r["indicesIdentical"] = P == O["polygons"]
        n1, n0 = np.array(m["normals"][""]), np.array(O["normals"][""]); r["normalsMaxDiff"] = float(np.abs(n1 - n0).max())
        s1, s0 = np.array(m["uvs"]["SourceProjection"]), np.array(O["uvs"]["SourceProjection"]); r["sourceProjectionMaxDiff"] = float(np.abs(s1 - s0).max())
        if not (r["verticesBitIdentical"] and r["indicesIdentical"]) or r["normalsMaxDiff"] > 1e-6 or r["sourceProjectionMaxDiff"] != 0.0:
            fail("A changed stored data: %s" % {k: r[k] for k in ("verticesBitIdentical", "indicesIdentical", "normalsMaxDiff", "sourceProjectionMaxDiff")})
    # supports
    r["supports"] = {}
    for zk, (o, dvec, _) in ZONES.items():
        t0 = ZHIT0[zk]; on = np.isfinite(t0); t1 = first_hit(o[on], np.broadcast_to(dvec, o[on].shape).copy(), TR)
        dev = np.abs(np.where(np.isfinite(t1), t1, 1e9) - t0[on]); r["supports"][zk] = {"rays": int(on.sum()), "maxDeviationCm": round(float(dev.max() * 100) if on.any() else 0.0, 6)}
        if on.any() and dev.max() > 0: r["supports"][zk]["worstRayOriginUE"] = ue(o[on][[int(np.argmax(dev))]])[0].round(3).tolist()
        if on.any() and dev.max() > CON["maxOutsideReferenceCm"] / 100: fail("%s: support under %s changed by %.4f cm" % (name, zk, dev.max() * 100))
    # coplanar overlap: inside the piece and against the context parts, compared with the original's own baseline
    pairs, hits = coplanar_pairs(dict({name: TR}, **CTXT)); base = {(tuple(h["a"]), tuple(h["b"])) for h in REP["originalCoplanar"]["hits"]}
    new = [h for h in hits if h["a"][0] == name or h["b"][0] == name]; r["coplanar"] = {"pairsClipped": pairs, "overlapsInvolvingCandidate": new}
    orig_n = sum(1 for h in REP["originalCoplanar"]["hits"] if "part_00076" in (h["a"][0], h["b"][0]))
    if len(new) > orig_n: fail("%s: %d coplanar overlaps > 1 mm2 (original part had %d)" % (name, len(new), orig_n))
    # UV0
    uv = np.array(m["uvs"]["UVMap"], np.float64).reshape(-1, 3, 2); r["uvLayers"] = list(m["uvs"])
    if list(m["uvs"]) != ["UVMap", "SourceProjection"]: fail("%s: UV layers %s" % (name, list(m["uvs"])))
    r["uvRange"] = [float(uv.min()), float(uv.max())]
    if uv.min() < 0 or uv.max() > 1:
        ov = np.where((uv.min((1, 2)) < 0) | (uv.max((1, 2)) > 1))[0]; nrm = np.cross(TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0])
        r["uvOverflow"] = [{"tri": int(i), "centreUE": ue(TR[i].mean(0)[None])[0].round(2).tolist(), "normalUE": (nrm[i] / np.linalg.norm(nrm[i]) * [1, -1, 1]).round(3).tolist(),
                            "uv": uv[i].round(5).tolist()} for i in ov[:8]]
        fail("%s: UVMap outside 0..1 (%d triangles)" % (name, len(ov)))
    cnt = np.zeros((RES, RES), np.uint16)
    for t in uv * RES:
        x0, x1 = int(max(0, math.floor(t[:, 0].min()))), int(min(RES - 1, math.ceil(t[:, 0].max()))); y0, y1 = int(max(0, math.floor(t[:, 1].min()))), int(min(RES - 1, math.ceil(t[:, 1].max())))
        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5); den = (t[1, 1] - t[2, 1]) * (t[0, 0] - t[2, 0]) + (t[2, 0] - t[1, 0]) * (t[0, 1] - t[2, 1])
        if abs(den) < 1e-12: continue
        l1 = ((t[1, 1] - t[2, 1]) * (X - t[2, 0]) + (t[2, 0] - t[1, 0]) * (Y - t[2, 1])) / den; l2 = ((t[2, 1] - t[0, 1]) * (X - t[2, 0]) + (t[0, 0] - t[2, 0]) * (Y - t[2, 1])) / den
        inside = (l1 > 1e-6) & (l2 > 1e-6) & (1 - l1 - l2 > 1e-6); cnt[y0:y1 + 1, x0:x1 + 1] += inside.astype(np.uint16)
    r["uvOverlapPixels"] = int((cnt > 1).sum()); r["uvCoveredFraction"] = round(float((cnt > 0).mean()), 4)
    if r["uvOverlapPixels"]: fail("%s: %d overlapping UV0 pixels" % (name, r["uvOverlapPixels"]))
    uva = 0.5 * np.abs((uv[:, 1, 0] - uv[:, 0, 0]) * (uv[:, 2, 1] - uv[:, 0, 1]) - (uv[:, 2, 0] - uv[:, 0, 0]) * (uv[:, 1, 1] - uv[:, 0, 1]))
    dens = np.sqrt(uva * RES * RES / (ar * 1e4)); big = ar > 1e-6
    r["texelsPerCm"] = {"min": round(float(dens[big].min()), 2), "median": round(float(np.median(dens[big])), 2), "max": round(float(dens[big].max()), 2)}
    print("CHECKED", name, r["triangles"], "out", r["maxOutsideOriginalCm"], "in", r["maxInsideDepthCm"], "uvOverlap", r["uvOverlapPixels"], flush=True)
for need in BUDGET:
    if need not in REP["files"]: fail("missing FBX " + need)
# ---------------------------------------------------------------- textures
REP["textures"] = {}
for p in sorted(glob.glob(os.path.join(CAND, "textures", "*.png"))):
    im = Image.open(p); a = np.asarray(im.convert("RGB")).astype(np.float64) / 255; k = os.path.basename(p)
    t = {"size": list(im.size), "mode": im.mode, "sha256": sha(p), "mean": a.reshape(-1, 3).mean(0).round(4).tolist(), "min": a.reshape(-1, 3).min(0).round(4).tolist(), "max": a.reshape(-1, 3).max(0).round(4).tolist()}
    if max(im.size) > CON["initialDeliveryBudget"]["textureSizeMax"]: fail("%s larger than 2048" % k)
    if "_Normal" in k:
        n = a * 2 - 1; t["meanLength"] = round(float(np.linalg.norm(n, axis=2).mean()), 4); t["pixelsFacingAway"] = int((n[..., 2] < 0).sum())
        if t["pixelsFacingAway"] > 0: fail("%s: %d normal-map texels point below the surface" % (k, t["pixelsFacingAway"]))
    REP["textures"][k] = t
sets = collections.Counter(k.split("_")[2] for k in REP["textures"]); REP["textureSetsPerVariant"] = dict(sets)
if any(v != 3 for v in sets.values()) or sorted(sets) != ["A", "B"]: fail("texture sets %s (expected A and B, 3 maps each)" % dict(sets))
REP["pass"] = not FAIL
json.dump(REP, open(OUTP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("CHECK_SHELL", "PASS" if not FAIL else "FAIL %d" % len(FAIL), flush=True); sys.exit(1 if FAIL else 0)
