"""Scratch: what stands in the hold base, by object, and ray maps of its faces."""
import sys
sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Vector

scene, graph = bpy.context.scene, bpy.context.evaluated_depsgraph_get()
print("== objects (ship cm)")
rows = []
for o in bpy.data.objects:
    if o.type != "MESH":
        continue
    p = np.array([list(o.matrix_world @ Vector(c)) for c in o.bound_box]) * [1, -1, 1]
    lo, hi = p.min(0), p.max(0)
    mats = ",".join(m.name for m in o.data.materials if m)[:40]
    rows.append((lo[0], o.name[:52], lo, hi, len(o.data.polygons), o.get("ship_client_state", "")[:10], mats, o.get("ship_list", "")))
for r in sorted(rows, key=lambda r: r[1].split("|")[-1]):
    if r[1].startswith("keep-out") and "zone" not in r[1]:
        continue
    print(f"  {r[1]:52} x {r[2][0]:7.1f}..{r[3][0]:7.1f} y {r[2][1]:7.1f}..{r[3][1]:7.1f} z {r[2][2]:6.1f}..{r[3][2]:6.1f} f {r[4]:5d} {r[5]:10} {r[7]:6} {r[6]}")


def cast(o, d):
    hit, p, _, _, obj, _ = scene.ray_cast(graph, Vector((o[0], -o[1], o[2])), Vector((d[0], -d[1], d[2])), distance=1200)
    return ((p.x, -p.y, p.z), obj) if hit else (None, None)


def face(title, origin_of, direction, us, vs, depth_axis, labels):
    print("==", title)
    seen = {}
    for u in us:
        for v in vs:
            p, obj = cast(origin_of(u, v), direction)
            if p is None:
                continue
            key = (obj.name[:44], round(p[depth_axis], 1), obj.get("ship_client_state", "")[:8])
            s = seen.setdefault(key, [u, u, v, v, 0])
            s[0], s[1], s[2], s[3], s[4] = min(s[0], u), max(s[1], u), min(s[2], v), max(s[3], v), s[4] + 1
    for key, s in sorted(seen.items(), key=lambda kv: -kv[1][4]):
        if s[4] >= 4:
            print(f"  {key[0]:44} depth {key[1]:7.1f} {labels[0]} {s[0]:6.0f}..{s[1]:6.0f} {labels[1]} {s[2]:6.0f}..{s[3]:6.0f} n {s[4]:4d} {key[2]}")


xs, ys, zs = np.arange(-770, -185, 6), np.arange(-345, 346, 6), np.arange(4, 330, 6)
face("port wall from y=0", lambda x, z: (x, 0, z), (0, -1, 0), xs, zs, 1, "x z")
face("starboard wall from y=0", lambda x, z: (x, 0, z), (0, 1, 0), xs, zs, 1, "x z")
face("ceiling from z=150", lambda x, y: (x, y, 150), (0, 0, 1), xs, ys, 2, "x y")
face("deck from z=150", lambda x, y: (x, y, 150), (0, 0, -1), xs, ys, 2, "x y")
face("forward bulkhead from x=-450 looking forward", lambda y, z: (-450, y, z), (1, 0, 0), ys, zs, 0, "y z")
face("aft bulkhead from x=-450 looking aft", lambda y, z: (-450, y, z), (-1, 0, 0), ys, zs, 0, "y z")
print("CENSUS DONE")
