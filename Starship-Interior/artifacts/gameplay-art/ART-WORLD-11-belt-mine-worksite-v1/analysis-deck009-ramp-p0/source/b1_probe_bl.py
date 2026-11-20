# MAIN711 009 ramp (Claude), first projection: a trial ramp plate (deck 009 top -2.05 -> berth pad top -1.65 at the y = 60 riser, top lip 0.30 m
# onto the pad 2 cm proud, two side cheeks) placed at several x along the edge segment x -68..-44; berth-wide 720p ray cast (4x4 sub-samples)
# against the installed site rows (Mouth620/bench/site.npz) for occlusion; per part visible coverage, band thickness per column, cheek height.
# Usage: blender -b -P b1_probe_bl.py -- <site.npz> <out json>
import sys, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; NPZ, OUT = A[:2]
S = np.load(NPZ); names = list(S.keys()); TS = np.concatenate([S[k].astype(float).reshape(-1, 3, 3) for k in names]); nT = len(TS)
mk = lambda TT: BVHTree.FromPolygons([tuple(p) for p in TT.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(TT))], epsilon=0.0)
E = np.array([109.82372, -109.82372, 39.4383]); P_, Y_ = math.radians(-13.900670), math.radians(135.0)
F_ = np.array([math.cos(P_) * math.cos(Y_), math.cos(P_) * math.sin(Y_), math.sin(P_)]); R_ = np.array([-math.sin(Y_), math.cos(Y_), 0.0]); U_ = np.cross(R_, F_); U_ = -U_ if U_[2] < 0 else U_
f = 640 / math.tan(math.radians(26.0)); ev = Vector(E)
def proj(p): d = np.asarray(p, float) - E; z = d @ F_; return np.array([640 + f * (d @ R_) / z, 360 - f * (d @ U_) / z])
ZD, ZP, YE = -2.05, -1.65, 60.0
def quad(a, b, c, d): return [[a, b, c], [a, c, d]]
def ramp(xc, W, L, lip=0.30, proud=0.02):
    x0, x1 = xc - W / 2, xc + W / 2; T = []; G = []
    top = quad([x0, YE, ZP + proud], [x1, YE, ZP + proud], [x1, YE + L, ZD + 0.005], [x0, YE + L, ZD + 0.005]); T += top; G += ['surface'] * 2
    T += quad([x0, YE - lip, ZP + proud], [x1, YE - lip, ZP + proud], [x1, YE, ZP + proud], [x0, YE, ZP + proud]); G += ['lip'] * 2
    for x, nm in ((x1, 'cheekE'), (x0, 'cheekW')):
        T += [[[x, YE, ZD], [x, YE, ZP + proud], [x, YE + L, ZD + 0.005]]]; G += [nm]
    return np.array(T, float), G
SS = 4; res = []
for L in (3.2, 4.8):
    for xc in (-66.0, -62.0, -58.0, -54.0, -50.0, -46.0):
        W = 4.0; RT, RG = ramp(xc, W, L); B = mk(np.concatenate([TS, RT]))
        q = np.array([proj(p) for p in RT.reshape(-1, 3)]); x0, y0 = np.floor(q.min(0)).astype(int) - 2; x1, y1 = np.ceil(q.max(0)).astype(int) + 2
        cov = {g: np.zeros((y1 - y0, x1 - x0)) for g in set(RG)}
        for yy in range(y0, y1):
            for xx in range(x0, x1):
                for sy in range(SS):
                    for sx in range(SS):
                        d = F_ + R_ * ((xx + (sx + .5) / SS - 640) / f) - U_ * ((yy + (sy + .5) / SS - 360) / f); d /= np.linalg.norm(d); h = B.ray_cast(ev, Vector(d), 3000.0)
                        if h[0] is not None and h[2] >= nT: cov[RG[h[2] - nT]][yy - y0, xx - x0] += 1 / SS ** 2
        tot = sum(cov.values()); half = tot >= 0.5
        thick = [int(half[:, c].sum()) for c in range(half.shape[1]) if half[:, c].any()]
        cheek = cov['cheekE']; ch = [float(cheek[:, c].sum()) for c in range(cheek.shape[1]) if cheek[:, c].sum() > 0]
        res.append({'L': L, 'slopeDeg': round(math.degrees(math.atan(0.4 / L)), 2), 'xc': xc, 'W': W, 'bbox': [int(x0), int(y0), int(x1), int(y1)],
                    'coveredPxArea': {g: round(float(v.sum()), 2) for g, v in cov.items()}, 'pxAnyCover': int((tot > 0).sum()), 'pxHalfCover': int(half.sum()),
                    'bandThicknessPx': {'max': max(thick) if thick else 0, 'median': float(np.median(thick)) if thick else 0, 'columns': len(thick)},
                    'cheekEColumnHeightPx': {'max': round(max(ch), 2) if ch else 0, 'median': round(float(np.median(ch)), 2) if ch else 0, 'columns': len(ch)},
                    'cornersPx': {'topW': proj([xc - W / 2, YE, ZP]).round(2).tolist(), 'topE': proj([xc + W / 2, YE, ZP]).round(2).tolist(), 'toeW': proj([xc - W / 2, YE + L, ZD]).round(2).tolist(), 'toeE': proj([xc + W / 2, YE + L, ZD]).round(2).tolist()}})
        print('PROBE', json.dumps({k: v for k, v in res[-1].items() if k != 'cornersPx'}))
json.dump(res, open(OUT, 'w'), indent=1); print('PROBE_OK', len(res))
