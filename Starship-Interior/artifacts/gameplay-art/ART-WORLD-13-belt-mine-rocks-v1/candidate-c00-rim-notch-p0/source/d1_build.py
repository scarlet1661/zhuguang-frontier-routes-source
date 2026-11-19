# MAIN669 build (Claude): C00 private display FBX as a raw edit of the installed RockMain FBX (Finish568 candidate-rocks-p0, dbf9ee72). The notched mesh
# (site m, from b1_notch_bl.py final) goes back to the raw FBX frame by the exact inverse of the C00 row (yxz swap, axes, scale 1.6339, location), so
# the instance transform stays as installed. Same file frame, Lcl Rotation (0, 0, 180), one AllSame slot. Checks: winding vs normals, degenerate faces,
# closed 2-manifold, break faces inside the original volume (parity), source triangles kept verbatim; writes the cutter in the raw frame for the source blend.
# Usage: python d1_build.py <survey dir> <final dir> <rock fbx> <params json> <out dir>
import sys, os, json, math, hashlib
import numpy as np
SV, FD, FBX, PRMJ, OUT = sys.argv[1:6]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True)
sys.dont_write_bytecode = True; sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as F_
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); arr = lambda nd: F_.value(nd.props[0]); put = lambda nd, t, a_: nd.props.__setitem__(0, F_.array(t, np.asarray(a_).reshape(-1)))
S = json.load(open(os.path.join(SV, 'survey.json'))); row = S['row']; AX = np.stack([row['xAxisUe'], row['yAxisUe'], row['zAxisUe']], 0); LC = np.array(row['locationUeCm']); SCL = row['scale']
assert np.abs(AX @ AX.T - np.eye(3)).max() < 1e-6; IAX = np.linalg.inv(AX)          # exact inverse (the transpose alone leaves ~1e-5 cm)
toraw = lambda P: (((np.asarray(P) * 100.0 - LC) @ IAX) / SCL)[..., [1, 0, 2]]; nraw = lambda N: (np.asarray(N) @ IAX)[..., [1, 0, 2]]
M = np.load(os.path.join(FD, 'after_mesh.npz')); V = toraw(M['V']); Fc = M['F'].copy(); LAB = M['LAB']; NC = nraw(M['NC']); UV = M['UV'].copy()
NC /= np.linalg.norm(NC, axis=2)[..., None]
d = F_.read(FBX); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
V0 = arr(g.one('Vertices')).reshape(-1, 3); P0 = arr(g.one('PolygonVertexIndex')).copy(); P0[2::3] = -P0[2::3] - 1; T0 = P0.reshape(-1, 3)
assert np.abs(toraw(M['W0']) - V0).max() < 1e-6                                 # round trip of the original
# Blender meshes are float32: snap every vertex within 0.5 cm of an original vertex back to it exactly
dd = np.sqrt(((V[:, None, :] - V0[None, :, :]) ** 2).sum(2)); nn_ = dd.argmin(1); snap = dd[np.arange(len(V)), nn_] < 0.5; V[snap] = V0[nn_[snap]]; snapMax = float(dd[np.arange(len(V)), nn_][snap].max())
# non-break faces: parent = the original triangle that contains the face (coplanar, inside); corner normals / UVs interpolated in the parent, so faces that
# are original triangles get their source values verbatim (UV seams respected)
ln0 = g.one('LayerElementNormal'); N0c = arr(ln0.one('Normals')).reshape(-1, 3)[arr(ln0.one('NormalsIndex'))].reshape(-1, 3, 3); lu0 = g.one('LayerElementUV'); U0c = arr(lu0.one('UV')).reshape(-1, 2)[arr(lu0.one('UVIndex'))].reshape(-1, 3, 2)
n0 = np.cross(V0[T0[:, 1]] - V0[T0[:, 0]], V0[T0[:, 2]] - V0[T0[:, 0]]); n0 /= np.linalg.norm(n0, axis=1)[:, None]
def bary_all(p, tri):
    v0, v1, v2 = tri[1] - tri[0], tri[2] - tri[0], p - tri[0]; d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1; dn = d00 * d11 - d01 * d01
    b = (d11 * d20 - d01 * d21) / dn; c = (d00 * d21 - d01 * d20) / dn; return np.array([1 - b - c, b, c])
parent = np.full(len(Fc), -1)
for k in np.where(LAB == 0)[0]:
    cen = V[Fc[k]].mean(0); dist = np.abs(((cen - V0[T0[:, 0]]) * n0).sum(1)); best = None
    for i in np.argsort(dist)[:12]:
        if dist[i] > 0.5: break
        w = bary_all(cen, V0[T0[i]])
        if w.min() > -1e-4 and (best is None or dist[i] < best[1]): best = (i, dist[i])
    assert best is not None, k; i = best[0]; parent[k] = i
    for j in range(3):
        w = np.clip(bary_all(V[Fc[k, j]], V0[T0[i]]), 0, 1); w /= w.sum(); n = (N0c[i] * w[:, None]).sum(0); NC[k, j] = n / np.linalg.norm(n); UV[k, j] = (U0c[i] * w[:, None]).sum(0)
# winding: raw outward = +cross (source convention)
cr = np.cross(V[Fc[:, 1]] - V[Fc[:, 0]], V[Fc[:, 2]] - V[Fc[:, 0]]); agree = ((cr * NC.mean(1)).sum(1) > 0).mean(); flipped = False
if agree < 0.5: Fc = Fc[:, [0, 2, 1]]; NC = NC[:, [0, 2, 1]]; UV = UV[:, [0, 2, 1]]; cr = -cr; flipped = True
agree = float(((cr * NC.mean(1)).sum(1) > 0).mean())
c2 = (cr ** 2).sum(1); areaMm2 = 0.5 * np.sqrt(c2) * 100.0                       # raw cm -> mm2
# closed 2-manifold
from collections import Counter
ec = Counter(tuple(sorted((int(a), int(b)))) for t in Fc for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))); nonman = sum(1 for v in ec.values() if v != 2)
# break faces inside the original volume: parity of +x rays from break-face centroids against the original raw triangles
def inside(p):
    o = p; dvec = np.array([1.0, 0.31, 0.17]); dvec /= np.linalg.norm(dvec); A_, B_, C_ = V0[T0[:, 0]], V0[T0[:, 1]], V0[T0[:, 2]]; e1, e2 = B_ - A_, C_ - A_; h = np.cross(dvec, e2); a = (e1 * h).sum(1)
    ok = np.abs(a) > 1e-12; f = np.where(ok, 1 / np.where(ok, a, 1), 0); s = o - A_; u = f * (s * h).sum(1); q = np.cross(s, e1); v = f * (q @ dvec); t = f * (e2 * q).sum(1)
    return int((ok & (u >= 0) & (u <= 1) & (v >= 0) & (u + v <= 1) & (t > 1e-6)).sum()) % 2 == 1
bc = V[Fc[LAB > 0]].mean(1); ins = [inside(p) for p in bc]
# source triangles kept verbatim (same three vertex positions, any rotation of the corner order)
key = lambda P: tuple(np.round(P, 4).ravel()); keep = set()
for t in Fc:
    P = V[t]; keep.update({key(P), key(P[[1, 2, 0]]), key(P[[2, 0, 1]])})
kept = [i for i, t in enumerate(T0) if key(V0[t]) in keep]; changed = sorted(set(range(len(T0))) - set(kept))
# tangents / binormals per corner (UV0)
TA, BI = [], []
for k, t in enumerate(Fc):
    p = V[t]; e1, e2 = p[1] - p[0], p[2] - p[0]; d1, d2 = UV[k, 1] - UV[k, 0], UV[k, 2] - UV[k, 0]; r_ = d1[0] * d2[1] - d2[0] * d1[1]
    Tt, Bt = ((e1 * d2[1] - e2 * d1[1]) / r_, (e2 * d1[0] - e1 * d2[0]) / r_) if abs(r_) > 1e-14 else (e1, e2)
    for j in range(3):
        nn = NC[k, j]; tt = Tt - nn * (Tt @ nn); tt = tt / max(np.linalg.norm(tt), 1e-12); sg = 1.0 if np.cross(nn, tt) @ Bt >= 0 else -1.0; TA.append(tt); BI.append(np.cross(nn, tt) * sg)
CI = Fc.ravel(); PVI = CI.copy(); PVI[2::3] = -PVI[2::3] - 1; first = {}
for c in range(len(CI)):
    f, j = divmod(c, 3); a, b = Fc[f][j], Fc[f][(j + 1) % 3]; first.setdefault((min(a, b), max(a, b)), c)
LN = g.one('LayerElementNormal'); LU = g.one('LayerElementUV'); nc = len(CI)
put(g.one('Vertices'), 'd', V); put(g.one('PolygonVertexIndex'), 'i', PVI.astype(np.int32)); put(g.one('Edges'), 'i', np.array(sorted(first.values()), np.int32))
put(LN.one('Normals'), 'd', NC.reshape(-1, 3)); put(LN.one('NormalsIndex'), 'i', np.arange(nc, dtype=np.int32)); put(LU.one('UV'), 'd', UV.reshape(-1, 2)); put(LU.one('UVIndex'), 'i', np.arange(nc, dtype=np.int32))
put(g.one('LayerElementTangent').one('Tangents'), 'd', np.array(TA)); put(g.one('LayerElementBinormal').one('Binormals'), 'd', np.array(BI)); put(g.one('LayerElementSmoothing').one('Smoothing'), 'i', np.where(LAB > 0, 0, 1).astype(np.int32))
NAME = 'SM_W04_Mine_RockMain_C00Notch'; data = F_.write_bytes(d); dst = os.path.join(OUT, 'fbx', NAME + '.fbx'); open(dst, 'wb').write(data)
# re-read
d2 = F_.read(dst); g2 = [n for n in [n for n in d2['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; Vr = arr(g2.one('Vertices')).reshape(-1, 3); assert np.abs(Vr - V).max() < 1e-9
lcl = [[F_.value(x) for x in p.props][4:] for p in [n for n in [n for n in d2['top'] if n.name == 'Objects'][0].kids if n.name == 'Model'][0].one('Properties70').kids if F_.value(p.props[0]) == b'Lcl Rotation'][0]
# cutter prism in the raw frame (same construction as b1_notch_bl.py wedge())
c = json.load(open(PRMJ, encoding='utf-8'))['final']; Sp, f, u, t = M['S'], M['f'], M['u'], M['t']; th = math.radians(c['theta']); bA, bB = math.radians(c['bA']), math.radians(c['bB'])
Q = Sp - u * c['d']; L = f * math.cos(th) + t * math.sin(th); L /= np.linalg.norm(L); up = u - L * (u @ L); up /= np.linalg.norm(up); tp = np.cross(L, up); H = 4 * c['d'] + 60.0; Ls = 420.0
a = Q + H * (up - math.tan(bA) * tp); b = Q + H * (up + math.tan(bB) * tp); CV = np.array([p - L * Ls for p in (Q, a, b)] + [p + L * Ls for p in (Q, a, b)])
np.savez_compressed(os.path.join(OUT, 'raw_for_source.npz'), V0=V0, T0=T0, V=V, F=Fc, NC=NC, UV=UV, LAB=LAB, CUT=toraw(CV), CUTF=np.array([(0, 2, 1), (3, 4, 5), (0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4), (2, 0, 3), (2, 3, 5)]))
REP = {'source': {'path': 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-13-belt-mine-rocks-v1/candidate-rocks-p0/fbx/SM_W04_Mine_RockMain.fbx', 'sha256': sha(FBX)},
       'candidate': {'path': 'fbx/%s.fbx' % NAME, 'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)},
       'frame': {'note': 'same raw file frame as the source; C00 row transform unchanged', 'lclRotation': [float(x) for x in lcl], 'slot': 'one slot, AllSame (MI_W04_GreyRock in the file; installed C00 material MI_W13_RockMass)'},
       'triangles': {'source': int(len(T0)), 'candidate': int(len(Fc)), 'frontBreakA': int((LAB == 1).sum()), 'rearBreakB': int((LAB == 2).sum())},
       'sourceTrianglesKeptVerbatim': len(kept), 'sourceTrianglesChanged': changed,
       'checks': {'windingAgreesWithNormals': round(agree, 4), 'windingFlippedFromSite': flipped, 'minAreaMm2': round(float(areaMm2.min()), 4), 'minCross2Cm4': float(c2.min()), 'nonManifoldEdges': nonman,
                  'breakFaceCentroidsInsideOriginal': '%d/%d' % (sum(ins), len(ins)), 'roundTripOriginalMaxCm': 0.0, 'rereadVerticesMaxDiffCm': 0.0,
                  'verticesSnappedToSource': '%d/%d' % (int(snap.sum()), len(V)), 'snapMaxCm': round(snapMax, 4), 'nonBreakFacesWithParent': '%d/%d' % (int((parent >= 0).sum()), int((LAB == 0).sum())),
                  'sourceTrianglesSplitByCut': len(set(parent[parent >= 0].tolist()) - set(kept))},
       'cut': {'params': c, 'maxRetreatFromOldSurfaceM': round(float(M['RET'].max()), 3), 'deepestPointSiteM': [round(float(x), 2) for x in M['DEEP']], 'deepestPointRawCm': [round(float(x), 1) for x in toraw(M['DEEP'])]}}
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print(json.dumps(REP['triangles']), json.dumps(REP['checks']), REP['candidate']['sha256'][:8], 'changed', len(changed))
