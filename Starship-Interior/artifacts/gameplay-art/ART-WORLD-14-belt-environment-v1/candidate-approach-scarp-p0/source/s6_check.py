# ART-WORLD-14 candidate-approach-scarp-p0 (Claude, MAIN610): read-back check of the candidate FBX against the source FBX on raw file
# values (k6_fbxio, no Blender). Only what this candidate can have changed is checked.
#   file        every FBX node outside the ten edited geometry arrays is byte-identical; the vertex, normal and UV tables keep the source
#               values as an identical prefix
#   protected   the 9861 triangles outside the scope keep their ordinal, corner vertex ids, positions, normals, UV0, tangents, binormals,
#               slot and smoothing
#   perimeter   each of the 37 locked edges is used by exactly one new triangle and one protected triangle; whole mesh edge use as before
#   surface     every new corner lies on or inside the source facet it was cut from (signed distance along the facet normal <= 1e-6 m);
#               the changed region stays inside its own source box; whole mesh box unchanged; clearance to the protected boxes of scope.json
#   quality     triangle areas, UE degenerate-drop simulation, shading normal on the geometric side, unit tangents, winding convention,
#               UV0 inside the source UV box of the region, texel stretch per zone
#   views       the scoped region against both cameras of scope.json; rendered frames: pixels changed outside the scoped screen box
# Usage: python s6_check.py <work dir with fbx/, data/, views/> <out json>
import os, sys, json
import numpy as np
from PIL import Image
sys.dont_write_bytecode = True
from s6_region import *
W, OUTJ = sys.argv[1:3]; CAND = os.path.join(W, 'fbx', 'SM_W14_MotherRock.fbx'); A = Rock(SRC); B = Rock(CAND); CF = json.load(open(os.path.join(W, 'data', 'changed-faces.json'), encoding='utf-8')); FAIL = []; REP = {'source': {'sha256': sha(SRC)}, 'candidate': {'sha256': sha(CAND)}}
NFS, NFN = len(A.TRI), len(B.TRI); new_ord = np.array([t['ordinal'] for t in CF['newTriangles']]); prot = np.array([i for i in range(NFS) if i not in set(FACES)]); assert set(FACES) <= set(new_ord.tolist()) and len(new_ord) == NFN - NFS + 59
# ---- file
EDIT = {'Vertices', 'PolygonVertexIndex', 'Edges', 'Normals', 'NormalsIndex', 'UV', 'UVIndex', 'Tangents', 'Binormals', 'Materials', 'Smoothing'}
pa = {p: n for p, n in F.walk(A.doc['top'])}; pb = {p: n for p, n in F.walk(B.doc['top'])}; diff = sorted(p for p in pa if p not in pb or [bytes(x) for x in pa[p].props] != [bytes(x) for x in pb[p].props])
REP['file'] = {'nodesInSource': len(pa), 'nodesInCandidate': len(pb), 'nodesWithDifferentProperties': diff, 'allInsideTheEditedArrays': all(p.rsplit('/', 1)[-1].split('[')[0] in EDIT for p in diff) and set(pa) == set(pb),
               'tablePrefixIdentical': {'Vertices': bool(np.array_equal(B.VR[:len(A.VR)], A.VR)), 'Normals': bool(np.array_equal(B.NT[:len(A.NT)], A.NT)), 'UV': bool(np.array_equal(B.UT[:len(A.UT)], A.UT))}}
if not (REP['file']['allInsideTheEditedArrays'] and all(REP['file']['tablePrefixIdentical'].values())): FAIL.append('file')
# ---- protected triangles
pr = {'triangles': int(len(prot)), 'cornerVertexIds': bool(np.array_equal(A.TRI[prot], B.TRI[prot])), 'normalIndex': bool(np.array_equal(A.NI[prot], B.NI[prot])), 'uvIndex': bool(np.array_equal(A.UI[prot], B.UI[prot])), 'tangents': bool(np.array_equal(A.TAN[prot], B.TAN[prot])),
      'binormals': bool(np.array_equal(A.BIN[prot], B.BIN[prot])), 'slot': bool(np.array_equal(A.MAT[prot], B.MAT[prot])), 'smoothing': bool(np.array_equal(A.SMO[prot], B.SMO[prot])), 'cutFaceTriangles': int((A.MAT[prot] == 1).sum()), 'cutFaceTrianglesInCandidate': int((B.MAT == 1).sum())}
REP['protected'] = pr
if not all(v for k, v in pr.items() if isinstance(v, bool)) or pr['cutFaceTriangles'] != pr['cutFaceTrianglesInCandidate']: FAIL.append('protected')
# ---- perimeter and edge use
def edge_use(tri):
    d = {}
    for f in range(len(tri)):
        for j in range(3): e = (int(tri[f, j]), int(tri[f, (j + 1) % 3])); e = (min(e), max(e)); d.setdefault(e, []).append(f)
    return d
ea, eb = edge_use(A.TRI), edge_use(B.TRI); newset = set(new_ord.tolist()); lock = [(min(a, b), max(a, b)) for a, b in SCOPE['lockedBoundaryEdges']]
hist = lambda d: {str(k): int(v) for k, v in zip(*np.unique([len(v) for v in d.values()], return_counts=True))}
ok = [len(eb.get(e, [])) == 2 and sum(f in newset for f in eb[e]) == 1 for e in lock]
REP['perimeter'] = {'lockedEdges': len(lock), 'lockedEdgesWithOneNewAndOneProtectedTriangle': int(sum(ok)), 'edgeUseHistogramSource': hist(ea), 'edgeUseHistogramCandidate': hist(eb), 'lockedVertexPositionsIdentical': bool(np.array_equal(A.VR[CF['lockedPerimeterVertexLoop']], B.VR[CF['lockedPerimeterVertexLoop']]))}
if not all(ok) or set(hist(ea)) != set(hist(eb)) or hist(eb).get('1', 0) != hist(ea).get('1', 0): FAIL.append('perimeter')
# ---- surface: inward only
P = B.site(B.VR[B.TRI[new_ord]]); srcf = np.array([t['onSourceTriangle'] for t in CF['newTriangles']]); SA = A.site(A.VR[A.TRI[srcf]]); nA = sdir(A.NT[A.NI[srcf]].mean(1)); fn = np.cross(SA[:, 1] - SA[:, 0], SA[:, 2] - SA[:, 0]); fn *= np.sign(np.einsum('ij,ij->i', fn, nA))[:, None]; fn /= np.linalg.norm(fn, axis=1)[:, None]
out = np.einsum('tcj,tj->tc', P - SA[:, :1], fn); depth = -out; oldP = A.site(A.VR[A.TRI[FACES]]).reshape(-1, 3); newP = P.reshape(-1, 3); allA = A.site(A.VR[np.unique(A.TRI)]); allB = B.site(B.VR[np.unique(B.TRI)])
def sep(lo, hi, box): b0, b1 = np.array(box['min']) / 100.0, np.array(box['max']) / 100.0; return float(np.linalg.norm(np.maximum(0, np.maximum(lo - b1, b0 - hi))))
REP['surface'] = {'largestOutwardDistanceM': round(float(out.max()), 9), 'deepestPointM': round(float(depth.max()), 3), 'regionBoxSourceM': [oldP.min(0).round(3).tolist(), oldP.max(0).round(3).tolist()], 'regionBoxCandidateM': [newP.min(0).round(3).tolist(), newP.max(0).round(3).tolist()],
                  'regionBoxInsideSourceBox': bool((newP.min(0) >= oldP.min(0) - 1e-6).all() and (newP.max(0) <= oldP.max(0) + 1e-6).all()), 'wholeMeshBoxIdentical': bool(np.array_equal(allA.min(0), allB.min(0)) and np.array_equal(allA.max(0), allB.max(0))),
                  'clearanceToProtectedBoxesM': {k: {'source': round(sep(oldP.min(0), oldP.max(0), v), 3), 'candidate': round(sep(newP.min(0), newP.max(0), v), 3)} for k, v in SCOPE['protectedBoxesSiteCm'].items()}}
if out.max() > 1e-6 or not REP['surface']['regionBoxInsideSourceBox'] or not REP['surface']['wholeMeshBoxIdentical'] or any(v['candidate'] < v['source'] - 1e-6 for v in REP['surface']['clearanceToProtectedBoxesM'].values()): FAIL.append('surface')
# ---- quality
raw = B.VR[B.TRI[new_ord]]; cr = np.cross(raw[:, 1] - raw[:, 0], raw[:, 2] - raw[:, 0]); area = np.linalg.norm(cr, axis=1) / 2 / 1e4; rf = raw.astype(np.float32); c32 = np.cross(rf[:, 1] - rf[:, 0], rf[:, 2] - rf[:, 0]).astype(np.float64); L = np.linalg.norm(raw - np.roll(raw, -1, axis=1), axis=2).max(1) / 100.0
nn = B.NT[B.NI[new_ord]]; gdir = cr / np.linalg.norm(cr, axis=1)[:, None]; sA = np.sign(np.einsum('ij,ij->i', np.cross(A.VR[A.TRI[FACES, 1]] - A.VR[A.TRI[FACES, 0]], A.VR[A.TRI[FACES, 2]] - A.VR[A.TRI[FACES, 0]]), A.NT[A.NI[FACES]].mean(1))); assert len(set(sA.tolist())) == 1
dots = np.einsum('tcj,tj->tc', nn, gdir) * sA[0]; tan = B.TAN[new_ord]; bn = B.BIN[new_ord]; uv = B.UT[B.UI[new_ord]]; uvA = A.UT[A.UI[FACES]].reshape(-1, 2)
zone = np.array([t['zone'] for t in CF['newTriangles']]); st = {}
for zn in sorted(set(zone.tolist())):
    m = zone == zn; e3 = np.linalg.norm(raw[m][:, [1, 2, 0]] - raw[m], axis=2) / 100.0; eu = np.linalg.norm(uv[m][:, [1, 2, 0]] - uv[m], axis=2) * S_M; r = e3[eu > 0.05] / eu[eu > 0.05]; st[zn] = {'triangles': int(m.sum()), 'surfaceMetresPerChartMetre': {'median': round(float(np.median(r)), 3), 'max': round(float(r.max()), 3)}, 'minShadingNormalDotGeometric': round(float(dots[m].min()), 3)}
REP['quality'] = {'newTriangles': int(len(new_ord)), 'trianglesTotal': NFN, 'budget': CON['budgets']['lod0TrianglesMax'], 'minAreaM2': float('%.3g' % area.min()), 'minAreaMm2': float('%.3g' % (area.min() * 1e6)), 'ueDegenerateDropSimulated': int(((c32 ** 2).sum(1) < 1e-8).sum()), 'maxAspect': round(float((L * L / (2 * area)).max()), 1),
                  'windingAsSource': bool((dots.mean(1) > 0).all()), 'cornersWithShadingNormalBehindTheFace': int((dots <= 0).sum()), 'normalLengthError': float('%.2g' % np.abs(np.linalg.norm(nn, axis=2) - 1).max()), 'tangentLengthError': float('%.2g' % np.abs(np.linalg.norm(tan, axis=2) - 1).max()),
                  'tangentDotNormalMax': float('%.2g' % np.abs(np.einsum('tcj,tcj->tc', tan, nn)).max()), 'binormalLengthError': float('%.2g' % np.abs(np.linalg.norm(bn, axis=2) - 1).max()), 'uvInsideSourceRegionBox': bool((uv.reshape(-1, 2).min(0) >= uvA.min(0) - 1e-9).all() and (uv.reshape(-1, 2).max(0) <= uvA.max(0) + 1e-9).all()),
                  'slotOfNewTriangles': sorted(set(B.MAT[new_ord].tolist())), 'byZone': st}
q = REP['quality']
if NFN > q['budget'] or q['minAreaMm2'] < 0.01 or q['ueDegenerateDropSimulated'] or not q['windingAsSource'] or q['cornersWithShadingNormalBehindTheFace'] or not q['uvInsideSourceRegionBox'] or q['slotOfNewTriangles'] != [0] or q['tangentDotNormalMax'] > 1e-6: FAIL.append('quality')
# ---- views
def proj(cam, Pm, w=1280, h=720):
    eye = np.array(cam['eyeCm']) / 100.0; fw, rt, up = (np.array(x) for x in cam['basis']); d = Pm - eye; z = d @ fw; f = (w / 2) / np.tan(np.radians(cam['horizontalFov'] / 2)); return np.stack([w / 2 + f * (d @ rt) / z, h / 2 - f * (d @ up) / z], -1), z
pxa, za = proj(SCOPE['cameras'][0], newP); _, zb = proj(SCOPE['cameras'][1], newP); REP['views'] = {'approach': {'changedRegionScreenBox': [pxa.min(0).round(1).tolist(), pxa.max(0).round(1).tolist()], 'scopedScreenBox': SCOPE['approachBounds720'], 'distanceM': [round(float(za.min()), 1), round(float(za.max()), 1)]},
                'berthWide': {'forwardDepthOfTheChangedRegionM': [round(float(zb.min()), 2), round(float(zb.max()), 2)], 'allBehindTheCamera': bool((zb < 0).all()), 'scopeObservation': SCOPE['cameras'][1]['observation'],
                              'statement': 'from the fixed berth look-back pose every point of the changed region is behind the camera plane, so this view cannot show it; the existing berth capture is reused, nothing was rendered for it'}}
fb = os.path.join(W, 'views', 'S6A_near-exterior_before_720.png'); fa = os.path.join(W, 'views', 'S6A_near-exterior_after_720.png')
if os.path.exists(fb) and os.path.exists(fa):
    b = np.asarray(Image.open(fb).convert('RGB')).astype(np.int32); a = np.asarray(Image.open(fa).convert('RGB')).astype(np.int32); d = np.abs(a - b).max(2); (x0, y0), (x1, y1) = SCOPE['approachBounds720']; m = np.zeros(d.shape, bool); m[int(y0) - 2:int(y1) + 3, int(x0) - 2:int(x1) + 3] = True; ys, xs = np.nonzero(d > 8)
    lum = lambda im: 0.2126 * im[..., 0] + 0.7152 * im[..., 1] + 0.0722 * im[..., 2]; ch = d > 8
    REP['views']['approach']['cpuFrames'] = {'pixelsOver8Levels': int(ch.sum()), 'pixelsOver16Levels': int((d > 16).sum()), 'pixelsOver32Levels': int((d > 32).sum()), 'changedBox': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], 'pixelsOver8LevelsOutsideTheScopedBox': int((ch & ~m).sum()),
                                             'meanLuminanceOfChangedPixels': {'before': round(float(lum(b)[ch].mean()), 1), 'after': round(float(lum(a)[ch].mean()), 1)}, 'shareOfFrame': round(float(ch.mean()), 4)}
    if (ch & ~m).sum(): FAIL.append('frame changes outside the scoped box')
if not REP['views']['berthWide']['allBehindTheCamera']: FAIL.append('berth view')
REP['pass'] = not FAIL; REP['failures'] = FAIL; json.dump(REP, open(OUTJ, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for k in ('file', 'protected', 'perimeter', 'surface', 'quality', 'views'): print(k, json.dumps(REP[k], ensure_ascii=False)[:1500])
print('S6_CHECK', 'PASS' if REP['pass'] else 'FAIL', FAIL)
