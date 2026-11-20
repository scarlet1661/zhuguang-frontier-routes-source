# MAIN704 (Claude): visibility of the crusher east face (x = 12.5, y 108..127, z 7..29) from the MAIN665 berth-wide eye on a 0.25 m grid,
# with the occluder of hidden points; projected px per metre along y and z on the face. Usage: blender -b -P a2_vis_bl.py -- <site.npz> <out json>
import sys, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; NPZ, OUT = A[:2]; S = np.load(NPZ); names = list(S.keys()); tris = [S[k].astype(float) for k in names]
pid = np.concatenate([[i] * len(t) for i, t in enumerate(tris)]); T = np.concatenate(tris)
bvh = BVHTree.FromPolygons([tuple(p) for p in T.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T))], epsilon=0.0)
E = np.array([109.82372, -109.82372, 39.4383]); P, Y = math.radians(-13.900670), math.radians(135.0)
F_ = np.array([math.cos(P) * math.cos(Y), math.cos(P) * math.sin(Y), math.sin(P)]); R_ = np.array([-math.sin(Y), math.cos(Y), 0.0]); U_ = np.cross(R_, F_); U_ = -U_ if U_[2] < 0 else U_
f = 640 / math.tan(math.radians(26.0)); ev = Vector(E)
def proj(p): d = p - E; z = d @ F_; return np.array([640 + f * (d @ R_) / z, 360 - f * (d @ U_) / z])
HUD = lambda q: q[1] < 52 or (412 <= q[0] < 868 and 612 <= q[1] < 695)
ys = np.arange(108.125, 127.0, 0.25); zs = np.arange(7.125, 29.0, 0.25); vis = np.zeros((len(ys), len(zs)), bool); occ = {}
for i, y in enumerate(ys):
    for j, z in enumerate(zs):
        p = np.array([12.5 + 1e-3, y, z]); d = p - E; L = np.linalg.norm(d); h = bvh.ray_cast(ev, Vector(d / L), L - 0.01)
        if h[0] is None and not HUD(proj(p)): vis[i, j] = True
        else: k = names[pid[h[2]]] if h[0] is not None else 'HUD'; occ[k] = occ.get(k, 0) + 1
yy = [float(ys[i]) for i in range(len(ys)) if vis[i].any()]; zz = [float(zs[j]) for j in range(len(zs)) if vis[:, j].any()]
c = np.array([12.5, 118.0, 18.0]); pyy = np.linalg.norm(proj(c + [0, 1, 0]) - proj(c)); pzz = np.linalg.norm(proj(c + [0, 0, 1]) - proj(c)); pxx = np.linalg.norm(proj(c + [1, 0, 0]) - proj(c))
v = (E - c) / np.linalg.norm(E - c)
rep = {'visibleShare': float(vis.mean()), 'visibleY': [min(yy), max(yy)] if yy else None, 'visibleZ': [min(zz), max(zz)] if zz else None, 'occluders': occ,
       'pxPerM_alongY': round(pyy, 2), 'pxPerM_alongZ': round(pzz, 2), 'pxPerM_alongX_outward': round(pxx, 2), 'viewAngleToFaceNormalDeg': round(math.degrees(math.acos(v[0])), 1),
       'grid': {'y': ys.round(3).tolist(), 'z': zs.round(3).tolist(), 'vis': vis.astype(int).tolist()}}
# largest fully visible axis-aligned rectangle (in grid cells)
best = (0, None); H_, W_ = vis.shape
hist = np.zeros(W_, int)
for i in range(H_):
    hist = np.where(vis[i], hist + 1, 0)
    for j0 in range(W_):
        h = 10 ** 9
        for j1 in range(j0, W_):
            h = min(h, hist[j1])
            if h == 0: break
            a = h * (j1 - j0 + 1)
            if a > best[0]: best = (a, (float(ys[i - h + 1] - .125), float(ys[i] + .125), float(zs[j0] - .125), float(zs[j1] + .125)))
rep['largestVisibleRect_yz'] = best[1]
json.dump(rep, open(OUT, 'w'), indent=1); print('VIS_OK', json.dumps({k: v for k, v in rep.items() if k != 'grid'}))
