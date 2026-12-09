import bpy, sys
sys.dont_write_bytecode = True
from mathutils import Vector
sc = bpy.context.scene; gr = bpy.context.evaluated_depsgraph_get()
def ray(o, d, dist=60):
    h, p, n, _, ob, _ = sc.ray_cast(gr, Vector(o), Vector(d).normalized(), distance=dist)
    return (ob.name, p.copy(), n.copy()) if h else None
S = lambda n: n.replace('R24 windscreen | ', '').replace('Windshield bow | stepped inner extrusion', 'BOW').replace('Canopy return | continuous crown pressing', 'CANOPY')
n = Vector((-0.59, 0, -0.81)).normalized(); s = Vector((0.81, 0, -0.59)).normalized()
for y in (22.0, 0.0):
    print('RAILPROFILE y', y)
    for i in range(-28, 29):
        a = i * 0.25; o = Vector((796.6, y, 249.1)) + s * a + n * 6
        r = ray(o, -n, 14)
        print('  a %.2f' % a, (S(r[0]), round(6 - (r[1] - o).length, 3), [round(v, 2) for v in r[1]], [round(v, 2) for v in r[2]]) if r else None)
print('RAILSCAN')
prev = None; runs = []
for i in range(-160, 161):
    y = i * 0.5; o = Vector((796.6, y, 249.1)) + n * 6
    r = ray(o, -n, 14); d = round(6 - (r[1] - o).length, 2) if r else None; k = (S(r[0]) if r else None, d)
    if k != prev: runs.append((y, k)); prev = k
print(runs)
print('RAILSCAN upper a=-1.2 / lower a=1.2')
for a in (-1.2, 1.2):
    prev = None; runs = []
    for i in range(-160, 161):
        y = i * 0.5; o = Vector((796.6, y, 249.1)) + s * a + n * 6
        r = ray(o, -n, 14); d = round(6 - (r[1] - o).length, 2) if r else None; k = (S(r[0]) if r else None, d)
        if k != prev: runs.append((y, k)); prev = k
    print(a, runs)
print('CANOPY y-uniformity')
for x in (755, 765, 775, 785):
    print(x, [(y, round(ray((x, y, 215), (0, 0, 1))[1].z, 2), S(ray((x, y, 215), (0, 0, 1))[0])[:8]) for y in (-45, -30, -15, 0, 15, 30, 45)])
print('CANOPY x-profile y=0 from 700')
print([(x, round(ray((x, 0, 215), (0, 0, 1))[1].z, 2), S(ray((x, 0, 215), (0, 0, 1))[0])[:14]) for x in range(700, 792, 4)])
for sign, tag in ((1, '.001'), (-1, '')):
    top = Vector((799.25, sign * 84.7 if sign > 0 else -82.25, 241.1)); bot = Vector((904.05, 77.55 if sign > 0 else -75.05, 153.1))
    d = (bot - top).normalized(); nb = Vector((-0.64, 0, -0.77)); nb = (nb - d * nb.dot(d)).normalized(); e = d.cross(nb).normalized()
    print('BOW', sign, 'd', [round(v, 4) for v in d], 'nb', [round(v, 4) for v in nb], 'e', [round(v, 4) for v in e], 'pitch', (bot - top).length / 7)
    for t in (1.5, 2.5, 3.5, 4.5):
        c = top + d * ((bot - top).length / 7 * t)
        row = []
        for i in range(-24, 25):
            o = c + e * (i * 0.25) + nb * 8
            r = ray(o, -nb, 16); row.append((i * 0.25, S(r[0])[:6] if r else None, round(8 - (r[1] - o).length, 2) if r else None))
        print(' t', t, [round(v, 2) for v in c], row)