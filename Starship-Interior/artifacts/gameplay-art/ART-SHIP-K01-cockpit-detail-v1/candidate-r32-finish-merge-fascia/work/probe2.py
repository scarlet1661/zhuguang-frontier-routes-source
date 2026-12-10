"""Read-only: fine survey of the footwell rear wall and of the fascia corners in R29b."""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import bpy
from mathutils import Vector

scene = bpy.context.scene
graph = bpy.context.evaluated_depsgraph_get()
LAB = Path(bpy.data.filepath).parents[4]


def ray(o, d, dist):
    hit, p, n, _, obj, _ = scene.ray_cast(graph, Vector(o), Vector(d).normalized(), distance=dist)
    return (obj.name, p) if hit else (None, None)


def runs(samples):
    out, last = [], None
    for t, name, v in samples:
        k = (name, None if v is None else round(v, 1))
        if k != last:
            out.append(f"{t}:{(name or '-')[:34]}@{k[1]}")
            last = k
    return " | ".join(out)


print("WALL rows (y: name@x)")
for z in (44, 47, 50, 54, 58, 62, 65, 68, 71, 74):
    row = []
    for y in range(-90, 91):
        n, p = ray((846, y + 0.5, z), (1, 0, 0), 80)
        row.append((y, n, p.x if p else None))
    print("z", z, runs(row))
print("WALL columns (z: name@x)")
for y in (-80, -60, -45, -8, 0.5, 8, 45, 60, 75):
    col = []
    for z in range(36, 80):
        n, p = ray((846, y, z + 0.5), (1, 0, 0), 80)
        col.append((z, n, p.x if p else None))
    print("y", y, runs(col))
print("LEDGE from above (x: name@z)")
for y in (-60, -50, 0.5, 8, 50, 60):
    col = []
    for x in range(840, 876):
        n, p = ray((x + 0.5, y, 69.5), (0, 0, -1), 60)
        col.append((x, n, p.z if p else None))
    print("y", y, runs(col))
print("FASCIA columns (z: name@|y|)")
for s in (1, -1):
    for x in (480, 510, 560, 600, 640, 664, 668, 672):
        col = []
        for z2 in range(2, 152, 2):
            z = z2 / 2
            n, p = ray((x, s * 190, z), (0, s, 0), 80)
            col.append((z, n, abs(p.y) if p else None))
        print("side", s, "x", x, runs(col))
    for z in (8, 40, 70):
        row = []
        for x in range(452, 690):
            n, p = ray((x + 0.5, s * 190, z), (0, s, 0), 80)
            row.append((x, n, abs(p.y) if p else None))
        print("side", s, "z", z, runs(row))
    row = []
    for y in range(200, 232):
        n, p = ray((560, s * (y + 0.5), 30), (0, 0, -1), 40)
        row.append((y, n, p.z if p else None))
    print("side", s, "deck at x=560", runs(row))
fit = json.loads((LAB / "Automation/Evidence/K01HelmClayOptions/k01-line-cockpit/pedals/fit.json").read_text(encoding="utf8"))
print("FIT", {k: fit[k] for k in fit if "egree" in k or "ravel" in k or "troke" in k or "notGame" in k})
for o in scene.objects:
    if o.name.startswith("K01 pedals | yaw lever") or o.name.startswith("K01 pedals | toe lever"):
        print(o.name, o.type, tuple(round(v, 3) for v in o.matrix_world.translation), tuple(round(v, 4) for v in o.rotation_euler),
              o.parent.name if o.parent else None, len(o.children))
