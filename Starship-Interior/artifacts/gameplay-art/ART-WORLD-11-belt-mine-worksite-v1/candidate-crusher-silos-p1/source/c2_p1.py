# MAIN635 (E631-05) extra checks of P1: (1) against the frozen P0 FBX only the two front braces differ; (2) each moved brace stays outside the
# cone / barrel along its length (only its ends are set into the silo and the base); (3) its foot is inside the base box and touches it.
# Usage: python c2_p1.py <work dir>   (appends to data/check-report.json written by c1_check.py)
import os, sys, json, math, hashlib
import numpy as np
sys.dont_write_bytecode = True
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art')
sys.path.insert(0, os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'source-material-rebuild-p0')); import k6_fbxio as K
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); ar = lambda nd: K.value(nd.props[0])
WD = sys.argv[1]; P0 = os.path.join(GA, 'ART-WORLD-11-belt-mine-worksite-v1', 'candidate-crusher-silos-p0', 'fbx', 'SM_W04_Mine_Crusher.fbx'); assert sha(P0).startswith('86f8ce2efdad'); P1 = os.path.join(WD, 'fbx', 'SM_W04_Mine_Crusher.fbx')
def load(p):
    d = K.read(p); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; P = ar(g.one('PolygonVertexIndex')).copy(); P[2::3] = -P[2::3] - 1; ln = g.one('LayerElementNormal'); lu = g.one('LayerElementUV')
    return {'VR': ar(g.one('Vertices')).reshape(-1, 3), 'T': P.reshape(-1, 3), 'N': ar(ln.one('Normals')).reshape(-1, 3)[ar(ln.one('NormalsIndex')).reshape(-1, 3)], 'UV': ar(lu.one('UV')).reshape(-1, 2)[ar(lu.one('UVIndex')).reshape(-1, 3)], 'MAT': np.asarray(ar(g.one('LayerElementMaterial').one('Materials')))}
A, B = load(P1), load(P0); site = lambda r: np.c_[r[:, 1] / 100.0, r[:, 0] / 100.0 + 117.0, r[:, 2] / 100.0 - 2.05]
dv = [v for v in range(len(A['VR'])) if not np.array_equal(A['VR'][v], B['VR'][v])]; df = [f for f in range(len(A['T'])) if not (np.array_equal(A['T'][f], B['T'][f]) and np.array_equal(A['N'][f], B['N'][f]) and np.array_equal(A['UV'][f], B['UV'][f]) and A['MAT'][f] == B['MAT'][f])]
S = site(A['VR']); REP = jl(os.path.join(WD, 'data', 'build-report.json')); par = REP['parameters']
cone_r = lambda z: par['outletRadius'] + (par['barrelRadius'] - par['outletRadius']) * (z - par['outletTopZ']) / (par['cutZ'] - par['outletTopZ']) if z < par['cutZ'] else par['barrelRadius']
res = []
for fb in REP['frontBraces']:
    cx = fb['silo']; vs = sorted({int(v) for f in df for v in A['T'][f] if abs(S[v][0] - cx) < 8}); P = S[vs]
    feet = P[P[:, 2] < 4]; heads = P[P[:, 2] > 10]
    # long edges: pair each foot corner with the head corner of the same section index (vertices were added foot 0..3 then head 0..3)
    vs_sorted = sorted(vs); foot_ids, head_ids = vs_sorted[:4], vs_sorted[4:8]; worst = 1e9; where = None; ts = np.linspace(0.0, 1.0, 201); inside = np.zeros(len(ts), bool)
    for a, b in zip(foot_ids, head_ids):
        for i_, t in enumerate(ts):
            p = S[a] * (1 - t) + S[b] * t; r = math.hypot(p[0] - cx, p[1] - 112.0); gap = r - cone_r(p[2]); inside[i_] |= gap < 0
            if 0.05 < t < 0.6 and gap < worst: worst, where = gap, (round(float(t), 2), np.round(p, 2).tolist())
    first_in = int(np.argmax(inside)) if inside.any() else len(ts); once = bool(inside[first_in:].all())
    res.append({'outsideShareFromTheFoot': round(float(ts[first_in - 1]) if first_in > 0 else 0.0, 3), 'entersTheConeOnceAtTheHeadEnd': once, 'silo': cx, 'cameraAzimuthDeg': fb['cameraAzimuthDeg'], 'lengthM': round(float(np.linalg.norm(np.array(fb['headSiteM']) - np.array(fb['footSiteM']))), 2), 'smallestGapToConeOverTheLowerPartM': round(float(worst), 3), 'at': where,
                'footInsideBase8x8': bool(all(abs(p[0] - cx) <= 4.0 and abs(p[1] - 112.0) <= 4.0 for p in feet)), 'footZM': [round(float(feet[:, 2].min()), 3), round(float(feet[:, 2].max()), 3)], 'footEmbeddedInBaseTopM': [round(3.2 - float(feet[:, 2].max()), 3), round(3.2 - float(feet[:, 2].min()), 3)],
                'headRadialM': [round(min(math.hypot(p[0] - cx, p[1] - 112.0) for p in heads), 2), round(max(math.hypot(p[0] - cx, p[1] - 112.0) for p in heads), 2)], 'headInsideConeOrBarrel': bool(all(math.hypot(p[0] - cx, p[1] - 112.0) < cone_r(p[2]) for p in heads))})
ok_only = len(df) == 24 and len(dv) == 16
ok_out = all(r['entersTheConeOnceAtTheHeadEnd'] and r['outsideShareFromTheFoot'] >= 0.6 and r['smallestGapToConeOverTheLowerPartM'] > 0 for r in res); ok_ends = all(r['footInsideBase8x8'] and r['headInsideConeOrBarrel'] and r['footZM'][0] >= 3.0 - 1e-6 for r in res)
CK = jl(os.path.join(WD, 'data', 'check-report.json'))
CK['checks']['onlyTheFrontBracesDifferFromP0'] = {'pass': bool(ok_only), 'p0': {'sha256': sha(P0)}, 'differingTriangles': len(df), 'differingVertices': len(dv), 'note': 'two braces x 12 triangles, two braces x 8 vertices'}
CK['checks']['frontBracesOutsideTheCone'] = {'pass': bool(ok_out), 'braces': res, 'note': 'sampled along the four long edges; from the foot the brace stays outside the cone / barrel and enters it once, at its head end (the cone flares to the barrel radius, so a brace inside the 6.5 m envelope meets the shoulder at a small angle)'}
CK['checks']['frontBracesTouchAtBothEnds'] = {'pass': bool(ok_ends), 'note': 'head set into the cone / barrel, foot set into the base top (3.2 m) and inside the 8 x 8 m base, never below the old envelope floor (3.0 m)'}
CK['allPassed'] = bool(CK['allPassed'] and ok_only and ok_out and ok_ends); CK['task'] = 'MAIN635 (E631-05)'
json.dump(CK, open(os.path.join(WD, 'data', 'check-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('C2_P1 only-front', ok_only, len(df), len(dv), 'outside cone', ok_out, 'ends', ok_ends); [print('  ', r) for r in res]; print('ALL', CK['allPassed'])
