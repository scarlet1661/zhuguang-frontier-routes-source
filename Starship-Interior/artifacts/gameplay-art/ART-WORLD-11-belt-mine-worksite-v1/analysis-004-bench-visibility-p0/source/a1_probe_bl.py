# belt_mine 004 bench riser probe (Claude): id buffer over the bench region of Berth711/textures/720/berth-wide.png (MAIN665 berth-wide camera)
# against the installed scene (MAIN711 a0_scene: site rows + Foreground660 rock + north-wall gallery). For 004 hits: plane clusters (normal +
# offset), visible px per cluster, screen box, luminance stats, metric extent of the visible part; plus what the rows next to it are.
# Usage: blender -b -P a1_probe_bl.py -- <scene npz> <frame png> <out json> <id npz>
import sys, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; NPZ, PNG, OUT, IDN = A[:4]
import bpy
im = bpy.data.images.load(PNG); FR = np.array(im.pixels[:]).reshape(im.size[1], im.size[0], 4)[::-1, :, :3]; bpy.data.images.remove(im)
LUM = np.round(FR * 255) @ np.array([0.2126, 0.7152, 0.0722])
S = np.load(NPZ); names = list(S.keys()); TS = np.concatenate([S[k].astype(float).reshape(-1, 3, 3) for k in names]); cum = np.cumsum([len(S[k]) for k in names])
B = BVHTree.FromPolygons([tuple(p) for p in TS.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(TS))], epsilon=0.0)
E = np.array([109.82372, -109.82372, 39.4383]); P_, Y_ = math.radians(-13.900670), math.radians(135.0)
F_ = np.array([math.cos(P_) * math.cos(Y_), math.cos(P_) * math.sin(Y_), math.sin(P_)]); R_ = np.array([-math.sin(Y_), math.cos(Y_), 0.0]); U_ = np.cross(R_, F_); U_ = -U_ if U_[2] < 0 else U_
f = 640 / math.tan(math.radians(26.0)); ev = Vector(E)
X0, Y0, X1, Y1 = 560, 30, 1010, 260
ids = np.full((Y1 - Y0, X1 - X0), -1); part = np.full((Y1 - Y0, X1 - X0), -1); hitp = np.zeros((Y1 - Y0, X1 - X0, 3))
for yy in range(Y0, Y1):
    for xx in range(X0, X1):
        d = F_ + R_ * ((xx + .5 - 640) / f) - U_ * ((yy + .5 - 360) / f); d /= np.linalg.norm(d); h = B.ray_cast(ev, Vector(d), 5000.0)
        if h[0] is None: continue
        ids[yy - Y0, xx - X0] = h[2]; part[yy - Y0, xx - X0] = int(np.searchsorted(cum, h[2], side='right')); hitp[yy - Y0, xx - X0] = np.array(h[0])
i004 = names.index('004'); off = 0 if i004 == 0 else int(cum[i004 - 1]); T4 = TS[off:cum[i004]]
n4 = np.cross(T4[:, 1] - T4[:, 0], T4[:, 2] - T4[:, 0]); a4 = np.linalg.norm(n4, axis=1); n4 = n4 / np.maximum(a4, 1e-12)[:, None]; d4 = (n4 * T4[:, 0]).sum(1)
# plane clusters of 004 triangles
cl = -np.ones(len(T4), int); reps = []
for i in range(len(T4)):
    if a4[i] < 1e-9: continue
    for k, (nn, dd) in enumerate(reps):
        if nn @ n4[i] > 0.999 and abs(dd - d4[i]) < 0.02: cl[i] = k; break
    else: reps.append((n4[i], d4[i])); cl[i] = len(reps) - 1
m4 = part == i004; tri = np.where(m4, ids - off, -1)
out = {'region': [X0, Y0, X1, Y1], 'parts': {}, 'clusters': []}
for k in np.unique(part[part >= 0]): out['parts'][names[k]] = int((part == k).sum())
for k in range(len(reps)):
    mk = m4 & (cl[np.clip(tri, 0, None)] == k)
    if mk.sum() < 15: continue
    ys, xs = np.nonzero(mk); P = hitp[mk]; nn = reps[k][0]
    out['clusters'].append({'cluster': k, 'normal': nn.round(3).tolist(), 'offset': round(float(reps[k][1]), 3), 'px': int(mk.sum()), 'screenBox': [int(xs.min() + X0), int(ys.min() + Y0), int(xs.max() + X0), int(ys.max() + Y0)],
                            'siteMin': P.min(0).round(2).tolist(), 'siteMax': P.max(0).round(2).tolist(), 'lumMedian': float(np.median(LUM[Y0:Y1, X0:X1][mk])), 'lumP10P90': [float(np.percentile(LUM[Y0:Y1, X0:X1][mk], 10)), float(np.percentile(LUM[Y0:Y1, X0:X1][mk], 90))],
                            'triCount': int((cl == k).sum()), 'clusterSiteMin': T4[cl == k].reshape(-1, 3).min(0).round(2).tolist(), 'clusterSiteMax': T4[cl == k].reshape(-1, 3).max(0).round(2).tolist()})
out['clusters'].sort(key=lambda c: -c['px'])
out['t004'] = {'tris': int(len(T4)), 'min': T4.reshape(-1, 3).min(0).round(2).tolist(), 'max': T4.reshape(-1, 3).max(0).round(2).tolist()}
np.savez_compressed(IDN, ids=ids, part=part, hitp=hitp.astype(np.float32), names=np.array(names), clusterOfTri004=cl, off004=off)
json.dump(out, open(OUT, 'w'), indent=1); print('PROBE_OK', json.dumps(out)[:4000])
