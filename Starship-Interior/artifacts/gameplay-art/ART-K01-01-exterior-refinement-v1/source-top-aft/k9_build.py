# ART-K01-01 top aft T2 (Claude, MAIN421 r1): R1 material-continuity candidate of Hull_Main (part_02484). numpy only, no Blender, no re-export, no texture.
# Same method as source-top-fore/k8_build.py, on the base the r1 contract names: the MAIN417 right-only candidate FBX (five slots, the 598 starboard
# fore faces on the fifth). The top-fore T1 delta is NOT in this base and is not added: T1 was closed after the captures, its 700 faces stay on
# mat_0239 with their source UV0. The file is edited as a node tree (k6_fbxio, the MAIN416 tool unchanged) and exactly three array properties are
# replaced:
#   - LayerElementMaterial.Materials: the contract triangles go from mat_0239 (index 1) to the existing mat_k01port (index 3);
#   - LayerElementUV 'UVMap' UV: the new island coordinates are appended (every old entry, the 598 entries included, keeps its place and value);
#   - LayerElementUV 'UVMap' UVIndex: the corners of the contract triangles point at the appended entries.
# No material record, no connection, no count changes: slots, vertices, polygons, edges, normals, both tangent / binormal layers, UV1
# 'SourceProjection', the model and every other face keep the base bytes (k9_check compares record by record).
# SELECTION: the contract list = prep-hull-continuity blockFaces.topAft (398 faces) by its mapping SHA, required to sit on mat_0239 in the base and to
# equal the source faces of batch_013.fbx.
# ISLAND: one planar island with one scale. Plane = across the area-weighted mean outward normal of the selected faces; V axis = ship forward in
# that plane, U axis = V x normal (to starboard); a quarter turn is taken only if it gives the larger scale. The island is centred in the contract
# pixel edges (8 px inside the clean hullPaint rectangle of the installed 2K page) with a further guard so that every float32 coordinate is strictly
# inside. Deterministic: the same inputs give the same file.
# Usage: python k9_build.py <游戏 root> <params json> <out dir>
import sys, os, json, hashlib, time
import numpy as np
G, PARAMS, OUT = sys.argv[1:4]; SRC = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx, k6_fbxio as fx
T0 = time.time(); PR = json.load(open(PARAMS, encoding='utf-8')); PID = PR['part']; FL = np.array([1.0, -1.0, 1.0])
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
for d in ('fbx', 'data'): os.makedirs(os.path.join(OUT, d), exist_ok=True)
# ---------------------------------------------------------------- identities: contract, base, scope table, source
CONP = gp(PR['contract']['path']); assert sha(CONP) == PR['contract']['sha256'], 'the contract file changed: read it again before building'
CON = json.load(open(CONP, encoding='utf-8')); M = CON['material']; U = M['uv0']; BASEP = gp(PR['base']['fbx']); SCOPEP = gp(PR['scope']['path'])
assert CON['status'] == 'approved-for-isolated-author-candidate-only' and CON['acceptance']['attempts'] == PR['attempt'] == 1
assert sha(BASEP) == PR['base']['sha256'] == CON['baseFbx']['sha256'], 'base FBX is not the contract file'
assert sha(SCOPEP) == PR['scope']['sha256'] == CON['scopePackage']['scopeSha256'], 'scope table is not the contract file'
assert sha(gp(PR['source']['fbx'])) == PR['source']['sha256'] and sha(gp(PR['page']['bc'])) == PR['page']['bcSha256'] == M['reuseTextures'][0]['sha256'] and sha(gp(PR['page']['orm'])) == PR['page']['ormSha256'] == M['reuseTextures'][1]['sha256']
rows = json.load(open(SCOPEP, encoding='utf-8'))[PR['scope']['selector'].split('.')[0]][PR['scope']['selector'].split('.')[1]]
MAPSHA = hashlib.sha256(json.dumps(rows, separators=(',', ':')).encode('utf-8')).hexdigest()
assert MAPSHA == PR['scope']['mappingSha256'] == CON['sourceScope']['mappingSha256'], 'face table differs from the reviewed mapping'
SEL = [r[0] for r in rows]; BF = np.array([r[1] for r in rows], np.int64); nS = len(BF)
assert SEL == CON['sourceScope']['sourceFaceIds'] and BF.tolist() == CON['sourceScope']['baseTriangleIds'] and nS == CON['sourceScope']['count'] == len(set(BF.tolist())) == len(set(SEL))
assert all(r[2] == M['oldSelectedSlot'] and r[3] == PR['page']['role']['name'] for r in rows)
base = k1_fbx.batch_models(BASEP)[PID]; src = k1_fbx.batch_models(gp(PR['source']['fbx']), wanted={PID})[PID]; nT = len(base['starts'])
TS, OS = M['targetSlotIndex'], M['oldSelectedSlotIndex']
assert base['slots'] == M['slots'] and nT == CON['geometry']['triangles'] and (base['sizes'] == 3).all() and (src['sizes'] == 3).all()
assert base['slots'][TS] == M['targetSlot'] and base['slots'][OS] == M['oldSelectedSlot'] and (base['mat'][BF] == OS).all(), 'a selected triangle is not on mat_0239 in the base'
CI = base['starts'][BF][:, None] + np.arange(3)[None, :]; CS = src['starts'][np.array(SEL)][:, None] + np.arange(3)[None, :]              # corner indices: base, source
DEV = {'position': float(np.abs(src['V'][src['corners'][CS]] - base['V'][base['corners'][CI]]).max()), 'normal': float(np.abs(src['N'][CS] - base['N'][CI]).max()),
       'uv0': float(np.abs(src['UV']['UVMap'][CS] - base['UV']['UVMap'][CI]).max()), 'uv1': float(np.abs(src['UV']['SourceProjection'][CS] - base['UV']['SourceProjection'][CI]).max())}
assert max(DEV.values()) < 2e-6 and all(src['slots'][src['mat'][s]] == M['oldSelectedSlot'] for s in SEL), ('a base triangle differs from its source face', DEV)
LOG = {'task': PR['task'], 'attempt': PR['attempt'], 'part': PID, 'contract': PR['contract'], 'base': {'path': PR['base']['fbx'], 'sha256': PR['base']['sha256'], 'triangles': nT, 'slots': base['slots']},
       'scope': {'path': PR['scope']['path'], 'sha256': PR['scope']['sha256'], 'selector': PR['scope']['selector'], 'mappingSha256': MAPSHA},
       'selection': {'faces': nS, 'sourceFaceRange': [min(SEL), max(SEL)], 'baseTriangleRange': [int(BF.min()), int(BF.max())], 'slotInBase': M['oldSelectedSlot'],
                     'maxDeviationFromSource': {k: float('%.3g' % v) for k, v in DEV.items()}, 'tolerance': 2e-6}}
# ---------------------------------------------------------------- the island (file frame: metres x 100 = cm, x forward, -y starboard, z up; right-handed, outward = +cross)
Vm = base['V'][base['corners'][CI]]; P = Vm * 100.0; cr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); A = np.linalg.norm(cr, axis=1) / 2
nrm = cr.sum(0); nrm /= np.linalg.norm(nrm); fwd = np.array([1.0, 0.0, 0.0]); vax = fwd - nrm * float(fwd @ nrm); vax /= np.linalg.norm(vax); uax = np.cross(vax, nrm)
assert np.allclose(np.cross(uax, vax), nrm, atol=1e-12); FN = cr / np.maximum(2 * A, 1e-18)[:, None]; cosang = FN[A > 1e-6] @ nrm; assert cosang.min() > 0.05, ('a selected face is seen from behind in the island plane', cosang.min())
wid = {}; W = np.zeros((nS, 3), np.int64); WPl = []
for f in range(nS):
    for c in range(3):
        k = tuple(np.round(Vm[f, c] / 1e-5).astype(np.int64))
        if k not in wid: wid[k] = len(wid); WPl.append(P[f, c])
        W[f, c] = wid[k]
WP = np.array(WPl); Q = np.stack([WP @ uax, WP @ vax], 1); L = np.ptp(Q, axis=0); S = PR['page']['size']; E = U['usablePixelEdges']; X0, X1 = E['x']; Y0, Y1 = E['y']; g = PR['island']['guardPx']
assert S == 2048 and abs(X0 / S - U['uBounds'][0]) < 1e-12 and abs(X1 / S - U['uBounds'][1]) < 1e-12 and abs(1 - Y1 / S - U['vBounds'][0]) < 1e-12 and abs(1 - Y0 / S - U['vBounds'][1]) < 1e-12
CR = PR['page']['cleanRectPx']; assert [X0 - CR['x'], CR['x'] + CR['w'] - X1, Y0 - CR['y'], CR['y'] + CR['h'] - Y1] == [U['minimumInsetPx']] * 4, 'contract edges are not the 8 px inset of the clean rectangle'
Wd, Hd = (X1 - X0) - 2 * g, (Y1 - Y0) - 2 * g; s_plain = min(Wd / L[0], Hd / L[1]); s_turn = min(Wd / L[1], Hd / L[0]); TURN = bool(s_turn > s_plain); SCALE = max(s_plain, s_turn)
if TURN: Q = np.stack([Q[:, 1], -Q[:, 0]], 1); uax, vax = vax, -uax                                               # quarter turn, still U x V = normal
mid = (Q.min(0) + Q.max(0)) / 2; PX = np.stack([(X0 + X1) / 2 + SCALE * (Q[:, 0] - mid[0]), (Y0 + Y1) / 2 - SCALE * (Q[:, 1] - mid[1])], 1)   # page pixels, x right, y down from the top
UV = np.stack([PX[:, 0] / S, 1.0 - PX[:, 1] / S], 1).astype(np.float32).astype(np.float64)
assert (UV[:, 0] > U['uBounds'][0]).all() and (UV[:, 0] < U['uBounds'][1]).all() and (UV[:, 1] > U['vBounds'][0]).all() and (UV[:, 1] < U['vBounds'][1]).all(), 'island leaves the contract region'
T2 = UV[W]; det = (T2[:, 1, 0] - T2[:, 0, 0]) * (T2[:, 2, 1] - T2[:, 0, 1]) - (T2[:, 2, 0] - T2[:, 0, 0]) * (T2[:, 1, 1] - T2[:, 0, 1]); assert (det[A > 1e-3] > 0).all(), 'a face is mirrored in the island'
# ---------------------------------------------------------------- the FBX: base tree, three array properties
doc = fx.read(BASEP); assert fx.write_bytes(doc) == doc['bytes'], 'writer does not reproduce the base file'
objs = next(n for n in doc['top'] if n.name == 'Objects'); geo = objs.one('Geometry'); mats = objs.find('Material'); assert [fx.value(m.props[1]).split(b'\x00')[0].decode() for m in mats] == base['slots']
lm = geo.one('LayerElementMaterial'); arr = fx.value(lm.one('Materials').props[0]); assert fx.value(lm.one('MappingInformationType').props[0]) == b'ByPolygon' and len(arr) == nT and (arr[BF] == OS).all()
arr2 = arr.copy(); arr2[BF] = TS; lm.one('Materials').props[0] = fx.array('i', arr2)
uvl = next(l for l in geo.find('LayerElementUV') if fx.value(l.one('Name').props[0]) == b'UVMap')
assert fx.value(uvl.one('MappingInformationType').props[0]) == b'ByPolygonVertex' and fx.value(uvl.one('ReferenceInformationType').props[0]) == b'IndexToDirect'
uv = fx.value(uvl.one('UV').props[0]); uvi = fx.value(uvl.one('UVIndex').props[0]); n0 = len(uv) // 2; assert len(uvi) == len(base['corners'])
uvi2 = uvi.copy(); OLDI = uvi[CI].copy(); uvi2[CI] = n0 + W
uvl.one('UV').props[0] = fx.array('d', np.concatenate([uv, UV.ravel()])); uvl.one('UVIndex').props[0] = fx.array('i', uvi2)
FBXP = os.path.join(OUT, 'fbx', PID + '.fbx'); tmp = FBXP + '.tmp'; open(tmp, 'wb').write(fx.write_bytes(doc)); os.replace(tmp, FBXP)
cand = k1_fbx.batch_models(FBXP)[PID]; other = np.ones(len(base['corners']), bool); other[CI.ravel()] = False; chg = np.nonzero(cand['mat'] != base['mat'])[0]
assert cand['slots'] == base['slots'] and np.array_equal(chg, np.sort(BF)) and (cand['mat'][BF] == TS).all()
assert np.array_equal(cand['V'], base['V']) and np.array_equal(cand['corners'], base['corners']) and np.array_equal(cand['N'], base['N']) and np.array_equal(cand['UV']['SourceProjection'], base['UV']['SourceProjection'])
assert np.array_equal(cand['UV']['UVMap'][other], base['UV']['UVMap'][other]) and np.array_equal(cand['UV']['UVMap'][CI.ravel()], UV[W].reshape(-1, 2))
counts = lambda mm: {s: int((mm['mat'] == i).sum()) for i, s in enumerate(mm['slots'])}
LOG['fbx'] = {'path': 'fbx/%s.fbx' % PID, 'sha256': sha(FBXP), 'bytes': os.path.getsize(FBXP), 'triangles': int(len(cand['starts'])), 'slots': cand['slots'], 'writerReproducesBase': True,
              'slotCounts': {'base': counts(base), 'candidate': counts(cand)}, 'uvEntries': {'base': int(n0), 'added': len(wid)}, 'changedRecords': ['LayerElementMaterial/Materials', 'LayerElementUV UVMap/UV', 'LayerElementUV UVMap/UVIndex']}
# ---------------------------------------------------------------- face map and delta
ORG = np.array({p['id']: p for p in json.load(open(gp('Starship-Unreal-Lab/SourceData/import-manifest.json'), encoding='utf-8'))['parts']}[PID]['origin'], float)
ue = lambda v: [round(float(x), 4) for x in (v * FL)]; pb = [float(PX[:, 0].min()), float(PX[:, 1].min()), float(PX[:, 0].max()), float(PX[:, 1].max())]
ISL = {'kind': 'one planar island, one scale', 'faces': nS, 'vertices': len(wid), 'areaM2': round(float(A.sum() / 1e4), 3),
       'normalUe': ue(nrm), 'uAxisUe': ue(uax), 'vAxisUe': ue(vax), 'quarterTurn': TURN,
       'orientation': 'U (page x, to the right) = %s; V (page up, FBX v) = %s; U x V = outward normal, so no face is mirrored' % (
           'ship forward' if TURN else 'to starboard', 'to port' if TURN else 'ship forward'),
       'scalePxPerCm': round(float(SCALE), 6), 'sizeCm': [round(float(x), 2) for x in np.ptp(Q, axis=0)], 'sizePx': [round(pb[2] - pb[0], 3), round(pb[3] - pb[1], 3)],
       'pagePixelBox': [round(x, 3) for x in pb], 'pagePixelRule': '2048 x 2048, origin top-left, x right, y down; FBX u = x / 2048, v = 1 - y / 2048',
       'uvBox': {'u': [float(UV[:, 0].min()), float(UV[:, 0].max())], 'v': [float(UV[:, 1].min()), float(UV[:, 1].max())]},
       'contractPixelEdges': E, 'contractUvBounds': {'u': U['uBounds'], 'v': U['vBounds']}, 'guardPx': g,
       'marginToContractEdgesPx': {'left': round(pb[0] - X0, 3), 'right': round(X1 - pb[2], 3), 'top': round(pb[1] - Y0, 3), 'bottom': round(Y1 - pb[3], 3)},
       'marginToCleanRectanglePx': {'left': round(pb[0] - CR['x'], 3), 'right': round(CR['x'] + CR['w'] - pb[2], 3), 'top': round(pb[1] - CR['y'], 3), 'bottom': round(CR['y'] + CR['h'] - pb[3], 3)},
       'faceTiltToPlane': {'minCos': round(float(cosang.min()), 4), 'areaWeightedMeanCos': round(float((cosang * A[A > 1e-6]).sum() / A[A > 1e-6].sum()), 4),
                           'note': 'a planar projection: a tilted face gets fewer texels by its cosine; harmless here because the region is one constant value'}}
idn = {'part': PID, 'contract': PR['contract'], 'base': {'path': PR['base']['fbx'], 'sha256': PR['base']['sha256']}, 'scope': {'path': PR['scope']['path'], 'sha256': PR['scope']['sha256'], 'mappingSha256': MAPSHA},
       'candidate': {'path': 'fbx/%s.fbx' % PID, 'sha256': LOG['fbx']['sha256']}}
json.dump(dict(idn, rule='sourceFace = polygon index of batch_013.fbx part_02484; baseTriangle = polygon index of the base FBX and of this candidate (the polygon order is unchanged)',
               columns=['sourceFace', 'baseTriangle', 'slotBefore', 'slotAfter', 'role'], slotBefore={'index': OS, 'name': M['oldSelectedSlot']}, slotAfter={'index': TS, 'name': M['targetSlot']},
               faces=[[int(s), int(b), M['oldSelectedSlot'], M['targetSlot'], PR['page']['role']['name']] for s, b in zip(SEL, BF)]),
          open(os.path.join(OUT, 'data', 'face-map.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False)
OLDUV = uv.reshape(-1, 2)
json.dump(dict(idn, material={'changedTriangles': nS, 'from': {'index': OS, 'name': M['oldSelectedSlot']}, 'to': {'index': TS, 'name': M['targetSlot']}, 'baseTriangleRange': [int(BF.min()), int(BF.max())],
                              'contiguous': bool(BF.max() - BF.min() + 1 == nS), 'slotCounts': LOG['fbx']['slotCounts'], 'materialInstance': M['materialInstance'], 'newSlots': 0, 'newTextures': 0, 'newMaterialInstances': 0},
               uv0={'layer': 'UVMap', 'entriesInBase': int(n0), 'entriesAdded': len(wid), 'firstAddedIndex': int(n0), 'changedCorners': int(CI.size), 'oldEntries': 'kept in place and in value', 'island': ISL,
                    'vertexColumns': ['uvIndex', 'u', 'v', 'pagePxX', 'pagePxY', 'xUeCm', 'yUeCm', 'zUeCm'],
                    'vertices': [[int(n0 + i), float(UV[i, 0]), float(UV[i, 1]), round(float(PX[i, 0]), 4), round(float(PX[i, 1]), 4)] + [round(float(x), 3) for x in (WP[i] * FL + ORG)] for i in range(len(wid))],
                    'cornerColumns': ['baseTriangle', 'corner', 'oldUvIndex', 'oldU', 'oldV', 'newUvIndex'],
                    'corners': [[int(BF[f]), c, int(OLDI[f, c]), float(OLDUV[OLDI[f, c], 0]), float(OLDUV[OLDI[f, c], 1]), int(n0 + W[f, c])] for f in range(nS) for c in range(3)]},
               untouched='every other property of the file keeps the base bytes: see cpu-report.json'),
          open(os.path.join(OUT, 'data', 'delta.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False)
LOG['island'] = ISL; LOG['seconds'] = round(time.time() - T0, 1)
json.dump(LOG, open(os.path.join(OUT, 'data', 'build-log.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('K9_BUILD_OK', json.dumps({'fbx': LOG['fbx'], 'island': {k: ISL[k] for k in ('vertices', 'quarterTurn', 'orientation', 'scalePxPerCm', 'sizeCm', 'sizePx', 'pagePixelBox', 'marginToContractEdgesPx', 'marginToCleanRectanglePx', 'faceTiltToPlane')}}, ensure_ascii=False))
