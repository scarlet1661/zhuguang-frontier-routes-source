# ART-WORLD-07 candidate-wall-skins-p0 (Claude, MAIN533): one continuous material segment on the four meadow wall skins (station_wall.skin;
# Meadow533/wall-identity.json) wpart_01475 / 01480 / 01481 (batch_008) and wpart_01483 (batch_009). Only the 'UVMap' UV / UVIndex and the 'UVMap'
# tangent / binormal arrays of exactly these four nodes change, on copies of the ORIGINAL batch FBX (397fd05d / 1b6e6320); FreightCore and every other
# node stay as they are. UV0 = one unrolled wall coordinate: U = cumulative plan length along the run 01475 -> 01480 -> 01481 -> 01483 (the ~0.24 m
# gaps counted, so the 4 m seam rhythm continues across the four panels), V = height; 12 m per UV unit like the MAIN531 FreightCore, so the reused
# MAIN531 BC / ORM pair (T_W07_FreightCore_BC / _ORM, 85 px/m) applies unchanged - no new texture. One private MI: MI_W07_Meadow_WallSkins.
# Usage: python w07w_build.py <work> <attempt>
import sys, os, json, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
WORK, ATTEMPT = sys.argv[1], int(sys.argv[2]); GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
CON = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-07-wall-skins-main533.json'); CON_SHA = '60d62bac82e87fc01e395b2f2139eab3d7f6d492472dde518b1dbb37c867eb06'; assert sha(CON) == CON_SHA
CT = jl(CON)
for s in CT['inputs']: assert sha(os.path.join(GAME, *s['path'].split('/'))) == s['sha256'], s['path']
PARTS = {p['id']: p for p in CT['main']['parts']}; RUN = ['wpart_01475', 'wpart_01480', 'wpart_01481', 'wpart_01483']; TILE = 12.0
M531 = os.path.join(GA, 'ART-WORLD-07-meadow-identity-v1', 'candidate-current-surfaces-p0'); TEX = {k: os.path.join(M531, 'textures', 'T_W07_FreightCore_%s.png' % k) for k in ('BC', 'ORM')}
SUMS = {l.split('  ', 1)[1].strip(): l.split('  ', 1)[0] for l in open(os.path.join(M531, 'SHA256SUMS.txt'), encoding='utf-8')}
for k, p in TEX.items(): assert sha(p) == SUMS['textures/T_W07_FreightCore_%s.png' % k]
os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True)
nm = lambda n: K.value(n.props[1]).split(b'\x00')[0].decode('utf-8', 'replace')
def geom(doc, node):
    objs = [n for n in doc['top'] if n.name == 'Objects'][0]; con = [n for n in doc['top'] if n.name == 'Connections'][0]
    models = {K.value(m.props[0]): nm(m) for m in objs.kids if m.name == 'Model'}; geos = {K.value(g.props[0]): g for g in objs.kids if g.name == 'Geometry'}
    return [geos[K.value(c.props[1])] for c in con.kids if K.value(c.props[1]) in geos and K.value(c.props[2]) in models and models[K.value(c.props[2])] == node][0]
batches = {}
for pid in RUN: batches.setdefault(PARTS[pid]['fbx']['path'], []).append(pid)
docs = {}
for path in batches:
    p = os.path.join(GAME, *path.split('/')); d = K.read(p); assert K.write_bytes(d) == d['bytes']; docs[path] = (d, {'version': d['version'], 'top': [K.clone(n) for n in d['top']], 'footId': d['footId']})
# the run in plan: each panel's base edge (two distinct XY points), ordered along the run
seg = {}
for pid in RUN:
    g = geom(docs[PARTS[pid]['fbx']['path']][1], pid); V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); xy = np.unique(np.round(V[:, :2], 5), axis=0); assert len(xy) == 2, (pid, xy)
    seg[pid] = (g, V, xy)
start, s0, prev_end = {}, 0.0, None
for pid in RUN:
    a, b = seg[pid][2]
    if prev_end is not None and np.linalg.norm(b - prev_end) < np.linalg.norm(a - prev_end): a, b = b, a
    if prev_end is None:
        nxt = seg[RUN[1]][2]; a, b = (a, b) if min(np.linalg.norm(nxt - b, axis=1)) < min(np.linalg.norm(nxt - a, axis=1)) else (b, a)
    else: s0 += float(np.linalg.norm(a - prev_end))                                         # the gap to the previous panel counts
    start[pid] = (a, b, s0); s0 += float(np.linalg.norm(b - a)); prev_end = b
put = lambda node, t, arr: node.props.__setitem__(0, K.array(t, np.asarray(arr).reshape(-1)))
rep_parts = {}
for pid in RUN:
    g, V, _ = seg[pid]; a, b, s = start[pid]; d = (b - a) / np.linalg.norm(b - a); PVI = K.value(g.one('PolygonVertexIndex').props[0]); cor = np.where(PVI < 0, -PVI - 1, PVI)
    P = V[cor]; U = (s + (P[:, :2] - a) @ d) / TILE; Vv = P[:, 2] / TILE; uv = np.c_[U, Vv]
    NR = K.value(g.one('LayerElementNormal').one('Normals').props[0]).reshape(-1, 3); NI = K.value(g.one('LayerElementNormal').one('NormalsIndex').props[0]) if g.one('LayerElementNormal').one('ReferenceInformationType') and K.value(g.one('LayerElementNormal').one('ReferenceInformationType').props[0]) == b'IndexToDirect' else np.arange(len(cor))
    tan = np.zeros((len(cor), 3)); bi = np.zeros((len(cor), 3)); T3 = np.array([d[0], d[1], 0.0]); B3 = np.array([0, 0, 1.0])
    for k in range(len(cor)):
        n = NR[NI[k]] / np.linalg.norm(NR[NI[k]]); t = T3 - n * (n @ T3); t /= np.linalg.norm(t); bb = np.cross(n, t); bb = bb if bb @ B3 >= 0 else -bb; tan[k], bi[k] = t, bb
    L0 = [k for k in g.kids if k.name == 'LayerElementUV' and K.value(k.one('Name').props[0]) == b'UVMap'][0]; put(L0.one('UV'), 'd', uv); put(L0.one('UVIndex'), 'i', np.arange(len(cor), dtype=np.int32))
    put([k for k in g.kids if k.name == 'LayerElementTangent' and K.value(k.one('Name').props[0]) == b'UVMap'][0].one('Tangents'), 'd', tan)
    put([k for k in g.kids if k.name == 'LayerElementBinormal' and K.value(k.one('Name').props[0]) == b'UVMap'][0].one('Binormals'), 'd', bi)
    rep_parts[pid] = {'runStartM': round(s, 3), 'widthM': round(float(np.linalg.norm(b - a)), 3), 'uRange': np.round([U.min(), U.max()], 4).tolist(), 'vRange': np.round([Vv.min(), Vv.max()], 4).tolist(), 'uv': np.round(uv, 6).tolist()}
diffs = {}
for path, (old, new) in docs.items():
    out = K.write_bytes(new); dst = os.path.join(WORK, 'fbx', os.path.basename(path)); open(dst, 'wb').write(out)
    A, B = dict(K.walk(old['top'])), dict(K.walk(K.read(dst)['top'])); assert list(A) == list(B)
    ch = [p for p in A if A[p].props != B[p].props]; assert len(ch) == 4 * len(batches[path]) and all(any(x in p for x in ('LayerElementUV', 'LayerElementTangent', 'LayerElementBinormal')) for p in ch), ch
    diffs[os.path.basename(path)] = {'original': {'path': path, 'sha256': sha(os.path.join(GAME, *path.split('/')))}, 'candidate': {'file': 'fbx/' + os.path.basename(path), 'sha256': hashlib.sha256(out).hexdigest()},
                                     'nodes': batches[path], 'recordsCompared': len(A), 'changedRecords': ch, 'onlyUVMapLayersOfTheListedNodes': True}
json.dump(diffs, open(os.path.join(WORK, 'data', 'fbx-diff.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
mi = {'schema': 'w07w-materials/1', 'instance': {'name': 'MI_W07_Meadow_WallSkins', 'parent': '/Game/Wayfarer/Inspection471/C03Exterior/Materials/M_C03_Exterior', 'textures': {'BaseColor': {'reuse': 'candidate-current-surfaces-p0/textures/T_W07_FreightCore_BC.png', 'sha256': sha(TEX['BC']), 'sRGB': True},
       'ORM': {'reuse': 'candidate-current-surfaces-p0/textures/T_W07_FreightCore_ORM.png', 'sha256': sha(TEX['ORM']), 'sRGB': False}, 'Normal': '/Engine/EngineMaterials/FlatNormal'}, 'scalars': {'Tint': [1, 1, 1, 1], 'RoughnessScale': 1.0, 'MetallicScale': 1.0}},
      'binding': {pid: {'importNode': PARTS[pid]['fbxNode'], 'fromCandidateFbx': 'fbx/' + os.path.basename(PARTS[pid]['fbx']['path']), 'suggestedPrivateAsset': '/Game/Wayfarer/Meadow533/WallSkins/SM_W07_WallSkin_%s' % pid[-5:], 'slot0': 'MI_W07_Meadow_WallSkins',
                        'currentAsset': PARTS[pid]['nativeAsset'], 'currentAssetFileSha256': PARTS[pid]['nativeFile']['sha256']} for pid in RUN},
      'rollback': 'point the four meadow visual components back to their current assets (batch_00N_wpart_0148x / 01475) - nothing shared was overwritten', 'newTextures': 0, 'privateMI': 1}
json.dump(mi, open(os.path.join(WORK, 'data', 'materials.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
rep = {'attempt': ATTEMPT, 'contract': CON_SHA, 'run': RUN, 'tileM': TILE, 'runLengthM': round(s0, 3), 'parts': rep_parts, 'fbx': {k: v['candidate'] for k, v in diffs.items()}, 'newTriangles': 0, 'newTextures': 0}
json.dump(rep, open(os.path.join(WORK, 'data', 'build-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('W07W_BUILD', json.dumps({k: (v['runStartM'], v['widthM'], v['uRange']) for k, v in rep_parts.items()}), 'run', rep['runLengthM'], {k: len(v['changedRecords']) for k, v in diffs.items()})
