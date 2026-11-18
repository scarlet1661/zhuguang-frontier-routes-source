# ART-WORLD-11 candidate-crew-module-p0 (Claude, MAIN616): check of the candidate FBX against LOD0 of the shared service module. numpy only.
#   file       every FBX node of the LOD0 template is kept; only 11 geometry arrays and the two object names differ
#   protected  every copied triangle (all of body, top, windows, tank_port_pipe, tank_stbd, tank_stbd_pipe, crate_0, crate_1, and the tank_port
#              wall, bands and rear end) equals its LOD0 source corner by corner: position, normal, UV0, tangent, binormal, slot, smoothing;
#              slot names and order; bounding box
#   envelope   head and ring face inside the tank envelope of LOD0 (radius 7.25 m about the tank axis, x 88 .. 89.6); saddle and mount pad
#              inside their box under the tank and inside the bounding box of the module
#   quality    areas, native degenerate rule (float32), winding against normals, unit frames, UV scale, coplanar overlaps over the whole mesh,
#              open edges of the new parts and where they lie
#   site       the row placement, the neighbour reuse03 (dark link), deck clearance, size on screen at the berth pose
#   access     READ ONLY backup: what the module and the link offer as a service entrance seen from the berth
# Usage: python m1_check.py <candidate fbx> <build-report.json> <out json>
import os, sys, json, math
import numpy as np
sys.dont_write_bytecode = True
from m1_common import *
CAND, BRP, OUTJ = sys.argv[1:4]; BR = jl(BRP); assert BR['candidate']['sha256'] == sha(CAND); B = source(0); C = Mesh(CAND); N = len(C.TRI); FAIL = []; PAR = BR['parameters']; SRCO = np.array(BR['sourceOrdinalOfEachTriangle']); assert len(SRCO) == N
def need(ok, what):
    if not ok: FAIL.append(what)
    return bool(ok)
REP = {'task': 'MAIN616', 'unit': 'metres in the source frame S unless stated', 'candidate': {'sha256': sha(CAND), 'triangles': N, 'model': C.model}, 'baselineLOD0': {'sha256': S_['fbx0']['sha256'], 'triangles': int(len(B.TRI))}}
# ---- file
diff = []
def cmp(a, b, path):
    p = path + '/' + a.name
    if a.name != b.name or len(a.kids) != len(b.kids): diff.append(p + ' (structure)'); return
    if list(a.props) != list(b.props): diff.append(p)
    for x, y in zip(a.kids, b.kids): cmp(x, y, p)
for x, y in zip(B.doc['top'], C.doc['top']): cmp(x, y, '')
ALLOWED = {'Vertices', 'PolygonVertexIndex', 'Edges', 'Normals', 'NormalsIndex', 'UV', 'UVIndex', 'Tangents', 'Binormals', 'Materials', 'Smoothing', 'Model', 'Geometry'}
REP['file'] = {'templateRoundTrip': need(K.write_bytes(B.doc) == open(B.path, 'rb').read(), 'writer round trip'), 'nodesThatDiffer': diff, 'onlyGeometryArraysAndTwoNames': need(len(diff) == 13 and all(d.rsplit('/', 1)[1] in ALLOWED for d in diff), 'unexpected node differs'), 'slots': C.slots, 'slotsAsContract': need(C.slots == SLOTS, 'slots')}
# ---- protected
kept = SRCO >= 0; dst = np.where(kept)[0]; src = SRCO[dst]; removed = sorted(set(range(len(B.TRI))) - set(src.tolist())); assert removed == BR['removedSourceTriangles']['lod0Ordinals'] and len(set(src.tolist())) == len(src) and (np.diff(src) > 0).all()
same = {'position': bool(np.array_equal(C.VR[C.TRI[dst]], B.VR[B.TRI[src]])), 'normal': bool(np.array_equal(C.N[dst], B.N[src])), 'uv0': bool(np.array_equal(C.UV[dst], B.UV[src])), 'tangent': bool(np.array_equal(C.TAN[dst], B.TAN[src])), 'binormal': bool(np.array_equal(C.BIN[dst], B.BIN[src])),
        'slot': bool(np.array_equal(C.MAT[dst], B.MAT[src])), 'smoothing': bool(np.array_equal(C.SMO[dst], B.SMO[src]))}; per = {}
for g_ in dict.fromkeys(B.group): a = [i for i, x in enumerate(B.group) if x == g_]; per[g_] = {'lod0Triangles': len(a), 'copied': int(np.isin(a, src).sum()), 'removed': int(len(a) - np.isin(a, src).sum())}
box = lambda V: [V.reshape(-1, 3).min(0).round(6).tolist(), V.reshape(-1, 3).max(0).round(6).tolist()]
REP['protected'] = {'copiedTriangles': int(len(dst)), 'sameOrderAsTheSource': True, 'identical': same, 'allIdentical': need(all(same.values()), 'a copied triangle differs'), 'perElement': per, 'onlyTankPortLostTriangles': need(all(v['removed'] == 0 for k, v in per.items() if k != 'tank_port') and per['tank_port']['removed'] == 168, 'removed set'),
                    'removedFromTankPort': BR['removedSourceTriangles']['what'], 'boundsRawCm': {'candidate': box(C.VR[C.TRI]), 'lod0': box(B.VR[B.TRI])}, 'boundsEqual': need(box(C.VR[C.TRI]) == box(B.VR[B.TRI]), 'bounding box'), 'pivotAndRotation': 'the Model node (Lcl Rotation, pivot at the raw origin) is the template node, unchanged'}
# ---- envelope
new = np.where(~kept)[0]; el = {}
for e in BR['elements']:
    for i in range(e['firstTriangle'], e['lastTriangle'] + 1): el[i] = e['element']
hd = np.array([i for i in new if el[i] == 'tank_port']); sd = np.array([i for i in new if el[i] != 'tank_port']); Ph = C.P[hd]; rh = np.hypot(Ph[..., 1] - AXIS_Y, Ph[..., 2] - AXIS_Z); t0 = np.array([i for i, x in enumerate(B.group) if x == 'tank_port']); r0 = np.hypot(B.P[t0][..., 1] - AXIS_Y, B.P[t0][..., 2] - AXIS_Z); Ps = C.P[sd]; MP = PAR['mountPad']
REP['envelope'] = {'newTriangles': int(len(new)), 'head': {'triangles': int(len(hd)), 'radiusAboutTheTankAxisM': round(float(rh.max()), 4), 'lod0TankRadiusM': round(float(r0.max()), 4), 'xRange': [round(float(Ph[..., 0].min()), 4), round(float(Ph[..., 0].max()), 4)], 'lod0TankFrontX': 88.0,
                            'inside': need(rh.max() <= r0.max() + 1e-6 and Ph[..., 0].min() >= 88.0 - 1e-6 and Ph[..., 0].max() <= PAR['firstBand']['frontX'] + 1e-6, 'head envelope')},
                   'saddleAndMountPad': {'triangles': int(len(sd)), 'boxS': [Ps.reshape(-1, 3).min(0).round(4).tolist(), Ps.reshape(-1, 3).max(0).round(4).tolist()], 'belowTheTankAxisByAtLeastM': round(float(AXIS_Z - Ps[..., 2].max()), 3), 'widthAcrossM': round(float(Ps[..., 1].max() - Ps[..., 1].min()), 3), 'tankWidthM': 14.5,
                                         'underTheTankInsideItsWidthAndTheModuleBox': need(Ps[..., 2].max() < AXIS_Z and abs(Ps[..., 1] - AXIS_Y).max() <= 7.25 and Ps[..., 2].min() >= 30.0 and Ps[..., 0].min() >= 88.0 and Ps[..., 0].max() <= 98.0 + 1e-6, 'saddle box'),
                                         'note': 'this is new volume under the tank (the tank had no support of its own); it stays inside the width of the tank and above the underside of the body, so the bounding box of the module is unchanged'}}
# ---- quality
raw = C.VR[C.TRI]; cr = np.cross(raw[:, 1] - raw[:, 0], raw[:, 2] - raw[:, 0]); area = np.linalg.norm(cr, axis=1) / 2; rf = raw.astype(np.float32); c32 = np.cross(rf[:, 1] - rf[:, 0], rf[:, 2] - rf[:, 0]).astype(np.float64); gdir = cr / np.linalg.norm(cr, axis=1)[:, None]; dots = np.einsum('tcj,tj->tc', C.N, gdir)
ua = np.abs((C.UV[:, 1, 0] - C.UV[:, 0, 0]) * (C.UV[:, 2, 1] - C.UV[:, 0, 1]) - (C.UV[:, 2, 0] - C.UV[:, 0, 0]) * (C.UV[:, 1, 1] - C.UV[:, 0, 1])) / 2; mpu = np.sqrt(area / 1e4 / ua); n_all = gdir; d_all = np.einsum('ij,ij->i', n_all, raw[:, 0])
def clip_area(T1, T2):
    def ar_(pp): return 0.5 * abs(sum(pp[i][0] * pp[(i + 1) % len(pp)][1] - pp[(i + 1) % len(pp)][0] * pp[i][1] for i in range(len(pp)))) if len(pp) >= 3 else 0.0
    def ccw(t): return t if (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[1][1] - t[0][1]) * (t[2][0] - t[0][0]) > 0 else [t[0], t[2], t[1]]
    out = ccw([np.array(p) for p in T1]); c2 = ccw([np.array(p) for p in T2])
    for i in range(3):
        a, b = c2[i], c2[(i + 1) % 3]; inp, out = out, []; side = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        for j in range(len(inp)):
            p, q = inp[j], inp[(j + 1) % len(inp)]; sp, sq = side(p), side(q)
            if sp >= 0: out.append(p)
            if (sp > 0 and sq < 0) or (sp < 0 and sq > 0): out.append(p + (q - p) * sp / (sp - sq))
        if not out: return 0.0
    return ar_(out)
cop = []; par_ = np.abs(n_all @ n_all.T) > 1 - 1e-9
for i in range(N):
    for j in np.nonzero(par_[i, i + 1:])[0] + i + 1:
        s = 1.0 if n_all[i] @ n_all[j] > 0 else -1.0
        if abs(d_all[i] - s * d_all[j]) > 1e-4: continue
        ax = int(np.argmax(np.abs(n_all[i]))); uvx = [m for m in range(3) if m != ax]; ov = clip_area(raw[i][:, uvx], raw[j][:, uvx]) / abs(n_all[i][ax])
        if ov > 0.01: cop.append({'a': int(i), 'b': int(j), 'overlapCm2': round(float(ov), 4), 'bothCopiedFromTheSource': bool(kept[i] and kept[j])})
key = lambda p: tuple(np.round(p, 3)); eu = {}
for f in range(N):
    for j in range(3): a, b = key(raw[f, j]), key(raw[f, (j + 1) % 3]); eu.setdefault((min(a, b), max(a, b)), []).append(int(f))
def open_edges(sel): s = set(sel.tolist()); return [k for k, v in eu.items() if len(v) == 1 and v[0] in s]
oh = open_edges(hd); os_ = open_edges(sd); xf = PAR['saddle']['frontX']; where = {'saddle front on the tank wall': 0, 'saddle cheeks on the tank wall and on the mount pad': 0, 'saddle top and bottom on the mount pad or in the tank': 0, 'mount pad on the end wall of the body (x = 98)': 0, 'other': 0}
for a, b in os_:
    xa, xb = a[0] / 100 + ORG[0], b[0] / 100 + ORG[0]
    if abs(xa - 98.0) < 1e-5 and abs(xb - 98.0) < 1e-5: where['mount pad on the end wall of the body (x = 98)'] += 1
    elif abs(xa - xf) < 1e-5 and abs(xb - xf) < 1e-5: where['saddle front on the tank wall'] += 1
    elif abs(xa - MP['x'][0]) < 1e-5 and abs(xb - MP['x'][0]) < 1e-5: where['saddle top and bottom on the mount pad or in the tank'] += 1 if abs(a[2] - b[2]) < 1e-5 else 0; where['saddle cheeks on the tank wall and on the mount pad'] += 0 if abs(a[2] - b[2]) < 1e-5 else 1
    elif abs(a[2] - b[2]) < 1e-5 and abs(a[1] - b[1]) < 1e-5: where['saddle cheeks on the tank wall and on the mount pad'] += 1
    elif abs(xa - xb) < 1e-5: where['saddle top and bottom on the mount pad or in the tank'] += 1
    else: where['other'] += 1
REP['quality'] = {'minAreaCm2': {'new': float('%.4g' % area[new].min()), 'copied': float('%.4g' % area[kept].min())}, 'nativeDegenerateDropSimulated': int(((c32 ** 2).sum(1) < 1e-8).sum()), 'windingAlongNormals': need(bool((dots.sum(1) > 0).all()), 'winding'),
                  'cornersWithShadingNormalBehindTheFaceNew': int((dots[new] <= 0).sum()), 'minShadingNormalDotGeometricNew': round(float(dots[new].min()), 3), 'normalLengthError': float('%.2g' % np.abs(np.linalg.norm(C.N, axis=2) - 1).max()),
                  'tangentLengthErrorNew': float('%.2g' % np.abs(np.linalg.norm(C.TAN[new], axis=2) - 1).max()), 'tangentDotNormalMaxNew': float('%.2g' % np.abs(np.einsum('tcj,tcj->tc', C.TAN[new], C.N[new])).max()), 'binormalLengthErrorNew': float('%.2g' % np.abs(np.linalg.norm(C.BIN[new], axis=2) - 1).max()),
                  'metresPerUvUnit': {'new': [round(float(mpu[new].min()), 3), round(float(np.median(mpu[new])), 3), round(float(mpu[new].max()), 3)], 'copied': [round(float(mpu[kept].min()), 3), round(float(np.median(mpu[kept])), 3), round(float(mpu[kept].max()), 3)]},
                  'coplanarOverlapsOver1mm2': cop, 'coplanarOverlapsThatInvolveANewFace': sum(not c['bothCopiedFromTheSource'] for c in cop), 'trianglePairsTested': int(N * (N - 1) // 2),
                  'openEdges': {'headAndRingFace': len(oh), 'headNote': 'the head and the ring face are welded to the kept band: no open edge', 'saddleAndMountPad': {'count': len(os_), 'where': where, 'note': 'saddle and pad are open sheets seated on the tank wall, on each other and on the end wall of the body; every open edge lies on the face it is seated on, or inside the tank'}}}
need(REP['quality']['nativeDegenerateDropSimulated'] == 0 and REP['quality']['coplanarOverlapsThatInvolveANewFace'] == 0 and REP['quality']['cornersWithShadingNormalBehindTheFaceNew'] == 0 and len(oh) == 0 and where['other'] == 0, 'quality')
# ---- site and screen
cam = berth_camera(); allS = s2site(C.P); sS = s2site(Ps); hS = s2site(Ph); pxh, zh = project(cam, hS.reshape(-1, 3)); pxs, zs = project(cam, sS.reshape(-1, 3)); axis0 = s2site(np.array([88.0, AXIS_Y, AXIS_Z])); view = cam['eye'] - axis0; off = math.degrees(math.acos(abs(view @ sdir2site(np.array([-1.0, 0.0, 0.0]))) / np.linalg.norm(view)))
def px_len(a, b): q, _ = project(cam, np.array([s2site(a), s2site(b)])); return float(np.linalg.norm(q[1] - q[0]))
L3 = jl(gp(S_['assembly']['path'])); r3 = [x for x in L3['pieces'] if x['id'] == 'belt_mine/reuse03'][0]; SD = PAR['saddle']; dy = SD['wallRadiusM'] * math.cos(math.radians(SD['cheekAngleDeg'])); zt = AXIS_Z - SD['wallRadiusM'] * math.sin(math.radians(SD['cheekAngleDeg'])); DECK_TOP = -2.05
REP['site'] = {'row': {'id': ROW['id'], 'asset': ROW['asset'], 'forcedLod': ROW.get('forcedLod'), 'locationM': LOC.tolist()}, 'moduleBoxSiteM': [allS.reshape(-1, 3).min(0).round(3).tolist(), allS.reshape(-1, 3).max(0).round(3).tolist()], 'rowBoundsOfTheAssemblyM': (np.array(ROW['boundsUeCm']) / 100).tolist(),
               'saddleAndPadBoxSiteM': [sS.reshape(-1, 3).min(0).round(3).tolist(), sS.reshape(-1, 3).max(0).round(3).tolist()], 'saddleUndersideAboveTheDeckTopM': round(float(sS[..., 2].min()) - DECK_TOP, 3), 'reuse03BoundsSiteM': (np.array(r3['boundsUeCm']) / 100).round(3).tolist(),
               'gapBetweenSaddleAndReuse03BoxAlongSiteXM': round(float(np.array(r3['boundsUeCm'])[0][0] / 100 - sS[..., 0].max()), 3), 'collision': 'not part of this mesh: the row keeps its asset for queries, the candidate is a visual mesh only'}
need(REP['site']['saddleUndersideAboveTheDeckTopM'] > 0 and REP['site']['gapBetweenSaddleAndReuse03BoxAlongSiteXM'] > 0, 'site clearance')
REP['screen'] = {'pose': 'berth-wide of the contract captures', 'distanceToTheTankEndM': round(float(np.linalg.norm(view)), 1), 'viewOffTheTankAxisDeg': round(off, 1), 'pixelsPerMetreAtTheTank': round(640 / math.tan(math.radians(26)) / float(zh.mean()), 2),
                 'headBoxPx720': [pxh.min(0).round(1).tolist(), pxh.max(0).round(1).tolist()], 'saddleAndPadBoxPx720': [pxs.min(0).round(1).tolist(), pxs.max(0).round(1).tolist()],
                 'sizesPx': {'headDiameter': round(px_len(np.array([89.6, AXIS_Y, AXIS_Z + 6.75]), np.array([89.6, AXIS_Y, AXIS_Z - 6.75])), 1), 'headDepthAlongTheAxis': round(px_len(np.array([88.0, AXIS_Y, AXIS_Z]), np.array([89.6, AXIS_Y, AXIS_Z])), 1),
                             'ringFaceWidth': round(px_len(np.array([89.6, AXIS_Y, AXIS_Z + 6.75]), np.array([89.6, AXIS_Y, AXIS_Z + 7.25])), 1), 'saddleCheekLength': round(px_len(np.array([SD['frontX'], AXIS_Y + dy, zt]), np.array([MP['x'][0], AXIS_Y + dy, zt])), 1),
                             'saddleCheekHeight': round(px_len(np.array([SD['frontX'], AXIS_Y + dy, zt]), np.array([SD['frontX'], AXIS_Y + dy, SD['bottomZ']])), 1)}, 'note': 'geometric projection only (no hiding); whether a feature can be told apart is judged on the frames'}
# ---- access (read only)
V3, F3 = read_obj(os.path.join(W02, 'obj', 'SM_W02_Meadow_HangarLink_LOD2.obj')); M3 = Mesh(os.path.join(W02, 'fbx', 'SM_W02_Meadow_HangarLink_LOD2.fbx')); assert len(F3) == len(M3.TRI); Rm = np.array([r3['xAxisUe'], r3['yAxisUe'], r3['zAxisUe']]).T
S3 = (M3.VR[M3.TRI][..., [1, 0, 2]].reshape(-1, 3) / 100.0 @ Rm.T + np.array(r3['locationUeCm']) / 100.0).reshape(-1, 3, 3); eb = {}
for g_ in sorted(set(x[1] for x in F3)): P = S3[[i for i, x in enumerate(F3) if x[1] == g_]].reshape(-1, 3); eb[g_] = {'triangles': int(len(P) // 3), 'boxSiteM': [P.min(0).round(3).tolist(), P.max(0).round(3).tolist()]}
A3 = S3.reshape(-1, 3); body = np.array([i for i, x in enumerate(B.group) if x == 'body']); bS = s2site(B.P[body]).reshape(-1, 3); west = A3[A3[:, 0] < A3[:, 0].min() + 0.5]
REP['access'] = {'readOnly': True, 'moduleElements': list(dict.fromkeys(B.group)), 'moduleHasADoorOrHatchElement': False, 'linkRow': {'id': r3['id'], 'asset': r3['asset'], 'sourceFbx': rel(M3.path), 'sha256': sha(M3.path), 'triangles': int(len(M3.TRI)), 'elements': eb}, 'linkBoxSiteM': [A3.min(0).round(3).tolist(), A3.max(0).round(3).tolist()],
                 'linkWestEndSiteM': {'x': round(float(A3[:, 0].min()), 3), 'y': [round(float(west[:, 1].min()), 3), round(float(west[:, 1].max()), 3)], 'z': [round(float(west[:, 2].min()), 3), round(float(west[:, 2].max()), 3)]},
                 'moduleBodyBoxSiteM': [bS.min(0).round(3).tolist(), bS.max(0).round(3).tolist()], 'bodyEastWallX': round(float(bS[:, 0].max()), 3), 'bodySouthEndWallY': round(float(bS[:, 1].min()), 3), 'tankBoxSiteM': [s2site(B.P[t0]).reshape(-1, 3).min(0).round(3).tolist(), s2site(B.P[t0]).reshape(-1, 3).max(0).round(3).tolist()]}
a_ = REP['access']; yb = a_['bodySouthEndWallY']; y0, y1 = a_['linkWestEndSiteM']['y']; a_['measured'] = {'linkEndPassesTheEastWallByM': round(a_['bodyEastWallX'] - a_['linkWestEndSiteM']['x'], 3), 'widthOfTheLinkEndM': round(y1 - y0, 3), 'partOfThatWidthThatMeetsTheEastWallM': round(max(0.0, y1 - max(y0, yb)), 3),
                  'partThatPassesTheSouthEastCornerIntoTheOpenM': round(max(0.0, min(y1, yb) - y0), 3), 'clearFromThatPartToTheTankM': round(float(a_['linkWestEndSiteM']['x'] - a_['tankBoxSiteM'][1][0]), 3), 'linkUndersideAboveTheDeckTopM': round(a_['linkWestEndSiteM']['z'][0] - DECK_TOP, 3)}
REP['failed'] = FAIL; REP['passed'] = not FAIL; json.dump(REP, open(OUTJ, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('M1_CHECK', 'PASS' if not FAIL else 'FAIL %s' % FAIL); print('FILE', len(diff), REP['file']['onlyGeometryArraysAndTwoNames']); print('PROT', json.dumps({k: v for k, v in REP['protected'].items() if k not in ('boundsRawCm',)})); print('ENV', json.dumps(REP['envelope']))
print('QUAL', json.dumps({k: v for k, v in REP['quality'].items() if k != 'coplanarOverlapsOver1mm2'}), 'coplanar', len(cop), cop[:4]); print('SITE', json.dumps(REP['site'])); print('SCREEN', json.dumps(REP['screen'])); print('ACCESS', json.dumps(REP['access']['measured']), json.dumps(eb))
