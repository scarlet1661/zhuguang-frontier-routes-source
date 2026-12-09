import bpy, json, sys
sys.dont_write_bytecode = True
from pathlib import Path
from mathutils import Vector
out = Path(sys.argv[sys.argv.index('--') + 1])
for n in ("R23 instrument | A - split workshop shade", "R23 instrument | B - deep touring shade"):
    g = bpy.data.collections[n]; print('VISOR', n, g.hide_render, [(o.name, o.hide_render) for o in g.objects][:12])
sc = bpy.context.scene; gr = bpy.context.evaluated_depsgraph_get()
def ray(o, d, dist=400):
    h, p, n, _, ob, _ = sc.ray_cast(gr, Vector(o), Vector(d).normalized(), distance=dist)
    return (ob.name, [round(v, 2) for v in p], [round(v, 2) for v in n]) if h else None
# deck map: first hit going down from z=45 and from z=130
names = {}; rows = []
def code(n):
    if n not in names: names[n] = len(names)
    return names[n]
grid = {}
for x in range(455, 885, 5):
    for y in range(-230, 231, 5):
        a = ray((x, y, 45), (0, 0, -1), 60); b = ray((x, y, 130), (0, 0, -1), 140)
        grid['%d,%d' % (x, y)] = [code(a[0]) if a else -1, a[1][2] if a else None, code(b[0]) if b else -1, b[1][2] if b else None]
json.dump(dict(names=names, grid=grid), open(out / 'deckmap.json', 'w', encoding='utf8'), ensure_ascii=False)
# crown sections
for y in (0, 40, -40, 120, -120, 86, -83):
    print('CROWN y', y)
    for z in range(236, 256, 1):
        r = ray((740, y, z), (1, 0, 0), 120); print('  +x z', z, r)
    for x in range(770, 812, 2):
        r = ray((x, y, 215), (0, 0, 1), 60); print('  +z x', x, r)
# bow cross-sections, pilot side: rays toward +x at three heights
for z in (170, 200, 230):
    print('BOW z', z)
    for y in range(66, 98, 1):
        r = ray((760, y, z), (1, 0, 0), 200); print('  y', y, r)
    for y in range(-96, -64, 1):
        r = ray((760, y, z), (1, 0, 0), 200); print('  y', y, r)
# from eye to front pane grid: what is hit first (names only)
eye = Vector((725, 0, 187)); seen = {}
for iy in range(-180, 181, 4):
    for iz in range(150, 252, 3):
        t = (iz - 247.0) / (150.0 - 247.0); x = 798 + t * (911 - 798)
        r = ray(eye, Vector((x, iy, iz)) - eye, 400)
        if r: seen[r[0]] = seen.get(r[0], 0) + 1
print('EYE->PANE', sorted(seen.items(), key=lambda kv: -kv[1])[:40])
