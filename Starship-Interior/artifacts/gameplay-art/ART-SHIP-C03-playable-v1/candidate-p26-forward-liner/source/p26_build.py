# ART-SHIP-C03 candidate-p26-forward-liner (Claude, MAIN526): one new independent mesh SM_C03_ForwardLiner - the inner skin of the opaque nose
# forward of the accepted P24 shelf front (X 984), so the cavity seen through the slit between the P24 shelf front and the P22 front liner strip /
# windshield reveal shows a continuous inner wall instead of the culled hull skin (the hangar in the game).
#   * skin: at the hull rings X 984 / 994 / 1000 / 1025 / 1040 / 1050 and the bound X 1065, the real P18r1 hull section (every opaque hull polygon,
#     the windshield frame bar at X 986-994 included) is traced from the axis (Y 0, Z 90) along 13 fixed directions in a Y-scaled frame (Y / 2.6), from
#     the starboard side at Z 90 over the top to the port side at Z 90; each point sits MARGIN cm (perpendicular, in the section) inside the shell;
#   * end: the real hull section at X 1065 (the MAIN526 bound; the nose runs on to X 1200) closed by a fan from the axis point (1065, 0, 90).
# Every triangle is sampled (barycentric grid) against the hull section at its own X (0.25 cm slices); a vertex whose triangles reach closer than
# MARGIN to the shell is pulled in along its direction until none does. Exact crossings are checked separately (p26_exact.py).
# FBX from the installed P24 closure FBX (same slot mat_0028, model transform, UV layers), names SM_C03_CockpitClosure -> SM_C03_ForwardLiner.
# Usage: python p26_build.py <work> <attempt>
import sys, os, json, math, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
WORK, ATTEMPT = sys.argv[1], int(sys.argv[2]); SHIP = os.path.dirname(HERE); GAME = os.path.abspath(os.path.join(SHIP, '..', '..', '..', '..'))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
CON = os.path.join(GAME, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-SHIP-C03-forward-liner-main526.json'); CON_SHA = '3049334a09b9d941c6f3b2c0cf842df8757e093ce1d5d575a9a3b9c734585986'
assert sha(CON) == CON_SHA, 'MAIN526 contract changed: read it again'
CT = jl(CON)
for s in CT['sources'][:7]: assert sha(s['path']) == s['sha256'], s['path']
B = CT['main']['boundsCm']; X0, X1 = 984.0, float(B['x'][1]); ZC = float(B['z'][0]); KY = 2.6
STATIONS = [984.0, 994.0, 1000.0, 1025.0, 1040.0, 1050.0, X1]; NP = 13; MARGIN = 0.8 if ATTEMPT == 1 else 0.8
TH = np.linspace(0, math.pi, NP); U = np.stack([KY * np.cos(TH), np.sin(TH)], 1); U /= np.linalg.norm(U, axis=1, keepdims=True)      # (y, z-90) unit directions
SW = (780, 1991, 8); DENS = 0.012                                                                                                   # the P24 closure swatch (P22 private atlas)
def load(path):
    doc = K.read(path); g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry')
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3) * [1, -1, 1]; PVI = K.value(g.one('PolygonVertexIndex').props[0]); c = np.where(PVI < 0, -PVI - 1, PVI); e = np.where(PVI < 0)[0]; s = np.r_[0, e[:-1] + 1]
    return V, [c[a:b + 1] for a, b in zip(s, e)]
HV, HP = load(CT['sources'][4]['path'])                                                    # P18r1 SM_C03_Hull (the opaque shell)
E0, E1, PID = [], [], []; nt = 0; RINGS = set()
for f, c in enumerate(HP):                                                                 # every hull polygon as triangles of BOTH diagonals (non-planar quads:
    P = HV[c]                                                                              # the importer may pick either), sliced per triangle
    if P[:, 0].max() < X0 - 2 or P[:, 0].min() > X1 + 2: continue
    RINGS.update(float(round(x, 4)) for x in P[:, 0] if X0 < x < X1)
    fans = [[(0, k, k + 1) for k in range(1, len(c) - 1)]] + ([[(1, (1 + k) % len(c), (2 + k) % len(c)) for k in range(1, len(c) - 1)]] if len(c) > 3 else [])
    for fan in fans:
        for tri in fan:
            Q = P[list(tri)]
            for k in range(3): E0.append(Q[k]); E1.append(Q[(k + 1) % 3]); PID.append(nt)
            nt += 1
E0, E1, PID = np.array(E0), np.array(E1), np.array(PID); RINGS = sorted(RINGS)
SL = {}
def section(x):
    key = round(x * 20) / 20
    if key in SL: return SL[key]
    d0, d1 = E0[:, 0] - key, E1[:, 0] - key; m = ((d0 <= 0) & (d1 > 0)) | ((d1 <= 0) & (d0 > 0)); t = d0[m] / (d0[m] - d1[m]); Q = (E0[m] + t[:, None] * (E1[m] - E0[m]))[:, 1:]; pid = PID[m]
    o = np.argsort(pid, kind='stable'); Q, pid = Q[o], pid[o]; segs = []
    i = 0
    while i < len(pid):
        j = i
        while j < len(pid) and pid[j] == pid[i]: j += 1
        for k in range(i, j - 1, 2): segs.append((Q[k], Q[k + 1]))
        i = j
    S = np.array(segs); SL[key] = S; return S
def env(x, u):
    """distance from the axis (0, ZC) along unit u to the shell, MARGIN inside (perpendicular in the section)"""
    S = section(x); a = S[:, 0] - [0.0, ZC]; e = S[:, 1] - S[:, 0]; den = u[0] * e[:, 1] - u[1] * e[:, 0]; ok = np.abs(den) > 1e-12
    t = np.where(ok, (a[:, 0] * e[:, 1] - a[:, 1] * e[:, 0]) / np.where(ok, den, 1), -1); s = np.where(ok, (a[:, 0] * u[1] - a[:, 1] * u[0]) / np.where(ok, den, 1), -1)
    v = ok & (s >= -1e-9) & (s <= 1 + 1e-9) & (t > 1e-6)
    if not v.any(): return None
    i = np.nonzero(v)[0][np.argmin(t[v])]; n = np.array([e[i, 1], -e[i, 0]]) / np.linalg.norm(e[i]); c = abs(n @ u)
    return float(t[i]) - MARGIN / max(c, 0.3)
R = np.array([[env(x, u) for u in U] for x in STATIONS]); assert np.isfinite(R.astype(float)).all()
R[0] = np.minimum(R[0], [env(986.1, u) for u in U])                                      # the first band runs under the windshield frame bar (X 986-994)
def build(R):
    V = [np.array([x, R[s, i] * U[i, 0], ZC + R[s, i] * U[i, 1]]) for s, x in enumerate(STATIONS) for i in range(NP)]; cid = len(V); V.append(np.array([X1, 0.0, ZC]))
    T, part = [], []
    vid = lambda s, i: s * NP + i
    for s in range(len(STATIONS) - 1):
        for i in range(NP - 1):
            a, b, c, d = vid(s, i), vid(s, i + 1), vid(s + 1, i + 1), vid(s + 1, i)
            if np.linalg.norm(V[a] - V[c]) <= np.linalg.norm(V[b] - V[d]): T += [(a, b, c), (a, c, d)]
            else: T += [(a, b, d), (b, c, d)]
            part += ['skin%d' % s] * 2
    s = len(STATIONS) - 1
    for i in range(NP - 1): T.append((cid, vid(s, i), vid(s, i + 1))); part.append('end')
    return np.array(V), np.array(T), part
BAR = np.array([(a, b) for a in range(7) for b in range(7 - a)], float) / 6.0
it = 0; pulls = np.zeros_like(R, dtype=float)
while True:
    V, T, part = build(R); viol = np.zeros(len(V))
    for t in T:
        P = V[list(t)]; Q = [P[0] + a * (P[1] - P[0]) + b * (P[2] - P[0]) for a, b in BAR]
        for xr in RINGS:                                                                   # plus points where the triangle crosses every hull ring plane, both sides
            if not (P[:, 0].min() < xr < P[:, 0].max()): continue
            d = P[:, 0] - xr; cut = [P[k] + d[k] / (d[k] - d[(k + 1) % 3]) * (P[(k + 1) % 3] - P[k]) for k in range(3) if (d[k] < 0) != (d[(k + 1) % 3] < 0)]
            for w in np.linspace(0, 1, 13):
                q0 = cut[0] + w * (cut[1] - cut[0]); Q += [q0 + [-0.05, 0, 0], q0, q0 + [0.05, 0, 0]]
        for q in Q:
            ry, rz = q[1], q[2] - ZC; r = math.hypot(ry, rz)
            if r < 1e-6: continue
            u = np.array([ry, rz]) / r; e = env(q[0], u)
            if e is not None and r - e > 1e-4: viol[list(t)] = np.maximum(viol[list(t)], r - e)
    viol[-1] = 0.0
    if viol.max() <= 1e-4 or it >= 40: break
    for k in np.nonzero(viol > 1e-4)[0]:
        s, i = divmod(int(k), NP); R[s, i] -= viol[k] + 0.05; pulls[s, i] += viol[k] + 0.05
    it += 1
assert viol.max() <= 1e-4, ('still closer than the margin', float(viol.max()))
assert len(T) <= CT['main']['maxTriangles'], len(T)
lo, hi = V.min(0), V.max(0); assert lo[0] >= B['x'][0] - 1e-6 and hi[0] <= B['x'][1] + 1e-6 and lo[2] >= B['z'][0] - 1e-6 and hi[2] <= B['z'][1] + 1e-6 and np.abs(V[:, 1]).max() <= B['y'][1]
def facing(t, p):
    P = V[list(t)]; n = np.cross(P[1] - P[0], P[2] - P[0])
    w = np.array([-1.0, 0, 0]) if p == 'end' else -(P.mean(0) - np.array([P.mean(0)[0], 0.0, ZC]))   # toward the axis (into the cavity); the end faces aft
    return t if n @ w > 0 else t[::-1]
T = np.array([facing(t, p) for t, p in zip(T, part)])
REP = {'attempt': ATTEMPT, 'contract': CON_SHA, 'stations': STATIONS, 'directions': NP, 'yScale': KY, 'axis': [0.0, ZC], 'marginCm': MARGIN, 'pullIterations': it, 'pulledVerticesCm': {('%g/%d' % (STATIONS[s], i)): round(float(pulls[s, i]), 3) for s in range(len(STATIONS)) for i in range(NP) if pulls[s, i] > 0},
       'triangles': int(len(T)), 'vertices': int(len(V)), 'byPart': {p: part.count(p) for p in dict.fromkeys(part)}, 'xRange': np.round([lo[0], hi[0]], 3).tolist(), 'yRange': np.round([lo[1], hi[1]], 3).tolist(), 'zRange': np.round([lo[2], hi[2]], 3).tolist(),
       'profiles': {('%g' % x): np.round(np.c_[R[s] * U[:, 0], ZC + R[s] * U[:, 1]], 2).tolist() for s, x in enumerate(STATIONS)}}
os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); np.save(os.path.join(WORK, 'data', 'tris.npy'), V[T])
# ------------------------------------------------------------------ FBX from the installed P24 closure FBX
TPL = CT['sources'][0]['path']; doc = K.read(TPL); assert K.write_bytes(doc) == doc['bytes']
faces = []
for t in T:
    P = V[list(t)]; n = np.cross(P[1] - P[0], P[2] - P[0]); n /= np.linalg.norm(n); Pr = (P * [1, -1, 1])[::-1]; nr = n * [1, -1, 1]
    a = np.cross(Pr[0], Pr[1]) + np.cross(Pr[1], Pr[2]) + np.cross(Pr[2], Pr[0]); assert a @ nr > 0
    ax = int(np.argmax(np.abs(n))); du = P[:, 1] * DENS; dv = (P[:, 2] - 150.0) * DENS if ax != 2 else (P[:, 0] - 1020.0) * DENS
    assert abs(du).max() + 1 <= SW[2] and abs(dv).max() + 1 <= SW[2]
    uv0 = np.c_[(SW[1] + 0.5 + du) / 2048, 1 - (SW[0] + 0.5 + dv) / 2048][::-1]; axr = int(np.argmax(np.abs(nr))); kr = [i for i in range(3) if i != axr]; uv1 = Pr[:, kr] / 100.0
    faces.append((Pr, np.tile(nr, (3, 1)), uv0, uv1))
def uniq(rows):
    tab, ix = {}, []
    for r in rows: k = tuple(float(x) for x in r); ix.append(tab.setdefault(k, len(tab)))
    return np.array(list(tab.keys()), float), np.array(ix, np.int32)
Vt, vi = uniq(np.concatenate([f[0] for f in faces])); pvi = vi.copy(); ends = np.cumsum([3] * len(faces)) - 1; pvi[ends] = -pvi[ends] - 1
seen, edges = set(), []
for f in range(len(faces)):
    for i in range(3):
        a, b = int(vi[3 * f + i]), int(vi[3 * f + (i + 1) % 3]); k = (min(a, b), max(a, b))
        if k not in seen: seen.add(k); edges.append(3 * f + i)
Nt, ni = uniq(np.concatenate([f[1] for f in faces])); U0, u0i = uniq(np.concatenate([f[2] for f in faces])); U1, u1i = uniq(np.concatenate([f[3] for f in faces]))
new = {'version': doc['version'], 'top': [K.clone(n) for n in doc['top']], 'footId': doc['footId']}; g = [n for n in new['top'] if n.name == 'Objects'][0].one('Geometry')
put = lambda node, t, a: node.props.__setitem__(0, K.array(t, np.asarray(a).reshape(-1)))
put(g.one('Vertices'), 'd', Vt); put(g.one('PolygonVertexIndex'), 'i', pvi); put(g.one('Edges'), 'i', np.array(edges, np.int32)); ln = g.one('LayerElementNormal'); put(ln.one('Normals'), 'd', Nt); put(ln.one('NormalsIndex'), 'i', ni)
for nm_, (UU, II) in ((b'UVMap', (U0, u0i)), (b'UV1', (U1, u1i))):
    L = [k for k in g.kids if k.name == 'LayerElementUV' and K.value(k.one('Name').props[0]) == nm_][0]; put(L.one('UV'), 'd', UU); put(L.one('UVIndex'), 'i', II)
renamed = 0
for p, nd in K.walk(new['top']):
    for i, pr in enumerate(nd.props):
        if pr[:1] == b'S' and b'SM_C03_CockpitClosure' in pr: nd.props[i] = K.string(K.value(pr).replace(b'SM_C03_CockpitClosure', b'SM_C03_ForwardLiner')); renamed += 1
out = K.write_bytes(new); os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True); dst = os.path.join(WORK, 'fbx', 'SM_C03_ForwardLiner.fbx'); open(dst, 'wb').write(out)
A = K.read(dst); pa, pb = dict(K.walk(doc['top'])), dict(K.walk(A['top'])); assert list(pa) == list(pb)
geo = ('Vertices', 'PolygonVertexIndex', 'Edges', 'Normals', 'NormalsIndex', 'UV', 'UVIndex'); diff = [p for p in pa if pa[p].props != pb[p].props]
other = [p for p in diff if p.rsplit('/', 1)[1].split('[')[0] not in geo]
REP['fbx'] = {'sha256': hashlib.sha256(out).hexdigest(), 'template': 'installed P24 SM_C03_CockpitClosure.fbx (656cfe26): slot mat_0028, model transform Lcl Rotation (0, 0, 180), UVMap + UV1; geometry arrays replaced, names -> SM_C03_ForwardLiner',
              'renamedStrings': renamed, 'nonGeometryRecordsChanged': other, 'uv0': 'every corner inside the P24 swatch (row %d, col %d, radius %d px of 2048)' % SW, 'uv1': 'per-face planar / 100 (as P23 / P24)'}
json.dump(REP, open(os.path.join(WORK, 'data', 'p26-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('P26_BUILD', ATTEMPT, json.dumps({k: REP[k] for k in ('triangles', 'vertices', 'byPart', 'xRange', 'yRange', 'zRange', 'pullIterations')}), 'renamed', renamed, 'other', other)
print('pulled', REP['pulledVerticesCm'])
