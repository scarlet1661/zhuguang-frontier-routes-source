# ART-WORLD-14 candidate-berth-workface-p0 (Claude, MAIN624): write the carved north wall as one FBX on the MAIN622 FBX (7bd62f66).
# Outside the 26 work-domain faces every array entry is copied bit for bit (vertices, triangles, corner normals, UV0, tangents, slot, smoothing).
# Inside: the carve of e1_carve.py; the first 26 new triangles take the domain ordinals, the rest are appended. Slots: rock shoulder -> 0 (natural,
# MI_W13_RockMass), offset flat cut and the untouched parts of the benches -> 1 (cut, MI_W11_CutFace). UV0: mother rock rule. Corner normals: rule
# (area-weighted, 28 deg, same slot) inside the domain; at original vertices of untouched bench planes the old stored corner normal is kept, so the
# shading across the perimeter is as before.
# Usage: python f1_build.py <work dir>     (reads <work>/data/carve.*, writes <work>/fbx/SM_NorthMouthGallery.fbx + data/build-report.json)
import os, sys, json, math, hashlib
import numpy as np
sys.dont_write_bytecode = True
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); W14 = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-WORLD-14-belt-environment-v1')
sys.path.insert(0, os.path.join(W14, 'source-material-rebuild-p0')); import k6_fbxio as K
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); ar = lambda nd: K.value(nd.props[0]); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
WD = sys.argv[1]; os.makedirs(os.path.join(WD, 'fbx'), exist_ok=True)
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-berth-workface-main624.json'); CON = jl(CONP); BASE = os.path.join(GAME, *CON['startingFBX']['path'].split('/')); assert sha(BASE) == CON['startingFBX']['sha256']
J = jl(os.path.join(WD, 'data', 'carve.json')); Z = np.load(os.path.join(WD, 'data', 'carve.npz')); KEYS = [int(k) for k in Z['keys']]; PTS = {k: p for k, p in zip(KEYS, Z['pts'])}; ORIG = {k: int(o) for k, o in zip(KEYS, Z['orig'])}
doc = K.read(BASE); new = {'version': doc['version'], 'top': [K.clone(n) for n in doc['top']], 'footId': doc['footId']}; g = [n for n in [n for n in new['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
VR = ar(g.one('Vertices')).reshape(-1, 3).copy(); PV = ar(g.one('PolygonVertexIndex')).copy(); PV[2::3] = -PV[2::3] - 1; T0 = PV.reshape(-1, 3).copy(); ln = g.one('LayerElementNormal'); lu = g.one('LayerElementUV')
NT = [tuple(x) for x in ar(ln.one('Normals')).reshape(-1, 3)]; NI0 = ar(ln.one('NormalsIndex')).reshape(-1, 3).copy(); UT = [tuple(x) for x in ar(lu.one('UV')).reshape(-1, 2)]; UI0 = ar(lu.one('UVIndex')).reshape(-1, 3).copy()
TAN0 = ar(g.one('LayerElementTangent').one('Tangents')).reshape(-1, 3, 3).copy(); BIN0 = ar(g.one('LayerElementBinormal').one('Binormals')).reshape(-1, 3, 3).copy(); MAT0 = np.asarray(ar(g.one('LayerElementMaterial').one('Materials'))).copy(); SMO0 = np.asarray(ar(g.one('LayerElementSmoothing').one('Smoothing'))).copy()
site = lambda r: np.asarray(r)[..., [1, 0, 2]] / 100.0; raw = lambda p: np.asarray(p)[..., [1, 0, 2]] * 100.0; rawd = lambda d: np.asarray(d)[..., [1, 0, 2]]
NV0, NF0 = len(VR), len(T0); DOM = J['domainFaces']; assert all(MAT0[f] == 1 for f in DOM)
# ---------------------------------------------------------------- vertices
vid = {}; VS = site(VR).copy(); extra = []
for k in KEYS:
    if ORIG[k] >= 0:
        vid[k] = ORIG[k]
        if np.linalg.norm(PTS[k] - VS[ORIG[k]]) > 1e-9: VS[ORIG[k]] = PTS[k]                      # an interior vertex of the domain cut by the shoulder
    else: vid[k] = NV0 + len(extra); extra.append(PTS[k])
VS = np.concatenate([VS, np.array(extra)]) if extra else VS; moved = [v for v in range(NV0) if np.linalg.norm(VS[v] - site(VR[v])) > 1e-9]
inside_dom = {v for f in DOM for v in T0[f]}; outside_used = {v for f in range(NF0) if f not in DOM for v in T0[f]}; assert not (set(moved) & outside_used), 'a moved vertex is used outside the domain'
VRN = raw(VS); VRN[:NV0][[v for v in range(NV0) if v not in moved]] = VR[[v for v in range(NV0) if v not in moved]]   # untouched vertices: exact raw copies
# ---------------------------------------------------------------- triangles (stored corners = OBJ order reversed: (a, c, b))
NEWT = []; SLOTN = []; TAGS = []
for t in J['triangles']:
    a, b, c = (vid[k] for k in t['chart']); NEWT.append((a, c, b)); SLOTN.append(t['slot']); TAGS.append(t)
order = list(DOM) + list(range(NF0, NF0 + len(NEWT) - len(DOM))); TRI = T0.copy(); TRI = np.concatenate([TRI, np.zeros((len(NEWT) - len(DOM), 3), TRI.dtype)])
MAT = np.concatenate([MAT0, np.zeros(len(NEWT) - len(DOM), MAT0.dtype)]); SMO = np.concatenate([SMO0, np.ones(len(NEWT) - len(DOM), SMO0.dtype)])
for o, t, s in zip(order, NEWT, SLOTN): TRI[o] = t; MAT[o] = s
NF = len(TRI); CH = sorted(order)
P = VS[TRI]; cr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); AREA = np.linalg.norm(cr, axis=1) / 2; FN = -cr / np.maximum(np.linalg.norm(cr, axis=1)[:, None], 1e-30)     # outward (stored winding is reversed)
VF = {}
for f in range(NF):
    for v in TRI[f]: VF.setdefault(int(v), []).append(f)
cos_t = math.cos(math.radians(28.0)); NI = np.concatenate([NI0, np.zeros((NF - NF0, 3), NI0.dtype)]); UI = np.concatenate([UI0, np.zeros((NF - NF0, 3), UI0.dtype)]); TAN = np.concatenate([TAN0, np.zeros((NF - NF0, 3, 3))]); BIN = np.concatenate([BIN0, np.zeros((NF - NF0, 3, 3))])
ntab = {k: i for i, k in enumerate(NT)}; utab = {}
def nidx(n):
    k = tuple(np.round(rawd(n), 9) + 0.0)
    if k not in ntab: ntab[k] = len(NT); NT.append(k)
    return ntab[k]
def uidx(u):
    k = tuple(np.round(u, 9) + 0.0)
    if k not in utab: utab[k] = len(UT); UT.append(k)
    return utab[k]
OLDCN = {(int(f), int(v)): NI0[f, q] for f in DOM for q, v in enumerate(T0[f])}       # stored corner normal of an old domain face at its vertex
keep = 0
for o, t in zip(order, TAGS):
    for q in range(3):
        v = int(TRI[o, q])
        if t['tag'][0] == 'old' and v < NV0 and (t['face'], v) in OLDCN and v not in moved: NI[o, q] = OLDCN[(t['face'], v)]; keep += 1
        else:
            fs = np.array(VF[v]); m = (FN[fs] @ FN[o] > cos_t) & (MAT[fs] == MAT[o]); nn = (FN[fs[m]] * AREA[fs[m], None]).sum(0); NI[o, q] = nidx(nn / np.linalg.norm(nn))
    ax = int(np.argmax(np.abs(FN[o]))); ia, ib = [(1, 2), (0, 2), (0, 1)][ax]; uv = P[o][:, [ia, ib]] / (1260.0 if MAT[o] == 0 else 16.0)
    if MAT[o] == 1: uv = uv - np.floor(uv.min(0))
    for q in range(3): UI[o, q] = uidx(uv[q])
    RP = VRN[TRI[o]]; RN = np.array([NT[NI[o, q]] for q in range(3)]); RUV = np.array([UT[UI[o, q]] for q in range(3)]); e1, e2 = RP[1] - RP[0], RP[2] - RP[0]; d1, d2 = RUV[1] - RUV[0], RUV[2] - RUV[0]; det = d1[0] * d2[1] - d2[0] * d1[1]; det = det if abs(det) > 1e-20 else 1e-20
    Tt = (e1 * d2[1] - e2 * d1[1]) / det; Bt = (e2 * d1[0] - e1 * d2[0]) / det; Tc = Tt[None] - (Tt[None] * RN).sum(-1, keepdims=True) * RN; Tc = Tc / np.maximum(np.linalg.norm(Tc, axis=-1, keepdims=True), 1e-20); s_ = np.sign((np.cross(RN, Tc) * Bt[None]).sum(-1)); s_[s_ == 0] = 1; TAN[o] = Tc; BIN[o] = np.cross(RN, Tc) * s_[:, None]
def edges_of(tri):
    seen = set(); out = []
    for f in range(len(tri)):
        for j in range(3):
            e = (int(tri[f, j]), int(tri[f, (j + 1) % 3])); e = (min(e), max(e))
            if e not in seen: seen.add(e); out.append(3 * f + j)
    return np.array(out, np.int32)
assert set(edges_of(T0).tolist()) == set(ar(g.one('Edges')).tolist())
put = lambda nd, t, a: nd.props.__setitem__(0, K.array(t, np.asarray(a).reshape(-1)))
pvi = TRI.astype(np.int32).copy(); pvi[:, 2] = -pvi[:, 2] - 1
put(g.one('Vertices'), 'd', VRN); put(g.one('PolygonVertexIndex'), 'i', pvi); put(g.one('Edges'), 'i', edges_of(TRI)); put(ln.one('Normals'), 'd', np.array(NT)); put(ln.one('NormalsIndex'), 'i', NI.astype(np.int32))
put(lu.one('UV'), 'd', np.array(UT)); put(lu.one('UVIndex'), 'i', UI.astype(np.int32)); put(g.one('LayerElementTangent').one('Tangents'), 'd', TAN); put(g.one('LayerElementBinormal').one('Binormals'), 'd', BIN)
put(g.one('LayerElementMaterial').one('Materials'), 'i', MAT.astype(np.int32)); put(g.one('LayerElementSmoothing').one('Smoothing'), 'i', SMO.astype(np.int32))
FBXO = os.path.join(WD, 'fbx', 'SM_NorthMouthGallery.fbx'); open(FBXO, 'wb').write(K.write_bytes(new))
from collections import Counter
REP = {'task': 'MAIN624', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'base': {'path': rel(BASE), 'sha256': sha(BASE), 'triangles': NF0, 'vertices': NV0}, 'candidate': {'fbx': 'fbx/SM_NorthMouthGallery.fbx', 'sha256': sha(FBXO), 'triangles': int(NF), 'vertices': int(len(VS))},
       'domain': {'faces': DOM, 'perimeterEdgesObjVertexIds': J['perimeterEdges'], 'perimeterMarginM': J['perimeterMarginM']}, 'newTriangleOrdinals': {'reusingDomainOrdinals': DOM, 'appended': [NF0, NF - 1]},
       'byCutter': dict(Counter((t['cutter'] or 'bench left as it was') for t in TAGS)), 'bySlot': {'0 natural (rock shoulder)': int(sum(1 for s in SLOTN if s == 0)), '1 cut (offset cuts + rest of the benches)': int(sum(1 for s in SLOTN if s == 1))},
       'movedVertices': moved, 'newVertices': [NV0, int(len(VS)) - 1], 'cornerNormalsKeptFromTheOldFaces': keep, 'cutters': J['cutters'],
       'layers': {'uv0': 'mother rock rule on every domain triangle (box projection, 1260 m natural / 16 m cut)', 'normals': 'rule inside the domain; old stored normals kept at original vertices of untouched bench planes', 'outsideTheDomain': 'every array entry copied bit for bit'}}
json.dump(REP, open(os.path.join(WD, 'data', 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('F1_BUILD', REP['candidate']['sha256'][:12], 'tris', NF, 'verts', len(VS), 'slots', REP['bySlot'], 'moved', moved, 'kept normals', keep)
