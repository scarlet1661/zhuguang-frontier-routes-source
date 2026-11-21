# which rock triangles fill a screen window at a camera: centroid stats, and the down-facing (slit underside) ones.
# Usage: python r12_probe.py <tris npz> <cam> x0 y0 x1 y1
import os, sys
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import r1_cams as R
S = R.scene(); names = list(S); KR = names.index('foundation574/rock00'); T = np.load(sys.argv[1])['T']; S['foundation574/rock00'] = T
cam = R.cameras()[sys.argv[2]]; x0, y0, x1, y1 = map(int, sys.argv[3:7]); depth, oid, tri = R.raster(cam, [S[k] for k in names])
w = np.zeros(oid.shape, bool); w[y0:y1, x0:x1] = True; m = w & (oid == KR); ids, cnt = np.unique(tri[m], return_counts=True)
C = T[ids].mean(1); n = np.cross(T[ids, 1] - T[ids, 0], T[ids, 2] - T[ids, 0]); n /= np.linalg.norm(n, axis=1)[:, None]; n *= np.sign(((cam['eye'] - C) * n).sum(1))[:, None]
if len(sys.argv) > 7:
    BK = np.load(sys.argv[7])['BK'][ids]; g = np.where(BK >= 1000, BK // 1000, np.where(BK > 0, 99, 0))
    for v in np.unique(g): print(' group', int(v), 'px', int(cnt[g == v].sum()), 'centroid min', C[g == v].min(0).round(0).tolist(), 'max', C[g == v].max(0).round(0).tolist())
print('pixels', int(m.sum()), 'tris', len(ids)); print('centroid pct 5/50/95', np.percentile(C, [5, 50, 95], axis=0).round(0).tolist())
dn = n[:, 2] < -0.35; print('down-facing tris', int(dn.sum()), 'px', int(cnt[dn].sum()))
for q in np.argsort(-cnt * dn)[:25]:
    if dn[q]: print(' tri', ids[q], 'px', cnt[q], 'c', C[q].round(1).tolist(), 'n', n[q].round(2).tolist())
up = (n[:, 2] > 0.35); print('up-facing tris', int(up.sum()), 'px', int(cnt[up].sum()))
for q in np.argsort(-cnt * up)[:12]:
    if up[q]: print(' tri', ids[q], 'px', cnt[q], 'c', C[q].round(1).tolist(), 'n', n[q].round(2).tolist())
