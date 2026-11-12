# ART-SHIP-C03 candidate-p7-exterior-material (Claude, MAIN465): step 3 - the three FBX, NOT re-exported.
# Each locked source file is parsed raw (k6_fbxio keeps every property as its original bytes); only the two arrays of the UV layer named
# "UVMap" (UV0: UV values and UVIndex) are replaced by the new atlas; the tree is written back. Then every node of the new file is compared with
# the source: same names, same order, same property bytes - except exactly those two arrays. Vertices, polygon order, edges, normals, UV1,
# material layer, slot names / order, model transform, connections and settings are therefore the frozen bytes.
# Usage: python p7_fbx.py <work dir>   -> <work>/fbx/*.fbx, <work>/fbx-report.json
import sys, os, json, hashlib
import numpy as np
SRCDIR = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, SRCDIR); import k6_fbxio as K
WORK = sys.argv[1]; SHIP = os.path.dirname(SRCDIR)
SRC = {'SM_C03_Hull': os.path.join(SHIP, 'candidate-p4-windshield', 'fbx', 'SM_C03_Hull.fbx'), 'SM_C03_CargoDoor_Fore': os.path.join(SHIP, 'staging-p0', 'fbx', 'SM_C03_CargoDoor_Fore.fbx'),
       'SM_C03_CargoDoor_Aft': os.path.join(SHIP, 'staging-p0', 'fbx', 'SM_C03_CargoDoor_Aft.fbx')}
os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True); REP = {}
for name, path in SRC.items():
    doc = K.read(path); assert K.write_bytes(doc) == doc['bytes'], 'unedited round trip must be byte-identical'
    new = {'version': doc['version'], 'top': [K.clone(n) for n in doc['top']], 'footId': doc['footId']}
    objs = [n for n in new['top'] if n.name == 'Objects'][0]; g = objs.one('Geometry')
    uvl = [k for k in g.kids if k.name == 'LayerElementUV' and K.value(k.one('Name').props[0]) == b'UVMap']; assert len(uvl) == 1
    L = uvl[0]; assert K.value(L.one('MappingInformationType').props[0]) == b'ByPolygonVertex' and K.value(L.one('ReferenceInformationType').props[0]) == b'IndexToDirect'
    uv = np.load(os.path.join(WORK, 'uv0_%s.npy' % name)); ncorner = len(K.value(g.one('PolygonVertexIndex').props[0])); assert uv.shape == (ncorner, 2)
    vals, inv = np.unique(uv, axis=0, return_inverse=True); inv = inv.reshape(-1)
    tu, ti = chr(L.one('UV').props[0][0]), chr(L.one('UVIndex').props[0][0])
    L.one('UV').props[0] = K.array(tu, vals.reshape(-1)); L.one('UVIndex').props[0] = K.array(ti, inv)
    out = K.write_bytes(new); dst = os.path.join(WORK, 'fbx', name + '.fbx'); open(dst, 'wb').write(out)
    # ---- compare every node of the written file with the source
    a = K.read(dst); diff = []; pa = dict(K.walk(doc['top'])); pb = dict(K.walk(a['top']))
    assert list(pa) == list(pb), 'node structure changed'
    for p in pa:
        if pa[p].props != pb[p].props: diff.append(p)
    want = sorted(p for p in pa if pa[p] is not None and p.startswith('Objects[0]/Geometry[0]/LayerElementUV[') and (p.endswith('/UV[0]') or p.endswith('/UVIndex[0]')) and K.value(dict(K.walk(doc['top']))[p.rsplit('/', 1)[0]].one('Name').props[0]) == b'UVMap')
    assert sorted(diff) == want and len(want) == 2, (name, diff, want)
    pu = [p for p in want if p.endswith('/UV[0]')][0]; pi = [p for p in want if p.endswith('/UVIndex[0]')][0]
    back = K.value(pb[pu].props[0]).reshape(-1, 2)[K.value(pb[pi].props[0])]; assert np.array_equal(back, uv), 'UV0 read back differs'
    REP[name] = {'source': os.path.relpath(path, SHIP).replace('\\', '/'), 'sourceSha256': hashlib.sha256(doc['bytes']).hexdigest(), 'sha256': hashlib.sha256(out).hexdigest(), 'bytes': len(out),
                 'changedProperties': want, 'unchangedNodes': len(pa) - 2, 'uv0Values': len(vals), 'corners': ncorner, 'uvArrayType': tu, 'uvIndexType': ti}
json.dump(REP, open(os.path.join(WORK, 'fbx-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
for k, v in REP.items(): print('P7_FBX', k, v['sha256'][:16], 'changed', v['changedProperties'], 'unchanged nodes', v['unchangedNodes'])
