# MAIN663 K-01 front roof cover panel (Claude), one attempt. Source = candidate-stern-surface-p4/fbx/part_02484.fbx (a0426309); only the 69 scope faces
# (Roof663/scope.json, all mat_0239) are re-cut; every other face, vertex, normal, UV, tangent, slot and the 69 perimeter edges are kept.
# Design (plan (x, y) of the ship, UE cm; the panel is a height field over the plan, normals within 10 deg of +z):
#   a convex working outline Q inside the scope (front x = 660, port diagonal, rear x = 428, starboard y = 217) with per-edge lip widths
#   (front 12, port 16, rear 10, starboard 16 cm); outside Q-minus-lip = hull lip, untouched height.
#   profile by the offset t from the lip: 0..2.5 cm step down to 3.8 cm (the pressed edge face), 2.5..5 groove floor 3.8 cm, 5..8 ramp up to the panel
#   field at 1.8 cm; recess applied along the panel's mean normal so flat zones stay parallel to the existing folds (max recess 3.8 <= 4 cm).
#   The re-cut is a constrained Delaunay triangulation (mathutils.geometry.delaunay_2d_cdt) of all 69 source triangle edges + the four offset rings;
#   every new triangle lies inside one source triangle, so the folds stay where they are.
# File layer rules kept: flat file normals (IndexToDirect, appended), UVMap per triangle (0,0)(1,0)(1,1), SourceProjection by dominant axis of the
# file-frame normal (Z: (y, x), X: (y, z), Y: (z, x)) / 1e4 in file cm, tangents / binormals per corner for both UV layers, slot 1 (mat_0239).
# Face order: the 69 scope face numbers are reused by the first 69 new triangles, the rest are appended; the Edges array keeps every surviving entry.
# Usage: run_bl.ps1 -Script b1_build_bl.py -ScriptArgs "<out dir>"
import bpy, sys, os, json, math, hashlib
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt
OUT = sys.argv[sys.argv.index('--') + 1:][0]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True)
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; P4S = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-K01-01-exterior-refinement-v1', 'candidate-stern-surface-p4', 'source')
sys.dont_write_bytecode = True; sys.path.insert(0, P4S); import k6_fbxio as F
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
SCOPE = json.load(open(os.path.join(GAME, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Roof663', 'scope.json'), encoding='utf-8')); SRC = SCOPE['source']['path']; assert sha(SRC) == SCOPE['source']['sha256']
MAN = json.load(open(os.path.join(GAME, 'Starship-Unreal-Lab', 'SourceData', 'import-manifest.json'), encoding='utf-8')); ORG = np.array([p for p in MAN['parts'] if p['id'] == 'part_02484'][0]['origin'], float); SCL = np.array([100.0, -100.0, 100.0])
SEL = list(SCOPE['faceNumbersZeroBased'])
arr = lambda nd: F.value(nd.props[0]); put = lambda nd, t, a_: nd.props.__setitem__(0, F.array(t, np.asarray(a_).reshape(-1)))
DOC = F.read(SRC); new = {'version': DOC['version'], 'top': [F.clone(nd) for nd in DOC['top']], 'footId': DOC['footId']}
g = [n for n in [n for n in new['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
VR = arr(g.one('Vertices')).reshape(-1, 3).copy(); PVI = arr(g.one('PolygonVertexIndex')); assert np.all(PVI[2::3] < 0); CI = PVI.copy(); CI[2::3] = -CI[2::3] - 1; TRI = CI.reshape(-1, 3).copy(); NF = len(TRI)
LN = g.one('LayerElementNormal'); NT = arr(LN.one('Normals')).reshape(-1, 3); NIX = arr(LN.one('NormalsIndex')).astype(np.int64)
UVL = {F.value(u.one('Name').props[0]).decode(): u for u in g.find('LayerElementUV')}; TL = {F.value(t.one('Name').props[0]).decode(): t for t in g.find('LayerElementTangent')}; BL = {F.value(b.one('Name').props[0]).decode(): b for b in g.find('LayerElementBinormal')}
UVT = {k: arr(u.one('UV')).reshape(-1, 2) for k, u in UVL.items()}; UVI = {k: arr(u.one('UVIndex')).astype(np.int64) for k, u in UVL.items()}
TAN = {k: arr(t.one('Tangents')).reshape(-1, 3) for k, t in TL.items()}; BIN = {k: arr(b.one('Binormals')).reshape(-1, 3) for k, b in BL.items()}
MAT = arr(g.one('LayerElementMaterial').one('Materials')).astype(np.int32); EDG = arr(g.one('Edges')).astype(np.int64); assert np.all(MAT[SEL] == 1)
UE = VR * SCL + ORG
# ---------------------------------------------------------------- 2D input: source triangles in plan (x, y)
sv = sorted(set(TRI[SEL].ravel().tolist())); loc = {v: i for i, v in enumerate(sv)}; P2 = UE[sv][:, :2]
other = set(TRI[np.setdiff1d(np.arange(NF), SEL)].ravel().tolist()); interior = [v for v in sv if v not in other]
faces_in = [[loc[v] for v in TRI[f]] for f in SEL]
def sarea(a, b, c): return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
orient = np.sign([sarea(*P2[ft]) for ft in faces_in]); assert len(set(orient.tolist())) == 1, 'mixed plan winding'; ORIENT = orient[0]
# working outline Q (convex, clockwise in plan) and lip widths
Q = np.array([[660.0, -195.05], [428.0, -245.05], [428.0, 217.0], [660.0, 217.0]]); W = np.array([16.0, 10.0, 16.0, 12.0])   # edges Q0Q1 port, Q1Q2 rear, Q2Q3 starboard, Q3Q0 front
cen = Q.mean(0)
def inward(i):
    a, b = Q[i], Q[(i + 1) % 4]; d = b - a; n = np.array([-d[1], d[0]]) / np.linalg.norm(d); return n if (cen - a) @ n > 0 else -n
NIN = [inward(i) for i in range(4)]
def tval(p): return min(((p - Q[i]) @ NIN[i]) - W[i] for i in range(4))
KS = [0.0, 2.5, 5.0, 8.0]; DEP = [0.0, 3.8, 3.8, 1.8]
def depth(t): return 0.0 if t <= 0 else (float(np.interp(t, KS, DEP)) if t < KS[-1] else DEP[-1])
def ring(k):
    lines = [(Q[i] + NIN[i] * (W[i] + k), Q[(i + 1) % 4] - Q[i]) for i in range(4)]; pts = []
    for i in range(4):
        (p1, d1), (p2, d2) = lines[i - 1], lines[i]; A_ = np.array([d1, -d2]).T; s = np.linalg.solve(A_, p2 - p1); pts.append(p1 + d1 * s[0])
    return np.array(pts)
verts = [Vector((float(x), float(y))) for x, y in P2]; edges = []
for ft in faces_in:
    for j in range(3): edges.append((ft[j], ft[(j + 1) % 3]))
RINGS = {}
for k in KS:
    R = ring(k); base = len(verts); RINGS[k] = R.tolist()
    for p in R: verts.append(Vector((float(p[0]), float(p[1]))))
    for j in range(4): edges.append((base + j, base + (j + 1) % 4))
vo, eo, fo, ov, oe, of = delaunay_2d_cdt(verts, edges, [list(f) for f in faces_in], 1, 1e-5)
VO = np.array([[v.x, v.y] for v in vo]); FO = [list(f) for f in fo]
assert all(len(f) == 3 for f in FO), 'non-triangle output'
# map each output face to its source triangle (the input face it came from)
src_of = []
for k, fs in enumerate(of):
    fs = [x for x in fs if x < len(faces_in)]; assert len(fs) >= 1, ('face without source', k); src_of.append(fs[0])
# 3D: on the source triangle plane, then recessed along the panel mean normal
NS = np.array([-np.cross(UE[TRI[f]][1] - UE[TRI[f]][0], UE[TRI[f]][2] - UE[TRI[f]][0]) for f in SEL]); NS /= np.linalg.norm(NS, axis=1)[:, None]
N0 = NS.mean(0); N0 /= np.linalg.norm(N0)
TS3 = UE[TRI[SEL]]
def on_plane(p2, fi=None):
    """height of the source surface at plan point p2: the source triangle that contains it (barycentric in plan); exact on shared edges"""
    a, b, c = TS3[:, 0], TS3[:, 1], TS3[:, 2]; den = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1])
    l1 = ((b[:, 1] - c[:, 1]) * (p2[0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (p2[1] - c[:, 1])) / den; l2 = ((c[:, 1] - a[:, 1]) * (p2[0] - c[:, 0]) + (a[:, 0] - c[:, 0]) * (p2[1] - c[:, 1])) / den; l3 = 1 - l1 - l2
    m = np.minimum(np.minimum(l1, l2), l3); k = int(np.argmax(m)); assert m[k] > -1e-3, ('plan point outside the scope', p2, m[k])
    return np.array([p2[0], p2[1], l1[k] * a[k, 2] + l2[k] * b[k, 2] + l3[k] * c[k, 2]])
# per output vertex: the source triangle of any face using it (positions on shared source edges agree because the surface is continuous)
vface = {}
for k, f in enumerate(FO):
    for v in f: vface.setdefault(v, k)
P3 = {}; D = {}
for v, k in vface.items():
    t = tval(VO[v]); d = depth(t); base3 = on_plane(VO[v], src_of[k])
    if v < len(sv) and d == 0.0: base3 = UE[sv[v]]
    P3[v] = base3 - N0 * d; D[v] = d
# vertex indices: original perimeter verts keep their index and position; the interior source vertex is reused; new ones appended
perim_src = set(sv) - set(interior); vid = {}; newV = []
for v in vface:
    if v < len(sv) and sv[v] in perim_src:
        assert D[v] == 0.0 and np.allclose(P3[v], UE[sv[v]]), ('perimeter vertex moved', sv[v]); vid[v] = sv[v]
    elif v < len(sv): vid[v] = sv[v]; VR[sv[v]] = (P3[v] - ORG) / SCL
    else: vid[v] = len(VR) + len(newV); newV.append((P3[v] - ORG) / SCL)
VR2 = np.concatenate([VR, np.array(newV)]) if newV else VR
NEWT = [[vid[v] for v in f] for f in FO]
for i, f in enumerate(NEWT):                                                         # winding as the source (plan orientation)
    if np.sign(sarea(*(VR2[f][:, :2] * SCL[:2] + ORG[:2]))) != ORIENT: NEWT[i] = [f[0], f[2], f[1]]
NEWT = np.array(NEWT, np.int64)
# ---------------------------------------------------------------- assemble polygon order: 69 slots reused, rest appended
order = list(SEL) + list(range(NF, NF + len(NEWT) - len(SEL))); TRI2 = np.concatenate([TRI, np.zeros((len(NEWT) - len(SEL), 3), np.int64)])
for k, f in enumerate(order): TRI2[f] = NEWT[k]
NF2 = len(TRI2); CI2 = TRI2.ravel(); PVI2 = CI2.copy(); PVI2[2::3] = -PVI2[2::3] - 1
changed_faces = np.array(order); cc = np.array([3 * f + j for f in changed_faces for j in range(3)])
L = VR2 * 100.0
def tri_file(f): return L[TRI2[f]]
# normals (flat, file frame: the source corner normals equal -cross of the UE-converted triangle -> in file frame use the cross that matches the source)
fn_src = NT[NIX[3 * SEL[0]]]; tf0 = L[TRI[SEL[0]]]; cr0 = np.cross(tf0[1] - tf0[0], tf0[2] - tf0[0]); SIGN = 1.0 if cr0 @ fn_src > 0 else -1.0
NT2 = list(NT); NIX2 = np.concatenate([NIX, np.zeros(3 * (NF2 - NF), np.int64)])
FN = {}
for f in changed_faces:
    t = tri_file(f); n = SIGN * np.cross(t[1] - t[0], t[2] - t[0]); n /= np.linalg.norm(n); FN[f] = n; NT2.append(n); NIX2[3 * f:3 * f + 3] = len(NT2) - 1
NT2 = np.array(NT2)
# UVs
UV2, UVI2 = {}, {}
for k in UVT:
    tab = list(UVT[k]); idx = np.concatenate([UVI[k], np.zeros(3 * (NF2 - NF), np.int64)])
    for f in changed_faces:
        t = tri_file(f)
        if k == 'UVMap': uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0)]
        else:
            ax = int(np.abs(FN[f]).argmax()); uvs = [((p[1], p[0]) if ax == 2 else (p[1], p[2]) if ax == 0 else (p[2], p[0])) for p in t]; uvs = [(a / 1e4, b / 1e4) for a, b in uvs]
        for j in range(3): tab.append(uvs[j]); idx[3 * f + j] = len(tab) - 1
    UV2[k] = np.array(tab); UVI2[k] = idx
TAN2, BIN2 = {}, {}
for k in TAN:
    Tn = np.concatenate([TAN[k], np.zeros((3 * (NF2 - NF), 3))]); Bn = np.concatenate([BIN[k], np.zeros((3 * (NF2 - NF), 3))])
    for f in changed_faces:
        Pr = tri_file(f) / 100.0; U = UV2[k][UVI2[k][3 * f:3 * f + 3]]; e1, e2 = Pr[1] - Pr[0], Pr[2] - Pr[0]; d1, d2 = U[1] - U[0], U[2] - U[0]; r_ = d1[0] * d2[1] - d2[0] * d1[1]
        if abs(r_) < 1e-18: Tt, Bt = e1, e2
        else: Tt = (e1 * d2[1] - e2 * d1[1]) / r_; Bt = (e2 * d1[0] - e1 * d2[0]) / r_
        n = FN[f]
        for j in range(3):
            t_ = Tt - n * (Tt @ n); t_ = t_ / max(np.linalg.norm(t_), 1e-12); sgn = 1.0 if np.cross(n, t_) @ Bt >= 0 else -1.0; Tn[3 * f + j] = t_; Bn[3 * f + j] = np.cross(n, t_) * sgn
    TAN2[k] = Tn; BIN2[k] = Bn
MAT2 = np.concatenate([MAT, np.full(NF2 - NF, 1, np.int32)]); MAT2[changed_faces] = 1
# Edges: keep surviving entries (re-pointed when their corner now starts another edge), append new edges at their first corner
def epair(c): f, j = divmod(int(c), 3); a, b = TRI2[f][j], TRI2[f][(j + 1) % 3]; return (min(a, b), max(a, b))
def epair0(c): f, j = divmod(int(c), 3); a, b = TRI[f][j], TRI[f][(j + 1) % 3]; return (min(a, b), max(a, b))
first = {}
for c in range(3 * NF2):
    p = epair(c)
    if p not in first: first[p] = c
E2, seen = [], set()
for c in EDG:
    p = epair0(c)
    if p in first and p not in seen: E2.append(int(c) if epair(c) == p else first[p]); seen.add(p)
for p, c in sorted(first.items(), key=lambda kv: kv[1]):
    if p not in seen: E2.append(c); seen.add(p)
put(g.one('Vertices'), 'd', VR2); put(g.one('PolygonVertexIndex'), 'i', PVI2.astype(np.int32)); put(g.one('Edges'), 'i', np.array(E2, np.int32))
put(LN.one('Normals'), 'd', NT2); put(LN.one('NormalsIndex'), 'i', NIX2.astype(np.int32))
for k in UVL: put(UVL[k].one('UV'), 'd', UV2[k]); put(UVL[k].one('UVIndex'), 'i', UVI2[k].astype(np.int32))
for k in TL: put(TL[k].one('Tangents'), 'd', TAN2[k]); put(BL[k].one('Binormals'), 'd', BIN2[k])
put(g.one('LayerElementMaterial').one('Materials'), 'i', MAT2)
data = F.write_bytes(new); dst = os.path.join(OUT, 'fbx', 'part_02484.fbx'); open(dst, 'wb').write(data)
REP = {'source': SCOPE['source'], 'candidate': {'path': 'fbx/part_02484.fbx', 'sha256': hashlib.sha256(data).hexdigest()}, 'sourceFaces': NF, 'candidateFaces': int(NF2), 'scopeFaces': len(SEL), 'newTriangles': int(len(NEWT)),
       'reusedFaceNumbers': SEL, 'appendedFaceNumbers': [NF, int(NF2 - 1)], 'newVertices': len(newV), 'interiorSourceVerticesMoved': [int(v) for v in interior],
       'design': {'outlinePlanCm': Q.tolist(), 'lipCm': {'port': 16, 'rear': 10, 'starboard': 16, 'front': 12}, 'profile': {'offsetCm': KS, 'recessCm': DEP}, 'recessAxis': N0.round(5).tolist(), 'rings': RINGS},
       'maxRecessCm': max(D.values()), 'orientSign': float(ORIENT), 'normalSign': SIGN}
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1); np.save(os.path.join(OUT, 'changed_faces.npy'), changed_faces)
print('BUILD_OK', json.dumps({k: REP[k] for k in ('candidateFaces', 'newTriangles', 'newVertices', 'maxRecessCm')}))
