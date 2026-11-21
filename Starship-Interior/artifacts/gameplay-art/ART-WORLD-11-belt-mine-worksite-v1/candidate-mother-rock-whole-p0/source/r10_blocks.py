# per-block extents of new faces (BK) in a build output. Usage: python r10_blocks.py <out npz> <params json>
import sys, json
import numpy as np
R = np.load(sys.argv[1]); print(list(R.keys())); V, F, BK = R['V'], R['F'], R['BK']; B = json.load(open(sys.argv[2]))['blocks']
for k in np.unique(BK):
    m = BK == k; P = V[F[m]].reshape(-1, 3)
    print(k, B[k - 1]['name'] if 0 < k <= len(B) else 'base', int(m.sum()), P.min(0).round(0), P.max(0).round(0))
