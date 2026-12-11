"""Author's measuring aid: section profiles of the berth parts. python -B h18_probe.py <package dir>"""
import json
from pathlib import Path
import sys

import numpy as np

package = Path(sys.argv[1])
back = np.load(package / "context/readback.npz")
base = np.load(package / "context/baseline.npz")
names = {r["object"]: r["key"] for r in json.loads((package / "context/baseline.json").read_text(encoding="utf8"))["objects"]}


def part(ident):
    return back[ident + "_v"].astype(float), back[ident + "_t"]


def h14(label):
    key = names["H14 | Sleep | " + label]
    return base[key + "_v"].astype(float), base[key + "_t"]


def section(mesh, axis, value):
    """Points where the plane axis=value cuts the triangle edges."""
    v, t = mesh
    out = []
    for a, b in ((0, 1), (1, 2), (2, 0)):
        p, q = v[t[:, a]], v[t[:, b]]
        d0, d1 = p[:, axis] - value, q[:, axis] - value
        hit = (d0 * d1 < 0)
        s = d0[hit] / (d0[hit] - d1[hit])
        out.append(p[hit] + s[:, None] * (q[hit] - p[hit]))
    return np.concatenate(out) if out else np.zeros((0, 3))


def outline(points, a, b, step, lo, hi):
    """For bins along coordinate a, the min and max of coordinate b."""
    rows = []
    for x in np.arange(lo, hi + 1e-6, step):
        sel = points[np.abs(points[:, a] - x) < step / 2]
        if len(sel):
            rows.append((round(float(x), 2), round(float(sel[:, b].min()), 2), round(float(sel[:, b].max()), 2)))
    return rows


for ident in ("part_00146", "part_00147", "part_01411", "part_00153", "part_00150", "part_00156"):
    v, t = part(ident)
    print(ident, "verts", len(v), "tris", len(t), v.min(0).round(2), v.max(0).round(2))
m = part("part_00147")
print("mattress section X=250: Y -> zmin zmax")
print(outline(section(m, 0, 250.0), 1, 2, 1.0, -297, -183))
print("mattress section Y=-240: X -> zmin zmax")
s = section(m, 1, -240.0)
print(outline(s, 0, 2, 1.0, 99, 112), outline(s, 0, 2, 1.0, 318, 331))
print("mattress plan at Z=70: X -> ymin ymax")
s = section(m, 2, 70.0)
print(outline(s, 0, 1, 1.0, 99, 112), outline(s, 0, 1, 1.0, 318, 331))
print("mattress plan at Z=79: X -> ymin ymax")
s = section(m, 2, 79.0)
print(outline(s, 0, 1, 1.0, 99, 112), outline(s, 0, 1, 1.0, 318, 331))
print("mattress top heights unique z", np.unique(m[0][:, 2].round(2))[-12:])
pad = part("part_00153")
print("pad section X=250: Z -> ymin ymax")
print(outline(section(pad, 0, 250.0), 2, 1, 2.0, 80, 146))
print("pad section X=170: Z -> ymin ymax")
print(outline(section(pad, 0, 170.0), 2, 1, 2.0, 80, 146))
print("pad plan Z=84: X -> ymin ymax")
print(outline(section(pad, 2, 84.0), 0, 1, 10.0, 140, 380))
basep = part("part_00146")
print("bed base section X=250 near top: Y -> zmin zmax")
print(outline(section(basep, 0, 250.0), 1, 2, 2.0, -309, -181))
print("bed base section Y=-240: X -> zmin zmax")
s = section(basep, 1, -240.0)
print(outline(s, 0, 2, 2.0, 89, 112), outline(s, 0, 2, 2.0, 318, 341))
print("p150 section X=250", outline(section(part("part_00150"), 0, 250.0), 1, 2, 1.0, -195, -180))
d = h14("duvet")
print("old duvet X=250: Y -> zmin zmax")
print(outline(section(d, 0, 250.0), 1, 2, 2.0, -295, -177))
print("old duvet Y=-240: X -> zmin zmax")
s = section(d, 1, -240.0)
print(outline(s, 0, 2, 2.0, 164, 180), outline(s, 0, 2, 2.0, 316, 332))
print("old duvet plan at Z=72 (hang): X -> ymin ymax")
print(outline(section(d, 2, 72.0), 0, 1, 8.0, 164, 332))
p = h14("pillow")
print("old pillow X=134: Y -> zmin zmax")
print(outline(section(p, 0, 134.0), 1, 2, 3.0, -283, -198))
print("old pillow Y=-240: X -> zmin zmax")
print(outline(section(p, 1, -240.0), 0, 2, 3.0, 106, 162))
g = h14("gather")
print("curtain plan Z=92: X -> ymin ymax")
print(outline(section(g, 2, 92.0), 0, 1, 3.0, 294, 343))
print("curtain lowest z per X")
print(outline(g[0][g[0][:, 2] < 95], 0, 2, 4.0, 294, 343))
for ident in ("part_00199",):
    v, t = part(ident)
    s = section((v, t), 2, 85.0)
    sel = s[(s[:, 0] > 320) & (s[:, 0] < 350) & (s[:, 1] < -160)]
    print("p199 plan Z=85 near foot: x range by y", outline(sel, 1, 0, 10.0, -310, -160))
    s = section((v, t), 0, 250.0)
    sel = s[(s[:, 2] > 60) & (s[:, 2] < 100)]
    print("p199 X=250 y by z", outline(sel, 2, 1, 5.0, 60, 100))
