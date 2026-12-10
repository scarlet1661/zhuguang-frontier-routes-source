"""Read-only survey of R29b for R33: ceiling, rear bulkhead, starboard wall, deck, axe. Compact text out."""
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
LAB = Path(bpy.data.filepath).parents[4]
sys.path.insert(0, str(LAB / "Tools/K01HelmIntegration/offline"))
scene = bpy.context.scene
graph = bpy.context.evaluated_depsgraph_get()
out = []
ids, names, stat = {}, [], {}


def ray(o, d, dist, axis):
    hit, p, n, _, obj, _ = scene.ray_cast(graph, Vector(o), Vector(d).normalized(), distance=dist)
    if not hit:
        return " ."
    k = ids.setdefault(obj.name, len(names))
    if k == len(names):
        names.append(obj.name)
    lo, hi = stat.get(k, (1e9, -1e9))
    stat[k] = (min(lo, p[axis]), max(hi, p[axis]))
    return "%2s" % (k if k < 100 else "##")


def grid(title, rows, cols, origin, direction, dist, axis):
    global ids, names, stat
    ids, names, stat = {}, [], {}
    out.append("== " + title + " cols " + " ".join("%g" % c for c in (cols[0], cols[-1])) + " step %g" % (cols[1] - cols[0]))
    for r in rows:
        out.append("%5g " % r + " ".join(ray(origin(r, c), direction, dist, axis) for c in cols))
    for k, n in enumerate(names):
        out.append("  %d %s [%.1f..%.1f]" % (k, n[:70], *stat[k]))


fr = lambda a, b, s: [a + i * s for i in range(int(round((b - a) / s)) + 1)]
grid("CEILING up from z=200 (rows y, cols x) value z", fr(220, -220, -20), fr(450, 810, 10), lambda y, x: (x, y, 200), (0, 0, 1), 90, 2)
grid("REAR bulkhead toward -x from x=530 (rows z, cols y) value x", fr(240, 10, -10), fr(230, -230, -10), lambda z, y: (530, y, z), (-1, 0, 0), 140, 0)
grid("STARBOARD wall toward -y from y=-150 (rows z, cols x) value y", fr(236, 104, -6), fr(450, 770, 10), lambda z, x: (x, -150, z), (0, -1, 0), 160, 1)
grid("PORT wall toward +y from y=150 (rows z, cols x) value y", fr(236, 104, -12), fr(450, 770, 10), lambda z, x: (x, 150, z), (0, 1, 0), 160, 1)
grid("DECK down from z=30 (rows y, cols x) value z", fr(220, -220, -20), fr(440, 700, 10), lambda y, x: (x, y, 30), (0, 0, -1), 40, 2)

try:
    import r24_cabin as room
    out.append("CAMERAS " + "; ".join("%s %s %s %g" % (k, v[0], v[1], v[2]) for k, v in room.CAMERAS.items()))
except Exception as error:  # noqa
    out.append("CAMERAS unavailable %r" % (error,))

pattern = re.compile(r"door|track|guide|seat rail|slide|runner|handle|grab|vent|diffus|light|lamp|headset|micro|hook|hatch|axe|exting|duct|grille|speaker", re.I)
groups = {}
for o in scene.objects:
    if o.type != "MESH" or o.hide_render or not pattern.search(o.name):
        continue
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    base = re.sub(r"\.\d+$", "", o.name)
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    g = groups.setdefault(base, [0, lo, hi])
    g[0] += 1
    g[1] = [min(a, b) for a, b in zip(g[1], lo)]
    g[2] = [max(a, b) for a, b in zip(g[2], hi)]
for base, (count, lo, hi) in sorted(groups.items()):
    if base.startswith(("Demist", "K01 pedals", "Pedal", "Retainer")):
        continue
    out.append("N %s x%d [%s] [%s]" % (base[:64], count, " ".join("%.0f" % v for v in lo), " ".join("%.0f" % v for v in hi)))

axe = bpy.data.objects.get("R29 | starboard crash axe | insulated handle and forged head")
if axe:
    mesh = axe.data
    out.append("AXE verts %d polys %d finishes %s" % (len(mesh.vertices), len(mesh.polygons), [m.name for m in mesh.materials]))
    by = {}
    for poly in mesh.polygons:
        row = by.setdefault(poly.material_index, [1e9, 1e9, 1e9, -1e9, -1e9, -1e9, 0])
        row[6] += 1
        for vi in poly.vertices:
            co = axe.matrix_world @ mesh.vertices[vi].co
            for i in range(3):
                row[i] = min(row[i], co[i]); row[3 + i] = max(row[3 + i], co[i])
    for k, row in by.items():
        out.append("  slot %d polys %d lo %.2f %.2f %.2f hi %.2f %.2f %.2f" % (k, row[6], *row[:6]))
    head = sorted({tuple(round(v, 2) for v in (axe.matrix_world @ v.co)) for v in mesh.vertices if (axe.matrix_world @ v.co).x < 546})
    out.append("  head verts (x<546): " + " ".join("%g,%g,%g" % h for h in head[:80]))
(HERE / "probe.txt").write_text("\n".join(out) + "\n", encoding="utf8")
print("PROBE DONE", len(out))
