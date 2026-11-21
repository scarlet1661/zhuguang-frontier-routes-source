# cavity guard: grid points (10 m) that are AIR in the base rock inside the tunnel region (x -440..380, y -200..200, z -12..170) must stay air in
# the new rock (ray parity along +x, two directions agree), and the station objects' vertices that were in air must stay in air.
# Usage: python r9_cavity_check.py <base tris npz> <new tris npz>
import os, sys
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import r1_cams as R
def crossings(T, O, D):
    v0, e1, e2 = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; pv = np.cross(D, e2); det = (e1 * pv).sum(1); inv = 1 / np.where(np.abs(det) < 1e-12, np.nan, det); cnt = np.zeros(len(O), int)
    for s in range(0, len(O), 64):
        tv = O[s:s + 64, None] - v0[None]; u = (tv * pv[None]).sum(-1) * inv[None]; qv = np.cross(tv, e1[None]); v = (qv @ D) * inv[None]; t = (qv * e2[None]).sum(-1) * inv[None]
        cnt[s:s + 64] = np.nan_to_num((u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0), nan=0).astype(bool).sum(1)
    return cnt
def solid(T, P):
    a = crossings(T, P + [0.013, 0.017, 0.011], np.array([1.0, 0.0011, 0.0007])) % 2; b = crossings(T, P + [-0.019, 0.007, -0.013], np.array([-1.0, 0.0009, 0.0013])) % 2
    return (a == 1) & (b == 1), a != b
A = np.load(sys.argv[1])['T']; Bn = np.load(sys.argv[2])['T']
X, Y, Z = np.meshgrid(np.arange(-435, 381, 10.0), np.arange(-200, 201, 10.0), np.arange(-12, 171, 10.0), indexing='ij'); P = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1)
sa, amb = solid(A, P); air = P[~sa & ~amb]; sb, ambb = solid(Bn, air)
bad = air[sb]; print('tunnel-region air points', len(air), 'now solid', len(bad), (bad[:10].round(1).tolist() if len(bad) else ''))
S = R.scene(); objv = np.concatenate([S[k].reshape(-1, 3) for k in S if k != 'foundation574/rock00'])
objv = objv[(np.abs(objv) < 600).all(1)]; so, ambo = solid(A, objv); fr = objv[~so & ~ambo]; sn, _ = solid(Bn, fr)
print('station / scene vertices in air', len(fr), 'now inside new rock', int(sn.sum()), (fr[sn][:10].round(1).tolist() if sn.any() else ''))
