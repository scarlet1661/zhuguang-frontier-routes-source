# ART-K01-01 top aft R2 (Claude, MAIN422): the read-only CPU report of the candidate, with the backup evidence (border transition, downsampled
# readability, protection of the unselected faces). numpy + PIL. It does not trust the build: the base FBX, the candidate FBX and the two
# textures are read again and compared against the contract lists and the params. It needs only this folder (fbx/, textures/, data/, renders/),
# the scripts beside it and the frozen files the contract names - no work cache (no atlas.npz, no AO bake image, no id buffer).
# Usage: python k10_check.py <游戏 root> <dir with fbx/ textures/ data/> [--no-write]      (--no-write: print only, e.g. on the frozen package)
import sys, os, json, hashlib, math
import numpy as np
from PIL import Image
G, OUT = sys.argv[1:3]; WRITE = '--no-write' not in sys.argv; SRC = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx, k6_fbxio as fx
PR = json.load(open(os.path.join(SRC, 'k10_params.json'), encoding='utf-8')); PID = PR['part']; S = PR['atlas']['size']; FL = np.array([1.0, -1.0, 1.0])
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
def jl(p): return json.load(open(p, encoding='utf-8'))
C = []
def add(name, ok, detail=None):
    C.append({'check': name, 'pass': bool(ok), 'detail': detail}); print(('PASS ' if ok else 'FAIL ') + name, '' if detail is None else json.dumps(detail, ensure_ascii=False)[:400])
CONP = gp(PR['contract']['path']); CON = jl(CONP); AC = CON['allowedChanges']; BASEP = gp(PR['base']['fbx']); CANDP = os.path.join(OUT, 'fbx', PID + '.fbx'); SCOPE = jl(gp(PR['scope']['path']))
FM = jl(os.path.join(OUT, 'data', 'face-map.json')); UI = jl(os.path.join(OUT, 'data', 'uv-islands.json')); LOOK = jl(os.path.join(SRC, 'k10_look.json')); RL = LOOK['roles']
TRI = np.array(CON['selection']['baseTriangleIds'], np.int64); NS = CON['selection']['count']; NEW = len(AC['existingSlots']); OS = AC['existingSlots'].index('mat_0239')
ROLE = np.array([r[4] for r in FM['faces']]); CHART = np.array([r[6] for r in FM['faces']]); ROLES = sorted(set(ROLE.tolist()))
# ---------------------------------------------------------------- A identities
rows = SCOPE['blockFaces']['topAft']; mapsha = hashlib.sha256(json.dumps(rows, separators=(',', ':'), ensure_ascii=False).encode('utf-8')).hexdigest()
add('contract, base FBX, scope table, face mapping and source batch have the SHA the contract names; the look file is the installed palette (k2_look.json) byte for byte',
    sha(CONP) == PR['contract']['sha256'] == FM['contract']['sha256'] and sha(BASEP) == CON['base']['sha256'] == FM['base']['sha256'] and sha(gp(PR['scope']['path'])) == PR['scope']['sha256']
    and mapsha == CON['selection']['mappingSha256'] and sha(gp(PR['source']['fbx'])) == PR['source']['sha256'] and sha(os.path.join(SRC, 'k10_look.json')) == sha(os.path.join(os.path.dirname(os.path.dirname(BASEP)), '..', 'source-port', 'k2_look.json')),
    {'contract': sha(CONP)[:12], 'base': sha(BASEP)[:12], 'scope': sha(gp(PR['scope']['path']))[:12], 'mapping': mapsha[:12], 'candidate': sha(CANDP)[:12], 'look': sha(os.path.join(SRC, 'k10_look.json'))[:12]})
add('face map = the contract lists = prep blockFaces.topAft: %d source faces on %d base triangles, each once' % (NS, NS), [r[0] for r in FM['faces']] == CON['selection']['sourceFaceIds'] and [r[1] for r in FM['faces']] == TRI.tolist()
    and [[r[0], r[1]] for r in rows] == [[r[0], r[1]] for r in FM['faces']] and len(set(TRI.tolist())) == NS == len(FM['faces']) and sha(CANDP) == FM['candidate']['sha256'], {'faces': len(FM['faces'])})
# ---------------------------------------------------------------- B raw records
da, db = fx.read(BASEP), fx.read(CANDP); wa, wb = list(fx.walk(da['top'])), list(fx.walk(db['top'])); pa = {p: n for p, n in wa}; pb = {p: n for p, n in wb}
extra = [p for p, n in wb if p not in pa]; missing = [p for p, n in wa if p not in pb]; matp = 'Objects[0]/Material[%d]' % NEW
conn_b = next(x for x in db['top'] if x.name == 'Connections'); conn_a = next(x for x in da['top'] if x.name == 'Connections'); lastc = 'Connections[0]/C[%d]' % (len(conn_b.find('C')) - 1)
diff = sorted((p, i) for p in pa if p in pb for i in range(min(len(pa[p].props), len(pb[p].props))) if pa[p].props[i] != pb[p].props[i]); same_counts = all(len(pa[p].props) == len(pb[p].props) for p in pa if p in pb)
def lname(path):
    par = path.rsplit('/', 1)[0]; n = pb[par]; k = n.find('Name'); return fx.value(k[0].props[0]).decode() if k else ''
def label(p):
    leaf = p.rsplit('/', 1)[-1].split('[')[0]
    if 'LayerElement' in p: return '%s %r / %s' % (p.rsplit('/', 2)[-2].split('[')[0], lname(p), leaf)
    if p.startswith('Definitions'): return 'Definitions / ' + ('ObjectType Material / Count' if 'ObjectType' in p else 'Count')
    return p
names = sorted(label(p) for p, i in diff)
want = sorted(["LayerElementMaterial '' / Materials", "LayerElementUV 'UVMap' / UV", "LayerElementUV 'UVMap' / UVIndex", 'Definitions / Count', 'Definitions / ObjectType Material / Count'])
add('record tree = the base tree plus one material record and one connection; five properties differ: material indices, UV0 table, UV0 indices and the two object counts',
    not missing and same_counts and names == want and all(p == matp or p.startswith(matp + '/') or p == lastc for p in extra) and matp in extra and lastc in extra,
    {'recordsBase': len(wa), 'recordsCandidate': len(wb), 'added': [matp, lastc], 'differing': names})
objs_a = next(x for x in da['top'] if x.name == 'Objects'); objs_b = next(x for x in db['top'] if x.name == 'Objects'); ma, mb = objs_a.find('Material'), objs_b.find('Material')
def blob(n): return b''.join(n.props) + b''.join(blob(k) for k in n.kids)
newm = mb[NEW]; uid = fx.value(newm.props[0]); model_id = fx.value(objs_b.one('Model').props[0]); nc = conn_b.find('C')[-1]
add('the new material record is a copy of the last base material record with its own id and the name %s; its connection ties it to the model after the five existing ones' % AC['newSlot'],
    len(mb) == NEW + 1 and [blob(m) for m in ma] == [blob(m) for m in mb[:NEW]] and newm.props[2:] == ma[-1].props[2:] and [blob(k) for k in newm.kids] == [blob(k) for k in ma[-1].kids]
    and fx.value(newm.props[1]).split(b'\x00')[0].decode() == AC['newSlot'] and uid not in {fx.value(n.props[0]) for n in objs_a.kids} and fx.value(nc.props[0]) == b'OO' and fx.value(nc.props[1]) == uid and fx.value(nc.props[2]) == model_id
    and [blob(c) for c in conn_a.kids] == [blob(c) for c in conn_b.kids[:-1]], {'materials': [fx.value(m.props[1]).split(b'\x00')[0].decode() for m in mb], 'newId': int(uid), 'connections': len(conn_b.kids)})
GEO = ['Vertices', 'PolygonVertexIndex', 'Edges', 'Normals', 'NormalsIndex', 'Tangents', 'Binormals']; kept = []
for p, a in wa:
    leaf = p.rsplit('/', 1)[-1].split('[')[0]
    if leaf in GEO or (leaf in ('UV', 'UVIndex') and lname(p) == 'SourceProjection'): kept.append(['%s%s' % (leaf, (' ' + repr(lname(p))) if 'LayerElement' in p else ''), a.props == pb[p].props])
top = lambda d, n: next(x for x in d['top'] if x.name == n)
add('geometry arrays keep the base bytes (vertices, polygons, edges, normals + index, both tangent and both binormal layers, UV1 + index); header, footer id, settings and the model record are byte-identical',
    len(kept) == 11 and all(k[1] for k in kept) and da['bytes'][:27] == db['bytes'][:27] and da['footId'] == db['footId'] and blob(objs_a.one('Model')) == blob(objs_b.one('Model'))
    and all(blob(top(da, n)) == blob(top(db, n)) for n in ('FBXHeaderExtension', 'GlobalSettings', 'Documents', 'References') if any(x.name == n for x in da['top'])), [k[0] for k in kept])
# ---------------------------------------------------------------- C decoded arrays and protection
A = k1_fbx.batch_models(BASEP)[PID]; B = k1_fbx.batch_models(CANDP)[PID]; nT = len(B['starts']); CI = B['starts'][TRI][:, None] + np.arange(3)[None, :]; other = np.ones(len(B['corners']), bool); other[CI.ravel()] = False
chg = np.nonzero(A['mat'] != B['mat'])[0]; cnt = lambda mm: {s: int((mm['mat'] == i).sum()) for i, s in enumerate(mm['slots'])}
add('%s triangles; six slots = the five existing in order plus %s; the material index differs on exactly the %d contract triangles, all from mat_0239 (%d) to the new slot (%d)' % (format(nT, ','), AC['newSlot'], NS, OS, NEW),
    nT == len(A['starts']) == 6979 and A['slots'] == AC['existingSlots'] and B['slots'] == AC['existingSlots'] + [AC['newSlot']] and len(B['slots']) <= AC['maximumSlots'] and np.array_equal(chg, np.sort(TRI))
    and (A['mat'][TRI] == OS).all() and (B['mat'][TRI] == NEW).all(), {'slotCounts': {'base': cnt(A), 'candidate': cnt(B)}})
ua, ub = A['UV']['UVMap'], B['UV']['UVMap']
uvl = lambda d: next(l for l in top(d, 'Objects').one('Geometry').find('LayerElementUV') if fx.value(l.one('Name').props[0]) == b'UVMap')
ra, rb = fx.value(uvl(da).one('UV').props[0]), fx.value(uvl(db).one('UV').props[0]); ia, ib = fx.value(uvl(da).one('UVIndex').props[0]), fx.value(uvl(db).one('UVIndex').props[0]); n0 = len(ra) // 2
add('UV0 of every unselected corner is bitwise the base value and index; UV1 of every corner is unchanged; positions, corner order and normals decode identically; old UV0 entries stay in place, new ones are appended',
    np.array_equal(ua[other], ub[other]) and np.array_equal(A['UV']['SourceProjection'], B['UV']['SourceProjection']) and np.array_equal(A['V'], B['V']) and np.array_equal(A['corners'], B['corners']) and np.array_equal(A['N'], B['N'])
    and np.array_equal(ra, rb[:len(ra)]) and np.array_equal(ia[other], ib[other]) and (ib[~other] >= n0).all() and (ib[other] < n0).all(),
    {'unselectedCorners': int(other.sum()), 'selectedCorners': int((~other).sum()), 'entriesInBase': int(n0), 'entriesAdded': int(len(rb) // 2 - n0)})
SFB = np.array(SCOPE['mapping']['sourceFaceOfBaseTriangle'], np.int64); TOF = {int(s): t for t, s in enumerate(SFB) if s >= 0}; GRP = {}
for k, v in SCOPE['protectedSets'].items():
    if k != 'notProposed': GRP[k] = np.array(v['baseTriangles'], np.int64)
for k, v in SCOPE['protectedSets']['notProposed'].items(): GRP[k] = np.array([TOF[s] for s in v['sourceFaces']], np.int64)
for k, v in SCOPE['blockFaces'].items(): GRP[k] = np.array([r[1] for r in v], np.int64)
LAB = np.full(nT, '', object)
for k, v in GRP.items(): assert (LAB[v] == '').all(), k; LAB[v] = k
assert (LAB != '').all() and np.array_equal(np.sort(GRP['topAft']), np.sort(TRI))
P598 = np.array([r[1] for r in jl(gp(PR['pending598']['faceMap']))['faces']], np.int64); assert sha(gp(PR['pending598']['faceMap'])) == PR['pending598']['sha256'] and np.array_equal(np.sort(P598), np.sort(GRP['occupiedStarboardFore']))
def unchanged(t): ci = (B['starts'][t][:, None] + np.arange(3)[None, :]).ravel(); return bool(np.array_equal(A['mat'][t], B['mat'][t]) and np.array_equal(ua[ci], ub[ci]) and np.array_equal(ia[ci], ib[ci]))
PROT = {k: v for k, v in GRP.items() if k != 'topAft'}
add('every other group keeps material index, UV0 values and UV0 indices: installed port region, right hull 598 (fifth slot), top-fore 700 (baseline, mat_0239), mat_0241, door, pending 97, stern, aft side shell, underside, small faces',
    all(unchanged(t) for t in PROT.values()) and (B['mat'][P598] == PR['pending598']['slotIndex']).all() and (B['mat'][GRP['topFore']] == OS).all() and sum(len(v) for v in PROT.values()) + NS == nT, {k: int(len(v)) for k, v in PROT.items()})
CL = PR['closedCandidates']; T1C = k1_fbx.batch_models(gp(CL['topForeT1']['fbx']))[PID]; R1C = k1_fbx.batch_models(gp(CL['topAftR1']['fbx']))[PID]
assert sha(gp(CL['topForeT1']['fbx'])) == CL['topForeT1']['sha256'] and sha(gp(CL['topAftR1']['fbx'])) == CL['topAftR1']['sha256']
t1ci = (B['starts'][GRP['topFore']][:, None] + np.arange(3)[None, :]).ravel(); eq_t1 = int((np.abs(ub[t1ci] - T1C['UV']['UVMap'][t1ci]).max(1) < 1e-12).sum()); eq_r1 = int((np.abs(ub[CI.ravel()] - R1C['UV']['UVMap'][CI.ravel()]).max(1) < 1e-12).sum())
add('none of the closed candidates is in this file: the top-fore 700 triangles carry no T1 coordinate and stay on mat_0239; the 398 triangles carry no R1 coordinate and are not on mat_k01port',
    eq_t1 == 0 and eq_r1 == 0 and (B['mat'][GRP['topFore']] == OS).all() and (B['mat'][TRI] != B['slots'].index('mat_k01port')).all() and (R1C['mat'][TRI] == R1C['slots'].index('mat_k01port')).all(), {'cornersEqualT1': eq_t1, 'cornersEqualR1': eq_r1})
INST = k1_fbx.batch_models(gp(PR['installedHull']['fbx']))[PID]; assert sha(gp(PR['installedHull']['fbx'])) == PR['installedHull']['sha256']; di = np.nonzero(INST['mat'] != B['mat'])[0]
add('against the four-slot port hull: same vertices, corners and normals; the material index differs only on the right hull 598 and these %d' % NS,
    np.array_equal(INST['V'], B['V']) and np.array_equal(INST['corners'], B['corners']) and np.array_equal(INST['N'], B['N']) and np.array_equal(di, np.sort(np.concatenate([P598, TRI]))), int(len(di)))
# ---------------------------------------------------------------- D geometry of the selection, roles, zones
Pm = B['V'][B['corners'][CI]]; Pc = Pm * 100.0; UE = Pc * FL + np.array({p['id']: p for p in jl(gp('Starship-Unreal-Lab/SourceData/import-manifest.json'))['parts']}[PID]['origin'], float)
cr = np.cross(Pc[:, 1] - Pc[:, 0], Pc[:, 2] - Pc[:, 0]); AR = np.linalg.norm(cr, axis=1) / 2; FN = cr / np.maximum(2 * AR, 1e-18)[:, None]; key = lambda v: tuple(np.round(v / 1e-5).astype(np.int64)); edge = {}
for f in range(NS):
    for c in range(3):
        a, b = key(Pm[f, c]), key(Pm[f, (c + 1) % 3]); edge.setdefault((min(a, b), max(a, b)), []).append((f, c))
def elen(k): return float(np.linalg.norm((np.array(k[0]) - np.array(k[1])) * 1e-5)) * 100.0
ZN = PR['zones']; tol = ZN['toleranceCm']; want_role = np.full(NS, ZN['default'], object)
for z in ZN['boxes']:
    ins = ((UE[..., 0] >= z['xUeCm'][0] - tol) & (UE[..., 0] <= z['xUeCm'][1] + tol) & (np.abs(UE[..., 1]) <= z['absYUeCmMax'] + tol)).all(1); want_role[ins] = z['role']
rb_edges = [(k, fs) for k, fs in edge.items() if len(fs) == 2 and ROLE[fs[0][0]] != ROLE[fs[1][0]]]
folds = [math.degrees(math.acos(max(-1.0, min(1.0, float(FN[fs[0][0]] @ FN[fs[1][0]]))))) for k, fs in rb_edges]; border = sorted({fs[0][0] for k, fs in edge.items() if len(fs) == 1})
area = {r: float(AR[ROLE == r].sum() / 1e4) for r in ROLES}
add('roles follow the zone boxes of the params; every edge between two roles is an existing fold of the mesh (>= 1 degree); every face on the border of the selection keeps the field role',
    (ROLE == want_role).all() and min(folds) >= 1.0 and all(ROLE[f] == ZN['default'] for f in border),
    {'areaM2': {r: round(a, 3) for r, a in area.items()}, 'roleBoundaryEdges': len(rb_edges), 'roleBoundaryCm': round(sum(elen(k) for k, fs in rb_edges)), 'smallestFoldDeg': round(min(folds), 2), 'borderFaces': len(border)})
def s8(lin): return [int(round(255 * (12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055))) for c in lin]
RV = {r: {'bc': s8(RL[r]['albedo']), 'rough': RL[r]['rough'] * 255.0, 'metal': RL[r]['metal']} for r in ROLES}
add('restraint: the field role keeps at least 60 %% of the area, no role is metallic, the roles differ by at least 20 of 255 in base colour (a visible hierarchy, not a tint)',
    area[ZN['default']] / sum(area.values()) >= 0.6 and all(RV[r]['metal'] == 0 for r in ROLES) and len(ROLES) >= 2 and min(max(abs(a - b) for a, b in zip(RV[x]['bc'], RV[y]['bc'])) for i, x in enumerate(ROLES) for y in ROLES[i + 1:]) >= 20,
    {'fieldShare': round(area[ZN['default']] / sum(area.values()), 3), 'roleBaseColour8': {r: RV[r]['bc'] for r in ROLES}, 'roleRoughness': {r: RL[r]['rough'] for r in ROLES}})
# ---------------------------------------------------------------- E atlas
uvs = ub[CI]; px = np.stack([uvs[..., 0] * S, (1.0 - uvs[..., 1]) * S], -1); BRD = PR['atlas']['borderPx']; det = (px[:, 1, 0] - px[:, 0, 0]) * (px[:, 2, 1] - px[:, 0, 1]) - (px[:, 2, 0] - px[:, 0, 0]) * (px[:, 1, 1] - px[:, 0, 1])
scales = {}; resid = 0.0
for ch in sorted(set(CHART.tolist())):
    m = CHART == ch; X = Pc[m].reshape(-1, 3); Y = px[m].reshape(-1, 2); Xc = X - X.mean(0); sol, *_ = np.linalg.lstsq(Xc, Y - Y.mean(0), rcond=None); resid = max(resid, float(np.abs(Xc @ sol - (Y - Y.mean(0))).max()))
    sv = np.linalg.svd(sol.T, compute_uv=False); scales[ch] = [float(sv[0]), float(sv[1])]
flat = [s for v in scales.values() for s in v]
seam = 0; inner = 0
for k, fs in edge.items():
    if len(fs) != 2: continue
    (f1, c1), (f2, c2) = fs; same_uv = {int(ib[CI[f1, c1]]), int(ib[CI[f1, (c1 + 1) % 3]])} == {int(ib[CI[f2, c2]]), int(ib[CI[f2, (c2 + 1) % 3]])}
    if CHART[f1] == CHART[f2]: inner += 1; assert same_uv, 'a seam inside a chart'
    else: seam += 1
c598 = A['starts'][P598][:, None] + np.arange(3)[None, :]; q598 = ua[c598]; d598 = (q598[:, 1, 0] - q598[:, 0, 0]) * (-(q598[:, 2, 1] - q598[:, 0, 1])) - (q598[:, 2, 0] - q598[:, 0, 0]) * (-(q598[:, 1, 1] - q598[:, 0, 1]))
sgn = np.sign(det[AR > 1e-3]); sgn598 = np.sign(d598[np.abs(d598) > 1e-12])
add('atlas: every chart is a planar projection, all charts use one scale, every face has the same UV orientation (the one the installed right-hull page uses), every coordinate keeps the page border; edges inside a chart share their UV0 entries',
    resid < 2e-3 and (max(flat) - min(flat)) / max(flat) < 1e-4 and abs(flat[0] - UI['scalePxPerCm']) < 1e-3 and (sgn == sgn[0]).all() and (sgn598 == sgn[0]).all() and px.min() >= BRD - 1e-3 and px.max() <= S - BRD + 1e-3,
    {'charts': len(scales), 'scalePxPerCm': round(flat[0], 4), 'maxResidualPx': round(resid, 6), 'pagePixelRange': [round(float(px.min()), 2), round(float(px.max()), 2)], 'edgesInsideCharts': inner, 'chartSeamEdges': seam,
     'orientation': 'counter-clockwise on the page as drawn (x right, y down), i.e. V-flipped in UV space; no face differs. Flat paint fields do not depend on it and no normal map is used'})
OWN = np.full((S, S), -1, np.int32); CHM = np.full((S, S), -1, np.int16); hit = np.zeros((S, S), np.int16); tx = px - 0.5
for t in range(NS):
    x0, x1 = max(int(np.floor(tx[t, :, 0].min())), 0), min(int(np.ceil(tx[t, :, 0].max())), S - 1); y0, y1 = max(int(np.floor(tx[t, :, 1].min())), 0), min(int(np.ceil(tx[t, :, 1].max())), S - 1)
    if x1 < x0 or y1 < y0: continue
    X, Y = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1)); (ax, ay), (bx, by), (cx, cy) = tx[t]; dd = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if abs(dd) < 1e-12: continue
    l1 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / dd; l2 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / dd; l3 = 1 - l1 - l2; m = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6); strict = (l1 > 1e-4) & (l2 > 1e-4) & (l3 > 1e-4)
    OWN[Y[m], X[m]] = t; CHM[Y[m], X[m]] = CHART[t]; hit[Y[strict], X[strict]] += 1
def grow(m, n):
    for _ in range(n):
        g = m.copy(); g[1:] |= m[:-1]; g[:-1] |= m[1:]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]; m = g
    return m
pad_ok = True; mind = {}
for ch in sorted(scales):
    m = CHM == ch; rest = (CHM >= 0) & ~m; d = 0; g = m.copy()
    while d < 64 and not (g & rest).any(): g = grow(g, 1); d += 1
    mind[ch] = d; pad_ok &= d > 2 * PR['atlas']['minPaddingPx']
ys, xs = np.nonzero(CHM >= 0); edge_d = int(min(xs.min(), ys.min(), S - 1 - xs.max(), S - 1 - ys.max()))
add('atlas padding: no texel lies strictly inside two triangles; every island has at least 8 px of its own padding (islands are more than 16 px apart) and stays at least 8 px from the page edge',
    int((hit > 1).sum()) == 0 and pad_ok and edge_d >= PR['atlas']['minPaddingPx'], {'texelsInTwoTriangles': int((hit > 1).sum()), 'gapBetweenIslandsPx': mind, 'islandToPageEdgePx': edge_d, 'islandTexels': int((CHM >= 0).sum())})
# ---------------------------------------------------------------- F textures
TP = [os.path.join(OUT, 'textures', t['name']) for t in AC['newTextures']]; tex_files = sorted(os.listdir(os.path.join(OUT, 'textures'))); ims = [Image.open(p) for p in TP]
BC = np.asarray(ims[0].convert('RGB')).astype(np.float64); ORM = np.asarray(ims[1].convert('RGB')).astype(np.float64); ISL = OWN >= 0; RM = np.full((S, S), '', object); RM[ISL] = ROLE[OWN[ISL]]
tstat = {}; tex_ok = tex_files == sorted(t['name'] for t in AC['newTextures']) and all(im.size == (S, S) and im.mode == 'RGB' for im in ims)
for r in ROLES:
    m = RM == r; b = BC[m]; o = ORM[m]; med = [float(np.median(b[:, c])) for c in range(3)]; spread = max(float(np.percentile(b[:, c], 95) - np.percentile(b[:, c], 5)) for c in range(3))
    tstat[r] = {'texels': int(m.sum()), 'bcMedian8': [int(x) for x in med], 'bcSpreadP5P95': round(spread, 1), 'roughMedian8': int(np.median(o[:, 1])), 'roughP5P95': [int(np.percentile(o[:, 1], 5)), int(np.percentile(o[:, 1], 95))],
                'metalMax8': int(o[:, 2].max()), 'aoMin8': int(o[:, 0].min()), 'aoMedian8': int(np.median(o[:, 0])), 'aoShareBelow200': round(float((o[:, 0] < 200).mean()), 3)}
    tex_ok &= max(abs(a - b_) for a, b_ in zip(med, RV[r]['bc'])) <= 2 and spread <= 4 and abs(np.median(o[:, 1]) - RV[r]['rough']) <= 3 and (np.percentile(o[:, 1], 95) - np.percentile(o[:, 1], 5)) <= 2 * 0.03 * 255 + 2 and o[:, 2].max() == 0 and o[:, 0].min() >= LOOK['aoFloor'] * 255 - 1.5
add('textures: exactly the two contract pages, 1024 x 1024 RGB; on the islands every role has its palette base colour (median within 2, p5-p95 spread within 4: no noise wash), its roughness (within 3, variation within the look), no metal, AO only in ORM.R above the floor; the page is filled',
    tex_ok and int((BC.sum(-1) == 0).sum()) == 0, dict(tstat, files=tex_files, sha256={os.path.basename(p): sha(p) for p in TP}, emptyTexels=int((BC.sum(-1) == 0).sum())))
# ---------------------------------------------------------------- G backup: border transition
PA = B['V'][B['corners'][B['starts'][:, None] + np.arange(3)[None, :]]]; AREA = np.linalg.norm(np.cross(PA[:, 1] - PA[:, 0], PA[:, 2] - PA[:, 0]), axis=1) / 2 * 1e4; EA = {}
for f in range(nT):
    for c in range(3):
        a, b = key(PA[f, c]), key(PA[f, (c + 1) % 3]); EA.setdefault((min(a, b), max(a, b)), []).append((f, c))
SELM = np.zeros(nT, bool); SELM[TRI] = True; LOC = {int(t): i for i, t in enumerate(TRI)}; K01 = set(i for i, s in enumerate(B['slots']) if s.startswith('mat_k01')); bord = {}; openlen = 0.0
NP = PR['neighbourPages']['port']; PBC = np.asarray(Image.open(gp(NP['bc'])).convert('RGB')).astype(np.float64); PORM = np.asarray(Image.open(gp(NP['orm'])).convert('RGB')).astype(np.float64); SP = NP['size']
def samp(img, size, uv): x = min(size - 1, max(0, int(uv[0] * size))); y = min(size - 1, max(0, int((1 - uv[1]) * size))); return img[y, x]
for k, fs in EA.items():
    mine = [(f, c) for f, c in fs if SELM[f]]
    if not mine: continue
    if len(fs) == 1: openlen += elen(k)
    for f, c in fs:
        if SELM[f]: continue
        e = bord.setdefault(LAB[f], {'len': 0.0, 'slots': {}, 'mine': [], 'theirs': [], 'myRoles': set()}); L = elen(k); e['len'] += L; s = B['slots'][B['mat'][f]]; e['slots'][s] = e['slots'].get(s, 0.0) + L
        for mf, mc in mine:
            e['myRoles'].add(ROLE[LOC[mf]])
            for cc in (mc, (mc + 1) % 3): u = ub[B['starts'][mf] + cc]; e['mine'].append(np.r_[samp(BC, S, u), samp(ORM, S, u)])
        if B['mat'][f] == B['slots'].index('mat_k01port'):
            for cc in (c, (c + 1) % 3): u = ub[B['starts'][f] + cc]; e['theirs'].append(np.r_[samp(PBC, SP, u), samp(PORM, SP, u)])
prep = SCOPE['blocks']['topAft']['borders3dCm']; BORD = []
def rngs(a): a = np.array(a); return {'baseColour8': [[int(x) for x in a[:, :3].min(0)], [int(x) for x in a[:, :3].max(0)]], 'ao8': [int(a[:, 3].min()), int(a[:, 3].max())], 'rough8': [int(a[:, 4].min()), int(a[:, 4].max())]}
for g, e in sorted(bord.items(), key=lambda kv: -kv[1]['len']):
    painted = sum(v for s, v in e['slots'].items() if s.startswith('mat_k01'))
    BORD.append({'neighbour': g, 'lengthCm': round(e['len']), 'prepLengthCm': prep.get(g), 'neighbourSlotsCm': {s: round(v) for s, v in sorted(e['slots'].items())}, 'myRolesAtThisBorder': sorted(e['myRoles']),
                 'myPageValuesAtTheBorder': rngs(e['mine']), 'neighbourPageValuesAtTheBorder': rngs(e['theirs']) if e['theirs'] else None,
                 'neighbour': g, 'across': 'corner contact only' if e['len'] < 0.5 else ('K01 hull paint page (same palette)' if painted >= e['len'] - 0.5 else 'original shared material (no page)')})
add('border transition: the same neighbours and lengths as the frozen prep table, no open edge, no neighbour face changed; on every border my side is the field paint (no dark role reaches a border)',
    {b['neighbour']: b['lengthCm'] for b in BORD if b['lengthCm'] > 0} == {k: v for k, v in prep.items() if v > 0} and openlen < 0.5 and all(b['myRolesAtThisBorder'] == [ZN['default']] for b in BORD),
    [[b['neighbour'], b['lengthCm'], b['across'], b['myRolesAtThisBorder']] for b in BORD])
pb_ = next(b for b in BORD if b['neighbour'] == 'occupiedPort'); mv, nv = pb_['myPageValuesAtTheBorder'], pb_['neighbourPageValuesAtTheBorder']
add('at the border with the installed port hull paint both pages hold the same paint: base colour within 3 of 255 and roughness within 12 of 255 along the shared edges',
    max(max(abs(x - y) for x, y in zip(mv['baseColour8'][i], nv['baseColour8'][j])) for i in (0, 1) for j in (0, 1)) <= 3 and max(abs(mv['rough8'][i] - nv['rough8'][j]) for i in (0, 1) for j in (0, 1)) <= 12,
    {'mine': mv, 'port': nv})
WH = B['mat'] == OS; touch = {f for k, fs in EA.items() if any(SELM[x] for x, c in fs) for f, c in fs if WH[f]}; nbw = {}
for k, fs in EA.items():
    q = [f for f, c in fs if WH[f]]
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
    cs = set(comp); tot = k01 = sel_ = 0.0
    for k, fs in EA.items():
        ins_ = [f for f, c in fs if f in cs]
        if not ins_ or len(ins_) == len(fs): continue
        for f, c in fs:
            if f not in cs: L = elen(k); tot += L; k01 += L if B['mat'][f] in K01 else 0.0; sel_ += L if SELM[f] else 0.0
    grp = {}
    for f in comp: grp[LAB[f]] = grp.get(LAB[f], 0) + 1
    WCOMP.append({'faces': len(comp), 'areaCm2': round(float(AREA[comp].sum()), 1), 'groups': grp, 'borderToSelectionCm': round(sel_, 1), 'shareOfItsBorderOnK01Paint': round(k01 / tot, 3) if tot else None, 'closedInByK01Paint': bool(tot > 0 and k01 >= tot - 0.5)})
add('no new white patch: no set of original-paint faces beside the selection is closed in by K01 paint; the selection has no hole', not any(w['closedInByK01Paint'] for w in WCOMP) and openlen < 0.5, WCOMP)
# ---------------------------------------------------------------- H backup: downsampled readability
RD = PR['readability']; SUB = RD['subSamplesPerPx']; pts = []; prole = []
for t in range(NS):
    a, b, c = px[t]; d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
    if abs(d) < 1e-12: continue
    gx = (np.arange(int(np.floor(px[t, :, 0].min() * SUB)), int(np.ceil(px[t, :, 0].max() * SUB)) + 1) + 0.5) / SUB; gy = (np.arange(int(np.floor(px[t, :, 1].min() * SUB)), int(np.ceil(px[t, :, 1].max() * SUB)) + 1) + 0.5) / SUB
    X, Y = np.meshgrid(gx, gy); w1 = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / d; w2 = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / d; m = (w1 >= 0) & (w2 >= 0) & (w1 + w2 <= 1)
    if m.any(): pts.append(np.stack([X[m], Y[m]], 1)); prole += [ROLE[t]] * int(m.sum())
PTS = np.concatenate(pts); prole = np.array(prole)
def to_lin(c): c = c / 255.0; return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
def to_s8(l): return np.where(l <= 0.0031308, l * 12.92, 1.055 * np.maximum(l, 0) ** (1 / 2.4) - 0.055) * 255.0
def half(a): return (a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]) / 4.0
lin = to_lin(BC); orm = ORM.copy(); LEV = []; base_bc = None; base_r = None
for L in range(max(RD['mips']) + 1):
    if L > 0: lin = half(lin); orm = half(orm)
    n = S >> L; p = PTS / float(1 << L); f = p - 0.5; i0 = np.floor(f).astype(np.int64); w = f - i0; i_a = np.clip(i0, 0, n - 1); i_b = np.clip(i0 + 1, 0, n - 1)
    def bil(img): return (img[i_a[:, 1], i_a[:, 0]] * ((1 - w[:, 0]) * (1 - w[:, 1]))[:, None] + img[i_a[:, 1], i_b[:, 0]] * (w[:, 0] * (1 - w[:, 1]))[:, None]
                          + img[i_b[:, 1], i_a[:, 0]] * ((1 - w[:, 0]) * w[:, 1])[:, None] + img[i_b[:, 1], i_b[:, 0]] * (w[:, 0] * w[:, 1])[:, None])
    sbc = to_s8(bil(lin)); so = bil(orm)
    if L == 0: base_bc = sbc.copy(); base_r = so[:, 1].copy()
    dev = np.abs(sbc - base_bc).max(1); e = {'mip': L, 'texelCm': round((1 << L) / UI['scalePxPerCm'], 2), 'roleMeanBaseColour8': {r: [round(float(x), 1) for x in sbc[prole == r].mean(0)] for r in ROLES},
                                             'roleMeanRough8': {r: round(float(so[prole == r, 1].mean()), 1) for r in ROLES},
                                             'pointsMovedOver%d' % RD['bleedTolerance8bit']: {r: round(float((dev[prole == r] > RD['bleedTolerance8bit']).mean()), 4) for r in ROLES}, 'maxMove8': round(float(dev.max()), 1)}
    fld, ct = np.array(e['roleMeanBaseColour8'][ZN['default']]), np.array(e['roleMeanBaseColour8']['coat']); e['fieldMinusCoat8'] = [round(float(x), 1) for x in fld - ct]; LEV.append(e)
VW = jl(os.path.join(SRC, 'k10_views.json'))['views'][PR['preview']['view']]; eye = np.array(VW['eye'], float); dist = np.linalg.norm(UE.mean(1) - eye, axis=1); SCR = {}
for hh in (1080, 720):
    fp = (hh * 16 / 9 / 2) / math.tan(math.radians(VW['fovH']) / 2); face = fp / dist.min(); SCR[str(hh)] = {'facingLimitPxPerCm': round(float(face), 3), 'pagePxPerScreenPxWhenFacing': round(UI['scalePxPerCm'] / float(face), 2),
                                                                                              'mipWhenFacing': round(math.log2(UI['scalePxPerCm'] / float(face)), 2)}
m3 = next(l for l in LEV if l['mip'] == 3); m0 = LEV[0]; keep = min(abs(a) for a in m3['fieldMinusCoat8']) / max(1e-9, min(abs(a) for a in m0['fieldMinusCoat8']))
drift = {l['mip']: round(max(abs(a - b) for r in ROLES for a, b in zip(l['roleMeanBaseColour8'][r], m0['roleMeanBaseColour8'][r])), 1) for l in LEV}
add('downsampled readability: at box mips 1-3 (the mips the capture distance uses) the coat / field contrast of the page is kept and no role\'s mean base colour drifts by more than 3 of 255 (no bleed from the gutter or the other island); the page holds flat fields only, so nothing on it can alias into moire',
    keep >= 0.9 and all(drift[l] <= 3.0 for l in (1, 2, 3)), {'contrastKeptAtMip3': round(keep, 3), 'roleMeanDrift8ByMip': drift, 'screen': SCR,
                                                              'pointsMovedOver%dByMip' % RD['bleedTolerance8bit']: {l['mip']: l['pointsMovedOver%d' % RD['bleedTolerance8bit']] for l in LEV},
                                                              'movedNote': 'points that move are those within about one mip texel of a paint edge: the ordinary softening of an edge at that mip, not bleed'})
# ---------------------------------------------------------------- I preview, second reader, delivery contents
PV = jl(os.path.join(OUT, 'data', 'preview.json')); pvf = [os.path.join(OUT, PV[k]['file'].replace('/', os.sep)) for k in ('before', 'after')]
add('author preview: exactly one 720p CPU pair, files match their recorded SHA, made from this FBX; labelled as a CPU preview, not an Unreal capture',
    sorted(os.listdir(os.path.join(OUT, 'renders', 'cpu-720'))) == ['rear_after.png', 'rear_before.png'] and [sha(p) for p in pvf] == [PV['before']['sha256'], PV['after']['sha256']] and all(Image.open(p).size == (1280, 720) for p in pvf)
    and PV['candidateFbxSha256'] == sha(CANDP) and 'not an Unreal capture' in PV['what'] and PV['totalSecondsOfTheTwoJobs'] < 600, {'insideNewSlot': PV['insideNewSlot'], 'newSlotPixels': PV['newSlotPixels'], 'seconds': PV['totalSecondsOfTheTwoJobs']})
BI = jl(os.path.join(OUT, 'data', 'blender-import.json'))
add('second reader (Blender FBX importer) sees the same mesh with one more slot, the contract polygons on it with the atlas UV0 and nothing else changed', BI['passed'] and BI['candidateSha256'] == sha(CANDP) and BI['baseSha256'] == sha(BASEP),
    {'importer': BI['importer'], 'polygonsChanged': BI['materialIndex']['polygonsChanged'], 'slots': BI['candidate']['slots']})
files = sorted(os.path.relpath(os.path.join(d, f), OUT).replace(os.sep, '/') for d, _, fs in os.walk(OUT) for f in fs); img = [f for f in files if f.lower().rsplit('.', 1)[-1] in ('png', 'jpg', 'jpeg', 'tga', 'exr', 'tif', 'tiff', 'bmp', 'dds', 'uasset')]
allowed = {'textures/' + t['name'] for t in AC['newTextures']} | {'renders/cpu-720/rear_before.png', 'renders/cpu-720/rear_after.png'}
add('resources: two texture pages, one new slot, one new material instance name, no normal / emissive / opacity map, no engine asset; images in the delivery are the two pages and the one preview pair (a work folder may still hold the AO bake image)',
    set(img) - {'data/ao_bake.png'} == allowed and not AC['normalMap'] and not AC['emissive'] and not AC['opacity'] and len(B['slots']) - len(A['slots']) == 1, {'images': img})
# ---------------------------------------------------------------- notes (not pass / fail)
def tan_layer(d):
    Lr = next(l for l in top(d, 'Objects').one('Geometry').find('LayerElementTangent') if fx.value(l.one('Name').props[0]) == b'UVMap'); return fx.value(Lr.one('Tangents').props[0]).reshape(-1, 3)
TN = tan_layer(db)[CI]; e1 = Pc[:, 1] - Pc[:, 0]; e2 = Pc[:, 2] - Pc[:, 0]; d1 = uvs[:, 1] - uvs[:, 0]; d2 = uvs[:, 2] - uvs[:, 0]; dd = d1[:, 0] * d2[:, 1] - d2[:, 0] * d1[:, 1]
tf = (e1 * d2[:, 1:2] - e2 * d1[:, 1:2]) / np.where(np.abs(dd) < 1e-18, np.nan, dd)[:, None]; NC = B['N'][CI]; tfc = np.repeat(tf[:, None, :], 3, 1); tfc = tfc - NC * (tfc * NC).sum(-1, keepdims=True)
ang = np.degrees(np.arccos(np.clip((TN * tfc).sum(-1) / np.maximum(np.linalg.norm(TN, axis=-1) * np.linalg.norm(tfc, axis=-1), 1e-18), -1, 1))); ang = ang[np.isfinite(ang)]
NOTES = {'staleTangents': {'corners': int(ang.size), 'medianDeg': round(float(np.median(ang)), 1), 'shareOver30Deg': round(float((ang > 30).mean()), 3),
                           'what': 'the tangent and binormal layers are the base bytes (the contract keeps them); on the selected faces they follow the old per-face UV0. No normal map is made or allowed here, so nothing reads them'},
         'notProved': ['CPU analysis only: no Unreal import, no GPU capture, nothing installed', 'the preview pair is Cycles without the hangar: it shows where the paint changes, not how the engine will light it',
                       'the mip figures are box-filter arithmetic on the PNG pages, not cooked mips or anisotropic filtering', 'the faceted look of the roof is geometry and shading: this candidate does not change it and does not claim to']}
ok = all(c['pass'] for c in C)
REP = {'task': PR['task'], 'kind': 'read-only CPU report with the backup evidence', 'candidate': {'path': 'fbx/%s.fbx' % PID, 'sha256': sha(CANDP), 'bytes': os.path.getsize(CANDP)}, 'base': {'path': PR['base']['fbx'], 'sha256': sha(BASEP)},
       'contract': {'path': PR['contract']['path'], 'sha256': sha(CONP)}, 'passed': sum(1 for c in C if c['pass']), 'total': len(C), 'checks': C,
       'boundary': {'borders': BORD, 'openEdgeCm': round(openlen, 1), 'originalPaintBesideTheSelection': WCOMP}, 'readability': {'levels': LEV, 'screen': SCR, 'rule': RD['rule']}, 'textures': tstat, 'notes': NOTES,
       'flags': {'unrealVerified': False, 'gpuVerified': False, 'installed': False}}
if WRITE: json.dump(REP, open(os.path.join(OUT, 'data', 'cpu-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('K10_CHECK', REP['passed'], 'of', REP['total']); sys.exit(0 if ok else 1)
