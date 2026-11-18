# ART-WORLD-14 candidate-forecourt-ledges-p0 (Claude, MAIN614): check of the candidate FBX against the base FBX of the contract.
#   file        every FBX node outside the geometry arrays is identical; the writer reproduces the base file byte for byte
#   outside     all triangles that were not rebuilt keep ordinal, vertex ids, positions, normals, UV, tangents, binormals, slot, smoothing
#   boundary    the 32 locked edges: both vertices unmoved, exactly two triangles, the one outside the scope is the same triangle as before
#   mesh        closed and consistently wound (every directed edge once, its opposite once); areas, angles, normals, UV scale of the new faces
#   inward      (Blender BVH) every new vertex and sample point lies in or on the OLD solid; no new triangle crosses another surface of the
#               rock or another new triangle; clearance from the new surface to every other surface; volume taken off
#   site        distance of the belt_mine rows that have a source to the rebuilt surface
#   view        approach pose of the contract: area of the rebuilt part on screen, share of it that the sun does not reach, before / after
# Site metres; handedness is irrelevant for these tests, so site axes are used as they are.
# Usage: run_bl.ps1 -Script h1_check_bl.py -ScriptArgs "<candidate fbx>|<build-report.json>|<out json>"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; CAND, BRP, OUTJ = A[:3]; sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from h1_rows import *
BR = jl(BRP); assert BR['candidate']['sha256'] == sha(CAND) and BR['source']['sha256'] == sha(SRC); REPF = list(BR['ordinals']['replacedInPlace']); KEPT = list(BR['ordinals']['scopedLeftAsTheyAre']); assert sorted(REPF + KEPT) == sorted(FACES)
S = Rock(SRC); C = Rock(CAND); NS, NC = len(S.TRI), len(C.TRI); NEWO = np.array(REPF + list(range(NS, NC))); REST = np.array([f for f in range(NS) if f not in set(REPF)]); OUTSIDE = np.array([f for f in range(NS) if f not in set(FACES)])
REP = {'task': 'MAIN614', 'unit': 'metres, site frame', 'source': {'sha256': sha(SRC), 'triangles': NS, 'vertices': int(len(S.VR))}, 'candidate': {'sha256': sha(CAND), 'triangles': NC, 'vertices': int(len(C.VR))}}; FAIL = []
def need(ok, what):
    if not ok: FAIL.append(what)
    return bool(ok)
# ---------------------------------------------------------------- file
ALLOWED = {'Vertices', 'PolygonVertexIndex', 'Edges', 'Normals', 'NormalsIndex', 'UV', 'UVIndex', 'Tangents', 'Binormals', 'Materials', 'Smoothing'}; diff = []
def cmp(a, b, path):
    p = path + '/' + a.name
    if a.name != b.name or len(a.kids) != len(b.kids): diff.append(p + ' (structure)'); return
    if list(a.props) != list(b.props): diff.append(p)
    for x, y in zip(a.kids, b.kids): cmp(x, y, p)
assert len(S.doc['top']) == len(C.doc['top'])
for x, y in zip(S.doc['top'], C.doc['top']): cmp(x, y, '')
REP['file'] = {'writerReproducesTheBaseFile': need(K.write_bytes(S.doc) == open(SRC, 'rb').read(), 'writer round trip'), 'nodesThatDiffer': diff, 'allOfThemAreGeometryArrays': need(all(d.rsplit('/', 1)[1] in ALLOWED and '/Geometry/' in d for d in diff), 'a node outside the geometry arrays differs'),
               'versionAndFooterIdentical': need(S.doc['version'] == C.doc['version'] and S.doc['footId'] == C.doc['footId'], 'version / footer')}
# ---------------------------------------------------------------- outside
eq = lambda a, b: bool(np.array_equal(a, b))
REP['outside'] = {'trianglesNotRebuilt': int(len(REST)), 'ofThemOutsideTheScope': int(len(OUTSIDE)), 'ofThemScopedButLeftAsTheyAre': len(KEPT),
                  'vertexTablePrefixIdentical': need(eq(C.VR[:len(S.VR)], S.VR), 'vertex prefix'), 'normalTablePrefixIdentical': need(eq(C.NT[:len(S.NT)], S.NT), 'normal prefix'), 'uvTablePrefixIdentical': need(eq(C.UT[:len(S.UT)], S.UT), 'uv prefix'),
                  'sameOrdinalsSameCorners': {k: need(eq(getattr(C, k)[REST], getattr(S, k)[REST]), 'outside ' + k) for k in ('TRI', 'NI', 'UI', 'TAN', 'BIN', 'MAT', 'SMO')},
                  'verticesAdded': int(len(C.VR) - len(S.VR)), 'sourceVerticesMoved': int((np.abs(C.VR[:len(S.VR)] - S.VR).max(1) > 0).sum())}
# ---------------------------------------------------------------- mesh
def edge_use(TRI):
    d = {}
    for f in range(len(TRI)):
        for j in range(3): k = (int(TRI[f, j]), int(TRI[f, (j + 1) % 3])); d.setdefault(k, []).append(f)
    return d
EC = edge_use(C.TRI); ES = edge_use(S.TRI); closed = lambda E: all(len(v) == 1 for v in E.values()) and all((b, a) in E for a, b in E)
P = C.V[C.TRI[NEWO]]; cr = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); area = np.linalg.norm(cr, axis=1) / 2; fnn = cr / np.linalg.norm(cr, axis=1)[:, None]; fno = C.fnormal(NEWO); el = np.stack([np.linalg.norm(P[:, (j + 1) % 3] - P[:, j], axis=1) for j in range(3)], 1)
ang = []
for j in range(3): a = P[:, (j + 1) % 3] - P[:, j]; b = P[:, (j + 2) % 3] - P[:, j]; ang.append(np.degrees(np.arccos(np.clip((a * b).sum(1) / np.linalg.norm(a, axis=1) / np.linalg.norm(b, axis=1), -1, 1))))
ang = np.stack(ang, 1); cn = sdir(C.NT[C.NI[NEWO]]); cnl = np.linalg.norm(cn, axis=-1); dev = np.degrees(np.arccos(np.clip((cn / cnl[..., None] * fno[:, None]).sum(-1), -1, 1)))
uv = C.UT[C.UI[NEWO]]; ua = np.abs((uv[:, 1, 0] - uv[:, 0, 0]) * (uv[:, 2, 1] - uv[:, 0, 1]) - (uv[:, 2, 0] - uv[:, 0, 0]) * (uv[:, 1, 1] - uv[:, 0, 1])) / 2; mpu = np.sqrt(area / ua)          # metres of surface per UV unit (1260 where the face is square to its projection axis)
ps = S.V[S.TRI[np.array(REPF)]]; us = S.UT[S.UI[np.array(REPF)]]; uas = np.abs((us[:, 1, 0] - us[:, 0, 0]) * (us[:, 2, 1] - us[:, 0, 1]) - (us[:, 2, 0] - us[:, 0, 0]) * (us[:, 1, 1] - us[:, 0, 1])) / 2; mps = np.sqrt(np.linalg.norm(np.cross(ps[:, 1] - ps[:, 0], ps[:, 2] - ps[:, 0]), axis=1) / 2 / uas)
tn = C.TAN[NEWO]; bn = C.BIN[NEWO]; rn = C.NT[C.NI[NEWO]]
REP['mesh'] = {'sourceClosedAndConsistentlyWound': need(closed(ES), 'source not closed'), 'candidateClosedAndConsistentlyWound': need(closed(EC), 'candidate not closed'), 'newTriangles': int(len(NEWO)), 'rebuiltSourceTriangles': len(REPF), 'addedTriangles': int(NC - NS),
               'newFacesOutwardAsStored': need(bool((C.sign[NEWO] > 0).all()), 'winding of a new face'), 'newFaceAreaM2': {'min': float('%.4g' % area.min()), 'median': float('%.4g' % np.median(area)), 'max': float('%.4g' % area.max()), 'sum': round(float(area.sum()), 1)},
               'rebuiltSourceAreaM2': round(float((np.linalg.norm(np.cross(ps[:, 1] - ps[:, 0], ps[:, 2] - ps[:, 0]), axis=1) / 2).sum()), 1), 'newEdgeLengthM': {'min': round(float(el.min()), 3), 'max': round(float(el.max()), 2)}, 'newSmallestCornerAngleDeg': round(float(ang.min()), 3),
               'newFacesBelowTheNativeDegenerateLimit': int((area < 1e-8).sum()), 'newSlot': sorted(set(C.MAT[NEWO].tolist())), 'newSmoothing': sorted(set(C.SMO[NEWO].tolist())), 'cornerNormalsUnit': need(bool(np.abs(cnl - 1).max() < 1e-6), 'normal length'),
               'cornerNormalFromFaceNormalDeg': {'max': round(float(dev.max()), 2), 'median': round(float(np.median(dev)), 2)}, 'metresPerUvUnit': {'new': {'min': round(float(mpu.min()), 1), 'median': round(float(np.median(mpu)), 1), 'max': round(float(mpu.max()), 1)}, 'rebuiltSourceFaces': {'min': round(float(mps.min()), 1), 'median': round(float(np.median(mps)), 1), 'max': round(float(mps.max()), 1)}},
               'tangentFrames': {'unit': bool(np.abs(np.linalg.norm(tn, axis=-1) - 1).max() < 1e-6 and np.abs(np.linalg.norm(bn, axis=-1) - 1).max() < 1e-6), 'maxDotWithNormal': float('%.2g' % max(np.abs((tn * rn).sum(-1)).max(), np.abs((bn * rn).sum(-1)).max()))}}
need(REP['mesh']['newFacesBelowTheNativeDegenerateLimit'] == 0 and REP['mesh']['newSlot'] == [0], 'degenerate / slot')
# ---------------------------------------------------------------- boundary
SCOPE_SET = set(FACES); NEW_SET = set(NEWO.tolist()); rows_ = []
def tris_of(E, a, b): return sorted(E.get((a, b), []) + E.get((b, a), []))
for a, b in LOCK:
    ts, tc = tris_of(ES, a, b), tris_of(EC, a, b); outs = [t for t in ts if t not in SCOPE_SET]; outc = [t for t in tc if t not in SCOPE_SET and t not in NEW_SET]; inc = [t for t in tc if t in NEW_SET or t in KEPT]
    rows_.append({'edge': [a, b], 'trianglesBefore': ts, 'trianglesAfter': tc, 'outsideTriangleUnchanged': len(outs) == 1 and outs == outc and eq(C.TRI[outs[0]], S.TRI[outs[0]]), 'insideTriangleIs': 'new' if inc and inc[0] in NEW_SET else 'left as it was', 'verticesUnmoved': eq(C.VR[[a, b]], S.VR[[a, b]]), 'two': len(tc) == 2 and len(inc) == 1})
REP['boundary'] = {'lockedEdges': len(LOCK), 'allWithTwoTrianglesOutsideOneUnchanged': need(all(r['outsideTriangleUnchanged'] and r['two'] and r['verticesUnmoved'] for r in rows_), 'locked edge'), 'insideTriangleNew': sum(r['insideTriangleIs'] == 'new' for r in rows_), 'insideTriangleLeftAsItWas': sum(r['insideTriangleIs'] != 'new' for r in rows_), 'edges': rows_}
# corner attributes of the outside triangles at the locked vertices are covered by 'outside' (same ordinals, same corners)
# ---------------------------------------------------------------- inward (BVH)
def tree(V, T): return BVHTree.FromPolygons([tuple(map(float, v)) for v in V], [tuple(map(int, t)) for t in T], epsilon=0.0)
OLD = tree(S.V, S.TRI); NEWT = tree(C.V, C.TRI[NEWO]); RESTT = tree(C.V, C.TRI[REST]); CANDT = tree(C.V, C.TRI)
DIRS = [Vector(d).normalized() for d in ((0.3137, 0.4721, 0.8239), (-0.6412, 0.2219, 0.7346), (0.1731, -0.8127, -0.5564), (0.7719, -0.1193, 0.6244), (-0.2671, -0.5318, 0.8036))]
def inside(tr, p):
    votes = 0
    for dv in DIRS:
        o = Vector(p); n = 0
        for _ in range(64):
            h = tr.ray_cast(o, dv)
            if h[0] is None: break
            n += 1; o = h[0] + dv * 1e-4
        votes += n % 2
    return votes >= 3
addv = np.arange(len(S.VR), len(C.VR)); proud_v = []
for v in addv:
    p = C.V[v]; d = OLD.find_nearest(Vector(p))[3]
    if d > 0.02 and not inside(OLD, p): proud_v.append((int(v), round(float(d), 3)))
BARY = np.array([[1 / 3, 1 / 3, 1 / 3], [0.6, 0.2, 0.2], [0.2, 0.6, 0.2], [0.2, 0.2, 0.6], [0.5, 0.5, 0.0], [0.0, 0.5, 0.5], [0.5, 0.0, 0.5]]); SP = (BARY[None] @ P).reshape(-1, 3); proud_s = 0; proud_max = 0.0
for p in SP:
    d = OLD.find_nearest(Vector(p))[3]
    if d > 0.03 and not inside(OLD, p): proud_s += 1; proud_max = max(proud_max, float(d))
def crossing(ta, tb, Ta, Tb):
    """pairs of triangles of two trees that overlap without sharing a vertex"""
    return [(int(a), int(b)) for a, b in ta.overlap(tb) if not (set(Ta[a].tolist()) & set(Tb[b].tolist()))]
x_rest = crossing(NEWT, RESTT, C.TRI[NEWO], C.TRI[REST]); x_self = [(a, b) for a, b in crossing(NEWT, NEWT, C.TRI[NEWO], C.TRI[NEWO]) if a < b]
perim = set(BR['perimeter']['rebuiltPerimeterVertexLoop']); FAR = np.array([f for f in REST if not (set(C.TRI[f].tolist()) & perim)]); FART = tree(C.V, C.TRI[FAR]); cl = [(float(FART.find_nearest(Vector(C.V[v]))[3]), int(v)) for v in addv]; cmin = min(cl)
loc, nrm, idx, dist = FART.find_nearest(Vector(C.V[cmin[1]]))
vol = lambda V, T: float(np.einsum('ij,ij->i', V[T[:, 0]], np.cross(V[T[:, 1]], V[T[:, 2]])).sum() / 6.0); vs, vc = abs(vol(S.V, S.TRI)), abs(vol(C.V, C.TRI))
back = [float(OLD.find_nearest(Vector(C.V[v]))[3]) for v in addv]
REP['inward'] = {'newVertices': int(len(addv)), 'newVerticesOutsideTheOldSolidByMoreThan2cm': proud_v, 'samplePointsOnNewFaces': int(len(SP)), 'samplePointsOutsideTheOldSolidByMoreThan3cm': proud_s, 'largestOfThoseM': round(proud_max, 3),
                 'newTrianglesCrossingAnotherSurfaceOfTheRock': len(x_rest), 'newTrianglesCrossingEachOther': len(x_self), 'depthOfNewVerticesBehindTheOldSurfaceM': {'max': round(max(back), 2), 'median': round(float(np.median(back)), 2)},
                 'clearanceToSurfacesThatDoNotTouchThePerimeterM': {'min': round(cmin[0], 2), 'atNewVertexM': C.V[cmin[1]].round(2).tolist(), 'nearestPointOnTheOtherSurfaceM': [round(c, 2) for c in loc], 'thatSurfaceNormal': [round(c, 2) for c in sdir(np.array([0.0, 0.0, 0.0])) * 0 + np.array(S.fnormal(np.array([FAR[idx]]))[0])]},
                 'volumeM3': {'source': round(vs, 0), 'candidate': round(vc, 0), 'takenOff': round(vs - vc, 0)}}
need(not proud_v and proud_s == 0 and not x_rest and not x_self and vc < vs, 'inward / crossing')
# ---------------------------------------------------------------- site rows
ROWS, skipped = rows(); near = {}
for rid, (T, UV, name) in ROWS.items():
    V = np.unique(T.reshape(-1, 3).round(3), axis=0); d = min(float(NEWT.find_nearest(Vector(p))[3]) for p in V[:: max(1, len(V) // 4000)]); near[rid] = {'asset': name, 'nearestVertexToTheRebuiltSurfaceM': round(d, 1)}
REP['site'] = {'assembly': {'path': os.path.relpath(ASMP, GAME).replace(os.sep, '/'), 'sha256': sha(ASMP)}, 'rowsChecked': len(near), 'rowsWithoutASource': skipped, 'nearestRow': min(near.items(), key=lambda kv: kv[1]['nearestVertexToTheRebuiltSurfaceM'])[0], 'rows': near,
               'note': 'the rock only loses material inside the scope, so nothing that stood clear of it can touch it now; rows resting on the rock are listed by distance. The 61 MAIN571 environment rocks and the ship sweep are not checked here'}
# ---------------------------------------------------------------- view
cam = camera(); SUNV = Vector(sun_site()).normalized(); EYE = Vector(cam['eye'])
def view_stats(R_, tr, faces):
    Pt = R_.V[R_.TRI[faces]]; n = R_.fnormal(faces); tot = lit = shade = away = 0.0
    for i in range(len(faces)):
        px, z = project(cam, Pt[i]); apx = abs((px[1, 0] - px[0, 0]) * (px[2, 1] - px[0, 1]) - (px[2, 0] - px[0, 0]) * (px[1, 1] - px[0, 1])) / 2
        if (Pt[i].mean(0) - cam['eye']) @ n[i] >= 0: continue                                                           # faces away from the eye
        for b in BARY:
            p = Vector(b @ Pt[i]) + Vector(n[i]) * 0.02; d = EYE - p; L = d.length
            if tr.ray_cast(p, d.normalized(), L)[0] is not None: continue                                                # hidden from the eye
            w = apx / len(BARY); tot += w
            if n[i] @ np.array(SUNV) <= 0: away += w
            elif tr.ray_cast(p, SUNV, 5000.0)[0] is not None: shade += w
            else: lit += w
    return {'visiblePx': round(tot, 0), 'sunlitPx': round(lit, 0), 'inCastShadowPx': round(shade, 0), 'turnedFromTheSunPx': round(away, 0), 'shareWithoutSun': round((shade + away) / max(tot, 1e-9), 3)}
px, z = project(cam, C.V[sorted(perim)])
REP['view'] = {'pose': 'approach-near-sun-aligned.png of the contract (= Scarp610/scope.json cameras[0])', 'eyeM': cam['eye'].round(3).tolist(), 'eyeInsideTheCandidateRock': bool(inside(CANDT, cam['eye'])), 'distanceToTheRebuiltPartM': [round(float(z.min()), 0), round(float(z.max()), 0)],
               'screenBoxOfTheRebuiltPerimeterPx720': [px.min(0).round(0).tolist(), px.max(0).round(0).tolist()], 'sunTowardsSite': [round(c, 4) for c in SUNV], 'before': view_stats(S, OLD, np.array(REPF)), 'after': view_stats(C, CANDT, NEWO),
               'note': 'rock only, 7 sample points per triangle weighted by its area on screen; one sun, no sky, no second light'}
REP['failed'] = FAIL; REP['passed'] = not FAIL
json.dump(REP, open(OUTJ, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('H1_CHECK', 'PASS' if not FAIL else 'FAIL %s' % FAIL); print('FILE', json.dumps(REP['file'])); print('OUTSIDE', json.dumps(REP['outside'])); print('MESH', json.dumps(REP['mesh'])); print('BOUNDARY', {k: v for k, v in REP['boundary'].items() if k != 'edges'})
print('INWARD', json.dumps(REP['inward'])); print('SITE', REP['site']['nearestRow'], sorted((v['nearestVertexToTheRebuiltSurfaceM'], k) for k, v in near.items())[:5]); print('VIEW', json.dumps(REP['view']))
