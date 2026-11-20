# MAIN706 (Claude): local survey around the 004 level-1 south lip in the berth-wide frame: per pixel (centre ray, 3x3-consistent) the part,
# triangle, flat normal (toward camera), hit point and real linear RGB; summary by part and dominant normal axis; px per metre at the site.
# Usage: blender -b -P a1_local_bl.py -- <site.npz> <photo.png> <out json>
import sys, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; NPZ, PH, OUT = A[:3]
S = np.load(NPZ); names = list(S.keys()); T = np.concatenate([S[k].astype(float) for k in names]); pid = np.concatenate([[k] * len(S[k]) for k in names])
bvh = BVHTree.FromPolygons([tuple(p) for p in T.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T))], epsilon=0.0)
E = np.array([109.82372, -109.82372, 39.4383]); P_, Y_ = math.radians(-13.900670), math.radians(135.0)
F_ = np.array([math.cos(P_) * math.cos(Y_), math.cos(P_) * math.sin(Y_), math.sin(P_)]); R_ = np.array([-math.sin(Y_), math.cos(Y_), 0.0]); U_ = np.cross(R_, F_); U_ = -U_ if U_[2] < 0 else U_
f = 640 / math.tan(math.radians(26.0)); ev = Vector(E)
def proj(p): d = np.asarray(p) - E; z = d @ F_; return [640 + f * (d @ R_) / z, 360 - f * (d @ U_) / z]
import bpy
img = bpy.data.images.load(PH); px = np.array(img.pixels[:]).reshape(img.size[1], img.size[0], 4)[::-1, :, :3]
lin = lambda c: np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4); LIN = lin(px)
X0, X1, Y0, Y1 = 300, 470, 150, 270
hid = -np.ones((Y1 - Y0, X1 - X0), int); HP = np.zeros((Y1 - Y0, X1 - X0, 3)); DIR = np.zeros((Y1 - Y0, X1 - X0, 3))
for yy in range(Y0, Y1):
    for xx in range(X0, X1):
        d = F_ + R_ * ((xx + .5 - 640) / f) - U_ * ((yy + .5 - 360) / f); d /= np.linalg.norm(d); h = bvh.ray_cast(ev, Vector(d), 3000.0)
        if h[0] is not None: hid[yy - Y0, xx - X0] = h[2]; HP[yy - Y0, xx - X0] = h[0]; DIR[yy - Y0, xx - X0] = d
rows = {}; recs = []
for yy in range(Y0 + 1, Y1 - 1):
    for xx in range(X0 + 1, X1 - 1):
        i = hid[yy - Y0, xx - X0]
        if i < 0 or (hid[yy - Y0 - 1:yy - Y0 + 2, xx - X0 - 1:xx - X0 + 2] != i).any(): continue
        n = np.cross(T[i][1] - T[i][0], T[i][2] - T[i][0]); n /= np.linalg.norm(n); n = n if n @ DIR[yy - Y0, xx - X0] < 0 else -n
        ax = int(np.argmax(np.abs(n))); key = '%s %s%s' % (pid[i], 'xyz'[ax], '+' if n[ax] > 0 else '-'); c = LIN[yy, xx]
        rows.setdefault(key, []).append(c); recs.append([xx, yy, str(pid[i]), int(i), *n.round(4).tolist(), *HP[yy - Y0, xx - X0].round(3).tolist(), *c.round(5).tolist()])
summ = {k: {'n': len(v), 'meanLinRGB': np.mean(v, 0).round(5).tolist(), 'lum': round(float(np.mean(v, 0) @ [0.2126, 0.7152, 0.0722]), 5), 'lumStd': round(float(np.std(np.array(v) @ [0.2126, 0.7152, 0.0722])), 5)} for k, v in rows.items() if len(v) >= 8}
c = np.array([-46.0, 123.0, 2.0]); ppm = {ax: round(float(np.linalg.norm(np.subtract(proj(c + np.eye(3)[i]), proj(c)))), 2) for i, ax in enumerate('xyz')}
rep = {'window': [X0, Y0, X1, Y1], 'summary': summ, 'pxPerM_at(-46,123,2)': ppm, 'distanceM': round(float(np.linalg.norm(c - E)), 2),
       'proj': {'lip': proj([-46, 126, 6]), 'binMouth': proj([-46, 121.45, -0.05]), 'binFoot': proj([-46, 121.45, -2.05])}}
# 004 triangles touching the selected south edge (level 1)
T4 = S['004'].astype(float); near = [int(k) for k in range(len(T4)) if (np.abs(T4[k][:, 1] - 126.0) < 0.6).all() or (T4[k][:, 2].max() <= 6.3 and T4[k][:, 1].min() <= 126.5)]
rep['p004_tris_near_lip'] = [{'k': k, 'pts': T4[k].round(3).tolist()} for k in near]
json.dump(rep, open(OUT, 'w'), indent=1); np.save(OUT.replace('.json', '_recs.npy'), np.array(recs, dtype=object), allow_pickle=True)
print('LOCAL_OK', json.dumps({k: v for k, v in rep.items() if k != 'p004_tris_near_lip'}))
