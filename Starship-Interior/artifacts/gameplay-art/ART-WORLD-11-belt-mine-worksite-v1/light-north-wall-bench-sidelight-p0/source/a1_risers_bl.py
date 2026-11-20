# north-wall624 bench risers (Claude): per-face visibility of the gallery (NorthMouth.obj face order = FBX triangle order) at berth-wide on
# Berth711/textures/720/berth-wide.png, with the E711-01 occlusion scene. Plane clusters of visible quarry faces: px, screen box, luminance,
# metric extent, normal; the risers (|n.z| < 0.5) are the candidates. Usage: blender -b -P a1_risers_bl.py -- <scene npz> <obj> <blockout> <frame> <out json> <out npz>
import sys, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; NPZ, OBJ, BLK, PNG, OUT, ONPZ = A[:6]
import bpy
im = bpy.data.images.load(PNG); FR = np.array(im.pixels[:]).reshape(im.size[1], im.size[0], 4)[::-1, :, :3]; bpy.data.images.remove(im); LUM = np.round(FR * 255) @ np.array([0.2126, 0.7152, 0.0722])
V = []; F = []
for l in open(OBJ):
    p = l.split()
    if p and p[0] == 'v': V.append([float(x) for x in p[1:4]])
    if p and p[0] == 'f': F.append([int(x.split('/')[0]) - 1 for x in p[1:]])
V = np.array(V); F = np.array(F); G = V[F]; REG = np.array(json.load(open(BLK))['regions'])
S = np.load(NPZ); names = [k for k in S.keys() if k != 'north-wall624']; OT = np.concatenate([S[k].astype(float).reshape(-1, 3, 3) for k in names])
TS = np.concatenate([OT, G]); nO = len(OT)
B = BVHTree.FromPolygons([tuple(p) for p in TS.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(TS))], epsilon=0.0)
E = np.array([109.82372, -109.82372, 39.4383]); P_, Y_ = math.radians(-13.900670), math.radians(135.0)
F_ = np.array([math.cos(P_) * math.cos(Y_), math.cos(P_) * math.sin(Y_), math.sin(P_)]); R_ = np.array([-math.sin(Y_), math.cos(Y_), 0.0]); U_ = np.cross(R_, F_); U_ = -U_ if U_[2] < 0 else U_
f = 640 / math.tan(math.radians(26.0)); ev = Vector(E)
X0, Y0, X1, Y1 = 560, 30, 1010, 260; fid = np.full((Y1 - Y0, X1 - X0), -1); hp = np.zeros((Y1 - Y0, X1 - X0, 3))
for yy in range(Y0, Y1):
    for xx in range(X0, X1):
        d = F_ + R_ * ((xx + .5 - 640) / f) - U_ * ((yy + .5 - 360) / f); d /= np.linalg.norm(d); h = B.ray_cast(ev, Vector(d), 5000.0)
        if h[0] is not None and h[2] >= nO: fid[yy - Y0, xx - X0] = h[2] - nO; hp[yy - Y0, xx - X0] = np.array(h[0])
N = np.cross(G[:, 1] - G[:, 0], G[:, 2] - G[:, 0]); AR = np.linalg.norm(N, axis=1) / 2; N /= np.maximum(2 * AR, 1e-12)[:, None]; D = (N * G[:, 0]).sum(1)
cl = -np.ones(len(G), int); reps = []
for i in range(len(G)):
    for k, (nn, dd) in enumerate(reps):
        if nn @ N[i] > 0.9995 and abs(dd - D[i]) < 0.05: cl[i] = k; break
    else: reps.append((N[i], D[i])); cl[i] = len(reps) - 1
vis = fid >= 0; out = {'region': [X0, Y0, X1, Y1], 'galleryPx': int(vis.sum()), 'clusters': []}
for k in np.unique(cl[fid[vis]]):
    m = vis & (cl[np.clip(fid, 0, None)] == k)
    if m.sum() < 30: continue
    ys, xs = np.nonzero(m); P = hp[m]; faces = sorted(set(fid[m].tolist())); allf = np.flatnonzero(cl == k)
    out['clusters'].append({'cluster': int(k), 'normal': reps[k][0].round(3).tolist(), 'px': int(m.sum()), 'screenBox': [int(xs.min() + X0), int(ys.min() + Y0), int(xs.max() + X0), int(ys.max() + Y0)],
                            'lumMedian': float(np.median(LUM[Y0:Y1, X0:X1][m])), 'lumP10P90': [float(np.percentile(LUM[Y0:Y1, X0:X1][m], 10)), float(np.percentile(LUM[Y0:Y1, X0:X1][m], 90))],
                            'visibleSiteMin': P.min(0).round(2).tolist(), 'visibleSiteMax': P.max(0).round(2).tolist(), 'regions': sorted(set(REG[allf].tolist())),
                            'facesVisible': faces, 'facesInPlane': allf.tolist(), 'planeAreaM2': round(float(AR[allf].sum()), 1), 'planeMin': G[allf].reshape(-1, 3).min(0).round(2).tolist(), 'planeMax': G[allf].reshape(-1, 3).max(0).round(2).tolist()})
out['clusters'].sort(key=lambda c: -c['px'])
np.savez_compressed(ONPZ, fid=fid, hp=hp.astype(np.float32), cluster=cl)
json.dump(out, open(OUT, 'w'), indent=1)
for c in out['clusters'][:14]: print('CL', c['cluster'], c['normal'], c['px'], c['screenBox'], c['lumMedian'], c['lumP10P90'], c['regions'], c['planeMin'], c['planeMax'], len(c['facesInPlane']))
