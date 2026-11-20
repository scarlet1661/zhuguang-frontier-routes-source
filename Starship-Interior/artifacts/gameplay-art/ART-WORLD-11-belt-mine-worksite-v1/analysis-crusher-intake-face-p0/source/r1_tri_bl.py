# MAIN703 (Claude): per-pixel map (piece + triangle) of the installed 砾环 site from the MAIN665 berth-wide pose, plus for every crusher (002)
# triangle the ray-traced share of sample points visible from the eye and, if hidden, the first occluding piece.
# Scene = Mouth620 site.npz (installed rows; 002 = candidate-connections-p1 SM_W04_Mine_Crusher, 000 = installed gantry) + MAIN641 bridge OBJ +
# MAIN691 ladder OBJ (both are in the Access698 capture). Usage: blender -b -P r1_tri_bl.py -- <site.npz> <bridge.obj> <ladder.obj> <out.npz>
import sys, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; NPZ, BOBJ, LOBJ, OUT = A[:4]
S = np.load(NPZ); names = list(S.keys()); tris = [S[k].astype(float) for k in names]
def objtris(p):
    V = []; F = []
    for l in open(p, encoding='ascii'):
        t = l.split()
        if not t: continue
        if t[0] == 'v': V.append([float(x) for x in t[1:4]])
        elif t[0] == 'f': F.append([int(x) - 1 for x in t[1:4]])
    return np.array(V)[np.array(F)]
for nm, p in (('bridge637', BOBJ), ('ladder691', LOBJ)): names.append(nm); tris.append(objtris(p))
pid = np.concatenate([[i] * len(t) for i, t in enumerate(tris)]); tid = np.concatenate([np.arange(len(t)) for t in tris]); T = np.concatenate(tris)
bvh = BVHTree.FromPolygons([tuple(p) for p in T.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T))], epsilon=0.0)
E = np.array([109.82372, -109.82372, 39.4383]); P, Y = math.radians(-13.900670), math.radians(135.0)
F_ = np.array([math.cos(P) * math.cos(Y), math.cos(P) * math.sin(Y), math.sin(P)]); R_ = np.array([-math.sin(Y), math.cos(Y), 0.0]); U_ = np.cross(R_, F_); U_ = -U_ if U_[2] < 0 else U_
f = 640 / math.tan(math.radians(26.0)); ev = Vector(E)
PID = np.full((720, 1280), -1, np.int16); TID = np.full((720, 1280), -1, np.int32); HP = np.zeros((720, 1280, 3), np.float32)
for y in range(720):
    for x in range(1280):
        d = F_ + R_ * ((x + .5 - 640) / f) - U_ * ((y + .5 - 360) / f); d /= np.linalg.norm(d); h = bvh.ray_cast(ev, Vector(d), 3000.0)
        if h[0] is not None: PID[y, x] = pid[h[2]]; TID[y, x] = tid[h[2]]; HP[y, x] = h[0]
# crusher triangles: visibility of 7 interior sample points each (towards the eye), first occluder when hidden
ci = names.index('002'); base = int(np.flatnonzero(pid == ci)[0]); CT = tris[ci]; vis = []; occ = []
bary = [(1/3, 1/3), (.6, .2), (.2, .6), (.2, .2), (.45, .45), (.1, .45), (.45, .1)]
for k, t in enumerate(CT):
    n = np.cross(t[1] - t[0], t[2] - t[0]); n /= np.linalg.norm(n) + 1e-12; seen = 0; first = {}
    for a, b in bary:
        p = t[0] + (t[1] - t[0]) * a + (t[2] - t[0]) * b; d = p - E; L = np.linalg.norm(d); h = bvh.ray_cast(ev, Vector(d / L), L + 0.05)
        if h[0] is not None and h[2] == base + k: seen += 1
        elif h[0] is not None: nm = names[pid[h[2]]] + (':%d' % tid[h[2]] if names[pid[h[2]]] == '002' else ''); first[nm] = first.get(nm, 0) + 1
    vis.append(seen / len(bary)); occ.append(max(first, key=first.get) if first else '')
np.savez_compressed(OUT, pid=PID, tid=TID, hit=HP, names=np.array(names), eye=E, fwd=F_, right=R_, up=U_, fpx=f, crusherVis=np.array(vis), crusherOcc=np.array(occ))
print('TRI_OK', {names[i]: int((PID == i).sum()) for i in np.unique(PID) if i >= 0 and (PID == i).sum() > 300})
