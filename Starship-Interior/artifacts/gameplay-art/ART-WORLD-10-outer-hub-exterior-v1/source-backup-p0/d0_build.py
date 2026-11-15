# ART-WORLD-10 candidate-decks-p0 (Claude, MAIN561 backup): the two apron decks outer_hub/007 SM_W04_Hub_DeckSouth and /008 SM_W04_Hub_DeckNorth - zero geometry.
# Shared atlas instead of a new set: the INSTALLED MAIN556 haven floor page (/Game/Wayfarer/Hangar556/Textures/T_W08_HavenFloor_BC / _ORM, 1024, 900 cm tile of
# 3 x 3 slabs; source PNGs = ART-WORLD-08 candidate-floor-p0 by SHA). The decks' frozen UV0 is the WORLD-04 piece-local box projection at 400 cm per UV unit;
# the new UV0 is that same projection scaled by 400 / 1800 (one tile = 18 m, slabs 6 m), so every UV direction - and the stored tangent / binormal - stays exact
# and ONLY the raw UV array changes (UVIndex, geometry, normals, tangents, slots, node all byte-identical).
# ATTEMPT 1 (shared haven atlas, 18 m tile) showed no normal-distance gain (overview max change 16 / 255, berth view almost none: its 2-4 cm seams vanish at
# 50-250 m). ATTEMPT 2 = the same UV method at 2400 cm per tile with the dedicated deck page of d0_tex.py. Usage: python d0_build.py <out dir> [tile cm]
import sys, os, json, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
OUT = sys.argv[1]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True); NEW_TILE = float(sys.argv[2]) if len(sys.argv) > 2 else 1800.0      # attempt 2: 2400 (own deck page)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-10-outer-hub-exterior-main561.json'); CT = jl(CONP)
REV = {e['id']: e for e in jl(CT['reuse'][1]['path'])['sites']['outer_hub']}; assert sha(CT['reuse'][1]['path']) == CT['reuse'][1]['sha256']
OLD_CM, NEW_CM = 400.0, NEW_TILE; S = OLD_CM / NEW_CM
REP = {'schema': 'd0-build/1', 'contract': sha(CONP), 'tileCm': NEW_CM, 'oldCmPerUv': OLD_CM, 'pieces': {}}; RT, RU, RP = [], [], []
for iid in CT['scope']['backup']:
    e = REV[iid]; name = e['activeAsset'].rsplit('/', 1)[1]; src = e['source']['path']; assert sha(src) == e['source']['sha256'], iid
    doc = K.read(src); assert K.write_bytes(doc) == doc['bytes']; g = [x for x in [t for t in doc['top'] if t.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); P = K.value(g.one('PolygonVertexIndex').props[0]); c = np.where(P < 0, -P - 1, P); L = g.one('LayerElementUV')
    UVt = K.value(L.one('UV').props[0]).reshape(-1, 2); uvi = K.value(L.one('UVIndex').props[0]); W = V[c][:, [1, 0, 2]]; uvc = UVt[uvi]
    top = [t for t in range(len(c) // 3) if np.allclose(W[3 * t:3 * t + 3, 2], W[:, 2].max())]; assert len(top) == 2
    lin = max(float(np.abs(uvc[3 * t:3 * t + 3] - np.c_[W[3 * t:3 * t + 3, 1], W[3 * t:3 * t + 3, 0]] / OLD_CM).max()) for t in top)      # top: u = local y / 400, v = local x / 400
    new = {'version': doc['version'], 'top': [K.clone(n) for n in doc['top']], 'footId': doc['footId']}; g2 = [x for x in [t for t in new['top'] if t.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
    L2 = g2.one('LayerElementUV'); L2.one('UV').props[0] = K.array(chr(L2.one('UV').props[0][0]), (UVt * S).reshape(-1))
    data = K.write_bytes(new); dst = os.path.join(OUT, 'fbx', name + '.fbx'); open(dst, 'wb').write(data)
    pa = dict(K.walk(doc['top'])); pb = dict(K.walk(K.read(dst)['top'])); assert list(pa) == list(pb)
    diff = sorted(q for q in pa if pa[q].props != pb[q].props); assert diff == ['Objects[0]/Geometry[0]/LayerElementUV[0]/UV[0]'], diff
    REP['pieces'][name] = {'instance': iid, 'fbx': 'fbx/%s.fbx' % name, 'sha256': hashlib.sha256(data).hexdigest(), 'source': e['source'], 'native': e['native'], 'activeAsset': e['activeAsset'], 'changedProperties': diff,
                           'unchangedNodes': len(pa) - 1, 'triangles': len(c) // 3, 'topUvWasLinear400MaxErr': round(lin, 9), 'uvScale': S, 'uv0RangeNew': [(UVt * S).min(0).round(4).tolist(), (UVt * S).max(0).round(4).tolist()]}
    assert lin < 1e-6
    RT.append(W.reshape(-1, 3, 3)); RU.append((uvc * S).reshape(-1, 3, 2)); RP += [name] * (len(c) // 3)
np.savez_compressed(os.path.join(OUT, 'candidate-render.npz'), tris=np.concatenate(RT), uv=np.concatenate(RU), piece=np.array(RP))
json.dump(REP, open(os.path.join(OUT, 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for k, v in REP['pieces'].items(): print(k, v['changedProperties'], 'linErr', v['topUvWasLinear400MaxErr'], v['uv0RangeNew'], v['sha256'][:12])
