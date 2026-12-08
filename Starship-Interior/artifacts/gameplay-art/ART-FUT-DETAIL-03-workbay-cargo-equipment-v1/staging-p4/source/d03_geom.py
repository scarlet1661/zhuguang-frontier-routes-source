# ART-FUT-DETAIL-03 (Claude): shared read-only geometry helpers for the inventory and the checks. Copied unchanged from
# ART-FUT-DETAIL-02 p34_check.py (staging-p3) so DETAIL-03 measures contact, enclosure, coplanar overlap, topology and normals exactly as
# the accepted DETAIL-02 batches did. World UE cm everywhere; triangles as (N, 3, 3) arrays. No Blender.
import math
import numpy as np
CONTACT_CM = 1e-3                                           # contact = embedded or <= 0.001 cm; 0.001 .. 0.05 is an export-tolerance GAP, not a seat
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
