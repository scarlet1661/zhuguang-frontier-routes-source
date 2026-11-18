# MAIN622 checks of the north-wall FBX against the OBJ, the template and the mother rock. Usage: python c2_check.py <out dir>
import os, sys, json, math, hashlib
import numpy as np
sys.dont_write_bytecode = True
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; LAB = os.path.join(GAME, 'Starship-Unreal-Lab'); EV = os.path.join(LAB, 'Automation', 'Evidence'); W14 = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-WORLD-14-belt-environment-v1')
sys.path.insert(0, os.path.join(W14, 'source-material-rebuild-p0')); import k6_fbxio as K
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); ar = lambda nd: K.value(nd.props[0])
OUT = sys.argv[1]; REP = jl(os.path.join(OUT, 'data', 'build-report.json')); FBX = os.path.join(OUT, REP['candidate']['fbx']); TPL = os.path.join(GAME, *REP['input']['template']['path'].split('/')); OBJ = os.path.join(GAME, *REP['input']['obj']['path'].split('/'))
TAB = jl(os.path.join(OUT, 'data', 'slot-face-table.json')); C = {}; ok = True
def put(name, passed, **kw):
    global ok
    C[name] = {'pass': None if passed is None else bool(passed), **kw}; ok = ok and (passed is None or bool(passed)); print('  %-26s %s %s' % (name, {True: 'PASS', False: 'FAIL', None: 'MEASURED'}[passed if passed is None else bool(passed)], json.dumps(kw, ensure_ascii=False)[:240]))
def geom(doc): return [n for n in [n for n in doc['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
def load(path):
    d = K.read(path); g = geom(d); VR = ar(g.one('Vertices')).reshape(-1, 3); P = ar(g.one('PolygonVertexIndex')).copy(); assert np.all(P[2::3] < 0); P[2::3] = -P[2::3] - 1
    ln = g.one('LayerElementNormal'); lu = g.one('LayerElementUV')
    return {'doc': d, 'VR': VR, 'T': P.reshape(-1, 3), 'NT': ar(ln.one('Normals')).reshape(-1, 3), 'NI': ar(ln.one('NormalsIndex')).reshape(-1, 3), 'UT': ar(lu.one('UV')).reshape(-1, 2), 'UI': ar(lu.one('UVIndex')).reshape(-1, 3), 'MAT': np.asarray(ar(g.one('LayerElementMaterial').one('Materials'))), 'TAN': ar(g.one('LayerElementTangent').one('Tangents')).reshape(-1, 3, 3)}
A = load(FBX); M = load(TPL); site = lambda r: np.asarray(r)[..., [1, 0, 2]] / 100.0; sdir = lambda r: np.asarray(r)[..., [1, 0, 2]]
# 1. nodes: only geometry arrays and the two names differ
diff = []
def cmp(a, b, path):
    p = path + '/' + a.name
    if a.name != b.name or len(a.kids) != len(b.kids): diff.append(p + ' (structure)'); return
    if list(a.props) != list(b.props): diff.append(p)
    for x, y in zip(a.kids, b.kids): cmp(x, y, p)
for x, y in zip(A['doc']['top'], M['doc']['top']): cmp(x, y, '')
leaf = sorted({d.split('/')[-1] for d in diff}); allowed = {'Vertices', 'PolygonVertexIndex', 'Edges', 'Normals', 'NormalsIndex', 'UV', 'UVIndex', 'Tangents', 'Binormals', 'Materials', 'Smoothing', 'Geometry', 'Model'}
put('fileNodes', set(leaf) <= allowed and not any('structure' in d for d in diff), differ=leaf, note='Geometry / Model differ only by name (SM_NorthMouthGallery); materials, connections, axes, unit, properties as the installed mother rock')
# 2. same geometry as the OBJ
V = []; F = []
for l in open(OBJ):
    p = l.split()
    if p and p[0] == 'v': V.append([float(x) for x in p[1:4]])
    if p and p[0] == 'f': F.append([int(x.split('/')[0]) - 1 for x in p[1:]])
V = np.array(V); F = np.array(F); S = site(A['VR'])
put('vertices', len(S) == len(V) and float(np.abs(S - V).max()) < 1e-9, count=int(len(S)), largestDifferenceM=float('%.3g' % np.abs(S - V).max()))
put('triangles', np.array_equal(A['T'], F[:, [0, 2, 1]]), count=int(len(A['T'])), rule='n-th triangle = n-th OBJ face, corners (a, c, b)')
P = S[A['T']]; cr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); vol = float(np.einsum('ij,ij->i', P[:, 0], np.cross(P[:, 1], P[:, 2])).sum() / 6)
PM = site(M['VR'])[M['T']]; volm = float(np.einsum('ij,ij->i', PM[:, 0], np.cross(PM[:, 1], PM[:, 2])).sum() / 6)
put('orientation', np.sign(vol) == np.sign(volm) and vol < 0, storedSignedVolumeM3=round(vol), motherRockStoredSignedVolumeM3=round(volm), note='same sign as the installed mother rock: outward after the import axis conversion, as the mother rock')
eu = {}
for t in A['T']:
    for q in range(3): k = (int(t[q]), int(t[(q + 1) % 3])); eu[k] = eu.get(k, 0) + 1
put('closed', all(v == 1 for v in eu.values()) and all((b, a) in eu for a, b in eu), directedEdges=len(eu))
r32 = A['VR'].astype(np.float32)[A['T']]; c2 = (np.cross(r32[:, 1] - r32[:, 0], r32[:, 2] - r32[:, 0]).astype(np.float64) ** 2).sum(1); area = np.linalg.norm(cr, axis=1) / 2
put('degenerate', float(c2.min()) > 1e-8, smallestCross2Cm4=float('%.3g' % c2.min()), smallestAreaM2=float('%.3g' % area.min()), note='native import drops |cross|^2 < 1e-8 (cm^4); the smallest triangle is the OBJ\'s own')
# 3. slots, UV rule, normals
FN = -cr / np.linalg.norm(cr, axis=1)[:, None]; slot = A['MAT']; tab = np.array([r['slot'] for r in TAB['faces']])
put('slots', np.array_equal(slot, tab) and set(slot.tolist()) == {0, 1}, slot0=int((slot == 0).sum()), slot1=int((slot == 1).sum()), byWhy=TAB['counts']['byWhy'])
du = 0.0
for f in range(len(P)):
    ax = int(np.argmax(np.abs(FN[f]))); a, b = [(1, 2), (0, 2), (0, 1)][ax]; uv = P[f][:, [a, b]] / (1260.0 if slot[f] == 0 else 16.0)
    if slot[f] == 1: uv = uv - np.floor(uv.min(0))
    du = max(du, float(np.abs(uv - A['UT'][A['UI'][f]]).max()))
put('uv0Rule', du < 1e-8, largestDifference=float('%.3g' % du), rule='mother rock box projection, 1260 m (slot 0) / 16 m (slot 1) per unit')
CN = sdir(A['NT'][A['NI']]); dev = np.degrees(np.arccos(np.clip(np.einsum('tcj,tj->tc', CN, FN), -1, 1))); put('cornerNormals', float(dev.max()) < 60 and np.allclose(np.linalg.norm(CN, axis=-1), 1, atol=1e-6), largestAngleToFaceDeg=round(float(dev.max()), 1), meanDeg=round(float(dev.mean()), 2))
cosax = np.abs(FN).max(1); put('textureStretch', None, note='box projection: a face tilted from its projection axis is stretched by 1 / cos in one direction (as on the mother rock)', worstStretch=round(float(1 / cosax.min()), 2), areaShareStretchedOver1_25=round(float(area[1 / cosax > 1.25].sum() / area.sum()), 3))
# 4. coplanar overlaps > 1 mm2 among the wall's own triangles
def clip_area(Pa, Pb):
    poly = [tuple(p) for p in Pa]
    for i in range(3):
        a, b = Pb[i], Pb[(i + 1) % 3]; s = (Pb[(i + 2) % 3][0] - a[0]) * (b[1] - a[1]) - (Pb[(i + 2) % 3][1] - a[1]) * (b[0] - a[0]); out = []
        for k in range(len(poly)):
            p, q = poly[k], poly[(k + 1) % len(poly)]; dp = ((p[0] - a[0]) * (b[1] - a[1]) - (p[1] - a[1]) * (b[0] - a[0])) * np.sign(s); dq = ((q[0] - a[0]) * (b[1] - a[1]) - (q[1] - a[1]) * (b[0] - a[0])) * np.sign(s)
            if dp >= 0: out.append(p)
            if (dp >= 0) != (dq >= 0): t = dp / (dp - dq); out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
        poly = out
        if len(poly) < 3: return 0.0
    return 0.5 * abs(sum(poly[k][0] * poly[(k + 1) % len(poly)][1] - poly[(k + 1) % len(poly)][0] * poly[k][1] for k in range(len(poly))))
lo, hi = P.min(1), P.max(1); cop = []
for f in range(len(P)):
    n = FN[f]; m = (np.abs(FN @ n) > 1 - 1e-9) & (np.abs((P[:, 0] - P[f, 0]) @ n) < 1e-4) & (lo <= hi[f] + 1e-6).all(1) & (hi >= lo[f] - 1e-6).all(1); m[:f + 1] = False
    if not m.any(): continue
    u = np.cross(n, [1, 0, 0] if abs(n[0]) < 0.9 else [0, 1, 0]); u /= np.linalg.norm(u); v = np.cross(n, u); to2 = lambda X: np.stack([X @ u, X @ v], -1)
    for g in np.where(m)[0]:
        a_ = clip_area(to2(P[f]), to2(P[g]))
        if a_ > 1e-6: cop.append([int(f), int(g), round(a_, 6)])
put('coplanarOverlap', not cop, pairsAbove1mm2=cop[:8])
# 5. where the wall meets the mother rock: the same projection axis on both sides gives the same UV (the texture runs on)
MF = -np.cross(PM[:, 1] - PM[:, 0], PM[:, 2] - PM[:, 0]); MF = MF / np.linalg.norm(MF, axis=1)[:, None]; MC = PM.mean(1); wc = P.mean(1)
near_m = []; same_ax = []; dmin = []
for f in range(len(P)):
    d = np.linalg.norm(MC - wc[f], axis=1); k = int(np.argmin(d)); dmin.append(float(d[k]))
for f in np.where(np.array(dmin) < 8.0)[0]:
    d = np.linalg.norm(MC - wc[f], axis=1); k = int(np.argmin(d)); near_m.append(int(f)); same_ax.append(int(np.argmax(np.abs(FN[f]))) == int(np.argmax(np.abs(MF[k]))) and slot[f] == M['MAT'][k])
put('seamWithMotherRock', None, wallFacesWithAMotherRockFaceCentreWithin8m=len(near_m), shareWithTheSameProjectionAxisAndSlot=round(float(np.mean(same_ax)) if same_ax else 0.0, 3), note='same axis and slot = the same UV for the same point: the photo, the phase map and the rock-bed tone run across the joint')
# 6. clearance and collision are carried over from the input
put('clearance', None, record=REP['input']['clearance']['record'], note='vertices and triangles are those of the cleared OBJ (checked above), so the gallery intersection of 0 m3 is unchanged; no collision is authored (no UCX nodes)')
ucx = [n for n in [n for n in A['doc']['top'] if n.name == 'Objects'][0].kids if n.name == 'Model' and b'UCX' in K.value(n.props[1])]; put('noNewCollision', not ucx, collisionModels=len(ucx))
REPC = {'task': 'MAIN622', 'fbx': {'path': REP['candidate']['fbx'], 'sha256': sha(FBX)}, 'allPassed': bool(ok), 'checks': C, 'notChecked': ['Unreal import and readback', 'the real materials, lights and exposure', 'any ship sweep (geometry is the engineering\'s cleared OBJ)']}
json.dump(REPC, open(os.path.join(OUT, 'data', 'check-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print('C2_CHECK', 'ALL PASS' if ok else 'FAILED', sha(FBX)[:12])
