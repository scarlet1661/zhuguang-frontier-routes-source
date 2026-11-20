# MAIN699 (Claude): per-pixel part map of the haven FreightHangar (RuntimeWorld manifest + batch FBX) and K-01 (SourceData manifest) from the
# haven-glass camera (eye (1266.193, 2310.751, 515.188) UE cm, P -8.435337, Y -120.825222, fovH 76), in UE cm (geometry only).
# Usage: blender -b -P r1_haven_idmap_bl.py -- <k1_fbx dir> <lab dir> <out.npz> [extra.obj(cm) ...]
import sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; KD, LAB, OUT = A[:3]; EXTRA = A[3:]
sys.dont_write_bytecode = True; sys.path.insert(0, KD); import k1_fbx
names, tris = [], []
def load(SD, filt):
    MAN = json.load(open(os.path.join(SD, 'import-manifest.json'), encoding='utf-8-sig')); byfbx = {}
    for p in MAN['parts']:
        if p.get('fbx') and p.get('slots') and filt(p): byfbx.setdefault(p['fbx'], []).append(p)
    for fb, plist in sorted(byfbx.items()):
        models = k1_fbx.batch_models(os.path.join(SD, 'FBX', fb), wanted={p['id'] for p in plist})
        for p in plist:
            mm = models.get(p['id'])
            if mm is None: continue
            V = mm['V'] * [100, -100, 100] + p['origin']; C = mm['corners']; S = mm['starts']; T = []
            for a in range(len(S)):
                b = S[a + 1] if a + 1 < len(S) else len(C); ring = C[S[a]:b]
                for k in range(1, len(ring) - 1): T.append([V[ring[0]], V[ring[k]], V[ring[k + 1]]])
            if T: names.append(p['id'] + ' ' + p.get('sourcePath', '').split('/')[-2] if '/' in p.get('sourcePath', '') else p['id']); tris.append(np.array(T))
SDW = os.path.join(LAB, 'SourceData', 'RuntimeWorld'); SDK = os.path.join(LAB, 'SourceData')
load(SDW, lambda p: np.all(np.array(p['boundsMax']) >= [-6000, -3000, -400]) and np.all(np.array(p['boundsMin']) <= [6000, 3000, 2500]))
load(SDK, lambda p: True)
for e in EXTRA:
    V = []; F = []
    for l in open(e, encoding='ascii', errors='ignore'):
        t = l.split()
        if not t: continue
        if t[0] == 'v': V.append([float(x) for x in t[1:4]])
        elif t[0] == 'f': F.append([int(x.split('/')[0]) - 1 for x in t[1:4]])
    names.append('extra ' + os.path.basename(e)); tris.append(np.array(V)[np.array(F)])
ids = np.concatenate([[i] * len(t) for i, t in enumerate(tris)]); T = np.concatenate(tris)
bvh = BVHTree.FromPolygons([tuple(p) for p in T.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T))], epsilon=0.0)
E = np.array([1266.193, 2310.751, 515.188]); P, Y = math.radians(-8.435337), math.radians(-120.825222)
F_ = np.array([math.cos(P) * math.cos(Y), math.cos(P) * math.sin(Y), math.sin(P)]); R_ = np.array([-math.sin(Y), math.cos(Y), 0.0]); U_ = np.array([-math.sin(P) * math.cos(Y), -math.sin(P) * math.sin(Y), math.cos(P)])
W, H = 1280, 720; fpx = 640 / math.tan(math.radians(38.0))
ID = np.full((H, W), -1, np.int32); HP = np.zeros((H, W, 3), np.float32); NN = np.zeros((H, W, 3), np.float32); ev = Vector(E)
for y in range(H):
    for x in range(W):
        d = F_ + R_ * ((x + 0.5 - 640) / fpx) - U_ * ((y + 0.5 - 360) / fpx); d /= np.linalg.norm(d)
        h = bvh.ray_cast(ev, Vector(d), 1e6)
        if h[0] is not None: ID[y, x] = ids[h[2]]; HP[y, x] = h[0]; NN[y, x] = h[1]
np.savez_compressed(OUT, id=ID, hit=HP, nrm=NN, names=np.array(names), eye=E, fwd=F_, right=R_, up=U_, fpx=fpx)
print('HAVEN_IDMAP_OK', len(names), len(T))
