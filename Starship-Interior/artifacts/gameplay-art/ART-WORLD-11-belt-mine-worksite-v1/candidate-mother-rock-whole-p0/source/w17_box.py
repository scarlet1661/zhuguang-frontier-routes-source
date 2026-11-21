# exact triangle / AABB overlap (separating axis) of a mesh against the through-passage protection box (site m, MAIN721 brief)
# Usage: python w17_box.py <npz with V,F | T> [x0 x1 y0 y1 z0 z1]
import sys
import numpy as np
Z = np.load(sys.argv[1]); T = Z['T'] if 'T' in Z.files else Z['V'][Z['F']]
b = [float(v) for v in sys.argv[2:8]] if len(sys.argv) > 7 else [-500, 500, -45, 45, -5, 35]
c = np.array([(b[0] + b[1]) / 2, (b[2] + b[3]) / 2, (b[4] + b[5]) / 2]); h = np.array([(b[1] - b[0]) / 2, (b[3] - b[2]) / 2, (b[5] - b[4]) / 2])
v = T - c; e = [v[:, 1] - v[:, 0], v[:, 2] - v[:, 1], v[:, 0] - v[:, 2]]; sep = np.zeros(len(T), bool)
for i in range(3):                                            # box face normals
    sep |= (v[:, :, i].min(1) > h[i]) | (v[:, :, i].max(1) < -h[i])
n = np.cross(e[0], e[1]); r = np.abs(n) @ h; d = (n * v[:, 0]).sum(1); sep |= np.abs(d) > r   # triangle normal
I = np.eye(3)
for ed in e:
    for a in I:
        ax = np.cross(ed, a); p = (v * ax[:, None]).sum(2); r = np.abs(ax) @ h; sep |= (p.min(1) > r) | (p.max(1) < -r)
print('triangles', len(T), 'overlapping the box', int((~sep).sum()), 'box', b)
