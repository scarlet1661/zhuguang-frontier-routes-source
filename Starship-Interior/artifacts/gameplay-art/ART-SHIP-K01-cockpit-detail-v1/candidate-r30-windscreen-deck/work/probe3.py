import bpy, sys
sys.dont_write_bytecode = True
from mathutils import Vector
sc = bpy.context.scene; gr = bpy.context.evaluated_depsgraph_get()
def ray(x, y, z0=6.0):
    h, p, n, _, ob, _ = sc.ray_cast(gr, Vector((x, y, z0)), Vector((0, 0, -1)), distance=12)
    return (ob.name[-22:], round(p.z, 4)) if h else None
print('PTS', [ray(x, y) for x, y in ((500, 100), (500, 147), (556, 178), (650, 100), (650, -100), (600, -147), (620, 0))])
for y in (26, 27, 28, 28.6, 29, 29.4, 29.7, 30, 30.3, 30.6, 31, 31.4, 32, 33, 34):
    print('y', y, ray(650, y))
for x in (626, 627, 628, 628.6, 629, 629.4, 629.7, 630, 630.3, 630.6, 631, 631.4, 632, 633, 634):
    print('x', x, ray(x, 100), ray(x, -100))
for y in (119, 121, 122, 122.8, 123.2, 123.6, 124.4, 125, 127):
    print('ya', y, ray(540, y), ray(540, -y))
for y in (-166, -168, -169, -169.4, -170, -170.6, -171, -172, -174):
    print('ys', y, ray(540, y), ray(650, y))