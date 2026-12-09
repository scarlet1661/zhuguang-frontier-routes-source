"""Find every object carrying the sage finish and the wall poles beside the vent bay."""
import bpy
import numpy as np

sage = [m for m in bpy.data.materials if "sage" in (m.name or "").lower()]
print("SAGE MATERIALS", [m.name for m in sage])
for o in bpy.context.scene.objects:
    if o.type != "MESH":
        continue
    names = {m.name for m in o.data.materials if m}
    hit = [s.name for s in sage if s.name in names]
    if hit:
        pts = np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices])
        print("USES", o.name, len(o.data.polygons), np.round([pts.min(0), pts.max(0)], 1).tolist(), hit)

print("---- wall bay objects")
for o in bpy.context.scene.objects:
    if o.type != "MESH":
        continue
    pts = np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices])
    lo, hi = pts.min(0), pts.max(0)
    if lo[1] < -175 and hi[2] > 120 and lo[2] < 210 and lo[0] > 500:
        print("BAY", o.name, len(o.data.polygons), np.round([lo, hi], 1).tolist(),
              [m.name for m in o.data.materials if m])
