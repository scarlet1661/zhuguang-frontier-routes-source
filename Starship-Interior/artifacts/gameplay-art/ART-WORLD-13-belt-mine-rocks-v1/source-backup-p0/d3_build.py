# ART-WORLD-13 candidate-decks-p0 (Claude, MAIN568 backup): the two working decks belt_mine/008 SM_W04_Mine_DeckSouth and /009 SM_W04_Mine_DeckNorth - zero geometry.
# Reuse first: the released MAIN561/564 deck page T_W10_Deck BC / ORM (1024, one 24 m tile = 4 x 4 plates of 6 m, 20 cm joints with lips; installed at
# /Game/World428/Finish561/Textures/; source PNGs = ART-WORLD-10 candidate-decks-p0 by SHA, not copied). The decks' frozen UV0 is the WORLD-04 piece-local box
# projection at 400 cm per UV unit (checked: linear on the top faces); the new UV0 is that projection scaled by 400 / 2400 - exactly the scale the released 北辰
# decks use - so every UV direction and the stored tangents stay exact and ONLY the raw UV array changes. The 北辰 instance MI_W10_Deck is not touched: the mine
# decks get their own MI (d3_package.py). Usage: python d3_build.py <out dir>
import sys, os, json, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
OUT = sys.argv[1]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-13-belt-mine-rocks-main568.json'); CT = jl(CONP); OLD_CM, NEW_CM = 400.0, 2400.0; S = OLD_CM / NEW_CM
REP = {'schema': 'd3-build/1', 'contract': {'path': os.path.relpath(CONP, GAME).replace(os.sep, '/'), 'sha256': sha(CONP)}, 'tileCm': NEW_CM, 'oldCmPerUv': OLD_CM, 'pieces': {}}; RT, RU, RP = [], [], []
for q in [q for q in CT['scope']['instances'] if q['group'] == 'backup']:
    name = q['mesh']; M = CT['scope']['meshes'][name]; src = M['source']['path']; assert sha(src) == M['source']['sha256'], name
    doc = K.read(src); assert K.write_bytes(doc) == doc['bytes']; g = [x for x in [t for t in doc['top'] if t.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); P = K.value(g.one('PolygonVertexIndex').props[0]); c = np.where(P < 0, -P - 1, P); L = g.one('LayerElementUV')
    UVt = K.value(L.one('UV').props[0]).reshape(-1, 2); uvc = UVt[K.value(L.one('UVIndex').props[0])]; W = V[c][:, [1, 0, 2]]; nt = len(c) // 3; dev = 0.0
    for t in range(nt):
        sol, *_ = np.linalg.lstsq(np.c_[W[3 * t:3 * t + 3], np.ones(3)], uvc[3 * t:3 * t + 3], rcond=None); dev = max(dev, float(np.abs(np.abs(sol[:3]).sum(0) - 1 / OLD_CM).max()))
    assert dev < 1e-8, (name, dev)
    new = {'version': doc['version'], 'top': [K.clone(n) for n in doc['top']], 'footId': doc['footId']}; g2 = [x for x in [t for t in new['top'] if t.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
    L2 = g2.one('LayerElementUV'); L2.one('UV').props[0] = K.array(chr(L2.one('UV').props[0][0]), (UVt * S).reshape(-1))
    data = K.write_bytes(new); dst = os.path.join(OUT, 'fbx', name + '.fbx'); open(dst, 'wb').write(data)
    pa = dict(K.walk(doc['top'])); pb = dict(K.walk(K.read(dst)['top'])); assert list(pa) == list(pb)
    diff = sorted(x for x in pa if pa[x].props != pb[x].props); assert diff == ['Objects[0]/Geometry[0]/LayerElementUV[0]/UV[0]'], diff
    REP['pieces'][name] = {'instance': q['assembly']['id'], 'fbx': 'fbx/%s.fbx' % name, 'sha256': hashlib.sha256(data).hexdigest(), 'source': M['source'], 'installed': M['installed'], 'activeAsset': M['activeAsset'], 'assembly': q['assembly'],
                           'slots': M['slots'], 'normalMapping': M['normalMapping'], 'changedProperties': diff, 'unchangedNodes': len(pa) - 1, 'triangles': nt, 'oldUvWasBoxProjection400MaxDev': dev, 'uvScale': S,
                           'uv0RangeNew': [(UVt * S).min(0).round(4).tolist(), (UVt * S).max(0).round(4).tolist()]}
    RT.append(W.reshape(-1, 3, 3)); RU.append((uvc * S).reshape(-1, 3, 2)); RP += [name] * nt
np.savez_compressed(os.path.join(OUT, 'candidate-render.npz'), tris=np.concatenate(RT), uv=np.concatenate(RU), piece=np.array(RP))
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for k, v in REP['pieces'].items(): print(k, v['changedProperties'], v['uv0RangeNew'], v['sha256'][:12])
