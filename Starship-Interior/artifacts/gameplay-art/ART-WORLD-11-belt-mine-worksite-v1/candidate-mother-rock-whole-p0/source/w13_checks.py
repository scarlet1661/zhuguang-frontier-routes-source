# 砾环 whole mother rock reshape (Claude): checks on the built mesh (site m) vs the installed Foreground660 template and the scene.
#  bounds (engine: display == query bounds within 0.03 cm), closed 2-manifold, UE-degenerate, volume change, route headroom (roof underside over
#  the incoming chord / berthing segment at y = 0), minimum distance from the new faces to every other scene object, buoy and deck gaps
# Usage: python w13_checks.py <built npz (V,F,BK)> <out json>
import sys, os, json, collections
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import w1_scene as G
R = np.load(sys.argv[1]); V, F, BK = R['V'], R['F'], R['BK']; S = G.scene(); T0 = S['foundation574/rock00']; rep = {}
b0 = (T0.reshape(-1, 3).min(0), T0.reshape(-1, 3).max(0)); used = np.unique(F); b1 = (V[used].min(0), V[used].max(0))
rep['boundsDeltaCm'] = round(float(max(np.abs(b0[0] - b1[0]).max(), np.abs(b0[1] - b1[1]).max()) * 100), 4)
E = collections.Counter()
for a, b, c in F:
    for u, v in ((a, b), (b, c), (c, a)): E[(min(u, v), max(u, v))] += 1
rep['edgeUse'] = {str(k): v for k, v in collections.Counter(E.values()).items()}
cr = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]) * 1e4; rep['ueDegenerate'] = int(((cr ** 2).sum(1) < 1e-8).sum()); rep['minAreaCm2'] = round(float(np.linalg.norm(cr, axis=1).min() / 2), 2)
vol = lambda T: float(np.einsum('ij,ij->i', T[:, 0], np.cross(T[:, 1], T[:, 2])).sum() / 6)
rep['volumeM3'] = dict(installed660=round(vol(T0), 1), new=round(vol(V[F]), 1)); rep['volumeM3']['delta'] = round(rep['volumeM3']['new'] - rep['volumeM3']['installed660'], 1)
NT = V[F[BK > 0]]; rep['newFaces'] = int(len(NT))
def up_hits(T, pts, D):
    v0, e1, e2 = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; pv = np.cross(D, e2); det = (e1 * pv).sum(1); inv = 1 / np.where(np.abs(det) < 1e-12, np.nan, det); out = []
    for O in pts:
        tv = O - v0; u = (tv * pv).sum(1) * inv; qv = np.cross(tv, e1); v = (qv @ D) * inv; t = (qv * e2).sum(1) * inv
        ok = np.nan_to_num((u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0), nan=0).astype(bool); out.append(float(t[ok].min()) if ok.any() else None)
    return out
# headroom over the route at y = 0 (and y = +-20): first rock above z = 0 for x along the berthing segment and the chord inside the rock's x range
xs = np.arange(-60.0, 372.0, 10.0); head = {}
for y in (-20.0, 0.0, 20.0):
    pts = np.stack([xs, np.full(len(xs), y), np.zeros(len(xs))], 1); a = up_hits(T0, pts, np.array([0, 0, 1.0])); b = up_hits(V[F], pts, np.array([0, 0, 1.0]))
    head['y%+d' % y] = dict(minBefore=min(v for v in a if v is not None), minAfter=min(v for v in b if v is not None),
                           changedAtX=[float(x) for x, p, q in zip(xs, a, b) if (p is None) != (q is None) or (p is not None and abs(p - q) > 0.01)])
rep['routeHeadroomM'] = head
# min distance from new faces to every other scene object (sampled points on new faces vs triangles' vertices + centroids, then exact for the closest)
def pt_tri(P, T):
    # exact point-triangle distance (vectorised over triangles) for one point
    a, b, c = T[:, 0], T[:, 1], T[:, 2]; ab, ac, ap = b - a, c - a, P - a; d1 = (ab * ap).sum(1); d2 = (ac * ap).sum(1)
    n = np.cross(ab, ac); nn = np.linalg.norm(n, axis=1); n = n / np.maximum(nn, 1e-12)[:, None]; dist_plane = np.abs((ap * n).sum(1))
    proj = P - n * ((ap * n).sum(1))[:, None]
    def inside(q):
        v0, v1, v2 = c - a, b - a, q - a; d00 = (v0 * v0).sum(1); d01 = (v0 * v1).sum(1); d11 = (v1 * v1).sum(1); d20 = (v2 * v0).sum(1); d21 = (v2 * v1).sum(1); den = d00 * d11 - d01 * d01
        u = (d11 * d20 - d01 * d21) / np.where(den == 0, 1, den); v = (d00 * d21 - d01 * d20) / np.where(den == 0, 1, den); return (u >= 0) & (v >= 0) & (u + v <= 1)
    def seg(p, q):
        d = q - p; t = np.clip(((P - p) * d).sum(1) / np.maximum((d * d).sum(1), 1e-12), 0, 1); return np.linalg.norm(P - (p + d * t[:, None]), axis=1)
    e = np.minimum(np.minimum(seg(a, b), seg(b, c)), seg(c, a)); return np.where(inside(proj), dist_plane, e)
samp = []
for t in NT:
    for (u, v) in ((1 / 3, 1 / 3), (0.8, 0.1), (0.1, 0.8), (0.1, 0.1), (0.5, 0.5), (0.0, 0.5), (0.5, 0.0)): samp.append(t[0] + u * (t[1] - t[0]) + v * (t[2] - t[0]))
samp = np.array(samp); lo, hi = samp.min(0) - 60, samp.max(0) + 60; gaps = {}
for k, T in S.items():
    if k == 'foundation574/rock00': continue
    c = T.reshape(-1, 3)
    if not (((c >= lo) & (c <= hi)).all(1)).any(): continue
    Tm = T[((T.max(1) >= lo) & (T.min(1) <= hi)).all(1)]
    if not len(Tm): continue
    best = min(float(pt_tri(p, Tm).min()) for p in samp[np.argsort(np.linalg.norm(samp - Tm.reshape(-1, 3).mean(0), axis=1))[:400]])
    gaps[k] = round(best, 2)
rep['newFaceMinGapM'] = dict(sorted(gaps.items(), key=lambda kv: kv[1])[:15])
json.dump(rep, open(sys.argv[2], 'w'), indent=1); print(json.dumps(rep, indent=1))
