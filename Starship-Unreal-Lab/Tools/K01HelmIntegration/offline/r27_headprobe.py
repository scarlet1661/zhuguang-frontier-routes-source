"""Measure the seat headrest assembly for the R27 winged headrest."""
import bpy
import numpy as np

for o in bpy.context.scene.objects:
    if o.type != "MESH" or "head" not in o.name.lower():
        continue
    if not o.name.lower().startswith(("head", "seat head", "r24", "r25")):
        continue
    pts = np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices])
    print("OBJ", o.name, "tris", len(o.data.polygons),
          "bounds", np.round([pts.min(0), pts.max(0)], 2).tolist(),
          [m.name for m in o.data.materials if m])
