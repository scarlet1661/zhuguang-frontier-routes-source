# tunnel roof thickness: for air points inside the tunnel (base 721: air, rock straight above), the rock thickness straight above along +z
# (sum of solid intervals) in base and in the new rock; reports breaches (rock above in base, none in new) and the thinnest roof.
# Usage: python r30_roof.py <base tris> <new tris>
import os, sys
sys.dont_write_bytecode = True
import numpy as np
def zhits(T, x, y):
    a, b, c = T[:, 0], T[:, 1], T[:, 2]; d = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1]); ok = np.abs(d) > 1e-9; d = np.where(ok, d, 1)
    l1 = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / d; l2 = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / d
    l3 = 1 - l1 - l2; m = ok & (l1 >= 0) & (l2 >= 0) & (l3 >= 0); return np.sort((l1 * a[:, 2] + l2 * b[:, 2] + l3 * c[:, 2])[m])
def roof(T, x, y, z0):
    h = zhits(T, x, y); h = h[h > z0]
    if len(h) == 0: return 0.0, None
    return float(sum(h[i + 1] - h[i] for i in range(0, len(h) - 1, 2))), float(h[0])
A = np.load(sys.argv[1])['T']; B = np.load(sys.argv[2])['T']; rows = []
for x in np.arange(-425, 371, 10.0) + 0.37:
    for y in np.arange(-60, 61, 15.0) + 0.53:
        z0 = 40.0; ha = zhits(A, x, y); below = (ha < z0).sum();
        if below % 2 == 1: continue                                            # z0 inside rock in base
        ta, ra = roof(A, x, y, z0); tb, rb = roof(B, x, y, z0)
        if ta > 0: rows.append((x, y, ra, ta, tb))
R = np.array(rows); thin = R[np.argsort(R[:, 4])][:12]
print('tunnel columns with a roof in base', len(R), 'breached in new', int((R[:, 4] == 0).sum()), 'roof thinner than 25 m in new', int((R[:, 4] < 25).sum()), 'in base', int((R[:, 3] < 25).sum()))
print('thinnest (x, y, roof underside z, rock above base m, new m):'); [print('  ', r.round(1).tolist()) for r in thin]
