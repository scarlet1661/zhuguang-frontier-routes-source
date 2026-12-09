"""Map the two side consoles: extents, top surface height and inboard edge."""
import bpy
import numpy as np

for o in bpy.context.scene.objects:
    if o.type != "MESH" or "side console" not in o.name.lower():
        continue
    pts = np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices])
    print("OBJ", o.name, "polys", len(o.data.polygons),
          "bounds", np.round([pts.min(0), pts.max(0)], 1).tolist(),
          [m.name for m in o.data.materials if m])
    graph = bpy.context.evaluated_depsgraph_get()
    lo, hi = pts.min(0), pts.max(0)
    sign = 1 if lo[1] > 0 else -1
    y = lo[1] + (hi[1] - lo[1]) * (0.35 if sign > 0 else 0.65)
    for x in (lo[0] + 20, (lo[0] + hi[0]) / 2, hi[0] - 20):
        hit, p, n, _, obj, _ = bpy.context.scene.ray_cast(graph, Vector((x, y, 240)), Vector((0, 0, -1)),
                                                         distance=400)
        if hit:
            print("   TOP", round(x, 1), round(y, 1), obj.name, tuple(round(c, 1) for c in p))
