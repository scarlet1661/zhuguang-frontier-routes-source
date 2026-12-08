# read-only probe of the frozen pieces: latch, keeper bars, cones, sockets, floor lock (bounds per piece, authored frame)
import sys, json
import numpy as np
sys.dont_write_bytecode = True
D = np.load(sys.argv[1], allow_pickle=False); n = D['n']; off = np.r_[0, np.cumsum(n)]; pts = D['pts']; part = D['part'].astype(str); piece = D['piece'].astype(str)
vp = np.repeat(np.arange(len(n)), n)
def show(mask, label):
    for pc in sorted(set(piece[mask])):
        m = mask & (piece == pc); P = pts[np.isin(vp, np.flatnonzero(m))]
        print(label, pc, 'faces', int(m.sum()), 'lo', np.round(P.min(0), 2).tolist(), 'hi', np.round(P.max(0), 2).tolist())
for p in ('SM_TL26_CartLatch', 'SM_TL26_CartFloorLock'): show(part == p, p)
ic = part == 'SM_TL26_Interior_Crew'
show(ic & np.array([s.startswith('mh_b_') for s in piece]), 'Interior')
cart = part == 'SM_TL26_ServiceCart'
show(cart & np.array([any(k in s for k in ('cone', 'latch', 'keeper', 'pin', 'plate', 'lock', 'tab')) for s in piece]), 'Cart')
print('cart pieces', sorted(set(piece[cart])))
if len(sys.argv) > 2:
    for pc in sys.argv[2:]:
        m = piece == pc
        for f in np.flatnonzero(m): print(pc, part[f], np.round(pts[off[f]:off[f + 1]], 3).tolist())
