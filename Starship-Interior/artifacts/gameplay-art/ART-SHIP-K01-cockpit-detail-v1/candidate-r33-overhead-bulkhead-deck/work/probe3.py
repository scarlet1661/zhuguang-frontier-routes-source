"""Read-only third survey of R29b: joint widths, face finishes, flat zones, what hides the door race."""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
LAB = Path(bpy.data.filepath).parents[4]
scene = bpy.context.scene
graph = bpy.context.evaluated_depsgraph_get()
out = []


def cast(o, d, dist=200):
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
    return obj.name, p, mat


def runs(title, steps, origin, direction, axis, digits=2, dist=200, mat=True):
    row, last = [], None
    for t in steps:
        h = cast(origin(t), direction, dist)
        key = (h[0][-28:], round(h[1][axis], digits), h[2][-22:] if mat else "") if h else None
        if key != last:
            row.append("%g:%s" % (t, key))
            last = key
    out.append(title + " " + " ".join(row))


fr = lambda a, b, s: [round(a + i * s, 3) for i in range(int(round((b - a) / s)) + 1)]
out.append("# roof joints (fine)")
for y in (-150, -30, 30, 150):
    runs("roof x-scan y=%g" % y, fr(583, 592, 0.1), lambda x: (x, y, 225), (0, 0, 1), 2)
    runs("roof x-scan y=%g" % y, fr(664, 675, 0.1), lambda x: (x, y, 225), (0, 0, 1), 2)
for x in (600, 628, 700, 740):
    runs("roof y-scan x=%g" % x, fr(-4, 4, 0.1), lambda y: (x, y, 225), (0, 0, 1), 2)
runs("roof centre x-run y=2.9", fr(584, 750, 0.5), lambda x: (x, 2.9, 225), (0, 0, 1), 2)
runs("roof J2 y-run x=667.4", fr(0, 165, 0.5), lambda y: (667.4, y, 225), (0, 0, 1), 2)
runs("roof J2 y-run x=671.0", fr(0, 165, 0.5), lambda y: (671.0, y, 225), (0, 0, 1), 2)
runs("roof J1 y-run x=585.3", fr(0, 165, 0.5), lambda y: (585.3, y, 225), (0, 0, 1), 2)
runs("roof J1 y-run x=588.9", fr(0, 165, 0.5), lambda y: (588.9, y, 225), (0, 0, 1), 2)
out.append("# jamb face finishes, port, toward -x")
for z in (40, 120, 200):
    runs("jamb z=%g" % z, fr(90.5, 101, 0.25), lambda y: (480, y, z), (-1, 0, 0), 0)
out.append("# port liner upper zone and inner strip")
for z in (186, 200, 214):
    runs("liner z=%g" % z, fr(100, 198, 1), lambda y: (480, y, z), (-1, 0, 0), 0)
for y in (-104.75, -103, -106.5):
    runs("stbd strip y=%g" % y, fr(96, 170, 1), lambda z: (480, y, z), (-1, 0, 0), 0)
out.append("# what the cabin sees of the door race (x 439-440, z 242-250)")
race = bpy.data.objects.get("R24 | pressure door continuous fixed slide race")
if race:
    pts = [race.matrix_world @ Vector(c) for c in race.bound_box]
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    out.append("race bounds %s %s" % ([round(v, 1) for v in lo], [round(v, 1) for v in hi]))
    for eye in ((644, 0, 174), (520, 0, 172), (470, 0, 150), (725, 0, 187)):
        seen, first = 0, {}
        for i in range(41):
            for z in (lo[2] + 0.2, (lo[2] + hi[2]) / 2, hi[2] - 0.2):
                target = Vector((hi[0], lo[1] + (hi[1] - lo[1]) * i / 40, z))
                h = cast(eye, target - Vector(eye), 900)
                if h and h[0] == race.name:
                    seen += 1
                elif h:
                    first[h[0]] = first.get(h[0], 0) + 1
        out.append("eye %s sees %d of 123; blockers %s" % (eye, seen, sorted(first.items(), key=lambda kv: -kv[1])[:3]))
out.append("# starboard wall bays toward -y")
for z in (132, 140, 150, 160, 170, 176, 179, 182, 185):
    runs("wall z=%g" % z, fr(460, 640, 1), lambda x: (x, -180, z), (0, -1, 0), 1, 2, 200, False)
out.append("# deck entry zone")
for y in (-44, -20, 0, 20, 44):
    runs("deck y=%g" % y, fr(452, 518, 0.5), lambda x: (x, y, 20), (0, 0, -1), 2, 3)
for y in (116, 131, -116, -131):
    runs("deck row y=%g" % y, fr(455, 632, 1), lambda x: (x, y, 20), (0, 0, -1), 2, 3, 200, False)
for x in (458.5, 626):
    runs("deck row x=%g" % x, fr(-125, 125, 1), lambda y: (x, y, 20), (0, 0, -1), 2, 3, 200, False)
out.append("# seat rail ends and plinth")
for name in ("Seat rail | extruded floor track", "R25 | seat rail end stop 670", "R25 | seat rail end stop 766"):
    for o in bpy.data.objects:
        if o.name.startswith(name):
            pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
            out.append("%s %s %s" % (o.name, [round(min(p[i] for p in pts), 1) for i in range(3)],
                                    [round(max(p[i] for p in pts), 1) for i in range(3)]))
route = json.loads((LAB / "Automation/Evidence/K01HelmIntegration/fit/entry-clearance.json").read_text(encoding="utf8"))
out.append("capsule %s approach %s" % (route["realCapsule"], route["approach"]))
r32 = json.loads((HERE.parents[1] / "candidate-r32-finish-merge-fascia/changes-r32.json").read_text(encoding="utf8"))
out.append("r32 deck seams %s" % json.dumps(r32["measured"]["deck seam clear lengths"]))
out.append("r32 byModule %s" % json.dumps({k: len(v) for k, v in r32["finishesByModule"].items()}))
(HERE / "probe3.txt").write_text("\n".join(out) + "\n", encoding="utf8")
print("PROBE3 DONE", len(out))
