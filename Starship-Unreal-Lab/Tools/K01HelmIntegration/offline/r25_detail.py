"""R25 detail: a worn sill tread strip and four cast seat-rail end stops.

Both are static, sit on real parent surfaces sampled by ray cast, and stay outside
the moving limits: the strip is 0.5 mm proud of the original sill (about 9 mm below
the walking capsule), the end stops are 12 mm above the rail crown and well below
the carriage.
"""
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r24_cabin as room

SILL = "Cockpit sill | rolled guide and flush approach"
RAILS = ("Seat rail | extruded floor track", "Seat rail | extruded floor track.001")
STEEL = "Field | directionally brushed clip steel"
NICKEL = "K01 quadrant | honed nickel guide bevel"
GRAPHITE = "K01 quadrant | graphite blue cast enamel"
FLOOR = "Cabin | lining, side services and window header"
SEAT = "Pilot station | seat fittings and footwell"


def solid(name, rings, materials, bands, group, caps=True, cap_top=True, cap_bottom=True):
    n = len(rings[0])
    faces, slots = [], []
    for i, band in enumerate(bands):
        for j in range(n):
            k = (j + 1) % n
            faces.append((i*n+j, i*n+k, (i+1)*n+k, (i+1)*n+j))
            slots.append(band)
    if caps and cap_bottom:
        faces.append(tuple(reversed(range(n))))
        slots.append(bands[0])
    if caps and cap_top:
        faces.append(tuple(range((len(rings)-1)*n, len(rings)*n)))
        slots.append(bands[-1])
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([p for ring in rings for p in ring], [], faces)
    for finish in materials:
        mesh.materials.append(bpy.data.materials[finish])
    mesh.polygons.foreach_set("material_index", slots)
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        if caps and cap_bottom and cap_top and any(not e.is_manifold for e in bm.edges):
            raise ValueError(("Open R25 pressing", name))
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
    finally:
        bm.free()
    mesh.update()
    for poly in mesh.polygons:
        poly.use_smooth = len(poly.vertices) == 4
    mesh.set_sharp_from_angle(angle=math.radians(38))
    obj = bpy.data.objects.new(name, mesh)
    group.objects.link(obj)
    return obj


def rounded(cx, cy, hw, hh, radius, samples=6):
    radius = min(radius, hw * .9, hh * .9)
    pts = []
    for sx, sy, start in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for k in range(samples + 1):
            a = math.radians(start + 90 * k / samples)
            pts.append((cx + sx * (hw - radius) + radius * math.cos(a),
                        cy + sy * (hh - radius) + radius * math.sin(a)))
    return pts


def sill_strip(group):
    sill = bpy.data.objects[SILL]
    inverse = sill.matrix_world.inverted()
    def surface(x, y):
        hit, point, _, _ = sill.ray_cast(inverse @ Vector((x, y, 30)), Vector((0, 0, -1)))
        if not hit:
            raise ValueError(("No sill top at", x, y))
        return sill.matrix_world @ point
    outline = rounded(447.0, 0.0, 5.3, 20.0, 3.4)
    crown = 0.0
    for ix in range(25):
        for iy in range(41):
            crown = max(crown, surface(441.5 + 11.0 * ix / 24, -20.0 + 40.0 * iy / 40).z)
    def ring(scale, lift):
        cx, cy = 447.0, 0.0
        return [Vector((cx + (x - cx) * scale, cy + (y - cy) * scale, crown + lift))
                for x, y in outline]
    # A flat-bottomed plate clears the whole crowned sill; sampling each outline
    # vertex alone would let the crown rise through the face between samples.
    rings = [ring(1.0, .020), ring(1.0, .048), ring(.965, .060), ring(.905, .056)]
    bands = [0, 1, 0]
    plate = solid("R25 | sill tread wear strip", rings, [STEEL, NICKEL], bands, group,
                  caps=True, cap_bottom=False)
    # Four sunk fixings keep the plate serviceable without standing proud of it.
    for x in (444.2, 449.8):
        for y in (-14.5, 14.5):
            top = crown + .040
            rings = []
            for radius, lift in ((.42, .002), (.42, .028), (.34, .036), (.20, .020)):
                rings.append([Vector((x + radius * math.cos(math.tau * i / 32),
                                      y + radius * math.sin(math.tau * i / 32), top + lift))
                              for i in range(32)])
            solid(f"R25 | sill strip captive {x:.0f} {y:.0f}", rings,
                  [NICKEL, GRAPHITE], [0, 1, 1], group, caps=True)
    return dict(object=plate.name, module=FLOOR, action="add")


def rail_stops(group):
    rows = []
    for name in RAILS:
        rail = bpy.data.objects[name]
        world = [rail.matrix_world @ v.co for v in rail.data.vertices]
        xs = [p.x for p in world]
        ys = [p.y for p in world]
        zc = max(p.z for p in world)
        centre = (min(ys) + max(ys)) / 2
        half = (max(ys) - min(ys)) / 2
        for end in (min(xs), max(xs)):
            outward = 1 if end == max(xs) else -1
            x0 = end - outward * .1
            x1 = end + outward * 3.4
            if outward < 0:
                x0, x1 = x1, x0
            side = "starboard" if centre > 0 else "port"
            rings = []
            for scale, lift in ((1.0, .02), (1.0, .95), (.88, 1.18)):
                ring = rounded((x0 + x1) / 2, centre, abs(x1 - x0) / 2 * scale,
                               (half + .55) * scale, 1.2)
                rings.append([Vector((x, y, zc + lift)) for x, y in ring])
            stop = solid(f"R25 | {side} seat rail end stop {end:.0f}", rings,
                         [GRAPHITE, NICKEL], [0, 1], group)
            rows.append(dict(object=stop.name, module=SEAT, action="add"))
    return rows


def build():
    if Path(bpy.data.filepath).resolve() != room.CANDIDATE:
        raise ValueError("Open the saved R24 scene")
    group = bpy.data.collections.get("R25 | Service wear and travel stops")
    if group is not None:
        raise ValueError("R25 detail already present")
    group = bpy.data.collections.new("R25 | Service wear and travel stops")
    bpy.context.scene.collection.children.link(group)
    rows = [sill_strip(group)]
    rows.extend(rail_stops(group))
    bpy.context.view_layer.update()
    return rows


if __name__ == "__main__":
    print(build())
