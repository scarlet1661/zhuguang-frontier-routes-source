# ART-K01-01 top aft T2 (Claude, MAIN421): the read-only CPU report of the candidate, with the backup boundary / UV evidence. numpy only.
# It does not trust the build: the base FBX and the candidate FBX are read again, raw (every record's bytes, k6_fbxio) and decoded (k1_fbx), and
# compared against the contract lists. The boundary part walks the edges of the selected faces in the candidate itself and names what lies across
# each border; it reuses the frozen prep table for the group names and for the old numbers, it does not scan the ship again.
# It needs only this folder (fbx/, data/), the scripts beside it and the frozen files the contract names - no work cache.
# Usage: python k9_check.py <游戏 root> <dir with fbx/ and data/> [--no-write]      (--no-write: print only, e.g. on the frozen package)
import sys, os, json, hashlib
import numpy as np
G, OUT = sys.argv[1:3]; WRITE = '--no-write' not in sys.argv; SRC = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx, k6_fbxio as fx
PR = json.load(open(os.path.join(SRC, 'k9_params.json'), encoding='utf-8')); PID = PR['part']; S = PR['page']['size']
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
def jl(p): return json.load(open(p, encoding='utf-8'))
C = []
def add(name, ok, detail=None):
    C.append({'check': name, 'pass': bool(ok), 'detail': detail}); print(('PASS ' if ok else 'FAIL ') + name, '' if detail is None else json.dumps(detail, ensure_ascii=False)[:420])
CONP = gp(PR['contract']['path']); CON = jl(CONP); M = CON['material']; U = M['uv0']; BASEP = gp(PR['base']['fbx']); CANDP = os.path.join(OUT, 'fbx', PID + '.fbx'); SCOPE = jl(gp(PR['scope']['path']))
FM = jl(os.path.join(OUT, 'data', 'face-map.json')); D = jl(os.path.join(OUT, 'data', 'delta.json')); TRI = np.array(CON['sourceScope']['baseTriangleIds'], np.int64); TS, OS = M['targetSlotIndex'], M['oldSelectedSlotIndex']
BLOCK = PR['scope']['selector'].split('.')[1]; NS = CON['sourceScope']['count']
# ---------------------------------------------------------------- A identities
rows = SCOPE['blockFaces'][BLOCK]; mapsha = hashlib.sha256(json.dumps(rows, separators=(',', ':'), ensure_ascii=False).encode('utf-8')).hexdigest()
add('contract, base FBX, scope table, face mapping, source batch and both reused pages have the SHA the contract names',
    sha(CONP) == PR['contract']['sha256'] == FM['contract']['sha256'] == D['contract']['sha256'] and sha(BASEP) == CON['baseFbx']['sha256'] == FM['base']['sha256'] and sha(gp(PR['scope']['path'])) == CON['scopePackage']['scopeSha256']
    and mapsha == CON['sourceScope']['mappingSha256'] and sha(gp(PR['source']['fbx'])) == PR['source']['sha256'] and [sha(gp(t['sourcePath'])) for t in M['reuseTextures']] == [t['sha256'] for t in M['reuseTextures']],
    {'contract': sha(CONP)[:12], 'base': sha(BASEP)[:12], 'scope': sha(gp(PR['scope']['path']))[:12], 'mapping': mapsha[:12], 'candidate': sha(CANDP)[:12]})
add('face map = the contract lists = prep blockFaces.%s: %d source faces on %d base triangles, each once' % (BLOCK, NS, NS), [r[0] for r in FM['faces']] == CON['sourceScope']['sourceFaceIds'] and [r[1] for r in FM['faces']] == TRI.tolist()
    and [[r[0], r[1]] for r in rows] == [[r[0], r[1]] for r in FM['faces']] and len(set(TRI.tolist())) == NS == len(FM['faces']) and sha(CANDP) == FM['candidate']['sha256'] == D['candidate']['sha256'],
    {'faces': len(FM['faces']), 'sourceRange': [min(r[0] for r in FM['faces']), max(r[0] for r in FM['faces'])], 'triangleRange': [int(TRI.min()), int(TRI.max())]})
# ---------------------------------------------------------------- B raw records
da, db = fx.read(BASEP), fx.read(CANDP); wa, wb = list(fx.walk(da['top'])), list(fx.walk(db['top']))
same_tree = [p for p, n in wa] == [p for p, n in wb] and all(len(a.props) == len(b.props) and a.sentinel == b.sentinel for (p, a), (q, b) in zip(wa, wb))
diff = [(p, i) for (p, a), (q, b) in zip(wa, wb) for i in range(min(len(a.props), len(b.props))) if a.props[i] != b.props[i]] if same_tree else None
def lname(path):                                                                                                # the Name of the layer element a record sits in
    par = path.rsplit('/', 1)[0]; n = next(n for p, n in wb if p == par); k = n.find('Name'); return fx.value(k[0].props[0]).decode() if k else ''
names = sorted('%s%s' % (p.rsplit('/', 2)[-2].split('[')[0] + ' ' + repr(lname(p)) + ' / ' if 'LayerElement' in p else '', p.rsplit('/', 1)[-1].split('[')[0]) for p, i in (diff or []))
want = sorted(["LayerElementMaterial '' / Materials", "LayerElementUV 'UVMap' / UV", "LayerElementUV 'UVMap' / UVIndex"])
add('same record tree; exactly three properties differ from the base: material indices, UV0 table, UV0 indices', same_tree and names == want, {'records': len(wb), 'differing': names})
GEO = ['Vertices', 'PolygonVertexIndex', 'Edges', 'Normals', 'NormalsIndex', 'Tangents', 'Binormals']; kept = []
for (p, a), (q, b) in zip(wa, wb):
    leaf = p.rsplit('/', 1)[-1].split('[')[0]
    if leaf in GEO or (leaf in ('UV', 'UVIndex') and lname(p) == 'SourceProjection'): kept.append(['%s%s' % (leaf, (' ' + repr(lname(p))) if 'LayerElement' in p else ''), a.props == b.props, hashlib.sha256(b''.join(b.props)).hexdigest()[:12]])
add('geometry arrays keep the base bytes: vertices, polygons, edges, normals + index, both tangent and both binormal layers, UV1 + index', len(kept) == 11 and all(k[1] for k in kept), kept)
top = lambda d, n: next(x for x in d['top'] if x.name == n)
def blob(n): return b''.join(n.props) + b''.join(blob(k) for k in n.kids)
objs_a, objs_b = top(da, 'Objects'), top(db, 'Objects')
add('header, footer id, settings, definitions, connections, the model and the five material records are byte-identical', da['bytes'][:27] == db['bytes'][:27] and da['footId'] == db['footId']
    and all(blob(top(da, n)) == blob(top(db, n)) for n in ('FBXHeaderExtension', 'GlobalSettings', 'Documents', 'References', 'Definitions', 'Connections') if any(x.name == n for x in da['top']))
    and blob(objs_a.one('Model')) == blob(objs_b.one('Model')) and [blob(m) for m in objs_a.find('Material')] == [blob(m) for m in objs_b.find('Material')] and len(objs_b.find('Material')) == 5,
    {'materials': [fx.value(m.props[1]).split(b'\x00')[0].decode() for m in objs_b.find('Material')], 'connections': len(top(db, 'Connections').kids), 'bytes': {'base': len(da['bytes']), 'candidate': len(db['bytes'])}})
# ---------------------------------------------------------------- C decoded arrays
A = k1_fbx.batch_models(BASEP)[PID]; B = k1_fbx.batch_models(CANDP)[PID]; nT = len(B['starts']); CI = B['starts'][TRI][:, None] + np.arange(3)[None, :]; other = np.ones(len(B['corners']), bool); other[CI.ravel()] = False
chg = np.nonzero(A['mat'] != B['mat'])[0]; cnt = lambda mm: {s: int((mm['mat'] == i).sum()) for i, s in enumerate(mm['slots'])}
add('%s triangles, five slots in the contract order; the material index differs on exactly the %d contract triangles, all from %s (%d) to %s (%d)' % (format(nT, ','), NS, M['oldSelectedSlot'], OS, M['targetSlot'], TS),
    nT == len(A['starts']) == CON['geometry']['triangles'] and B['slots'] == A['slots'] == M['slots'] and np.array_equal(chg, np.sort(TRI)) and (A['mat'][TRI] == OS).all() and (B['mat'][TRI] == TS).all(),
    {'changed': int(len(chg)), 'slotCounts': {'base': cnt(A), 'candidate': cnt(B)}})
ua, ub = A['UV']['UVMap'], B['UV']['UVMap']
add('UV0 of every unselected corner is bitwise the base value; UV1 of every corner is unchanged; positions, corner order and normals decode identically',
    np.array_equal(ua[other], ub[other]) and np.array_equal(A['UV']['SourceProjection'], B['UV']['SourceProjection']) and np.array_equal(A['V'], B['V']) and np.array_equal(A['corners'], B['corners']) and np.array_equal(A['N'], B['N'])
    and int((np.abs(ua[~other] - ub[~other]).max(1) > 0).sum()) == CI.size, {'unselectedCorners': int(other.sum()), 'selectedCornersChanged': int((np.abs(ua[~other] - ub[~other]).max(1) > 0).sum()), 'corners': int(len(other))})
uvl = lambda d: next(l for l in top(d, 'Objects').one('Geometry').find('LayerElementUV') if fx.value(l.one('Name').props[0]) == b'UVMap')
ra, rb = fx.value(uvl(da).one('UV').props[0]), fx.value(uvl(db).one('UV').props[0]); ia, ib = fx.value(uvl(da).one('UVIndex').props[0]), fx.value(uvl(db).one('UVIndex').props[0]); n0 = len(ra) // 2
add('old UV0 entries stay in place and in value (the 598 entries included); the new coordinates are appended; only the selected corners point at them',
    np.array_equal(ra, rb[:len(ra)]) and np.array_equal(ia[other], ib[other]) and (ib[~other] >= n0).all() and (ib[other] < n0).all(), {'entriesInBase': int(n0), 'entriesAdded': int(len(rb) // 2 - n0), 'cornersOnNewEntries': int((ib >= n0).sum())})
# groups of the frozen prep table (base triangle ids), every triangle in exactly one
SFB = np.array(SCOPE['mapping']['sourceFaceOfBaseTriangle'], np.int64); TOF = {int(s): t for t, s in enumerate(SFB) if s >= 0}; GRP = {}
for k, v in SCOPE['protectedSets'].items():
    if k != 'notProposed': GRP[k] = np.array(v['baseTriangles'], np.int64)
for k, v in SCOPE['protectedSets']['notProposed'].items(): GRP[k] = np.array([TOF[s] for s in v['sourceFaces']], np.int64)
for k, v in SCOPE['blockFaces'].items(): GRP[k] = np.array([r[1] for r in v], np.int64)
LAB = np.full(nT, '', object)
for k, v in GRP.items(): assert (LAB[v] == '').all(), k; LAB[v] = k
assert (LAB != '').all() and np.array_equal(np.sort(GRP[BLOCK]), np.sort(TRI))
P598 = np.array([r[1] for r in jl(gp(PR['pending598']['faceMap']))['faces']], np.int64); T1 = GRP['topFore']
assert sha(gp(PR['pending598']['faceMap'])) == PR['pending598']['sha256'] and np.array_equal(np.sort(P598), np.sort(GRP['occupiedStarboardFore']))
def unchanged(t): ci = (B['starts'][t][:, None] + np.arange(3)[None, :]).ravel(); return bool(np.array_equal(A['mat'][t], B['mat'][t]) and np.array_equal(ua[ci], ub[ci]) and np.array_equal(ia[ci], ib[ci]))
PROT = {k: v for k, v in GRP.items() if k != BLOCK}
add('every other group keeps material index, UV0 values and UV0 indices: installed port region, pending 598 (still on the fifth slot), top-fore 700 (baseline: still on mat_0239), mat_0241, door, pending 97, stern, aft side shell (visible and hidden), underside, small faces',
    all(unchanged(t) for t in PROT.values()) and (B['mat'][P598] == PR['pending598']['slotIndex']).all() and (B['mat'][T1] == OS).all() and not any(np.intersect1d(t, TRI).size for t in PROT.values())
    and sum(len(v) for v in PROT.values()) + NS == nT, {k: int(len(v)) for k, v in PROT.items()})
# the closed T1 candidate: none of its delta may be in this file (r1 contract)
T1C = k1_fbx.batch_models(gp(PR['closedTopFore']['fbx']))[PID]; assert sha(gp(PR['closedTopFore']['fbx'])) == PR['closedTopFore']['sha256']
t1ci = (B['starts'][T1][:, None] + np.arange(3)[None, :]).ravel(); t1uv = T1C['UV']['UVMap'][t1ci]
add('the closed top-fore T1 delta is not in this file: its 700 triangles are on mat_0239 with the base UV0, none of them carries a T1 coordinate, and the UV0 table holds only the base entries plus this island',
    (B['mat'][T1] == OS).all() and (T1C['mat'][T1] == TS).all() and np.array_equal(ub[t1ci], ua[t1ci]) and int((np.abs(ub[t1ci] - t1uv).max(1) < 1e-12).sum()) == 0 and n0 == D['uv0']['entriesInBase'] and len(rb) // 2 - n0 == D['uv0']['entriesAdded'] and CON['protected'].get('topFore700Baseline') is True,
    {'topForeTriangles': int(len(T1)), 'onSlot': M['oldSelectedSlot'], 'cornersEqualToT1Candidate': int((np.abs(ub[t1ci] - t1uv).max(1) < 1e-12).sum()), 'uvEntries': int(len(rb) // 2)})
# ---------------------------------------------------------------- D the island
uvs = ub[CI]; px = np.stack([uvs[..., 0] * S, (1.0 - uvs[..., 1]) * S], -1); E = U['usablePixelEdges']; CR = PR['page']['cleanRectPx']
box = [float(px[..., 0].min()), float(px[..., 1].min()), float(px[..., 0].max()), float(px[..., 1].max())]
ins = min(box[0] - CR['x'], CR['x'] + CR['w'] - box[2], box[1] - CR['y'], CR['y'] + CR['h'] - box[3])
add('every selected corner lies strictly inside the contract UV bounds; the island is at least 8 px inside the clean hullPaint rectangle',
    (uvs[..., 0] > U['uBounds'][0]).all() and (uvs[..., 0] < U['uBounds'][1]).all() and (uvs[..., 1] > U['vBounds'][0]).all() and (uvs[..., 1] < U['vBounds'][1]).all() and box[0] > E['x'][0] and box[2] < E['x'][1]
    and box[1] > E['y'][0] and box[3] < E['y'][1] and ins >= U['minimumInsetPx'], {'pagePixelBox': [round(x, 3) for x in box], 'contractEdges': E, 'minInsetToCleanRectanglePx': round(ins, 3)})
Pm = B['V'][B['corners'][CI]]; Pc = Pm * 100.0; key = lambda v: tuple(np.round(v / 1e-5).astype(np.int64)); edge = {}; par = list(range(len(TRI)))
def find(x):
    while par[x] != x: par[x] = par[par[x]]; x = par[x]
    return x
for f in range(len(TRI)):
    for c in range(3):
        a, b = key(Pm[f, c]), key(Pm[f, (c + 1) % 3]); edge.setdefault((min(a, b), max(a, b)), []).append((f, c))
seams = 0; shared = 0
for k, fs in edge.items():
    if len(fs) != 2: continue
    (f1, c1), (f2, c2) = fs; shared += 1; i1 = {int(ib[CI[f1, c1]]), int(ib[CI[f1, (c1 + 1) % 3]])}; i2 = {int(ib[CI[f2, c2]]), int(ib[CI[f2, (c2 + 1) % 3]])}
    if i1 != i2: seams += 1
    else: par[find(f1)] = find(f2)
islands = len({find(f) for f in range(len(TRI))})
add('one island: every edge two selected triangles share in space is shared in UV0 (same two entries), and all selected triangles are connected through such edges', seams == 0 and islands == 1, {'sharedEdges': shared, 'uvSeamsInside': seams, 'islands': islands})
X = Pc.reshape(-1, 3); Yp = px.reshape(-1, 2); Xc = X - X.mean(0); sol, *_ = np.linalg.lstsq(Xc, Yp - Yp.mean(0), rcond=None); L2 = sol.T; res = float(np.abs(Xc @ sol - (Yp - Yp.mean(0))).max())   # page px = L2 . cm
ru, rv = L2[0], -L2[1]; su, sv = float(np.linalg.norm(ru)), float(np.linalg.norm(rv)); cosuv = float(ru @ rv / (su * sv)); nn = np.cross(ru, rv); nn /= np.linalg.norm(nn)                  # U and V (page up) directions in space
cr = np.cross(Pc[:, 1] - Pc[:, 0], Pc[:, 2] - Pc[:, 0]); ar = np.linalg.norm(cr, axis=1) / 2; mean_n = cr.sum(0) / np.linalg.norm(cr.sum(0)); FLx = np.array([1.0, -1.0, 1.0]); isl = D['uv0']['island']
add('the island is one planar projection with one scale: an affine fit of space to page pixels leaves no residual, its two axes are equal in length and square to each other, its plane is the mean outward normal',
    res < 2e-3 and abs(su - sv) / su < 1e-5 and abs(cosuv) < 1e-6 and float(nn @ mean_n) > 1 - 1e-9 and abs(su - isl['scalePxPerCm']) < 1e-5,
    {'maxResidualPx': round(res, 6), 'scalePxPerCm': [round(su, 6), round(sv, 6)], 'axesCos': float('%.2g' % cosuv), 'uAxisUe': [round(float(x), 4) for x in ru / su * FLx], 'vAxisUe': [round(float(x), 4) for x in rv / sv * FLx],
     'normalUe': [round(float(x), 4) for x in nn * FLx], 'quarterTurn': isl['quarterTurn']})
det = (uvs[:, 1, 0] - uvs[:, 0, 0]) * (uvs[:, 2, 1] - uvs[:, 0, 1]) - (uvs[:, 2, 0] - uvs[:, 0, 0]) * (uvs[:, 1, 1] - uvs[:, 0, 1]); real = ar > 1e-3
SUBS = 16; gx = np.floor(box[0]) + (np.arange(int((np.ceil(box[2]) - np.floor(box[0])) * SUBS)) + 0.5) / SUBS; gy = np.floor(box[1]) + (np.arange(int((np.ceil(box[3]) - np.floor(box[1])) * SUBS)) + 0.5) / SUBS
hits = np.zeros((len(gy), len(gx)), np.int16)
for t in px:
    a, b, c = t; d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
    if abs(d) < 1e-12: continue
    i0, i1 = np.searchsorted(gx, t[:, 0].min()), np.searchsorted(gx, t[:, 0].max()); j0, j1 = np.searchsorted(gy, t[:, 1].min()), np.searchsorted(gy, t[:, 1].max())
    if i1 <= i0 or j1 <= j0: continue
    Xg, Yg = np.meshgrid(gx[i0:i1], gy[j0:j1]); w1 = ((Xg - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Yg - a[1])) / d; w2 = ((b[0] - a[0]) * (Yg - a[1]) - (Xg - a[0]) * (b[1] - a[1])) / d
    hits[j0:j1, i0:i1] += ((w1 > 1e-7) & (w2 > 1e-7) & (w1 + w2 < 1 - 1e-7)).astype(np.int16)
tri_area = float(np.abs((px[:, 1, 0] - px[:, 0, 0]) * (px[:, 2, 1] - px[:, 0, 1]) - (px[:, 2, 0] - px[:, 0, 0]) * (px[:, 1, 1] - px[:, 0, 1])).sum() / 2); cov = float((hits > 0).sum()) / SUBS ** 2
add('no mirrored face and no overlap inside this island (16 x 16 samples per pixel: no sample lies strictly inside two of its triangles)', (det[real] > 0).all() and int((hits > 1).sum()) == 0 and abs(cov - tri_area) / tri_area < 0.02,
    {'mirrored': int((det[real] <= 0).sum()), 'samplesInTwoTriangles': int((hits > 1).sum()), 'sumOfTriangleAreasPx2': round(tri_area, 2), 'coveredAreaPx2': round(cov, 2)})
# ---------------------------------------------------------------- E reuse, no new resource
INST = k1_fbx.batch_models(gp(PR['installedHull']['fbx']))[PID]; assert sha(gp(PR['installedHull']['fbx'])) == PR['installedHull']['sha256']
di = np.nonzero(INST['mat'] != B['mat'])[0]
add('against the installed four-slot hull: same vertices, corners and normals; the material index differs only on the pending 598 and these %d (the installed port work is kept, nothing is rolled back)' % NS,
    np.array_equal(INST['V'], B['V']) and np.array_equal(INST['corners'], B['corners']) and np.array_equal(INST['N'], B['N']) and np.array_equal(di, np.sort(np.concatenate([P598, TRI]))) and INST['slots'] == B['slots'][:4],
    {'trianglesDifferingFromInstalled': int(len(di)), 'installedSlots': INST['slots']})
files = sorted(os.path.relpath(os.path.join(d, f), OUT).replace(os.sep, '/') for d, _, fs in os.walk(OUT) for f in fs); img = [f for f in files if f.lower().rsplit('.', 1)[-1] in ('png', 'jpg', 'jpeg', 'tga', 'exr', 'tif', 'tiff', 'bmp', 'dds', 'uasset')]
add('no texture, image or engine asset in the delivery: the two pages are referenced by path and SHA only; no new slot, material record or connection', not img and len(objs_b.find('Material')) == len(objs_a.find('Material'))
    and M['newSlots'] == M['newTextures'] == M['newMaterialInstances'] == 0 == D['material']['newSlots'] == D['material']['newTextures'], {'images': img, 'reused': [t['asset'] for t in M['reuseTextures']], 'instance': M['materialInstance']})
# ---------------------------------------------------------------- F backup: borders of the selected faces in the candidate, and what is left unpainted beside them
PA = B['V'][B['corners'][B['starts'][:, None] + np.arange(3)[None, :]]]; AREA = np.linalg.norm(np.cross(PA[:, 1] - PA[:, 0], PA[:, 2] - PA[:, 0]), axis=1) / 2 * 1e4       # cm2, every triangle
EA = {}
for f in range(nT):
    for c in range(3):
        a, b = key(PA[f, c]), key(PA[f, (c + 1) % 3]); EA.setdefault((min(a, b), max(a, b)), []).append(f)
def elen(k): return float(np.linalg.norm((np.array(k[0]) - np.array(k[1])) * 1e-5)) * 100.0
SELM = np.zeros(nT, bool); SELM[TRI] = True; K01 = set(i for i, s in enumerate(B['slots']) if s.startswith('mat_k01')); border = {}; openlen = 0.0
for k, fs in EA.items():
    ins_ = [f for f in fs if SELM[f]]
    if not ins_: continue
    if len(fs) == 1: openlen += elen(k)
    for f in fs:
        if not SELM[f]: e = border.setdefault(LAB[f], {'lengthCm': 0.0, 'slots': {}}); e['lengthCm'] += elen(k); s = B['slots'][B['mat'][f]]; e['slots'][s] = e['slots'].get(s, 0.0) + elen(k)
prep = SCOPE['blocks'][BLOCK]['borders3dCm']; BORD = []
for g, e in sorted(border.items(), key=lambda kv: -kv[1]['lengthCm']):
    painted = sum(v for s, v in e['slots'].items() if s.startswith('mat_k01'))
    BORD.append({'neighbour': g, 'lengthCm': round(e['lengthCm']), 'prepLengthCm': prep.get(g), 'neighbourSlotsCm': {s: round(v) for s, v in sorted(e['slots'].items())},
                 'acrossTheBorder': 'corner contact only, no shared length' if e['lengthCm'] < 0.5 else ('same K01 paint' if painted >= e['lengthCm'] - 0.5 else ('original material' if painted < 0.5 else 'mixed')),
                 'neighbourChangedByThisCandidate': False})
add('borders of the %d faces re-measured on the candidate: the same neighbours and lengths as the frozen prep table, no open edge, and no neighbour face changed' % NS,
    {b['neighbour']: b['lengthCm'] for b in BORD if b['lengthCm'] > 0} == {k: v for k, v in prep.items() if v > 0} and openlen < 0.5 and all(unchanged(GRP[b['neighbour']]) for b in BORD), [[b['neighbour'], b['lengthCm'], b['acrossTheBorder']] for b in BORD])
# faces still on the original paint slot next to the selection: connected sets, and whether any is closed in by K01 paint (a new white patch)
ORG = np.array({p['id']: p for p in jl(gp('Starship-Unreal-Lab/SourceData/import-manifest.json'))['parts']}[PID]['origin'], float)
WH = B['mat'] == OS; touch = set()
for k, fs in EA.items():
    if any(SELM[f] for f in fs):
        for f in fs:
            if WH[f]: touch.add(f)
nbw = {}
for k, fs in EA.items():
    q = [f for f in fs if WH[f]]
    for i in q:
        for j in q:
            if i != j: nbw.setdefault(i, set()).add(j)
seen = set(); WCOMP = []
for f0 in sorted(touch):
    if f0 in seen: continue
    st = [f0]; seen.add(f0); comp = []
    while st:
        x = st.pop(); comp.append(x)
        for y in nbw.get(x, ()):
            if y not in seen: seen.add(y); st.append(y)
    cs = set(comp); tot = k01 = sel_ = 0.0; bys = {}
    for k, fs in EA.items():
        ins_ = [f for f in fs if f in cs]
        if not ins_ or len(ins_) == len(fs): continue
        for f in fs:
            if f not in cs:
                L = elen(k); tot += L; k01 += L if B['mat'][f] in K01 else 0.0; sel_ += L if SELM[f] else 0.0; s_ = B['slots'][B['mat'][f]] + (' (this selection)' if SELM[f] else ''); bys[s_] = bys.get(s_, 0.0) + L
    grp = {}
    for f in comp: grp[LAB[f]] = grp.get(LAB[f], 0) + 1
    Vc = PA[comp].reshape(-1, 3) * 100.0 * np.array([1.0, -1.0, 1.0]) + ORG
    WCOMP.append({'faces': len(comp), 'areaCm2': round(float(AREA[comp].sum()), 1), 'areaM2': round(float(AREA[comp].sum() / 1e4), 2), 'groups': grp, 'borderToSelectionCm': round(sel_, 1),
                  'approxWidthCm': round(float(AREA[comp].sum() / max(tot / 2.0, 1e-9)), 2) if len(comp) < 100 else None, 'itsBorderBySlotCm': {k_: round(v, 1) for k_, v in sorted(bys.items())},
                  'boundsUeCm': [[round(float(x), 1) for x in Vc.min(0)], [round(float(x), 1) for x in Vc.max(0)]] if len(comp) < 100 else None,
                  'shareOfItsBorderOnK01Paint': round(k01 / tot, 3) if tot else None, 'closedInByK01Paint': bool(tot > 0 and k01 >= tot - 0.5)})
add('no new white patch: no set of original-paint faces beside the selection is closed in by K01 paint, and the selection has no hole', not any(w['closedInByK01Paint'] for w in WCOMP) and openlen < 0.5 and islands == 1,
    {'originalPaintSetsBesideTheSelection': WCOMP})
BOUND = {'what': 'backup: borders of the selected faces measured on the candidate FBX (shared edges by position), group names from the frozen prep table',
         'borders': BORD, 'openEdgeCm': round(openlen, 1), 'originalPaintBesideTheSelection': WCOMP,
         'notCrossed': {g: {'faces': int(len(GRP[g])), 'sharedWithSelection': int(np.intersect1d(GRP[g], TRI).size), 'unchanged': unchanged(GRP[g])} for g in ('protectedModule0241', 'stern', 'starboardAftVisible', 'starboardAftHidden', 'occupiedPort', 'topFore')},
         'otherParts': {'statement': 'this delivery is one FBX of part_02484; the engine cowls, the aft radiator and every other part are separate meshes and are not in it',
                        'sampledContactsFromPrep': SCOPE['blocks'][BLOCK]['contactsWithin2cm'], 'note': 'sampled 4-point distances of the frozen prep table (not a clearance); material and UV0 only, so no geometry meets them differently'},
         'colourBordersThatRemain': [{'neighbour': b['neighbour'], 'lengthCm': b['lengthCm'], 'neighbourSlotsCm': b['neighbourSlotsCm']} for b in BORD if b['lengthCm'] > 0 and b['acrossTheBorder'] != 'same K01 paint'],
         'colourBordersThatRemainNote': 'the neighbour keeps its original material because it is not released; the two sides will differ in colour there. These borders were listed in the frozen prep README. Not new faces, not fixed here',
         'reusedEvidence': {'prepScope': {'path': PR['scope']['path'], 'sha256': PR['scope']['sha256']}, 'topForeUvFootprint': {'path': PR['reusedReports']['topForeUvFootprint'], 'sha256': sha(gp(PR['reusedReports']['topForeUvFootprint']))},
                            'materialBudget': {'path': PR['reusedReports']['materialBudget'], 'sha256': sha(gp(PR['reusedReports']['materialBudget']))}}}
# ---------------------------------------------------------------- G UV footprint and second reader
FT = jl(os.path.join(OUT, 'data', 'uv-footprint.json')); l0 = FT['levels'][0]
add('UV footprint report belongs to this FBX; the whole island is inside the contract edges; at the base level no texel it reads and no point of it leaves the role tolerance',
    FT['candidate']['sha256'] == sha(CANDP) and FT['island']['whollyInsideContractEdges'] and l0['mip'] == 0 and l0['spill']['pointsOutOfTolerance'] == 0 and l0['spill']['readTexelsOutOfTolerance'] == 0 and l0['readTexelsReachingOutsideCleanRectangle'] == 0,
    {'cleanMips': FT['result']['mipsWithEveryPointInsideTolerance'], 'mipsWithSpill': FT['result']['mipsWithPointsOutOfTolerance']})
BI = jl(os.path.join(OUT, 'data', 'blender-import.json'))
add('second reader (Blender FBX importer) sees the same mesh, the same five slots, the contract polygons on the fourth slot with the delta UV0 and nothing else changed', BI['passed'] and BI['candidateSha256'] == sha(CANDP) and BI['baseSha256'] == sha(BASEP),
    {'importer': BI['importer'], 'polygonsChanged': BI['materialIndex']['polygonsChanged'], 'unselectedLoopsSame': BI['uv0']['unselectedLoopsSame']})
# ---------------------------------------------------------------- notes (not pass / fail)
def tan_layer(d):
    L = next(l for l in top(d, 'Objects').one('Geometry').find('LayerElementTangent') if fx.value(l.one('Name').props[0]) == b'UVMap'); return fx.value(L.one('Tangents').props[0]).reshape(-1, 3)
TN = tan_layer(db)[CI]; e1 = Pc[:, 1] - Pc[:, 0]; e2 = Pc[:, 2] - Pc[:, 0]; d1 = uvs[:, 1] - uvs[:, 0]; d2 = uvs[:, 2] - uvs[:, 0]; dd = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
tf = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / np.where(np.abs(dd) < 1e-18, np.nan, dd)[:, None]; NC = B['N'][CI]; tfc = np.repeat(tf[:, None, :], 3, 1); tfc = tfc - NC * (tfc * NC).sum(-1, keepdims=True)
ang = np.degrees(np.arccos(np.clip((TN * tfc).sum(-1) / np.maximum(np.linalg.norm(TN, axis=-1) * np.linalg.norm(tfc, axis=-1), 1e-18), -1, 1))); ang = ang[np.isfinite(ang)]
NOTES = {'staleTangents': {'corners': int(ang.size), 'medianDeg': round(float(np.median(ang)), 1), 'shareOver30Deg': round(float((ang > 30).mean()), 3),
                           'what': 'the tangent and binormal layers are the base bytes (the contract keeps them); on the selected faces they still follow the old per-face UV0, not the new island. Nothing reads them while M_K01_Surface has no normal input; '
                                   'recompute them for these faces before a normal map or anisotropy is ever connected'},
         'islandDensity': {'scalePxPerCm': isl['scalePxPerCm'], 'sizePx': isl['sizePx'], 'faceTiltToPlane': isl['faceTiltToPlane'], 'note': 'a constant-value region sampled far below screen resolution: R1 gives colour / roughness continuity, no baked AO, no structure'},
         'notProved': ['CPU analysis only: no Unreal import, no GPU capture, nothing installed', 'the mip figures are box-filter arithmetic on the PNG pages, not cooked mips or anisotropic filtering',
                       'the base is the MAIN417 right-only candidate: accepted in the fixed-camera review, its ordinary release is still pending',
                       'the top-fore T1 candidate used the same method and was closed for too weak a difference at normal whole-ship distance; this candidate may meet the same verdict', 'border lengths are geometry facts; whether a remaining colour border is visible is for the captures']}
ok = all(c['pass'] for c in C)
REP = {'task': PR['task'], 'kind': 'read-only CPU report with the backup boundary / UV evidence', 'candidate': {'path': 'fbx/%s.fbx' % PID, 'sha256': sha(CANDP), 'bytes': os.path.getsize(CANDP)}, 'base': {'path': PR['base']['fbx'], 'sha256': sha(BASEP)},
       'contract': {'path': PR['contract']['path'], 'sha256': sha(CONP)}, 'passed': sum(1 for c in C if c['pass']), 'total': len(C), 'checks': C, 'boundary': BOUND, 'notes': NOTES,
       'flags': {'unrealVerified': False, 'gpuVerified': False, 'installed': False}}
if WRITE: json.dump(REP, open(os.path.join(OUT, 'data', 'cpu-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('notes', json.dumps(NOTES['staleTangents'], ensure_ascii=False)[:200]); print('K9_CHECK', REP['passed'], 'of', REP['total']); sys.exit(0 if ok else 1)
