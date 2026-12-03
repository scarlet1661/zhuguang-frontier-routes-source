# TL26 helm jump seat study (Claude): what a standing player walking R2_pilot actually sees of the jump seat, before any design.
# Now (P0 greybox, cumulative Interior_Crew of candidate-rest-wash-cell-b): helm_jump_seat = box x 930..975, y -404..-356, z -0.6..45 and helm_jump_back = slab x 930..975,
# y -411.4..-404, z 45..105, on the port side of the helm room in front of helm_side_locker (x 900..1060, y -446..-412, z 0..58); bulkhead_helm port leaf y -471..-315 at x 876..884.
# Eyes: every 10 cm along R2_pilot (boarding sill -> vestibule -> helm door -> observation seat), eye z = layout eyeStanding. Each eye looks at the jump seat centre (952.5, -380, 52), hfov 70, 16:9.
# Helm door open (its leaf hides in the bulkhead pocket, so the leaf is left out), glass left out (transparent), helm seat at t0. Groups (6 cm grid on each seat face, lifted 0.05,
# seen at cos >= 0.2, first hit from the eye): top (z 45), front (y -356), aftSide (x 930), foreSide (x 975), backFace (y -404, z 45..105), backTop (z 105).
# Per eye: share visible per group, all faces together, projected bbox of the whole seat in px (1280 x 720), horizontal distance, depression, occluders.
# Usage: python -B js_cams.py <pieces.npz> <staging-p0 layout.json> <out json>
import sys, os, json
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
NPZ, P0L, OUT = sys.argv[1:4]; L0 = json.load(open(P0L, encoding='utf-8'))
ROOM = (np.array([700.0, -500.0, -15.0]), np.array([1160.0, -60.0, 300.0]))
P = B.Pieces(NPZ); keep = ~np.isin(P.part.astype(str), ['SM_TL26_Glass', 'SM_TL26_DoorHelm']); T, own = P.tris(keep)
m = np.all(T.max(1) >= ROOM[0], 1) & np.all(T.min(1) <= ROOM[1], 1); T, own = T[m], own[m]
PC = P.piece[own].astype(str); JS = np.isin(PC, ['helm_jump_seat', 'helm_jump_back'])
def grid_face(f, step=6.0):
    Q = P.pts[P.off[f]:P.off[f + 1]]; n = np.cross(Q[1] - Q[0], Q[2] - Q[0]); n /= np.linalg.norm(n); out = []
    for k in range(1, len(Q) - 1):
        a, b, c = Q[0], Q[k], Q[k + 1]; mm = max(2, int(max(np.linalg.norm(b - a), np.linalg.norm(c - a)) / step) + 1)
        for i in range(mm + 1):
            for j in range(mm + 1 - i):
                u, v = (i + 1 / 3) / (mm + 1), (j + 1 / 3) / (mm + 1)
                if u + v < 1: out.append(a + u * (b - a) + v * (c - a))
    return np.array(out), np.tile(n, (len(out), 1))
F = {}
for f in np.flatnonzero(np.isin(P.piece.astype(str), ['helm_jump_seat', 'helm_jump_back'])):
    Q = P.pts[P.off[f]:P.off[f + 1]]; n = np.cross(Q[1] - Q[0], Q[2] - Q[0]); n /= np.linalg.norm(n); pc = str(P.piece[f]); g = None
    if pc == 'helm_jump_seat':
        g = 'top' if n[2] > 0.9 else 'front' if n[1] > 0.9 else 'aftSide' if n[0] < -0.9 else 'foreSide' if n[0] > 0.9 else None
    else:
        g = 'backTop' if n[2] > 0.9 else 'backFace' if n[1] > 0.9 else None
    if g:
        Qg, Ng = grid_face(f); F[g] = (np.vstack([F[g][0], Qg]), np.vstack([F[g][1], Ng])) if g in F else (Qg, Ng)
ALLP = np.vstack([P.pts[P.off[f]:P.off[f + 1]] for f in np.flatnonzero(np.isin(P.piece.astype(str), ['helm_jump_seat', 'helm_jump_back']))])
def first_hits(e, Q):
    TT = T; e1 = TT[:, 1] - TT[:, 0]; e2 = TT[:, 2] - TT[:, 0]; D = Q - e; L = np.linalg.norm(D, axis=1); D = D / L[:, None]; out = np.full(len(Q), -1); tmin = np.full(len(Q), np.inf); tv = e - TT[:, 0]; qv = np.cross(tv, e1)
    for c in range(0, len(Q), 64):
        d = D[c:c + 64]; pv = np.cross(d[:, None, :], e2[None]); det = (e1[None] * pv).sum(2); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
        u = (tv[None] * pv).sum(2) * inv; v = (d @ qv.T) * inv; t = (e2 * qv).sum(1)[None] * inv
        hit = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 1e-4); tt = np.where(hit, t, np.inf); k = tt.argmin(1)
        out[c:c + 64] = np.where(np.isfinite(tt[np.arange(len(d)), k]), k, -1); tmin[c:c + 64] = tt[np.arange(len(d)), k]
    return out, tmin, L
def frame(e, tgt, hfov):
    f = np.array(tgt, float) - e; f /= np.linalg.norm(f); r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r); u = np.cross(r, f); return f, r, u, np.tan(np.radians(hfov) / 2)
def rate(e, tgt, hfov=70.0):
    f, r, u, th = frame(e, tgt, hfov); tv = th * 9 / 16; res = {}; tot = [0, 0]; occT = {}
    for g, (Q0, N) in F.items():
        Q = Q0 + 0.05 * N; V = Q - e; zc = V @ f; Ln = np.linalg.norm(V, axis=1); cs = -(V * N).sum(1) / Ln
        with np.errstate(divide='ignore', invalid='ignore'): xc = (V @ r) / zc / th; yc = (V @ u) / zc / tv
        inf = (zc > 0) & (cs >= 0.2) & (np.abs(xc) <= 1) & (np.abs(yc) <= 1); idx = np.flatnonzero(inf); vis = 0; occ = {}
        if len(idx):
            k, tm, L = first_hits(e, Q[idx]); okv = (k < 0) | (tm >= L - 0.1); vis = int(okv.sum())
            for kk in k[~okv]: occ[PC[kk]] = occ.get(PC[kk], 0) + 1; occT[PC[kk]] = occT.get(PC[kk], 0) + 1
        res[g] = {'samples': len(Q), 'visible': vis, 'share': round(vis / len(Q), 3), 'occluders': dict(sorted(occ.items(), key=lambda z: -z[1])[:3])}; tot[0] += vis; tot[1] += len(Q)
    V = ALLP - e; zc = V @ f; a = {'groups': res, 'shareAll': round(tot[0] / tot[1], 3), 'occluders': dict(sorted(occT.items(), key=lambda z: -z[1])[:4])}
    if np.all(zc > 0):
        px = np.c_[640 + 640 * (V @ r) / zc / th, 360 - 360 * (V @ u) / zc / tv]; a['bboxPx'] = [round(float(v), 1) for v in (px[:, 0].min(), px[:, 1].min(), px[:, 0].max(), px[:, 1].max())]
        a['heightPx'] = round(float(px[:, 1].max() - px[:, 1].min()), 1); a['inFrame'] = bool(px[:, 0].min() >= 0 and px[:, 0].max() <= 1280 and px[:, 1].min() >= 0 and px[:, 1].max() <= 720)
    c = np.array(TGT); h = np.linalg.norm((c - e)[:2]); a['horizontalDistanceCm'] = round(float(h), 1); a['depressionDeg'] = round(float(np.degrees(np.arctan2(e[2] - c[2], h))), 1)
    return a
R = np.array(L0['routes']['R2_pilot']['points'], float); EYE = float(L0['eyeStanding'])
pts = []
for a, b in zip(R, R[1:]):
    n = max(2, int(np.linalg.norm(b - a) / 10.0) + 1)
    for t in np.linspace(0, 1, n): p = a + (b - a) * t; pts.append((round(float(p[0]), 1), round(float(p[1]), 1)))
seen = set(); pts = [p for p in pts if not (p in seen or seen.add(p))]
TGT = [952.5, -380.0, 52.0]; out = []
for x, y in pts:
    e = np.array([x, y, EYE]); a = {'eye': [x, y, EYE], 'target': TGT, 'hfov': 70.0}; a.update(rate(e, TGT)); out.append(a)
    print(a['eye'], a['shareAll'], {g: a['groups'][g]['share'] for g in F}, a.get('heightPx'), a.get('inFrame'), a['horizontalDistanceCm'], a['depressionDeg'], a['occluders'], flush=True)
json.dump({'eyeStandingCm': EYE, 'route': R.tolist(), 'target': TGT, 'hfov': 70.0, 'groups': {g: len(v[0]) for g, v in F.items()}, 'eyes': out,
           'note': 'R2_pilot eyes every 10 cm, each looking at the jump seat; helm door open (leaf left out), glass left out, helm seat at t0'},
          open(OUT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
