# Far composite: the ship hull is in the capture but not in the CPU scene, so pixels where the hull covers the rock keep the original frame.
# Hull mask = teal-tinted pixels (G-R > 12 and B-R > 12) of the ORIGINAL frame, closed (2 px) to include the hull's dark vent and edge pixels.
# Usage: python l12_shipmask.py <original> <composite> <out> <out json>
import sys, json
import numpy as np
from PIL import Image
O = np.asarray(Image.open(sys.argv[1]).convert('RGB')).astype(int); C = np.asarray(Image.open(sys.argv[2]).convert('RGB')).astype(int)
teal = ((O[..., 1] - O[..., 0]) > 12) & ((O[..., 2] - O[..., 0]) > 12)
def dil(m, k):
    for _ in range(k):
        n = m.copy(); n[1:] |= m[:-1]; n[:-1] |= m[1:]; n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]; m = n
    return m
def ero(m, k): return ~dil(~m, k)
ship = ero(dil(teal, 3), 3)
chg = (np.abs(C - O).sum(2) > 0); keep = chg & ship
F = np.where(ship[..., None], O, C).astype(np.uint8); Image.fromarray(F).save(sys.argv[3])
rem = (np.abs(F.astype(int) - O).sum(2) > 0); ys, xs = np.nonzero(rem)
rep = dict(shipMaskRule='original frame G-R>12 and B-R>12, closed 3 px', compositeChangedPx=int(chg.sum()), restoredUnderHullPx=int(keep.sum()), visibleChangedPx=int(rem.sum()),
           visibleBBox=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None)
json.dump(rep, open(sys.argv[4], 'w'), indent=1); print(rep)
