# ART-K01-01 top aft R2 (Claude, MAIN422): painted-surface sample of the rear roof of Hull_Main (part_02484). numpy only, no Blender, no re-export.
# The base is the installed right-only FBX (MAIN421, five slots). The contract allows no change of vertices, topology, normals, tangents, UV1,
# outline or origin, so the file is edited as a node tree (k6_fbxio, the MAIN416 tool unchanged) and only these properties change:
#   - LayerElementMaterial.Materials: the 398 contract triangles take the appended sixth slot index;
#   - LayerElementUV 'UVMap': UV gets the new atlas coordinates appended (old entries and their indices stay), UVIndex of the selected corners
#     points at them;
#   - Objects: one Material record for the new slot (a copy of the last material record with its own id and name), Connections: that material to
#     the model, after the five existing ones (= slot order), Definitions: the two object counts.
# Every other record keeps its original bytes (k10_check compares record by record). The tangent layers are therefore the base ones.
# SELECTION: the contract list = prep-hull-continuity blockFaces.topAft (398 faces) by its mapping SHA, on mat_0239 in the base, equal to the
# source faces of batch_013.fbx.
# ROLES (the design): each selected face is hullPaint unless its three vertices lie inside a zone box of k10_params.json. The box edges are fold
# lines that exist in the mesh (checked here: every edge between two different roles is a fold of at least 1 degree), and no face on the border
# of the selection leaves the field role. The texture composer (k10_tex) paints the roles; nothing is drawn that the mesh does not have.
# ATLAS (as MAIN416): charts by face direction (a new direction for the face furthest from all directions until every face is within angleDeg),
# split into edge-connected pieces, projected flat, one scale for all charts, boxes shelf packed with gapPx between them and borderPx to the
# page edge. Deterministic: the same inputs give the same file.
# Usage: python k10_build.py <游戏 root> <params json> <out dir>
import sys, os, json, hashlib, math, time
import numpy as np
G, PARAMS, OUT = sys.argv[1:4]; SRC = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx, k6_fbxio as fx
T0 = time.time(); PR = json.load(open(PARAMS, encoding='utf-8')); PID = PR['part']; FL = np.array([1.0, -1.0, 1.0])
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
for d in ('fbx', 'data', 'textures'): os.makedirs(os.path.join(OUT, d), exist_ok=True)
# ---------------------------------------------------------------- identities
CONP = gp(PR['contract']['path']); assert sha(CONP) == PR['contract']['sha256'], 'the contract file changed: read it again before building'
CON = json.load(open(CONP, encoding='utf-8')); AC = CON['allowedChanges']; BASEP = gp(PR['base']['fbx']); SCOPEP = gp(PR['scope']['path'])
assert sha(BASEP) == PR['base']['sha256'] == CON['base']['sha256'], 'base FBX is not the contract file'
assert sha(SCOPEP) == PR['scope']['sha256'] and sha(gp(PR['source']['fbx'])) == PR['source']['sha256']
assert PR['slots'] == AC['existingSlots'] + [AC['newSlot']] and PR['newSlot'] == AC['newSlot'] and len(PR['slots']) == AC['maximumSlots'] and PR['material']['instance'] == AC['newMaterialInstance'] and PR['material']['parent'] == AC['parent']
assert [PR['material']['bc'], PR['material']['orm']] == [t['name'] for t in AC['newTextures']] and all(t['size'] == [PR['atlas']['size']] * 2 for t in AC['newTextures']) and not AC['normalMap']
sel0, sel1 = PR['scope']['selector'].split('.'); rows = json.load(open(SCOPEP, encoding='utf-8'))[sel0][sel1]
MAPSHA = hashlib.sha256(json.dumps(rows, separators=(',', ':'), ensure_ascii=False).encode('utf-8')).hexdigest()
assert MAPSHA == PR['scope']['mappingSha256'] == CON['selection']['mappingSha256'], 'face table differs from the reviewed mapping'
SEL = [r[0] for r in rows]; BF = np.array([r[1] for r in rows], np.int64); nS = len(BF)
assert SEL == CON['selection']['sourceFaceIds'] and BF.tolist() == CON['selection']['baseTriangleIds'] and nS == CON['selection']['count'] == len(set(BF.tolist())) == len(set(SEL))
MAN = json.load(open(gp('Starship-Unreal-Lab/SourceData/import-manifest.json'), encoding='utf-8')); ORG = np.array({p['id']: p for p in MAN['parts']}[PID]['origin'], float)
LOOK = json.load(open(os.path.join(SRC, 'k10_look.json'), encoding='utf-8')); ROLEORDER = LOOK['roleOrder']
src = k1_fbx.batch_models(gp(PR['source']['fbx']), wanted={PID})[PID]; base = k1_fbx.batch_models(BASEP)[PID]; nT = len(base['starts'])
assert base['slots'] == PR['slots'][:5] and (base['sizes'] == 3).all() and (src['sizes'] == 3).all() and nT == 6979 and (base['mat'][BF] == base['slots'].index('mat_0239')).all()
CI = base['starts'][BF][:, None] + np.arange(3)[None, :]; CS = src['starts'][np.array(SEL)][:, None] + np.arange(3)[None, :]
DEV = {'position': float(np.abs(src['V'][src['corners'][CS]] - base['V'][base['corners'][CI]]).max()), 'normal': float(np.abs(src['N'][CS] - base['N'][CI]).max()),
       'uv0': float(np.abs(src['UV']['UVMap'][CS] - base['UV']['UVMap'][CI]).max()), 'uv1': float(np.abs(src['UV']['SourceProjection'][CS] - base['UV']['SourceProjection'][CI]).max())}
assert max(DEV.values()) < 2e-6, ('a base triangle differs from its source face', DEV)
LOG = {'task': PR['task'], 'attempt': PR['attempt'], 'trial': PR['trial'], 'part': PID, 'contract': PR['contract'], 'base': {'path': PR['base']['fbx'], 'sha256': PR['base']['sha256'], 'triangles': nT, 'slots': base['slots']},
       'scope': {'path': PR['scope']['path'], 'sha256': PR['scope']['sha256'], 'selector': PR['scope']['selector'], 'mappingSha256': MAPSHA},
       'selection': {'faces': nS, 'sourceFaceRange': [min(SEL), max(SEL)], 'baseTriangleRange': [int(BF.min()), int(BF.max())], 'slotInBase': 'mat_0239',
                     'maxDeviationFromSource': {k: float('%.3g' % v) for k, v in DEV.items()}, 'tolerance': 2e-6}}
# ---------------------------------------------------------------- geometry of the selection (file frame: metres, x forward, -y starboard, z up; outward = +cross)
VI = base['corners'][CI]; P = base['V'][VI]; cr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); A = np.linalg.norm(cr, axis=1) / 2 * 1e4                       # cm2
cn = base['N'][CI].mean(1); cn /= np.maximum(np.linalg.norm(cn, axis=1, keepdims=True), 1e-12)
FN = np.where((A > 1e-4)[:, None], cr / np.maximum(np.linalg.norm(cr, axis=1, keepdims=True), 1e-18), cn)
UE = P * 100.0 * FL + ORG                                                                                                                                       # UE cm, ship local
wid = {}; W = np.zeros_like(VI)
for f in range(nS):
    for c in range(3): W[f, c] = wid.setdefault(tuple(np.round(P[f, c] / 1e-5).astype(np.int64)), len(wid))
EDGE = {}
for f in range(nS):
    for c in range(3): EDGE.setdefault(tuple(sorted((int(W[f, c]), int(W[f, (c + 1) % 3])))), []).append(f)
# ---------------------------------------------------------------- roles by zone
ZN = PR['zones']; tol = ZN['toleranceCm']; ROLE = np.full(nS, ROLEORDER.index(ZN['default']), np.int32); ZONE = np.full(nS, -1, np.int32)
for zi, z in enumerate(ZN['boxes']):
    x0, x1 = z['xUeCm']; ym = z['absYUeCmMax']
    inside = ((UE[..., 0] >= x0 - tol) & (UE[..., 0] <= x1 + tol) & (np.abs(UE[..., 1]) <= ym + tol)).all(1)
    cen = UE.mean(1); strict = (cen[:, 0] > x0 + tol) & (cen[:, 0] < x1 - tol) & (np.abs(cen[:, 1]) < ym - tol)
    assert not (strict & ~inside).any(), ('a face straddles the edge of zone', z['name'], int((strict & ~inside).sum())); assert (ZONE[inside] < 0).all(), 'zones overlap'
    ROLE[inside] = ROLEORDER.index(z['role']); ZONE[inside] = zi
def fold(a, b): return math.degrees(math.acos(max(-1.0, min(1.0, float(FN[a] @ FN[b])))))
role_edges = [(k, fs) for k, fs in EDGE.items() if len(fs) == 2 and ROLE[fs[0]] != ROLE[fs[1]]]; minfold = min(fold(*fs) for k, fs in role_edges)
assert minfold >= 1.0, ('a role boundary crosses a flat sheet', minfold)
border = sorted({f for k, fs in EDGE.items() if len(fs) == 1 for f in fs}); assert (ROLE[border] == ROLEORDER.index(ZN['default'])).all(), 'a face on the border of the selection left the field role'
def elen(k): a = next(p for p, i in wid.items() if i == k[0]); b = next(p for p, i in wid.items() if i == k[1]); return float(np.linalg.norm((np.array(a) - np.array(b)) * 1e-5)) * 100.0
inv = {i: np.array(p) * 1e-5 for p, i in wid.items()}
LOG['roles'] = {'default': ZN['default'], 'byRole': {ROLEORDER[r]: {'faces': int((ROLE == r).sum()), 'areaM2': round(float(A[ROLE == r].sum() / 1e4), 3)} for r in sorted(set(ROLE.tolist()))},
                'zones': [{'name': z['name'], 'role': z['role'], 'faces': int((ZONE == zi).sum()), 'areaM2': round(float(A[ZONE == zi].sum() / 1e4), 3)} for zi, z in enumerate(ZN['boxes'])],
                'roleBoundaries': {'edges': len(role_edges), 'lengthCm': round(sum(float(np.linalg.norm(inv[k[0]] - inv[k[1]])) * 100.0 for k, fs in role_edges), 1), 'smallestFoldDeg': round(minfold, 2),
                                   'rule': 'every edge between two roles is an existing fold of the mesh'},
                'borderFaces': {'faces': len(border), 'allFieldRole': True}}
# ---------------------------------------------------------------- charts
lim = math.cos(math.radians(PR['atlas']['angleDeg'])); half = math.cos(math.radians(PR['atlas']['angleDeg'] / 2)); DIR = []; seed = int(np.argmax(A))
while True:
    g = FN @ FN[seed] >= half; v = (FN[g] * np.maximum(A[g], 1e-6)[:, None]).sum(0); DIR.append(v / np.linalg.norm(v))
    best = (FN @ np.array(DIR).T).max(1); worst = int(np.argmin(best))
    if best[worst] >= lim - 1e-9: break
    seed = worst
DIR = np.array(DIR); GRP = np.argmax(FN @ DIR.T, axis=1); par = list(range(nS))
def root(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
own = {}
for f in range(nS):
    for c in range(3):
        e = (int(GRP[f]),) + tuple(sorted((int(W[f, c]), int(W[f, (c + 1) % 3]))))
        if e in own: par[root(f)] = root(own[e])
        else: own[e] = f
R = np.array([root(f) for f in range(nS)]); order = sorted(set(R.tolist()), key=lambda r: (-A[R == r].sum(), int(BF[R == r].min())))
CH = np.array([order.index(r) for r in R]); FWD = np.array([1.0, 0.0, 0.0]); UP = np.array([0.0, 0.0, 1.0]); Q = np.zeros((nS, 3, 2)); charts = []
def cross2(a, b): return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]
for k in range(len(order)):
    m = CH == k; n = DIR[GRP[m][0]]; u = FWD - (FWD @ n) * n
    if np.linalg.norm(u) < 0.3: u = UP - (UP @ n) * n
    u /= np.linalg.norm(u); v = np.cross(n, u); q = np.stack([P[m] @ u, P[m] @ v], -1) * 100.0
    sa = cross2(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) / 2; assert (sa[A[m] > 1e-4] > 0).all(), ('chart %d folds over in its projection' % k)
    lo = q.reshape(-1, 2).min(0); w0, h0 = q.reshape(-1, 2).max(0) - lo; bestb = None; pts = q.reshape(-1, 2)
    for a, b in zip(q[:, [0, 1, 2]].reshape(-1, 2), q[:, [1, 2, 0]].reshape(-1, 2)):
        d = b - a
        if d @ d < 1e-8: continue
        t = math.atan2(d[1], d[0]); c, s_ = math.cos(-t), math.sin(-t); r = pts @ np.array([[c, s_], [-s_, c]]); e = r.max(0) - r.min(0)
        if e[0] * e[1] < PR['atlas']['turnIfBoxBelow'] * w0 * h0 and (bestb is None or e[0] * e[1] < bestb[0] - 1e-9): bestb = (e[0] * e[1], -t)
    turn = bestb[1] if bestb else 0.0
    if bestb: c, s_ = math.cos(turn), math.sin(turn); q = q @ np.array([[c, s_], [-s_, c]])
    lo = q.reshape(-1, 2).min(0); q = q - lo; w, h = q.reshape(-1, 2).max(0); rot = bool(h > w)
    if rot: q = np.stack([h - q[..., 1], q[..., 0]], -1); w, h = h, w
    assert (cross2(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])[A[m] > 1e-4] > 0).all()
    Q[m] = q; charts.append({'id': k, 'faces': int(m.sum()), 'areaCm2': round(float(A[m].sum()), 1), 'projectedCm2': round(float(np.abs(sa).sum()), 1), 'sizeCm': [round(float(w), 2), round(float(h), 2)],
                             'turnDeg': round(math.degrees(turn), 2), 'quarterTurn': rot, 'directionUe': [round(float(n[0]), 4), round(float(-n[1]), 4), round(float(n[2]), 4)],
                             'maxAngleDeg': round(float(np.degrees(np.arccos(np.clip((FN[m] @ n).min(), -1, 1)))), 1), 'roles': sorted({ROLEORDER[r] for r in ROLE[m].tolist()})})
S = PR['atlas']['size']; GAP = PR['atlas']['gapPx']; BORDER = PR['atlas']['borderPx']; INNER = S - 2 * BORDER
def shelves(s):
    idx = sorted(range(len(charts)), key=lambda i: (-charts[i]['sizeCm'][1], -charts[i]['sizeCm'][0], i)); rws = []; pos = {}
    for i in idx:
        w = charts[i]['sizeCm'][0] * s + GAP; h = charts[i]['sizeCm'][1] * s + GAP
        if w > INNER + GAP: return None
        r = next((r for r in rws if r[2] + w <= INNER + GAP), None)
        if r is None: r = [sum(q_[1] for q_ in rws), h, 0.0]; rws.append(r)
        pos[i] = (r[2], r[0]); r[2] += w
    return pos if sum(q_[1] for q_ in rws) <= INNER + GAP else None
lo_s, hi_s = 0.01, 50.0
for _ in range(60):
    mid = (lo_s + hi_s) / 2
    if shelves(mid) is None: hi_s = mid
    else: lo_s = mid
SCALE = math.floor(lo_s * 1000) / 1000; POS = shelves(SCALE); assert POS is not None; UVPX = np.zeros_like(Q)
for k in range(len(charts)):
    m = CH == k; UVPX[m] = Q[m] * SCALE + np.array(POS[k]) + BORDER; charts[k]['boxPx'] = [round(POS[k][0] + BORDER, 2), round(POS[k][1] + BORDER, 2), round(charts[k]['sizeCm'][0] * SCALE, 2), round(charts[k]['sizeCm'][1] * SCALE, 2)]
assert UVPX.min() >= BORDER - 1e-6 and UVPX.max() <= S - BORDER + 1e-6
UVN = np.stack([UVPX[..., 0] / S, 1.0 - UVPX[..., 1] / S], -1).astype(np.float32).astype(np.float64)
dens = (np.abs(cross2(UVPX[:, 1] - UVPX[:, 0], UVPX[:, 2] - UVPX[:, 0])) / 2) / np.maximum(A, 1e-9); ok = A > 1.0
LOG['atlas'] = {'size': S, 'charts': len(charts), 'directions': len(DIR), 'scalePxPerCm': SCALE, 'boxFill': round(float(sum(c['boxPx'][2] * c['boxPx'][3] for c in charts) / S ** 2), 4),
                'texelDensityPx2PerCm2': {'areaWeightedMean': round(float((dens[ok] * A[ok]).sum() / A[ok].sum()), 3), 'min': round(float(dens[ok].min()), 3), 'max': round(float(dens[ok].max()), 3)}}
# ---------------------------------------------------------------- the FBX: base tree, three array properties, one material record
doc = fx.read(BASEP); assert fx.write_bytes(doc) == doc['bytes'], 'writer does not reproduce the base file'
objs = next(n for n in doc['top'] if n.name == 'Objects'); geo = objs.one('Geometry'); model = objs.one('Model'); defs = next(n for n in doc['top'] if n.name == 'Definitions')
conn = next(n for n in doc['top'] if n.name == 'Connections'); mats = objs.find('Material'); assert [fx.value(m.props[1]).split(b'\x00')[0].decode() for m in mats] == base['slots']
lm = geo.one('LayerElementMaterial'); arr = fx.value(lm.one('Materials').props[0]); assert fx.value(lm.one('MappingInformationType').props[0]) == b'ByPolygon' and len(arr) == nT
NEW = len(mats); assert NEW == 5 and set(arr[BF].tolist()) == {1}; arr2 = arr.copy(); arr2[BF] = NEW; lm.one('Materials').props[0] = fx.array('i', arr2)
uvl = next(l for l in geo.find('LayerElementUV') if fx.value(l.one('Name').props[0]) == b'UVMap')
assert fx.value(uvl.one('MappingInformationType').props[0]) == b'ByPolygonVertex' and fx.value(uvl.one('ReferenceInformationType').props[0]) == b'IndexToDirect'
uv = fx.value(uvl.one('UV').props[0]); uvi = fx.value(uvl.one('UVIndex').props[0]); n0 = len(uv) // 2; assert len(uvi) == len(base['corners'])
ent = {}; add = []; uvi2 = uvi.copy()
for f in range(nS):
    for c in range(3):
        key = (int(CH[f]), int(W[f, c]))
        if key not in ent: ent[key] = n0 + len(add); add.append(UVN[f, c])
        else: assert np.array_equal(UVN[f, c], np.asarray(add[ent[key] - n0])), 'one vertex, two coordinates inside a chart'
        uvi2[CI[f, c]] = ent[key]
uvl.one('UV').props[0] = fx.array('d', np.concatenate([uv, np.asarray(add).ravel()])); uvl.one('UVIndex').props[0] = fx.array('i', uvi2)
ids = {fx.value(n.props[0]) for n in objs.kids}; uid = int.from_bytes(hashlib.sha256(PR['newSlot'].encode()).digest()[:4], 'little') & 0x3FFFFFFF
while uid in ids or uid == 0: uid += 1
nm = fx.clone(mats[-1]); nm.props[0] = fx.scalar('L', uid); nm.props[1] = fx.string(PR['newSlot'].encode() + b'\x00\x01Material'); objs.kids.insert(objs.kids.index(mats[-1]) + 1, nm)
last = [c for c in conn.find('C') if fx.value(c.props[1]) == fx.value(mats[-1].props[0])]; assert len(last) == 1 and conn.kids[-1] is last[0]
nc = fx.clone(last[0]); nc.props[1] = fx.scalar('L', uid); assert fx.value(nc.props[2]) == fx.value(model.props[0]); conn.kids.append(nc)
cnt = defs.one('Count'); cnt.props[0] = fx.scalar('I', fx.value(cnt.props[0]) + 1)
mt = next(o for o in defs.find('ObjectType') if fx.value(o.props[0]) == b'Material'); mc = mt.one('Count'); assert fx.value(mc.props[0]) == NEW; mc.props[0] = fx.scalar('I', NEW + 1)
FBXP = os.path.join(OUT, 'fbx', PID + '.fbx'); tmp = FBXP + '.tmp'; open(tmp, 'wb').write(fx.write_bytes(doc)); os.replace(tmp, FBXP)
cand = k1_fbx.batch_models(FBXP)[PID]; other = np.ones(len(base['corners']), bool); other[CI.ravel()] = False
assert cand['slots'] == PR['slots'] and np.array_equal(np.nonzero(cand['mat'] != base['mat'])[0], np.sort(BF)) and (cand['mat'][BF] == NEW).all()
assert np.array_equal(cand['V'], base['V']) and np.array_equal(cand['corners'], base['corners']) and np.array_equal(cand['N'], base['N']) and np.array_equal(cand['UV']['SourceProjection'], base['UV']['SourceProjection'])
assert np.array_equal(cand['UV']['UVMap'][other], base['UV']['UVMap'][other]) and np.array_equal(cand['UV']['UVMap'][CI.ravel()], UVN.reshape(-1, 2))
counts = lambda mm: {s: int((mm['mat'] == i).sum()) for i, s in enumerate(mm['slots'])}
LOG['fbx'] = {'path': 'fbx/%s.fbx' % PID, 'sha256': sha(FBXP), 'bytes': os.path.getsize(FBXP), 'triangles': int(len(cand['starts'])), 'slots': cand['slots'], 'newMaterialId': uid, 'writerReproducesBase': True,
              'slotCounts': {'base': counts(base), 'candidate': counts(cand)}, 'uvEntries': {'base': int(n0), 'added': len(add)}}
# ---------------------------------------------------------------- data for the bake, the composer, the preview and the package
np.savez_compressed(os.path.join(OUT, 'data', 'atlas.npz'), **{PID + '__uv': UVN, PID + '__pos': UE, PID + '__n': FN * FL, PID + '__role': ROLE, PID + '__tri': BF, PID + '__chart': CH})
idn = {'part': PID, 'contract': PR['contract'], 'base': {'path': PR['base']['fbx'], 'sha256': PR['base']['sha256']}, 'scope': {'path': PR['scope']['path'], 'sha256': PR['scope']['sha256'], 'mappingSha256': MAPSHA},
       'candidate': {'path': 'fbx/%s.fbx' % PID, 'sha256': LOG['fbx']['sha256']}}
json.dump(dict(idn, rule='sourceFace = polygon index of batch_013.fbx part_02484; baseTriangle = polygon index of the base FBX and of this candidate (the polygon order is unchanged); '
                         'role = what the texture paints there; zone = the params zone it lies in (null = field); chart = its UV0 island',
               slotBefore={'index': 1, 'name': 'mat_0239'}, slotAfter={'index': NEW, 'name': PR['newSlot']}, columns=['sourceFace', 'baseTriangle', 'slotBefore', 'slotAfter', 'role', 'zone', 'chart'],
               faces=[[int(s), int(b), 'mat_0239', PR['newSlot'], ROLEORDER[r], (ZN['boxes'][z]['name'] if z >= 0 else None), int(c)] for s, b, r, z, c in zip(SEL, BF, ROLE, ZONE, CH)]),
          open(os.path.join(OUT, 'data', 'face-map.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False)
json.dump({'page': S, 'scalePxPerCm': SCALE, 'gapPx': GAP, 'borderPx': BORDER, 'rule': 'boxPx = left, top, width, height of the chart on the page (x right, y down)', 'charts': charts},
          open(os.path.join(OUT, 'data', 'uv-islands.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
MK = PR['material']['key']; SM = dict(PR['installedMaterials']); SM[PR['newSlot']] = MK
json.dump({'attempt': PR['attempt'], 'parts': {PID: {'fbx': 'fbx/%s.fbx' % PID, 'slotMaterials': SM, 'roles': 'data/face-map.json'}},
           'materials': {MK: {'instance': PR['material']['instance'], 'parent': PR['material']['parent'], 'bc': 'textures/' + PR['material']['bc'], 'orm': 'textures/' + PR['material']['orm']}}},
          open(os.path.join(OUT, 'data', 'candidate.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
LOG['seconds'] = round(time.time() - T0, 1); json.dump(LOG, open(os.path.join(OUT, 'data', 'build-log.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('K10_BUILD_OK', json.dumps({k: LOG[k] for k in ('roles', 'atlas', 'fbx')}, ensure_ascii=False)[:1900])
for c in charts: print('K10_CHART', json.dumps(c))
