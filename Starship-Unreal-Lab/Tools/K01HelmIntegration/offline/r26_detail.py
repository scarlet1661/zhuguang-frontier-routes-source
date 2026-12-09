"""R26 detail: quarter-turn fasteners on the aft service panels, a cushion welt and wider
handle collars. All parts sit on measured parent faces in the accepted R25 scene."""
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r24_cabin as room

LINERS = ("R24 | port bulkhead liner with service aperture and toe draw",
          "R24 | starboard bulkhead liner with service aperture and toe draw")
CUSHION = "Upholstery | waterfall seat and formed thigh rolls"
PULLS = ("R23 instrument | flight forged pull with keyed overmould",
         "R23 instrument | berth forged pull with keyed overmould")
CHAMPAGNE = "Cabin | champagne anodised retainer"
DARK = "Cabin | compressed shadow seal"
BOXING = "K01 upholstery | dense charcoal boxing"
NICKEL = "K01 quadrant | honed nickel guide bevel"
GRAPHITE = "K01 quadrant | graphite blue cast enamel"
RUBBER = "K01 quadrant | replaceable charcoal rubber"
SHELL = "Cabin | lining, side services and window header"
SEAT = "Pilot station | seat fittings and footwell"
RACK = "R7 | Glare shield and demist"


def solid(name, rings, materials, bands, group, caps=True):
    n = len(rings[0])
    faces, slots = [], []
    for i, band in enumerate(bands):
        for j in range(n):
            k = (j + 1) % n
            faces.append((i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j))
            slots.append(band)
    if caps:
        faces.append(tuple(reversed(range(n))))
        slots.append(bands[0])
        faces.append(tuple(range((len(rings) - 1) * n, len(rings) * n)))
        slots.append(bands[-1])
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([p for ring in rings for p in ring], [], faces)
    for finish in materials:
        mesh.materials.append(bpy.data.materials[finish])
    mesh.polygons.foreach_set("material_index", slots)
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        if caps and any(not e.is_manifold for e in bm.edges):
            raise ValueError(("Open R26 pressing", name))
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
    finally:
        bm.free()
    mesh.update()
    for poly in mesh.polygons:
        poly.use_smooth = len(poly.vertices) == 4
    mesh.set_sharp_from_angle(angle=math.radians(40))
    obj = bpy.data.objects.new(name, mesh)
    group.objects.link(obj)
    return obj


def quarter_turn(center, axis, name, group):
    """Sunk collar, raised slotted head. axis points out of the panel."""
    u = axis.cross(Vector((0, 0, 1)))
    if u.length < 1e-4:
        u = axis.cross(Vector((0, 1, 0)))
    u.normalize()
    v = axis.cross(u).normalized()
    rings = []
    for radius, lift, sides in ((0.86, -0.06, 48), (0.86, 0.015, 48), (0.78, 0.045, 48),
                                (0.56, 0.045, 48), (0.54, 0.075, 48), (0.30, 0.085, 48),
                                (0.28, 0.020, 48)):
        ring = []
        for i in range(sides):
            a = math.tau * i / sides
            ring.append(center + axis * lift + u * (radius * math.cos(a)) + v * (radius * math.sin(a)))
        rings.append(ring)
    obj = solid(name, rings, [CHAMPAGNE, DARK], [0, 0, 1, 1, 0, 1], group, caps=False)
    # A real straight slot through the head, cut in with its own dark floor.
    bar = []
    for lift, half, thick in ((0.070, 0.34, 0.075), (0.095, 0.34, 0.075)):
        bar.append([center + axis * lift + u * x + v * y
                    for x, y in ((-half, -thick), (half, -thick), (half, thick), (-half, thick))])
    solid(name + " slot", bar, [DARK], [0], group, caps=True)
    return obj


def bulkhead_fasteners(group):
    rows = []
    for name in LINERS:
        liner = bpy.data.objects[name]
        sign = 1 if "port" in name else -1
        for tag, y, z in (("upper inboard", 105.5, 168.5), ("upper outboard", 196.5, 168.5),
                          ("lower inboard", 105.5, 93.5), ("lower outboard", 196.5, 93.5)):
            yy = sign * y
            hit, point, normal, _ = liner.ray_cast(Vector((470, yy, z)), Vector((-1, 0, 0)))
            if not hit:
                raise ValueError(("No liner face for fastener", name, tag))
            surface = liner.matrix_world @ point
            axis = Vector((1, 0, 0))
            obj = quarter_turn(surface + Vector((0.02, 0, 0)), axis,
                               f"R26 | {('port' if sign > 0 else 'starboard')} bulkhead {tag} fastener",
                               group)
            rows.append(dict(object=obj.name, module=SHELL, action="add"))
    return rows


def cushion_welt(group):
    cushion = bpy.data.objects[CUSHION]
    world = [cushion.matrix_world @ v.co for v in cushion.data.vertices]
    ys = [ -26 + 52 * i / 40 for i in range(41)]
    path = []
    for y in ys:
        band = [p for p in world if abs(p.y - y) < 1.4]
        if not band:
            continue
        front = max(band, key=lambda p: p.x)
        path.append(front)
    if len(path) < 30:
        raise ValueError("Cushion front edge not resolved")
    rings = []
    for i, p in enumerate(path):
        t = i / (len(path) - 1)
        taper = min(1., t * 12, (1 - t) * 12)
        radius = 0.30 * (0.35 + 0.65 * taper)
        centre = p + Vector((-0.16, 0, 0.05))
        ring = []
        for k in range(16):
            a = math.tau * k / 16
            ring.append(centre + Vector((0, radius * math.cos(a) * 0.85,
                                         radius * (0.65 + 0.35 * math.sin(a)))))
        rings.append(ring)
    obj = solid("R26 | seat cushion piped front welt", rings, [BOXING], [0] * (len(rings) - 1),
                group, caps=True)
    # The upholstery finish is textured through the tailored cover layer; give the welt its own
    # continuous centimetre coordinates on the seat front plane instead of a stretched default.
    layer = obj.data.uv_layers.new(name="Tailored cover cm")
    for poly in obj.data.polygons:
        for loop in poly.loop_indices:
            vertex = obj.data.vertices[obj.data.loops[loop].vertex_index].co
            layer.data[loop].uv = (vertex.y, vertex.z)
    return dict(object=obj.name, module=SEAT, action="add")


def handle_collars():
    """Widen the existing machined collar band on both extractor pulls (materials only)."""
    rows = []
    for name in PULLS:
        obj = bpy.data.objects[name]
        rings = len(obj.data.vertices) // 40
        if len(obj.data.vertices) % 40 or rings < 20:
            raise ValueError(("Unexpected pull topology", name))
        changed = 0
        for poly in obj.data.polygons:
            ring = min(v for v in poly.vertices) // 40
            t = ring / (rings - 1)
            edge = min(t, 1 - t)
            slot = 0 if edge < .105 else 1 if edge < .255 else 2
            if obj.data.materials[slot].name != [GRAPHITE, NICKEL, RUBBER][slot]:
                raise ValueError(("Unexpected pull finish order", name))
            if poly.material_index != slot:
                poly.material_index = slot
                changed += 1
        obj.data.update()
        rows.append(dict(object=name, module=RACK, action="edit", faces=changed))
    return rows


def build():
    if Path(bpy.data.filepath).resolve() != (room.OUT.parent / "R25/K01-R25.blend").resolve():
        raise ValueError("R26 builds on the accepted R25 scene")
    group = bpy.data.collections.get("R26 | Service fasteners and trim")
    if group is not None:
        raise ValueError("R26 detail already present")
    group = bpy.data.collections.new("R26 | Service fasteners and trim")
    bpy.context.scene.collection.children.link(group)
    rows = bulkhead_fasteners(group)
    rows.append(cushion_welt(group))
    rows.extend(handle_collars())
    bpy.context.view_layer.update()
    return rows


if __name__ == "__main__":
    print(build())
