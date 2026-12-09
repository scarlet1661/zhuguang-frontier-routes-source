"""Measure the windscreen wiper arms and the dashboard brow they park against."""
import bpy
import numpy as np

for o in bpy.context.scene.objects:
    if o.type != "MESH" or not any(k in o.name.lower() for k in ("wiper", "blade")):
        continue
    pts = np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices])
    print("OBJ", o.name, "tris", len(o.data.polygons), "verts", len(o.data.vertices),
          "bounds", np.round([pts.min(0), pts.max(0)], 2).tolist(),
          [m.name for m in o.data.materials if m])
