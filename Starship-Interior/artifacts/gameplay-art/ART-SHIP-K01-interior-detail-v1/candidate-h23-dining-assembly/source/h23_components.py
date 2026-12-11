import json, sys
import numpy as np
from pathlib import Path
p = Path(sys.argv[1]); part = sys.argv[2]
z = np.load(p / "context/readback.npz")
v, t = z[part + "_v"].astype(float), z[part + "_t"]
_, inv = np.unique(np.round(v, 3), axis=0, return_inverse=True)
inv = inv.reshape(-1); tw = inv[t]; n = inv.max() + 1
parent = list(range(n))
def find(a):
    while parent[a] != a:
        parent[a] = parent[parent[a]]; a = parent[a]
    return a
for a, b, c in tw.tolist():
    ra, rb = find(a), find(b)
    if ra != rb: parent[rb] = ra
    ra, rc = find(a), find(c)
    if ra != rc: parent[rc] = ra
troot = np.array([find(a) for a in tw[:, 0].tolist()])
# runs
comps = {}
for i, r in enumerate(troot.tolist()):
    comps.setdefault(r, []).append(i)
rows = []
for r, idx in comps.items():
    idx = np.array(idx); vv = v[np.unique(t[idx])]
    rows.append((int(idx.min()), int(idx.max()), len(idx), vv.min(0), vv.max(0)))
rows.sort()
out = []
run = None
for a, b, k, lo, hi in rows:
    small = k == 48 and (hi - lo).max() < 0.8
    if small:
        if run is None: run = [a, b, 1, lo.copy(), hi.copy()]
        else:
            run[1] = b; run[2] += 1; run[3] = np.minimum(run[3], lo); run[4] = np.maximum(run[4], hi)
        continue
    if run:
        out.append(f"tri {run[0]:6d}-{run[1]:6d} GRAINS x{run[2]} lo {np.round(run[3],2).tolist()} hi {np.round(run[4],2).tolist()}"); run = None
    out.append(f"tri {a:6d}-{b:6d} n={k:6d} {'contig' if b-a+1==k else 'SPLIT'} lo {np.round(lo,2).tolist()} hi {np.round(hi,2).tolist()}")
if run: out.append(f"tri {run[0]:6d}-{run[1]:6d} GRAINS x{run[2]} lo {np.round(run[3],2).tolist()} hi {np.round(run[4],2).tolist()}")
print(part, len(t), "tris", len(rows), "components")
print("\n".join(out))