# berth supports vs rock: for every vertex of the installed bearing faces and the 008/009 deck slabs (engineering OBJs, site metres, Z up),
# the vertical distance to the nearest rock surface below and above, in the base (721 stage) and the new rock; any change is a support change.
# Usage: python r17_bearings.py <base tris npz> <new tris npz> <out json>
import os, sys, json, hashlib
import numpy as np
D = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\DriftCut719\whole-motherrock\berth-bearings'
def obj(p):
    V = [list(map(float, l.split()[1:4])) for l in open(p, encoding='utf-8') if l.startswith('v ')]; return np.array(V)
def vhits(T, P):
    """signed z offsets (hit z - point z) of all rock crossings on the vertical line through each point"""
    a, b, c = T[:, 0], T[:, 1], T[:, 2]; d = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1]); ok = np.abs(d) > 1e-12; d = np.where(ok, d, 1)
    below = np.full(len(P), np.inf); above = np.full(len(P), np.inf)
    for i, p in enumerate(P):
        l1 = ((b[:, 1] - c[:, 1]) * (p[0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (p[1] - c[:, 1])) / d; l2 = ((c[:, 1] - a[:, 1]) * (p[0] - c[:, 0]) + (a[:, 0] - c[:, 0]) * (p[1] - c[:, 1])) / d
        l3 = 1 - l1 - l2; m = ok & (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
        if m.any():
            z = (l1 * a[:, 2] + l2 * b[:, 2] + l3 * c[:, 2])[m] - p[2]
            if (z <= 0).any(): below[i] = -z[z <= 0].max()
            if (z > 0).any(): above[i] = z[z > 0].min()
    return below, above
A = np.load(sys.argv[1])['T']; B = np.load(sys.argv[2])['T']; out = {}
for nm in ('berth-bearing-faces-site-metres.obj', 'work-deck-slabs-site-metres.obj'):
    P = np.unique(obj(os.path.join(D, nm)).round(4), axis=0); ba, aa = vhits(A, P); bb, ab = vhits(B, P)
    chg = (np.abs(np.where(np.isfinite(ba), ba, 1e9) - np.where(np.isfinite(bb), bb, 1e9)) > 1e-3) | (np.abs(np.where(np.isfinite(aa), aa, 1e9) - np.where(np.isfinite(ab), ab, 1e9)) > 1e-3)
    out[nm] = dict(sha256=hashlib.sha256(open(os.path.join(D, nm), 'rb').read()).hexdigest(), vertices=len(P), changed=int(chg.sum()),
                   rockBelowMaxGapBaseM=round(float(ba[np.isfinite(ba)].max()), 3) if np.isfinite(ba).any() else None,
                   rockBelowMaxGapNewM=round(float(bb[np.isfinite(bb)].max()), 3) if np.isfinite(bb).any() else None,
                   rockAboveMinNewM=round(float(ab[np.isfinite(ab)].min()), 3) if np.isfinite(ab).any() else None, changedAt=[dict(p=P[i].round(2).tolist(), belowBase=round(float(ba[i]), 2), belowNew=round(float(bb[i]), 2), aboveBase=round(float(aa[i]), 2), aboveNew=round(float(ab[i]), 2)) for i in np.flatnonzero(chg)[:10]])
    print(nm, out[nm])
json.dump(out, open(sys.argv[3], 'w'), indent=1)
