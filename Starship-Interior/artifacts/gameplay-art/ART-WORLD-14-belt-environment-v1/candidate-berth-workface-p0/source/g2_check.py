# MAIN624 checks of the carved FBX against the MAIN622 FBX (numpy part) and the merged report. Usage: python g2_check.py <work dir>
import os, sys, json, math, hashlib
import numpy as np
sys.dont_write_bytecode = True
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; EV = os.path.join(GAME, 'Starship-Unreal-Lab', 'Automation', 'Evidence'); W14 = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-WORLD-14-belt-environment-v1')
sys.path.insert(0, os.path.join(W14, 'source-material-rebuild-p0')); import k6_fbxio as K
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); ar = lambda nd: K.value(nd.props[0])
WD = sys.argv[1]; REP = jl(os.path.join(WD, 'data', 'build-report.json')); BL = jl(os.path.join(WD, 'data', 'check-bvh.json')); FBX = os.path.join(WD, REP['candidate']['fbx']); BASE = os.path.join(GAME, *REP['base']['path'].split('/')); C = {}; ok = True
def put(name, passed, **kw):
    global ok
    passed = None if passed is None else bool(passed); C[name] = {'pass': passed, **kw}; ok = ok and (passed is None or bool(passed)); print('  %-24s %s %s' % (name, {True: 'PASS', False: 'FAIL', None: 'MEASURED'}[passed if passed is None else bool(passed)], json.dumps(kw, ensure_ascii=False)[:230]))
def load(path):
    d = K.read(path); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; P = ar(g.one('PolygonVertexIndex')).copy(); P[2::3] = -P[2::3] - 1; ln = g.one('LayerElementNormal'); lu = g.one('LayerElementUV')
    return {'doc': d, 'VR': ar(g.one('Vertices')).reshape(-1, 3), 'T': P.reshape(-1, 3), 'N': ar(ln.one('Normals')).reshape(-1, 3)[ar(ln.one('NormalsIndex')).reshape(-1, 3)], 'UV': ar(lu.one('UV')).reshape(-1, 2)[ar(lu.one('UVIndex')).reshape(-1, 3)],
            'TAN': ar(g.one('LayerElementTangent').one('Tangents')).reshape(-1, 3, 3), 'BIN': ar(g.one('LayerElementBinormal').one('Binormals')).reshape(-1, 3, 3), 'MAT': np.asarray(ar(g.one('LayerElementMaterial').one('Materials'))), 'SMO': np.asarray(ar(g.one('LayerElementSmoothing').one('Smoothing')))}
A = load(FBX); B = load(BASE); site = lambda r: np.asarray(r)[..., [1, 0, 2]] / 100.0
diff = []
def cmp(a, b, path):
    p = path + '/' + a.name
    if a.name != b.name or len(a.kids) != len(b.kids): diff.append(p + ' (structure)'); return
    if list(a.props) != list(b.props): diff.append(p)
    for x, y in zip(a.kids, b.kids): cmp(x, y, p)
for x, y in zip(A['doc']['top'], B['doc']['top']): cmp(x, y, '')
leaf = sorted({d.split('/')[-1] for d in diff}); put('fileNodes', set(leaf) <= {'Vertices', 'PolygonVertexIndex', 'Edges', 'Normals', 'NormalsIndex', 'UV', 'UVIndex', 'Tangents', 'Binormals', 'Materials', 'Smoothing'} and not any('structure' in d for d in diff), differ=leaf)
DOM = set(REP['domain']['faces']); NF0 = len(B['T']); NV0 = len(B['VR']); out = np.array([f for f in range(NF0) if f not in DOM])
same = lambda k: bool(np.array_equal(A[k][out], B[k][out]))
put('outsideUnchanged', all(same(k) for k in ('T', 'N', 'UV', 'TAN', 'BIN', 'MAT', 'SMO')) and np.array_equal(A['VR'][np.unique(B['T'][out])], B['VR'][np.unique(B['T'][out])]), triangles=int(len(out)), layers='vertices, triangle corners, corner normals, UV0, tangents, binormals, slot, smoothing: bit-identical')
mv = [v for v in range(NV0) if not np.array_equal(A['VR'][v], B['VR'][v])]; put('originalVertices', mv == REP['movedVertices'], unchanged=NV0 - len(mv), moved=mv, note='a moved vertex is used only inside the domain')
# perimeter: every perimeter edge of the domain is used once by a new triangle, in the same direction as before
de = {}
for f in DOM:
    for q in range(3): de[(int(B['T'][f, q]), int(B['T'][f, (q + 1) % 3]))] = f
outE = {(int(B['T'][f, q]), int(B['T'][f, (q + 1) % 3])) for f in out for q in range(3)}; per = [e for e in de if (e[1], e[0]) in outE]
CH = sorted(DOM | set(range(NF0, len(A['T'])))); newE = {}
for f in CH:
    for q in range(3): e = (int(A['T'][f, q]), int(A['T'][f, (q + 1) % 3])); newE[e] = newE.get(e, 0) + 1
put('perimeter', all(newE.get(e, 0) == 1 for e in per), edges=len(per), note='same vertices, same direction, no vertex added on any perimeter edge')
eu = {}
for t in A['T']:
    for q in range(3): k = (int(t[q]), int(t[(q + 1) % 3])); eu[k] = eu.get(k, 0) + 1
put('closed', all(v == 1 for v in eu.values()) and all((b, a) in eu for a, b in eu), directedEdges=len(eu))
S = site(A['VR']); P = S[A['T']]; cr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); area = np.linalg.norm(cr, axis=1) / 2; FN = -cr / np.maximum(np.linalg.norm(cr, axis=1)[:, None], 1e-30)
r32 = A['VR'].astype(np.float32)[A['T']]; c2 = (np.cross(r32[:, 1] - r32[:, 0], r32[:, 2] - r32[:, 0]).astype(np.float64) ** 2).sum(1)
L = np.stack([np.linalg.norm(P[:, (j + 1) % 3] - P[:, j], axis=1) for j in range(3)], 1); alt = 2 * area / L.max(1)
put('degenerate', float(c2[CH].min()) > 1e-8, smallestCross2Cm4=float('%.3g' % c2[CH].min()), smallestAreaM2=float('%.3g' % area[CH].min()), slivers_altitudeUnder5cm=int((alt[CH] < 0.05).sum()))
cam = jl(os.path.join(EV, 'Rim621', 'comparison.json'))['cameras']['berth-wide']; w = np.array(cam['basis'][0])
put('facesTheBerthCamera', bool((FN[CH] @ w < 0).all()), changedTriangles=len(CH), note='every changed triangle looks at the berth camera (height field along its view direction)')
put('crossings', BL['crossings']['count'] == 0, **{k: v for k, v in BL['crossings'].items()})
put('onlyTakesRockAway', BL['insideTheBaseSolid']['outsideCount'] == 0, **BL['insideTheBaseSolid'])
vol = lambda P_: float(np.einsum('ij,ij->i', P_[:, 0], np.cross(P_[:, 1], P_[:, 2])).sum() / 6); PB = site(B['VR'])[B['T']]
put('volume', None, baseM3=round(-vol(PB), 1), candidateM3=round(-vol(P), 1), takenAwayM3=round(vol(P) - vol(PB), 1))
# slots and UV rule on the changed triangles
du = 0.0
for f in CH:
    ax = int(np.argmax(np.abs(FN[f]))); a, b = [(1, 2), (0, 2), (0, 1)][ax]; uv = P[f][:, [a, b]] / (1260.0 if A['MAT'][f] == 0 else 16.0)
    if A['MAT'][f] == 1: uv = uv - np.floor(uv.min(0))
    du = max(du, float(np.abs(uv - A['UV'][f]).max()))
put('uv0Rule', du < 1e-8, largestDifference=float('%.3g' % du))
put('slots', set(A['MAT'].tolist()) == {0, 1}, wholeMesh={'0': int((A['MAT'] == 0).sum()), '1': int((A['MAT'] == 1).sum())}, changed=REP['bySlot'])
CN = np.asarray(A['N'])[..., [1, 0, 2]]; dev = np.degrees(np.arccos(np.clip(np.einsum('tcj,tj->tc', CN[CH], FN[CH]), -1, 1))); put('cornerNormals', float(dev.max()) < 60, largestAngleToFaceDeg=round(float(dev.max()), 1))
# coplanar overlaps of changed triangles with any triangle
def clip_area(Pa, Pb):
    poly = [tuple(p) for p in Pa]
    for i in range(3):
        a, b = Pb[i], Pb[(i + 1) % 3]; s = (Pb[(i + 2) % 3][0] - a[0]) * (b[1] - a[1]) - (Pb[(i + 2) % 3][1] - a[1]) * (b[0] - a[0]); o = []
        for k in range(len(poly)):
            p, q = poly[k], poly[(k + 1) % len(poly)]; dp = ((p[0] - a[0]) * (b[1] - a[1]) - (p[1] - a[1]) * (b[0] - a[0])) * np.sign(s); dq = ((q[0] - a[0]) * (b[1] - a[1]) - (q[1] - a[1]) * (b[0] - a[0])) * np.sign(s)
            if dp >= 0: o.append(p)
            if (dp >= 0) != (dq >= 0): t = dp / (dp - dq); o.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
        poly = o
        if len(poly) < 3: return 0.0
    return 0.5 * abs(sum(poly[k][0] * poly[(k + 1) % len(poly)][1] - poly[(k + 1) % len(poly)][0] * poly[k][1] for k in range(len(poly))))
lo, hi = P.min(1), P.max(1); cop = []
for f in CH:
    n = FN[f]; m = (np.abs(FN @ n) > 1 - 1e-9) & (np.abs((P[:, 0] - P[f, 0]) @ n) < 1e-4) & (lo <= hi[f] + 1e-6).all(1) & (hi >= lo[f] - 1e-6).all(1); m[f] = False
    if not m.any(): continue
    u = np.cross(n, [1, 0, 0] if abs(n[0]) < 0.9 else [0, 1, 0]); u /= np.linalg.norm(u); v = np.cross(n, u); to2 = lambda X: np.stack([X @ u, X @ v], -1)
    for g_ in np.where(m)[0]:
        a_ = clip_area(to2(P[f]), to2(P[g_]))
        if a_ > 1e-6: cop.append([int(f), int(g_), round(a_, 6)])
put('coplanarOverlap', not cop, pairsAbove1mm2=cop[:6])
# the haulage gallery and the equipment
D = jl(os.path.join(EV, 'RockStation613', 'author-p0', 'drift-source.json')); CV = np.array(D[0]['cutterVertices']) / 100.0; chp = P[CH].reshape(-1, 3)
put('galleryClearance', float(chp[:, 0].max()) < CV[:, 0].min() - 10, changedRegionMaxXM=round(float(chp[:, 0].max()), 1), galleryCutterMinXM=round(float(CV[:, 0].min()), 1), note='the carve is more than 10 m west of the haulage gallery; its intersection stays 0 m3')
put('noNewCollision', None, note='visual mesh only; queries stay on the mother rock and the engineering query settings')
REPC = {'task': 'MAIN624', 'fbx': {'path': REP['candidate']['fbx'], 'sha256': sha(FBX)}, 'base': {'path': REP['base']['path'], 'sha256': sha(BASE)}, 'allPassed': bool(ok), 'checks': C, 'notChecked': ['Unreal import and readback', 'the game lights, materials and exposure', 'ship sweeps (rock was only taken away)']}
json.dump(REPC, open(os.path.join(WD, 'data', 'check-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print('G2_CHECK', 'ALL PASS' if ok else 'FAILED', sha(FBX)[:12])
