"""Locate the R24 bulkhead liner faces and the cushion front edge on the R25 scene."""
import bpy
import numpy as np
from mathutils import Vector

for name in bpy.data.objects.keys():
    if "bulkhead liner" in name:
        o = bpy.data.objects[name]
        pts = np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices])
        print("LINER", name, "verts", len(pts), "bounds", np.round([pts.min(0), pts.max(0)], 2).tolist())
        print("   matrix", [round(x, 3) for x in sum([list(r) for r in o.matrix_world], [])][:16])

cushion = bpy.data.objects["Upholstery | waterfall seat and formed thigh rolls"]
pts = np.array([tuple(cushion.matrix_world @ v.co) for v in cushion.data.vertices])
print("CUSHION", np.round([pts.min(0), pts.max(0)], 2).tolist())
# Front edge = maximum X band; report its Y/Z profile at three stations.
front = pts[pts[:, 0] > pts[:, 0].max() - 1.5]
print("FRONT verts", len(front), "Y", round(front[:, 1].min(), 1), round(front[:, 1].max(), 1),
      "Z", round(front[:, 2].min(), 1), round(front[:, 2].max(), 1))
for y in (-25, 0, 25):
    band = pts[(np.abs(pts[:, 1] - y) < 2)]
    if len(band):
        top = band[band[:, 2] == band[:, 2].max()]
        print("  y", y, "xMax", round(band[:, 0].max(), 2), "zTop", round(band[:, 2].max(), 2))
