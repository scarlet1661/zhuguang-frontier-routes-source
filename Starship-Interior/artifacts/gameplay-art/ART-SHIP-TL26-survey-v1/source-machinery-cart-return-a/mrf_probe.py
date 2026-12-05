# TL26 loaded-cart return A formal (Claude): probe: the pieces of the service cart group in bay coordinates (cart docked), for the castor reissue.
# Usage: python -B mrf_probe.py <candidate-machinery-handover-b dir>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
BASE = sys.argv[1]; j = os.path.join; D = np.load(j(BASE, 'data', 'pieces.npz')); L = json.load(open(j(BASE, 'data', 'layout.json'), encoding='utf-8'))
PP = np.array(L['formal']['parkTransform'], float); PI = np.linalg.inv(PP); n = D['n']; off = np.r_[0, np.cumsum(n)]; part = D['part'].astype(str); piece = D['piece'].astype(str); zone = D['zone'].astype(str); pts = D['pts'].astype(float)
for p in L['formalParts']['group']:
    print(p, int((part == p).sum()), 'faces', int((n[part == p] - 2).sum()), 'tris')
    for pc in sorted(set(piece[part == p])):
        ids = np.flatnonzero((part == p) & (piece == pc)); P = np.concatenate([pts[off[f]:off[f + 1]] for f in ids]) @ PI[:3, :3].T + PI[:3, 3]
        print('   %-22s f %3d t %3d %-12s x %8.2f %8.2f  y %8.2f %8.2f  z %6.2f %6.2f' % (pc, len(ids), int((n[ids] - 2).sum()), ','.join(sorted(set(zone[ids]))), P[:, 0].min(), P[:, 0].max(), P[:, 1].min(), P[:, 1].max(), P[:, 2].min(), P[:, 2].max()))
ids = np.flatnonzero((part == L['formalParts']['cart']) & np.char.find(piece, 'wheel') >= 0)
ids = np.flatnonzero((part == L['formalParts']['cart']) & (np.char.find(piece, 'wheel') >= 0)); C = np.array([(pts[off[f]:off[f + 1]] @ PI[:3, :3].T + PI[:3, 3]).mean(0) for f in ids])
print('wheel face centroids (bay), clustered:'); key = np.round(C[:, :2] / 8).astype(int);
for k in sorted(set(map(tuple, key))):
    m = (key == k).all(1); P = np.concatenate([pts[off[f]:off[f + 1]] @ PI[:3, :3].T + PI[:3, 3] for f in ids[m]]); print('  ', sorted(set(piece[ids[m]])), int(m.sum()), 'faces', P.min(0).round(2).tolist(), P.max(0).round(2).tolist())
print('keys', list(L.keys())); print('B keys', list(L['B'].keys())); print(json.dumps({k: L['B'][k] for k in L['B'] if k in ('wheels', 'castors', 'legs', 'base', 'frame')}, ensure_ascii=False)[:1500])
