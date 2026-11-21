# ART-SHIP-C03 candidate-p28-cooling-a-service (Claude): LOD1 for the private A cabinet = the installed P8 24-triangle box (same outer box, same
# two slots) with UV0 re-pointed into the PRIVATE atlas swatches (cabinet faces -> 'paint', panel faces -> 'panel'), so LOD0 and LOD1 can share the
# one private material. Raw edit of the P8 FBX: only the UVMap UV / UVIndex arrays change. Usage: python p28_lod.py <work dir>
import sys, os, json, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import k6_fbxio as K, p28_tex as T
SHIP = os.path.dirname(HERE); SRC = os.path.join(SHIP, 'candidate-p8-interior-material', 'fbx', 'SM_C03_Cooling_A.fbx'); WORK = sys.argv[1]
doc = K.read(SRC); assert K.write_bytes(doc) == doc['bytes']
top = {n.name: n for n in doc['top']}; objs = top['Objects']; g = objs.one('Geometry')
mats = {K.value(m.props[0]): K.value(m.props[1]).split(b'\x00')[0].decode() for m in objs.find('Material')}; mid = K.value(objs.find('Model')[0].props[0])
SLOTS = [mats[K.value(c.props[1])] for c in top['Connections'].find('C') if K.value(c.props[1]) in mats and K.value(c.props[2]) == mid]; assert SLOTS == ['mat_0028', 'mat_0003'], SLOTS
V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0]); C = np.where(PVI < 0, -PVI - 1, PVI); ends = np.flatnonzero(PVI < 0); starts = np.r_[0, ends[:-1] + 1]
MI = K.value(g.one('LayerElementMaterial').one('Materials').props[0])
uvs = []
for f, (s, e) in enumerate(zip(starts, ends)):
    P = (V[C[s:e + 1]] * [1, -1, 1])[::-1]                                          # UE, outward winding
    uv, _ = T.uv_of({'role': 'paint' if SLOTS[MI[f]] == 'mat_0028' else 'panel', 'P': P.tolist()}); uvs.append(uv[::-1])
U = np.concatenate(uvs); L = [k for k in g.kids if k.name == 'LayerElementUV' and K.value(k.one('Name').props[0]) == b'UVMap'][0]
new = {'version': doc['version'], 'top': [K.clone(n) for n in doc['top']], 'footId': doc['footId']}; g2 = [n for n in new['top'] if n.name == 'Objects'][0].one('Geometry')
L2 = [k for k in g2.kids if k.name == 'LayerElementUV' and K.value(k.one('Name').props[0]) == b'UVMap'][0]
L2.one('UV').props[0] = K.array('d', U.reshape(-1)); L2.one('UVIndex').props[0] = K.array('i', np.arange(len(U), dtype=np.int32))
out = K.write_bytes(new); os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True); dst = os.path.join(WORK, 'fbx', 'SM_C03_Cooling_A_LOD1.fbx'); open(dst, 'wb').write(out)
pa = dict(K.walk(doc['top'])); pb = dict(K.walk(K.read(dst)['top'])); diff = sorted(p for p in pa if pa[p].props != pb[p].props)
assert all(p.rsplit('/', 1)[1].split('[')[0] in ('UV', 'UVIndex') for p in diff), diff
rep = {'fbx': 'fbx/SM_C03_Cooling_A_LOD1.fbx', 'sha256': hashlib.sha256(out).hexdigest(), 'source': os.path.relpath(SRC, SHIP).replace('\\', '/'), 'sourceSha256': hashlib.sha256(doc['bytes']).hexdigest(),
       'triangles': int(sum(e - s - 1 for s, e in zip(starts, ends))), 'changedNodes': diff, 'slots': SLOTS}
json.dump(rep, open(os.path.join(WORK, 'lod1-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print('P28_LOD1', rep['sha256'][:12], rep['triangles'], diff)
