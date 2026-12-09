"""Print the side console polygon centroids and normals to find its usable top face."""
import bpy
import numpy as np

for key in ("Side console | formed cabin return", "Side console | formed cabin return.001"):
    o = bpy.data.objects[key]
    me = o.data
    print("CONSOLE", key, len(me.polygons))
    for poly in me.polygons:
        c = o.matrix_world @ poly.center
        n = (o.matrix_world.to_3x3() @ poly.normal).normalized()
        if n.z > 0.6:
            print("  TOPFACE c", tuple(round(v, 1) for v in c), "n", tuple(round(v, 2) for v in n),
                  "area", round(poly.area, 0))
