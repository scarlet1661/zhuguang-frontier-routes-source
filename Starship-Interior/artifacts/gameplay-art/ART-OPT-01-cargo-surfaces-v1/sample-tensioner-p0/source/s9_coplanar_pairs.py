# list coplanar overlapping triangle pairs (any orientation) of the geometry npz by piece, with overlap area (mm^2): plane match within 1e-6 /
# 1e-3 cm like k8, polygon clipping in the plane. Usage: python s9_coplanar_pairs.py <geom npz>
import sys
import numpy as np
G = np.load(sys.argv[1]); V, F, PIECE = G['V'], G['F'], G['PIECE']; T = V[F]
n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]; d = np.einsum('ij,ij->i', n, T[:, 0])
def clip(poly, a, b):
    out = []
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]; cp = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]); cq = (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])
        if cp >= 0: out.append(p)
        if (cp >= 0) != (cq >= 0): t = cp / (cp - cq); out.append(p + t * (q - p))
    return out
def area(P): return 0.5 * abs(sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))) if len(P) > 2 else 0.0
res = {}
for i in range(len(T)):
    dots = n[i + 1:] @ n[i]; cand = np.flatnonzero((np.abs(np.abs(dots) - 1) < 1e-6) & (np.abs(d[i + 1:] * np.sign(dots) - d[i]) < 1e-3)) + i + 1
    if not len(cand): continue
    ax = int(np.argmax(np.abs(n[i]))); a2 = [k for k in range(3) if k != ax]
    A = [T[i][k][a2] for k in range(3)]
    if (A[1][0] - A[0][0]) * (A[2][1] - A[0][1]) - (A[1][1] - A[0][1]) * (A[2][0] - A[0][0]) < 0: A = A[::-1]
    for j in cand:
        B = [T[j][k][a2] for k in range(3)]
        if (B[1][0] - B[0][0]) * (B[2][1] - B[0][1]) - (B[1][1] - B[0][1]) * (B[2][0] - B[0][0]) < 0: B = B[::-1]
        P = list(A)
        for k in range(3):
            P = clip(P, B[k], B[(k + 1) % 3])
            if not P: break
        ar = area(P) * 100.0 * abs(n[i][ax]) ** -1 if P else 0.0
        if ar > 1e-3:
            key = tuple(sorted((str(PIECE[i]), str(PIECE[j])))); res[key] = res.get(key, 0) + ar
for k, v in sorted(res.items(), key=lambda kv: -kv[1]): print('%-60s %.3f mm2' % (' / '.join(k), v))
print('pairs with overlap', len(res), 'max %.3f' % (max(res.values()) if res else 0))
