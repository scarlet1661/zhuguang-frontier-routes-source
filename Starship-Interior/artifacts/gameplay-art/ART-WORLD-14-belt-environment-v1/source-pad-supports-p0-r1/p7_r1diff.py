# ART-WORLD-14 candidate-pad-supports-p0-r1 (Claude, MAIN577 stage 3 floor correction): proves the r1 change is confined to the cap's top bearing vertices.
# Compares the a1 build (the frozen p0 geometry, rebuilt from the same source: its FBX SHAs must equal the frozen p0 package) with the r1 build, triangle by triangle.
# Usage: python p7_r1diff.py <a1 build dir> <r1 build dir> <frozen p0 package dir> <out json>
import sys, os, json, hashlib
import numpy as np
A1, R1, P0, OUTJ = sys.argv[1:5]
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig'))
ra, rr = jl(os.path.join(A1, 'build-report.json')), jl(os.path.join(R1, 'build-report.json')); out = {'schema': 'p7-r1diff/1', 'meshes': {}}
for name in ra['meshes']:
    f = ra['meshes'][name]['fbx']; assert sha(os.path.join(A1, *f.split('/'))) == sha(os.path.join(P0, *f.split('/'))), ('a1 rebuild differs from the frozen p0 FBX', name)
na, nr = np.load(os.path.join(A1, 'candidate-render.npz')), np.load(os.path.join(R1, 'candidate-render.npz'))
assert na['tris'].shape == nr['tris'].shape and np.array_equal(na['inst'], nr['inst']) and np.array_equal(na['tag'], nr['tag'])
d = np.abs(na['tris'] - nr['tris']); moved = d.max(2) > 1e-9; dz = (nr['tris'] - na['tris'])[..., 2]
assert np.all(d[..., :2] < 1e-9), 'x / y unchanged'
Za = na['tris'][..., 2]; assert np.all(Za[moved] > -230.0), 'only vertices of the cap top ring (z > -230) move'
assert np.allclose(dz[moved], dz[moved][0], atol=1e-6), 'one uniform datum shift'
for iid in sorted(set(na['inst'].tolist())):
    s = na['inst'] == iid; out['meshes'][iid] = {'triangles': int(s.sum()), 'trianglesWithMovedCorner': int(moved[s].any(1).sum()), 'movedCorners': int(moved[s].sum()), 'tagsTouched': sorted(set(na['tag'][s][moved[s].any(1)].tolist()))}
out.update({'shiftCm': round(float(dz[moved][0]), 8), 'movedCornersOnlyAboveZcm': -230.0, 'xyUnchanged': True, 'plinthRockUndersideUnchanged': True, 'a1EqualsFrozenP0Fbx': True,
            'fbx': {n: {'a1': ra['meshes'][n]['sha256'], 'r1': rr['meshes'][n]['sha256']} for n in ra['meshes']}})
json.dump(out, open(OUTJ, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print('R1DIFF', out['shiftCm'], out['meshes'])
