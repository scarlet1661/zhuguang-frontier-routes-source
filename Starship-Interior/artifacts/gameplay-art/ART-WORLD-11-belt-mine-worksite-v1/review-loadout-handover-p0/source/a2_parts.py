# MAIN662: split the installed 000 / 001 visual meshes into connected pieces (shared vertex positions, 1 mm), with site bounds, slot and triangle count,
# to find the conveyor head end, any discharge spout / hood, and the gantry's own receiving / delivering hardware.  Usage: python a2_parts.py <survey dir>
import os, sys, json
import numpy as np
SV = sys.argv[1]; Z = np.load(os.path.join(SV, 'installed_parts.npz'))
def comps(T):
    V = np.round(T.reshape(-1, 3), 3); key = {tuple(v): i for i, v in enumerate(np.unique(V, axis=0))}; vid = np.array([key[tuple(v)] for v in V]).reshape(-1, 3)
    par = list(range(len(key)))
    def f(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for a, b, c in vid: ra, rb, rc = f(a), f(b), f(c); par[rb] = ra; par[f(rc)] = ra
    root = np.array([f(v[0]) for v in vid]); out = {}
    for r in np.unique(root): out[int(r)] = np.where(root == r)[0]
    return out
RES = {}
for row in ('001', '000'):
    T, M = Z[row + '_T'], Z[row + '_M']; C = comps(T); rows = []
    for r, idx in C.items():
        v = T[idx].reshape(-1, 3); rows.append({'tris': int(len(idx)), 'slot': sorted(set(M[idx].tolist())), 'min': v.min(0).round(2).tolist(), 'max': v.max(0).round(2).tolist()})
    rows.sort(key=lambda r: (r['min'][1], r['min'][2])); RES[row] = rows
    print(row, len(rows))
    for r in rows: print('  ', r)
json.dump(RES, open(os.path.join(SV, 'pieces.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
