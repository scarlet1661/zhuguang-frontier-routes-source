# 砾环 drift composition (Claude): first limiting position. For points of the candidate back-wall zone seen through the near-view opening,
# cast the star ray (toward-light, MAIN714 berth fit) and record the FIRST scene triangle it hits (the occluding edge); clearance of the zone
# to the current route (Environment571 incoming chord on the site X axis 50 km -> 300 m, then local berthing to the pad at the origin).
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import g1_scene as G
S = G.scene(); names = list(S); T = np.concatenate([S[k] for k in names]); owner = np.concatenate([[i] * len(S[k]) for i, k in enumerate(names)])
sdir = np.array(json.load(open(os.path.join(HERE, 'light_probe.json')))['star'])
def first_hit(O, D, tris, chunk=6000):
    v0, e1, e2 = tris[:, 0], tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]; best = np.full(len(O), np.inf); who = np.full(len(O), -1)
    for c in range(0, len(tris), chunk):
        a, b1, b2 = v0[c:c + chunk], e1[c:c + chunk], e2[c:c + chunk]
        pv = np.cross(D[:, None], b2[None]); det = (b1[None] * pv).sum(-1); inv = 1 / np.where(np.abs(det) < 1e-12, np.nan, det)
        tv = O[:, None] - a[None]; u = (tv * pv).sum(-1) * inv; qv = np.cross(tv, b1[None]); v = (D[:, None] * qv).sum(-1) * inv; t = (b2[None] * qv).sum(-1) * inv
        ok = np.nan_to_num((u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0.5), nan=0).astype(bool); t = np.where(ok, t, np.inf); j = t.argmin(1); tj = t[np.arange(len(O)), j]
        m = tj < best; best[m] = tj[m]; who[m] = j[m] + c
    return best, who
zone = np.array([[x, y, z] for x in (-60, -100, -150, -200) for y in (-60, -20, 20, 60) for z in (5, 20, 40)], float)
t, w = first_hit(zone, np.repeat(sdir[None], len(zone), 0), T)
hits = zone + sdir[None] * t[:, None]
rep = []
for p, tt, ww, h in zip(zone, t, w, hits):
    rep.append(dict(point=p.tolist(), lit=bool(not np.isfinite(tt)), firstOccluder=names[owner[ww]] if ww >= 0 else None, hitSite=np.round(h, 1).tolist() if np.isfinite(tt) else None, distM=round(float(tt), 1) if np.isfinite(tt) else None))
occ = [r for r in rep if r['firstOccluder']]
from collections import Counter
print('lit', sum(r['lit'] for r in rep), '/', len(rep), Counter(r['firstOccluder'] for r in occ))
H = np.array([r['hitSite'] for r in occ]); print('occluder hit x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f' % (H[:, 0].min(), H[:, 0].max(), H[:, 1].min(), H[:, 1].max(), H[:, 2].min(), H[:, 2].max()))
# the limiting edge: the lowest occluder hit over the zone's straight-down-the-axis points (y = -20..20)
core = [r for r in occ if abs(r['point'][1]) <= 20]; lim = min(core, key=lambda r: r['hitSite'][2]); print('first limit (lowest roof hit on the axis band)', lim)
# route clearance: polyline (50000,0,0) -> (300,0,0) -> pad (0,0,-1.65); zone box x -200..-60, y -85..100, z 0..73 (the opening's extent)
def seg_box(a, b, lo, hi, n=4000):
    t_ = np.linspace(0, 1, n)[:, None]; P = a + (b - a) * t_; q = np.clip(P, lo, hi); d = np.linalg.norm(P - q, axis=1); i = d.argmin(); return float(d[i]), P[i].tolist(), q[i].tolist()
lo, hi = np.array([-200, -85, 0.0]), np.array([-60, 100, 73.0])
c1 = seg_box(np.array([50000, 0, 0.]), np.array([300, 0, 0.]), lo, hi); c2 = seg_box(np.array([300, 0, 0.]), np.array([0, 0, -1.65]), lo, hi)
best = min(c1, c2, key=lambda q: q[0]); hull = 16.85   # 雪鸮 reference half length (flight-space.json referenceBoundsM, largest extent)
print('route clearance to zone %.1f m (centre line), at route %s / zone %s; minus largest hull extent %.1f -> %.1f m' % (best[0], np.round(best[1], 1), np.round(best[2], 1), hull, best[0] - hull))
json.dump(dict(star=sdir.tolist(), zone=dict(box=[lo.tolist(), hi.tolist()]), probes=rep, firstLimit=lim, routeClearance=dict(centreLineM=round(best[0], 1), routePoint=np.round(best[1], 1).tolist(), zonePoint=np.round(best[2], 1).tolist(),
          minusHullExtentM=round(best[0] - hull, 1), route='Environment571/route-and-frame.json incoming chord site X 5,000,000 -> 30,000 cm, then local berthing to the pad origin'), ),
          open(os.path.join(HERE, 'limit.json'), 'w'), indent=1)
