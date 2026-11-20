# MAIN710 (Claude): read-only survey of the berth-wide frame (MAIN665 camera, same as 01-泊位原图.png) over the composition's equipment area:
# per pixel the installed part, hit point (site m), normal and depth; horizontal "bench" patches (n.z > 0.9) by part and height; projection
# helpers. Usage: blender -b -P a1_survey_bl.py -- <site.npz> <out npz> <out json>
import sys, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; NPZ, OUTN, OUTJ = A[:3]
S = np.load(NPZ); names = list(S.keys()); T = np.concatenate([S[k].astype(float) for k in names]); pid = np.concatenate([[k] * len(S[k]) for k in names])
bvh = BVHTree.FromPolygons([tuple(p) for p in T.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T))], epsilon=0.0)
E = np.array([109.82372, -109.82372, 39.4383]); P_, Y_ = math.radians(-13.900670), math.radians(135.0)
F_ = np.array([math.cos(P_) * math.cos(Y_), math.cos(P_) * math.sin(Y_), math.sin(P_)]); R_ = np.array([-math.sin(Y_), math.cos(Y_), 0.0]); U_ = np.cross(R_, F_); U_ = -U_ if U_[2] < 0 else U_
f = 640 / math.tan(math.radians(26.0)); ev = Vector(E)
X0, X1, Y0, Y1 = 560, 1280, 60, 360
HP = np.full((Y1 - Y0, X1 - X0, 3), np.nan); NN = np.zeros((Y1 - Y0, X1 - X0, 3)); PI = np.full((Y1 - Y0, X1 - X0), -1, int)
for yy in range(Y0, Y1):
    for xx in range(X0, X1):
        d = F_ + R_ * ((xx + .5 - 640) / f) - U_ * ((yy + .5 - 360) / f); d /= np.linalg.norm(d); h = bvh.ray_cast(ev, Vector(d), 3000.0)
        if h[0] is None: continue
        n = np.cross(T[h[2]][1] - T[h[2]][0], T[h[2]][2] - T[h[2]][0]); n /= np.linalg.norm(n); n = n if n @ d < 0 else -n
        HP[yy - Y0, xx - X0] = h[0]; NN[yy - Y0, xx - X0] = n; PI[yy - Y0, xx - X0] = names.index(pid[h[2]])
summ = {}
for k in range(len(names)):
    m = PI == k
    if m.sum() < 20: continue
    hp = HP[m]; nz = NN[m][:, 2]; up = nz > 0.9
    e = {'px': int(m.sum()), 'xyzMin': np.nanmin(hp, 0).round(2).tolist(), 'xyzMax': np.nanmax(hp, 0).round(2).tolist(), 'upFacingPx': int(up.sum())}
    if up.any():
        zs = hp[up][:, 2]; e['upZ'] = [round(float(np.percentile(zs, q)), 2) for q in (5, 50, 95)]
    summ[names[k]] = e
np.savez_compressed(OUTN, HP=HP, NN=NN, PI=PI, names=np.array(names), win=np.array([X0, Y0, X1, Y1]))
json.dump({'window': [X0, Y0, X1, Y1], 'parts': summ}, open(OUTJ, 'w'), indent=1); print('SURVEY_OK', json.dumps(summ))
