"""Read-only survey of the R29b scene: side fascia below the sill shelves and the footwell rear wall."""
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import bpy
from mathutils import Vector

OUT = Path(__file__).resolve().parent / "probe.json"
scene = bpy.context.scene
graph = bpy.context.evaluated_depsgraph_get()
ids, names = {}, []


def key(name):
    if name not in ids:
        ids[name] = len(names)
        names.append(name)
    return ids[name]


def ray(o, d, dist):
    hit, p, n, _, obj, _ = scene.ray_cast(graph, Vector(o), Vector(d).normalized(), distance=dist)
    return (key(obj.name), p, n) if hit else (None, None, None)


result = {}
for side, s in (("port", 1), ("starboard", -1)):
    rows = []
    for z in range(124, 4, -6):
        row = []
        for x in range(440, 811, 10):
            k, p, n = ray((x, s * 150, z), (0, s, 0), 140)
            row.append(None if k is None else [k, round(abs(p.y), 1), round(abs(n.y), 2)])
        rows.append(dict(z=z, hits=row))
    result[f"fascia {side}"] = dict(x0=440, dx=10, rows=rows)
    # second layer from further inboard, to see what stands in front of the wall
    rows = []
    for z in range(124, 4, -12):
        row = []
        for x in range(440, 811, 20):
            k, p, n = ray((x, s * 60, z), (0, s, 0), 230)
            row.append(None if k is None else [k, round(abs(p.y), 1)])
        rows.append(dict(z=z, hits=row))
    result[f"inboard {side}"] = dict(x0=440, dx=20, rows=rows)
rows = []
for z in range(112, 4, -6):
    row = []
    for y in range(-90, 91, 6):
        k, p, n = ray((800, y, z), (1, 0, 0), 200)
        row.append(None if k is None else [k, round(p.x, 1), round(n.x, 2)])
    rows.append(dict(z=z, hits=row))
result["footwell from x=800"] = dict(y0=-90, dy=6, rows=rows)
rows = []
for z in range(112, 4, -6):
    row = []
    for y in range(-90, 91, 6):
        k, p, n = ray((840, y, z), (1, 0, 0), 200)
        row.append(None if k is None else [k, round(p.x, 1), round(n.x, 2)])
    rows.append(dict(z=z, hits=row))
result["footwell from x=840"] = dict(y0=-90, dy=6, rows=rows)

pattern = re.compile(r"pedal|footwell|kick|first|aid|axe|exting|vent|louv|sill|shelf|fascia|console|kit|harness|rudder|toe|brake", re.I)
listed = {}
for o in scene.objects:
    if o.type != "MESH" or not pattern.search(o.name):
        continue
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    lo = [round(min(p[i] for p in pts), 1) for i in range(3)]
    hi = [round(max(p[i] for p in pts), 1) for i in range(3)]
    listed[o.name] = dict(lo=lo, hi=hi, finishes=[m.name for m in o.data.materials if m],
                          animated=bool(o.animation_data), parent=o.parent.name if o.parent else None,
                          props={k: str(o[k])[:120] for k in o.keys() if not k.startswith("_")},
                          constraints=[c.type for c in o.constraints], hidden=o.hide_render)
result["named"] = listed
result["names"] = names
result["actions"] = [a.name for a in bpy.data.actions]
OUT.write_text(json.dumps(result, ensure_ascii=False) + "\n", encoding="utf8")
print("PROBE", len(names), len(listed))
