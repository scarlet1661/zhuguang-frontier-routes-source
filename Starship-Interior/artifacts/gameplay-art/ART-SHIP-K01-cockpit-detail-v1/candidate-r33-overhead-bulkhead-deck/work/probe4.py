import sys
from pathlib import Path
sys.dont_write_bytecode = True
import bpy
from mathutils import Vector
scene = bpy.context.scene
graph = bpy.context.evaluated_depsgraph_get()
out = []
def cast(o, d, dist=60):
    hit, p, n, face, obj, _ = scene.ray_cast(graph, Vector(o), Vector(d).normalized(), distance=dist)
    if not hit:
        return None
    mat = "-"
    try:
        data = obj.evaluated_get(graph).data
        m = data.materials[data.polygons[face].material_index]
        mat = m.name if m else "-"
    except Exception:
        pass
    return obj.name[-30:], round(p.z, 3), mat[-26:]
for x in (445, 470, 485, 505, 515):
    row, last = [], None
    y = -70.0
    while y <= 70.0:
        h = cast((x, y, 20), (0, 0, -1))
        if h != last:
            row.append("%g:%s" % (y, h)); last = h
        y += 0.25
    out.append("x=%g " % x + " ".join(row))
for o in bpy.data.objects:
    low = o.name.lower()
    if any(k in low for k in ("stripe", "marking", "walk", "yellow", "guide line", "aisle", "paint")):
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        out.append("%s %s %s %s" % (o.name, [round(min(p[i] for p in pts), 1) for i in range(3)], [round(max(p[i] for p in pts), 1) for i in range(3)], [m.name for m in o.data.materials] if o.type == "MESH" else ""))
Path(sys.argv[sys.argv.index("--") + 1]).write_text("\n".join(out), encoding="utf8")
print("PROBE4 DONE")