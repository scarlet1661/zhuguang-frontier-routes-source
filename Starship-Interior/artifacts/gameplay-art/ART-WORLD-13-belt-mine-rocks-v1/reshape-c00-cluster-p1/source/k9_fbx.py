# ART-WORLD-13 reshape-c00-cluster-p1 (Claude): one private display FBX per reshaped instance, written as a raw edit of that instance's installed
# display FBX (C00: published notch display 2e9a9f41; others: Finish568 sources), as in k8_fbx.py. Exact inverse row mapping (transform kept);
# vertices equal to source vertices take the source raw coordinates; faces inside a source triangle keep its normals / UVs, every other face
# (cut planes, added blocks) is flat with a planar UV at the source density and smoothing group 0.
# Checks: closed 2-manifold, winding vs normals, UE degenerate rule, re-read, round trip.
# Usage: python k9_fbx.py <survey.json> <build dir> <spec.json> <out dir>
import sys, os, json, hashlib
sys.dont_write_bytecode = True
import numpy as np
from collections import Counter
SVJ, BLD, SPEC, OUT = sys.argv[1:5]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True)
sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as F_
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import k9_attr as KA
arr = lambda nd: F_.value(nd.props[0]); put = lambda nd, t, a_: nd.props.__setitem__(0, F_.array(t, np.asarray(a_).reshape(-1)))
S = json.load(open(SVJ, encoding='utf-8')); P = json.load(open(SPEC, encoding='utf-8'))
NAMES = {'C00': 'SM_W04_Mine_RockMain_C00Ridge713', 'C02': 'SM_W04_Mine_RockB_C02RidgeFront713', 'C10': 'SM_W04_Mine_Boulder_C10Chip713R', 'C08': 'SM_W04_Mine_Boulder_C08Chip713R',
         'C01': 'SM_W04_Mine_RockB_C01Blade713', 'C09': 'SM_W04_Mine_Boulder_C09Wedge713R'}
REP = {}
for iid, inst in S['instances'].items():
    row = inst['row']; AX = np.array([row[k + 'AxisUe'] for k in 'xyz']); LC = np.array(row['locationUeCm']); SCL = row['scale']; IAX = np.linalg.inv(AX)
    toraw = lambda X: (((np.asarray(X) * 100.0 - LC) @ IAX) / SCL)[..., [1, 0, 2]]; nraw = lambda N: (np.asarray(N) @ IAX)[..., [1, 0, 2]]
    V, Fc, NCs, UV, L, parent, W0, T0, dens = KA.after_attrs(os.path.join(BLD, iid + '.npz'), row, inst['displayFbx'], want_raw=True)
    d = F_.read(inst['displayFbx']); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
    V0 = arr(g.one('Vertices')).reshape(-1, 3); assert np.abs(toraw(W0) - V0).max() < 1e-6, iid
    Vr = toraw(V); same = {tuple(np.round(w, 6)): j for j, w in enumerate(W0)}; exact = 0
    for i, v in enumerate(V):
        j = same.get(tuple(np.round(v, 6)))
        if j is not None: Vr[i] = V0[j]; exact += 1
    NC = nraw(NCs); NC /= np.linalg.norm(NC, axis=2)[..., None]
    cr = np.cross(Vr[Fc[:, 1]] - Vr[Fc[:, 0]], Vr[Fc[:, 2]] - Vr[Fc[:, 0]])
    if ((cr * NC.mean(1)).sum(1) > 0).mean() < 0.5: Fc = Fc[:, [0, 2, 1]]; NC = NC[:, [0, 2, 1]]; UV = UV[:, [0, 2, 1]]; cr = -cr
    agree = float(((cr * NC.mean(1)).sum(1) > 0).mean()); c2 = (cr ** 2).sum(1)
    ec = Counter(tuple(sorted((int(a), int(b)))) for t in Fc for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))); nonman = sum(1 for v in ec.values() if v != 2)
    TA, BI = [], []
    for k, t in enumerate(Fc):
        p = Vr[t]; e1, e2 = p[1] - p[0], p[2] - p[0]; d1, d2 = UV[k, 1] - UV[k, 0], UV[k, 2] - UV[k, 0]; r_ = d1[0] * d2[1] - d2[0] * d1[1]
        Tt, Bt = ((e1 * d2[1] - e2 * d1[1]) / r_, (e2 * d1[0] - e1 * d2[0]) / r_) if abs(r_) > 1e-14 else (e1, e2)
        for j in range(3):
            nn = NC[k, j]; tt = Tt - nn * (Tt @ nn); tt = tt / max(np.linalg.norm(tt), 1e-12); sg = 1.0 if np.cross(nn, tt) @ Bt >= 0 else -1.0; TA.append(tt); BI.append(np.cross(nn, tt) * sg)
    CI = Fc.ravel(); PVI = CI.copy(); PVI[2::3] = -PVI[2::3] - 1; first = {}
    for c in range(len(CI)):
        f, j = divmod(c, 3); a, b = Fc[f][j], Fc[f][(j + 1) % 3]; first.setdefault((min(a, b), max(a, b)), c)
    LN = g.one('LayerElementNormal'); LU = g.one('LayerElementUV'); nc = len(CI)
    put(g.one('Vertices'), 'd', Vr); put(g.one('PolygonVertexIndex'), 'i', PVI.astype(np.int32)); put(g.one('Edges'), 'i', np.array(sorted(first.values()), np.int32))
    put(LN.one('Normals'), 'd', NC.reshape(-1, 3)); put(LN.one('NormalsIndex'), 'i', np.arange(nc, dtype=np.int32)); put(LU.one('UV'), 'd', UV.reshape(-1, 2)); put(LU.one('UVIndex'), 'i', np.arange(nc, dtype=np.int32))
    put(g.one('LayerElementTangent').one('Tangents'), 'd', np.array(TA)); put(g.one('LayerElementBinormal').one('Binormals'), 'd', np.array(BI))
    put(g.one('LayerElementSmoothing').one('Smoothing'), 'i', np.where(parent >= 0, 1, 0).astype(np.int32))
    data = F_.write_bytes(d); dst = os.path.join(OUT, 'fbx', NAMES[iid] + '.fbx'); open(dst, 'wb').write(data)
    d2 = F_.read(dst); g2 = [n for n in [n for n in d2['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; assert np.abs(arr(g2.one('Vertices')).reshape(-1, 3) - Vr).max() < 1e-9
    m2 = KA.unpack(dst); Wb = (LC + m2['vertices'][:, [1, 0, 2]] * SCL @ AX) / 100.0; rt = float(np.abs(np.sort(Wb, 0) - np.sort(V, 0)).max())
    sp = P['instances'][iid]
    REP[iid] = dict(fbx='fbx/%s.fbx' % NAMES[iid], sha256=hashlib.sha256(data).hexdigest(), bytes=len(data), source=dict(path=inst['displayFbx'], sha256=inst['displaySha']),
                    triangles=dict(installed=int(len(T0)), reshaped=int(len(Fc)), keptFromSource=int((parent >= 0).sum()), flatNew=int((parent < 0).sum())),
                    checks=dict(nonManifoldEdges=nonman, windingAgreesWithNormals=round(agree, 4), minCross2Cm4=float(c2.min()), ueDegenerateDropped=int((c2 < 1e-8).sum()),
                                verticesExactFromSource='%d/%d' % (exact, len(V)), uvDensityPerM=round(dens, 5), roundTripMaxMm=round(rt * 1000, 4)),
                    role=sp.get('role', ''), base=sp.get('base', 'installed'), precuts=sp.get('precuts', []), blocks=[{k: v for k, v in b.items()} for b in sp.get('blocks', [])])
    print(iid, REP[iid]['sha256'][:8], json.dumps(REP[iid]['triangles']), json.dumps(REP[iid]['checks']))
json.dump(REP, open(os.path.join(OUT, 'fbx-report.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
