# ART-WORLD-14 candidate-north-mouth-surface-p0 (Claude, MAIN622, contract ART-WORLD-14-mine-mouth-surface-main622.json):
# the engineering's continuous north wall (Transfer622/clear/NorthMouth.obj, 1044 triangles) written as one independent FBX with the two installed
# slots of the mother rock and a UV0 made by the mother rock's own rule. Geometry is taken as it is: same vertices, same triangles, same outward
# orientation, the gallery clearance kept.
#  slots     0 MI_W13_RockMass  (bound to MI_CavernNaturalPhoto, 1260 m per UV unit): natural rock = the crown and fracture at the outer end (region
#              'brow') and the unmined wall (region 'bank')
#            1 MI_W11_CutFace   (bound to MI_CavernCut, 16 m per UV unit): cut rock = the three benches (region 'quarry': treads, risers, their ends and
#              the buried underside) and the faces the haulage gallery actually cut (the 26 faces 1018-1043 the clearance cut added, 5 of them
#              in region 'bank')
#  UV0       box projection of the triangle's site-metre corners by the dominant axis of its face normal, / 1260 (slot 0) or / 16 (slot 1), whole
#            numbers taken off the cut slot per triangle: exactly the rule of the installed mother rock (MAIN613 g1_build.py), so a point of the
#            wall and a point of the mother rock at the same place and with the same dominant axis get the same UV
#  normals   area-weighted, smooth inside 28 degrees, same slot only (the mother rock's rule); tangents from UV0
#  FBX       the installed mother rock FBX is the template (same nodes, axes, unit, the two material nodes); raw = site (y, x, z) cm; stored winding
#            = the mother rock's (outward in the raw frame), i.e. the OBJ corners reversed
# Usage: python c1_build.py <out dir>
import os, sys, json, math, hashlib
import numpy as np
sys.dont_write_bytecode = True
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); EV = os.path.join(LAB, 'Automation', 'Evidence'); GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art'); W14 = os.path.join(GA, 'ART-WORLD-14-belt-environment-v1')
sys.path.insert(0, os.path.join(W14, 'source-material-rebuild-p0')); import k6_fbxio as K
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
OUT = sys.argv[1]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True); os.makedirs(os.path.join(OUT, 'data'), exist_ok=True)
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-mine-mouth-surface-main622.json'); CON = jl(CONP)
OBJ = os.path.join(LAB, *CON['inputGeometry']['path'].split('/')[1:]); assert sha(OBJ) == CON['inputGeometry']['sha256']
CLR = os.path.join(LAB, *CON['required']['clearance']['path'].split('/')[1:]); assert sha(CLR) == CON['required']['clearance']['sha256']
UVSRC = os.path.join(GAME, *CON['required']['uvSource']['path'].split('/')); assert sha(UVSRC) == CON['required']['uvSource']['sha256']
BLK = os.path.join(os.path.dirname(OBJ), 'blockout.json'); TPL = os.path.join(EV, 'RockStation613', 'author-p0', 'launch-channel', 'SM_W14_MotherRock.fbx'); assert sha(TPL).startswith('5184fc03')
DRIFT = os.path.join(EV, 'RockStation613', 'author-p0', 'drift-source.json'); assert sha(DRIFT) == CON['galleryOrigin']['sha256']
PAR = {'name': 'SM_NorthMouthGallery', 'slots': ['MI_W13_RockMass', 'MI_W11_CutFace'], 'metresPerUv': {0: 1260.0, 1: 16.0}, 'smoothingAngleDeg': 28.0, 'galleryCutFaces': list(range(1018, 1044)), 'galleryNearM': 1.0}
# ---------------------------------------------------------------- input
V = []; F = []
for l in open(OBJ):
    p = l.split()
    if p and p[0] == 'v': V.append([float(x) for x in p[1:4]])
    if p and p[0] == 'f': F.append([int(x.split('/')[0]) - 1 for x in p[1:]])
V = np.array(V, float); F = np.array(F, np.int64); NT = len(F); assert NT == CON['required']['triangles'] and F.shape[1] == 3
B = jl(BLK); REG = np.array(B['regions']); BF = np.array(B['faces']); assert len(REG) == NT and all(any(np.array_equal(np.roll(a, k), b) for k in range(3)) for a, b in zip(BF, F))      # same triangles, same cyclic order (start corner differs)
P = V[F]; cr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); AREA = np.linalg.norm(cr, axis=1) / 2; FN = cr / np.linalg.norm(cr, axis=1)[:, None]
VOL = float(np.einsum('ij,ij->i', P[:, 0], np.cross(P[:, 1], P[:, 2])).sum() / 6.0); assert VOL > 0          # OBJ corners are outward with the right-hand rule in site axes
# the gallery cut: faces within 1 m of the drift cutter that face it (independent check of the 26 appended faces)
D = jl(DRIFT); CV = np.array(D[0]['cutterVertices']) / 100.0; CT = np.array(D[0]['cutterTriangles']); assert np.array_equal(CV, np.array(D[1]['cutterVertices']) / 100.0)
def dist_to(Pts, T):
    best = np.full(len(Pts), 1e9)
    for a, b, c in T:
        ab, ac = b - a, c - a; n = np.cross(ab, ac); n = n / np.linalg.norm(n); d = (Pts - a) @ n; q = Pts - d[:, None] * n; v2 = q - a
        d00, d01, d11, d20, d21 = ab @ ab, ab @ ac, ac @ ac, v2 @ ab, v2 @ ac; den = d00 * d11 - d01 * d01; v = (d11 * d20 - d01 * d21) / den; w = (d00 * d21 - d01 * d20) / den; inside = (v >= -1e-9) & (w >= -1e-9) & (v + w <= 1 + 1e-9)
        dd = np.where(inside, np.abs(d), 1e9)
        for e0, e1 in ((a, b), (b, c), (c, a)): e = e1 - e0; t = np.clip(((Pts - e0) @ e) / (e @ e), 0, 1); dd = np.minimum(dd, np.linalg.norm(Pts - (e0 + t[:, None] * e), axis=1))
        best = np.minimum(best, dd)
    return best
S7 = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [.5, .5, 0], [0, .5, .5], [.5, 0, .5], [1 / 3, 1 / 3, 1 / 3]]); dmax = dist_to(np.einsum('sk,tkj->tsj', S7, P).reshape(-1, 3), CV[CT]).reshape(-1, 7).max(1)
NEAR = np.where(dmax < PAR['galleryNearM'])[0]; GAL = sorted(set(PAR['galleryCutFaces'])); assert set(GAL) <= set(NEAR.tolist()), 'an appended gallery face is not at the cutter'
# ---------------------------------------------------------------- slots
SLOT = np.where(REG == 'quarry', 1, 0); SLOT[GAL] = 1; REASON = np.where(REG == 'quarry', 'bench (quarry)', np.where(REG == 'brow', 'crown / fracture (brow)', 'unmined wall (bank)')).astype(object)
for f in GAL: REASON[f] = 'haulage gallery cut' + (' (was bank)' if REG[f] == 'bank' else ' (quarry)')
# ---------------------------------------------------------------- stored winding (mother rock: outward in the raw frame = OBJ corners reversed)
T = F[:, [0, 2, 1]]; PT = V[T]; fnr = np.cross(PT[:, 1] - PT[:, 0], PT[:, 2] - PT[:, 0]); fnr = -fnr / np.linalg.norm(fnr, axis=1)[:, None]      # outward normal in site axes
assert np.allclose(fnr, FN)
# corner normals (rule of the mother rock)
VF = {}
for f in range(NT):
    for v in T[f]: VF.setdefault(int(v), []).append(f)
cos_t = math.cos(math.radians(PAR['smoothingAngleDeg'])); CN = np.zeros((NT, 3, 3))
for f in range(NT):
    for q in range(3):
        fs = np.array(VF[int(T[f, q])]); m = (FN[fs] @ FN[f] > cos_t) & (SLOT[fs] == SLOT[f]); nn = (FN[fs[m]] * AREA[fs[m], None]).sum(0); CN[f, q] = nn / np.linalg.norm(nn)
# UV0 (rule of the mother rock, g1_build.py of MAIN613)
UV = np.zeros((NT, 3, 2))
for f in range(NT):
    ax = int(np.argmax(np.abs(FN[f]))); a, b = [(1, 2), (0, 2), (0, 1)][ax]; uv = PT[f][:, [a, b]] / PAR['metresPerUv'][int(SLOT[f])]
    if SLOT[f] == 1: uv = uv - np.floor(uv.min(0))
    UV[f] = uv
# ---------------------------------------------------------------- write (template: installed mother rock)
raw = lambda p: np.asarray(p)[..., [1, 0, 2]] * 100.0; rawd = lambda d: np.asarray(d)[..., [1, 0, 2]]
VR = raw(V); NTAB = []; nidx = {}; UTAB = []; uidx = {}; NI = np.zeros((NT, 3), np.int32); UI = np.zeros((NT, 3), np.int32); TAN = np.zeros((NT, 3, 3)); BIN = np.zeros((NT, 3, 3))
for f in range(NT):
    for q in range(3):
        k = tuple(np.round(rawd(CN[f, q]), 9) + 0.0)
        if k not in nidx: nidx[k] = len(NTAB); NTAB.append(k)
        NI[f, q] = nidx[k]; k = tuple(np.round(UV[f, q], 9) + 0.0)
        if k not in uidx: uidx[k] = len(UTAB); UTAB.append(k)
        UI[f, q] = uidx[k]
    RP = VR[T[f]]; RN = np.array([NTAB[NI[f, q]] for q in range(3)]); RUV = np.array([UTAB[UI[f, q]] for q in range(3)]); e1, e2 = RP[1] - RP[0], RP[2] - RP[0]; d1, d2 = RUV[1] - RUV[0], RUV[2] - RUV[0]; det = d1[0] * d2[1] - d2[0] * d1[1]; det = det if abs(det) > 1e-20 else 1e-20
    Tt = (e1 * d2[1] - e2 * d1[1]) / det; Bt = (e2 * d1[0] - e1 * d2[0]) / det; Tc = Tt[None] - (Tt[None] * RN).sum(-1, keepdims=True) * RN; Tc = Tc / np.maximum(np.linalg.norm(Tc, axis=-1, keepdims=True), 1e-20); s_ = np.sign((np.cross(RN, Tc) * Bt[None]).sum(-1)); s_[s_ == 0] = 1; TAN[f] = Tc; BIN[f] = np.cross(RN, Tc) * s_[:, None]
def edges_of(tri):
    seen = set(); out = []
    for f in range(len(tri)):
        for j in range(3):
            e = (int(tri[f, j]), int(tri[f, (j + 1) % 3])); e = (min(e), max(e))
            if e not in seen: seen.add(e); out.append(3 * f + j)
    return np.array(out, np.int32)
doc = K.read(TPL); new = {'version': doc['version'], 'top': [K.clone(n) for n in doc['top']], 'footId': doc['footId']}; objs = [n for n in new['top'] if n.name == 'Objects'][0].kids
g = [n for n in objs if n.name == 'Geometry'][0]; mdl = [n for n in objs if n.name == 'Model'][0]; mats = [K.value(n.props[1]).split(b'\x00')[0].decode() for n in objs if n.name == 'Material']; assert mats == PAR['slots'], mats
g.props[1] = K.string((PAR['name'] + '.001').encode() + b'\x00\x01Geometry'); mdl.props[1] = K.string(PAR['name'].encode() + b'\x00\x01Model')
put = lambda nd, t, a: nd.props.__setitem__(0, K.array(t, np.asarray(a).reshape(-1)))
pvi = T.astype(np.int32).copy(); pvi[:, 2] = -pvi[:, 2] - 1
put(g.one('Vertices'), 'd', VR); put(g.one('PolygonVertexIndex'), 'i', pvi); put(g.one('Edges'), 'i', edges_of(T)); ln = g.one('LayerElementNormal'); put(ln.one('Normals'), 'd', np.array(NTAB)); put(ln.one('NormalsIndex'), 'i', NI)
lu = g.one('LayerElementUV'); put(lu.one('UV'), 'd', np.array(UTAB)); put(lu.one('UVIndex'), 'i', UI); put(g.one('LayerElementTangent').one('Tangents'), 'd', TAN); put(g.one('LayerElementBinormal').one('Binormals'), 'd', BIN)
put(g.one('LayerElementMaterial').one('Materials'), 'i', SLOT.astype(np.int32)); put(g.one('LayerElementSmoothing').one('Smoothing'), 'i', np.ones(NT, np.int32))
FBXO = os.path.join(OUT, 'fbx', PAR['name'] + '.fbx'); open(FBXO, 'wb').write(K.write_bytes(new))
# ---------------------------------------------------------------- slot / face table and report
rows = [{'face': f, 'objCorners': [int(x) for x in F[f]], 'storedCorners': [int(x) for x in T[f]], 'region': str(REG[f]), 'slot': int(SLOT[f]), 'material': PAR['slots'][int(SLOT[f])], 'why': str(REASON[f]), 'areaM2': round(float(AREA[f]), 3), 'dominantAxis': 'xyz'[int(np.argmax(np.abs(FN[f])))]} for f in range(NT)]
json.dump({'task': 'MAIN622', 'fbx': 'fbx/%s.fbx' % PAR['name'], 'faceOrder': 'face n = the n-th "f" line of NorthMouth.obj = the n-th triangle of the FBX', 'storedCorners': 'OBJ corners (a, b, c) are stored as (a, c, b): the mother rock\'s winding convention',
           'slots': {'0': {'name': PAR['slots'][0], 'boundTo': CON['required']['materials'][0]['asset'], 'metresPerUv': 1260}, '1': {'name': PAR['slots'][1], 'boundTo': CON['required']['materials'][1]['asset'], 'metresPerUv': 16}},
           'counts': {'slot0': int((SLOT == 0).sum()), 'slot1': int((SLOT == 1).sum()), 'byWhy': {k: int((REASON == k).sum()) for k in sorted(set(REASON))}}, 'areaM2': {'slot0': round(float(AREA[SLOT == 0].sum())), 'slot1': round(float(AREA[SLOT == 1].sum()))},
           'faces': rows}, open(os.path.join(OUT, 'data', 'slot-face-table.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
REP = {'task': 'MAIN622', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'input': {'obj': {'path': rel(OBJ), 'sha256': sha(OBJ)}, 'regions': {'path': rel(BLK), 'sha256': sha(BLK)}, 'clearance': {'path': rel(CLR), 'sha256': sha(CLR), 'record': jl(CLR)}, 'drift': {'path': rel(DRIFT), 'sha256': sha(DRIFT)}, 'uvRule': {'path': rel(UVSRC), 'sha256': sha(UVSRC)}, 'template': {'path': rel(TPL), 'sha256': sha(TPL)}},
       'candidate': {'fbx': 'fbx/%s.fbx' % PAR['name'], 'sha256': sha(FBXO), 'model': PAR['name'], 'triangles': NT, 'vertices': int(len(V)), 'slots': PAR['slots']}, 'parameters': {k: (v if k != 'metresPerUv' else {str(a): b for a, b in v.items()}) for k, v in PAR.items()},
       'geometry': {'volumeM3': round(VOL, 1), 'areaM2': round(float(AREA.sum()), 1), 'smallestAreaM2': float('%.4g' % AREA.min()), 'galleryFacesWithin1mOfTheCutter': [int(x) for x in NEAR]},
       'layers': {'uv0': 'box projection by the dominant axis of the face normal in site metres; slot 0 / 1260, slot 1 / 16 with whole numbers taken off per triangle (mother rock rule)', 'normals': 'area-weighted, smooth inside 28 degrees within one slot', 'smoothing': 'all 1', 'tangents': 'from UV0, Gram-Schmidt against the corner normal'},
       'uvTable': len(UTAB), 'normalTable': len(NTAB)}
json.dump(REP, open(os.path.join(OUT, 'data', 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('C1_BUILD', REP['candidate']['sha256'][:12], 'tris', NT, 'verts', len(V), 'slot0', int((SLOT == 0).sum()), 'slot1', int((SLOT == 1).sum()), 'near cutter', len(NEAR), 'uv', len(UTAB), 'normals', len(NTAB))
