# ART-SHIP-C03 candidate-p27-side-liner (Claude, MAIN527): one new independent mesh SM_C03_StarboardLiner - the inner face of the starboard hull
# wall in the pocket between the accepted P24 shelf top (Z 130.6-134) and the window sill (P22 windshield_reveal underside, Z ~150-160), from the
# P24 wall plane X 933.5 to the MAIN527 bound X 965, where the culled hull skin (the hangar in the game) is seen from the approach / stairs views.
# Per station (the P24 shelf rows 933.5 / 950.3, every hull and reveal ring X in between, and the bound 965) the real P18r1 hull section on the
# starboard wall (Y > 262, Z 120-166) is offset MARGIN cm inboard (perpendicular, in the section, segment by segment; consecutive offset lines meet at
# the knees); it starts on the shelf top (+0.05) and ends under the sill (-0.05). Rows with different knee counts are joined by zipper strips.
# Triangles are sampled against the hull (both quad diagonals), the shelf and the sill at their own X; exact crossings are checked in p27_exact.py.
# FBX from the installed P24 closure FBX (same slot mat_0028, model transform, UV layers), names SM_C03_CockpitClosure -> SM_C03_StarboardLiner.
# Usage: python p27_build.py <work> <attempt>
import sys, os, json, math, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
WORK, ATTEMPT = sys.argv[1], int(sys.argv[2]); SHIP = os.path.dirname(HERE); GAME = os.path.abspath(os.path.join(SHIP, '..', '..', '..', '..'))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
CON = os.path.join(GAME, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-SHIP-C03-side-liner-main527.json'); CON_SHA = 'd418f6d8cbc2746ce9d77c34b619f5df5ac461c0ec712dfb23732a9dd32f4b9c'
assert sha(CON) == CON_SHA, 'MAIN527 P27 contract changed: read it again'
CT = jl(CON)
for s in CT['sources'][:7]: assert sha(s['path']) == s['sha256'], s['path']
src = {os.path.basename(s['path']): s['path'] for s in CT['sources']}
B = CT['main']['boundsCm']; XA, XB = 933.5, float(B['x'][1]); MARGIN = 0.8; EPSZ = 0.05
SW = (780, 1991, 8); DENS = 0.012                                                                                          # the P24 closure swatch (P22 private atlas)
FR = json.load(open(os.path.join(SHIP, 'candidate-p17-cockpit-detail', 'reports', 'fbx-report.json'), encoding='utf-8'))['pieces']; IP = {}
for p, r in FR.items():
    for f in range(r['new']['faceStart'], r['new']['faceStart'] + r['new']['faceCount']): IP[f] = p
def load(path):
    doc = K.read(path); g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry')
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3) * [1, -1, 1]; PVI = K.value(g.one('PolygonVertexIndex').props[0]); c = np.where(PVI < 0, -PVI - 1, PVI); e = np.where(PVI < 0)[0]; s = np.r_[0, e[:-1] + 1]
    return V, [c[a:b + 1] for a, b in zip(s, e)]
def tri_edges(V, polys, keep, both=True):
    E0, E1, PID, n = [], [], [], 0
    for f, c in enumerate(polys):
        if not keep(f, V[c]): continue
        P = V[c]; fans = [[(0, k, k + 1) for k in range(1, len(c) - 1)]] + ([[(1, (1 + k) % len(c), (2 + k) % len(c)) for k in range(1, len(c) - 1)]] if both and len(c) > 3 else [])
        for fan in fans:
            for t in fan:
                Q = P[list(t)]
                for k in range(3): E0.append(Q[k]); E1.append(Q[(k + 1) % 3]); PID.append(n)
                n += 1
    return np.array(E0), np.array(E1), np.array(PID)
near = lambda f, P: P[:, 0].max() >= XA - 3 and P[:, 0].min() <= XB + 3 and P[:, 1].max() > 200
HV, HP = load(src['SM_C03_Hull.fbx']); IV, IPOLY = load(src['SM_C03_Interior.fbx']); CV, CP = load(src['SM_C03_CockpitClosure.fbx'])
HULL = tri_edges(HV, HP, near); SILL = tri_edges(IV, IPOLY, lambda f, P: near(f, P) and IP.get(f, '') in ('windshield_reveal', 'inner_liner')); SHELF = tri_edges(CV, CP, near, both=False)
RINGS = sorted({float(round(x, 4)) for V, polys, keep in ((HV, HP, near), (IV, IPOLY, lambda f, P: near(f, P) and IP.get(f, '') in ('windshield_reveal', 'inner_liner')), (CV, CP, near))
                for f, c in enumerate(polys) if keep(f, V[c]) for x in V[c][:, 0] if XA < x < XB})
def slice_(E, x):
    E0, E1, PID = E; d0, d1 = E0[:, 0] - x, E1[:, 0] - x; m = ((d0 <= 0) & (d1 > 0)) | ((d1 <= 0) & (d0 > 0)); t = d0[m] / (d0[m] - d1[m]); Q = (E0[m] + t[:, None] * (E1[m] - E0[m]))[:, 1:]; pid = PID[m]
    o = np.argsort(pid, kind='stable'); Q, pid = Q[o], pid[o]; segs, i = [], 0
    while i < len(pid):
        j = i
        while j < len(pid) and pid[j] == pid[i]: j += 1
        for k in range(i, j - 1, 2): segs.append((Q[k], Q[k + 1]))
        i = j
    return np.array(segs) if segs else np.zeros((0, 2, 2))
def y_at(S, z, ylo, yhi):
    """Y of the segments of S crossing height z inside [ylo, yhi]"""
    out = []
    for a, b in S:
        if (a[1] - z) * (b[1] - z) <= 0 and abs(b[1] - a[1]) > 1e-9:
            y = a[0] + (z - a[1]) / (b[1] - a[1]) * (b[0] - a[0])
            if ylo <= y <= yhi: out.append(y)
    return out
def z_at(S, y, zlo, zhi):
    out = []
    for a, b in S:
        if (a[0] - y) * (b[0] - y) <= 0 and abs(b[0] - a[0]) > 1e-9:
            z = a[1] + (y - a[0]) / (b[0] - a[0]) * (b[1] - a[1])
            if zlo <= z <= zhi: out.append(z)
    return out
def wall_inner(x, z):
    """innermost (smallest Y) hull wall crossing at height z on the starboard wall"""
    ys = y_at(slice_(HULL, x), z, 262, 290); return min(ys) if ys else None
def profile(x):
    """offset hull wall polyline at x, clipped to [shelf top + EPSZ, sill underside - EPSZ]"""
    H = slice_(HULL, x); zs = np.arange(118.0, 168.01, 0.25); pts = []
    for z in zs:
        y = wall_inner(x, z)
        if y is not None: pts.append((y, z))
    pts = np.array(pts)
    # knees = hull section vertices on the wall (where the wall's Y(z) slope changes)
    knees = sorted({round(float(q[1]), 4) for a, b in H for q in (a, b) if 262 <= q[0] <= 290 and 118 <= q[1] <= 168})
    def off(z):                                                                              # offset point at height z: wall point moved MARGIN along the in-section normal
        y = wall_inner(x, z)
        if y is None: return None
        y1, y2 = wall_inner(x, z - 0.2), wall_inner(x, z + 0.2); z1, z2 = z - 0.2, z + 0.2
        if y1 is None: y1, z1 = y, z
        if y2 is None: y2, z2 = y, z
        t = np.array([y2 - y1, z2 - z1]); t /= np.linalg.norm(t); n = np.array([-t[1], t[0]])
        if n[0] > 0: n = -n                                                                  # inboard = -Y
        return np.array([y, z]) + MARGIN * n
    S_ = slice_(SHELF, x); R_ = slice_(SILL, x)
    yb = wall_inner(x, 131.0) - MARGIN; zb = max(z_at(S_, yb, 120, 140)) + EPSZ                # sits on the P24 shelf top
    def top():                                                                               # walk the offset wall up until it meets the sill underside
        z, last = zb + 1, None
        while z < 168:
            p = off(z)
            if p is None: break                                                              # the hull wall ends where the sill / glass begins
            zs_ = z_at(R_, p[0], 140, 170)
            if zs_ and p[1] >= min(zs_) - EPSZ: return p[0], min(zs_) - EPSZ
            last = p; z += 0.05
        zs_ = z_at(R_, last[0], 140, 170)
        if not zs_: raise RuntimeError('no sill at x %g' % x)
        return last[0], min(zs_) - EPSZ
    yt, zt = top(); sill = zt + EPSZ
    if zt > B['z'][1]:                                                                       # the contract bound Z 162 (near X 933.5 the sill is at ~162.7): stop at the bound
        zt = float(B['z'][1]); zz = zt
        while True:
            p = off(zz)
            if p is not None and p[1] <= zt + 1e-3 and abs(p[1] - zt) < 0.02: break
            zz -= 0.005 if p is None or p[1] > zt else -0.005
        yt = p[0]
    mids = [off(k) for k in knees if zb + 0.5 < k < zt - 0.5]
    P = [np.array([yb, zb])] + mids + [np.array([yt, zt])]
    return [np.array([x, p[0], p[1]]) for p in P], {'shelfTop': round(zb - EPSZ, 3), 'sillUnderside': round(sill, 3), 'top': round(zt, 3), 'gapUnderSillCm': round(sill - zt, 3), 'knees': [round(float(m[1]), 3) for m in mids]}
STATIONS = sorted({XA, 950.3, XB} | {r for r in RINGS if XA + 0.5 < r < XB - 0.5})
ROWS, INFO = [], {}
for x in STATIONS: r, info = profile(x); ROWS.append(r); INFO['%g' % x] = info
VERT, idx = [], {}
def vid(p):
    k = tuple(round(float(c), 6) for c in p)
    if k not in idx: idx[k] = len(VERT); VERT.append(np.array(k))
    return idx[k]
TRI = []
for s in range(len(ROWS) - 1):
    ra, rb = [vid(p) for p in ROWS[s]], [vid(p) for p in ROWS[s + 1]]; i = j = 0; ua, ub = np.linspace(0, 1, len(ra)), np.linspace(0, 1, len(rb))
    while i < len(ra) - 1 or j < len(rb) - 1:
        if j == len(rb) - 1 or (i < len(ra) - 1 and ua[i + 1] <= ub[j + 1]): TRI.append((ra[i], ra[i + 1], rb[j])); i += 1
        else: TRI.append((ra[i], rb[j + 1], rb[j])); j += 1
V = np.array(VERT); T = []
for t in TRI:
    P = V[list(t)]; n = np.cross(P[1] - P[0], P[2] - P[0]); T.append(t if n[1] < 0 else t[::-1])                       # face inboard (-Y)
T = np.array(T); assert len(T) <= CT['main']['maxTriangles'], len(T)
lo, hi = V.min(0), V.max(0); assert lo[0] >= B['x'][0] and hi[0] <= B['x'][1] and lo[1] >= B['y'][0] and hi[1] <= B['y'][1] and lo[2] >= B['z'][0] and hi[2] <= B['z'][1], (lo, hi)
# sampled clearance against the hull wall (both diagonals) at each sample's own X; the exact check follows in p27_exact.py
viol = 0.0
for t in T:
    P = V[list(t)]
    for a in np.linspace(0, 1, 9):
        for b in np.linspace(0, 1 - a, max(2, int(9 * (1 - a)))):
            q = P[0] + a * (P[1] - P[0]) + b * (P[2] - P[0]); y = wall_inner(q[0], q[2])
            if y is not None: viol = max(viol, q[1] - (y - MARGIN * 0.5))
REP = {'attempt': ATTEMPT, 'contract': CON_SHA, 'stations': STATIONS, 'marginCm': MARGIN, 'rowInfo': INFO, 'triangles': int(len(T)), 'vertices': int(len(V)), 'sampledWallViolationCm': round(viol, 4),
       'xRange': np.round([lo[0], hi[0]], 3).tolist(), 'yRange': np.round([lo[1], hi[1]], 3).tolist(), 'zRange': np.round([lo[2], hi[2]], 3).tolist(), 'rows': [[np.round(p, 3).tolist() for p in r] for r in ROWS]}
os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); np.save(os.path.join(WORK, 'data', 'tris.npy'), V[T])
TPL = src['SM_C03_CockpitClosure.fbx']; doc = K.read(TPL); assert K.write_bytes(doc) == doc['bytes']
faces = []
for t in T:
    P = V[list(t)]; n = np.cross(P[1] - P[0], P[2] - P[0]); n /= np.linalg.norm(n); Pr = (P * [1, -1, 1])[::-1]; nr = n * [1, -1, 1]
    a = np.cross(Pr[0], Pr[1]) + np.cross(Pr[1], Pr[2]) + np.cross(Pr[2], Pr[0]); assert a @ nr > 0
    du = (P[:, 0] - 950.0) * DENS; dv = (P[:, 2] - 145.0) * DENS; assert abs(du).max() + 1 <= SW[2] and abs(dv).max() + 1 <= SW[2]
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
        if pr[:1] == b'S' and b'SM_C03_CockpitClosure' in pr: nd.props[i] = K.string(K.value(pr).replace(b'SM_C03_CockpitClosure', b'SM_C03_StarboardLiner')); renamed += 1
out = K.write_bytes(new); os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True); dst = os.path.join(WORK, 'fbx', 'SM_C03_StarboardLiner.fbx'); open(dst, 'wb').write(out)
A = K.read(dst); pa, pb = dict(K.walk(doc['top'])), dict(K.walk(A['top'])); assert list(pa) == list(pb)
geo = ('Vertices', 'PolygonVertexIndex', 'Edges', 'Normals', 'NormalsIndex', 'UV', 'UVIndex'); diff = [p for p in pa if pa[p].props != pb[p].props]; other = [p for p in diff if p.rsplit('/', 1)[1].split('[')[0] not in geo]
REP['fbx'] = {'sha256': hashlib.sha256(out).hexdigest(), 'template': 'installed P24 SM_C03_CockpitClosure.fbx (656cfe26): slot mat_0028, model transform Lcl Rotation (0, 0, 180), UVMap + UV1; geometry arrays replaced, names -> SM_C03_StarboardLiner',
              'renamedStrings': renamed, 'nonGeometryRecordsChanged': other, 'uv0': 'every corner inside the P24 swatch (row %d, col %d, radius %d px of 2048)' % SW, 'uv1': 'per-face planar / 100 (as P23 / P24 / P26)'}
json.dump(REP, open(os.path.join(WORK, 'data', 'p27-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('P27_BUILD', ATTEMPT, json.dumps({k: REP[k] for k in ('triangles', 'vertices', 'stations', 'xRange', 'yRange', 'zRange', 'sampledWallViolationCm')}), 'renamed', renamed, 'other', other)
for k, v in INFO.items(): print(' ', k, v)
