"""R32 geometry: the R31 windscreen furniture and deck hardware regenerated on the revised R29b scene,
with the four close-out items after the Shipping client frames of R31, the finish merges, and two
new areas (side fascia below the sill shelves, footwell rear wall).

Close-out
1. Deviation card: the paper now runs under the holder rim on all four sides, so the opening shows a
   whole rectangle from any direction; rim width is equal all round.
2. Map light: retaining ring, a conical reflector bowl and a small domed lens at its bottom.
3. Deck seam strips: same section; the top face carries a stoved-enamel wear face, screw heads dark.
4. Sun visor edge and backing: no finish of the seat upholstery family any more.
Finish merges are the constant table below (each new part only takes finishes that retained parts
of its own module already use, except the two listed in the README).
New
5. Side fascia, port and starboard: kick rail, hem rail, station cap strips, four removable panels,
   a return-air grille and a quarter-turn access door on the lower pressure skin.
6. Footwell rear wall: a harness gland plate with two cables and a saddle clamp on the plain
   starboard panel of the rack.
Every new part gets a box-projected UV layer so mapped finishes have coordinates.

Authoring follows r29_detail.py (Frame / Part, closed shells, finishes already in the scene).
Every mounting face is measured again by ray in the opened R29b scene; nothing that exists is edited.
"""
import json
import math
import os
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
LAB = Path(os.environ.get("K01_LAB", HERE.parents[5] / "Starship-Unreal-Lab"))
FINISH_LIST = LAB / "Automation/Evidence/K01HelmIntegration/native-r25/materials-source.json"
GROUP = "R32 | Windscreen furniture, deck hardware, side fascia and footwell"

SHELL = "Cabin | lining, side services and window header"
HARDWARE = "Flight deck | built-in hardware"

DARK = "Binnacle | dark microporous hard anodise"
ALLOY = "Binnacle | bead-blasted cut aluminium"
NICKEL = "K01 quadrant | honed nickel guide bevel"
STEEL = "Field | directionally brushed clip steel"
IVORY = "E2 | warm ivory infill"
AMBER = "E2 | amber phenolic"
BLACK = "E2 | black anodised alloy"            # Flight deck module only (retained parts use it there)
FACE = "K01 service bridge | photographic black instrument face"
CHAMPAGNE = "Cabin | champagne anodised retainer"
SEAL = "Cabin | compressed shadow seal"
CLOTH = "Cabin | flax grey pin-grain headliner"
CHARCOAL = "Binnacle | warm charcoal anodised aluminium"
FIELDGREY = "Binnacle | field-grey stoved enamel"
GRAPHITE = "K01 quadrant | graphite blue cast enamel"
PAPER = "Field | matt rag paper"
TREAD = "K01 in service | Entry tread bead blasted alloy"
SERVICE = "Cabin | dark olive service panel"
SMOKED = "E2 | unpowered smoked indicator glass"
RAIL = "Cabin | charcoal anodised rail"
ANTHRACITE = "Frame | anthracite anodised aluminium"
NITRILE = "E2 | nitrile seals"
WINDOWTRIM = "Window return | non-reflective moulded windscreen trim"
GRP = "Cabin | warm grey glass-reinforced trim"
EPDM = "Rebate | EPDM"

# What the R31 parts used, and what the same faces use now. Read by r32_cabin.py for the receipt.
MERGED = {
    SHELL: {
        "E2 | black anodised alloy": RAIL,                       # merge table
        "Field | dark phosphated steel": ANTHRACITE,              # merge table
        "K01 seat service | olive harness webbing": WINDOWTRIM,   # merge table names the olive service panel; see README
        "E2 | turned stainless": STEEL,                           # author's call
        "E2 | upholstery binding": WINDOWTRIM,                    # close-out 4
        "K01 upholstery | dense charcoal boxing": WINDOWTRIM,     # close-out 4
        "K01 quadrant | black oxide sleeve": DARK,                # extra: strip screw heads
    },
    HARDWARE: {
        "K01 quadrant | replaceable charcoal rubber": NITRILE,    # merge table
        "Field | dark graphite print": FACE,                      # merge table
        "K01 service bridge | pale green photoluminescent inlay": AMBER,   # extra: lubber line
    },
}
SKIN = "Hull lining | CockpitLowerPressureSkin"
RACK = "Reference rack, pedal shaft and side stations"

RAIL2 = "R24 windscreen | crown rail 2"
CANOPY = "Canopy return | continuous crown pressing"
BOWS = {"port": ("Windshield bow | stepped inner extrusion.001", "Retainer | flush head.008",
                 "Retainer | flush head.015"),
        "starboard": ("Windshield bow | stepped inner extrusion", "Retainer | flush head",
                      "Retainer | flush head.007")}
DECKS = ("Hull lining | CockpitMesh_0756", "Hull lining | CockpitMesh_0757", "Hull lining | CockpitMesh_0758",
         "Hull lining | CockpitMesh_0761", "Entry frame and tread | batch_003_part_00739",
         "Entry frame and tread | batch_003_part_00732", "Entry frame and tread | batch_003_part_00733")
EYE = Vector((725, 0, 187))
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))

MOUNTS = {}    # new part -> the retained surfaces it may touch, filled from the ray measurements
MEASURED = {}  # what the rays found, written into the change list
ALLOWED_FINISHES = None
DECK_TOP = None  # measured in build()


class Frame:
    def __init__(self, o, u, v, w):
        self.o, self.u, self.v, self.w = o, u, v, w

    def P(self, a, b, c):
        return self.o + self.u * a + self.v * b + self.w * c

    def local(self, p):
        d = p - self.o
        return d.dot(self.u), d.dot(self.v), d.dot(self.w)


class Part:
    """Several closed shells in one object, each band carrying a named finish (as in R29)."""

    def __init__(self, name, module, mounts=()):
        self.name, self.module = name, module
        self.v, self.f, self.s, self.finishes = [], [], [], []
        if any(m is None for m in mounts):
            raise ValueError(("Unmeasured mounting surface", name))
        MOUNTS[name] = sorted(mounts)

    def slot(self, finish):
        if finish not in self.finishes:
            if finish not in bpy.data.materials or finish not in ALLOWED_FINISHES:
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
                raise ValueError(("Open R32 shell", self.name))
            bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
            bm.to_mesh(mesh)
        finally:
            bm.free()
        mesh.update()
        for poly in mesh.polygons:
            poly.use_smooth = len(poly.vertices) == 4
        mesh.set_sharp_from_angle(angle=math.radians(38))
        layer = mesh.uv_layers.new(name="UVMap")   # box projection, 25 cm per tile
        for poly in mesh.polygons:
            n = poly.normal
            axis = max(range(3), key=lambda i: abs(n[i]))
            i, j = [k for k in range(3) if k != axis]
            for li in poly.loop_indices:
                co = mesh.vertices[mesh.loops[li].vertex_index].co
                layer.data[li].uv = (co[i] / 25.0, co[j] / 25.0)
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
    part.loft([circle(origin + axis * s, e1, e2, r, sides, 0.06 if i in flutes else 0.0)
               for i, (s, r) in enumerate(profile)], finish)


def arc_bar(part, origin, axis, e1, e2, a0, a1, r0, r1, h0, h1, steps, finish):
    rings = []
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        d = e1 * math.cos(a) + e2 * math.sin(a)
        rings.append([origin + axis * h0 + d * r0, origin + axis * h0 + d * r1,
                      origin + axis * h1 + d * r1, origin + axis * h1 + d * r0])
    part.loft(rings, finish)


def annulus(part, origin, axis, e1, e2, r0, r1, h0, h1, sides, finish):
    rings = []
    for i in range(sides):
        d = e1 * math.cos(math.tau * i / sides) + e2 * math.sin(math.tau * i / sides)
        rings.append([origin + axis * h0 + d * r0, origin + axis * h0 + d * r1,
                      origin + axis * h1 + d * r1, origin + axis * h1 + d * r0])
    part.loft(rings, finish, closed=True)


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


def tube(part, points, radius, sides, finish, ref, closed=False):
    """Round bar swept along a polyline; ref is a direction never parallel to the path."""
    rings, n = [], len(points)
    for i, p in enumerate(points):
        if closed:
            t = (points[(i + 1) % n] - points[(i - 1) % n]).normalized()
        else:
            t = (points[min(i + 1, n - 1)] - points[max(i - 1, 0)]).normalized()
        e1 = (ref - t * ref.dot(t)).normalized()
        rings.append(circle(p, e1, t.cross(e1), radius, sides))
    part.loft(rings, finish, closed=closed)


def screw(part, frame, a, b, c0, radius=0.42, sides=14):
    centre = frame.P(a, b, 0)
    part.loft([circle(centre + frame.w * (c0 + lift), frame.u, frame.v, radius * k, sides)
               for k, lift in ((1, -0.05), (1, 0.07), (0.8, 0.12), (0.42, 0.12), (0.36, 0.04))],
              [NICKEL, NICKEL, NICKEL, DARK])


def pan_screw(part, frame, a, b, top, radius=0.4, sides=6, head=STEEL):
    """Low pan head with a drive recess, cheap enough for a row of panel screws."""
    centre = frame.P(a, b, 0)
    part.loft([circle(centre + frame.w * h, frame.u, frame.v, radius * k, sides)
               for k, h in ((1, top - 0.04), (1, top + 0.1), (0.72, top + 0.16), (0.36, top + 0.16),
                            (0.3, top + 0.05))], [head, head, head, SEAL])


def flush_screw(part, frame, a, b, top, radius=0.34, sides=8, head=STEEL):
    """Countersunk head standing a quarter of a millimetre proud, with a drive recess."""
    centre = frame.P(a, b, 0)
    part.loft([circle(centre + frame.w * h, frame.u, frame.v, radius * k, sides)
               for k, h in ((1, top - 0.04), (1, top + 0.015), (0.84, top + 0.028), (0.46, top + 0.028),
                            (0.40, top - 0.02))], [head, head, head, SEAL])


def quarter_turn(part, frame, a, b, top, radius=0.78, sides=16):
    """The R29 quarter-turn head: sunk collar, raised head, drive well and slot bar."""
    centre = frame.P(a, b, top)
    turned(part, centre, frame.w, frame.u, frame.v,
           ((-0.04, radius), (0.035, radius), (0.065, radius * 0.9), (0.065, radius * 0.65),
            (0.095, radius * 0.63), (0.105, radius * 0.35), (0.04, radius * 0.33)), sides,
           [CHAMPAGNE, CHAMPAGNE, SEAL, SEAL, CHAMPAGNE, SEAL])
    part.box(Frame(centre, frame.u, frame.v, frame.w), (-radius * 0.53, radius * 0.53), (-0.07, 0.07),
             (0.04, 0.112), SEAL)


# ---------------------------------------------------------------- measurement

class Probe:
    def __init__(self):
        self.scene = bpy.context.scene
        self.graph = bpy.context.evaluated_depsgraph_get()

    def ray(self, origin, direction, distance):
        hit, p, n, _, obj, _ = self.scene.ray_cast(self.graph, Vector(origin), Vector(direction).normalized(),
                                                   distance=distance)
        return (obj.name, p.copy(), n.copy()) if hit else (None, None, None)


def centre_of(name):
    obj = bpy.data.objects[name]
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    return sum(pts, Vector()) / 8


def bow_frame(probe, side, t, reach):
    """Frame on the cabin face of a windscreen bow, t retainer pitches below the top retainer.

    u across the face, v down the bow, w off the face into the cabin. reach is the half-length the
    part needs along the bow; the face must be flat over it.
    """
    bow, first, last = BOWS[side]
    top, bottom = centre_of(first), centre_of(last)
    d = (bottom - top).normalized()
    pitch = (bottom - top).length / 7
    guess = Vector((-0.643, 0, -0.766))
    nb = (guess - d * guess.dot(d)).normalized()
    e = d.cross(nb).normalized()
    c = top + d * (pitch * (t + 0.25))   # section taken a quarter pitch down, clear of a retainer head
    scan = []
    for i in range(-20, 21):
        o = c + e * (i * 0.125) + nb * 8
        name, p, n = probe.ray(o, -nb, 16)
        if name == bow:
            scan.append((i * 0.125, 8 - (p - o).length, p, n))
    if not scan:
        raise ValueError(("Bow face not found", side, t))
    best = max(h for _, h, _, _ in scan)
    flat = [row for row in scan if best - row[1] < 0.03]
    lo, hi = flat[0][0], flat[-1][0]
    if hi - lo < 1.9 or len(flat) != round((hi - lo) / 0.125) + 1:
        raise ValueError(("Bow face is narrower than the foot", side, t, lo, hi))
    mid = min(flat, key=lambda row: abs(row[0] - (lo + hi) / 2))
    w = mid[3] if mid[3].dot(nb) > 0 else -mid[3]
    v = (d - w * d.dot(w)).normalized()
    u = v.cross(w).normalized()
    frame = Frame(mid[2] - v * (pitch * 0.25), u, v, w)
    for b in (-reach, -reach / 2, reach / 2, reach):
        for a in (-0.8, 0.0, 0.8):
            name, p, n = probe.ray(frame.P(a, b, 6), -w, 12)
            if name != bow or abs(frame.local(p)[2]) > 0.03:
                raise ValueError(("Bow face is not flat under the foot", side, t, a, b, name))
    MEASURED[f"{side} bow face t={t}"] = dict(
        surface=bow, origin=[round(x, 3) for x in frame.o], normal=[round(x, 4) for x in w],
        flatWidthCm=round(hi - lo + 0.125, 3), retainerPitchCm=round(pitch, 3))
    return frame, pitch, bow


def rail_frame(probe, y0):
    """Frame on the flat face of the crown rail: u along the rail, v down the slope, w into the cabin."""
    guess = Vector((-0.59, 0, -0.81)).normalized()
    slope = Vector((0.81, 0, -0.59)).normalized()
    base = Vector((796.6, y0, 249.1))
    hits = []
    for da, dy in ((0, 0), (-1.2, 0), (1.2, 0), (0, -2.0), (0, 2.0), (-1.2, 2.0), (1.2, -2.0), (-1.2, -2.0),
                   (1.2, 2.0)):
        o = base + slope * da + Y * dy + guess * 6
        name, p, n = probe.ray(o, -guess, 14)
        if name != RAIL2 or n.dot(guess) < 0.999:
            raise ValueError(("Crown rail face not found", y0, da, dy, name))
        hits.append((p, 6 - (p - o).length, n))
    if max(h for _, h, _ in hits) - min(h for _, h, _ in hits) > 0.01:
        raise ValueError(("Crown rail face is not flat here (fastener head?)", y0))
    n = hits[0][2]
    s = Vector((-n.z, 0, n.x)).normalized()
    MEASURED[f"crown rail face y={y0}"] = dict(surface=RAIL2, origin=[round(x, 3) for x in hits[0][0]],
                                               normal=[round(x, 4) for x in n])
    return Frame(hits[0][0].copy(), Y.copy(), s, n.copy())


def deck_names(probe, x, y):
    name, p, _ = probe.ray((x, y, 6.0), -Z, 12)
    return name, (p.z if p else None)


def deck_patch(probe, cx, cy, hx, hy, label):
    """A clear, level piece of one deck panel; returns its frame and the panel name."""
    names, heights = set(), []
    for i in range(-4, 5):
        for j in range(-4, 5):
            name, z = deck_names(probe, cx + hx * i / 4, cy + hy * j / 4)
            names.add(name)
            heights.append(z if z is not None else -99)
    if len(names) != 1 or next(iter(names)) not in DECKS or max(heights) - min(heights) > 0.005:
        raise ValueError(("Deck patch is not one clear panel", label, sorted(map(str, names))))
    panel = next(iter(names))
    MEASURED[label] = dict(surface=panel, centre=[cx, cy], topZ=round(heights[0], 4))
    return Frame(Vector((cx, cy, heights[0])), X.copy(), Y.copy(), Z.copy()), panel


# ---------------------------------------------------------------- windscreen

def sun_visor(group, probe):
    tag = "R32 | sun visor | "
    zc = {}
    for x in (762.5, 764, 766, 768, 772, 776, 780, 784, 787.6, 788):
        for y in (-23, 0, 23):
            name, p, _ = probe.ray((x, y, 215), Z, 60)
            if name != CANOPY:
                raise ValueError(("Something hangs below the canopy return where the visor stows", x, y, name))
            zc[(x, y)] = p.z
        if max(zc[(x, y)] for y in (-23, 0, 23)) - min(zc[(x, y)] for y in (-23, 0, 23)) > 0.01:
            raise ValueError(("Canopy return is not straight across the visor", x))
    m = (zc[(788, 0)] - zc[(764, 0)]) / 24
    aft = Vector((-1, 0, -m)).normalized()           # down the stowed panel, toward the pilot
    up = Vector((-m, 0, 1)).normalized()             # off the panel toward the canopy
    hinge = Vector((787.6, 0, zc[(787.6, 0)])) - up * 2.1
    for x in (762.5, 764, 766, 768, 772, 776, 780, 784, 788):
        gap = (Vector((x, 0, zc[(x, 0)])) - hinge).dot(up)
        if gap < 1.9:
            raise ValueError(("Stowed visor would touch the canopy return", x, gap))
    chord, half, width = 26.0, 0.56, 23.0
    slab = Frame(hinge, aft, up, Y.copy())
    mid = chord / 2 + 0.2

    panel = Part(tag + "quilted visor panel with bound edge, hinge tube and pull tab", SHELL)
    outline = rrect(chord / 2 - 0.3, width - 0.3, 2.3, 5)
    panel.loft([[slab.P(mid + a, b, c) for a, c in outline] for b in (-0.28, 0.28)], WINDOWTRIM)   # backing board
    for da in (-6.2, 6.2):                                 # four stuffed pads; the gaps are the seams
        for dc in (-11.45, 11.45):
            panel.loft([[slab.P(mid + da + a, b, dc + c)
                         for a, c in rrect(5.75 - d, 10.55 - d, max(1.5 - d, 0.4), 4)]
                        for b, d in ((-half, 0.5), (-0.42, 0.12), (-0.2, 0), (0.2, 0), (0.42, 0.12), (half, 0.5))],
                       CLOTH)
    # Bound edge, backing and pull tab in the moulded windscreen trim finish (not a seat cloth: the
    # exporter demands the seat pattern UV layer for every "K01 upholstery |" finish).
    tube(panel, [slab.P(mid + a, 0, c) for a, c in outline], 0.5, 8, WINDOWTRIM, up, closed=True)
    turned(panel, hinge - Y * 20.0, Y, aft, up, ((0, 0.42), (0.12, 0.52), (39.88, 0.52), (40, 0.42)), 16,
           CHARCOAL)
    panel.box(slab, (chord - 2.4, chord + 1.7), (-half - 0.16, -half + 0.06), (-15.1, -12.9), WINDOWTRIM)
    panel.box(slab, (chord - 2.1, chord - 1.2), (-half - 0.22, -half + 0.06), (-15.3, -12.7), RAIL)

    rows = [panel]
    for side, y0 in (("port", 11.0), ("starboard", -11.0)):
        frame = rail_frame(probe, y0)
        inboard = -1 if y0 > 0 else 1
        pivot = frame.P(0, -0.2, 2.5)
        carriage = Part(tag + side + " slide carriage with friction knob", SHELL, (RAIL2,))
        carriage.loft([[frame.P(a, b, c) for a, b in rrect(2.2 - d, 1.45 - d, 0.35)]
                       for c, d in ((-0.03, 0), (0.75, 0), (0.9, 0.15))], DARK)
        carriage.box(frame, (-2.2, 2.2), (-2.5, -1.35), (-0.45, 0.6), DARK)   # hook over the upper rail edge
        carriage.box(frame, (-2.2, 2.2), (1.35, 2.0), (-0.3, 0.6), DARK)      # lip on the lower rail edge
        carriage.box(frame, (-0.5, 0.5), (-1.0, 0.6), (0.8, 2.3), DARK)       # pivot lug
        turned(carriage, pivot - Y * 0.5, Y, frame.v, frame.w, ((0, 0.8), (1.0, 0.8)), 20, DARK)
        turned(carriage, pivot, Y * -inboard, frame.v, frame.w,
               ((0.5, 0.45), (0.6, 0.92), (1.2, 0.92), (1.3, 0.7)), 20, RAIL, flutes=(1, 2))
        turned(carriage, pivot, Y * inboard, frame.v, frame.w, ((0.5, 0.3), (1.15, 0.3), (1.2, 0.22)), 12,
               STEEL)
        turned(carriage, frame.P(1.35 * -inboard, 0.0, 0), frame.w, frame.u, frame.v,
               ((0.85, 0.42), (0.95, 0.56), (1.45, 0.56), (1.55, 0.42)), 16, RAIL, flutes=(1, 2))

        arm = Part(tag + side + " stowing arm", SHELL)
        plane = Frame(Vector((frame.o.x, y0, frame.o.z)), frame.v, frame.w, Y.copy())
        end = hinge + Y * y0
        a1, b1, _ = plane.local(end)
        a0, b0 = -0.2, 2.5
        c0, c1 = sorted((inboard * 0.55, inboard * 0.95))
        strap(arm, plane, [(a0, b0), ((a0 + a1) / 2, (b0 + b1) / 2), (a1, b1)], 1.3, c0, c1, CHARCOAL)
        for a, b in ((a0, b0), (a1, b1)):
            turned(arm, plane.P(a, b, c0 - 0.03), Y, frame.v, frame.w, ((0, 0.85), (c1 - c0 + 0.06, 0.85)), 20,
                   CHARCOAL)
        rows += [carriage, arm]

    edge = hinge + aft * (chord + 0.2)                # aft edge of the stowed panel, on its centre plane
    name, p, n = probe.ray((edge.x + 2.5, 0, 215), Z, 60)
    if name != CANOPY:
        raise ValueError("Canopy return not found for the stow clip")
    n = n if n.z < 0 else -n
    seat = Frame(p.copy(), Y.copy(), Vector((-n.z, 0, n.x)).normalized(), n.copy())
    clip = Part(tag + "canopy stow clip", SHELL, (CANOPY,))
    clip.loft([[seat.P(a, b, c) for a, b in rrect(1.1 - d, 1.0 - d, 0.3)]
               for c, d in ((-0.08, 0), (0.22, 0), (0.3, 0.08))], FIELDGREY)
    screw(clip, seat, 0.0, 0.3, 0.3, 0.26, 12)
    leaf = Frame(edge.copy(), aft, up, Y.copy())
    drop = leaf.local(p)[1]                            # canopy height above the panel plane at the clip
    strap(clip, leaf, [(-3.5, drop - 0.2), (-1.6, drop - 0.22), (-0.2, drop - 0.5), (0.55, 0.9), (0.78, 0.0),
                       (0.5, -0.66), (-0.3, -0.76), (-1.3, -0.74)], 0.12, -0.8, 0.8, FIELDGREY)
    MEASURED["sun visor stow"] = dict(surface=CANOPY, canopySlope=round(m, 4), hinge=[round(x, 3) for x in hinge],
                                      aftEdge=[round(x, 3) for x in edge], canopyGapCm=2.1 - half)
    return [p_.build(group) for p_ in rows + [clip]]


def saddle(part, frame, half_length, boss, finish=ALLOY):
    """Bolted foot on the narrow bow face with a turned boss; sunk 0.4 mm into the face."""
    part.loft([[frame.P(a, b, c) for a, b in rrect(1.0 - d, half_length - d, 0.45)]
               for c, d in ((-0.04, 0), (0.3, 0), (0.4, 0.1))], finish)
    for b in (-half_length + 0.75, half_length - 0.75):
        screw(part, frame, 0.0, b, 0.4, 0.3, 12)
    turned(part, frame.o, frame.w, frame.u, frame.v, boss, 20, finish)


def compass(group, probe):
    frame, _, bow = bow_frame(probe, "port", 1.5, 3.2)
    tag = "R32 | standby compass | "
    foot = Part(tag + "bow saddle, pedestal and screws", HARDWARE, (bow,))
    saddle(foot, frame, 3.2, ((0.3, 0.9), (1.1, 0.72), (1.9, 0.72)))
    centre = frame.P(0, 0, 4.4)
    q = (EYE - centre).normalized()                    # the card window faces the seated eye
    e1 = Z.cross(q).normalized()
    e2 = q.cross(e1).normalized()
    case = Part(tag + "liquid case, bezel and card", HARDWARE)
    turned(case, centre, q, e1, e2,
           ((-3.4, 0.6), (-3.2, 1.6), (-2.6, 2.5), (-1.6, 2.9), (1.6, 2.9), (1.75, 3.15), (2.35, 3.15),
            (2.45, 3.0), (2.45, 2.55), (2.05, 2.55), (2.0, 2.5)), 32,
           [DARK, DARK, DARK, DARK, BLACK, BLACK, BLACK, BLACK, FACE, FACE])
    window = Frame(centre + q * 2.0, e1, e2, q)
    case.box(window, (-2.1, 2.1), (-0.55, 0.55), (-0.02, 0.06), IVORY)
    for i in range(9):
        a = -1.8 + 0.45 * i
        case.box(window, (a - 0.04, a + 0.04), (-0.55, 0.15 if i % 2 == 0 else -0.15), (0.05, 0.078), FACE)
    case.box(window, (-0.04, 0.04), (-1.0, 1.0), (0.07, 0.1), AMBER)                # lubber line
    under = Part(tag + "compensator box and blank deviation card holder", HARDWARE)
    under.box(window, (-1.3, 1.3), (-3.9, -2.7), (-3.2, -0.4), DARK)
    for a in (-0.6, 0.6):
        screw(under, Frame(window.P(0, -3.3, 0), e1, e2, q), a, 0.0, -0.4, 0.3, 12)
    # Card holder. R31 left a 0.5 mm strip of dark back plate between paper and rim and a rim standing
    # 1.1 mm over the paper, so an oblique view cut the paper into a skewed patch. Now the paper runs
    # 1.5 mm under the rim on every side (the opening can only show paper), the rim stands 0.6 mm over
    # it, all four rim bars are 3 mm wide and mitre-free (two full-width bars, two between them), and
    # the hanger joins the top bar behind the rim face instead of level with it.
    hw, top, bottom, bar = 1.9, -4.25, -7.05, 0.3
    back, face, rim = -1.44, -1.34, -1.28
    under.box(window, (-0.4, 0.4), (top - 0.05, -3.8), (-1.6, back + 0.04), DARK)   # hanger from the box
    under.box(window, (-hw, hw), (bottom, top), (back - 0.08, back), DARK)          # holder back
    under.box(window, (-hw + 0.15, hw - 0.15), (bottom + 0.15, top - 0.15), (back - 0.02, face), PAPER)
    under.box(window, (-hw, hw), (top - bar, top), (back - 0.04, rim), DARK)
    notch = 0.55                                       # thumb notch in the bottom bar: the card shows to its edge
    for a0, a1 in ((-hw, -notch), (notch, hw)):
        under.box(window, (a0, a1), (bottom, bottom + bar), (back - 0.04, rim), DARK)
    under.box(window, (-notch - 0.05, notch + 0.05), (bottom + 0.04, bottom + bar + 0.05), (back - 0.02, face), PAPER)
    for a0 in (-hw, hw - bar):
        under.box(window, (a0, a0 + bar), (bottom + bar - 0.02, top - bar + 0.02), (back - 0.04, rim), DARK)
    MEASURED["deviation card"] = dict(openingCm=[round(2 * (hw - bar), 2), round(top - bottom - 2 * bar, 2)],
                                      rimWidthCm=bar, rimAbovePaperCm=round(rim - face, 3),
                                      paperUnderRimCm=0.15, faces="seated eye " + str(list(EYE)),
                                      centre=[round(v, 3) for v in window.P(0, (top + bottom) / 2, face)])
    return [p.build(group) for p in (foot, case, under)]


def map_light(group, probe):
    frame, _, bow = bow_frame(probe, "starboard", 1.5, 2.9)
    tag = "R32 | starboard bow map light | "
    foot = Part(tag + "bow saddle, socket and screws", HARDWARE, (bow,))
    saddle(foot, frame, 2.9, ((0.3, 1.0), (0.8, 1.25), (1.5, 1.25), (1.7, 1.05)))
    ball = frame.P(0, 0, 1.9)
    g = (Vector((722, -12, 105)) - ball).normalized()   # aimed at the chart on the pilot's knee
    e1 = Z.cross(g).normalized()
    e2 = g.cross(e1).normalized()
    head = Part(tag + "eyeball, fluted barrel and lens", HARDWARE)
    # Front of the barrel: threaded retaining ring (nickel, standing 0.6 mm proud), a conical reflector
    # bowl 6.5 mm deep, and a domed lens 10 mm across at its bottom. R31 had one flat 17 mm disc.
    turned(head, ball, g, e1, e2,
           ((-1.1, 0.3), (-0.8, 0.85), (0.0, 1.15), (0.7, 0.95), (0.9, 0.95), (0.9, 1.05), (2.6, 1.05),
            (2.7, 1.2), (3.3, 1.2), (3.4, 1.12), (3.47, 1.1), (3.47, 0.84), (3.4, 0.8),
            (2.8, 0.48), (2.85, 0.4), (2.92, 0.25), (2.95, 0.1)), 24,
           [BLACK, BLACK, BLACK, BLACK, DARK, DARK, DARK, DARK, DARK, NICKEL, NICKEL, NICKEL, NICKEL,
            SMOKED, SMOKED, SMOKED], flutes=(7, 8))
    for k in (0, 1):                                    # two pin-spanner holes in the ring face
        spot = ball + g * 3.47 + (e1 if k == 0 else -e1) * 0.97
        turned(head, spot, g, e1, e2, ((-0.06, 0.08), (0.004, 0.08)), 6, DARK)
    lens = ball + g * 2.9
    MEASURED["map light front"] = dict(ringFaceCm=[1.68, 2.2], bowlMouthCm=1.6, bowlDepthCm=0.6, lensCm=0.96,
                                       emission="none", lensCentre=[round(v, 3) for v in lens],
                                       closeViewEye=[round(v, 3) for v in lens + (g * 0.92 + e1 * 0.3 + e2 * 0.25).normalized() * 26])
    turned(head, ball + g * 1.75, e1, g, e2, ((0.95, 0.3), (1.28, 0.3), (1.36, 0.2)), 10, AMBER)
    return [p.build(group) for p in (foot, head)]


def grab_handle(group, probe, side):
    frame, pitch, bow = bow_frame(probe, side, 4.0, 12.3)
    tag = f"R32 | {side} bow grab handle | "
    half, rise, fillet = pitch / 2, 4.8, 1.5
    feet = Part(tag + "bolted feet", HARDWARE, (bow,))
    for b0 in (-half, half):
        saddle(feet, Frame(frame.P(0, b0, 0), frame.u, frame.v, frame.w), 2.5,
               ((0.3, 0.95), (0.9, 0.86), (1.5, 0.8)), GRAPHITE)
    bar = Part(tag + "bar and ribbed grip", HARDWARE)
    path = [(-half, 0.5), (-half, rise - fillet)]
    path += [(-half + fillet - fillet * math.cos(math.radians(15 * i)),
              rise - fillet + fillet * math.sin(math.radians(15 * i))) for i in range(1, 7)]
    path += [(-b, c) for b, c in reversed(path)]
    tube(bar, [frame.P(0, b, c) for b, c in path], 0.8, 12, GRAPHITE, frame.u)
    profile = [(-5.6, 0.8), (-5.45, 0.98)]
    for i in range(6):
        b = -4.9 + i * 1.7
        profile += [(b, 0.98), (b + 0.14, 0.9), (b + 0.56, 0.9), (b + 0.7, 0.98)]
    profile += [(5.45, 0.98), (5.6, 0.8)]
    turned(bar, frame.P(0, 0, rise), frame.v, frame.u, frame.w, profile, 12, NITRILE)
    MEASURED[f"{side} bow grab handle"] = dict(handClearanceCm=round(rise - 0.98, 2), centresCm=round(pitch, 3),
                                               bridgesRetainer=BOWS[side][1].split(".")[0] + " #4")
    return [p.build(group) for p in (feet, bar)]


# ---------------------------------------------------------------- deck

def free_runs(probe, along, fixed, lo, hi, half_width):
    """Lengths of a panel joint where both shoulders of a strip land on clear deck."""
    runs, start, names, t = [], None, set(), lo
    current = set()
    while t <= hi + 1e-6:
        found = []
        for a in (-half_width, -half_width + 0.3, half_width - 0.3, half_width):
            name, z = deck_names(probe, *((t, fixed + a) if along == "x" else (fixed + a, t)))
            found.append(name if name in DECKS and abs(z - DECK_TOP) < 0.01 else None)
        if all(found):
            if start is None:
                start, current = t, set()
            current |= set(found)
            end = t
        elif start is not None:
            runs.append((start, end, sorted(current)))
            start = None
        t += 0.25
    if start is not None:
        runs.append((start, end, sorted(current)))
    return [(a + 0.6, b - 0.6, n) for a, b, n in runs if b - a >= 14.0]


def seam_strip(group, name, along, fixed, t0, t1, panels, hw):
    part = Part(name, SHELL, panels)
    top = 0.45                                           # R30 was 0.22 with a 23 degree, smoothed chamfer
    section = ((-hw, -0.05), (-hw, 0.12), (-hw + 0.4, top), (hw - 0.4, top), (hw, 0.12), (hw, -0.05))

    def point(t, a, h):
        return Vector((t, fixed + a, DECK_TOP + h)) if along == "x" else Vector((fixed + a, t, DECK_TOP + h))

    k = (hw - 0.4) / hw
    part.loft([[point(t, a * s, min(h, cap)) for a, h in section]
               for t, s, cap in ((t0, k, 0.12), (t0 + 0.4, 1, 1), (t1 - 0.4, 1, 1), (t1, k, 0.12))], ALLOY)
    # Wear face on the flat top only: stoved field-grey enamel 0.2 mm proud, 0.6 mm inside the chamfer
    # break, so the cut-aluminium chamfers stay as bright edges. Section and height are R31's.
    lamina = hw - 0.4 - 0.06
    part.loft([[point(t0 + 0.5, -lamina, h), point(t1 - 0.5, -lamina, h), point(t1 - 0.5, lamina, h),
                point(t0 + 0.5, lamina, h)] for h in (top - 0.03, top + 0.02)], FIELDGREY)
    count = max(2, round((t1 - t0) / 18.0) + 1)
    frame = Frame(Vector((0, 0, DECK_TOP)), X.copy(), Y.copy(), Z.copy())
    for i in range(count):
        t = t0 + 2.2 + (t1 - t0 - 4.4) * i / (count - 1)
        flush_screw(part, frame, *((t, fixed) if along == "x" else (fixed, t)), top + 0.02, 0.42, 8, DARK)
    return part.build(group)


def deck_seams(group, probe):
    """Joints found in the R29b scene: x=630 across the cab, y=30 and y=-170 forward of it,
    y=+123.2, y=-123.2 and y=-170 aft of it. Only the clear lengths get a strip."""
    rows, record = [], {}
    lines = (("transverse", "y", 630.0, -228.0, 228.0, (30.0, -170.0), 1.6),
             ("forward centre", "x", 30.0, 632.0, 672.0, (), 1.6),            # beyond: hidden under the seat base
             ("forward starboard", "x", -170.0, 632.0, 760.0, (), 1.6),       # beyond: under the side console
             ("aft port", "x", 123.2, 458.0, 628.0, (), 2.8),          # wider: the tread edge is chamfered
             ("aft starboard inner", "x", -123.2, 458.0, 628.0, (), 2.8),
             ("aft starboard outer", "x", -170.0, 458.0, 628.0, (), 1.6))
    for label, along, fixed, lo, hi, breaks, hw in lines:
        pieces = []
        for a, b, panels in free_runs(probe, along, fixed, lo, hi, hw):
            cuts = [a] + sorted(c for c in breaks if a + 8 < c < b - 8) + [b]
            for i in range(len(cuts) - 1):
                pieces.append((cuts[i] + (0.1 if i else 0), cuts[i + 1] - (0.1 if i < len(cuts) - 2 else 0), panels))
        record[label] = [[round(a, 2), round(b, 2)] for a, b, _ in pieces]
        for i, (a, b, panels) in enumerate(pieces, 1):
            name = f"R32 | deck seam | {label} retaining strip {i}"
            if along == "y":   # a butt-jointed length only laps the panels it actually covers
                panels = sorted({deck_names(probe, fixed + s, t)[0] for s in (-hw, hw)
                                 for t in (a + 0.3, (a + b) / 2, b - 0.3)}
                                | {deck_names(probe, fixed + s, a + (b - a) * j / 40)[0] for s in (-hw, hw)
                                   for j in range(41)})
            rows.append(seam_strip(group, name, along, fixed, a, b, panels, hw))
    MEASURED["deck seam clear lengths"] = record
    if not rows:
        raise ValueError("No clear deck joint found")
    return rows


def tie_down(group, probe, tag, x, y, toward):
    frame, panel = deck_patch(probe, x, y, 3.9, 3.9, f"tie-down {tag}")
    part = Part(f"R32 | deck tie-down {tag} | pan, staple and ring", SHELL, (panel,))
    part.loft([[frame.P(a, b, c) for a, b in rrect(3.6 - d, 3.6 - d, 1.0)]
               for c, d in ((-0.05, 0), (0.14, 0), (0.2, 0.08))], TREAD)
    annulus(part, frame.o, Z, X, Y, 2.62, 2.9, 0.18, 0.27, 24, TREAD)
    for a in (-2.6, 2.6):
        for b in (-2.6, 2.6):
            flush_screw(part, frame, a, b, 0.2, 0.3)
    s = toward                                           # the ring lies away from the walkway
    leg, r = -1.0, 0.18
    path = [(leg, -1.2 + 0.4 * i) for i in range(7)]
    path += [(leg + 0.4 + 0.4 * math.cos(math.radians(180 - 30 * i)), 1.2 + 0.4 * math.sin(math.radians(180 - 30 * i)))
             for i in range(1, 4)]
    path += [(leg + 0.7 + 1.6 * math.cos(math.radians(90 - 15 * i)), 1.6 * math.sin(math.radians(90 - 15 * i)))
             for i in range(0, 13)]
    path += [(leg + 0.4 + 0.4 * math.cos(math.radians(270 - 30 * i)), -1.2 + 0.4 * math.sin(math.radians(270 - 30 * i)))
             for i in range(0, 3)]
    tube(part, [frame.P(a * s, b, 0.2 + r) for a, b in path], r, 6, STEEL, Z, closed=True)
    axis = frame.P(leg * s, 0, 0.2 + r)
    arc_bar(part, axis, Y, X, Z, -38, 218, r + 0.03, r + 0.15, -0.9, 0.9, 12, ANTHRACITE)
    for a in (-0.62, 0.62):
        part.box(Frame(axis, X, Y, Z), (a - 0.32, a + 0.32), (-0.9, 0.9), (-r - 0.02, -r + 0.1), ANTHRACITE)
    return part.build(group)


def inspection_cover(group, probe):
    frame, panel = deck_patch(probe, 556.0, 178.0, 18.4, 13.9, "inspection cover")
    tag = "R32 | deck inspection cover | "
    surround = Part(tag + "bolted surround and seal", SHELL, (panel,))
    surround.loft([[frame.P(a, b, c) for a, b in rrect(18.0 - d, 13.5 - d, 2.2)]
                   for c, d in ((-0.05, 0), (0.1, 0), (0.16, 0.08))], TREAD)
    surround.loft([[frame.P(a, b, c) for a, b in rrect(16.75, 12.25, 1.6)] for c in (0.1, 0.185)], SEAL)
    for a, b in ((-17.2, -9.0), (-17.2, 9.0), (17.2, -9.0), (17.2, 9.0), (-9.0, -12.7), (9.0, -12.7),
                 (-9.0, 12.7), (9.0, 12.7), (-17.2, 0.0), (17.2, 0.0)):
        flush_screw(surround, frame, a, b, 0.16, 0.26)
    lid = Part(tag + "lift-out lid with quarter-turns", SHELL)
    lid.loft([[frame.P(a, b, c) for a, b in rrect(16.45 - d, 11.95 - d, 1.4)]
              for c, d in ((0.12, 0), (0.2, 0), (0.24, 0.07))], SERVICE)
    for a, b in ((-14.2, -9.7), (0.0, -9.7), (14.2, -9.7), (-14.2, 9.7), (0.0, 9.7), (14.2, 9.7)):
        quarter_turn(lid, frame, a, b, 0.24, 0.72)
    ring = Part(tag + "flush lift ring, dished pan and blank data plate", SHELL)
    hub = frame.P(7.5, 0, 0)
    turned(ring, hub, Z, X, Y, ((0.2, 3.1), (0.25, 3.1)), 32, SEAL)
    annulus(ring, hub, Z, X, Y, 3.1, 3.42, 0.2, 0.31, 32, TREAD)
    r = 0.16
    tube(ring, [hub + (X * math.cos(math.tau * i / 28) + Y * math.sin(math.tau * i / 28)) * 2.1 + X * 0.55
                + Z * (0.25 + r) for i in range(28)], r, 8, STEEL, Z, closed=True)
    axis = hub + X * -1.55 + Z * (0.25 + r)
    arc_bar(ring, axis, Y, X, Z, -38, 218, r + 0.02, r + 0.12, -0.8, 0.8, 12, ANTHRACITE)
    for a in (-0.56, 0.56):
        ring.box(Frame(axis, X, Y, Z), (a - 0.3, a + 0.3), (-0.8, 0.8), (-r - 0.02, -r + 0.08), ANTHRACITE)
    plate = Frame(frame.P(-8.0, 0, 0), X, Y, Z)
    ring.loft([[plate.P(a, b, c) for a, b in rrect(1.4, 2.6, 0.25, 3)] for c in (0.22, 0.29)], STEEL)
    for b in (-2.2, 2.2):
        turned(ring, plate.P(0, b, 0), Z, X, Y, ((0.27, 0.16), (0.32, 0.16), (0.34, 0.1)), 10, ANTHRACITE)
    return [p.build(group) for p in (surround, lid, ring)]


# ---------------------------------------------------------------- side fascia

def fascia_frame(probe, side):
    """Frame on the lower pressure skin of one side: u forward, v up the skin, w into the cabin.

    The skin is one flat sheet from the rear pressure return to the side console cheek and from the
    deck to the hem of the lower sill lining; it leans 2.7 degrees. Measured, then checked flat.
    """
    s = 1 if side == "port" else -1
    hits = {}
    for x in (470.0, 520.0, 566.0, 612.0, 660.0):
        for z in (6.0, 22.0, 38.0, 54.0, 70.0):
            name, p, n = probe.ray((x, s * 190.0, z), (0, s, 0), 80)
            if name != SKIN:
                raise ValueError(("Lower pressure skin not found", side, x, z, name))
            hits[(x, z)] = abs(p.y)
    lean = (hits[(566.0, 6.0)] - hits[(566.0, 70.0)]) / 64.0
    y0 = hits[(566.0, 6.0)] + lean * 6.0
    worst = max(abs(h - (y0 - lean * z)) for (x, z), h in hits.items())
    if worst > 0.03:
        raise ValueError(("Lower pressure skin is not one flat sheet", side, worst))
    v = Vector((0, -s * lean, 1)).normalized()
    w = Vector((0, -s, -lean)).normalized()
    # clear length: nothing else in front of the skin between the rails
    for x in range(461, 667):
        for z in (4.0, 36.0, 72.5):
            name, _, _ = probe.ray((x + 0.5, s * 190.0, z), (0, s, 0), 80)
            if name != SKIN:
                raise ValueError(("Something stands in front of the fascia", side, x, z, name))
    hem = probe.ray((566.0, s * 190.0, 74.6), (0, s, 0), 80)[0]
    MEASURED[f"{side} fascia"] = dict(surface=SKIN, yAtDeckCm=round(y0, 3), leanCmPerCm=round(lean, 4),
                                      flatnessCm=round(worst, 4), above=hem, clearX=[461, 667],
                                      deckTop=round(DECK_TOP, 3))
    return Frame(Vector((0.0, s * y0, 0.0)), X.copy(), v, w), s


def prism(part, frame, a0, a1, section, finish):
    """Extrude a (b, c) section along the frame's a axis."""
    part.loft([[frame.P(a, b, c) for b, c in section] for a in (a0, a1)], finish)


def fascia(group, probe, side):
    """Removable kick panels below the sill shelf.

    Structure, outboard to inboard: the retained pressure skin; on it a deck kick rail, a hem rail
    under the sill lining and five vertical station caps (hat sections riveted to the skin, the
    lining joints above continue down into two of them); four glass-reinforced panels lie between the
    rails and are clamped along both vertical edges by the caps' screws. One panel carries the
    return-air grille, one a quarter-turn access door.
    """
    frame, s = fascia_frame(probe, side)
    tag = f"R32 | {side} fascia | "
    z0 = DECK_TOP
    stations = (464.0, 525.0, 586.5, 635.5, 665.0)      # 586.5 and 635.5 are the lining joints above
    kick_top, hem_low, hem_top = z0 + 7.4, 71.3, 73.3   # the lining hem starts at z = 73.8
    structure = Part(tag + "deck kick rail, hem rail and station caps with panel screws", SHELL, (SKIN,))
    prism(structure, frame, 461.5, 666.5,
          ((z0 + 0.5, -0.04), (z0 + 0.5, 1.15), (kick_top - 0.9, 1.15), (kick_top, 0.75), (kick_top, -0.04)), SEAL)
    prism(structure, frame, 461.5, 666.5,
          ((hem_low, -0.04), (hem_low, 0.85), (hem_low + 0.35, 1.1), (hem_top - 0.3, 1.1), (hem_top, 0.8),
           (hem_top, -0.04)), CHAMPAGNE)
    for x in stations:
        local = Frame(frame.P(x, 0, 0), frame.u, frame.v, frame.w)
        structure.loft([[local.P(a, b, c) for a, c in ((-1.6, -0.04), (-1.6, 0.7), (-1.25, 1.0), (1.25, 1.0),
                                                       (1.6, 0.7), (1.6, -0.04))]
                        for b in (kick_top - 0.05, hem_low + 0.05)], CHAMPAGNE)
        for b in (kick_top + 5.0, kick_top + 19.0, (kick_top + hem_low) / 2, hem_low - 19.0, hem_low - 5.0):
            pan_screw(structure, local, 0.0, b, 1.0)
    rows = [structure]

    bays = list(zip(stations[:-1], stations[1:]))
    names = ("aft plain panel with two swages", "panel with return-air grille",
             "panel with quarter-turn access door", "forward plain panel with two swages")
    low, high = kick_top + 0.35, hem_low - 0.35
    record = {}
    for (xa, xb), label in zip(bays, names):
        cx, half_w = (xa + xb) / 2, (xb - xa) / 2 - 1.0     # 6 mm of each edge lies under a cap flange
        cb, half_h = (low + high) / 2, (high - low) / 2
        local = Frame(frame.P(cx, cb, 0), frame.u, frame.v, frame.w)
        panel = Part(tag + label, SHELL)
        panel.loft([[local.P(a, b, c) for a, b in rrect(half_w - d, half_h - d, 1.2, 3)]
                    for c, d in ((0.02, 0), (0.42, 0), (0.5, 0.1))], GRP)
        record[label] = [round(xa + 1.0, 1), round(xb - 1.0, 1)]
        if "swages" in label:
            for b in (-half_h * 0.42, half_h * 0.42):
                panel.loft([[local.P(a, b + bb, c) for a, bb in rrect(half_w - 5.0 - d, 2.2 - d, 2.0 - d, 3)]
                            for c, d in ((0.45, 0), (0.62, 0.35), (0.72, 0.9))], GRP)
        elif "grille" in label:
            gw, gh, gb = 17.0, 7.5, -half_h + 15.0          # low on the wall: return air leaves at the deck
            grille = Frame(local.P(0, gb, 0), frame.u, frame.v, frame.w)
            for a0, a1, b0, b1 in ((-gw, gw, gh - 1.1, gh), (-gw, gw, -gh, -gh + 1.1), (-gw, -gw + 1.1, -gh + 1.08, gh - 1.08),
                                   (gw - 1.1, gw, -gh + 1.08, gh - 1.08)):
                panel.box(grille, (a0, a1), (b0, b1), (0.45, 1.25), CHARCOAL)
            panel.box(grille, (-gw + 1.0, gw - 1.0), (-gh + 1.0, gh - 1.0), (0.45, 0.56), SEAL)   # dark throat
            for i in range(6):                                # fixed slats, tipped 32 degrees downward
                b = -gh + 2.15 + i * 2.14
                panel.loft([[grille.P(a, b - 0.7, 0.6), grille.P(a, b - 0.62, 0.5), grille.P(a, b + 0.7, 1.08),
                             grille.P(a, b + 0.62, 1.18)] for a in (-gw + 1.05, gw - 1.05)], CHARCOAL)
            for a in (-gw + 0.55, gw - 0.55):
                for b in (-gh + 0.55, gh - 0.55):
                    pan_screw(panel, grille, a, b, 1.25, 0.26)
            record[label] += ["grille %.0f x %.0f cm, centre z %.1f" % (2 * gw, 2 * gh, cb + gb)]
        else:
            dw, dh = 15.0, 12.5
            door = Frame(local.P(0, 2.0, 0), frame.u, frame.v, frame.w)
            panel.loft([[door.P(a, b, c) for a, b in rrect(dw + 0.9, dh + 0.9, 2.6, 4)] for c in (0.45, 0.58)], SEAL)
            panel.loft([[door.P(a, b, c) for a, b in rrect(dw - d, dh - d, 2.0, 4)]
                        for c, d in ((0.5, 0), (0.78, 0), (0.86, 0.1))], SERVICE)
            for a in (-dw + 2.4, dw - 2.4):
                for b in (-dh + 2.4, dh - 2.4):
                    quarter_turn(panel, door, a, b, 0.86, 0.72, 12)
            pull = Frame(door.P(0, -dh + 3.2, 0), frame.u, frame.v, frame.w)   # finger pull: dished well and bar
            panel.loft([[pull.P(a, b, c) for a, b in rrect(3.4 - d, 1.3 - d, 1.2 - d, 3)]
                        for c, d in ((0.84, 0), (0.9, 0.05), (0.9, 0.3))], CHAMPAGNE)
            panel.loft([[pull.P(a, b, c) for a, b in rrect(3.0, 0.95, 0.9, 3)] for c in (0.84, 0.915)], SEAL)
            plate = Frame(door.P(0, dh - 3.4, 0), frame.u, frame.v, frame.w)   # blank data plate, no lettering
            panel.loft([[plate.P(a, b, c) for a, b in rrect(3.2, 1.1, 0.2, 2)] for c in (0.84, 0.91)], STEEL)
            record[label] += ["door %.0f x %.0f cm, centre z %.1f" % (2 * dw, 2 * dh, cb + 2.0)]
        rows.append(panel)
    MEASURED[f"{side} fascia"].update(stationsX=list(stations), panels=record,
                                      kickRailZ=[round(z0 + 0.5, 2), round(kick_top, 2)], hemRailZ=[hem_low, hem_top],
                                      proudOfSkinCm=1.25)
    return [p.build(group) for p in rows]


# ---------------------------------------------------------------- footwell

def footwell(group, probe):
    """Harness entry on the plain starboard panel of the rack, behind and outboard of the right pedal.

    The panel is the only unribbed piece of the wall; the ribbed remainder and the pedal carrier are
    left alone (the fulcrum bearings already have their fixed carrier). Two cables leave the glands,
    rise under one saddle clamp and go over the top of the wall behind the instrument sill, where
    they end 9 cm in: nothing is modelled beyond.
    """
    xs = []
    for y in (-64.5, -60.0, -55.0, -50.0, -45.5):
        for z in (51.0, 54.0, 57.0, 60.0, 63.0, 66.0):
            name, p, n = probe.ray((846.0, y, z), X, 60)
            if name != RACK or n.x > -0.99:
                raise ValueError(("Rack panel not found behind the pedals", y, z, name))
            xs.append(p.x)
    x0, sink = min(xs), max(xs) - min(xs) + 0.06          # the panel is slightly dished: seat on its
    if sink > 0.3:                                        # aft-most point and bed the base that deep
        raise ValueError(("Rack panel is not flat under the gland plate", min(xs), max(xs)))
    wall = Frame(Vector((x0, -55.0, 57.0)), Y * -1, Z.copy(), X * -1)   # u to starboard, v up, w aft
    for a, b in ((-9.0, 0.0), (9.0, 0.0), (0, -5.8), (0, 9.5), (-4.5, 8.0)):
        name, p, _ = probe.ray(wall.P(a, b, 22.8), -wall.w, 30)
        if name != RACK:
            raise ValueError(("Something stands in front of the gland plate", a, b, name))
    tag = "R32 | footwell harness entry | "
    plate = Part(tag + "gland plate with two cable glands and a blanked third way", HARDWARE, (RACK,))
    plate.loft([[wall.P(a, b, c) for a, b in rrect(8.5 - d, 5.4 - d, 0.9, 3)]
                for c, d in ((-sink, 0), (0.3, 0), (0.38, 0.08))], ALLOY)
    for a in (-7.5, 7.5):
        for b in (-4.4, 4.4):
            screw(plate, wall, a, b, 0.38, 0.32, 10)
    ways = (-4.5, 0.0, 4.5)
    for a in ways[:2]:                                    # compression glands: hex body, dome nut, boot
        centre = wall.P(a, 0.5, 0)
        turned(plate, centre, wall.w, wall.u, wall.v, ((0.3, 1.45), (0.9, 1.45), (0.95, 1.2)), 6, NICKEL)
        turned(plate, centre, wall.w, wall.u, wall.v, ((0.9, 1.15), (1.7, 1.15), (2.0, 0.85), (2.0, 0.7)), 12,
               NICKEL, flutes=(0, 1))
        turned(plate, centre, wall.w, wall.u, wall.v, ((1.95, 0.8), (2.9, 0.62), (2.95, 0.5)), 12, EPDM)
    centre = wall.P(ways[2], 0.5, 0)                      # spare way: hex blanking plug
    turned(plate, centre, wall.w, wall.u, wall.v, ((0.3, 1.45), (0.75, 1.45), (0.8, 1.2)), 6, NICKEL)
    turned(plate, centre, wall.w, wall.u, wall.v, ((0.75, 0.95), (1.05, 0.95), (1.12, 0.8)), 12, DARK)
    loom = Part(tag + "two sheathed cables over the top of the wall", HARDWARE)
    top = None
    for z2 in range(130, 150):                            # the open slot above the wall, behind the sill
        name, p, _ = probe.ray((860.0, -55.0, z2 / 2), X, 60)
        if p is not None and p.x > x0 + 12:
            top = z2 / 2 if top is None else top
    if top is None or top > 70.5:
        raise ValueError(("No slot above the footwell wall for the cables", top))
    for a in ways[:2]:
        o = wall.P(a, 0.5, 0)
        run = top + 1.3 - o.z                             # height of the horizontal run above the gland
        path = [(2.7, 0.0), (3.6, 0.1), (4.3, 0.6), (4.6, 1.5), (4.6, run - 2.6), (4.3, run - 1.2), (3.4, run - 0.3),
                (2.2, run), (-2.0, run), (-9.0, run)]
        tube(loom, [o + wall.w * c + wall.v * b for c, b in path], 0.5, 8, EPDM, wall.u)
    clamp = Part(tag + "saddle clamp on the rack panel", HARDWARE, (RACK,))
    bar = Frame(wall.P(-2.25, 7.4, 0), wall.u, wall.v, wall.w)
    clamp.box(bar, (-4.6, 4.6), (-0.6, 0.6), (-sink, 4.0), STEEL)             # stand-off bar across both cables
    clamp.box(bar, (-4.6, 4.6), (-0.7, 0.7), (5.15, 5.4), STEEL)              # keeper strap outside the cables
    for a in (-4.1, 4.1):
        clamp.box(bar, (a - 0.5, a + 0.5), (-0.7, 0.7), (3.9, 5.2), STEEL)
        screw(clamp, Frame(bar.P(0, 0, 0), wall.u, wall.v, wall.w), a, 0.0, 5.4, 0.3, 10)
    MEASURED["footwell harness entry"] = dict(surface=RACK, wallX=round(x0, 3), plateCentre=[round(x0, 2), -55.0, 57.0],
                                              plateCm=[17.0, 10.8], panelDishCm=round(sink - 0.06, 3), slotAboveWallZ=top, cableRunZ=round(top + 1.3, 2),
                                              cablesEndX=round(x0 + 9.0, 2), aftMostX=round(x0 - 5.4, 2))
    return [p.build(group) for p in (plate, loom, clamp)]


def build():
    global ALLOWED_FINISHES, DECK_TOP
    ALLOWED_FINISHES = set(json.loads(FINISH_LIST.read_text(encoding="utf8")))
    if len(ALLOWED_FINISHES) != 180:
        raise ValueError(("Unexpected installed finish list", len(ALLOWED_FINISHES)))
    if any(c.name.startswith("R32 |") for c in bpy.data.collections):
        raise ValueError("R32 parts already present")
    probe = Probe()                                     # all rays see the R29b scene only
    DECK_TOP = deck_names(probe, 500.0, 100.0)[1]
    MEASURED["deck top"] = round(DECK_TOP, 4)
    group = bpy.data.collections.new(GROUP)
    bpy.context.scene.collection.children.link(group)
    rows = sun_visor(group, probe) + compass(group, probe) + map_light(group, probe)
    rows += grab_handle(group, probe, "port") + grab_handle(group, probe, "starboard")
    rows += deck_seams(group, probe)
    for tag, x, y, toward in (("port aft", 492.0, 147.0, 1), ("starboard aft", 492.0, -147.0, 1),
                              ("port forward", 600.0, 147.0, -1), ("starboard forward", 600.0, -147.0, -1)):
        rows.append(tie_down(group, probe, tag, x, y, toward))
    rows += inspection_cover(group, probe)
    rows += fascia(group, probe, "port") + fascia(group, probe, "starboard")
    rows += footwell(group, probe)
    bpy.context.view_layer.update()
    return rows


if __name__ == "__main__":
    print(build())
