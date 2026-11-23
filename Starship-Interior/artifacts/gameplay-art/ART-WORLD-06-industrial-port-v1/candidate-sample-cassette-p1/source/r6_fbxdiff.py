# ART-WORLD-06 candidate-sample-cassette-p1 (Claude): read the delivered p0 FBX and the new p1 FBX back from disk, map both to station UE cm
# (UE = (-316, 11200, -40) + (raw_y, raw_x, raw_z)) and match triangles by their sorted vertex coordinates (1e-4 cm). Reports which p0 triangles
# are kept verbatim, removed and added, and writes the added triangles (with zone / part / corner normals taken from the p1 build arrays) as the
# variant for the same-frame composites.
# Usage: python r6_fbxdiff.py <p0 fbx> <p1 fbx> <p1 rack_render.npz> <out dir>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import k6_fbxio as F_
F0, F1, RN1, OUT = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True); L = np.array([-316.0, 11200.0, -40.0])
def read(p):
    d = F_.read(p); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; a = lambda nd: F_.value(nd.props[0])
    V = a(g.one('Vertices')).reshape(-1, 3); PV = a(g.one('PolygonVertexIndex')).copy(); PV[2::3] = -PV[2::3] - 1; Tr = V[PV.reshape(-1, 3)]
    slot = np.asarray(a(g.one('LayerElementMaterial').one('Materials'))); return L + Tr[..., [1, 0, 2]], slot
key = lambda t: tuple(np.round(np.sort(t.round(4).view([('x', float), ('y', float), ('z', float)]).ravel(), order=('x', 'y', 'z')).view(float).reshape(-1), 4))
T0, S0 = read(F0); T1, S1 = read(F1)
k0 = {}
for i, t in enumerate(T0): k0.setdefault(key(t), []).append(i)
kept, added = [], []
used = set()
for j, t in enumerate(T1):
    c = [i for i in k0.get(key(t), []) if i not in used]
    if c and S0[c[0]] == S1[j]: used.add(c[0]); kept.append((c[0], j))
    else: added.append(j)
removed = sorted(set(range(len(T0))) - used)
z = np.load(RN1); TB = z['T']; kb = {key(t): i for i, t in enumerate(TB)}
idx = [kb[key(T1[j])] for j in added]
np.savez(os.path.join(OUT, 'p1_added.npz'), T=TB[idx], zone=z['zone'][idx], part=z['part'][idx], Nc=z['Nc'][idx])
r = dict(p0Triangles=int(len(T0)), p1Triangles=int(len(T1)), keptVerbatim=len(kept), removedFromP0=len(removed), addedInP1=len(added),
         removedBox=[T0[removed].reshape(-1, 3).min(0).round(2).tolist(), T0[removed].reshape(-1, 3).max(0).round(2).tolist()] if removed else None,
         addedByPart={p: int((z['part'][idx] == p).sum()) for p in sorted(set(z['part'][idx].tolist()))})
json.dump(r, open(os.path.join(OUT, 'fbx-diff.json'), 'w'), indent=1); print('R6_OK', json.dumps(r))
