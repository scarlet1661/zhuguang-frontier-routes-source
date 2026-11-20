# ART-WORLD-13 greybox-c00-cluster-p0 (Claude): coplanar overlap check on the written FBX (raw float64 cm). Triangles whose planes coincide
# (normals parallel within 1e-6, offsets within 1e-3 cm) are clipped against each other in the plane; any overlap above 1 mm^2 fails.
# Usage: python k8_coplanar.py <build dir>
import sys, os, json, glob
sys.dont_write_bytecode = True
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import k8_attr as KA
def clip(poly, a, b):
    out = []
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]; sp = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]); sq = (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])
        if sp >= 0: out.append(p)
        if (sp >= 0) != (sq >= 0): t = sp / (sp - sq); out.append(p + t * (q - p))
    return out
def area(poly): return 0.5 * abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))) if len(poly) > 2 else 0.0
rep = {}
for f in sorted(glob.glob(os.path.join(sys.argv[1], 'fbx', '*.fbx'))):
    m = KA.unpack(f); T = m['tris']; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None]; off = (n * T[:, 0]).sum(1)
    worst = 0.0; pairs = 0
    for i in range(len(T)):
        same = np.where((np.abs(np.abs(n @ n[i]) - 1) < 1e-6) & (np.abs(np.sign(n @ n[i]) * off - off[i]) < 1e-3))[0]
        for j in same[same > i]:
            u = T[i][1] - T[i][0]; u /= np.linalg.norm(u); w = np.cross(n[i], u)
            P = [np.array([(p - T[i][0]) @ u, (p - T[i][0]) @ w]) for p in T[i]]; Q = [np.array([(p - T[i][0]) @ u, (p - T[i][0]) @ w]) for p in T[j]]
            if (P[1][0] - P[0][0]) * (P[2][1] - P[0][1]) - (P[1][1] - P[0][1]) * (P[2][0] - P[0][0]) < 0: P = P[::-1]
            poly = Q[:]
            for k in range(3):
                poly = clip(poly, P[k], P[(k + 1) % 3])
                if not poly: break
            a = area(poly) * 100.0   # cm2 -> mm2
            pairs += 1; worst = max(worst, a)
    rep[os.path.basename(f)] = dict(coplanarPairs=int(pairs), maxOverlapMm2=round(float(worst), 4), passed=bool(worst <= 1.0))
    print(os.path.basename(f), rep[os.path.basename(f)])
json.dump(rep, open(os.path.join(sys.argv[1], 'coplanar-check.json'), 'w'), indent=1)
