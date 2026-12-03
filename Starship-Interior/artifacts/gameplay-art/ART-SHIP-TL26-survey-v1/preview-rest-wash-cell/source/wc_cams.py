# TL26 rest cabin wash cell study (Claude): what a standing player on R3 actually sees of the wash cell, before any design.
# Now (P0 greybox): wash_cell = closed liner box x -194.4..-100, y -190..-97, z -0.6..200 in the aft starboard corner of the rest cabin (machinery door y -316.5..-223.5
# in the aft bulkhead beside it, starboard liner bulging to y -74 at z 85, window pane_rest_starboard x 20..120, wardrobe x 60..162).
# Eyes: every 10 cm along the R3_rest_to_watch polyline inside the rest cabin (x -50..167), eye 162 (layout eyeStanding), plus the rest door sill (170, -270).
# Each eye looks at the wash cell centre (-147, -143, 100), hfov 70, 16:9. Groups (8 cm grid, lifted 0.05 off the face, seen at cos >= 0.2, first hit from the eye):
#   faceX     the forward face x -100 (normal +x, the face toward the rest door)       faceY  the port face y -190 (normal -y, toward the machinery door path)
#   basinFwd  a z 85 test plane in front of faceX (x -100..-55, y -180..-107)          basinNiche  the same plane recessed 40 cm into the box (x -140..-100), box removed
#   basinPort a z 85 test plane in front of faceY (x -185..-110, y -235..-190)
# For each plane: share visible, depression angle from the eye to its centre, horizontal distance, projected size in px of the plane in that frame (1280 x 720).
# Usage: python -B wc_cams.py <pieces.npz> <staging-p0 layout.json> <out json>
import sys, os, json
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
NPZ, P0L, OUT = sys.argv[1:4]; L0 = json.load(open(P0L, encoding='utf-8'))
ROOM = (np.array([-260.0, -480.0, -15.0]), np.array([200.0, -50.0, 260.0]))
P = B.Pieces(NPZ); T, own = P.tris(np.ones(len(P.n), bool)); m = np.all(T.max(1) >= ROOM[0], 1) & np.all(T.min(1) <= ROOM[1], 1); T, own = T[m], own[m]
PC = P.piece[own].astype(str); PART = P.part[own].astype(str); WASH = PC == 'wash_cell'
def grid_face(f, step=8.0):
    Q = P.pts[P.off[f]:P.off[f + 1]]; n = np.cross(Q[1] - Q[0], Q[2] - Q[0]); n /= np.linalg.norm(n); out = []
    for k in range(1, len(Q) - 1):
        a, b, c = Q[0], Q[k], Q[k + 1]; mm = max(2, int(max(np.linalg.norm(b - a), np.linalg.norm(c - a)) / step) + 1)
        for i in range(mm + 1):
            for j in range(mm + 1 - i):
                u, v = (i + 1 / 3) / (mm + 1), (j + 1 / 3) / (mm + 1)
                if u + v < 1: out.append(a + u * (b - a) + v * (c - a))
    return np.array(out), np.tile(n, (len(out), 1))
def plane(x0, x1, y0, y1, z, step=4.0):
    X, Y = np.meshgrid(np.arange(x0 + step / 2, x1, step), np.arange(y0 + step / 2, y1, step)); Q = np.c_[X.ravel(), Y.ravel(), np.full(X.size, z)]; return Q, np.tile([0, 0, 1.0], (len(Q), 1))
F = {}
for f in np.flatnonzero(P.piece == 'wash_cell'):
    Q = P.pts[P.off[f]:P.off[f + 1]]; n = np.cross(Q[1] - Q[0], Q[2] - Q[0]); n /= np.linalg.norm(n)
    if n[0] > 0.9: F['faceX'] = grid_face(f)
    if n[1] < -0.9: F['faceY'] = grid_face(f)
PL = {'basinFwd': ((-100.0, -55.0, -180.0, -107.0, 85.0), False), 'basinNiche': ((-140.0, -100.5, -175.0, -112.0, 85.0), True), 'basinPort': ((-185.0, -110.0, -235.0, -190.5, 85.0), False)}
for k, (a, _) in PL.items(): F[k] = plane(*a)
def first_hits(e, Q, mask):
    TT = T[mask]; e1 = TT[:, 1] - TT[:, 0]; e2 = TT[:, 2] - TT[:, 0]; D = Q - e; L = np.linalg.norm(D, axis=1); D = D / L[:, None]; out = np.full(len(Q), -1); tmin = np.full(len(Q), np.inf); tv = e - TT[:, 0]; qv = np.cross(tv, e1)
    for c in range(0, len(Q), 64):
        d = D[c:c + 64]; pv = np.cross(d[:, None, :], e2[None]); det = (e1[None] * pv).sum(2); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
        u = (tv[None] * pv).sum(2) * inv; v = (d @ qv.T) * inv; t = (e2 * qv).sum(1)[None] * inv
        hit = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 1e-4); tt = np.where(hit, t, np.inf); k = tt.argmin(1)
        out[c:c + 64] = np.where(np.isfinite(tt[np.arange(len(d)), k]), np.flatnonzero(mask)[k], -1); tmin[c:c + 64] = tt[np.arange(len(d)), k]
    return out, tmin, L
def frame(e, tgt, hfov):
    f = np.array(tgt, float) - e; f /= np.linalg.norm(f); r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r); u = np.cross(r, f); return f, r, u, np.tan(np.radians(hfov) / 2)
def rate(e, tgt, hfov=70.0):
    f, r, u, th = frame(e, tgt, hfov); tv = th * 9 / 16; res = {}
    for g, (Q0, N) in F.items():
        Q = Q0 + 0.05 * N; V = Q - e; zc = V @ f; Ln = np.linalg.norm(V, axis=1); cs = -(V * N).sum(1) / Ln
        with np.errstate(divide='ignore', invalid='ignore'): xc = (V @ r) / zc / th; yc = (V @ u) / zc / tv
        inf = (zc > 0) & (cs >= 0.2) & (np.abs(xc) <= 1) & (np.abs(yc) <= 1); idx = np.flatnonzero(inf); vis = 0; occ = {}
        mask = ~WASH if (g in PL and PL[g][1]) else np.ones(len(T), bool)
        if g in PL and not PL[g][1]: mask = np.ones(len(T), bool)
        if len(idx):
            k, tm, L = first_hits(e, Q[idx], mask); okv = (k < 0) | (tm >= L - 0.1) | ((k >= 0) & WASH[np.maximum(k, 0)] & g.startswith('face')); vis = int(okv.sum())
            for kk in k[~okv]: occ[PC[kk]] = occ.get(PC[kk], 0) + 1
        a = {'samples': len(Q), 'inFrameFacing': int(inf.sum()), 'visible': vis, 'share': round(vis / len(Q), 3), 'occluders': dict(sorted(occ.items(), key=lambda z: -z[1])[:4])}
        if g in PL:
            c = Q0.mean(0); h = np.linalg.norm((c - e)[:2]); a['depressionDeg'] = round(float(np.degrees(np.arctan2(e[2] - c[2], h))), 1); a['horizontalDistanceCm'] = round(float(h), 1)
            x0, x1, y0, y1, z = PL[g][0]; C = np.array([[x0, y0, z], [x1, y0, z], [x1, y1, z], [x0, y1, z]]); V = C - e; zc = V @ f
            if np.all(zc > 0):
                px = np.c_[640 + 640 * (V @ r) / zc / th, 360 - 360 * (V @ u) / zc / tv]; a['projectedPx2'] = round(float(0.5 * abs(np.dot(px[:, 0], np.roll(px[:, 1], 1)) - np.dot(px[:, 1], np.roll(px[:, 0], 1)))), 0)
                a['projectedHeightPx'] = round(float(px[:, 1].max() - px[:, 1].min()), 1)
        res[g] = a
    return res
R = np.array(L0['routes']['R3_rest_to_watch']['points'], float); EYE = float(L0['eyeStanding']) if not isinstance(L0['eyeStanding'], dict) else float(L0['eyeStanding'].get('z', 162.0))
pts = []
for a, b in zip(R, R[1:]):
    n = max(2, int(np.linalg.norm(b - a) / 10.0) + 1)
    for t in np.linspace(0, 1, n): p = a + (b - a) * t; pts.append((round(float(p[0]), 1), round(float(p[1]), 1)))
pts = sorted(set(p for p in pts if p[0] <= 167.0)) + [(170.0, -270.0)]
TGT = [-147.0, -143.0, 100.0]; out = []
for x, y in pts:
    e = np.array([x, y, EYE]); a = {'eye': [x, y, EYE], 'target': TGT, 'hfov': 70.0}; a.update(rate(e, TGT)); out.append(a)
    print(a['eye'], {g: (a[g]['share'], a[g].get('depressionDeg'), a[g].get('projectedHeightPx')) for g in F}, a['faceX']['occluders'], a['basinFwd']['occluders'], flush=True)
json.dump({'eyeStandingCm': EYE, 'route': R.tolist(), 'target': TGT, 'hfov': 70.0, 'groups': {g: len(v[0]) for g, v in F.items()}, 'eyes': out,
           'note': 'R3 eyes inside the rest cabin, each looking at the wash cell; basin planes are z 85 test planes, not geometry; basinNiche ignores the wash_cell box (it stands for a recess)'},
          open(OUT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
