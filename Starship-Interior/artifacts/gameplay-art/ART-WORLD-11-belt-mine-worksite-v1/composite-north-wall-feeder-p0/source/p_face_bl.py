# MAIN711 probe (Claude): distance from a line 12 m in front of the station, going along the face (t) both ways, back to the first installed
# surface (along -n) at several heights; and the floor z there. Usage: blender -b -P p_face_bl.py -- <scene npz> <compose.json>
import sys, json
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; S = np.load(A[0]); R = json.load(open(A[1], encoding='utf-8'))['station']
names = list(S.keys()); T = np.concatenate([S[k].astype(float) for k in names]); pid = np.concatenate([[k] * len(S[k]) for k in names])
B = BVHTree.FromPolygons([tuple(p) for p in T.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T))], epsilon=0.0)
O, n, t = np.array(R['O']), np.array(R['n_h']), np.array(R['t_h'])
for b in range(-20, 41, 3):
    row = []
    for h in (0.3, 2.0, 4.0, 7.0, 10.0):
        p = O + n * 14 + t * b + np.array([0, 0, h]); hit = B.ray_cast(Vector(p), Vector(-n), 30.0)
        row.append('%4.1f:%s' % (14 - hit[3], str(pid[hit[2]])[-6:]) if hit[0] is not None else ' --')
    fl = B.ray_cast(Vector(O + n * 3 + t * b + np.array([0, 0, 3.0])), Vector((0, 0, -1)), 20)
    print('b %+3d' % b, ' '.join(row), ' floor@a3 %.2f' % (fl[0][2] if fl[0] is not None else float('nan')), (O + t * b)[:2].round(1).tolist())
