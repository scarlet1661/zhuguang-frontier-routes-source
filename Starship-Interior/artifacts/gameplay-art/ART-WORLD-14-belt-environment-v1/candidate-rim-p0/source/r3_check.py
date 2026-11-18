# ART-WORLD-14 candidate-rim-p0 (Claude, MAIN619): checks of the candidate against the installed mother rock (numpy part) and the merged report.
# Usage: python r3_check.py <old fbx> <candidate fbx> <build-report.json> <trace old npz> <trace candidate npz> <r3_check_bl json> <out json>
import os, sys, json, math
import numpy as np
sys.dont_write_bytecode = True
from q1_common import *
OLD, NEW, REPP, TR0, TR1, BLJ, OUT = sys.argv[1:8]; R0 = Rock(OLD); R1 = Rock(NEW); rep = jl(REPP); bl = jl(BLJ); Z0 = np.load(TR0); Z1 = np.load(TR1); CON = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-mine-mouth-rim-main619.json'))
kinds = {int(f): k for k, v in rep['changedTriangles']['byKind'].items() for f in v['ordinals']}; CHG = sorted(kinds); RING = [int(x) for x in rep['neighbourTrianglesWithRecomputedCornerNormals']['ordinals']]; N0, N1 = len(R0.TRI), len(R1.TRI); NV0 = len(R0.VR); C = {}; ok = True
def put(name, passed, **kw):
    global ok
    C[name] = {'pass': bool(passed), **kw}; ok = ok and bool(passed); print('  %-34s %s %s' % (name, 'PASS' if passed else 'FAIL', json.dumps(kw, ensure_ascii=False)[:230]))
# 1. file nodes: only the geometry arrays differ
ALLOW = {'Vertices', 'PolygonVertexIndex', 'Edges', 'Normals', 'NormalsIndex', 'UV', 'UVIndex', 'Tangents', 'Binormals', 'Materials', 'Smoothing'}; diff = []
def cmp(a, b, path):
    p = path + '/' + a.name
    if a.name != b.name or len(a.kids) != len(b.kids): diff.append(p + ' (structure)'); return
    if list(a.props) != list(b.props): diff.append(p)
    for x, y in zip(a.kids, b.kids): cmp(x, y, p)
assert len(R0.doc['top']) == len(R1.doc['top'])
for x, y in zip(R0.doc['top'], R1.doc['top']): cmp(x, y, '')
leaf = sorted({d.split('/')[-1] for d in diff}); put('fileNodes', set(leaf) <= ALLOW and not any('structure' in d for d in diff), nodesThatDiffer=leaf, note='model, materials, connections, properties and every other node are bit-identical')
# 2. old vertices, untouched triangles, neighbour triangles
put('oldVertices', np.array_equal(R1.VR[:NV0], R0.VR), kept=NV0, added=int(len(R1.VR) - NV0))
tch = set(CHG) | set(RING); un = np.array(sorted(set(range(N0)) - tch)); same = lambda a, b: bool(np.array_equal(a, b))
put('untouchedTriangles', same(R1.TRI[un], R0.TRI[un]) and same(R1.NT[R1.NI[un]], R0.NT[R0.NI[un]]) and same(R1.UT[R1.UI[un]], R0.UT[R0.UI[un]]) and same(R1.TAN[un], R0.TAN[un]) and same(R1.BIN[un], R0.BIN[un]) and same(R1.MAT[un], R0.MAT[un]) and same(R1.SMO[un], R0.SMO[un]), count=int(len(un)), layers='vertices, corner normals, UV0, tangents, binormals, slot, smoothing: bit-identical')
rg = np.array(RING); cv = {int(v) for f in CHG for v in R1.TRI[f]}; nd = R1.NT[R1.NI[rg]] != R0.NT[R0.NI[rg]]; moved = nd.any(-1); atc = np.array([[int(v) in cv for v in t] for t in R1.TRI[rg]])
put('neighbourTriangles', same(R1.TRI[rg], R0.TRI[rg]) and same(R1.UT[R1.UI[rg]], R0.UT[R0.UI[rg]]) and same(R1.MAT[rg], R0.MAT[rg]) and not (moved & ~atc).any(), count=int(len(rg)), cornersWithNewNormal=int(moved.sum()), note='same vertices, UV0 and slot; a corner normal changes only at a vertex of a changed triangle')
put('counts', N1 == rep['candidate']['triangles'] and all(f < N0 or kinds[f] == 'bed' for f in CHG), trianglesOld=N0, trianglesNew=N1, byKind={k: v['count'] for k, v in rep['changedTriangles']['byKind'].items()}, appended=N1 - N0, slotOfChanged=sorted(set(int(x) for x in R1.MAT[CHG])))
# 3. closed and consistently wound
eu = {}
for f in range(N1):
    for q in range(3): k = (int(R1.TRI[f, q]), int(R1.TRI[f, (q + 1) % 3])); eu[k] = eu.get(k, 0) + 1
put('closed', all(v == 1 for v in eu.values()) and all((b, a) in eu for a, b in eu), directedEdges=len(eu), note='every directed edge once and its reverse once: no hole, no T-junction, one winding')
# 4. native degenerate rule and smallest area
r32 = R1.VR.astype(np.float32)[R1.TRI]; cr = np.cross(r32[:, 1] - r32[:, 0], r32[:, 2] - r32[:, 0]); c2 = (cr.astype(np.float64) ** 2).sum(1)
put('degenerate', float(c2[CHG].min()) > 1e-8 and float(R1.area[CHG].min()) > 1e-8, smallestAreaM2OfChanged=round(float(R1.area[CHG].min()), 3), smallestCross2Cm4=float('%.3g' % c2[CHG].min()))
dv = np.degrees(np.arccos(np.clip(np.einsum('tcj,tj->tc', R1.CN[CHG], R1.FN[CHG]), -1, 1))); put('cornerNormals', float(dv.max()) < 60.0 and bool(np.allclose(np.linalg.norm(R1.NT[R1.NI[CHG]], axis=-1), 1, atol=1e-6)), largestAngleToFaceDeg=round(float(dv.max()), 1), rule=rep['layers']['normals'])
# 5. coplanar overlap above 1 mm2 between a changed triangle and any other triangle
def clip_area(Pa, Pb):
    poly = [tuple(p) for p in Pa]
    for i in range(3):
        a, b = Pb[i], Pb[(i + 1) % 3]; s = (Pb[(i + 2) % 3][0] - a[0]) * (b[1] - a[1]) - (Pb[(i + 2) % 3][1] - a[1]) * (b[0] - a[0]); out = []
        for k in range(len(poly)):
            p, q = poly[k], poly[(k + 1) % len(poly)]; dp = ((p[0] - a[0]) * (b[1] - a[1]) - (p[1] - a[1]) * (b[0] - a[0])) * np.sign(s); dq = ((q[0] - a[0]) * (b[1] - a[1]) - (q[1] - a[1]) * (b[0] - a[0])) * np.sign(s)
            if dp >= 0: out.append(p)
            if (dp >= 0) != (dq >= 0): t = dp / (dp - dq); out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
        poly = out
        if len(poly) < 3: return 0.0
    return 0.5 * abs(sum(poly[k][0] * poly[(k + 1) % len(poly)][1] - poly[(k + 1) % len(poly)][0] * poly[k][1] for k in range(len(poly))))
lo, hi = R1.P.min(1), R1.P.max(1); cop = []
for f in CHG:
    n = R1.FN[f]; m = (np.abs(R1.FN @ n) > 1 - 1e-9) & (np.abs((R1.P[:, 0] - R1.P[f, 0]) @ n) < 1e-4) & (lo <= hi[f] + 1e-6).all(1) & (hi >= lo[f] - 1e-6).all(1); m[f] = False
    if not m.any(): continue
    u = np.cross(n, [1, 0, 0] if abs(n[0]) < 0.9 else [0, 1, 0]); u /= np.linalg.norm(u); v = np.cross(n, u); to2 = lambda Pp: np.stack([Pp @ u, Pp @ v], -1)
    for g in np.where(m)[0]:
        a = clip_area(to2(R1.P[f]), to2(R1.P[g]))
        if a > 1e-6: cop.append([int(f), int(g), round(a, 6)])
put('coplanarOverlap', not cop, pairsAbove1mm2=cop[:10], note='no second surface lies on another one')
# 6. crossings and deviation (Blender BVH)
put('crossings', bl['crossings']['count'] == 0, **{k: v for k, v in bl['crossings'].items() if k != 'pairs'}, pairs=bl['crossings']['pairs'][:10])
put('bedsOnlyTakeRockAway', bl['bedsAgainstStage1Solid']['largestOutsideM'] <= 0.01, **bl['bedsAgainstStage1Solid'])
C['againstOldSolid'] = {'pass': None, 'note': 'a measurement, not a limit: the re-joined surface runs between the same vertices as the sheared triangles did, so it lies outside the old triangles in some places and inside in others', **bl['againstOldSolid']}
print('  againstOldSolid (measured)        ', json.dumps(bl['againstOldSolid']['byKind'])[:300])
# 7. volume of the closed solid
vol = lambda R: float(abs(np.einsum('ij,ij->i', R.P[:, 0], np.cross(R.P[:, 1], R.P[:, 2])).sum()) / 6.0); v0, v1 = vol(R0), vol(R1)
C['volume'] = {'pass': None, 'oldM3': round(v0), 'newM3': round(v1), 'netChangeM3': round(v1 - v0), 'netChangeShare': float('%.3g' % ((v1 - v0) / v0))}; print('  volume (measured)                 ', C['volume'])
# 8. protected volumes of the site (Environment571/protection.json), site metres
PRO = jl(os.path.join(EV, 'Environment571', 'protection.json')); S7 = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 1], [.5, .5, 0], [0, .5, .5], [.5, 0, .5], [1 / 3, 1 / 3, 1 / 3]]); pts = np.einsum('sk,tkj->tsj', S7, R1.P[CHG]).reshape(-1, 3)
def box_dist(b0, b1): d = np.maximum(np.maximum(np.array(b0) / 100.0 - pts, pts - np.array(b1) / 100.0), 0.0); return float(np.linalg.norm(d, axis=1).min())
OLDF = sorted({f for f in CHG if f < N0}); pts_new = pts; pts_old = np.einsum('sk,tkj->tsj', S7, R0.P[OLDF]).reshape(-1, 3)
def box_d(P_, b0, b1): return float(np.linalg.norm(np.maximum(np.maximum(np.array(b0) / 100.0 - P_, P_ - np.array(b1) / 100.0), 0.0), axis=1).min())
allbox = [(k, v['min'], v['max']) for k, v in PRO['originalKeepClearCm'].items()] + [(r['id'], *r['boundsUeCm']) for r in PRO['originalAssemblyBounds']]; prot = []
for name, b0, b1 in allbox:
    dn, do = box_d(pts_new, b0, b1), box_d(pts_old, b0, b1); prot.append({'box': name, 'newM': round(dn, 1), 'oldM': round(do, 1), 'closerByM': round(do - dn, 2)})
prot.sort(key=lambda r: r['newM']); worse = [r for r in prot if r['newM'] < 30.0 and r['closerByM'] > 0.5]
put('protectedVolumes', all(r['newM'] > 0.0 for r in prot) and not worse, nearest=prot[:4], comesCloserByMoreThan0_5mWithin30m=worse, changedTrianglesBoxM=[pts.min(0).round(1).tolist(), pts.max(0).round(1).tolist()],
    rule='no changed or new triangle enters a keep-clear box or an assembly row box of Environment571/protection.json, and none comes closer than the replaced triangles did by more than 0.5 m to a box within 30 m (7 sample points per triangle, site metres)')
# 9. the far-approach frame, before and after (per-pixel trace, the rock alone)
edge = {}
def view(R, Z, tag):
    out = {}; em = {}
    for f in range(len(R.TRI)):
        for q in range(3): k = tuple(sorted((int(R.TRI[f, q]), int(R.TRI[f, (q + 1) % 3])))); em.setdefault(k, []).append(f)
    sl = (R.altitude / R.longest) < 0.15
    for name, (a, b, c, d) in zip(('left', 'right'), CON['scope720']):
        ID = Z['fid'][b:d, a:c]; hit = ID >= 0; ids, cnt = np.unique(ID[hit], return_counts=True); big = {int(i) for i, n in zip(ids, cnt) if n >= 4}; fold = 0
        for k, fs in em.items():
            if len(fs) == 2 and fs[0] in big and fs[1] in big and R.FN[fs[0]] @ R.FN[fs[1]] < math.cos(math.radians(100.0)): fold += 1
        lf = Z['flf'][b:d, a:c]; out[name] = {'rockPixels': int(hit.sum()), 'trianglesSeen': int(len(ids)), 'pixelsOnSlivers': int(sl[ID[hit]].sum()), 'sliverTrianglesSeen': int(sl[ids].sum()), 'neighbourPairsOver100Deg': fold, 'pixelsTurnedFromTheStar': int((hit & (lf <= 0)).sum()), 'pixelsInCastShadow': int((hit & Z['fsh'][b:d, a:c]).sum())}
    return out
V0, V1 = view(R0, Z0, 'old'), view(R1, Z1, 'new'); m0, m1 = Z0['fid'] >= 0, Z1['fid'] >= 0; sil = m0 != m1; dd = (np.abs(Z0['fdep'] - Z1['fdep']) > 0.5) & m0 & m1; pad = np.zeros(m0.shape, bool)
for a, b, c, d in CON['scope720']: pad[max(b - 24, 0):d + 24, max(a - 24, 0):c + 24] = True
ys, xs = np.where(sil | dd); spikes = all(V1[n]['pixelsOnSlivers'] < 0.25 * V0[n]['pixelsOnSlivers'] and V1[n]['neighbourPairsOver100Deg'] < V0[n]['neighbourPairsOver100Deg'] for n in V0)
put('farApproachFrame', spikes, before=V0, after=V1, silhouettePixelsChanged=int(sil.sum()), silhouettePixelsChangedOutsideThePaddedRectangles=int((sil & ~pad).sum()), surfacePixelsChanged=int(dd.sum()), surfacePixelsChangedOutsideThePaddedRectangles=int((dd & ~pad).sum()), boxOfAllChangedPixels=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None,
    note='same camera as the capture, 1280 x 720, the rock alone; padded rectangle = scope rectangle + 24 px; a changed pixel = rock/sky flips or the seen surface moves by more than 0.5 m along the ray')
REP = {'task': 'MAIN619', 'old': {'path': rel(OLD), 'sha256': sha(OLD)}, 'candidate': {'sha256': sha(NEW), 'triangles': N1, 'vertices': int(len(R1.VR))}, 'allPassed': bool(ok), 'checks': C, 'notChecked': ['Unreal import, Nanite / LOD build, collision cooking', 'the real material, exposure and second light of the game', 'ship sweeps along the approach and departure routes', 'any view other than the far approach of the capture']}
json.dump(REP, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print('R3_CHECK', 'ALL PASS' if ok else 'FAILED', sha(NEW)[:12])
