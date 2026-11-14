# ART-SHIP-C03 candidate-p24-cockpit-joints (Claude, MAIN519): the complete cockpit closure, replacing only SM_C03_CockpitClosure.
# One connected shell in three parts that share their edges (vertex for vertex):
#   * wall   - the P23 body plane X 933.5, now from Z 90 (deck underside level) up to the shelf back edge;
#   * plate  - the deck underside return at Z 90 from the flight-deck end face (X 930) to the wall foot, closing the 3.5 cm slot from below;
#   * shelf  - the forward / upper return from the wall top to the front liner strip / shell at X 984, under the glazing, in 3 bands (stations
#              X 933.5, 950.3, 967.2, 984) and the same columns as the wall; the outer columns follow the hull section 0.5 cm inside.
# Height of the shelf at station s, column k = min over the neighbouring stations and columns of: the lowest crossing (- 0.3 cm) of every ray of the
# four views (approach, seated, seated +/- 30 deg) whose first hit is glass / screen / support / console / seat / liner / reveal / frame / deck beyond
# that station plane; the lowest liner / reveal / glass / shell section point above Z 130 at that plane (- 0.5 cm); Z 205 at the wall plane and Z 215
# elsewhere. Taking the minimum over the neighbouring stations and columns makes every straight edge and every bilinear quad stay below the limits.
# Rays are only the clear-sightline guard; the outline itself follows the sections. Usage: python p24_build.py <work> <rays json> <attempt 1|2>
import sys, os, json, math, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
WORK, RAYS, ATTEMPT = sys.argv[1], sys.argv[2], int(sys.argv[3]); SHIP = os.path.dirname(HERE); GAME = os.path.abspath(os.path.join(SHIP, '..', '..', '..', '..'))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
CON = os.path.join(GAME, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-SHIP-C03-cockpit-joints-main519.json'); CON_SHA = '851847119aa3da011d631ec704096bf0f669d338183e0d9a38a549d4bacbe1d7'
assert sha(CON) == CON_SHA, 'MAIN519 P24 contract changed: read it again'
CT = jl(CON)
for s in CT['sources'][:9]: assert sha(s['path']) == s['sha256'], s['path']
XW, XD, ZP = 933.5, 930.0, 90.0; STATIONS = [933.5, 950.3, 967.2, 984.0]; NCOL = 23; MRAY, MSEC, INSET, CAPW, CAPS = 0.3, 0.5, 0.5, 205.0, 215.0
SW = (780, 1991, 8); DENS = 0.012
def load(path):
    doc = K.read(path); g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry')
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3) * [1, -1, 1]; PVI = K.value(g.one('PolygonVertexIndex').props[0]); corner = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]
    return V, [corner[s:e + 1] for s, e in zip(starts, ends)]
SRC = {'Interior': CT['sources'][4]['path'], 'Hull': CT['sources'][5]['path'], 'Deck': CT['sources'][6]['path'], 'Glass': CT['sources'][7]['path']}
MS = {k: load(p) for k, p in SRC.items()}
def section(X, names=('Interior', 'Hull', 'Glass', 'Deck')):
    segs = []
    for nm in names:
        V, polys = MS[nm]
        for c in polys:
            P = V[c]; d = P[:, 0] - X; pts = []
            for k in range(len(P)):
                a, b = P[k], P[(k + 1) % len(P)]; da, db = d[k], d[(k + 1) % len(P)]
                if (da <= 0 < db) or (db <= 0 < da): t = da / (da - db); pts.append((a + t * (b - a))[1:])
            if len(pts) >= 2: segs.append((nm, np.array(pts[0]), np.array(pts[1])))
    return segs
SECS = {X: section(X) for X in sorted(set(STATIONS + list(np.linspace(933.5, 984.0, 10))))}
def hull_side(X, z):
    ys = [abs(a[0] + (z - a[1]) / (b[1] - a[1]) * (b[0] - a[0])) for nm, a, b in SECS[X] if nm == 'Hull' and (a[1] - z) * (b[1] - z) <= 0 and a[1] != b[1]]
    return min(y for y in ys if y > 200)
# ------------------------------------------------------------------ limits per fine plane (1 cm Y bins)
YB = np.arange(-300, 301, 1.0); LIM = {}
R = jl(RAYS)
# attempt 1 guarded every non-cavity ray (also rays to the undersides of the liner / reveal strips), so the shelf front could not rise to meet the
# front liner strip and a 1-10 cm gap stayed open under it; the sections already keep the shell below every liner / reveal / glass edge. Attempt 2
# guards the contract's protected sightlines only: glass, screens, supports, console, seat, deck.
def protected(r):
    o, back, x, z, slot, piece = r[5], r[9], r[10], r[12], r[8], r[7]
    if o in ('nothing', 'Closure'): return False
    if ATTEMPT == 1:
        if o == 'Hull': return not back or (830 <= x <= 1000 and z > 135 and slot == 'mat_0000')
        return True
    if o == 'Glass' or o == 'Deck': return True
    if o == 'Interior': return slot == 'mat_0003' or piece in ('pilot_seat_base', 'pilot_seat_back', 'instrument_console') or piece.endswith('_support')
    return False
RP = []
for vn, v in R.items():
    E = np.array(v['eye'], float)
    for r in v['rows']:
        if protected(r): RP.append((E[0], E[1], E[2], r[2], r[3], r[4], r[10]))
RP = np.array(RP)
for X in SECS:
    top = np.full(len(YB), CAPW if X == XW else CAPS)
    for nm, a, b in SECS[X]:
        lo = min(a[1], b[1])
        if lo < 130 or nm == 'Deck': continue
        y0, y1 = sorted((a[0], b[0])); m = (YB >= y0 - 1) & (YB <= y1 + 1); top[m] = np.minimum(top[m], lo - MSEC)
    sel = (RP[:, 0] < X) & (RP[:, 6] > X + 1e-6) & (np.abs(RP[:, 3]) > 1e-9)
    t = (X - RP[sel, 0]) / RP[sel, 3]; cy = RP[sel, 1] + t * RP[sel, 4]; cz = RP[sel, 2] + t * RP[sel, 5]; k = np.round(cy).astype(int) + 300; ok = (k >= 1) & (k < len(YB) - 1)
    for dk in (-1, 0, 1): np.minimum.at(top, k[ok] + dk, cz[ok] - MRAY)
    LIM[X] = top
fineX = sorted(SECS)
def lim_box(xa, xb, ya, yb):                                                                # the lowest limit over the station / column neighbourhood
    xs = [X for X in fineX if xa - 1e-6 <= X <= xb + 1e-6]; ka, kb = int(math.floor(min(ya, yb))) + 300, int(math.ceil(max(ya, yb))) + 300
    return min(float(LIM[X][max(0, ka):kb + 1].min()) for X in xs)
# ------------------------------------------------------------------ columns and heights (rows may have different column counts: zipper joins, no T-junction)
NROW = [NCOL] * len(STATIONS) if ATTEMPT == 1 else [39, 17, 17, 17]
H, Y = [], []
for s, X in enumerate(STATIONS):
    Ucol = np.linspace(-1, 1, NROW[s]); h = np.zeros(NROW[s]); xa, xb = STATIONS[max(0, s - 1)], STATIONS[min(len(STATIONS) - 1, s + 1)]; z = 150.0
    for _ in range(3):
        ys = hull_side(X, z) - INSET; Ys = Ucol * ys; step = 2 * ys / (NROW[s] - 1)
        for k in range(NROW[s]):
            # neighbourhood: the adjacent columns of this row and (for the zipper) one column-step of the coarser neighbouring rows
            # attempt 2: the fine top row uses its own column step (a 35 cm window from the coarse rows lowered the wall top at the starboard side and
            # reopened 434 approach rays that P23 had closed); the coarse rows keep a window of their own step. The sampled guard rays re-check it.
            w = step
            h[k] = lim_box(xa, xb, Ys[k] - w, Ys[k] + w)
        z = float(np.clip(min(h[0], h[-1]), 100.5, 150.0))                                  # the outer columns sit where the side glazing meets the shell
    H.append(h); Y.append(Ys)
assert min(h.min() for h in H) > 100, ('a limit falls under Z 100', min(h.min() for h in H))
YW0 = np.array([np.sign(y) * (hull_side(XW, ZP + 0.01) - INSET) if k in (0, len(Y[0]) - 1) else y for k, y in enumerate(Y[0])])     # wall foot (outer columns on the hull at Z 90)
# ------------------------------------------------------------------ mesh (UE) as triangles
VERT = []; idx = {}
def vid(p):
    key = tuple(round(c, 6) for c in p)
    if key not in idx: idx[key] = len(VERT); VERT.append(key)
    return idx[key]
TRI = []; TPART = []
def quad(a, b, c, d, part):
    P = [np.array(VERT[i]) for i in (a, b, c, d)]
    if np.linalg.norm(P[0] - P[2]) <= np.linalg.norm(P[1] - P[3]): TRI.extend([(a, b, c), (a, c, d)])
    else: TRI.extend([(a, b, d), (b, c, d)])
    TPART.extend([part, part])
def zipper(ra, rb, part):                                                                       # ra, rb: vertex ids ordered by Y; triangulate the strip between them
    i = j = 0; ua = np.linspace(0, 1, len(ra)); ub = np.linspace(0, 1, len(rb))
    while i < len(ra) - 1 or j < len(rb) - 1:
        if j == len(rb) - 1 or (i < len(ra) - 1 and ua[i + 1] <= ub[j + 1]): TRI.append((ra[i], ra[i + 1], rb[j])); i += 1
        else: TRI.append((ra[i], rb[j + 1], rb[j])); j += 1
        TPART.append(part)
top0 = [vid((XW, Y[0][k], H[0][k])) for k in range(len(Y[0]))]; foot = [vid((XW, YW0[k], ZP)) for k in range(len(Y[0]))]
for k in range(len(Y[0]) - 1): quad(foot[k], foot[k + 1], top0[k + 1], top0[k], 'wall')
if ATTEMPT == 1:
    for k in range(len(Y[0]) - 1): quad(vid((XD, YW0[k], ZP)), vid((XD, YW0[k + 1], ZP)), foot[k + 1], foot[k], 'plate')
else:                                                                                           # plate: fan from its two back corners to every wall-foot vertex (no T-junction)
    b0, b1 = vid((XD, YW0[0], ZP)), vid((XD, YW0[-1], ZP)); mid = len(foot) // 2
    for k in range(mid): TRI.append((b0, foot[k + 1], foot[k])); TPART.append('plate')
    TRI.append((b0, b1, foot[mid])); TPART.append('plate')
    for k in range(mid, len(foot) - 1): TRI.append((b1, foot[k + 1], foot[k])); TPART.append('plate')
rows = [top0] + [[vid((STATIONS[s], Y[s][k], H[s][k])) for k in range(len(Y[s]))] for s in range(1, len(STATIONS))]
for s in range(len(STATIONS) - 1):
    if ATTEMPT == 1:
        for k in range(len(Y[s]) - 1): quad(rows[s][k], rows[s][k + 1], rows[s + 1][k + 1], rows[s + 1][k], 'shelf%d' % s)
    else: zipper(rows[s], rows[s + 1], 'shelf%d' % s)
V = np.array(VERT, float); assert len(TRI) <= CT['budget']['totalTrianglesMax'], len(TRI)
WANT = {'wall': np.array([-1.0, 0, 0]), 'plate': np.array([0, 0, 1.0])}
def facing(t, part):
    P = V[list(t)]; n = np.cross(P[1] - P[0], P[2] - P[0]); w = WANT.get(part, np.array([-0.3, 0, 1.0]))
    return t if n @ w > 0 else t[::-1]
TRI = np.array([facing(t, p) for t, p in zip(TRI, TPART)]); H = [np.asarray(h) for h in H]; Y = [np.asarray(y) for y in Y]
REP = {'attempt': ATTEMPT, 'contract': CON_SHA, 'stations': STATIONS, 'columnsPerRow': NROW, 'heightsUECm': [np.round(h, 2).tolist() for h in H], 'columnYUECm': [np.round(y, 2).tolist() for y in Y], 'wallFootY': np.round(YW0, 2).tolist(),
       'triangles': int(len(TRI)), 'byPart': {p: TPART.count(p) for p in dict.fromkeys(TPART)}, 'zRange': [float(V[:, 2].min()), float(V[:, 2].max())], 'xRange': [float(V[:, 0].min()), float(V[:, 0].max())], 'yRange': [float(V[:, 1].min()), float(V[:, 1].max())],
       'rule': {'rayMargin': MRAY, 'sectionMargin': MSEC, 'sideInset': INSET, 'capWall': CAPW, 'capShelf': CAPS, 'protectedRays': int(len(RP)), 'views': list(R)}}
os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); np.save(os.path.join(WORK, 'data', 'tris.npy'), V[TRI])
# ------------------------------------------------------------------ FBX from the installed P23 closure FBX (same name / slot / model transform)
TPL = CT['sources'][0]['path']; doc = K.read(TPL); assert K.write_bytes(doc) == doc['bytes']
faces = []
for t, p in zip(TRI, TPART):
    P = V[list(t)]; n = np.cross(P[1] - P[0], P[2] - P[0]); n /= np.linalg.norm(n); Pr = (P * [1, -1, 1])[::-1]; nr = n * [1, -1, 1]
    a = np.cross(Pr[0], Pr[1]) + np.cross(Pr[1], Pr[2]) + np.cross(Pr[2], Pr[0]); assert a @ nr > 0
    ax = int(np.argmax(np.abs(n)))
    du =(P[:, 1]) * DENS; dv = (P[:, 2] - 150.0) * DENS if ax != 2 else (P[:, 0] - 955.0) * DENS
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
out = K.write_bytes(new); os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True); dst = os.path.join(WORK, 'fbx', 'SM_C03_CockpitClosure.fbx'); open(dst, 'wb').write(out)
A = K.read(dst); pa, pb = dict(K.walk(doc['top'])), dict(K.walk(A['top'])); assert list(pa) == list(pb)
geo = ('Vertices', 'PolygonVertexIndex', 'Edges', 'Normals', 'NormalsIndex', 'UV', 'UVIndex'); diff = [p for p in pa if pa[p].props != pb[p].props]
assert all(p.rsplit('/', 1)[1].split('[')[0] in geo for p in diff), diff
REP['fbx'] = {'sha256': hashlib.sha256(out).hexdigest(), 'template': 'installed P23 SM_C03_CockpitClosure.fbx (5185e264): same names, slot mat_0028, model transform; only geometry arrays replaced', 'changedRecords': len(diff)}
json.dump(REP, open(os.path.join(WORK, 'data', 'p24-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('P24_BUILD', ATTEMPT, json.dumps({k: REP[k] for k in ('triangles', 'byPart', 'zRange', 'xRange', 'yRange')}), 'H', [np.round(h, 1).tolist() for h in H])
