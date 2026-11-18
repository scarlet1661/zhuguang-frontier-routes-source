# MAIN631 checks of the crusher display mesh against the source (numpy). Usage: python c1_check.py <work dir>
import os, sys, json, math, hashlib
import numpy as np
sys.dont_write_bytecode = True
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
sys.path.insert(0, os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'source-material-rebuild-p0')); import k6_fbxio as K
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); ar = lambda nd: K.value(nd.props[0])
WD = sys.argv[1]; REP = jl(os.path.join(WD, 'data', 'build-report.json')); FBX = os.path.join(WD, REP['candidate']['fbx']); SRC = os.path.join(GAME, *REP['source']['path'].split('/')); C = {}; ok = True
def put(name, passed, **kw):
    global ok
    passed = None if passed is None else bool(passed); C[name] = {'pass': passed, **kw}; ok = ok and (passed is None or passed); print('  %-22s %s %s' % (name, {True: 'PASS', False: 'FAIL', None: 'MEASURED'}[passed], json.dumps(kw, ensure_ascii=False)[:230]))
def load(path):
    d = K.read(path); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; P = ar(g.one('PolygonVertexIndex')).copy(); P[2::3] = -P[2::3] - 1; ln = g.one('LayerElementNormal'); lu = g.one('LayerElementUV')
    return {'doc': d, 'VR': ar(g.one('Vertices')).reshape(-1, 3), 'T': P.reshape(-1, 3), 'N': ar(ln.one('Normals')).reshape(-1, 3)[ar(ln.one('NormalsIndex')).reshape(-1, 3)], 'UV': ar(lu.one('UV')).reshape(-1, 2)[ar(lu.one('UVIndex')).reshape(-1, 3)],
            'TAN': ar(g.one('LayerElementTangent').one('Tangents')).reshape(-1, 3, 3), 'MAT': np.asarray(ar(g.one('LayerElementMaterial').one('Materials'))), 'SMO': np.asarray(ar(g.one('LayerElementSmoothing').one('Smoothing')))}
A = load(FBX); B = load(SRC); site = lambda r: np.c_[r[:, 1] / 100.0, r[:, 0] / 100.0 + 117.0, r[:, 2] / 100.0 - 2.05]
diff = []
def cmp(a, b, path):
    p = path + '/' + a.name
    if a.name != b.name or len(a.kids) != len(b.kids): diff.append(p + ' (structure)'); return
    if list(a.props) != list(b.props): diff.append(p)
    for x, y in zip(a.kids, b.kids): cmp(x, y, p)
for x, y in zip(A['doc']['top'], B['doc']['top']): cmp(x, y, '')
leaf = sorted({d.split('/')[-1] for d in diff}); put('fileNodes', set(leaf) <= {'Vertices', 'PolygonVertexIndex', 'Edges', 'Normals', 'NormalsIndex', 'UV', 'UVIndex', 'Tangents', 'Binormals', 'Materials', 'Smoothing'} and not any('structure' in d for d in diff), differ=leaf, note='model, geometry and material nodes, pivot, axes and unit as the source')
NF0, NV0 = len(B['T']), len(B['VR']); CH = set(REP['changedTriangles']['reusedOrdinals']) | set(range(NF0, len(A['T']))); keep = np.array([f for f in range(NF0) if f not in CH])
same = lambda k: bool(np.array_equal(A[k][keep], B[k][keep]))
put('untouchedTriangles', all(same(k) for k in ('T', 'N', 'UV', 'TAN', 'MAT', 'SMO')), count=int(len(keep)), layers='corners, normals, UV0, tangents, slot, smoothing bit-identical')
uv_ = np.unique(B['T'][keep]); put('untouchedVertices', bool(np.array_equal(A['VR'][uv_], B['VR'][uv_])) and not (set(REP['movedVertices']) & set(uv_.tolist())), used=int(len(uv_)), moved=len(REP['movedVertices']), note='moved vertices are only the old bottom rings, used by no untouched triangle')
S = site(A['VR']); P = S[A['T']]; cr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); area = np.linalg.norm(cr, axis=1) / 2
# closed shells and orientation (component by component, right-hand signed volume sign as the source's barrel)
par = list(range(len(S)))
def fd(x):
    while par[x] != x: par[x] = par[par[x]]; x = par[x]
    return x
for t in A['T']:
    for q in range(3): par[fd(int(t[q]))] = fd(int(t[(q + 1) % 3]))
comps = {}
for f, t in enumerate(A['T']): comps.setdefault(fd(int(t[0])), []).append(f)
PB = site(B['VR'])[B['T']]; srcsign = np.sign(sum(np.einsum('ij,ij->i', PB[fs][:, 0], np.cross(PB[fs][:, 1], PB[fs][:, 2])).sum() for fs in [[f for f in range(NF0) if f in CH][:0] or list(range(NF0))]))
bad = []; shells = 0
for k, fs in comps.items():
    if not (set(fs) & CH): continue
    shells += 1; eu = {}
    for f in fs:
        for q in range(3): e = (int(A['T'][f, q]), int(A['T'][f, (q + 1) % 3])); eu[e] = eu.get(e, 0) + 1
    closed = all(v == 1 for v in eu.values()) and all((b, a) in eu for a, b in eu); vol = float(np.einsum('ij,ij->i', P[fs][:, 0], np.cross(P[fs][:, 1], P[fs][:, 2])).sum() / 6)
    if not closed or np.sign(vol) != srcsign: bad.append({'faces': len(fs), 'closed': closed, 'volumeM3': round(vol, 2)})
put('closedShells', not bad, changedShells=shells, problems=bad, note='each changed shell is closed and wound like the source (same sign of signed volume)')
r32 = A['VR'].astype(np.float32)[A['T']]; c2 = (np.cross(r32[:, 1] - r32[:, 0], r32[:, 2] - r32[:, 0]).astype(np.float64) ** 2).sum(1); chl = sorted(CH)
put('degenerate', float(c2[chl].min()) > 1e-8, smallestAreaM2=round(float(area[chl].min()), 4))
# envelope: every changed vertex inside the old barrel prism of its silo (radius 6.5 m, z 3 .. 27) or inside the base box it lands on
env = []
for f in chl:
    for v in A['T'][f]:
        p = S[v]; cx = -21.0 if p[0] < 0 else 21.0; r = math.hypot(p[0] - cx, p[1] - 112.0)
        if not (r <= 6.5 + 1e-6 and 2.99 <= p[2] <= 27.01): env.append([int(v), np.round(p, 2).tolist()])
put('insideTheOldEnvelope', not env, outside=env[:6], note='new and moved vertices inside the old 12-sided barrel (r 6.5 m, z 3 - 27 m)')
# supports: brace feet inside the base box (8 x 8 m, top 3.2 m), brace heads inside the cone / barrel
bf = []
for cx in (-21.0, 21.0):
    feet = [S[v] for f in chl for v in A['T'][f] if abs(S[v][2] - 3.0) < 0.6 and math.hypot(S[v][0] - cx, S[v][1] - 112.0) > 2.7 and abs(S[v][0] - cx) < 7]
    bf.append({'silo': cx, 'footVertices': len(feet), 'insideBaseBox': all(abs(p[0] - cx) <= 4.0 and abs(p[1] - 112.0) <= 4.0 and p[2] <= 3.2 for p in feet), 'lowestZ': round(min(p[2] for p in feet), 2), 'highestZ': round(max(p[2] for p in feet), 2)})
put('supportsLand', all(b['insideBaseBox'] for b in bf), feet=bf, note='brace feet and outlet bottom 0.2 m inside the base (top 3.2 m), as the old barrel bottom')
# UV of the kept upper sides: equals the source's linear interpolation at the cut
du = 0.0
for f in REP['silos'][0]['sideTriangles'] + REP['silos'][1]['sideTriangles']:
    for q in range(3):
        z = S[A['T'][f, q]][2]; zb = site(B['VR'])[B['T'][f, q]][2]; ub, vb = B['UV'][f, q]
        expect = (ub, vb) if abs(z - zb) < 1e-6 else (ub, 0.5 + (z - 3.0) * 0.46875 / 24.0)
        du = max(du, float(np.abs(np.array(expect) - A['UV'][f, q]).max()))
put('upperBarrelUV', du < 1e-6, largestDifference=float('%.3g' % du), note='the upper barrel keeps its texture placement exactly')
# coplanar overlaps of changed triangles with any triangle
FN = cr / np.maximum(np.linalg.norm(cr, axis=1)[:, None], 1e-30)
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
for f in chl:
    n = FN[f]; m = (np.abs(FN @ n) > 1 - 1e-9) & (np.abs((P[:, 0] - P[f, 0]) @ n) < 1e-4) & (lo <= hi[f] + 1e-6).all(1) & (hi >= lo[f] - 1e-6).all(1); m[f] = False
    if not m.any(): continue
    u = np.cross(n, [1, 0, 0] if abs(n[0]) < 0.9 else [0, 1, 0]); u /= np.linalg.norm(u); v = np.cross(n, u); to2 = lambda X: np.stack([X @ u, X @ v], -1)
    for g_ in np.where(m)[0]:
        a_ = clip_area(to2(P[f]), to2(P[g_]))
        if a_ > 1e-6: cop.append([int(f), int(g_), round(a_, 6)])
put('coplanarOverlap', not cop, pairsAbove1mm2=cop[:6])
bb0, bb1 = site(B['VR']).min(0), site(B['VR']).max(0); bbA0, bbA1 = S.min(0), S.max(0); put('bounds', bool(np.allclose(bb0, bbA0) and np.allclose(bb1, bbA1)), sourceSiteM=[bb0.round(2).tolist(), bb1.round(2).tolist()], candidateSiteM=[bbA0.round(2).tolist(), bbA1.round(2).tolist()])
REPC = {'task': 'MAIN631', 'fbx': {'path': REP['candidate']['fbx'], 'sha256': sha(FBX)}, 'source': REP['source'], 'allPassed': bool(ok), 'checks': C, 'notChecked': ['Unreal import and readback', 'the game lights and exposure']}
json.dump(REPC, open(os.path.join(WD, 'data', 'check-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print('C1_CHECK', 'ALL PASS' if ok else 'FAILED', sha(FBX)[:12])
