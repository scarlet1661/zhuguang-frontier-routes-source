"""Rank visible cabin surfaces by area per polygon to find genuinely low-precision panels."""
import bpy
import numpy as np

rows = []
graph = bpy.context.evaluated_depsgraph_get()
for o in bpy.context.scene.objects:
    if o.type != "MESH" or not o.visible_get():
        continue
    pts = np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices])
    if not len(pts):
        continue
    lo, hi = pts.min(0), pts.max(0)
    if lo[0] < 380 or hi[2] > 260 or lo[2] < -20:
        continue
    me = o.data
    me.calc_loop_triangles()
    area = 0.0
    for tri in me.loop_triangles:
        a, b, c = (np.array(me.vertices[i].co) for i in tri.vertices)
        area += 0.5 * np.linalg.norm(np.cross(b - a, c - a))
    tri = max(1, len(me.loop_triangles))
    if area < 400:
        continue
    rows.append((area / tri, area, tri, o.name, tuple(np.round(hi - lo, 0).astype(int))))
rows.sort(reverse=True)
for ratio, area, tri, name, size in rows[:35]:
    print(f"LOW {ratio:7.1f} cm2/tri  area {area:8.0f}  tris {tri:6d}  size {size}  {name}")
