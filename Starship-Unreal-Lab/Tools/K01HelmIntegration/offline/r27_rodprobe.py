"""List thin structural parts crossing the windscreen bay from the pilot seat."""
import bpy
import numpy as np

for o in bpy.context.scene.objects:
    if o.type != "MESH":
        continue
    pts = np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices])
    lo, hi = pts.min(0), pts.max(0)
    size = hi - lo
    if hi[0] < 840 or lo[2] < 130 or hi[2] > 260:
        continue
    if size[2] < 60:
        continue
    print("OBJ", o.name, "tris", len(o.data.polygons), "size", np.round(size, 1).tolist(),
          "bounds", np.round([lo, hi], 1).tolist(), [m.name for m in o.data.materials if m][:4])
