# MAIN691 (Claude): per-pixel visibility map of the installed 砾环 site (Mouth620 site.npz = installed belt_mine rows, site metres) plus the
# MAIN641 bridge (BinBridge637/ore-bin-bridge.obj) and optional extra OBJs, seen from the MAIN665 berth-wide camera (eye (109.82372, -109.82372, 39.4383),
# P -13.900670, Y 135, fovH 52, site root identity). Writes id / hit point / normal per pixel.
# Usage: blender -b -P r1_idmap_bl.py -- <site.npz> <bridge.obj> <out.npz> [extra.obj ...]
import sys, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; NPZ, OBJ, OUT = A[:3]; EXTRA = A[3:]
S = np.load(NPZ); names = list(S.keys()); tris = []; ids = []
for i, k in enumerate(names): t = S[k].astype(np.float64); tris.append(t); ids += [i] * len(t)
def objtris(path):
    V = []; F = []
    for l in open(path, encoding='ascii'):
        t = l.split()
        if not t: continue
        if t[0] == 'v': V.append([float(x) for x in t[1:4]])
        elif t[0] == 'f': F.append([int(x.split('/')[0]) - 1 for x in t[1:4]])
    return np.array(V)[np.array(F)]
for j, p in enumerate([OBJ] + EXTRA):
    t = objtris(p); names.append('bridge' if j == 0 else 'extra%d' % j); tris.append(t); ids += [len(names) - 1] * len(t)
T = np.concatenate(tris); ids = np.array(ids)
bvh = BVHTree.FromPolygons([tuple(p) for p in T.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T))], epsilon=0.0)
E = np.array([109.82372, -109.82372, 39.4383]); P, Y = math.radians(-13.900670), math.radians(135.0)
F_ = np.array([math.cos(P) * math.cos(Y), math.cos(P) * math.sin(Y), math.sin(P)]); R_ = np.array([-math.sin(Y), math.cos(Y), 0.0]); U_ = np.cross(R_, F_)
U_ = -U_ if U_[2] < 0 else U_
W, H = 1280, 720; fpx = (W / 2) / math.tan(math.radians(26.0))
ID = np.full((H, W), -1, np.int16); HP = np.zeros((H, W, 3), np.float32); NN = np.zeros((H, W, 3), np.float32); ev = Vector(E)
for y in range(H):
    for x in range(W):
        d = F_ + R_ * ((x + 0.5 - W / 2) / fpx) - U_ * ((y + 0.5 - H / 2) / fpx); d /= np.linalg.norm(d)
        h = bvh.ray_cast(ev, Vector(d), 3000.0)
        if h[0] is not None: ID[y, x] = ids[h[2]]; HP[y, x] = h[0]; NN[y, x] = h[1]
np.savez_compressed(OUT, id=ID, hit=HP, nrm=NN, names=np.array(names), eye=E, fwd=F_, right=R_, up=U_, fpx=fpx)
print('IDMAP_OK', {names[i]: int((ID == i).sum()) for i in np.unique(ID) if i >= 0 and (ID == i).sum() > 200})
