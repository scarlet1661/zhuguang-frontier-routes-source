# ART-WORLD-11 candidate-ore-bin-roof-p0 (Claude, MAIN611): read-back check of the candidate FBX against the installed source FBX on raw file
# values (k6_fbxio, no Blender).
#   file        every FBX node outside the edited geometry arrays is byte-identical (node name, Lcl Rotation, both material slots, layers);
#               the vertex, normal and UV tables keep the source values as an identical prefix
#   protected   the 220 triangles outside the scope keep ordinal, corner vertex ids, positions, normals, UV0, tangents, binormals, slot, smoothing
#   outline     apex and the 12 rim corners keep id and position and are still used; whole-mesh box identical; every edge of the mesh is used as
#               often as a closed surface needs (same histogram class as the source)
#   volume      every new corner lies inside the old roof: not above any of the 12 old facet planes, above the roof underside
#   shells      the bay / seat / lid surface is one piece with the roof; each of the eight seated boxes is a closed 12-triangle solid
#   quality     triangle areas, UE degenerate-drop simulation, shading normal on the geometric side, unit / orthogonal tangents, UV0 range,
#               coplanar overlaps between any two triangles of the candidate (area > 1 mm2)
#   views       pixel statistics of the CPU frames and of the first-hit id map: what the hatch shows on bins 011 / 012 / 010, HUD boxes
# Usage: python o1_check.py <work dir with fbx/, data/, views/> <frame tag> <out json>
import os, sys, json, math
import numpy as np
from PIL import Image
sys.dont_write_bytecode = True
from o1_common import *
W, TAG, OUTJ = sys.argv[1:4]; CAND = os.path.join(W, 'fbx', 'SM_W04_Mine_OreBin.fbx'); A = Bin(SRC); B = Bin(CAND); CF = jl(os.path.join(W, 'data', 'changed-faces.json')); FAIL = []; REP = {'source': {'sha256': sha(SRC)}, 'candidate': {'sha256': sha(CAND)}}
NFS, NFN = len(A.TRI), len(B.TRI); new_ord = np.array([t['ordinal'] for t in CF['newTriangles']]); zone = np.array([t['zone'] for t in CF['newTriangles']]); prot = np.array([f for f in range(NFS) if f not in ROOF]); assert set(ROOF) <= set(new_ord.tolist()) and len(new_ord) == NFN - NFS + 12 and len(prot) == 220
# ---- file
EDIT = {'Vertices', 'PolygonVertexIndex', 'Edges', 'Normals', 'NormalsIndex', 'UV', 'UVIndex', 'Tangents', 'Binormals', 'Materials', 'Smoothing'}
pa = {p: n for p, n in K.walk(A.doc['top'])}; pb = {p: n for p, n in K.walk(B.doc['top'])}; diff = sorted(p for p in pa if p not in pb or [bytes(x) for x in pa[p].props] != [bytes(x) for x in pb[p].props])
REP['file'] = {'nodesInSource': len(pa), 'nodesInCandidate': len(pb), 'nodesWithDifferentProperties': diff, 'allInsideTheEditedArrays': all(p.rsplit('/', 1)[-1].split('[')[0] in EDIT for p in diff) and set(pa) == set(pb), 'slots': B.slots,
               'tablePrefixIdentical': {'Vertices': bool(np.array_equal(B.VR[:len(A.VR)], A.VR)), 'Normals': bool(np.array_equal(B.NT[:len(A.NT)], A.NT)), 'UV': bool(np.array_equal(B.UT[:len(A.UT)], A.UT))}}
if not (REP['file']['allInsideTheEditedArrays'] and all(REP['file']['tablePrefixIdentical'].values()) and B.slots == A.slots): FAIL.append('file')
# ---- protected triangles
pr = {'triangles': int(len(prot)), 'cornerVertexIds': bool(np.array_equal(A.TRI[prot], B.TRI[prot])), 'normalIndex': bool(np.array_equal(A.NI[prot], B.NI[prot])), 'uvIndex': bool(np.array_equal(A.UI[prot], B.UI[prot])), 'tangents': bool(np.array_equal(A.TAN[prot], B.TAN[prot])),
      'binormals': bool(np.array_equal(A.BIN[prot], B.BIN[prot])), 'slot': bool(np.array_equal(A.MAT[prot], B.MAT[prot])), 'smoothing': bool(np.array_equal(A.SMO[prot], B.SMO[prot]))}
REP['protected'] = pr
if not all(v for v in pr.values() if isinstance(v, bool)): FAIL.append('protected')
# ---- outline
def edge_use(tri):
    d = {}
    for f in range(len(tri)):
        for j in range(3): e = (int(tri[f, j]), int(tri[f, (j + 1) % 3])); e = (min(e), max(e)); d.setdefault(e, []).append(f)
    return d
ea, eb = edge_use(A.TRI), edge_use(B.TRI); hist = lambda d: {str(k): int(v) for k, v in zip(*np.unique([len(v) for v in d.values()], return_counts=True))}
roofv = sorted(set(A.TRI[ROOF].reshape(-1).tolist())); uA = ue(A.VR[roofv]); apex = [v for v, p in zip(roofv, uA) if np.hypot(p[0], p[1]) < 1e-6]; rimv = [v for v in roofv if v not in apex]; newset = set(new_ord.tolist())
rim_edges = [e for e in ea if e[0] in rimv and e[1] in rimv and any(f in ROOF for f in ea[e])]; allA = ue(A.VR[np.unique(A.TRI)]); allB = ue(B.VR[np.unique(B.TRI)])
REP['outline'] = {'apexVertexId': apex, 'apexStillUsedByTriangles': int((B.TRI == apex[0]).any(1).sum()), 'apexAndRimPositionsIdentical': bool(np.array_equal(A.VR[roofv], B.VR[roofv])), 'rimEdges': len(rim_edges),
                  'rimEdgesWithOneNewAndTheSameProtectedTriangles': int(sum(1 for e in rim_edges if sum(f in newset for f in eb.get(e, [])) == 1 and sorted(f for f in eb[e] if f not in newset) == sorted(f for f in ea[e] if f not in ROOF))),
                  'edgeUseHistogramSource': hist(ea), 'edgeUseHistogramCandidate': hist(eb), 'wholeMeshBoxIdentical': bool(np.array_equal(allA.min(0), allB.min(0)) and np.array_equal(allA.max(0), allB.max(0))), 'boxUeCm': [allB.min(0).round(3).tolist(), allB.max(0).round(3).tolist()]}
o = REP['outline']
if len(apex) != 1 or not o['apexStillUsedByTriangles'] or not o['apexAndRimPositionsIdentical'] or o['rimEdges'] != 12 or o['rimEdgesWithOneNewAndTheSameProtectedTriangles'] != 12 or not o['wholeMeshBoxIdentical'] or set(hist(eb)) - set(hist(ea)): FAIL.append('outline')
# ---- volume
P = ue(B.VR[B.TRI[new_ord]]); flatP = P.reshape(-1, 3); room = np.array([h_roof(p) - p[2] for p in flatP]); isnew = B.TRI[new_ord].reshape(-1) >= len(A.VR)
REP['volume'] = {'newCorners': int(isnew.sum()), 'leastRoomUnderTheOldFacetPlanesCm': round(float(room[isnew].min()), 4), 'lowestNewPointAboveTheRoofUndersideCm': round(float(flatP[isnew][:, 2].min() - RIM_Z), 3), 'largestRadiusOfANewPointCm': round(float(np.hypot(flatP[isnew][:, 0], flatP[isnew][:, 1]).max()), 2),
                 'oldCornersOffTheirAnalyticPlaneCm': float('%.2g' % np.abs(room[~isnew]).max()), 'note': 'room 0 = on an old facet plane (the re-cut roof pieces and the open front of the bay); the old apex / rim corners are stored as float32 values'}
if room[isnew].min() < -1e-6 or flatP[isnew][:, 2].min() <= RIM_Z: FAIL.append('volume')
# ---- shells
par = list(range(len(B.VR)))
def find(x):
    while par[x] != x: par[x] = par[par[x]]; x = par[x]
    return x
for t in B.TRI:
    for j in (1, 2): par[find(int(t[0]))] = find(int(t[j]))
comp = {}
for i, f in enumerate(new_ord): comp.setdefault(find(int(B.TRI[f, 0])), []).append(i)
main = find(int(B.TRI[prot[0], 0])); boxes = []
for c, idx in comp.items():
    if any(find(int(B.TRI[f, 0])) == c for f in prot): continue
    eu = edge_use(B.TRI[new_ord[idx]]); boxes.append({'zone': str(zone[idx[0]]), 'triangles': len(idx), 'closed': all(len(v) == 2 for v in eu.values()), 'vertices': len(set(B.TRI[new_ord[idx]].reshape(-1).tolist()))})
REP['shells'] = {'newTrianglesInOnePieceWithTheRoof': int(sum(len(idx) for c, idx in comp.items() if any(find(int(B.TRI[f, 0])) == c for f in prot[-12:]))), 'seatedSolids': boxes, 'seatedSolidsNote': 'clamping blocks and hinge parts: closed boxes whose bases sit 2 cm below the bay floor or inside the lid; they are meant to pass through those faces'}
if not all(b['closed'] and b['triangles'] == 12 for b in boxes) or len(boxes) != 8: FAIL.append('shells')
# ---- quality
raw = B.VR[B.TRI[new_ord]]; cr = np.cross(raw[:, 1] - raw[:, 0], raw[:, 2] - raw[:, 0]); area = np.linalg.norm(cr, axis=1) / 2; rf = raw.astype(np.float32); c32 = np.cross(rf[:, 1] - rf[:, 0], rf[:, 2] - rf[:, 0]).astype(np.float64)
nn = B.NT[B.NI[new_ord]]; gdir = cr / np.linalg.norm(cr, axis=1)[:, None]; dots = np.einsum('tcj,tj->tc', nn, gdir); tan = B.TAN[new_ord]; bn = B.BIN[new_ord]; uv = B.UT[B.UI[new_ord]]
sgA = np.sign(np.einsum('ij,ij->i', np.cross(A.VR[A.TRI[ROOF, 1]] - A.VR[A.TRI[ROOF, 0]], A.VR[A.TRI[ROOF, 2]] - A.VR[A.TRI[ROOF, 0]]), A.NT[A.NI[ROOF]].sum(1))); assert (sgA > 0).all()
# coplanar overlaps over the whole candidate (protected + new)
ALL = ue(B.VR[B.TRI]); n_all = np.cross(ALL[:, 1] - ALL[:, 0], ALL[:, 2] - ALL[:, 0]); a_all = np.linalg.norm(n_all, axis=1); n_all = n_all / a_all[:, None]; d_all = np.einsum('ij,ij->i', n_all, ALL[:, 0])
def clip_area(T1, T2):
    def area(pp): return 0.5 * abs(sum(pp[i][0] * pp[(i + 1) % len(pp)][1] - pp[(i + 1) % len(pp)][0] * pp[i][1] for i in range(len(pp)))) if len(pp) >= 3 else 0.0
    def ccw(t): return t if (t[1][0] - t[0][0]) * (t[2][1] - t[0][1]) - (t[1][1] - t[0][1]) * (t[2][0] - t[0][0]) > 0 else [t[0], t[2], t[1]]
    out = ccw([np.array(p) for p in T1]); c2 = ccw([np.array(p) for p in T2])
    for i in range(3):
        a, b = c2[i], c2[(i + 1) % 3]; inp, out = out, []; side = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        for j in range(len(inp)):
            p, q = inp[j], inp[(j + 1) % len(inp)]; sp, sq = side(p), side(q)
            if sp >= 0: out.append(p)
            if (sp > 0 and sq < 0) or (sp < 0 and sq > 0): out.append(p + (q - p) * sp / (sp - sq))
        if not out: return 0.0
    return area(out)
cop = []; par_ = np.abs(n_all @ n_all.T) > 1 - 1e-9
for i in range(NFN):
    js = np.nonzero(par_[i, i + 1:])[0] + i + 1
    for j in js:
        s = 1.0 if n_all[i] @ n_all[j] > 0 else -1.0
        if abs(d_all[i] - s * d_all[j]) > 1e-4: continue
        ax = int(np.argmax(np.abs(n_all[i]))); uvx = [m for m in range(3) if m != ax]; ov = clip_area(ALL[i][:, uvx], ALL[j][:, uvx]) / abs(n_all[i][ax])
        if ov > 0.01: cop.append({'a': int(i), 'b': int(j), 'overlapCm2': round(float(ov), 4)})
REP['quality'] = {'newTriangles': int(len(new_ord)), 'trianglesTotal': NFN, 'bySlot': {B.slots[s]: int((B.MAT[new_ord] == s).sum()) for s in sorted(set(B.MAT[new_ord].tolist()))}, 'minAreaCm2': float('%.3g' % area.min()), 'minAreaMm2': float('%.3g' % (area.min() * 100)),
                  'ueDegenerateDropSimulated': int(((c32 ** 2).sum(1) < 1e-8).sum()), 'windingAsSource': bool((dots.sum(1) > 0).all()), 'cornersWithShadingNormalBehindTheFace': int((dots <= 0).sum()), 'minShadingNormalDotGeometric': round(float(dots.min()), 3),
                  'normalLengthError': float('%.2g' % np.abs(np.linalg.norm(nn, axis=2) - 1).max()), 'tangentLengthError': float('%.2g' % np.abs(np.linalg.norm(tan, axis=2) - 1).max()), 'tangentDotNormalMax': float('%.2g' % np.abs(np.einsum('tcj,tcj->tc', tan, nn)).max()),
                  'binormalLengthError': float('%.2g' % np.abs(np.linalg.norm(bn, axis=2) - 1).max()), 'uv0Range': [uv.reshape(-1, 2).min(0).round(4).tolist(), uv.reshape(-1, 2).max(0).round(4).tolist()], 'coplanarOverlapsOver1mm2': cop,
                  'trianglePairsTestedForCoplanarity': int(NFN * (NFN - 1) // 2)}
q = REP['quality']
if q['minAreaMm2'] < 0.01 or q['ueDegenerateDropSimulated'] or not q['windingAsSource'] or q['cornersWithShadingNormalBehindTheFace'] or q['tangentDotNormalMax'] > 1e-6 or cop or abs(np.array(q['uv0Range'])).max() > 2.0: FAIL.append('quality')
# ---- views
V = os.path.join(W, 'views'); idp = os.path.join(V, TAG + '_idmap.npz')
if os.path.exists(idp):
    Z = np.load(idp); OBJ, FACE = Z['obj'], Z['face']; zmap = {int(o_): z for o_, z in zip(new_ord, zone)}; HATCH = [z for z in sorted(set(zone.tolist())) if z != 'roof']
    HUD = {'tabs top-left': [18, 14, 420, 92], 'status top-centre': [486, 20, 792, 54], 'buttons top-right': [1040, 14, 1262, 48], 'trip panel bottom': [414, 614, 866, 692]}
    def stat(binid):
        m = OBJ == binid; fz = np.array([zmap.get(int(f), 'protected') for f in FACE[m]]); ys, xs = np.nonzero(m); hm = np.zeros(OBJ.shape, bool); hm[ys, xs] = np.isin(fz, HATCH); r = {'pixels': int(m.sum()), 'pixelsByZone': {z: int((fz == z).sum()) for z in sorted(set(fz.tolist()))}, 'hatchPixels': int(hm.sum())}
        if hm.any(): hy, hx = np.nonzero(hm); r['hatchBox'] = [int(hx.min()), int(hy.min()), int(hx.max()), int(hy.max())]; r['hatchPixelsTouchingTheFrameEdge'] = int(hm[0].sum() + hm[-1].sum() + hm[:, 0].sum() + hm[:, -1].sum()); r['hatchPixelsUnderHudBoxes'] = {k: int(hm[b[1]:b[3] + 1, b[0]:b[2] + 1].sum()) for k, b in HUD.items()}
        return r, hm
    REP['views'] = {'idMap': 'first hit per pixel, after state, the CPU scene of the render report (no HUD, other site objects missing)', 'hudBoxesPx': HUD, 'hudNote': 'boxes read off the ordinary 720p capture named in scope.json; approximate, generous'}
    hms = {}
    for b_ in (11, 12, 10): REP['views']['belt_mine/0%d' % b_], hms[b_] = stat(b_)
    # where the whole hatch of each bin would project (centre of the lid), in or out of frame
    lidc = np.array(jl(os.path.join(W, 'data', 'build-report.json'))['derived']['hatchCentre'] + [jl(os.path.join(W, 'data', 'build-report.json'))['derived']['floorZ'] + 38.0])
    for rid, row in ROWS.items(): pxy, zz = project(place(lidc, row)); REP['views'][rid]['lidCentrePx'] = pxy.round(1).tolist(); REP['views'][rid]['lidCentreInFrame'] = bool(0 <= pxy[0] < 1280 and 0 <= pxy[1] < 720); REP['views'][rid]['distanceM'] = round(float(zz) / 100, 1); REP['views'][rid]['pixelsPerMetre'] = round(float(640 / math.tan(math.radians(26)) / zz * 100), 1)
    fb, fa = (os.path.join(V, '%s_berth-wide_%s_720.png' % (TAG, s)) for s in ('before', 'after'))
    if os.path.exists(fb) and os.path.exists(fa):
        b = np.asarray(Image.open(fb).convert('RGB')).astype(np.int32); a = np.asarray(Image.open(fa).convert('RGB')).astype(np.int32); d = np.abs(a - b).max(2); ch = d > 8; ys, xs = np.nonzero(ch); lum = lambda im: 0.2126 * im[..., 0] + 0.7152 * im[..., 1] + 0.0722 * im[..., 2]
        REP['views']['cpuFrames'] = {'pixelsOver8Levels': int(ch.sum()), 'pixelsOver16Levels': int((d > 16).sum()), 'pixelsOver32Levels': int((d > 32).sum()), 'changedBox': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], 'shareOfFrame': round(float(ch.mean()), 4),
                                     'pixelsOver8LevelsOnBin011': int((ch & (OBJ == 11)).sum()), 'pixelsOver8LevelsOffTheThreeBins': int((ch & ~np.isin(OBJ, [10, 11, 12])).sum()),
                                     'bin011Hatch': {'pixels': int(hms[11].sum()), 'meanLuminanceBefore': round(float(lum(b)[hms[11]].mean()), 1), 'meanLuminanceAfter': round(float(lum(a)[hms[11]].mean()), 1), 'luminanceStdBefore': round(float(lum(b)[hms[11]].std()), 1), 'luminanceStdAfter': round(float(lum(a)[hms[11]].std()), 1)}}
REP['pass'] = not FAIL; REP['failures'] = FAIL; json.dump(REP, open(OUTJ, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for k in ('file', 'protected', 'outline', 'volume', 'shells', 'quality', 'views'):
    if k in REP: print(k, json.dumps(REP[k], ensure_ascii=False)[:1800])
print('O1_CHECK', 'PASS' if REP['pass'] else 'FAIL', FAIL)
