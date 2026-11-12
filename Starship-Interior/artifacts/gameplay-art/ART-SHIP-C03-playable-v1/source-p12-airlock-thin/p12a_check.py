# ART-SHIP-C03 candidate-p12-airlock-thin (Claude, copy of the frozen P12 p12_check.py): raw FBX check of the exported fixture + the binding table.
# Usage: python p12_check.py <work dir>   (appends to <work>/check-p12.json, writes <work>/bindings.json)
import sys, os, json, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import fbx_raw as FR
WORK = sys.argv[1]; FX = json.load(open(os.path.join(WORK, 'fixtures.json'), encoding='utf-8')); CK = json.load(open(os.path.join(WORK, 'check-p12a.json'), encoding='utf-8')); INS = json.load(open(os.path.join(WORK, 'instances.json'), encoding='utf-8'))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); FBX = {}
for name, d in FX['meshes'].items():
    p = os.path.join(WORK, 'fbx', name + '.fbx'); m = FR.model_mesh(p, name); V = np.array(m['vertices']); P = m['polygons']
    vol = sum(np.dot(V[f[0]], np.cross(V[f[i]], V[f[i + 1]])) / 6 for f in P for i in range(1, len(f) - 1)); tris = sum(len(f) - 2 for f in P)
    ue = np.sort(np.round(V * [1, -1, 1], 4), axis=0); src = np.sort(np.round(np.array(d['V']), 4), axis=0)
    lcl = m['lcl'].get('Lcl Rotation'); usf = m['global'].get('UnitScaleFactor')
    ok = tris == d['triangles'] and m['materials'] == ['mat_0004', 'C03_FixtureLens'] and sorted(m['uvs']) == ['UV1', 'UVMap'] and vol > 0 and np.allclose(ue, src, atol=1e-3) and abs(usf[0] - 1) < 1e-9
    FBX[name] = {'sha256': sha(p), 'bytes': os.path.getsize(p), 'triangles': tris, 'slots': m['materials'], 'uv': sorted(m['uvs']), 'signedVolumeRawCm3': round(vol, 2), 'lclRotation': [round(x, 3) for x in lcl] if lcl else None, 'unitScaleFactor': usf[0], 'verticesMatchSource': bool(np.allclose(ue, src, atol=1e-3))}
    CK['checks'].append({'check': 'raw FBX %s: %d triangles, slots [mat_0004, C03_FixtureLens], two UV channels, outward in the raw frame, unit scale 1, vertices = source in UE' % (name, d['triangles']), 'passed': bool(ok), 'detail': FBX[name]})
CK['passed'] = sum(c['passed'] for c in CK['checks']); CK['total'] = len(CK['checks']); json.dump(CK, open(os.path.join(WORK, 'check-p12a.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
BIND = {'schema': 'c03-cabin-fixture-bindings/1', 'meshes': {n: {'fbx': 'fbx/%s.fbx' % n, 'sha256': FBX[n]['sha256'], 'triangles': FBX[n]['triangles'], 'slots': [
            {'index': 0, 'slot': 'mat_0004', 'role': 'housing', 'default': '/Game/Wayfarer/Materials/Instances/MI_mat_0004 (installed grey-white, shared, unchanged)', 'alternative': '/Game/Wayfarer/Materials/Instances/MI_mat_0000 (installed dark grey) - suggested for the two helm fixtures, set as a per-component override'},
            {'index': 1, 'slot': 'C03_FixtureLens', 'role': 'light-emitting face', 'default': None, 'note': 'engineering-owned: an emissive instance driven with the paired light; no texture shipped; the lens must not be bound to a shared instance'}]} for n in FBX},
        'component': {'collision': 'none (NoCollision)', 'castShadow': False, 'reason': 'each housing sits a few cm from its own light (source radius 12 cm in the installed profile)', 'lod': 'none', 'mobility': 'attached to the C-03 vessel actor like the other cabin parts'},
        'perInstance': {i['id']: {'mesh': i['mesh'], 'housing': 'MI_mat_0000 (dark)' if i['zone'] == 'helm' else 'MI_mat_0004'} for i in INS['instances']}}
json.dump(BIND, open(os.path.join(WORK, 'bindings.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for c in CK['checks'][-2:]: print('PASS' if c['passed'] else 'FAIL', c['check'], json.dumps(c['detail'])[:250])
print('P12A_CHECK %d/%d' % (CK['passed'], CK['total']))
