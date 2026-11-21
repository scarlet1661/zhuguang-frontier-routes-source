# where the new form comes closest to the route: per block (add hulls and cut faces, BK groups), the minimum distance of its faces (vertices +
# area samples) to the passage box X -500..500 Y -45..45 Z -5..35 and the point where it occurs. Usage: python r20_routegap.py <out npz> <params json> <out json>
import sys, json
import numpy as np
R = np.load(sys.argv[1]); V, F, BK = R['V'], R['F'], R['BK']; BL = json.load(open(sys.argv[2]))['blocks']; C0, H = np.array([0, 0, 15.0]), np.array([500, 45, 20.0])
grp = np.where(BK >= 1000, BK // 1000, 0); rng = np.random.default_rng(1)
def bd(P): return np.linalg.norm(np.maximum(0, np.abs(P - C0) - H), axis=1)
out = {}
for g in sorted(set(grp[BK > 0].tolist())):
    m = (grp == g) & (BK > 0); T = V[F[m]]; w = rng.dirichlet([1, 1, 1], (len(T), 40)); P = np.concatenate([T.reshape(-1, 3), np.einsum('tsk,tkd->tsd', w, T).reshape(-1, 3)])
    d = bd(P); i = d.argmin(); name = BL[g - 1]['name'] if g > 0 else 'cut faces (all removals)'
    out[name] = dict(faces=int(m.sum()), minGapToPassageBoxM=round(float(d[i]), 2), at=P[i].round(1).tolist())
    print('%-28s faces %5d  min gap %7.2f m at %s' % (name, m.sum(), d[i], P[i].round(1).tolist()))
json.dump(out, open(sys.argv[3], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
