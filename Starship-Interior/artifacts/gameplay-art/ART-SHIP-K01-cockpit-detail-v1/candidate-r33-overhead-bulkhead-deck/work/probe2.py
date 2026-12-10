"""Read-only fine survey of R29b for R33. Run-length lines: start:shortname@value."""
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
short = {}


def tag(name):
    if name is None:
        return "-"
    if name not in short:
        short[name] = "o%d" % len(short)
    return short[name]


def line(title, steps, origin, direction, dist, axis, digits=1):
    runs, last = [], None
    for t in steps:
        hit, p, n, _, obj, _ = scene.ray_cast(graph, Vector(origin(t)), Vector(direction).normalized(), distance=dist)
        key = (tag(obj.name) if hit else "-", round(p[axis], digits) if hit else None)
        if key != last:
            runs.append("%g:%s@%s" % (t, key[0], key[1]))
            last = key
    out.append(title + " " + " ".join(runs))


fr = lambda a, b, s: [round(a + i * s, 3) for i in range(int(round((b - a) / s)) + 1)]
out.append("# CEILING rows along x (step 2.5) at fixed y, value z")
for y in (-165, -150, -112, -80, -50, -30, -12, 0, 12, 30, 50, 80, 112, 150, 165):
    line("ceil y=%g" % y, fr(458, 760, 2.5), lambda x: (x, y, 200), (0, 0, 1), 90, 2)
out.append("# CEILING rows along y (step 2.5) at fixed x")
for x in (500, 560, 586, 625, 665, 700, 735):
    line("ceil x=%g" % x, fr(-175, 175, 2.5), lambda y: (x, y, 200), (0, 0, 1), 90, 2)
out.append("# REAR horizontal sections toward -x from x=500 along y (step 1), value x")
for z in (20, 60, 130, 190, 225):
    line("rear z=%g" % z, fr(84, 200, 1), lambda y: (500, y, z), (-1, 0, 0), 120, 0)
    line("rear z=%g" % z, fr(-84, -200, -1), lambda y: (500, y, z), (-1, 0, 0), 120, 0)
out.append("# REAR vertical sections along z (step 2)")
for y in (96, 105, 120, 150, 180, -96, -105, -120, -150, -180):
    line("rear y=%g" % y, fr(4, 240, 2), lambda z: (500, y, z), (-1, 0, 0), 120, 0)
out.append("# STARBOARD wall rows along x (step 2) toward -y from y=-150, value y")
for z in (126, 134, 142, 150, 158, 166, 174, 180, 186, 196, 206):
    line("stbd z=%g" % z, fr(458, 720, 2), lambda x: (x, -150, z), (0, -1, 0), 160, 1)
out.append("# STARBOARD columns along z (step 2)")
for x in (480, 510, 525, 586.5, 600, 615):
    line("stbd x=%g" % x, fr(104, 240, 2), lambda z: (x, -150, z), (0, -1, 0), 160, 1)
out.append("# DECK rows along x (step 1) down from z=30, value z (2 digits)")
for y in (0, 30, 60, 88, 100, 150, 200, -30, -60, -88, -100, -150, -200):
    line("deck y=%g" % y, fr(436, 530, 1), lambda x: (x, y, 30), (0, 0, -1), 40, 2, 2)
for x in (470, 500, 525, 586.5):
    line("deck x=%g" % x, fr(-226, 226, 2), lambda y: (x, y, 30), (0, 0, -1), 40, 2, 2)
out.append("# AXE head")
axe = bpy.data.objects["R29 | starboard crash axe | insulated handle and forged head"]
mesh = axe.data
pts = sorted({tuple(round(c, 2) for c in (axe.matrix_world @ mesh.vertices[vi].co)) for poly in mesh.polygons
              if poly.material_index == 2 for vi in poly.vertices})
out.append(" ".join("%g,%g,%g" % p for p in pts))
out.append("# FINISHES and modules of retained neighbours (native-r32 source-map)")
smap = json.loads((LAB / "Automation/Evidence/K01HelmIntegration/native-r32/source-map.json").read_text(encoding="utf8"))
want = ("Cockpit_n00141_roof_2", "CockpitRoofBacking", "R24 | port roof liner 2", "Crown access | removable", "pressed cable-access cover",
        "R24 | port bulkhead liner", "R24 | port door jamb", "CockpitMesh_1024", "R24 | door header", "port | electrical-access formed lid",
        "Starboard | inner liner and returns", "Port access | flush formed door", "Inboard | pierced twin-vent", "CockpitWallReturnRight",
        "R24 Deck | entry lift-out non-slip 1", "R24 Deck | entry rolled tray", "batch_003_part_00739", "Cockpit sill | rolled guide",
        "R25 | sill tread wear strip", "R29 | starboard crash axe | insulated", "Entry | elbowed grab", "Starboard wall joint 586",
        "R24 | Starboard wall ledge heel", "Port light | one-piece", "Entry frame and tread | batch_005_part_01041")
for o in smap["objects"]:
    if any(w in o["object"] for w in want):
        out.append("%s || %s || %s" % (o["object"][:60], o["module"], "; ".join("%s(%d)" % (r[0], r[2]) for r in o["primitiveRanges"])))
out.append("# NAMES " + " ".join("%s=%s" % (v, k) for k, v in short.items()))
(HERE / "probe2.txt").write_text("\n".join(out) + "\n", encoding="utf8")
print("PROBE2 DONE", len(out))
