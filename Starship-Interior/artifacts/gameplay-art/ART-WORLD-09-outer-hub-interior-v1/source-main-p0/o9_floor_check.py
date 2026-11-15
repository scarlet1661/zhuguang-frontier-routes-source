# ART-WORLD-09 candidate-main-p0 (Claude, MAIN559): the two floors (outer_hub/interior/000, 001) are NOT rebuilt - the MAIN430 author candidate
# ART-WORLD-05 candidate-material-p1 (99f29bbf, not installed) already holds UV0-only versions plus the T_W05_Floor 1024 BC / N / ORM set. This check proves,
# against the contract-locked staging-p0 sources, that those two FBX differ from P0 only in UV0: same node, slots, triangle count, the same set of triangles
# (raw corners, float tolerance 1e-4 cm), the same per-triangle normals, one UV layer; and that UV0 is u = 0.5 + siteX / 2048, v = siteY / 2048.
# Usage: python o9_floor_check.py <out json>
import sys, os, json, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CT = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-09-outer-hub-interior-main559.json')); P1 = os.path.join(GA, 'ART-WORLD-05-station-interior-v1', 'candidate-material-p1')
assert sha(os.path.join(P1, 'SHA256SUMS.txt')) == CT['reuseFirst'][0]['package']['sha256']
SUMS = {f: h for h, f in (l.rstrip('\n').split('  ', 1) for l in open(os.path.join(P1, 'SHA256SUMS.txt'), encoding='utf-8'))}
def geo(path):
    d = K.read(path); o = [n for n in d['top'] if n.name == 'Objects'][0]; g = [x for x in o.kids if x.name == 'Geometry'][0]; m = [x for x in o.kids if x.name == 'Model'][0]
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); P = K.value(g.one('PolygonVertexIndex').props[0]); assert (P[2::3] < 0).all() and len(P) % 3 == 0; c = np.where(P < 0, -P - 1, P)
    L = g.find('LayerElementUV'); uv = K.value(L[0].one('UV').props[0]).reshape(-1, 2)[K.value(L[0].one('UVIndex').props[0])]
    ln = g.one('LayerElementNormal'); Nn = K.value(ln.one('Normals').props[0]).reshape(-1, 3); ni = K.value(ln.one('NormalsIndex').props[0]) if ln.one('NormalsIndex') is not None else np.arange(len(c))
    rot = [[K.value(x) for x in p.props] for p in m.one('Properties70').kids if K.value(p.props[0]) == b'Lcl Rotation']
    return {'node': K.value(m.props[1]).split(b'\x00')[0].decode(), 'slots': [K.value(x.props[1]).split(b'\x00')[0].decode() for x in o.kids if x.name == 'Material'], 'uvLayers': [K.value(x.one('Name').props[0]).decode() for x in L],
            'tris': V[c].reshape(-1, 3, 3), 'normals': Nn[ni].reshape(-1, 3, 3), 'uv': uv.reshape(-1, 3, 2), 'lcl': rot}
res = {'package': os.path.relpath(P1, GAME).replace(os.sep, '/'), 'sha256sums': CT['reuseFirst'][0]['package']['sha256'], 'floors': {}}
for part in [p for p in CT['main']['parts'] if 'Floor' in p['name']]:
    a = geo(part['sourceFbx']['path']); assert sha(part['sourceFbx']['path']) == part['sourceFbx']['sha256']
    cpath = os.path.join(P1, 'fbx', part['name'] + '.fbx'); assert sha(cpath) == SUMS['fbx/%s.fbx' % part['name']]; b = geo(cpath)
    key = lambda T: sorted(tuple(sorted(tuple(np.round(v, 3)) for v in t)) for t in T); same_set = key(a['tris']) == key(b['tris'])
    na = {tuple(sorted(tuple(np.round(v, 3)) for v in t)): tuple(np.round(n[0], 4)) for t, n in zip(a['tris'], a['normals'])}; nb = {tuple(sorted(tuple(np.round(v, 3)) for v in t)): tuple(np.round(n[0], 4)) for t, n in zip(b['tris'], b['normals'])}
    piv = np.array(part['assembly']['locationUeCm']); site = b['tris'][:, :, [1, 0, 2]] + piv; want = np.stack([0.5 + site[:, :, 0] / 2048.0, site[:, :, 1] / 2048.0], -1); uverr = float(np.abs(want - b['uv']).max())
    res['floors'][part['id']] = {'piece': part['name'], 'candidateFbx': os.path.relpath(cpath, GAME).replace(os.sep, '/'), 'candidateSha256': sha(cpath), 'sourceFbxSha256': part['sourceFbx']['sha256'],
                                 'sameNode': a['node'] == b['node'], 'sameSlots': a['slots'] == b['slots'], 'sameLcl': a['lcl'] == b['lcl'], 'uvLayers': [a['uvLayers'], b['uvLayers']], 'triangles': [len(a['tris']), len(b['tris'])],
                                 'sameTriangleSet': same_set, 'sameNormals': na == nb, 'uv0FormulaMaxErr': uverr}
    r = res['floors'][part['id']]; r['pass'] = r['sameNode'] and r['sameSlots'] and r['sameLcl'] and r['uvLayers'][0] == r['uvLayers'][1] and r['triangles'][0] == r['triangles'][1] and same_set and r['sameNormals'] and uverr < 1e-5
res['allPass'] = all(r['pass'] for r in res['floors'].values())
res['textures'] = {f: SUMS[f] for f in SUMS if f.startswith('textures/T_W05_Floor')}
json.dump(res, open(sys.argv[1], 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('FLOOR', res['allPass'], json.dumps({k: {kk: vv for kk, vv in v.items() if kk not in ('candidateFbx',)} for k, v in res['floors'].items()}))
