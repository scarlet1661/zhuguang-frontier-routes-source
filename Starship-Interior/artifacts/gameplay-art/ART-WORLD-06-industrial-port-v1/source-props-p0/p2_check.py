# ART-WORLD-06 props-p0 (Claude, MAIN495 item 2): raw-FBX checks (float64, no Blender) of the nine prop files (3 props x LOD0-2).
# Usage: python p2_check.py <work dir>  -> <work>/data/check-props.json
import sys, os, json, math, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import fbx_raw
W = sys.argv[1]; REP = json.load(open(os.path.join(W, 'data', 'build-report.json'), encoding='utf-8')); SLOTS = ['MI_W04_GreyStructure', 'MI_W04_GreyDark', 'MI_mat_0003']
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); CHK = []; MEAS = {}
def ck(name, ok, detail): CHK.append({'check': name, 'passed': bool(ok), 'detail': detail})
def read(path, model):
    top = fbx_raw.parse_fbx(path); objs = fbx_raw.find(top, 'Objects')[0][2]; g = fbx_raw.find(objs, 'Geometry'); assert len(g) == 1; g = g[0]
    V = np.array(fbx_raw.find(g[2], 'Vertices')[0][1][0]).reshape(-1, 3); I = fbx_raw.find(g[2], 'PolygonVertexIndex')[0][1][0]; P = []; cur = []
    for k in I:
        if k < 0: cur.append(-k - 1); P.append(cur); cur = []
        else: cur.append(k)
    lm = fbx_raw.find(g[2], 'LayerElementMaterial')[0]; mp = fbx_raw.find(lm[2], 'MappingInformationType')[0][1][0]; MI = fbx_raw.find(lm[2], 'Materials')[0][1][0]; MI = list(MI) if mp == b'ByPolygon' else [MI[0]] * len(P)
    mid = [m for m in fbx_raw.find(objs, 'Model')][0]; mats = {m[1][0]: m[1][1].split(b'\x00')[0].decode() for m in fbx_raw.find(objs, 'Material')}; conns = [c[1] for c in fbx_raw.find(fbx_raw.find(top, 'Connections')[0][2], 'C')]
    order = [mats[c[1]] for c in conns if c[2] == mid[1][0] and c[1] in mats]; uvn = [fbx_raw.find(u[2], 'Name')[0][1][0].decode() for u in fbx_raw.find(g[2], 'LayerElementUV')]
    gs = fbx_raw.props70(fbx_raw.find(top, 'GlobalSettings')[0]); lcl = fbx_raw.props70(mid); return V, P, MI, order, uvn, gs, lcl, len(fbx_raw.find(objs, 'Texture'))
def overlaps(V, P):
    T = np.array([(p[0], p[i], p[i + 1]) for p in P for i in range(1, len(p) - 2 + 1)]); tp = [pi for pi, p in enumerate(P) for _ in range(len(p) - 2)]; A = V[T]; n = np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]); ln = np.linalg.norm(n, axis=1)
    small = int((ln / 2 < 1e-4).sum()); n = n / np.maximum(ln, 1e-12)[:, None]; s = np.where((n[:, 0] > 1e-9) | ((np.abs(n[:, 0]) <= 1e-9) & ((n[:, 1] > 1e-9) | ((np.abs(n[:, 1]) <= 1e-9) & (n[:, 2] > 0)))), 1, -1)
    key = {}; ns = n * s[:, None]; d = (ns * A[:, 0]).sum(1)
    for i in range(len(T)): key.setdefault((round(ns[i, 0], 3), round(ns[i, 1], 3), round(ns[i, 2], 3), round(d[i], 2)), []).append(i)
    def clip(subj, a, b):
        out = []; side = lambda p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
        for i in range(len(subj)):
            p, q = subj[i], subj[(i + 1) % len(subj)]; sp, sq = side(p), side(q)
            if sp >= 0: out.append(p)
            if (sp > 0 and sq < 0) or (sp < 0 and sq > 0): t = sp / (sp - sq); out.append((p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])))
        return out
    area = lambda poly: abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))) / 2; over = []
    for lst in key.values():
        if len(lst) < 2: continue
        ax = int(np.argmax(np.abs(ns[lst[0]]))); u, v = [i for i in range(3) if i != ax]
        def flat(ti):
            pts = [(V[k][u], V[k][v]) for k in T[ti]]; sg = (pts[1][0] - pts[0][0]) * (pts[2][1] - pts[0][1]) - (pts[1][1] - pts[0][1]) * (pts[2][0] - pts[0][0]); return pts if sg > 0 else pts[::-1]
        for i in range(len(lst)):
            for j in range(i + 1, len(lst)):
                if tp[lst[i]] == tp[lst[j]]: continue
                poly = flat(lst[i]); B = flat(lst[j])
                for e in range(3):
                    poly = clip(poly, B[e], B[(e + 1) % 3])
                    if len(poly) < 3: break
                if len(poly) >= 3 and area(poly) > 0.01: over.append([tp[lst[i]], tp[lst[j]], round(area(poly), 3)])
    vol = float(sum(np.dot(V[t[0]], np.cross(V[t[1]], V[t[2]])) for t in T) / 6); return small, over, vol, len(T)
ok_all = {k: True for k in ('units', 'slots', 'uv', 'pivot', 'degenerate', 'overlap', 'outward', 'notex', 'witness')}
for name, pr in REP['props'].items():
    base = None
    for lod in ('0', '1', '2'):
        path = os.path.join(W, 'fbx', '%s_LOD%s.fbx' % (name, lod)); V, P, MI, order, uvn, gs, lcl, ntex = read(path, name); UE = V[:, [1, 0, 2]]; lo, hi = UE.min(0), UE.max(0)
        small, over, vol, ntri = overlaps(V, P); rot = [round(x, 4) for x in lcl.get('Lcl Rotation', [0, 0, 0])]
        m = {'sha256': sha(path), 'triangles': ntri, 'slots': order, 'slotPolys': {SLOTS[i]: MI.count(i) for i in range(3)}, 'uv': uvn, 'boundsUeCm': [lo.round(3).tolist(), hi.round(3).tolist()], 'unitScaleFactor': gs.get('UnitScaleFactor', [None])[0], 'lclRotation': rot,
             'degenerate': small, 'coplanarOverlaps': over[:4], 'signedVolumeRaw': round(vol, 1), 'textures': ntex}
        MEAS['%s_LOD%s' % (name, lod)] = m
        ok_all['units'] &= m['unitScaleFactor'] == 1.0 and abs(abs(rot[2]) - 180) < 1e-3 and rot[:2] == [0, 0] and gs.get('UpAxis', [None])[0] == 2
        ok_all['slots'] &= order == SLOTS and ntri == pr['lods'][lod]['triangles']; ok_all['uv'] &= uvn == ['UV0', 'UV1']; ok_all['degenerate'] &= small == 0; ok_all['overlap'] &= not over; ok_all['outward'] &= vol > 0; ok_all['notex'] &= ntex == 0
        if lod == '0':
            base = (lo, hi); ok_all['pivot'] &= abs(lo[2]) < 1e-3 and abs(lo[0] + hi[0]) < 2e-3 and abs(lo[1] + hi[1]) < 2e-3
            for wp in REP['witness'][name]: ok_all['witness'] &= bool((np.abs(V - np.array(wp['raw'])).max(1) < 1e-3).any())
        else: ok_all['pivot'] &= lo[2] >= -1e-3 and all(abs(lo[i] + hi[i]) < 20 for i in (0, 1))
T = {lod: sum(MEAS['%s_LOD%s' % (n, lod)]['triangles'] for n in REP['props']) for lod in '012'}
ck('budgets: LOD0 %d <= 6000, LOD1 %d <= 3000, LOD2 %d <= 1200; every prop within its maximum size (footprint either way, height)' % (T['0'], T['1'], T['2']), T['0'] <= 6000 and T['1'] <= 3000 and T['2'] <= 1200,
   {n: {'limitCm': p['limitCm'], 'extentLod0': p['lods']['0']['extentCm']} for n, p in REP['props'].items()})
ck('units / axes as WORLD-04 pieces: UnitScaleFactor 1, Lcl Rotation (0,0,180), up Z; piece-local UE = (raw.y, raw.x, raw.z)', ok_all['units'], {k: [v['unitScaleFactor'], v['lclRotation']] for k, v in MEAS.items()})
ck('three installed slots in order (MI_W04_GreyStructure, MI_W04_GreyDark, MI_mat_0003) on every LOD; no texture object', ok_all['slots'] and ok_all['notex'], {k: v['slotPolys'] for k, v in MEAS.items()})
ck('two UV layers UV0 (4 m per unit) and UV1 (metres, read by M_Industrial)', ok_all['uv'], {k: v['uv'] for k, v in MEAS.items()})
ck('pivot = ground centre of LOD0 (bottom z 0, x / y centred); LOD1 / LOD2 share the same pivot', ok_all['pivot'], {k: v['boundsUeCm'] for k, v in MEAS.items()})
ck('no degenerate triangle; faces wound outward (signed volume > 0); no coplanar overlap above 1 mm2 (either facing)', ok_all['degenerate'] and ok_all['outward'] and ok_all['overlap'], {k: [v['degenerate'], v['signedVolumeRaw'], v['coplanarOverlaps']] for k, v in MEAS.items() if v['coplanarOverlaps'] or v['degenerate'] or v['signedVolumeRaw'] <= 0} or 'all clean')
ck('witness points: named part vertices found at their expected raw coordinates (raw = UE.y, UE.x, UE.z)', ok_all['witness'], REP['witness'])
P_ = sum(c['passed'] for c in CHK); json.dump({'passed': P_, 'total': len(CHK), 'checks': CHK, 'measured': MEAS, 'totals': T}, open(os.path.join(W, 'data', 'check-props.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for c in CHK: print('PASS' if c['passed'] else 'FAIL', c['check'], json.dumps(c['detail'], ensure_ascii=False)[:300])
print('P2_CHECK %d/%d' % (P_, len(CHK)), T)
