"""Bounds of the four factory centre roof panels."""
import bpy
import numpy as np

for name in ("Hull lining | Cockpit_n00141_roof_1", "Hull lining | Cockpit_n00141_roof_2",
             "Hull lining | Cockpit_n00141_roof_3", "Hull lining | Cockpit_n00143_roof_2",
             "Hull lining | Cockpit_n00143_roof_3"):
    o = bpy.data.objects.get(name)
    if not o:
        print("MISSING", name)
        continue
    pts = np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices])
    print("PANEL", name, "polys", len(o.data.polygons), "verts", len(pts),
          "bounds", np.round([pts.min(0), pts.max(0)], 1).tolist(),
          "matrix", [round(x, 2) for x in sum([list(r) for r in o.matrix_world], [])])
