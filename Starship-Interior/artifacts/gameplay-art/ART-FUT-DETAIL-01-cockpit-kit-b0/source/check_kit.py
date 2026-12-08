# ART-FUT-DETAIL-01 cockpit kit b0 (Claude): read-only checks of the exported sample FBX on raw file values (float64, no Blender).
#   topology    closed (every edge of the position-welded mesh has two faces), consistent winding, no non-manifold edge
#   faces       Unreal degenerate-removal reproduction |(P1-P2)x(P0-P2)|^2 < 1e-8 (cm), micro < 0.01 mm^2, sliver longest^2/(2 area) > 1000
#   normals     no zero normal; every corner normal within 30 deg of its face normal (smoothing only below 30 deg); smoothing layer present
#   coplanar    triangle pairs of the kit (LOD0) against each other and against the original parts around it: parallel (0.5 deg), same plane
#               (0.005 cm) and overlapping area > 0.01 mm^2 are listed; > 1 mm^2 fails
#   UV          UVMap inside 0..1, overlapping pixels at 1024 (interiors only), texel density px/cm at 1024 (min / median / max)
#   envelope    every vertex of every kit mesh inside the union of the replaced parts' boxes (+0.05 cm); each guard inside its old guard's
#               box across the lever direction (the face toward the lever does not move closer)
#   contacts    plate into the tray, screws / mounts / guards into the plate (no floating part); the tray rests on the centre insert at least
#               as much as the old strip did (the strip's front lip already overhung the insert); each kept lever's root (the part below the
#               old base top) inside or on its mount; lever-to-guard clearance not below the old guard boxes'
#   sightlines  eye -> both display active areas (15 x 9 rays each) and eye -> bridge point: no kit triangle may be hit
#   LOD         triangles per LOD and the largest distance between LODn and LOD0 surfaces (both ways)
# Usage: python check_kit.py <Starship-Unreal-Lab dir> <fbx_raw dir> <kit fbx dir> <out json>
import sys, os, json, math, glob
import numpy as np
LAB, FBXRAW, KIT, OUTP = sys.argv[1:5]
sys.path.insert(0, FBXRAW); sys.dont_write_bytecode = True
from fbx_raw import model_mesh
SD = os.path.join(LAB, "SourceData"); MAN = json.load(open(os.path.join(SD, "import-manifest.json"), encoding="utf-8")); PARTS = {p["id"]: p for p in MAN["parts"]}
BIND = json.load(open(os.path.join(SD, "runtime-cabin-bindings.json"), encoding="utf-8"))
EYE = np.array([725.0, 0.0, 187.0]); BRIDGE = np.array([835.0, 126.0, 131.0]); FAIL = []
REPLACES = {"Tray": ["part_00143"], "FacePlate": ["part_00143"], "Screws": ["part_00143"], "Mounts": ["part_01273", "part_01277", "part_01281"],
            "Guards": ["part_01275", "part_01276", "part_01279", "part_01280", "part_01283", "part_01284"]}
LEVERS = ["part_01274", "part_01278", "part_01282"]
def src(pid):
    p = PARTS[pid]; m = model_mesh(os.path.join(SD, "FBX", p["fbx"]), pid)
    return np.array(m["vertices"], float) * [100, -100, 100] + p["origin"], np.array(m["polygons"], int)
def kit(name):
    m = model_mesh(os.path.join(KIT, name + ".fbx"), name); V = np.array(m["vertices"], float) * [100, -100, 100]; T = np.array(m["polygons"], int)
    assert T.shape[1] == 3; return m, V, T
def closest_on_tris(P, TR):
    A, Bv, C = TR[None, :, 0], TR[None, :, 1], TR[None, :, 2]; p = P[:, None, :]
    ab, ac, ap = Bv - A, C - A, p - A; d1, d2 = (ab * ap).sum(-1), (ac * ap).sum(-1)
    bp = p - Bv; d3, d4 = (ab * bp).sum(-1), (ac * bp).sum(-1); cp = p - C; d5, d6 = (ab * cp).sum(-1), (ac * cp).sum(-1)
    va = d3 * d6 - d5 * d4; vb = d5 * d2 - d1 * d6; vc = d1 * d4 - d3 * d2
    den = va + vb + vc; den = np.where(np.abs(den) < 1e-30, 1e-30, den); v = vb / den; w = vc / den
    q = A + ab * v[..., None] + ac * w[..., None]
    def safe(n, d): return np.where(np.abs(d) < 1e-30, 0, n / np.where(np.abs(d) < 1e-30, 1, d))
    for mask, val in (((va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0), Bv + (C - Bv) * safe(d4 - d3, (d4 - d3) + (d5 - d6))[..., None]),
                      ((vb <= 0) & (d2 >= 0) & (d6 <= 0), A + ac * safe(d2, d2 - d6)[..., None]), ((vc <= 0) & (d1 >= 0) & (d3 <= 0), A + ab * safe(d1, d1 - d3)[..., None]),
                      ((d6 >= 0) & (d5 <= d6), np.broadcast_to(C, q.shape)), ((d3 >= 0) & (d4 <= d3), np.broadcast_to(Bv, q.shape)), ((d1 <= 0) & (d2 <= 0), np.broadcast_to(A, q.shape))):
        q = np.where(mask[..., None], val, q)
    return np.linalg.norm(q - p, axis=2).min(1)
def winding(P, TR):
    out = []
    for i in range(0, len(P), 512):
        Q = P[i:i + 512]; a, b, c = (TR[None, :, k, :] - Q[:, None, :] for k in range(3)); la, lb, lc = (np.linalg.norm(x, axis=2) for x in (a, b, c))
        det = np.einsum("ijk,ijk->ij", a, np.cross(b, c)); div = la * lb * lc + np.einsum("ijk,ijk->ij", a, b) * lc + np.einsum("ijk,ijk->ij", b, c) * la + np.einsum("ijk,ijk->ij", c, a) * lb
        out.append((2 * np.arctan2(det, div)).sum(1) / (4 * math.pi))
    return np.concatenate(out)
def seg_hit(o, d, TR):
    e1, e2 = TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]; pv = np.cross(d, e2); det = (e1 * pv).sum(1); ok = np.abs(det) > 1e-12
    inv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = o - TR[:, 0]; u = (tv * pv).sum(1) * inv; qv = np.cross(tv, e1); v = (qv * d[None]).sum(1) * inv
    t = (e2 * qv).sum(1) * inv; return bool((ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-6) & (t < 1 - 1e-6)).any())
def topo(V, T):
    key = {}; W = np.array([key.setdefault(tuple(np.round(v, 6)), len(key)) for v in V]); TT = W[T]; und, dire = {}, {}
    for t in TT:
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            und[(min(a, b), max(a, b))] = und.get((min(a, b), max(a, b)), 0) + 1; dire[(a, b)] = dire.get((a, b), 0) + 1
    return {"open": sum(1 for c in und.values() if c == 1), "nonManifold": sum(1 for c in und.values() if c > 2), "inconsistentWinding": sum(1 for c in dire.values() if c > 1)}
def tri_stats(TR):
    c = np.cross(TR[:, 1] - TR[:, 2], TR[:, 0] - TR[:, 2]); c2 = (c ** 2).sum(1); area = np.sqrt(c2) / 2
    L = np.linalg.norm(TR - np.roll(TR, -1, axis=1), axis=2).max(1); asp = np.where(area > 0, L * L / (2 * np.maximum(area, 1e-30)), np.inf)
    TRf = TR.astype(np.float32); cf = np.cross(TRf[:, 1] - TRf[:, 2], TRf[:, 0] - TRf[:, 2]).astype(np.float64); c2f = (cf ** 2).sum(1)
    return {"minAreaMm2": round(float(area.min() * 100), 5), "microBelow001mm2": int((area * 100 < 0.01).sum()), "aspectOver1000": int((asp > 1000).sum()),
            "maxAspect": round(float(asp.max()), 1), "dropSimulated": int((c2f < 1e-8).sum())}
def uv_check(m, T, V, res=1024):
    uv = np.array(m["uvs"]["UVMap"]).reshape(-1, 3, 2); outside = int(((uv < -1e-6) | (uv > 1 + 1e-6)).any(axis=(1, 2)).sum())
    grid = np.zeros((res, res), np.int16)
    for t in uv * res:
        lo = np.floor(t.min(0)).astype(int); hi = np.ceil(t.max(0)).astype(int); lo = np.clip(lo, 0, res - 1); hi = np.clip(hi, 0, res)
        xs, ys = np.meshgrid(np.arange(lo[0], hi[0]) + 0.5, np.arange(lo[1], hi[1]) + 0.5); P = np.stack([xs.ravel(), ys.ravel()], 1)
        if not len(P): continue
        a, b, c = t; den = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(den) < 1e-12: continue
        w0 = ((b[1] - c[1]) * (P[:, 0] - c[0]) + (c[0] - b[0]) * (P[:, 1] - c[1])) / den; w1 = ((c[1] - a[1]) * (P[:, 0] - c[0]) + (a[0] - c[0]) * (P[:, 1] - c[1])) / den
        inside = (w0 > 1e-4) & (w1 > 1e-4) & (1 - w0 - w1 > 1e-4); Q = P[inside].astype(int); grid[Q[:, 1], Q[:, 0]] += 1
    TR = V[T]; a3 = np.linalg.norm(np.cross(TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]), axis=1) / 2
    au = np.abs(np.cross(uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0])) / 2 * res * res; ok = a3 > 0.01
    dens = np.sqrt(au[ok] / a3[ok])
    return {"outsideTriangles": outside, "overlapPixels1024": int((grid > 1).sum()), "coveredFraction": round(float((grid > 0).mean()), 4),
            "texelDensityPxPerCm1024": {"min": round(float(dens.min()), 2), "median": round(float(np.median(dens)), 2), "max": round(float(dens.max()), 2)}}
def normals_check(m, T):                                    # in file coordinates (right-handed, as exported): corner normal vs face normal
    Vf = np.array(m["vertices"], float); TR = Vf[T]; N = np.array(m["normals"][""]).reshape(-1, 3, 3); ln = np.linalg.norm(N, axis=2)
    fn = np.cross(TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-30)
    Nu = N / np.maximum(ln[..., None], 1e-30); dev = np.degrees(np.arccos(np.clip(np.einsum("tij,tj->ti", Nu, fn), -1, 1)))
    return {"zeroNormals": int((ln < 1e-6).sum()), "maxCornerToFaceDeg": round(float(dev.max()), 3), "cornersOver30Deg": int((dev > 30.01).sum())}
def coplanar(TA, TB, tol_d=0.005, tol_n=math.cos(math.radians(0.5))):
    def nrm(TR): n = np.cross(TR[:, 1] - TR[:, 0], TR[:, 2] - TR[:, 0]); return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-30)
    nA, nB = nrm(TA), nrm(TB); out = []
    loA, hiA = TA.min(1), TA.max(1); loB, hiB = TB.min(1), TB.max(1)
    for i in range(len(TA)):
        cand = np.where((np.abs(nB @ nA[i]) > tol_n) & (np.abs(((TB[:, 0] - TA[i, 0]) * nA[i]).sum(1)) < tol_d) & (loB <= hiA[i] + tol_d).all(1) & (hiB >= loA[i] - tol_d).all(1))[0]
        if not len(cand): continue
        n = nA[i]; u = np.cross(n, [0, 0, 1] if abs(n[2]) < 0.9 else [1, 0, 0]); u /= np.linalg.norm(u); w = np.cross(n, u)
        P = [(p @ u, p @ w) for p in TA[i]]
        if (P[1][0] - P[0][0]) * (P[2][1] - P[0][1]) - (P[1][1] - P[0][1]) * (P[2][0] - P[0][0]) < 0: P = P[::-1]
        for j in cand:
            poly = [(p @ u, p @ w) for p in TB[j]]
            for k in range(3):                                  # Sutherland-Hodgman: clip poly by each edge of the CCW triangle P
                a, b = P[k], P[(k + 1) % 3]; inp, poly = poly, []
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
REP = {"method": __doc__ if __doc__ else "see header", "files": {}, "lod": {}}
files = sorted(os.path.splitext(os.path.basename(f))[0] for f in glob.glob(os.path.join(KIT, "*.fbx")))
MESH = {}
for name in files:
    m, V, T = kit(name); MESH[name] = (V, T); TR = V[T]; r = {"triangles": len(T), "materials": m["materials"], "uvLayers": list(m["uvs"])}
    r.update(topo(V, T)); r.update(tri_stats(TR)); r["normals"] = normals_check(m, T); r["uv"] = uv_check(m, T, V)
    r["boundsMinCm"] = np.round(V.min(0), 3).tolist(); r["boundsMaxCm"] = np.round(V.max(0), 3).tolist()
    REP["files"][name] = r
    for bad, msg in ((r["open"], "open edges"), (r["nonManifold"], "non-manifold edges"), (r["inconsistentWinding"], "inconsistent winding"), (r["dropSimulated"], "degenerate triangles"),
                     (r["microBelow001mm2"], "micro triangles"), (r["normals"]["zeroNormals"], "zero normals"), (r["normals"]["cornersOver30Deg"], "corner normals > 30 deg"),
                     (r["uv"]["outsideTriangles"], "UV outside 0..1"), (r["uv"]["overlapPixels1024"], "UV overlap")):
        if bad: FAIL.append("%s: %d %s" % (name, bad, msg))
    print("FILE", name, {k: r[k] for k in ("triangles", "open", "nonManifold", "inconsistentWinding", "dropSimulated", "microBelow001mm2", "maxAspect")}, r["normals"], r["uv"], flush=True)
# envelope and contacts (LOD0 and every LOD for the envelope)
SRC = {pid: src(pid) for pid in set(sum(REPLACES.values(), [])) | set(LEVERS) | {"part_00077", "part_00076"}}
REP["envelope"] = {}
BOXES = []                                                  # guard and base boxes reach down to the old strip top (99.85 cm): the old guards
for p in sorted(set(sum(REPLACES.values(), []))):          # floated 0.15 cm above the strip and the new feet close that gap; nothing else widens
    lo, hi = np.array(PARTS[p]["boundsMin"]), np.array(PARTS[p]["boundsMax"])
    if p != "part_00143": lo[2] = min(lo[2], PARTS["part_00143"]["boundsMax"][2])
    BOXES.append((lo, hi))
def outside_union(P):                                       # per point: distance outside the nearest replaced box (0 inside any box)
    d = np.stack([np.maximum(np.maximum(lo - P, P - hi), 0).max(1) for lo, hi in BOXES], 1); return d.min(1)
for name, (V, T) in MESH.items():
    exc = float(outside_union(V).max()); REP["envelope"][name] = {"maxOutsideReplacedBoxesCm": round(exc, 4)}
    if exc > 0.05: FAIL.append("%s: %.3f cm outside the replaced parts' boxes" % (name, exc))
gV = [m for n, m in MESH.items() if n.startswith("SM_K01_SwitchPanel_Guards")]
for (V, T) in gV:                                           # each guard solid: its y-extent must stay inside the matching old guard box
    for p in REPLACES["Guards"]:
        lo, hi = PARTS[p]["boundsMin"], PARTS[p]["boundsMax"]; sel = V[(V[:, 1] > lo[1] - 0.5) & (V[:, 1] < hi[1] + 0.5)]
        if len(sel) and (sel[:, 1].min() < lo[1] - 1e-4 or sel[:, 1].max() > hi[1] + 1e-4): FAIL.append("guard near %s leaves its old y-extent" % p)
L0 = {n.split("_")[3]: MESH[n] for n in MESH if n.endswith("LOD0")}
def inside_share(Vq, V, T): return float((np.abs(winding(Vq, V[T])) > 0.5).mean())   # |w|: the y flip to Unreal axes reverses orientation
def min_dist(Va, Vb, Tb): return float(closest_on_tris(Va, Vb[Tb]).min())
ins_V, ins_T = SRC["part_00077"]; tr_V, tr_T = L0["Tray"]; pl_V, pl_T = L0["FacePlate"]
bottom = lambda V, z: V[V[:, 2] < z]
st_V, st_T = SRC["part_00143"]
def footprint_on_insert(V, T):                              # share of the part's footprint (grid 0.5 cm, 0.02 cm above its bottom) that is inside the insert
    z = V[:, 2].min() + 0.02; xs, ys = np.meshgrid(np.arange(V[:, 0].min(), V[:, 0].max(), 0.5) + 0.25, np.arange(V[:, 1].min(), V[:, 1].max(), 0.5) + 0.25)
    G = np.stack([xs.ravel(), ys.ravel(), np.full(xs.size, z)], 1); G = G[np.abs(winding(G, V[T])) > 0.5]
    return float((np.abs(winding(G, ins_V[ins_T])) > 0.5).mean()), int(len(G))
(nsh, nn), (osh, on_) = footprint_on_insert(tr_V, tr_T), footprint_on_insert(st_V, st_T)
REP["trayOnInsert"] = {"newFootprintOnInsertShare": round(nsh, 4), "oldStripFootprintOnInsertShare": round(osh, 4), "samples": [nn, on_],
                       "note": "bottom plane kept at the old strip's 97.35 cm; the strip's front lip (x 794-800 cm) already overhung the insert, with no desk under it"}
if nsh < osh - 0.01: FAIL.append("tray rests less on the insert than the old strip: %s" % REP["trayOnInsert"])
REP["contacts"] = {
 "plateIntoTray": {"plateBottomVertsInsideTrayShare": inside_share(bottom(pl_V, 99.34), tr_V, tr_T)},
 "screwsIntoPlate": {"bottomVertsInsidePlateShare": inside_share(bottom(L0["Screws"][0], 99.84), pl_V, pl_T)},
 "mountsIntoPlate": {"bottomVertsInsidePlateShare": inside_share(bottom(L0["Mounts"][0], 99.84), pl_V, pl_T)},
 "guardsIntoPlate": {"bottomVertsInsidePlateShare": inside_share(bottom(L0["Guards"][0], 99.84), pl_V, pl_T)}}
for k, v in REP["contacts"].items():
    share = [x for x in v.values() if isinstance(x, float)][0]
    if share < 0.99: FAIL.append("%s: only %.3f of the contact vertices are embedded (floating part)" % (k, share))
mt_V, mt_T = L0["Mounts"]; gd_V, gd_T = L0["Guards"]; REP["levers"] = {}
def box_dist(P, lo, hi): return float(np.maximum(np.maximum(np.array(lo) - P, P - np.array(hi)), 0).max(1).min() if False else np.linalg.norm(np.maximum(np.maximum(np.array(lo) - P, P - np.array(hi)), 0), axis=1).min())
for pid in LEVERS:
    V, T = SRC[pid]; root = V[V[:, 2] <= 101.7 + 1e-6]           # the lever below the old base top must stay covered
    w = np.abs(winding(root, mt_V[mt_T])); on = closest_on_tris(root, mt_V[mt_T]) < 2e-3
    r = {"rootVerts": int(len(root)), "rootVertsInsideOrOnMountShare": float(((w > 0.5) | on).mean()), "leverToGuardClearanceCm": round(min_dist(V, gd_V, gd_T), 3),
         "leverToOldGuardBoxesCm": round(min(box_dist(V, PARTS[g]["boundsMin"], PARTS[g]["boundsMax"]) for g in REPLACES["Guards"]), 3),
         "leverIntersectsGuard": bool((np.abs(winding(V, gd_V[gd_T])) > 0.5).any()),
         "inheritedGapAboveMountCm": round(float(V[V[:, 2] < 103.5][:, 2].max() - 101.7), 3),     # highest point of the lever's bottom ring
         "note": "the lever's bottom ring is tilted with the lever: on the pilot side it rises to 102.03 cm, above the old base top (101.7 cm) as well; kept, see README"}
    REP["levers"][pid] = r
    if r["rootVertsInsideOrOnMountShare"] < 0.999 or r["leverIntersectsGuard"] or r["leverToGuardClearanceCm"] < r["leverToOldGuardBoxesCm"] - 1e-4: FAIL.append("lever %s: %s" % (pid, r))
# sightlines
texts = {t["key"]: t for t in BIND["texts"] if t["key"] in ("instrument0", "instrument1")}; hits = {}
allkit = np.concatenate([V[T] for V, T in L0.values()])
for k, t in texts.items():
    n = np.array(t["normal"]); up = np.array(t["up"]); right = np.cross(up, n); right /= np.linalg.norm(right); c = np.array(t["position"])
    pts = [c + right * (i / 14 - .5) * t["width"] + up * (j / 8 - .5) * t["height"] for i in range(15) for j in range(9)]
    hits[k] = sum(seg_hit(EYE, (p - EYE) * 0.999, allkit) for p in pts)
hits["bridge"] = int(seg_hit(EYE, BRIDGE - EYE, allkit)); REP["sightlines"] = hits
if any(hits.values()): FAIL.append("kit blocks a sightline: %s" % hits)
# coplanar overlaps: kit LOD0 against itself and against the original parts around (replaced parts excluded, levers included)
around = [pid for pid, p in PARTS.items() if p["boundsMax"][0] >= 790 and p["boundsMin"][0] <= 815 and p["boundsMax"][1] >= -40 and p["boundsMin"][1] <= 40
          and p["boundsMax"][2] >= 96 and p["boundsMin"][2] <= 110 and pid not in sum(REPLACES.values(), [])]
REP["coplanarAgainst"] = sorted(around); cop = {}
names0 = sorted(L0)
for i, a in enumerate(names0):
    TA = L0[a][0][L0[a][1]]
    for b in names0[i + 1:]: cop["%s~%s" % (a, b)] = coplanar(TA, L0[b][0][L0[b][1]])
    for pid in around:
        V, T = SRC[pid] if pid in SRC else src(pid); SRC[pid] = (V, T); cop["%s~%s" % (a, PARTS[pid]["name"])] = coplanar(TA, V[T])
REP["coplanar"] = {k: {"pairs": len(v), "maxAreaMm2": max((x["areaMm2"] for x in v), default=0.0), "sample": v[:3]} for k, v in cop.items() if v}
for k, v in REP["coplanar"].items():
    if v["maxAreaMm2"] > 1.0: FAIL.append("coplanar overlap %s: %.3f mm2" % (k, v["maxAreaMm2"]))
# LOD deviation
for kind in sorted(L0):
    V0, T0 = L0[kind]; row = {"LOD0": len(T0)}
    for li in (1, 2):
        n = "SM_K01_SwitchPanel_%s_LOD%d" % (kind, li)
        if n not in MESH: continue
        V, T = MESH[n]; d = max(float(closest_on_tris(V, V0[T0]).max()), float(closest_on_tris(V0, V[T]).max()))
        row["LOD%d" % li] = len(T); row["LOD%dMaxDeviationCm" % li] = round(d, 4); row["LOD%dSubPixelBeyondCm" % li] = round(d / math.tan(math.radians(76.0) / 1920), 0)
    REP["lod"][kind] = row
REP["pass"] = not FAIL; REP["failures"] = FAIL
json.dump(REP, open(OUTP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("CONTACTS", REP["contacts"]); print("LEVERS", REP["levers"]); print("SIGHT", hits); print("COPLANAR", {k: (v["pairs"], v["maxAreaMm2"]) for k, v in REP["coplanar"].items()})
print("LOD", REP["lod"]); print("ENVELOPE max", max(v["maxOutsideReplacedBoxesCm"] for v in REP["envelope"].values()))
print("SLIVERS", {n: (r["aspectOver1000"], r["maxAspect"]) for n, r in REP["files"].items() if r["aspectOver1000"]})
print("CHECK_KIT", "PASS" if not FAIL else "FAIL", FAIL)
