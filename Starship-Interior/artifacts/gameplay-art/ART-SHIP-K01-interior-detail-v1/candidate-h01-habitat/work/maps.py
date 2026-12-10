import bpy, sys
from mathutils import Vector
scene = bpy.context.scene; graph = bpy.context.evaluated_depsgraph_get()
out = open(sys.argv[sys.argv.index("--") + 1], "w", encoding="utf8")
ids = {}
def key(name):
    k = name.split(" | ")[0].replace("part_", "p").replace("text_", "t")
    return k
def cast(o, d):
    hit, p, n, i, obj, _ = scene.ray_cast(graph, Vector((o[0], -o[1], o[2])), Vector((d[0], -d[1], d[2])), distance=1500)
    return (p.x, -p.y, p.z, obj.name) if hit else None
xs = list(range(-290, 451, 10))
def grid(title, rows, fn, fmt):
    out.write("\n## " + title + "\n      " + "".join("%6d" % x for x in xs) + "\n")
    names = {}
    for label, row in rows:
        line, line2 = "%6s" % label, "      "
        for x in xs:
            h = fn(x, row)
            if h is None: line += "     ."; line2 += "     ."; continue
            line += fmt % h[0]; names.setdefault(h[1], len(names)); line2 += "%6s" % ("#%d" % names[h[1]])
        out.write(line + "\n" + line2 + "\n")
    for n, i in names.items(): out.write("  #%d %s\n" % (i, n))
ys = list(range(300, -301, -20))
def up(x, y):
    h = cast((x, y, 150), (0, 0, 1)); return (h[2], h[3]) if h else None
def down(x, y):
    h = cast((x, y, 100), (0, 0, -1)); return (h[2], h[3]) if h else None
grid("ceiling z, cast up from z150 (rows = ship Y)", [(str(y), y) for y in ys], up, "%6.1f")
grid("floor z, cast down from z100 (rows = ship Y)", [(str(y), y) for y in ys], down, "%6.1f")
def stbd(x, z):
    h = cast((x, 0, z), (0, 1, 0)); return (h[1], h[3]) if h else None
def port(x, z):
    h = cast((x, 0, z), (0, -1, 0)); return (h[1], h[3]) if h else None
zs = [250, 235, 220, 200, 180, 160, 140, 120, 100, 80, 60, 40, 20, 8]
grid("starboard first hit Y, cast +Y from Y0 (rows = Z)", [(str(z), z) for z in zs], stbd, "%6.1f")
grid("port first hit Y, cast -Y from Y0 (rows = Z)", [(str(z), z) for z in zs], port, "%6.1f")
out.close(); print("MAPS DONE")