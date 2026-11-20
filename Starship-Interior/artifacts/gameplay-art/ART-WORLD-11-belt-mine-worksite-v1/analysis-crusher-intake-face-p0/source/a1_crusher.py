# MAIN703 (Claude): crusher 002 components (welded connected parts) with bounds, the faces of each by outward direction (N = towards the cut face
# +Y, S, E, W, up, down), visible pixels in the berth-wide frame and the first occluder of the hidden part; cut face 004 and gantry 000 extents.
# Usage: python a1_crusher.py <site.npz> <idmap.npz> <out json>
import sys, json
import numpy as np
NPZ, IDM, OUT = sys.argv[1:4]; S = np.load(NPZ); M = np.load(IDM); names = list(M['names']); PID, TID = M['pid'], M['tid']; vis, occ = M['crusherVis'], M['crusherOcc']
T = S['002'].astype(float); n = len(T)
V = T.reshape(-1, 3); key = {}; par = list(range(len(V)))
def f(a):
    while par[a] != a: par[a] = par[par[a]]; a = par[a]
    return a
for i, p in enumerate(np.round(V, 3)):
    k = tuple(p)
    if k in key: par[f(i)] = f(key[k])
    else: key[k] = i
for t in range(n):
    for a, b in ((3 * t, 3 * t + 1), (3 * t + 1, 3 * t + 2)): par[f(a)] = f(b)
comp = {}
for t in range(n): comp.setdefault(f(3 * t), []).append(t)
ci = names.index('002'); pix = np.bincount(TID[PID == ci], minlength=n)
def dirs(ts):
    c = T[ts].reshape(-1, 3).mean(0); out = {}
    for t in ts:
        nr = np.cross(T[t][1] - T[t][0], T[t][2] - T[t][0]); a = np.linalg.norm(nr); nr = nr / (a + 1e-12)
        if np.dot(nr, T[t].mean(0) - c) < 0: nr = -nr
        ax_ = int(np.argmax(np.abs(nr))); k = ['E', 'W', 'N', 'S', 'up', 'down'][ax_ * 2 + (0 if nr[ax_] > 0 else 1)]
        o = out.setdefault(k, {'tris': 0, 'areaM2': 0.0, 'visPx': 0, 'meanVisShare': 0.0, 'occluders': {}}); o['tris'] += 1; o['areaM2'] += a / 2; o['visPx'] += int(pix[t]); o['meanVisShare'] += float(vis[t])
        if occ[t]: o['occluders'][str(occ[t]).split(':')[0] if not str(occ[t]).startswith('002') else 'self'] = o['occluders'].get(str(occ[t]).split(':')[0] if not str(occ[t]).startswith('002') else 'self', 0) + 1
    for o in out.values(): o['meanVisShare'] = round(o['meanVisShare'] / o['tris'], 3); o['areaM2'] = round(o['areaM2'], 1)
    return out
rep = {'crusherTris': n, 'components': []}
for k, ts in sorted(comp.items(), key=lambda kv: min(kv[1])):
    P = T[ts].reshape(-1, 3); rep['components'].append({'tris': [int(min(ts)), int(max(ts))], 'n': len(ts), 'min': P.min(0).round(2).tolist(), 'max': P.max(0).round(2).tolist(), 'visPx': int(pix[ts].sum()), 'byDir': dirs(ts)})
for k in ('004', '000', '001'):
    P = S[k].reshape(-1, 3); rep[k] = {'min': P.min(0).round(2).tolist(), 'max': P.max(0).round(2).tolist()}
json.dump(rep, open(OUT, 'w'), indent=1)
for c in rep['components']:
    print(c['tris'], c['n'], c['min'], c['max'], 'visPx', c['visPx'], {k: (v['tris'], v['visPx'], v['meanVisShare'], v['occluders']) for k, v in c['byDir'].items()})
print('004', rep['004'], '000', rep['000'], '001', rep['001'])
