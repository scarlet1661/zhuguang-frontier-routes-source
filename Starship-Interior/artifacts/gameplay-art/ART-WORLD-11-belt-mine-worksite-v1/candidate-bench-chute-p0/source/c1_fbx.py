# MAIN706 FBX (Claude): the b1 trial (site metres) as one private display mesh SM_W11_BenchChute706 for a new belt_mine row. Template = WORLD-12
# candidate-main-p0 SM_W04_Relay_RecoveryCradle.fbx (three W04 slots, Lcl Rotation (0, 0, 180)); every Geometry array is rewritten.
# Raw cm = ((site - location) * 100)[y, x, z] (W04 row convention UE = location + raw (y, x, z)); flat normals, raw cross = raw normal.
# Slots: 0 GreyStructure -> MI_W11_MineShell, 1 GreyDark -> MI_W11_MineFrame, 2 GreyPanel -> MI_W13_RockLoose (the MAIN694 set); UVs are the
# MAIN694 per-part swatch points (shell plain, frame metal / wear / dark, ore page centre).
# Usage: python c1_fbx.py <mesh.npz> <out dir>
import sys, os, json, hashlib
import numpy as np
MESH, OUT = sys.argv[1:3]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True)
sys.dont_write_bytecode = True; GA = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art'
sys.path.insert(0, os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'source-material-rebuild-p0')); import k6_fbxio as F_
TPL = os.path.join(GA, 'ART-WORLD-12-silent-relay-surfaces-v1', 'candidate-main-p0', 'fbx', 'SM_W04_Relay_RecoveryCradle.fbx')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); arr = lambda nd: F_.value(nd.props[0]); put = lambda nd, t, a_: nd.props.__setitem__(0, F_.array(t, np.asarray(a_).reshape(-1)))
M = np.load(MESH); T = M['NEW'].astype(float); SL = M['SLOT'].astype(int); GR = M['GRP'].astype(str)
LOCM = np.array([-46.0, 121.45, -2.05]); LOC = LOCM * 100.0                         # row pivot: bin footprint centre on the deck top
BINC = np.array([-46.0, 121.45])
UVP = {'chuteWall': (0.03125, 0.968505859375), 'binWall': (0.03125, 0.968505859375), 'binFloor': (0.03125, 0.968505859375),
       'chuteFloor': (0.28125, 0.968505859375), 'chuteTailLip': (0.21875, 0.968505859375), 'lipPlate': (0.21875, 0.968505859375), 'binRim': (0.21875, 0.968505859375),
       'legs': (0.09375, 0.968505859375), 'skids': (0.09375, 0.968505859375)}
# outward orientation in site space: heap top faces up, heap skirts away from the bin centre; built boxes / lumps are already outward
cr = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); flip = np.zeros(len(T), bool)
for i in range(len(T)):
    if GR[i] == 'heap':
        n = cr[i]; c = T[i].mean(0)
        want = np.array([0, 0, 1.0]) if abs(n[2]) > 1e-9 * np.linalg.norm(n) else np.r_[c[:2] - BINC, 0.0]
        flip[i] = n @ want < 0
T[flip] = T[flip][:, [0, 2, 1]]; cr = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); NS = cr / np.linalg.norm(cr, axis=1)[:, None]
area_m2 = 0.5 * np.linalg.norm(cr, axis=1)
RAW = (T - LOCM) * 100.0; RAW = RAW[:, :, [1, 0, 2]]; NR = NS[:, [1, 0, 2]]
V, TRI, key, ORD = [], [], {}, []
def vid(p):
    k = tuple(np.round(p, 4))
    if k not in key: key[k] = len(V); V.append(np.array(p, float))
    return key[k]
for i in range(len(RAW)):
    t = [0, 1, 2]
    if np.dot(np.cross(RAW[i][1] - RAW[i][0], RAW[i][2] - RAW[i][0]), NR[i]) < 0: t = [0, 2, 1]
    TRI.append([vid(RAW[i][j]) for j in t]); ORD.append(t)
V = np.array(V); TRI = np.array(TRI)
crr = np.cross(V[TRI[:, 1]] - V[TRI[:, 0]], V[TRI[:, 2]] - V[TRI[:, 0]]); agree = float(((crr * NR).sum(1) > 0).mean()); areaCm2 = 0.5 * np.linalg.norm(crr, axis=1)
# coplanar overlap check on the raw float64 triangles (any facing): sample centroids + 7 interior points
def coplanar_overlaps():
    pl = {}; bad = []
    for i, t in enumerate(TRI):
        n = crr[i] / np.linalg.norm(crr[i]); n = n if (n[np.argmax(np.abs(n))] > 0) else -n; d = round(float(n @ V[t[0]]), 2); pl.setdefault((tuple(np.round(n, 3)), d), []).append(i)
    W_ = np.array([[1 / 3, 1 / 3, 1 / 3], [.6, .2, .2], [.2, .6, .2], [.2, .2, .6], [.45, .45, .1], [.1, .45, .45], [.45, .1, .45]])
    for k, ids in pl.items():
        if len(ids) < 2: continue
        n = np.array(k[0]); u = np.cross(n, [0, 0, 1] if abs(n[2]) < 0.9 else [1, 0, 0]); u /= np.linalg.norm(u); w = np.cross(n, u)
        P2 = {i: np.array([[V[v] @ u, V[v] @ w] for v in TRI[i]]) for i in ids}
        def inside(p, Tt):
            a, b, c = Tt; d1 = np.cross(b - a, p - a); d2 = np.cross(c - b, p - b); d3 = np.cross(a - c, p - c); return (d1 > 1e-6 and d2 > 1e-6 and d3 > 1e-6) or (d1 < -1e-6 and d2 < -1e-6 and d3 < -1e-6)
        for a_ in range(len(ids)):
            for b_ in range(a_ + 1, len(ids)):
                Ta, Tb = P2[ids[a_]], P2[ids[b_]]
                if any(inside(wv @ Ta, Tb) for wv in W_) or any(inside(wv @ Tb, Ta) for wv in W_): bad.append((int(ids[a_]), int(ids[b_]), GR[ids[a_]], GR[ids[b_]]))
    return bad
ovl = coplanar_overlaps()
UVS = np.array([[UVP.get(GR[i], (0.5, 0.5))] * 3 for i in range(len(TRI))], float)
NRM = np.repeat(NR[:, None, :], 3, axis=1)
TA, BI = [], []
for k, t in enumerate(TRI):
    p = V[t]; e1 = p[1] - p[0]
    for j in range(3):
        nn = NRM[k, j]; tt = e1 - nn * (e1 @ nn); tt = tt / max(np.linalg.norm(tt), 1e-12); TA.append(tt); BI.append(np.cross(nn, tt))
d = F_.read(TPL); O = [n for n in d['top'] if n.name == 'Objects'][0]; geos = [n for n in O.kids if n.name == 'Geometry']; assert len(geos) == 1; g = geos[0]
CI = TRI.ravel(); PVI = CI.copy(); PVI[2::3] = -PVI[2::3] - 1; first = {}
for c in range(len(CI)):
    f, j = divmod(c, 3); a, b = TRI[f][j], TRI[f][(j + 1) % 3]; first.setdefault((min(a, b), max(a, b)), c)
nc = len(CI); LN = g.one('LayerElementNormal'); LU = g.one('LayerElementUV')
put(g.one('Vertices'), 'd', V); put(g.one('PolygonVertexIndex'), 'i', PVI.astype(np.int32)); put(g.one('Edges'), 'i', np.array(sorted(first.values()), np.int32))
put(LN.one('Normals'), 'd', NRM.reshape(-1, 3)); put(LN.one('NormalsIndex'), 'i', np.arange(nc, dtype=np.int32)); put(LU.one('UV'), 'd', UVS.reshape(-1, 2)); put(LU.one('UVIndex'), 'i', np.arange(nc, dtype=np.int32))
put(g.one('LayerElementTangent').one('Tangents'), 'd', np.array(TA)); put(g.one('LayerElementBinormal').one('Binormals'), 'd', np.array(BI))
put(g.one('LayerElementSmoothing').one('Smoothing'), 'i', np.zeros(len(TRI), np.int32)); put(g.one('LayerElementMaterial').one('Materials'), 'i', SL.astype(np.int32))
NAME = 'SM_W11_BenchChute706'; data = F_.write_bytes(d); dst = os.path.join(OUT, 'fbx', NAME + '.fbx'); open(dst, 'wb').write(data)
d2 = F_.read(dst); g2 = [n for n in [n for n in d2['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]
rv = np.abs(np.asarray(arr(g2.one('Vertices'))).reshape(-1, 3) - V).max(); mats = [F_.value(n.props[1]).decode(errors='replace').split('\x00')[0] for n in [n for n in d2['top'] if n.name == 'Objects'][0].kids if n.name == 'Material']
site = (LOC + V[:, [1, 0, 2]]) / 100.0; back = site[TRI]; backErr = float(np.abs(back - np.array([T[i][ORD[i]] for i in range(len(T))])).max())
REP = {'template': {'path': os.path.relpath(TPL, os.path.dirname(GA)).replace(os.sep, '/'), 'sha256': sha(TPL)}, 'candidate': {'path': 'fbx/%s.fbx' % NAME, 'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)},
       'row': {'id': 'belt_mine/chute706', 'locationUeCm': LOC.round(3).tolist(), 'xAxisUe': [1, 0, 0], 'yAxisUe': [0, 1, 0], 'zAxisUe': [0, 0, 1], 'scale': 1.0, 'placement': 'UE = location + raw (y, x, z) cm (W04 row convention)', 'collision': 'NoCollision (display only)'},
       'slots': {'0 ' + mats[0]: '/Game/World428/Finish563/MI_W11_MineShell (chute walls, bin walls / floor)', '1 ' + mats[1]: '/Game/World428/Finish563/MI_W11_MineFrame (wear floor, lip plate, tail kicker, rims, legs, skids)',
                 '2 ' + mats[2]: '/Game/World428/Finish568/MI_W13_RockLoose (ore on the chute, stream, bench lumps, heap)'},
       'uvSwatches': 'MAIN694 spec per-part points: shell plain (0.03125, 0.9685), metal (0.21875, 0.9685), wear (0.28125, 0.9685), dark (0.09375, 0.9685), ore (0.5, 0.5)',
       'triangles': int(len(TRI)), 'bySlot': {str(s): int((SL == s).sum()) for s in sorted(set(SL.tolist()))}, 'byGroup': {gg: int((GR == gg).sum()) for gg in sorted(set(GR.tolist()))},
       'siteBoundsM': [site.min(0).round(4).tolist(), site.max(0).round(4).tolist()],
       'checks': {'windingAgreesWithNormals': agree, 'minAreaCm2': round(float(areaCm2.min()), 3), 'coplanarOverlaps': len(ovl), 'coplanarList': ovl[:20], 'rereadVerticesMaxDiffCm': float(rv), 'siteRoundTripMaxM': backErr, 'headingFlipsOnHeap': int(flip.sum())}}
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print('FBX_OK', json.dumps(REP, ensure_ascii=False)[:2500])
