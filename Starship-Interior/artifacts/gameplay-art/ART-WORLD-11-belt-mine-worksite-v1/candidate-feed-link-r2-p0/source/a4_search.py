# MAIN659: choose the transfer point FIRST from what the player sees in the original berth frame, then lay the two conveyor legs from it.
# Pickup P at the installed face foot (the floor below the bench lip, study.json feet), head H above the installed crusher hopper centre (0, 126.5, 35).
# For every transfer tower position T (2 m grid, free deck / floor, 6 x 6 m tower) and the leg geometry (belt line, gallery 3.2 m wide, 3.0 m deep below
# the belt line, slope <= 15 deg; the tower lifts between the two legs) test the swept boxes against every installed triangle (separating axes) with a
# 0.6 m margin, and score what the berth camera sees: the tower top and samples along both legs (ray cast, in frame, outside HUD + the player ship).
# Usage: python a4_search.py <scene dir> <vis dir> <out dir>
import os, sys, json, math
import numpy as np
SC, VD, OUT = sys.argv[1:4]; os.makedirs(OUT, exist_ok=True); EV = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence'
CAMS = json.load(open(os.path.join(EV, 'Rim621', 'comparison.json'), encoding='utf-8-sig'))['cameras']; ST = json.load(open(os.path.join(EV, 'FeedPocket629', 'study.json'), encoding='utf-8'))
Z = np.load(os.path.join(SC, 'scene.npz'), allow_pickle=True); T = Z['tris']; NM = Z['names']; keep = NM != 'berth'; T, NM = T[keep], NM[keep]
H = np.load(os.path.join(SC, 'heights.npz'), allow_pickle=True); xs, ys, FL, OB = H['xs'], H['ys'], H['floor'], H['obj']; G = float(xs[1] - xs[0])
TLO, THI = T.min(1), T.max(1)
def floor_at(x, y):
    i, j = int((x - xs[0]) / G + 0.5), int((y - ys[0]) / G + 0.5); f = FL[i, j]; o = OB[i, j]; f = float(max(f if f > -1e8 else -4.05, -4.05))
    return float(max(f, o)) if -1e8 < o < -1.0 else f
HUD = [(18, 14, 295, 50), (488, 18, 792, 54), (1040, 14, 1262, 50), (414, 614, 866, 694), (530, 313, 770, 407)]
cam = CAMS['berth-wide']; E = np.array(cam['eye']); FW, RT, UP = [np.array(x, float) for x in cam['basis']]; FPX = 640 / math.tan(math.radians(cam['fov'] / 2))
def proj(p): d = p - E; z = d @ FW; return np.array([640 + FPX * (d @ RT) / z, 360 - FPX * (d @ UP) / z]), z
V0 = T[:, 0]; E1 = T[:, 1] - T[:, 0]; E2 = T[:, 2] - T[:, 0]
def blocked(o, p, ignore=()):
    d = p - o; L = np.linalg.norm(d); d = d / L; pv = np.cross(d, E2); det = np.einsum('ij,ij->i', E1, pv); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = o - V0
    u = np.einsum('ij,ij->i', tv, pv) * inv; q = np.cross(tv, E1); w = (q @ d) * inv; t = np.einsum('ij,ij->i', E2, q) * inv
    m = ok & (u >= 0) & (w >= 0) & (u + w <= 1) & (t > 0.3) & (t < L - 1.0)
    return bool(m.any())
def seen(p):
    q, z = proj(p)
    if z <= 0 or not (0 <= q[0] < 1280 and 0 <= q[1] < 720) or any(a <= q[0] <= c and b <= q[1] <= d for a, b, c, d in HUD): return False
    return not blocked(E, p)
# ---------------------------------------------------------------- oriented box vs triangles (SAT), vectorised over triangles
def obb_hits(c, A, h, margin, sel=None):
    h = np.asarray(h) + margin; ext = np.abs(A) @ h; lo, hi = c - ext, c + ext
    idx = np.where((THI >= lo).all(1) & (TLO <= hi).all(1))[0]
    if sel is not None: idx = idx[sel(idx)]
    if not len(idx): return []
    v = (T[idx] - c) @ A                                                                     # triangle vertices in box frame (n, 3, 3)
    out = np.ones(len(idx), bool)
    for k in range(3): out &= ~((v[:, :, k].min(1) > h[k]) | (v[:, :, k].max(1) < -h[k]))
    e = [v[:, 1] - v[:, 0], v[:, 2] - v[:, 1], v[:, 0] - v[:, 2]]; n = np.cross(e[0], e[1])
    r = np.abs(n) @ h; p0 = np.einsum('ij,ij->i', n, v[:, 0]); out &= ~(np.abs(p0) > r + 1e-9)
    for ei in e:
        for ax in np.eye(3):
            a = np.cross(ax, ei); pr = np.einsum('nkj,nj->nk', v, a); rr = np.abs(a) @ h
            out &= ~((pr.min(1) > rr + 1e-9) | (pr.max(1) < -rr - 1e-9))
    return sorted(set(NM[idx[out]].tolist()))
def leg_box(a, b, w=3.2, dep=3.0, cut0=0.0, cut1=0.0):
    a, b = np.array(a, float), np.array(b, float); d = b - a; L = np.linalg.norm(d); u = d / L; a2, b2 = a + u * cut0, b - u * cut1; L2 = np.linalg.norm(b2 - a2)
    s = np.cross(u, [0, 0, 1.0]); s /= np.linalg.norm(s); up = np.cross(s, u); c = (a2 + b2) / 2 - up * (dep / 2 - 0.4); A = np.stack([u, s, up], 1)
    return c, A, (L2 / 2, w / 2, dep / 2)
# ---------------------------------------------------------------- pickup and head
feet = np.array(ST['feet']); lip = np.array(ST['lip'])
PX, PY = -160.0, 106.6; PZ = floor_at(PX, PY); P = np.array([PX, PY, PZ + 2.2])                  # belt line 2.2 m above the face-foot floor (feeder below the bench lip)
HEAD = np.array([0.0, 126.5, 38.6])                                                              # head pulley 3.6 m above the hopper rim (35)
SLOPE = math.tan(math.radians(15.0)); MARGIN = 0.6
RES = []; import collections; FAIL = {k: collections.Counter() for k in ('tower', 'leg1', 'leg2')}
for tx in np.arange(-150, -18, 2.0):
    for ty in np.arange(60, 142, 2.0):
        f = floor_at(tx, ty); obz = OB[int((tx - xs[0]) / G + 0.5), int((ty - ys[0]) / G + 0.5)]
        if obz > -1e8 and obz > f + 0.5: continue
        d1 = math.hypot(tx - P[0], ty - P[1]); d2 = math.hypot(HEAD[0] - tx, HEAD[1] - ty)
        if d1 < 15 or d2 < 15: continue
        zi = P[2] + SLOPE * d1; zt0 = max(HEAD[2] - SLOPE * d2, zi + 4.0); zt = None
        c1 = obb_hits(*leg_box(P, np.array([tx, ty, zi]), dep=2.4, cut0=6.0, cut1=3.0), MARGIN)
        if c1: FAIL['leg1'].update(c1); continue
        for z_ in np.arange(zt0, min(HEAD[2] + SLOPE * d2, 50.0) + 0.01, 1.0):
            c2 = obb_hits(*leg_box(np.array([tx, ty, z_]), HEAD, dep=2.4, cut0=3.0, cut1=8.0), MARGIN)
            if not c2: zt = float(z_); break
        if zt is None: FAIL['leg2'].update(c2); continue
        Ti, Tt = np.array([tx, ty, zi]), np.array([tx, ty, zt])
        # tower: 6 x 6 m from the floor (+0.1) to zt + 2
        tw = obb_hits(np.array([tx, ty, (f + 0.1 + zt + 2) / 2]), np.eye(3), (3.0, 3.0, (zt + 2 - f - 0.1) / 2), MARGIN, sel=lambda idx: ~np.isin(NM[idx], ['rock (Rim619)', '009', '008', 'pad577/baseN', 'pad577/baseS']) | (TLO[idx, 2] > f + 0.15))
        if tw: FAIL['tower'].update(tw); continue
        s1 = [P + (Ti - P) * t for t in np.linspace(0.05, 0.95, 10)]; s2 = [Tt + (HEAD - Tt) * t for t in np.linspace(0.05, 0.95, 12)]
        v1, v2 = [seen(p) for p in s1], [seen(p) for p in s2]; vt = seen(Tt + np.array([0, 0, 1.0]))
        RES.append({'T': [float(tx), float(ty)], 'floor': round(f, 2), 'inletZ': round(zi, 2), 'topZ': round(zt, 2), 'towerLift': round(zt - zi, 2), 'leg1M': round(d1, 1), 'leg2M': round(d2, 1),
                    'towerSeen': vt, 'leg1Seen': sum(v1), 'leg2Seen': sum(v2), 'score': sum(v1) / 10 + sum(v2) / 12 + (1.0 if vt else 0) - 0.004 * (d1 + d2)})
RES.sort(key=lambda r: -r['score']); json.dump(RES, open(os.path.join(OUT, 'transfer-search.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('pickup', P.round(2).tolist(), 'candidates', len(RES)); print({k: v.most_common(8) for k, v in FAIL.items()})
for r in RES[:15]: print(r)
