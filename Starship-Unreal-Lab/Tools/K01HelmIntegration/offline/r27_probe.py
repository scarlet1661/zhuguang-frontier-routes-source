"""List the wall handrail poles, their parts and materials for the R27 grip rebuild."""
import bpy
import numpy as np

for o in bpy.context.scene.objects:
    if o.type != "MESH":
        continue
    n = o.name.lower()
    if not any(k in n for k in ("pole", "grip", "grab", "handhold", "hand rail", "handrail",
                                "stanchion", "vertical")):
        continue
    pts = np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices])
    mats = []
    for m in o.data.materials:
        if m and m.name not in mats:
            mats.append(m.name)
    print("OBJ", o.name, len(o.data.polygons), np.round([pts.min(0), pts.max(0)], 1).tolist(), mats)
