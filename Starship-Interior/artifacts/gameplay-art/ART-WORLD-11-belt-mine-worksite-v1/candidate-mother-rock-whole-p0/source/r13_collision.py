# 砾环 whole mother rock (Claude): display-vs-query collision difference for belt_mine/foundation574/rock00.
# The engine queries /Game/World428/RockStation613/LaunchChannel/SM_W14_MotherRock (complex-as-simple; source FBX below) and only draws the
# visual mesh. Two directions, on area-weighted surface samples (exact point-to-triangle distance, sign from the nearest face's outward normal):
#   collision-floats-outside : a query-surface point lying OUTSIDE the visible rock (an invisible wall in what looks like open space), distance
#                              = how far it stands off the visible surface;
#   collision-recessed       : a visible-surface point lying OUTSIDE the query solid (visible rock without collision behind it), distance
#                              = how deep the visible rock stands proud of the collision.
# Zones (ship-accessible): route = within 60 m of the passage box X -500..500 Y -45..45 Z -5..35; station = within 60 m of any installed
# station / scene object; approach = front face x >= 290, |y| <= 250, z -200..150; rear-exit = x <= -360, |y| <= 220, z -80..140.
# Usage: python r13_collision.py <base display tris npz> <new display tris npz> <out json>
import os, sys, json, hashlib
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import r1_cams as R
QF = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\RockStation613\author-p0\launch-channel\SM_W14_MotherRock.fbx'
QSHA = '5184fc0308b00806940eff71ce92fff03ebe0ece8c383e3aadfda7a1f9a495a6'
BOX_C, BOX_H = np.array([0.0, 0.0, 15.0]), np.array([500.0, 45.0, 20.0])
rng = np.random.default_rng(722)
def outward(T):
    v = np.einsum('ij,ij->i', T[:, 0], np.cross(T[:, 1], T[:, 2])).sum() / 6.0
    return T if v > 0 else T[:, [0, 2, 1]], abs(v)
def samples(T, n):
    a = 0.5 * np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1); k = rng.choice(len(T), n, p=a / a.sum())
    r1, r2 = rng.random(n), rng.random(n); s = np.sqrt(r1); w = np.stack([1 - s, s * (1 - r2), s * r2], 1)
    return (T[k] * w[..., None]).sum(1), float(a.sum())
def signed_dist(P, T, R0=40.0):
    """exact distance; triangles pre-selected per spatially sorted chunk (AABB within R0 of the chunk box), full set for points beyond R0"""
    order = np.lexsort(np.floor(P / 60.0).T[::-1]); out = np.empty(len(P)); idx = np.empty(len(P), int); lo, hi = T.min(1), T.max(1)
    for s in range(0, len(P), 128):
        ii = order[s:s + 128]; bl, bh = P[ii].min(0) - R0, P[ii].max(0) + R0; sel = np.flatnonzero((hi >= bl).all(1) & (lo <= bh).all(1))
        d, j = _sd(P[ii], T[sel]) if len(sel) else (np.full(len(ii), np.inf), np.zeros(len(ii), int))
        far = ~(np.abs(d) <= R0)
        if far.any(): d2, j2 = _sd(P[ii][far], T); d[far] = d2; j[far] = j2; j[~far] = sel[j[~far]]
        else: j = sel[j]
        out[ii] = d; idx[ii] = j
    return out, idx
def _sd(P, T):
    A, B, C = T[:, 0], T[:, 1], T[:, 2]; N = np.cross(B - A, C - A); N /= np.linalg.norm(N, axis=1)[:, None]; E = [(A, B), (B, C), (C, A)]
    out = np.empty(len(P)); idx = np.empty(len(P), int)
    for s in range(0, len(P), 48):
        p = P[s:s + 48, None]; d0 = ((p - A) * N).sum(-1); q = p - d0[..., None] * N
        ins = np.ones(d0.shape, bool)
        for a, b in E: ins &= (np.cross(b - a, q - a) * N).sum(-1) >= -1e-9
        dm = np.where(ins, np.abs(d0), np.inf)
        for a, b in E:
            e = b - a; t = np.clip(((p - a) * e).sum(-1) / (e * e).sum(-1), 0, 1); dm = np.minimum(dm, np.linalg.norm(p - (a + t[..., None] * e), axis=-1))
        j = dm.argmin(1); dmin = dm[np.arange(len(j)), j]
        # sign: nearest face's outward normal; at edges / vertices take the majority over faces within 1 mm of the minimum
        near = dm <= dmin[:, None] + 1e-3; sg = np.sign((np.where(near, d0, 0)).sum(1)); sg[sg == 0] = 1
        out[s:s + 48] = sg * dmin; idx[s:s + 48] = j
    return out, idx
def box_dist(P): return np.linalg.norm(np.maximum(0, np.abs(P - BOX_C) - BOX_H), axis=1)
S = R.scene(); OBJ = np.concatenate([S[k].reshape(-1, 3) for k in S if k != 'foundation574/rock00']); OBJ = OBJ[(np.abs(OBJ) < 600).all(1)]
OBJ = OBJ[rng.choice(len(OBJ), min(len(OBJ), 12000), replace=False)]
def near_obj(P, r=60.0):
    m = np.zeros(len(P), bool)
    for s in range(0, len(P), 512): m[s:s + 512] = (np.linalg.norm(P[s:s + 512, None] - OBJ[None], axis=-1).min(1) <= r)
    return m
def zones(P):
    return {'route': box_dist(P) <= 60.0, 'station': near_obj(P),
            'approach': (P[:, 0] >= 290) & (np.abs(P[:, 1]) <= 250) & (P[:, 2] >= -200) & (P[:, 2] <= 150),
            'rear-exit': (P[:, 0] <= -360) & (np.abs(P[:, 1]) <= 220) & (P[:, 2] >= -80) & (P[:, 2] <= 140), 'all': np.ones(len(P), bool)}
def peaks(P, d, m, k=5, sep=30.0):
    o = []; cand = np.flatnonzero(m & (d > 0)); cand = cand[np.argsort(-d[cand])]
    for i in cand:
        if len(o) >= k: break
        if all(np.linalg.norm(P[i] - P[j]) > sep for j in o): o.append(i)
    return [dict(siteM=P[i].round(1).tolist(), distanceM=round(float(d[i]), 2), routeBoxGapM=round(float(box_dist(P[i:i + 1])[0]), 1)) for i in o]
def summary(P, d):
    Z = zones(P); out = {}
    for zn, m in Z.items():
        pos = d[m & (d > 0)]
        out[zn] = dict(samples=int(m.sum()), outsideOver0_5m=int((d[m] > 0.5).sum()), outsideOver2m=int((d[m] > 2).sum()), outsideOver5m=int((d[m] > 5).sum()),
                       maxM=round(float(pos.max()), 2) if len(pos) else 0.0, p95M=round(float(np.percentile(pos, 95)), 2) if len(pos) else 0.0, peaks=peaks(P, d, m))
    return out
Q, qv = outward(R.loadfbx(QF, QSHA)); res = dict(queryMesh=dict(file='Starship-Unreal-Lab/Automation/Evidence/RockStation613/author-p0/launch-channel/SM_W14_MotherRock.fbx',
    sha256=QSHA, uePath='/Game/World428/RockStation613/LaunchChannel/SM_W14_MotherRock', triangles=len(Q), volumeM3=round(qv), boundsMin=Q.reshape(-1, 3).min(0).round(3).tolist(),
    boundsMax=Q.reshape(-1, 3).max(0).round(3).tolist()), method='area-weighted surface samples, exact point-to-triangle distance, sign from nearest outward face normal; distances in site metres')
NQ = 25000; PQ, aq = samples(Q, NQ)
for tag, path in (('base721', sys.argv[1]), ('new', sys.argv[2])):
    D, dv = outward(np.load(path)['T']); PD, ad = samples(D, NQ)
    dq, _ = signed_dist(PQ, D); dd, _ = signed_dist(PD, Q)
    res[tag] = dict(file=os.path.basename(path), triangles=len(D), volumeM3=round(dv), boundsMin=D.reshape(-1, 3).min(0).round(3).tolist(), boundsMax=D.reshape(-1, 3).max(0).round(3).tolist(),
                    collisionFloatsOutside=summary(PQ, dq), collisionRecessed=summary(PD, dd), displayMinGapToRouteBoxM=round(float(box_dist(PD).min()), 2),
                    meanAbsSurfaceGapM=round(float(np.abs(dd).mean()), 2))
    print(tag, 'floats max', res[tag]['collisionFloatsOutside']['all']['maxM'], 'recessed max', res[tag]['collisionRecessed']['all']['maxM'],
          {z: (v['maxM'], res[tag]['collisionRecessed'][z]['maxM']) for z, v in res[tag]['collisionFloatsOutside'].items()}, flush=True)
json.dump(res, open(sys.argv[3], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('ok')
