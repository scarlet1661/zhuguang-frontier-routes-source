# front-south corner (the shoulder-view "three dark lines"): base surface vertices in a box, their offsets along candidate facet normals,
# and which 721-stage faces (roof chunk / N1-N3) lie nearby. Usage: python r16_corner.py <out npz>
import sys
import numpy as np
R = np.load(sys.argv[1]); V, F, BK = R['V'], R['F'], R['BK']; T = V[F]; C = T.mean(1)
m = (C[:, 0] > 240) & (C[:, 1] < -150) & (C[:, 1] > -300) & (C[:, 2] > 40) & (C[:, 2] < 160)
print('tris in box', int(m.sum()), 'x range', C[m, 0].min().round(1), C[m, 0].max().round(1))
for yb in range(-300, -150, 25):
    for zb in range(40, 160, 20):
        s = m & (C[:, 1] >= yb) & (C[:, 1] < yb + 25) & (C[:, 2] >= zb) & (C[:, 2] < zb + 20)
        if s.any(): print('y %d..%d z %d..%d  x min %.0f max %.0f  n=%d' % (yb, yb + 25, zb, zb + 20, C[s, 0].min(), C[s, 0].max(), s.sum()))
for n in [(0.6, -0.7, 0.38), (0.7, -0.6, 0.38), (0.55, -0.75, 0.35)]:
    n = np.array(n) / np.linalg.norm(n); v = V[np.unique(F[m])] @ n; print('n', n.round(3), 'offset pct 5/25/50/95', np.percentile(v, [5, 25, 50, 95]).round(1))
