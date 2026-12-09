"""R27 geometry: three modelled equipment groups on surfaces the survey found bare.

* Port sill plate (faces the pilot): guarded three-toggle switch panel.
* Starboard sill plate: deep-drawn stowage bin holding a crew torch, route notebook and pencil.
* Port aft bulkhead liner beside the door: portable extinguisher in a quick-release bracket.

Every mounting face is measured by ray in the accepted R26 scene. All shells are closed.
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

HARDWARE = "Flight deck | built-in hardware"
REAR = "R9 | Rear cabin liner"
LINER = "R24 | port bulkhead liner with service aperture and toe draw"
DARK = "Binnacle | dark microporous hard anodise"
ALLOY = "Binnacle | bead-blasted cut aluminium"
NICKEL = "K01 quadrant | honed nickel guide bevel"
STAINLESS = "E2 | turned stainless"
STEEL = "Field | directionally brushed clip steel"
IVORY = "E2 | warm ivory infill"
AMBER = "E2 | amber phenolic"
BLACK = "E2 | black anodised alloy"
GLASS = "E2 | unpowered smoked indicator glass"
NITRILE = "E2 | nitrile seals"
POCKET = "Field | deep-drawn grey route pocket"
RAIL = "Cabin | charcoal anodised rail"
FELT = "Side lining | graphite felt"
PAPER = "Field | matt rag paper"
COVER = "Chart wallet | blue grey waxed duck"
BODY = "K01 quadrant | graphite blue cast enamel"
FACE = "K01 service bridge | photographic black instrument face"
GREEN = "K01 service bridge | pale green photoluminescent inlay"
PRINT = "Field | dark graphite print"
PARENTS = {
    "R27 | port sill switch panel": ("Sidewall | folded deck return.006", "Captive stud | flush head.010"),
    "R27 | starboard sill stowage": ("Sidewall | folded deck return.001", "Captive stud | flush head.003"),
    "R27 | door-side extinguisher": (LINER,),
}


class Frame:
    def __init__(self, o, u, v, w):
        self.o, self.u, self.v, self.w = o, u, v, w

    def P(self, a, b, c):
        return self.o + self.u * a + self.v * b + self.w * c


class Part:
    """Several closed shells in one object, each band carrying a named finish."""

    def __init__(self, name, module):
        self.name, self.module = name, module
        self.v, self.f, self.s, self.finishes = [], [], [], []

    def slot(self, finish):
        if finish not in self.finishes:
            if finish not in bpy.data.materials:
                raise ValueError(("Unknown installed finish", finish))
            self.finishes.append(finish)
        return self.finishes.index(finish)

    def loft(self, rings, finish, closed=False):
        n = len(rings[0])
        if any(len(r) != n for r in rings) or n < 3:
            raise ValueError(("Unequal loft rings", self.name))
        base = len(self.v)
        self.v += [tuple(p) for r in rings for p in r]
        bands = len(rings) if closed else len(rings) - 1
        fins = [finish] * bands if isinstance(finish, str) else list(finish)
        if len(fins) != bands:
            raise ValueError(("Finish count differs from band count", self.name, len(fins), bands))
        for i in range(bands):
            k = (i + 1) % len(rings)
            slot = self.slot(fins[i])
            for j in range(n):
                m = (j + 1) % n
                self.f.append((base + i * n + j, base + i * n + m, base + k * n + m, base + k * n + j))
                self.s.append(slot)
        if not closed:
            self.f.append(tuple(base + j for j in reversed(range(n))))
            self.s.append(self.slot(fins[0]))
            self.f.append(tuple(base + (len(rings) - 1) * n + j for j in range(n)))
            self.s.append(self.slot(fins[-1]))

    def box(self, frame, a, b, c, finish):
        self.loft([[frame.P(a[0], b[0], cc), frame.P(a[1], b[0], cc), frame.P(a[1], b[1], cc),
                    frame.P(a[0], b[1], cc)] for cc in c], finish)

    def build(self, group):
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata(self.v, [], self.f)
        for finish in self.finishes:
            mesh.materials.append(bpy.data.materials[finish])
        mesh.polygons.foreach_set("material_index", self.s)
        bm = bmesh.new()
        try:
            bm.from_mesh(mesh)
            if any(not e.is_manifold for e in bm.edges):
                raise ValueError(("Open R27 shell", self.name))
            bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
            bm.to_mesh(mesh)
        finally:
            bm.free()
        mesh.update()
        for poly in mesh.polygons:
            poly.use_smooth = len(poly.vertices) == 4
        mesh.set_sharp_from_angle(angle=math.radians(38))
        obj = bpy.data.objects.new(self.name, mesh)
        group.objects.link(obj)
        return dict(object=self.name, module=self.module, action="add")


def circle(centre, e1, e2, radius, sides, flute=0.0):
    return [centre + (e1 * math.cos(math.tau * i / sides) + e2 * math.sin(math.tau * i / sides))
            * (radius * (1 - flute * (i % 2))) for i in range(sides)]


def rrect(hw, hh, r, seg=4, cx=0.0, cy=0.0):
    pts = []
    for x, y, start in ((hw - r, hh - r, 0), (-hw + r, hh - r, 90), (-hw + r, -hh + r, 180),
                        (hw - r, -hh + r, 270)):
        for i in range(seg + 1):
            a = math.radians(start + 90 * i / seg)
            pts.append((cx + x + r * math.cos(a), cy + y + r * math.sin(a)))
    return pts


def turned(part, origin, axis, e1, e2, profile, sides, finish, flutes=()):
    """Loft circles along an axis; profile rows are (distance, radius)."""
    part.loft([circle(origin + axis * s, e1, e2, r, sides, 0.05 if i in flutes else 0.0)
               for i, (s, r) in enumerate(profile)], finish)


def arc_bar(part, origin, axis, e1, e2, a0, a1, r0, r1, h0, h1, steps, finish):
    rings = []
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        d = e1 * math.cos(a) + e2 * math.sin(a)
        rings.append([origin + axis * h0 + d * r0, origin + axis * h0 + d * r1,
                      origin + axis * h1 + d * r1, origin + axis * h1 + d * r0])
    part.loft(rings, finish)


def strap(part, frame, path, thickness, c0, c1, finish):
    """Flat bar following a path in the frame's a-b plane, spanning c0..c1."""
    rings = []
    for i, (a, b) in enumerate(path):
        pa, pb = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
        t = Vector((pb[0] - pa[0], pb[1] - pa[1])).normalized()
        na, nb = -t.y * thickness / 2, t.x * thickness / 2
        rings.append([frame.P(a - na, b - nb, c0), frame.P(a + na, b + nb, c0),
                      frame.P(a + na, b + nb, c1), frame.P(a - na, b - nb, c1)])
    part.loft(rings, finish)


def screw(part, frame, a, b, c0, radius=0.42):
    centre = frame.P(a, b, 0)
    part.loft([circle(centre + frame.w * (c0 + lift), frame.u, frame.v, radius * k, 14)
               for k, lift in ((1, -0.05), (1, 0.07), (0.8, 0.12), (0.42, 0.12), (0.36, 0.04))],
              [NICKEL, NICKEL, NICKEL, DARK])


def sill_frame(sign):
    """Frame on the pilot-facing sill plate: u along the plate, v up it, w toward the pilot."""
    scene, graph = bpy.context.scene, bpy.context.evaluated_depsgraph_get()
    marks = []
    for x in (736.0, 768.0):
        column = []
        for step in range(900, 1250, 5):
            hit, p, n, _, obj, _ = scene.ray_cast(graph, Vector((x, sign * 150, step / 10)),
                                                  Vector((0, sign, 0)), distance=60)
            if hit and obj.name.startswith("Sidewall | folded deck return") and abs(n.z) < 0.05:
                column.append((p.copy(), n.copy(), obj.name))
        if len(column) < 22:
            raise ValueError(("Sill plate not found", sign, x, len(column)))
        lo, hi = column[0][0], column[-1][0]
        if hi.z - lo.z > (len(column) - 1) * 0.5 + 0.01:
            raise ValueError(("Sill plate is interrupted", sign, x))
        marks.append(((lo + hi) / 2, column[0][1], hi.z - lo.z, column[0][2]))
    (pa, n, height, name), (pb, _, _, other) = marks
    if name != other:
        raise ValueError("Sill marks are on different plates")
    w = n if n.y * sign < 0 else -n
    u = (pb - pa).normalized()
    if abs(u.dot(w)) > 0.004:
        raise ValueError(("Sill plate is not planar", u.dot(w)))
    v = w.cross(u).normalized()
    if v.z < 0:
        v = -v
    return Frame((pa + pb) / 2, u, v, w), height, name


def switch_panel(group):
    frame, height, plate = sill_frame(1)
    if height < 11.5 or plate != PARENTS["R27 | port sill switch panel"][0]:
        raise ValueError(("Unexpected port sill plate", plate, height))
    tag = "R27 | port sill switch panel | "
    frame.o = frame.o - frame.u * 12.0  # clear of the plate's own captive stud
    u, v, w = frame.u, frame.v, frame.w
    carrier = Part(tag + "bevelled carrier plate", HARDWARE)
    carrier.loft([[frame.P(a, b, c) for a, b in rrect(10 - d, 4.2 - d, 0.8 - d / 2)]
                  for c, d in ((0, 0), (0.28, 0), (0.38, 0.12))], DARK)
    screws = Part(tag + "captive panel screws", HARDWARE)
    for a in (-8.9, 8.9):
        for b in (-3.35, 3.35):
            screw(screws, frame, a, b, 0.38)
    toggles = Part(tag + "hex bushings and bat levers", HARDWARE)
    for a, tilt in ((-5.4, 22), (0.0, 22), (5.4, -22)):
        base = frame.P(a, 0.6, 0)
        turned(toggles, base, w, u, v, ((0.30, 0.66), (0.62, 0.66), (0.69, 0.57)), 6, ALLOY)
        turned(toggles, base, w, u, v, ((0.60, 0.36), (0.94, 0.36)), 14, STAINLESS)
        d = w * math.cos(math.radians(tilt)) + v * math.sin(math.radians(tilt))
        turned(toggles, base + w * 0.9, d, u, d.cross(u),
               ((-0.15, 0.19), (0.5, 0.19), (1.5, 0.26), (1.95, 0.30), (2.12, 0.24), (2.18, 0.12)),
               12, STAINLESS)
    guards = Part(tag + "wire switch guards", HARDWARE)
    path = [(-1.5, 0.3), (-1.5, 1.0), (-1.5, 1.6)]
    path += [(0.6 + 2.1 * math.cos(math.radians(180 - 15 * i)), 1.6 + 1.25 * math.sin(math.radians(15 * i)))
             for i in range(1, 12)]
    path += [(2.7, 1.6), (2.7, 1.0), (2.7, 0.3)]
    for a in (-8.1, -2.7, 2.7, 8.1):
        rings = []
        for i, (b, c) in enumerate(path):
            pb, pc = path[max(i - 1, 0)], path[min(i + 1, len(path) - 1)]
            t = (v * (pc[0] - pb[0]) + w * (pc[1] - pb[1])).normalized()
            rings.append(circle(frame.P(a, b, c), u, t.cross(u), 0.15, 8))
        guards.loft(rings, STEEL)
    placards = Part(tag + "engraved function placards", HARDWARE)
    for a in (-5.4, 0.0, 5.4):
        placards.loft([[frame.P(x, y, c) for x, y in rrect(1.7 - d, 0.55 - d, 0.12, 2, a, -2.75)]
                       for c, d in ((0.34, 0), (0.42, 0), (0.45, 0.04))], IVORY)
    return [p.build(group) for p in (carrier, screws, toggles, guards, placards)]


def stowage(group):
    frame, height, plate = sill_frame(-1)
    if height < 11.5 or plate != PARENTS["R27 | starboard sill stowage"][0]:
        raise ValueError(("Unexpected starboard sill plate", plate, height))
    tag = "R27 | starboard sill stowage | "
    frame.o = frame.o - frame.u * 13.2  # clear of the plate's own captive stud
    u, v, w = frame.u, frame.v, frame.w

    def outline(inset, b):
        r = max(0.15, 1.0 - inset)
        return [frame.P(a, b, max(0.0, 2.1 + c)) for a, c in rrect(12 - inset, 2.1 - inset, r)]

    bin_ = Part(tag + "deep-drawn bin with rolled lip and felt liner", HARDWARE)
    bin_.loft([outline(0.45, -4.1), outline(0, -3.65), outline(0, 3.55), outline(-0.18, 3.8),
               outline(-0.18, 4.1), outline(0.3, 4.1), outline(0.3, 3.4), outline(0.3, -3.4)],
              [POCKET, POCKET, RAIL, RAIL, RAIL, FELT, FELT])
    ears = Part(tag + "mounting ears and screws", HARDWARE)
    for a in (-8.6, 8.6):
        ears.loft([[frame.P(x, y, c) for x, y in rrect(1.15 - d, 1.05 - d, 0.4, 3, a, 5.0)]
                   for c, d in ((0, 0), (0.24, 0), (0.3, 0.06))], DARK)
        screw(ears, frame, a, 5.25, 0.3, 0.36)
    label = Part(tag + "contents label frame", HARDWARE)
    label.loft([[frame.P(x, y, c) for x, y in rrect(3.4, 1.25, 0.25, 3, 5.2, -0.4)]
                for c in (4.15, 4.32)], DARK)
    label.loft([[frame.P(x, y, c) for x, y in rrect(3.0, 0.85, 0.15, 3, 5.2, -0.4)]
                for c in (4.30, 4.36)], IVORY)
    torch = Part(tag + "crew torch with knurled grip", HARDWARE)
    lean = math.radians(8)
    axis = (v * math.cos(lean) + u * math.sin(lean)).normalized()
    foot = frame.P(-6.3, -3.38, 2.1)
    turned(torch, foot, axis, w, axis.cross(w),
           ((0, 1.0), (0.12, 1.28), (1.2, 1.3), (1.32, 1.42), (8.4, 1.42), (8.52, 1.3), (10.5, 1.3),
            (11.9, 1.92), (14.1, 2.0), (14.4, 1.9), (14.4, 1.62), (14.05, 1.6), (14.04, 1.55)),
           48, [BLACK] * 8 + [ALLOY, ALLOY, ALLOY, GLASS], flutes=(3, 4))
    button = foot + axis * 9.5
    turned(torch, button, w, axis, axis.cross(w), ((1.2, 0.42), (1.42, 0.42), (1.5, 0.3), (1.53, 0.12)),
           14, AMBER)
    book = Part(tag + "route notebook", HARDWARE)
    book.box(frame, (2.0, 10.05), (-3.36, 5.45), (1.05, 2.15), PAPER)
    book.box(frame, (1.75, 10.2), (-3.38, 5.6), (0.9, 1.05), COVER)
    book.box(frame, (1.75, 10.2), (-3.38, 5.6), (2.15, 2.3), COVER)
    book.box(frame, (1.75, 2.0), (-3.38, 5.6), (1.05, 2.15), COVER)
    pencil = Part(tag + "pencil with ferrule", HARDWARE)
    tilt = math.radians(5)
    line = (v * math.cos(tilt) - u * math.sin(tilt)).normalized()
    turned(pencil, frame.P(10.95, -3.38, 2.95), line, w, line.cross(w),
           ((0, 0.2), (0.6, 0.34), (11.2, 0.34), (11.2, 0.37), (12.0, 0.37), (12.0, 0.33), (12.8, 0.33),
            (12.9, 0.24)), 8, [AMBER, AMBER, ALLOY, ALLOY, ALLOY, NITRILE, NITRILE])
    return [p.build(group) for p in (bin_, ears, label, torch, book, pencil)]


def extinguisher(group):
    scene, graph = bpy.context.scene, bpy.context.evaluated_depsgraph_get()
    faces = []
    for y, z in ((150, 199), (146.4, 186), (153.6, 186), (146.4, 208), (153.6, 208)):
        hit, p, n, _, obj, _ = scene.ray_cast(graph, Vector((520, y, z)), Vector((-1, 0, 0)), distance=120)
        if not hit or obj.name != LINER or n.x < 0.999:
            raise ValueError(("Bulkhead liner face not found", y, z))
        faces.append(p.x)
    if max(faces) - min(faces) > 0.01:
        raise ValueError("Bracket zone on the liner is not flat")
    frame = Frame(Vector((faces[0], 150, 199)), Vector((0, 1, 0)), Vector((0, 0, 1)), Vector((1, 0, 0)))
    tag = "R27 | door-side extinguisher | "
    u, v, w = frame.u, frame.v, frame.w
    centre = 5.15
    axis0 = frame.P(0, 0, centre)
    bracket = Part(tag + "bracket backplate, foot shelf and screws", REAR)
    bracket.loft([[frame.P(a, b, c) for a, b in rrect(3.7 - d, 12.2 - d, 0.9, 4, 0, -2.4)]
                  for c, d in ((0, 0), (0.3, 0), (0.38, 0.1))], DARK)
    bracket.loft([[frame.P(a, b, c) for a, c in rrect(3.3 - d, 4.8 - d, 1.2, 4, 0, 5.1)]
                  for b, d in ((-13.62, 0.08), (-13.55, 0), (-13.05, 0), (-12.98, 0.08))], DARK)
    bracket.box(frame, (-2.2, 2.2), (-13.0, -12.2), (9.5, 9.85), DARK)
    for a, b in ((-2.75, 8.7), (2.75, 8.7), (-2.75, -11.2), (2.75, -11.2)):
        screw(bracket, frame, a, b, 0.38, 0.38)
    bottle = Part(tag + "steel cylinder with domed shoulder", REAR)
    turned(bottle, axis0, v, w, u,
           ((-13.0, 2.6), (-12.7, 3.5), (-12.2, 4.0), (-11.6, 4.2), (6.0, 4.2), (7.0, 4.02), (7.9, 3.45),
            (8.6, 2.6), (9.05, 1.85), (9.3, 1.55), (10.0, 1.55)), 48, BODY)
    marks = Part(tag + "hazard band and data label", REAR)
    marks.loft([circle(axis0 + v * b, w, u, r, 48)
                for b, r in ((4.2, 4.19), (4.2, 4.245), (5.2, 4.245), (5.2, 4.19))], AMBER, closed=True)
    arc_bar(marks, axis0, v, w, u, -65, 65, 4.19, 4.235, -6.0, 1.2, 14, IVORY)
    arc_bar(marks, axis0, v, w, u, -40, 40, 4.23, 4.25, -0.4, 0.5, 10, PRINT)
    valve = Part(tag + "valve body, gauge and discharge horn", REAR)
    turned(valve, axis0, v, w, u, ((9.9, 1.7), (10.1, 1.9), (12.3, 1.9), (12.5, 1.7)), 10, ALLOY)
    gauge = axis0 + v * 11.2 + w * 1.8
    turned(valve, gauge, w, u, v,
           ((0, 1.0), (0.1, 1.12), (0.5, 1.12), (0.58, 1.0), (0.58, 0.9), (0.46, 0.9), (0.455, 0.86)),
           24, [ALLOY] * 5 + [FACE])
    arc_bar(valve, gauge, w, v, u, -50, 50, 0.5, 0.74, 0.45, 0.475, 8, GREEN)
    turned(valve, axis0 + v * 11.3, u, v, w,
           ((1.6, 0.72), (2.6, 0.72), (2.75, 0.9), (5.2, 1.18), (5.3, 1.08), (5.3, 0.9), (4.6, 0.7)),
           14, BLACK)
    grip = Part(tag + "carry handle, squeeze lever and pull pin", REAR)
    strap(grip, frame, [(-1.5, 12.1), (-4.2, 12.1), (-6.8, 12.1), (-7.6, 11.9), (-8.1, 11.4)], 0.26,
          centre - 0.75, centre + 0.75, BLACK)
    strap(grip, frame, [(-0.3, 12.7), (-1.5, 13.15), (-4.5, 13.73), (-7.4, 14.3), (-8.2, 14.35)], 0.22,
          centre - 0.65, centre + 0.65, ALLOY)
    grip.box(frame, (-1.6, 0.9), (12.4, 13.3), (centre - 0.85, centre + 0.85), ALLOY)
    turned(grip, frame.P(-1.0, 12.85, centre), w, u, v, ((-1.0, 0.11), (1.28, 0.11)), 8, STAINLESS)
    hub = frame.P(-1.0, 11.95, centre + 1.2)
    grip.loft([circle(hub + (u * math.cos(math.tau * i / 24) + v * math.sin(math.tau * i / 24)) * 0.9,
                      u * math.cos(math.tau * i / 24) + v * math.sin(math.tau * i / 24), w, 0.09, 8)
               for i in range(24)], STAINLESS, closed=True)
    grip.box(frame, (-1.35, -0.65), (10.2, 11.12), (centre + 1.16, centre + 1.24), AMBER)
    bands = Part(tag + "rubber saddles and quick-release bands", REAR)
    for b in (-9.0, 2.6):
        bands.box(frame, (-3.0, 3.0), (b - 1.0, b + 1.0), (0.3, 1.6), NITRILE)
        bands.loft([circle(axis0 + v * h, w, u, r, 48)
                    for h, r in ((b - 0.8, 4.2), (b - 0.8, 4.33), (b + 0.8, 4.33), (b + 0.8, 4.2))],
                   STEEL, closed=True)
        arc_bar(bands, axis0, v, w, u, -34, -16, 4.3, 4.85, b - 0.6, b + 0.6, 4, ALLOY)
        arc_bar(bands, axis0, v, w, u, -32, 12, 4.85, 5.02, b - 0.45, b + 0.45, 10, STEEL)
    return [p.build(group) for p in (bracket, bottle, marks, valve, grip, bands)]


def build():
    if Path(bpy.data.filepath).resolve() != (room.OUT.parent / "R26/K01-R26.blend").resolve():
        raise ValueError("R27 builds on the accepted R26 scene")
    if bpy.data.collections.get("R27 | Sill and door-side equipment") is not None:
        raise ValueError("R27 equipment already present")
    group = bpy.data.collections.new("R27 | Sill and door-side equipment")
    bpy.context.scene.collection.children.link(group)
    rows = switch_panel(group) + stowage(group) + extinguisher(group)
    bpy.context.view_layer.update()
    return rows


if __name__ == "__main__":
    print(build())
