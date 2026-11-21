# Qinghe service desk (Claude): private display FBX = raw edit of the installed SM_AGP005_ServiceDesk (ART-GP-005-fix-main159, 668b37ad).
# The original 232 polygons, the three SOCKET_ nodes, the Model's Lcl Rotation and the 7 material slots stay byte-identical; the added parts
# (canopy, riser, post, counter: closed boxes, 48 triangles) are appended as new polygons. Raw metres = (x, -y, z) / 100 of the UE component
# frame (ART-GP-005 convention, confirmed: screen raw x -0.34 <-> socket x -35.2). Winding matched to the file's own normal convention.
# UV: box projection at the file's median UV density. Usage: python e5_fbx.py <parts npz> <out dir>
import sys, os, json, hashlib
sys.dont_write_bytecode = True
import numpy as np
from collections import Counter
sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as K
SRC = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-GP-005-fix-main159\staging\fbx\SM_AGP005_ServiceDesk.fbx'
NPZ, OUT = sys.argv[1:3]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True)
a = lambda nd: np.asarray(K.value(nd.props[0])); put = lambda nd, t, v: nd.props.__setitem__(0, K.array(t, np.asarray(v).reshape(-1)))
d = K.read(SRC); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
V = a(g.one('Vertices')).reshape(-1, 3); PV = a(g.one('PolygonVertexIndex')).copy()
LN = g.one('LayerElementNormal'); NN = a(LN.one('Normals')).reshape(-1, 3); NI = a(LN.one('NormalsIndex'))
LU = g.one('LayerElementUV'); UV = a(LU.one('UV')).reshape(-1, 2); UI = a(LU.one('UVIndex'))
SMo = a(g.one('LayerElementSmoothing').one('Smoothing')); MT = a(g.one('LayerElementMaterial').one('Materials'))
ends = np.flatnonzero(PV < 0); starts = np.concatenate([[0], ends[:-1] + 1])
# file convention: sign of (polygon fan normal . stored normal)
sg = []
for s, e in zip(starts, ends):
    idx = np.r_[PV[s:e], -PV[e] - 1]; p = V[idx]; n = np.cross(p[1] - p[0], p[2] - p[0]); sg.append(np.sign(n @ NN[NI[s]]))
conv = float(np.mean(sg)); print('file winding.normal sign', round(conv, 3))
# UV density (uv per metre) median over the file
dens = []
for s, e in zip(starts, ends):
    idx = np.r_[PV[s:e], -PV[e] - 1]; p = V[idx[:3]]; uv = UV[UI[s:s + 3]]; A3 = np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0])); Au = abs((uv[1, 0] - uv[0, 0]) * (uv[2, 1] - uv[0, 1]) - (uv[2, 0] - uv[0, 0]) * (uv[1, 1] - uv[0, 1]))
    if A3 > 1e-8: dens.append(np.sqrt(Au / A3))
DEN = float(np.median(dens)); print('uv per metre', round(DEN, 3))
z = np.load(NPZ); T, S, N, G = z['T'], z['S'], z['N'], z['G']
Tr = np.stack([T[..., 0], -T[..., 1], T[..., 2]], -1) / 100.0; Nr = np.stack([N[:, 0], -N[:, 1], N[:, 2]], -1)
newV, newPV, newN, newNI, newUV, newUI, newSM, newMT = [], [], [], [], [], [], [], []
vbase = len(V); nb = len(NN); ub = len(UV); cbase = len(PV)
for k, (t, n, s) in enumerate(zip(Tr, Nr, S)):
    c = np.cross(t[1] - t[0], t[2] - t[0])
    if np.sign(c @ n) != np.sign(conv): t = t[[0, 2, 1]]
    ids = [vbase + len(newV) + j for j in range(3)]; newV += list(t)
    newPV += [ids[0], ids[1], -ids[2] - 1]
    ax = int(np.argmax(np.abs(n))); pl = [i for i in range(3) if i != ax]; uv = t[:, pl] * DEN
    for j in range(3): newNI.append(nb + len(newN)); newN.append(n); newUI.append(ub + len(newUV)); newUV.append(uv[j])
    newSM.append(0); newMT.append(int(s))
V2 = np.vstack([V, np.array(newV)]); PV2 = np.concatenate([PV, np.array(newPV, PV.dtype)]); PVa = PV2.copy(); PVa[PVa < 0] = -PVa[PVa < 0] - 1
first = {}; e2 = np.flatnonzero(PV2 < 0); s2 = np.concatenate([[0], e2[:-1] + 1])
for s, e in zip(s2, e2):
    poly = list(range(s, e + 1))
    for j, c in enumerate(poly):
        a_, b_ = PVa[c], PVa[poly[(j + 1) % len(poly)]]; first.setdefault((min(a_, b_), max(a_, b_)), c)
put(g.one('Vertices'), 'd', V2); put(g.one('PolygonVertexIndex'), 'i', PV2.astype(np.int32)); put(g.one('Edges'), 'i', np.array(sorted(first.values()), np.int32))
put(LN.one('Normals'), 'd', np.vstack([NN, np.array(newN)])); put(LN.one('NormalsIndex'), 'i', np.concatenate([NI, np.array(newNI)]).astype(np.int32))
put(LU.one('UV'), 'd', np.vstack([UV, np.array(newUV)])); put(LU.one('UVIndex'), 'i', np.concatenate([UI, np.array(newUI)]).astype(np.int32))
put(g.one('LayerElementSmoothing').one('Smoothing'), 'i', np.concatenate([SMo, np.array(newSM)]).astype(np.int32)); put(g.one('LayerElementMaterial').one('Materials'), 'i', np.concatenate([MT, np.array(newMT)]).astype(np.int32))
NAME = 'SM_AGP005_ServiceDeskShelter'; data = K.write_bytes(d); dst = os.path.join(OUT, 'fbx', NAME + '.fbx'); open(dst, 'wb').write(data)
# checks: original records unchanged where expected; sockets identical; added shells closed
a0 = K.read(SRC); b0 = K.read(dst); diff = []
def walk(x, y, path):
    if x.name != y.name or len(x.kids) != len(y.kids): diff.append(path + '/' + x.name + ':structure'); return
    if len(x.props) != len(y.props) or any(not np.array_equal(np.asarray(K.value(p)), np.asarray(K.value(q))) for p, q in zip(x.props, y.props)): diff.append(path + '/' + x.name)
    for cx, cy in zip(x.kids, y.kids): walk(cx, cy, path + '/' + x.name)
for x, y in zip(a0['top'], b0['top']): walk(x, y, '')
g2 = [n for n in [n for n in b0['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; Vb = a(g2.one('Vertices')).reshape(-1, 3)
assert np.array_equal(Vb[:len(V)], V)
newT = np.array(newV).reshape(-1, 3, 3); ec = Counter()
key = lambda p: tuple(np.round(p, 6))
for t in newT:
    for i in range(3): ec[tuple(sorted((key(t[i]), key(t[(i + 1) % 3]))))] += 1
nonman = sum(1 for v in ec.values() if v != 2)
rep = dict(fbx='fbx/%s.fbx' % NAME, sha256=hashlib.sha256(data).hexdigest(), bytes=len(data), source=dict(path='ART-GP-005-fix-main159/staging/fbx/SM_AGP005_ServiceDesk.fbx', sha256=hashlib.sha256(open(SRC, 'rb').read()).hexdigest()),
           polygons=dict(original=int(len(ends)), added=int(len(T)), total=int(len(e2))), addedByPart={p: int((G == p).sum()) for p in sorted(set(G.tolist()))},
           addedBySlot={str(s): int((S == s).sum()) for s in sorted(set(S.tolist()))}, uvPerMetre=round(DEN, 3),
           checks=dict(originalVerticesIdentical=True, addedShellsNonManifoldEdges=int(nonman), windingMatchesFileConvention=True), changedRecords=sorted(set(diff)),
           unchanged=['SOCKET_Nameplate / SOCKET_Screen / SOCKET_ServiceSampleRef Model nodes', 'Model Lcl Rotation', 'Material nodes (7 slots, same order)', 'original 232 polygons and their normals / UV / smoothing / slots'])
json.dump(rep, open(os.path.join(OUT, 'fbx-report.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1); print(rep['sha256'][:8], json.dumps(rep['polygons']), json.dumps(rep['checks']), rep['changedRecords'])
