"""Probe the side console top surface and nearby installed fittings."""
import bpy
import numpy as np

for o in bpy.context.scene.objects:
    if o.type != "MESH":
        continue
    n = o.name.lower()
    if "console" not in n and "side table" not in n:
        continue
    pts = np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices])
    print("OBJ", o.name, "polys", len(o.data.polygons),
          "bounds", np.round([pts.min(0), pts.max(0)], 1).tolist(),
          [m.name for m in o.data.materials if m][:3])

console = bpy.data.objects["Side console | formed cabin return"]
lo, hi = console.bound_box[0], console.bound_box[6]
print("LOCAL", [round(c, 1) for c in lo], [round(c, 1) for c in hi])
for x in (700, 760, 820, 880):
    for y in (-205, -190, -170):
        hit, p, n, _ = console.ray_cast(Vector((x, y, 200)), Vector((0, 0, -1)))
        print("TOP", x, y, hit, tuple(round(c, 1) for c in p), tuple(round(c, 2) for c in n))
