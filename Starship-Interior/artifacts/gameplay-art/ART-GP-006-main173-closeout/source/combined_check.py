# ART-GP-006 MAIN-172 fix (Claude): ART-GP-006A (near slice, r3) x ART-GP-006B (spine / ring, r2) combined evidence, CPU only:
#   1 intersections between the two batches: every LOD0 triangle pair whose AABBs overlap is tested exactly (each of the 6 edges
#     against the other triangle, Moller-Trumbore in float64); intersecting piece pairs are listed with the region they meet in
#   2 3D minimum distances (exact triangle-triangle: vertex-face both ways + edge-edge) for every cross-batch pair that does not
#     intersect and lies within 60 m, incl. the spine over the 006A repair cradle
#   3 root-collar embedment in the heavy-berth wall (x 285) measured on the OBJ
#   4 overlaps between the two batches' collision proposals (boxes: exact OBB SAT)
#   5 the union of both batches (LOD0 + LOD1 meshes, all proposals) against contract r2 keep-outs + fixed-orientation departure sweep
#     (Codex stellar_geometry, read-only), and the pivots of both manifests unchanged from their r1 / r2 manifests
# Usage: python combined_check.py <006A pkg> <006B pkg> <006A r1 manifest> <006B r1 manifest> <unreal lab> <out json>
import sys, os, json, itertools
import numpy as np
A_PKG, B_PKG, A_R1, B_R1, LAB, OUTJ = sys.argv[1:7]
sys.path.insert(0, os.path.join(LAB, "Tools")); import stellar_geometry as geo
CT = json.loads(open(os.path.join(LAB, "SourceData", "StellarEnvironment168", "contract.json"), "rb").read().decode("utf-8-sig"))
HAV = next(p for p in CT["places"] if p["id"] == "haven")
def obj(p):
    V, F = [], []
    for ln in open(p, encoding="utf-8"):
        w = ln.split()
        if w and w[0] == "v": V.append([float(x) for x in w[1:4]])
        elif w and w[0] == "f": F.append([int(x) - 1 for x in w[1:4]])
    V = np.asarray(V); return V[np.asarray(F)]
def load(pkg, lod):
    m = json.load(open(os.path.join(pkg, "manifest.json"), encoding="utf-8")); out = {}
    for p in m["parts"]:
        l = next((x for x in p["lods"] if x["lod"] == lod), None)
        if l: out[p["id"].replace("SM_AGP006_Haven_", "")] = obj(os.path.join(pkg, l["reviewObjFile"]))
    return m, out
MA, A0 = load(A_PKG, 0); MB, B0 = load(B_PKG, 0); _, A1 = load(A_PKG, 1); _, B1 = load(B_PKG, 1)
def aabb(T): return T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0)
def seg_tri(P0, P1, T):
    d = P1 - P0; e1 = T[:, 1] - T[:, 0]; e2 = T[:, 2] - T[:, 0]; h = np.cross(d, e2); a = (e1 * h).sum(1); ok = np.abs(a) > 1e-12; f = np.where(ok, 1 / np.where(ok, a, 1), 0)
    s = P0 - T[:, 0]; u = f * (s * h).sum(1); q = np.cross(s, e1); v = f * (d * q).sum(1); t = f * (e2 * q).sum(1)
    hit = ok & (u >= 0) & (u <= 1) & (v >= 0) & (u + v <= 1) & (t >= 0) & (t <= 1); return hit, P0 + d * t[:, None]
def candidate_pairs(TA, TB, pad=0.0):
    la, ha = TA.min(1) - pad, TA.max(1) + pad; lb, hb = TB.min(1), TB.max(1); out = []
    for s in range(0, len(TA), 400):
        ov = np.all((la[s:s + 400, None, :] <= hb[None]) & (ha[s:s + 400, None, :] >= lb[None]), 2); i, j = np.nonzero(ov); out.append(np.stack([i + s, j], 1))
    return np.concatenate(out) if out else np.zeros((0, 2), int)
def intersect(TA, TB):
    pr = candidate_pairs(TA, TB)
    if not len(pr): return 0, None
    A, B = TA[pr[:, 0]], TB[pr[:, 1]]; any_ = np.zeros(len(pr), bool); pts = []
    for X, Y in ((A, B), (B, A)):
        for k in range(3):
            h, p = seg_tri(X[:, k], X[:, (k + 1) % 3], Y); any_ |= h; pts.append(p[h])
    P = np.concatenate(pts) if pts else np.zeros((0, 3))
    return int(len(np.unique(pr[any_, 0]))), ([P.min(0).round(3).tolist(), P.max(0).round(3).tolist()] if len(P) else None)
def pt_tri(P, T):
    A, B, C = T[:, 0], T[:, 1], T[:, 2]
    def seg(a, b):
        ab = b - a; t = np.clip(((P - a) * ab).sum(1) / np.maximum((ab * ab).sum(1), 1e-18), 0, 1); return np.linalg.norm(a + ab * t[:, None] - P, axis=1)
    e = np.minimum(np.minimum(seg(A, B), seg(B, C)), seg(C, A)); n = np.cross(B - A, C - A); nl = np.linalg.norm(n, axis=1); ok = nl > 1e-12; n = n / np.maximum(nl, 1e-18)[:, None]
    d = ((P - A) * n).sum(1); q = P - n * d[:, None]
    s1 = (np.cross(B - A, q - A) * n).sum(1); s2 = (np.cross(C - B, q - B) * n).sum(1); s3 = (np.cross(A - C, q - C) * n).sum(1)
    inside = ok & (((s1 >= 0) & (s2 >= 0) & (s3 >= 0)) | ((s1 <= 0) & (s2 <= 0) & (s3 <= 0))); return np.where(inside, np.abs(d), e)
def seg_seg(p1, q1, p2, q2):
    d1, d2, r = q1 - p1, q2 - p2, p1 - p2; a = (d1 * d1).sum(1); e = (d2 * d2).sum(1); f = (d2 * r).sum(1); c = (d1 * r).sum(1); b = (d1 * d2).sum(1); den = a * e - b * b
    s = np.where(den > 1e-18, np.clip((b * f - c * e) / np.where(den > 1e-18, den, 1), 0, 1), 0); t = (b * s + f) / np.maximum(e, 1e-18)
    t2 = np.clip(t, 0, 1); s = np.where(t < 0, np.clip(-c / np.maximum(a, 1e-18), 0, 1), np.where(t > 1, np.clip((b - c) / np.maximum(a, 1e-18), 0, 1), s))
    return np.linalg.norm(p1 + d1 * s[:, None] - (p2 + d2 * t2[:, None]), axis=1)
def min_dist(TA, TB, pad=60.0):
    pr = candidate_pairs(TA, TB, pad)
    if not len(pr): return None
    best = np.inf
    for s in range(0, len(pr), 200000):
        A, B = TA[pr[s:s + 200000, 0]], TB[pr[s:s + 200000, 1]]
        for k in range(3): best = min(best, pt_tri(A[:, k], B).min(), pt_tri(B[:, k], A).min())
        for i in range(3):
            for j in range(3): best = min(best, seg_seg(A[:, i], A[:, (i + 1) % 3], B[:, j], B[:, (j + 1) % 3]).min())
    return float(best)
rep = {"inputs": {"006A": MA["deliveryId"], "006B": MB["deliveryId"]}, "intersections": [], "distances": [], "notes": []}
for (ka, TA), (kb, TB) in itertools.product(A0.items(), B0.items()):
    la, ha = aabb(TA); lb, hb = aabb(TB)
    gap = float(np.linalg.norm(np.maximum(0, np.maximum(la - hb, lb - ha))))
    if gap > 60: continue
    n, region = intersect(TA, TB) if gap == 0 else (0, None)
    if n: rep["intersections"].append({"006A": ka, "006B": kb, "intersectingTriangles006A": n, "regionSiteM": region})
    else: rep["distances"].append({"006A": ka, "006B": kb, "minDistanceM": round(min_dist(TA, TB), 4), "aabbGapM": round(gap, 3)})
    print("PAIR", ka, kb, "intersect" if n else "distance", n or rep["distances"][-1]["minDistanceM"])
# root collar embedment: SpineInner vertices west of the wall face x = 285 (the trusses start inside the collar)
SI = B0["SpineInner"].reshape(-1, 3); emb = 285.0 - float(SI[:, 0].min())
rep["rootCollar"] = {"wallFaceXm": 285.0, "minXm": round(float(SI[:, 0].min()), 4), "embedmentM": round(emb, 4),
                     "note": "correction: the 006B README said 'about 3 m'; measured on the OBJ the deepest collar corner reaches %.2f m behind the wall face "
                             "(collar on the tilted spine axis, +-22 m along its section), the truss chords start 2 m inside (x 283)" % emb}
# proposals: cross-batch box overlaps (exact OBB SAT)
def obb(r):
    X = np.asarray(r["axisX"], float); Z = np.asarray(r["axisZ"], float); return np.asarray(r["centre"], float), np.array([X, np.cross(Z, X), Z]), np.asarray(r["half"], float)
def obb_overlap(a, b):
    ca, Ba, ha = a; cb, Bb, hb = b; T = cb - ca
    for L in list(Ba) + list(Bb) + [np.cross(x, y) for x in Ba for y in Bb]:
        if np.linalg.norm(L) < 1e-9: continue
        if abs(T @ L) > np.abs(Ba @ L) @ ha + np.abs(Bb @ L) @ hb + 1e-9: return False
    return True
PA = [r for r in json.load(open(os.path.join(A_PKG, "data", "collision_proposals.json"))) if r["shape"] == "box"]
PB = [r for r in json.load(open(os.path.join(B_PKG, "data", "collision_proposals.json"))) if r["shape"] == "box"]
rep["proposalOverlaps"] = sorted([[a["id"], b["id"]] for a in PA for b in PB if obb_overlap(obb(a), obb(b))])
# union against keep-outs and the departure sweep
vols = HAV["newSolidExclusionVolumesBlenderM"]; hull = HAV["hullBlenderM"]; path = HAV["automaticDeparturePolylineBlenderM"]
U = np.concatenate(list(A0.values()) + list(B0.values()) + list(A1.values()) + list(B1.values()))
def props(pkg):
    V, G, cur = [], [], None
    for ln in open(os.path.join(pkg, "data", "collision_proposals.obj"), encoding="utf-8"):
        w = ln.split()
        if w and w[0] == "v": V.append([float(x) for x in w[1:4]])
        elif w and w[0] == "f": G.append([int(x) - 1 for x in w[1:4]])
    return np.asarray(V)[np.asarray(G)]
UP = np.concatenate([props(A_PKG), props(B_PKG)])
rep["union"] = {"meshTriangles": int(len(U)), "proposalTriangles": int(len(UP)),
                "staticHits": {"mesh": [int(len(geo.triangle_sweep(U, v["min"], v["max"])[0])) for v in vols], "proposals": [int(len(geo.triangle_sweep(UP, v["min"], v["max"])[0])) for v in vols]},
                "sweepHits": {"mesh": [int(len(geo.triangle_sweep(U, hull["min"], hull["max"], a, b)[0])) for a, b in zip(path, path[1:])],
                              "proposals": [int(len(geo.triangle_sweep(UP, hull["min"], hull["max"], a, b)[0])) for a, b in zip(path, path[1:])]}}
rep["pivots"] = {}
for m, r1 in ((MA, A_R1), (MB, B_R1)):
    old = {p["id"]: p["pivotSiteM"] for p in json.load(open(r1, encoding="utf-8"))["parts"]}
    for p in m["parts"]: rep["pivots"][p["id"]] = {"pivotSiteM": p["pivotSiteM"], "unchangedFromR1": p["pivotSiteM"] == old[p["id"]]}
cradle = next(d for d in rep["distances"] if d["006A"] == "RepairCradle" and d["006B"] == "SpineInner")
rep["spineOverCradle"] = {"min3dDistanceM": cradle["minDistanceM"], "earlierVerticalClearanceM": 13.97, "note": "exact 3D triangle-to-triangle minimum distance between SpineInner and the whole 006A RepairCradle piece"}
rep["passed"] = all(x == 0 for v in rep["union"]["staticHits"].values() for x in v) and all(x == 0 for v in rep["union"]["sweepHits"].values() for x in v) and all(p["unchangedFromR1"] for p in rep["pivots"].values())
json.dump(rep, open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("COMBINED passed", rep["passed"], "intersections", [(i["006A"], i["006B"], i["intersectingTriangles006A"]) for i in rep["intersections"]], "proposalOverlaps", rep["proposalOverlaps"][:12], "rootCollar", rep["rootCollar"], "spineOverCradle", rep["spineOverCradle"]["min3dDistanceM"])
