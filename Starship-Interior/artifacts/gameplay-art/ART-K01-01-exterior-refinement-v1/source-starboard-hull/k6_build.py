# ART-K01-01 starboard fore hull (Claude, MAIN416): material-only candidate of Hull_Main (part_02484). numpy only, no Blender, no re-export.
# The base is the installed port-sample FBX (candidate-port-section-p0/fbx/part_02484.fbx). MAIN416 allows no change of vertices, topology,
# normals, tangents, outline or origin, so the file is edited as a node tree (k6_fbxio) and only these properties are replaced:
#   - LayerElementMaterial.Materials: the selected triangles take the new fifth slot index;
#   - LayerElementUV 'UVMap': UV gets the new atlas coordinates appended (old entries and their indices stay), UVIndex of the selected corners
#     points at them; 'SourceProjection' (UV1) is not touched;
#   - Objects: one Material record for the new slot (a copy of the mat_k01port record with its own id and name), Connections: that material to
#     the model, after the four existing ones (= slot order), Definitions: the two object counts.
# Every other record - Vertices, PolygonVertexIndex, Edges, Normals / NormalsIndex, both Tangent and Binormal layers, the model, the settings -
# keeps its original bytes. The tangent layers are therefore the base ones: on the selected faces they still describe the old UV0 (the parent
# material M_K01_Surface has no normal input, so nothing reads them; noted in the README).
# SELECTION: prep-starboard-hull faceLists.proposedFore (598 polygon indices of batch_013.fbx part_02484), matched onto the base triangles by
# their three positions and required to carry the same corner order, normals, UV0, UV1 and slot as the source.
# ATLAS: charts by face direction (the smart-project rule: a new direction for the face furthest from all directions until every face is within
# angleDeg), split into edge-connected pieces, projected flat (u = ship forward, v = up for side charts), one scale for all charts, boxes shelf
# packed with gapPx between them and borderPx to the page edge. Deterministic: the same inputs give the same UVs.
# Usage: python k6_build.py <游戏 root> <source dir> <params json> <out dir>
import sys, os, json, hashlib, math, time
import numpy as np
G, SRC, PARAMS, OUT = sys.argv[1:5]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx, k6_fbxio as fx
T0 = time.time(); PR = json.load(open(PARAMS, encoding='utf-8')); PID = PR['part']
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
for d in ('fbx', 'data', 'textures'): os.makedirs(os.path.join(OUT, d), exist_ok=True)
CON = json.load(open(gp(PR['contract']), encoding='utf-8')); BASEP = gp(PR['base']['fbx']); SCOPEP = gp(PR['scope']['path'])
assert sha(BASEP) == PR['base']['sha256'] == CON['baseFbx']['sha256'], 'base FBX is not the contract file'
assert sha(SCOPEP) == PR['scope']['sha256'] == CON['sourceScope']['sha256'], 'scope table is not the contract file'
assert PR['slots'] == CON['slots'] and PR['newSlot'] == CON['slots'][-1] and PR['material']['instance'] == CON['newMaterial'] and PR['material']['parent'] == CON['parent']
SCOPE = json.load(open(SCOPEP, encoding='utf-8')); SEL = sorted(SCOPE['faceLists'][PR['scope']['selection']])
assert SEL == sorted(CON['sourceScope']['sourceFaceIds']) and len(SEL) == len(set(SEL)) == 598, 'selection differs from the contract list'
MAN = json.load(open(gp('Starship-Unreal-Lab/SourceData/import-manifest.json'), encoding='utf-8')); PART = {p['id']: p for p in MAN['parts']}[PID]; ORG = np.array(PART['origin'], float)
LOOK = json.load(open(os.path.join(SRC, 'k6_look.json'), encoding='utf-8')); ROLEORDER = LOOK['roleOrder']
src = k1_fbx.batch_models(gp(PR['source']['fbx']), wanted={PID})[PID]; base = k1_fbx.batch_models(BASEP)[PID]
assert base['slots'] == PR['slots'][:4] and (base['sizes'] == 3).all() and (src['sizes'] == 3).all() and len(base['starts']) == CON['triangles']
LOG = {'attempt': PR['attempt'], 'part': PID, 'base': {'path': PR['base']['fbx'], 'sha256': PR['base']['sha256'], 'triangles': int(len(base['starts']))}}
# ---------------------------------------------------------------- selected source faces -> base triangles (same corners, bit for bit)
def tri_pos(mm): return mm['V'][mm['corners'][mm['starts'][:, None] + np.arange(3)[None, :]]]
def keys(T): return [tuple(sorted(tuple(np.round(v / 1e-5).astype(np.int64)) for v in t)) for t in T]
KB = {}
for i, k in enumerate(keys(tri_pos(base))): KB.setdefault(k, []).append(i)
DEV = {'position': 0.0, 'normal': 0.0, 'uv0': 0.0, 'uv1': 0.0}; F32 = 2e-6                                          # the base went through Blender's float32 mesh once
def to_base(ids):
    out = []
    for sf, k in zip(ids, keys(tri_pos(src)[ids])):
        c = KB.get(k, []); assert len(c) == 1, ('source face without exactly one base triangle', int(sf), len(c)); bf = c[0]
        cs = src['starts'][sf] + np.arange(3); cb = base['starts'][bf] + np.arange(3)
        d = {'position': np.abs(src['V'][src['corners'][cs]] - base['V'][base['corners'][cb]]).max(), 'normal': np.abs(src['N'][cs] - base['N'][cb]).max(),
             'uv0': np.abs(src['UV']['UVMap'][cs] - base['UV']['UVMap'][cb]).max(), 'uv1': np.abs(src['UV']['SourceProjection'][cs] - base['UV']['SourceProjection'][cb]).max()}
        assert max(d.values()) < F32 and src['slots'][src['mat'][sf]] == base['slots'][base['mat'][bf]], ('base triangle differs from its source face', int(sf), int(bf), d)
        for q in d: DEV[q] = max(DEV[q], float(d[q]))
        out.append(bf)
    return np.array(out, np.int64)
BF = to_base(np.array(SEL)); assert len(set(BF.tolist())) == len(BF)
ROLE = np.array([ROLEORDER.index(PR['roles'][base['slots'][base['mat'][f]]]) for f in BF], np.int32)             # KeyError = a selected face on an unexpected slot
LOG['selection'] = {'sourceFaces': len(SEL), 'baseTriangles': int(len(BF)),
                    'sameAsSource': 'every selected source face has exactly one base triangle with the same corner order and slot; positions, normals, UV0 and UV1 agree within float32 rounding',
                    'maxDeviationFromSource': {q: float('%.3g' % v) for q, v in DEV.items()}, 'tolerance': F32,
                    'bySlot': {s: int((base['mat'][BF] == i).sum()) for i, s in enumerate(base['slots']) if (base['mat'][BF] == i).any()}}
# ---------------------------------------------------------------- charts (file frame: metres, x forward, -y starboard, z up; right-handed, outward = +cross)
CI = base['starts'][BF][:, None] + np.arange(3)[None, :]; VI = base['corners'][CI]; P = base['V'][VI]                # (n, 3) corner / vertex indices, (n, 3, 3) positions
cr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); A = np.linalg.norm(cr, axis=1) / 2 * 1e4                         # cm2
cn = base['N'][CI].mean(1); cn /= np.maximum(np.linalg.norm(cn, axis=1, keepdims=True), 1e-12)
FN = np.where((A > 1e-4)[:, None], cr / np.maximum(np.linalg.norm(cr, axis=1, keepdims=True), 1e-18), cn)             # a sliver takes its corner normals
lim = math.cos(math.radians(PR['atlas']['angleDeg'])); half = math.cos(math.radians(PR['atlas']['angleDeg'] / 2)); DIR = []; seed = int(np.argmax(A))
while True:
    g = FN @ FN[seed] >= half; v = (FN[g] * np.maximum(A[g], 1e-6)[:, None]).sum(0); DIR.append(v / np.linalg.norm(v))
    best = (FN @ np.array(DIR).T).max(1); worst = int(np.argmin(best))
    if best[worst] >= lim - 1e-9: break
    seed = worst
DIR = np.array(DIR); GRP = np.argmax(FN @ DIR.T, axis=1)
wid = {}; W = np.zeros_like(VI)
for f in range(len(BF)):
    for c in range(3): W[f, c] = wid.setdefault(tuple(np.round(P[f, c] / 1e-5).astype(np.int64)), len(wid))
par = list(range(len(BF)))
def root(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
own = {}
for f in range(len(BF)):
    for c in range(3):
        e = (int(GRP[f]),) + tuple(sorted((int(W[f, c]), int(W[f, (c + 1) % 3]))))
        if e in own: par[root(f)] = root(own[e])
        else: own[e] = f
R = np.array([root(f) for f in range(len(BF))]); order = sorted(set(R.tolist()), key=lambda r: (-A[R == r].sum(), int(BF[R == r].min())))
CH = np.array([order.index(r) for r in R])                                                                            # chart id, largest area first
FWD = np.array([1.0, 0.0, 0.0]); UP = np.array([0.0, 0.0, 1.0]); Q = np.zeros((len(BF), 3, 2)); charts = []
def cross2(a, b): return a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]
for k in range(len(order)):
    m = CH == k; n = DIR[GRP[m][0]]; u = FWD - (FWD @ n) * n
    if np.linalg.norm(u) < 0.3: u = UP - (UP @ n) * n                                                                 # a chart facing the bow / stern: v would not be defined by 'forward'
    u /= np.linalg.norm(u); v = np.cross(n, u); q = np.stack([P[m] @ u, P[m] @ v], -1) * 100.0                        # cm in the chart plane; (u, v, n) right-handed
    sa = cross2(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]) / 2; assert (sa[A[m] > 1e-4] > 0).all(), ('chart %d folds over in its projection' % k)
    lo = q.reshape(-1, 2).min(0); w0, h0 = q.reshape(-1, 2).max(0) - lo; best = None; pts = q.reshape(-1, 2)
    for a, b in zip(q[:, [0, 1, 2]].reshape(-1, 2), q[:, [1, 2, 0]].reshape(-1, 2)):                                  # the smallest box over every edge direction
        d = b - a
        if d @ d < 1e-8: continue
        t = math.atan2(d[1], d[0]); c, s_ = math.cos(-t), math.sin(-t); r = pts @ np.array([[c, s_], [-s_, c]]); e = r.max(0) - r.min(0)
        if e[0] * e[1] < PR['atlas']['turnIfBoxBelow'] * w0 * h0 and (best is None or e[0] * e[1] < best[0] - 1e-9): best = (e[0] * e[1], -t)
    turn = best[1] if best else 0.0
    if best: c, s_ = math.cos(turn), math.sin(turn); q = q @ np.array([[c, s_], [-s_, c]])                           # a lone thin triangle lies along its long edge (a rotation: winding kept)
    lo = q.reshape(-1, 2).min(0); q = q - lo; w, h = q.reshape(-1, 2).max(0); rot = bool(h > w)
    if rot: q = np.stack([h - q[..., 1], q[..., 0]], -1); w, h = h, w                                                 # quarter turn (keeps the winding): the long side lies along the shelf
    assert (cross2(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])[A[m] > 1e-4] > 0).all()
    Q[m] = q; charts.append({'id': k, 'faces': int(m.sum()), 'areaCm2': round(float(A[m].sum()), 1), 'projectedCm2': round(float(np.abs(sa).sum()), 1), 'sizeCm': [round(float(w), 2), round(float(h), 2)],
                             'turnDeg': round(math.degrees(turn), 2), 'quarterTurn': rot, 'directionUe': [round(float(n[0]), 4), round(float(-n[1]), 4), round(float(n[2]), 4)],
                             'maxAngleDeg': round(float(np.degrees(np.arccos(np.clip((FN[m] @ n).min(), -1, 1)))), 1)})
S = PR['atlas']['size']; GAP = PR['atlas']['gapPx']; BORDER = PR['atlas']['borderPx']; INNER = S - 2 * BORDER
def shelves(s):
    """boxes (chart size * s + GAP) by falling height into rows of the inner page, each into the first row with room; -> box positions or None"""
    idx = sorted(range(len(charts)), key=lambda i: (-charts[i]['sizeCm'][1], -charts[i]['sizeCm'][0], i)); rows = []; pos = {}
    for i in idx:
        w = charts[i]['sizeCm'][0] * s + GAP; h = charts[i]['sizeCm'][1] * s + GAP
        if w > INNER + GAP: return None
        r = next((r for r in rows if r[2] + w <= INNER + GAP), None)
        if r is None: r = [sum(q_[1] for q_ in rows), h, 0.0]; rows.append(r)
        pos[i] = (r[2], r[0]); r[2] += w
    return pos if sum(q_[1] for q_ in rows) <= INNER + GAP else None
lo_s, hi_s = 0.01, 50.0
for _ in range(60):
    mid = (lo_s + hi_s) / 2
    if shelves(mid) is None: hi_s = mid
    else: lo_s = mid
SCALE = math.floor(lo_s * 1000) / 1000; POS = shelves(SCALE); assert POS is not None
UVPX = np.zeros_like(Q)
for k in range(len(charts)):
    m = CH == k; UVPX[m] = Q[m] * SCALE + np.array(POS[k]) + BORDER; charts[k]['boxPx'] = [round(POS[k][0] + BORDER, 2), round(POS[k][1] + BORDER, 2), round(charts[k]['sizeCm'][0] * SCALE, 2), round(charts[k]['sizeCm'][1] * SCALE, 2)]
assert UVPX.min() >= BORDER - 1e-6 and UVPX.max() <= S - BORDER + 1e-6
UVN = np.stack([UVPX[..., 0] / S, 1.0 - UVPX[..., 1] / S], -1).astype(np.float32).astype(np.float64)                  # page: x right, y down from the top (as the composer reads it)
dens = (np.abs(cross2(UVPX[:, 1] - UVPX[:, 0], UVPX[:, 2] - UVPX[:, 0])) / 2) / np.maximum(A, 1e-9); ok = A > 1.0
LOG['atlas'] = {'size': S, 'charts': len(charts), 'directions': len(DIR), 'scalePxPerCm': SCALE, 'boxFill': round(float(sum(c['boxPx'][2] * c['boxPx'][3] for c in charts) / S ** 2), 4),
                'texelDensityPx2PerCm2': {'areaWeightedMean': round(float((dens[ok] * A[ok]).sum() / A[ok].sum()), 3), 'min': round(float(dens[ok].min()), 3), 'max': round(float(dens[ok].max()), 3)},
                'portPagePx2PerCm2': SCOPE['texelDensity']['portHullRegion']['texelsPerCm2']}
# ---------------------------------------------------------------- the FBX: base tree, three array properties, one material record
doc = fx.read(BASEP); assert fx.write_bytes(doc) == doc['bytes'], 'writer does not reproduce the base file'
objs = next(n for n in doc['top'] if n.name == 'Objects'); geo = objs.one('Geometry'); model = objs.one('Model'); defs = next(n for n in doc['top'] if n.name == 'Definitions')
conn = next(n for n in doc['top'] if n.name == 'Connections'); mats = objs.find('Material'); assert [fx.value(m.props[1]).split(b'\x00')[0].decode() for m in mats] == base['slots']
lm = geo.one('LayerElementMaterial'); arr = fx.value(lm.one('Materials').props[0]); assert fx.value(lm.one('MappingInformationType').props[0]) == b'ByPolygon' and len(arr) == len(base['starts'])
NEW = len(mats); assert set(arr[BF].tolist()) <= {0, 1}; arr2 = arr.copy(); arr2[BF] = NEW; lm.one('Materials').props[0] = fx.array('i', arr2)
uvl = next(l for l in geo.find('LayerElementUV') if fx.value(l.one('Name').props[0]) == b'UVMap')
assert fx.value(uvl.one('MappingInformationType').props[0]) == b'ByPolygonVertex' and fx.value(uvl.one('ReferenceInformationType').props[0]) == b'IndexToDirect'
uv = fx.value(uvl.one('UV').props[0]); uvi = fx.value(uvl.one('UVIndex').props[0]); n0 = len(uv) // 2; assert len(uvi) == len(base['corners'])
ent = {}; add = []; uvi2 = uvi.copy()
for f in range(len(BF)):
    for c in range(3):
        key = (int(CH[f]), int(VI[f, c]))                                                                             # one UV per base vertex inside a chart: the chart stays joined
        if key not in ent: ent[key] = n0 + len(add); add.append(UVN[f, c])
        else: assert np.array_equal(UVN[f, c], np.asarray(add[ent[key] - n0])), 'one vertex, two coordinates inside a chart'
        uvi2[CI[f, c]] = ent[key]
uvl.one('UV').props[0] = fx.array('d', np.concatenate([uv, np.asarray(add).ravel()])); uvl.one('UVIndex').props[0] = fx.array('i', uvi2)
ids = {fx.value(n.props[0]) for n in objs.kids}; uid = int.from_bytes(hashlib.sha256(PR['newSlot'].encode()).digest()[:4], 'little') & 0x3FFFFFFF
while uid in ids or uid == 0: uid += 1
nm = fx.clone(mats[-1]); nm.props[0] = fx.scalar('L', uid); nm.props[1] = fx.string(PR['newSlot'].encode() + b'\x00\x01Material')
objs.kids.insert(objs.kids.index(mats[-1]) + 1, nm)
last = [c for c in conn.find('C') if fx.value(c.props[1]) == fx.value(mats[-1].props[0])]; assert len(last) == 1 and conn.kids[-1] is last[0]
nc = fx.clone(last[0]); nc.props[1] = fx.scalar('L', uid); assert fx.value(nc.props[2]) == fx.value(model.props[0]); conn.kids.append(nc)
cnt = defs.one('Count'); cnt.props[0] = fx.scalar('I', fx.value(cnt.props[0]) + 1)
mt = next(o for o in defs.find('ObjectType') if fx.value(o.props[0]) == b'Material'); mc = mt.one('Count'); assert fx.value(mc.props[0]) == NEW; mc.props[0] = fx.scalar('I', NEW + 1)
FBXP = os.path.join(OUT, 'fbx', PID + '.fbx'); open(FBXP, 'wb').write(fx.write_bytes(doc))
cand = k1_fbx.batch_models(FBXP)[PID]; assert cand['slots'] == PR['slots'] and np.array_equal(cand['UV']['UVMap'][CI.ravel()], UVN.reshape(-1, 2))
LOG['fbx'] = {'path': 'fbx/%s.fbx' % PID, 'sha256': sha(FBXP), 'bytes': os.path.getsize(FBXP), 'triangles': int(len(cand['starts'])), 'slots': cand['slots'], 'newMaterialId': uid,
              'uvEntries': {'base': int(n0), 'added': len(add)}, 'writerReproducesBase': True}
# ---------------------------------------------------------------- data for the bake, the composer and the package
UE = lambda p: p * np.array([100.0, -100.0, 100.0]) + ORG
np.savez_compressed(os.path.join(OUT, 'data', 'atlas.npz'), **{PID + '__uv': UVN, PID + '__pos': UE(P), PID + '__n': FN * np.array([1.0, -1.0, 1.0]), PID + '__role': ROLE,
                                                               PID + '__tri': BF, PID + '__chart': CH})
json.dump({'rule': 'source face = polygon index of batch_013.fbx part_02484 (prep-starboard-hull faceLists.proposedFore); triangle = polygon index of the base FBX and of this '
                   'candidate (the polygon order is unchanged); role = what the texture paints there; chart = its UV0 island',
           'part': PID, 'slot': PR['newSlot'], 'slotIndex': NEW, 'columns': ['sourceFace', 'triangle', 'baseSlot', 'role', 'chart'],
           'faces': [[int(s), int(b), base['slots'][base['mat'][b]], ROLEORDER[r], int(c)] for s, b, r, c in zip(SEL, BF, ROLE, CH)]},
          open(os.path.join(OUT, 'data', 'face-map.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False)
json.dump({'page': S, 'scalePxPerCm': SCALE, 'gapPx': GAP, 'borderPx': BORDER, 'rule': 'boxPx = left, top, width, height of the chart on the page (x right, y down)', 'charts': charts},
          open(os.path.join(OUT, 'data', 'uv-islands.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
MK = PR['material']['key']; SM = dict(PR['installedMaterials']); SM[PR['newSlot']] = MK
json.dump({'attempt': PR['attempt'], 'parts': {PID: {'fbx': 'fbx/%s.fbx' % PID, 'slotMaterials': SM, 'roles': 'data/face-map.json'}},
           'materials': {MK: {'instance': PR['material']['instance'], 'parent': PR['material']['parent'], 'bc': 'textures/' + PR['material']['bc'], 'orm': 'textures/' + PR['material']['orm']}}},
          open(os.path.join(OUT, 'data', 'candidate.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
LOG['seconds'] = round(time.time() - T0, 1); json.dump(LOG, open(os.path.join(OUT, 'data', 'build-log.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('K6_BUILD_OK', json.dumps({k: LOG[k] for k in ('selection', 'atlas', 'fbx')})[:1500])
for c in charts: print('K6_CHART', json.dumps(c))
