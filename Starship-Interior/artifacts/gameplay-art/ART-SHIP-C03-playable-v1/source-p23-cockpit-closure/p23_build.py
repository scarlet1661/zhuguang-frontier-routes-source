# ART-SHIP-C03 candidate-p23-cockpit-closure (Claude, MAIN517): one new independent mesh SM_C03_CockpitClosure - a single aft-facing wall in the
# plane X = XW that closes the unlined nose cavity ahead of the console. Its outline is cut from the real section, not from a bounding box:
#   * sides: the hull skin section in that plane, 0.5 cm inside;
#   * bottom: Z 100 (flight-deck top);
#   * top: for every 1 cm Y bin, the lowest crossing (minus 1 cm) of any camera ray that reaches glass / reveal / liner / frame through that plane
#     (both contract cameras, 640 x 360 rays each), and the lowest liner / reveal / glass / hull section point above Z 130 (minus 0.5 cm);
#     attempt 1 also caps the top at Z 195 (the stated proposal), attempt 2 does not cap it. The top polyline is sampled every STEP cm and each vertex
#     takes the minimum of the allowed height over its neighbouring STEP interval, so the straight edges never rise above the allowed curve.
# Slot mat_0028 only, UV0 = the P8 'riser' flat swatch (P17 swatch rule), UV1 = the source projection rule, no texture, no collision.
# FBX written from the P7 cargo-door FBX (one mat_0028 slot, the ship-origin model transform) with only the geometry arrays and names replaced.
# Usage: python p23_build.py <work> <rays json> <attempt 1|2>
import sys, os, json, math, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
WORK, RAYS, ATTEMPT = sys.argv[1], sys.argv[2], int(sys.argv[3]); SHIP = os.path.dirname(HERE); GAME = os.path.abspath(os.path.join(SHIP, '..', '..', '..', '..'))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
CON = os.path.join(GAME, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-SHIP-C03-cockpit-closure-main517.json'); CON_SHA = '5b441ef57dedc93f87c9c594954a95ccc35bb13c1a4c0538c4930279db79b5da'
assert sha(CON) == CON_SHA, 'MAIN517 contract changed: read it again'
CT = jl(CON)
for s in CT['sources'][:3]: assert sha(s['path']) == s['sha256'], s['path']
# attempt 1 (preview only): plane X 936, top capped at Z 195 -> 29 % of the seated cavity rays passed above the cap and 721 approach rays passed
# below Z 100 through the 6 cm slot between the flight-deck end (X 930) and the plane. Attempt 2: plane at the contract minimum X 933.5 (slot 3.5 cm,
# 0.9 cm ahead of support 0) and the top follows the protected-ray / section limit without the Z 195 cap.
# cap study at X 933.5 (residual cavity rays seated / approach): 195 -> 5724 / 2139, 200 -> 1808 / 1609, 205 -> 1192 / 1522, 210 and uncapped -> 1192 / 1518;
# so attempt 2 caps the top at Z 205 - the lowest cap that gives the uncapped closure (10 cm above the stated ~195).
# ray margin: 1.0 cm left a 1-3 cm seated band of cavity under the lowest glass sight line (ray spacing at the plane ~0.22 cm), so attempt 2 uses 0.3 cm
XW, ZB, CAP, STEP, MTOP, MSEC, INSET = (936.0 if ATTEMPT == 1 else 933.5), 100.0, (195.0 if ATTEMPT == 1 else 205.0), 12.5, (1.0 if ATTEMPT == 1 else 0.3), 0.5, 0.5
if len(sys.argv) > 4: CAP = float(sys.argv[4])                                              # cap study only (not the delivered rule unless stated in the report)
SW = (780, 1991, 8); DENS = 0.012                                                        # P8 'riser' swatch (row, col, uniform half size), texel / cm
R = jl(RAYS); assert all(v['xw'] == XW for v in R.values())
# ------------------------------------------------------------------ section of the installed geometry in the plane X = XW
def load(path):
    doc = K.read(path); g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry')
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3) * [1, -1, 1]; PVI = K.value(g.one('PolygonVertexIndex').props[0]); corner = np.where(PVI < 0, -PVI - 1, PVI); ends = np.where(PVI < 0)[0]; starts = np.r_[0, ends[:-1] + 1]
    return V, [corner[s:e + 1] for s, e in zip(starts, ends)]
SRC = {'Interior': os.path.join(SHIP, 'candidate-p22-cockpit-surfaces', 'fbx', 'SM_C03_Interior.fbx'), 'Hull': os.path.join(SHIP, 'candidate-p18-hull-nozzles-r1', 'fbx', 'SM_C03_Hull.fbx'),
       'Glass': os.path.join(SHIP, 'staging-p0', 'fbx', 'SM_C03_Glass.fbx'), 'Deck': os.path.join(SHIP, 'candidate-p8-interior-material', 'fbx', 'SM_C03_Deck.fbx'),
       'Cooling_A': os.path.join(SHIP, 'candidate-p16-coldchain-detail', 'fbx', 'SM_C03_Cooling_A.fbx'), 'Cooling_B': os.path.join(SHIP, 'candidate-p16-coldchain-detail', 'fbx', 'SM_C03_Cooling_B.fbx')}
MS = {k: load(p) for k, p in SRC.items()}
def section(X):
    segs = []
    for nm, (V, polys) in MS.items():
        for c in polys:
            P = V[c]; d = P[:, 0] - X; pts = []
            for k in range(len(P)):
                a, b = P[k], P[(k + 1) % len(P)]; da, db = d[k], d[(k + 1) % len(P)]
                if (da <= 0 < db) or (db <= 0 < da): t = da / (da - db); pts.append((a + t * (b - a))[1:])
            if len(pts) >= 2: segs.append((nm, np.array(pts[0]), np.array(pts[1])))
    return segs
SEC = section(XW); hull = [(a, b) for nm, a, b in SEC if nm == 'Hull']
def hull_side(z, sgn):                                                                    # |Y| of the hull skin at height z on one side (inner surface = the nearest crossing)
    ys = []
    for a, b in hull:
        if (a[1] - z) * (b[1] - z) <= 0 and a[1] != b[1]:
            y = a[0] + (z - a[1]) / (b[1] - a[1]) * (b[0] - a[0])
            if y * sgn > 0: ys.append(abs(y))
    return min(ys)
# allowed top from the section: lowest point of any non-hull segment above Z 130, or of hull segments above Z 130 that are not the side wall
YB = np.arange(-300, 301, 1.0); top = np.full(len(YB), CAP)
for nm, a, b in SEC:
    lo = min(a[1], b[1])
    if lo < 130: continue
    y0, y1 = sorted((a[0], b[0])); m = (YB >= y0 - 1) & (YB <= y1 + 1); top[m] = np.minimum(top[m], lo - MSEC)
# allowed top from the rays: anything but the open cavity that the camera sees through this plane must stay visible
def kind(r):
    o, x, z, slot, back = r[2], r[7], r[9], r[5], r[6]
    if o == 'Hull' and back and not (830 <= x <= 1000 and z > 135 and slot == 'mat_0000'): return 'cavity'
    return 'keep'
CAV = []
for vn, v in R.items():
    for r in v['rows']:
        if r[10] is None: continue
        if kind(r) == 'keep':
            k = int(round(r[10])) + 300
            if 0 <= k < len(YB): top[max(0, k - 1):k + 2] = np.minimum(top[max(0, k - 1):k + 2], r[11] - MTOP)
        else: CAV.append((vn, r[10], r[11]))
CAV = np.array([(c[1], c[2]) for c in CAV]); CAVV = np.array([c[0] for c in [(vn,) for vn, v in R.items() for r in v['rows'] if r[10] is not None and kind(r) == 'cavity']])
# ------------------------------------------------------------------ outline: bottom Z 100, sides on the hull, conservative top polyline
yL, yR = -hull_side(ZB, -1) + INSET, hull_side(ZB, 1) - INSET
ys = np.unique(np.r_[np.arange(math.ceil(yL / STEP) * STEP, yR, STEP), yL, yR]); ys.sort()
def allowed(y):
    k = int(round(y)) + 300; s = int(STEP); return float(top[max(0, k - s):k + s + 1].min())
tz = np.array([allowed(y) for y in ys])
# the side ends: the hull side is not vertical - clip the end vertices to the hull at their own height
for idx, sgn in ((0, -1), (len(ys) - 1, 1)):
    for _ in range(4): ys[idx] = sgn * (hull_side(max(ZB, min(tz[idx], 300)), sgn) - INSET); tz[idx] = allowed(ys[idx])
assert (tz > ZB + 1).all(), 'top falls to the bottom somewhere'
outline = [(ys[0], ZB), (ys[-1], ZB)] + [(y, z) for y, z in zip(ys[::-1], tz[::-1])]           # CCW seen from -X (from the cockpit, looking forward: +Y to the left)
# ------------------------------------------------------------------ triangulate (strip between the bottom line and the top polyline)
V = [(XW, ys[0], ZB), (XW, ys[-1], ZB)]; TOPI = []
for y, z in zip(ys, tz): TOPI.append(len(V)); V.append((XW, y, z))
BOTI = [0] + [None] * (len(ys) - 2) + [1]
# add bottom vertices under each top vertex so the strip is made of quads (fewer slivers); budget check below
for k in range(1, len(ys) - 1): BOTI[k] = len(V); V.append((XW, ys[k], ZB))
QUADS = [(BOTI[k], BOTI[k + 1], TOPI[k + 1], TOPI[k]) for k in range(len(ys) - 1)]
TRIS = sum(2 for _ in QUADS); assert TRIS <= CT['scope']['trianglesMax'], ('too many triangles', TRIS)
V = np.array(V)
# ------------------------------------------------------------------ check: aft-facing, inside the bounds, clearances, residual cavity
n_ue = np.array([-1.0, 0, 0]); Q = V[list(QUADS[0])]; nq = np.cross(Q[1] - Q[0], Q[2] - Q[0])
if nq @ n_ue < 0: QUADS = [q[::-1] for q in QUADS]
def inside(py, pz):
    P = np.array(outline); res = np.zeros(len(py), bool)
    for k in range(len(P)):
        (ay, az), (by, bz) = P[k], P[(k + 1) % len(P)]; c = ((az > pz) != (bz > pz)) & (py < (by - ay) * (pz - az) / (bz - az + 1e-12) + ay); res ^= c
    return res
closed = inside(CAV[:, 0], CAV[:, 1]); views = sorted(set(CAVV))
RES = {vn: {'cavityRaysThroughPlane': int((CAVV == vn).sum()), 'closed': int(((CAVV == vn) & closed).sum()), 'residual': int(((CAVV == vn) & ~closed).sum())} for vn in views}
resid = CAV[~closed]
def boxes(P): return {'yCm': [round(float(P[:, 0].min()), 1), round(float(P[:, 0].max()), 1)], 'zCm': [round(float(P[:, 1].min()), 1), round(float(P[:, 1].max()), 1)]} if len(P) else None
RESID = {'all': boxes(resid), 'aboveTop': int((resid[:, 1] > ZB).sum()) if len(resid) else 0, 'belowBottom': int((resid[:, 1] <= ZB).sum()) if len(resid) else 0}
if len(resid): RESID['aboveTopBox'] = boxes(resid[resid[:, 1] > ZB]); RESID['belowBottomBox'] = boxes(resid[resid[:, 1] <= ZB])
# section segments that would cross the wall face (any installed mesh in the plane, strictly inside the outline)
cross = 0
for nm, a, b in SEC:
    t = np.linspace(0, 1, 9)[:, None]; pts = a + t * (b - a)
    if inside(pts[:, 0] + 0.0, pts[:, 1]).any() and nm != 'Hull' or (nm == 'Hull' and inside(pts[:, 0] * (1 - 0.002), pts[:, 1]).any() and abs(pts[:, 0]).max() < abs(ys).max() - 1): cross += 1
CHK = {'plane': XW, 'withinContractX': 933.5 <= XW <= 940, 'triangles': TRIS, 'vertices': len(V), 'zRange': [float(V[:, 2].min()), round(float(V[:, 2].max()), 2)], 'yRange': [round(float(V[:, 1].min()), 2), round(float(V[:, 1].max()), 2)],
       'abovePropZ195': round(float(max(0, V[:, 2].max() - 195)), 2), 'withinAbsY285': bool(abs(V[:, 1]).max() <= 285 + 1e-6), 'sectionSegmentsInsideOutline': cross,
       'clearanceToSupport0Cm': round(XW - 932.6, 2), 'clearanceToCentreScreenCm': round(XW - 930.0, 2), 'facing': 'aft (-X UE), seen from the cockpit', 'residual': RESID, 'byView': RES}
# ------------------------------------------------------------------ FBX from the P7 cargo-door template
TPL = os.path.join(SHIP, 'candidate-p7-exterior-material', 'fbx', 'SM_C03_CargoDoor_Fore.fbx'); assert sha(TPL) == 'aa1c85c50e2e339768a789d7909e3e727ed18ab2f65907e372672a5b7b1985ca'
doc = K.read(TPL); assert K.write_bytes(doc) == doc['bytes']
faces = []
for q in QUADS:
    P = V[list(q)]; Pr = (P * [1, -1, 1])[::-1]; nr = n_ue * [1, -1, 1]; a = np.zeros(3)
    for i in range(4): a += np.cross(Pr[i], Pr[(i + 1) % 4])
    assert a @ nr > 0, 'raw winding'
    du = (P[:, 1] - 0.0) * DENS; dv = (P[:, 2] - 150.0) * DENS; assert abs(du).max() + 1 <= SW[2] and abs(dv).max() + 1 <= SW[2]
    uv0 = np.c_[(SW[1] + 0.5 + du) / 2048, 1 - (SW[0] + 0.5 + dv) / 2048][::-1]; uv1 = Pr[:, [1, 2]] / 100.0
    faces.append((Pr, np.tile(nr, (4, 1)), uv0, uv1))
def uniq(rows):
    tab, idx = {}, []
    for r in rows: k = tuple(float(x) for x in r); idx.append(tab.setdefault(k, len(tab)))
    return np.array(list(tab.keys()), float), np.array(idx, np.int32)
Vt, vi = uniq(np.concatenate([f[0] for f in faces])); pvi = vi.copy(); ends = np.cumsum([len(f[0]) for f in faces]) - 1; pvi[ends] = -pvi[ends] - 1
seen, edges, s0 = set(), [], 0
for f in faces:
    for i in range(4):
        a, b = int(vi[s0 + i]), int(vi[s0 + (i + 1) % 4]); k = (min(a, b), max(a, b))
        if k not in seen: seen.add(k); edges.append(s0 + i)
    s0 += 4
Nt, ni = uniq(np.concatenate([f[1] for f in faces])); U0, u0i = uniq(np.concatenate([f[2] for f in faces])); U1, u1i = uniq(np.concatenate([f[3] for f in faces]))
new = {'version': doc['version'], 'top': [K.clone(n) for n in doc['top']], 'footId': doc['footId']}; g = [n for n in new['top'] if n.name == 'Objects'][0].one('Geometry')
put = lambda node, t, a: node.props.__setitem__(0, K.array(t, np.asarray(a).reshape(-1)))
put(g.one('Vertices'), 'd', Vt); put(g.one('PolygonVertexIndex'), 'i', pvi); put(g.one('Edges'), 'i', np.array(edges, np.int32))
ln = g.one('LayerElementNormal'); put(ln.one('Normals'), 'd', Nt); put(ln.one('NormalsIndex'), 'i', ni)
for nm_, (U, I) in ((b'UVMap', (U0, u0i)), (b'UV1', (U1, u1i))):
    L = [k for k in g.kids if k.name == 'LayerElementUV' and K.value(k.one('Name').props[0]) == nm_][0]; put(L.one('UV'), 'd', U); put(L.one('UVIndex'), 'i', I)
renamed = 0
for p, nd in K.walk(new['top']):
    for i, pr in enumerate(nd.props):
        if pr[:1] == b'S' and b'SM_C03_CargoDoor_Fore' in pr: nd.props[i] = K.string(K.value(pr).replace(b'SM_C03_CargoDoor_Fore', b'SM_C03_CockpitClosure')); renamed += 1
out = K.write_bytes(new); os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True); dst = os.path.join(WORK, 'fbx', 'SM_C03_CockpitClosure.fbx'); open(dst, 'wb').write(out)
A = K.read(dst); pa, pb = dict(K.walk(doc['top'])), dict(K.walk(A['top'])); assert list(pa) == list(pb)
diff = sorted(p for p in pa if pa[p].props != pb[p].props)
geo = ('Vertices', 'PolygonVertexIndex', 'Edges', 'Normals', 'NormalsIndex', 'UV', 'UVIndex')
CHK['fbx'] = {'sha256': hashlib.sha256(out).hexdigest(), 'template': 'candidate-p7-exterior-material/fbx/SM_C03_CargoDoor_Fore.fbx aa1c85c5', 'renamedStrings': renamed,
              'changedRecords': [p for p in diff if p.rsplit('/', 1)[1].split('[')[0] not in geo], 'geometryRecordsChanged': len([p for p in diff if p.rsplit('/', 1)[1].split('[')[0] in geo]),
              'slot': 'mat_0028 (AllSame)', 'modelTransform': 'template: Lcl Rotation (0, 0, 180), no translation / scaling = the ship origin, like SM_C03_Interior'}
os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
json.dump({'attempt': ATTEMPT, 'contract': CON_SHA, 'rule': {'plane': XW, 'bottom': ZB, 'cap': None if CAP > 1e8 else CAP, 'step': STEP, 'rayMargin': MTOP, 'sectionMargin': MSEC, 'sideInset': INSET},
           'outlineUECm': [[round(y, 2), round(z, 2)] for y, z in outline], 'checks': CHK, 'uv0': {'swatch': 'P8 riser (row 780, col 1991, half 8)', 'texelPerCm': DENS}, 'uv1': 'raw (y, z) / 100 (the P17 rule: drop the dominant axis)'},
          open(os.path.join(WORK, 'data', 'p23-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('P23_BUILD', ATTEMPT, json.dumps(CHK))
