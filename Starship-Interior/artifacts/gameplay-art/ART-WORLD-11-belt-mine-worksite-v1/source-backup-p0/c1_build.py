# ART-WORLD-11 candidate-cutface-p0 (Claude, MAIN563 backup): the benched cut belt_mine/004 SM_W04_Mine_CutFace - zero geometry, UV / private material only.
# Reuse first: the MAIN429 rock set T_W04_Rock BC / N / ORM (ART-WORLD-04 candidate-material-p1, by path / SHA, not copied). The frozen UV0 is the WORLD-04 piece-local
# box projection at 400 cm per UV unit (checked exact); the new UV0 is that projection scaled by 400 / 1600 (16 m per tile: finer than the 32 m used on the
# weathered rock bodies, so the cut reads fresher), so every UV direction and the stored tangents stay exact and ONLY the raw UV array changes.
# Usage: python c1_build.py <out dir>
import sys, os, json, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
OUT = sys.argv[1]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-11-belt-mine-worksite-main563.json'); CT = jl(CONP); OLD_CM, NEW_CM = 400.0, 1600.0; S = OLD_CM / NEW_CM
REP = {'schema': 'c1-build/1', 'contract': sha(CONP), 'tileCm': NEW_CM, 'oldCmPerUv': OLD_CM, 'pieces': {}}
for q in [q for q in CT['scope']['parts'] if q['group'] == 'backup']:
    name = q['activeAsset'].rsplit('/', 1)[1]; src = q['source']['path']; assert sha(src) == q['source']['sha256'], q['id']
    doc = K.read(src); assert K.write_bytes(doc) == doc['bytes']; g = [x for x in [t for t in doc['top'] if t.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); P = K.value(g.one('PolygonVertexIndex').props[0]); c = np.where(P < 0, -P - 1, P); L = g.one('LayerElementUV')
    UVt = K.value(L.one('UV').props[0]).reshape(-1, 2); uvc = UVt[K.value(L.one('UVIndex').props[0])]; W = V[c][:, [1, 0, 2]]; dev = 0.0
    for t in range(len(c) // 3):
        sol, *_ = np.linalg.lstsq(np.c_[W[3 * t:3 * t + 3], np.ones(3)], uvc[3 * t:3 * t + 3], rcond=None); dev = max(dev, float(np.abs(np.abs(sol[:3]).sum(0) - 1 / OLD_CM).max()))
    assert dev < 1e-8
    new = {'version': doc['version'], 'top': [K.clone(n) for n in doc['top']], 'footId': doc['footId']}; g2 = [x for x in [t for t in new['top'] if t.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
    L2 = g2.one('LayerElementUV'); L2.one('UV').props[0] = K.array(chr(L2.one('UV').props[0][0]), (UVt * S).reshape(-1))
    data = K.write_bytes(new); dst = os.path.join(OUT, 'fbx', name + '.fbx'); open(dst, 'wb').write(data)
    pa = dict(K.walk(doc['top'])); pb = dict(K.walk(K.read(dst)['top'])); assert list(pa) == list(pb)
    diff = sorted(x for x in pa if pa[x].props != pb[x].props); assert diff == ['Objects[0]/Geometry[0]/LayerElementUV[0]/UV[0]'], diff
    REP['pieces'][name] = {'instance': q['id'], 'fbx': 'fbx/%s.fbx' % name, 'sha256': hashlib.sha256(data).hexdigest(), 'source': q['source'], 'installed': q['installed'], 'activeAsset': q['activeAsset'], 'assembly': q['assembly'],
                           'slots': q['slots'], 'changedProperties': diff, 'unchangedNodes': len(pa) - 1, 'triangles': len(c) // 3, 'oldUvWasBoxProjection400MaxDev': dev, 'uvScale': S, 'uv0RangeNew': [(UVt * S).min(0).round(4).tolist(), (UVt * S).max(0).round(4).tolist()]}
    np.savez_compressed(os.path.join(OUT, 'candidate-render.npz'), tris=W.reshape(-1, 3, 3), uv=(uvc * S).reshape(-1, 3, 2), piece=np.array([name] * (len(c) // 3)))
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for k, v in REP['pieces'].items(): print(k, v['changedProperties'], v['uv0RangeNew'], v['sha256'][:12])
