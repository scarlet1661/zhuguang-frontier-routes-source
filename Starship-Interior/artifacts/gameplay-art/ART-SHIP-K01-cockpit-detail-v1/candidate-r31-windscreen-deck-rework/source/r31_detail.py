"""R31 geometry: the R30 windscreen furniture and deck hardware rebuilt on the revised R29b scene,
with the five reworks asked for after the Shipping client frames.

1. Sun visor: quilted cloth panel (four pads on a backing board, bound edge), arms and hinge tube in
   the rail's charcoal anodise, stow clip in the rail's field grey.
2. Map light: unlit smoked glass in place of the emissive reading lens.
3. Deviation card: rag paper set back inside a raised holder rim, still blank.
4. Deck seam strips: bead-blasted aluminium, 0.45 cm high with a 40 degree chamfer that stays a hard
   edge, black-oxide screw heads.
5. Bow grab handles: bar and feet in the graphite enamel of the instrument pulls.
Every new part also gets a box-projected UV layer so mapped finishes have coordinates.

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
GROUP = "R31 | Windscreen furniture and deck hardware"

SHELL = "Cabin | lining, side services and window header"
HARDWARE = "Flight deck | built-in hardware"

DARK = "Binnacle | dark microporous hard anodise"
ALLOY = "Binnacle | bead-blasted cut aluminium"
NICKEL = "K01 quadrant | honed nickel guide bevel"
STAINLESS = "E2 | turned stainless"
STEEL = "Field | directionally brushed clip steel"
PHOSPHATE = "Field | dark phosphated steel"
IVORY = "E2 | warm ivory infill"
AMBER = "E2 | amber phenolic"
BLACK = "E2 | black anodised alloy"
FACE = "K01 service bridge | photographic black instrument face"
GREEN = "K01 service bridge | pale green photoluminescent inlay"
PRINT = "Field | dark graphite print"
CHAMPAGNE = "Cabin | champagne anodised retainer"
SEAL = "Cabin | compressed shadow seal"
RUBBER = "K01 quadrant | replaceable charcoal rubber"
OLIVE = "K01 seat service | olive harness webbing"
CLOTH = "Cabin | flax grey pin-grain headliner"
BOXING = "K01 upholstery | dense charcoal boxing"
BINDING = "E2 | upholstery binding"
CHARCOAL = "Binnacle | warm charcoal anodised aluminium"
FIELDGREY = "Binnacle | field-grey stoved enamel"
GRAPHITE = "K01 quadrant | graphite blue cast enamel"
OXIDE = "K01 quadrant | black oxide sleeve"
PAPER = "Field | matt rag paper"
TREAD = "K01 in service | Entry tread bead blasted alloy"
SERVICE = "Cabin | dark olive service panel"
SMOKED = "E2 | unpowered smoked indicator glass"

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
                raise ValueError(("Open R31 shell", self.name))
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


def flush_screw(part, frame, a, b, top, radius=0.34, sides=8, head=STAINLESS):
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
    tag = "R31 | sun visor | "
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
    panel.loft([[slab.P(mid + a, b, c) for a, c in outline] for b in (-0.28, 0.28)], BINDING)   # backing board
    for da in (-6.2, 6.2):                                 # four stuffed pads; the gaps are the seams
        for dc in (-11.45, 11.45):
            panel.loft([[slab.P(mid + da + a, b, dc + c)
                         for a, c in rrect(5.75 - d, 10.55 - d, max(1.5 - d, 0.4), 4)]
                        for b, d in ((-half, 0.5), (-0.42, 0.12), (-0.2, 0), (0.2, 0), (0.42, 0.12), (half, 0.5))],
                       CLOTH)
    tube(panel, [slab.P(mid + a, 0, c) for a, c in outline], 0.5, 8, BOXING, up, closed=True)   # bound edge
    turned(panel, hinge - Y * 20.0, Y, aft, up, ((0, 0.42), (0.12, 0.52), (39.88, 0.52), (40, 0.42)), 16,
           CHARCOAL)
    panel.box(slab, (chord - 2.4, chord + 1.7), (-half - 0.16, -half + 0.06), (-15.1, -12.9), OLIVE)
    panel.box(slab, (chord - 2.1, chord - 1.2), (-half - 0.22, -half + 0.06), (-15.3, -12.7), BLACK)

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
               ((0.5, 0.45), (0.6, 0.92), (1.2, 0.92), (1.3, 0.7)), 20, BLACK, flutes=(1, 2))
        turned(carriage, pivot, Y * inboard, frame.v, frame.w, ((0.5, 0.3), (1.15, 0.3), (1.2, 0.22)), 12,
               STAINLESS)
        turned(carriage, frame.P(1.35 * -inboard, 0.0, 0), frame.w, frame.u, frame.v,
               ((0.85, 0.42), (0.95, 0.56), (1.45, 0.56), (1.55, 0.42)), 16, BLACK, flutes=(1, 2))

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
    tag = "R31 | standby compass | "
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
        case.box(window, (a - 0.04, a + 0.04), (-0.55, 0.15 if i % 2 == 0 else -0.15), (0.05, 0.078), PRINT)
    case.box(window, (-0.04, 0.04), (-1.0, 1.0), (0.07, 0.1), GREEN)
    under = Part(tag + "compensator box and blank deviation card holder", HARDWARE)
    under.box(window, (-1.3, 1.3), (-3.9, -2.7), (-3.2, -0.4), DARK)
    for a in (-0.6, 0.6):
        screw(under, Frame(window.P(0, -3.3, 0), e1, e2, q), a, 0.0, -0.4, 0.3, 12)
    under.box(window, (-0.4, 0.4), (-4.3, -3.8), (-1.5, -1.2), DARK)
    under.box(window, (-1.5, 1.5), (-6.5, -4.2), (-1.42, -1.34), DARK)             # holder back
    under.box(window, (-1.3, 1.3), (-6.3, -4.4), (-1.36, -1.31), PAPER)            # blank card, set back
    for a0, a1, b0, b1 in ((-1.5, -1.25, -6.5, -4.2), (1.25, 1.5, -6.5, -4.2), (-1.5, 1.5, -4.45, -4.2),
                           (-1.5, 1.5, -6.5, -6.25)):
        under.box(window, (a0, a1), (b0, b1), (-1.42, -1.2), DARK)                  # raised rim
    return [p.build(group) for p in (foot, case, under)]


def map_light(group, probe):
    frame, _, bow = bow_frame(probe, "starboard", 1.5, 2.9)
    tag = "R31 | starboard bow map light | "
    foot = Part(tag + "bow saddle, socket and screws", HARDWARE, (bow,))
    saddle(foot, frame, 2.9, ((0.3, 1.0), (0.8, 1.25), (1.5, 1.25), (1.7, 1.05)))
    ball = frame.P(0, 0, 1.9)
    g = (Vector((722, -12, 105)) - ball).normalized()   # aimed at the chart on the pilot's knee
    e1 = Z.cross(g).normalized()
    e2 = g.cross(e1).normalized()
    head = Part(tag + "eyeball, fluted barrel and lens", HARDWARE)
    turned(head, ball, g, e1, e2,
           ((-1.1, 0.3), (-0.8, 0.85), (0.0, 1.15), (0.7, 0.95), (0.9, 0.95), (0.9, 1.05), (2.6, 1.05),
            (2.7, 1.2), (3.3, 1.2), (3.4, 1.05), (3.4, 0.85), (3.2, 0.85)), 24,
           [BLACK, BLACK, BLACK, BLACK, DARK, DARK, DARK, DARK, DARK, DARK, SMOKED], flutes=(7, 8))
    turned(head, ball + g * 1.75, e1, g, e2, ((0.95, 0.3), (1.28, 0.3), (1.36, 0.2)), 10, AMBER)
    return [p.build(group) for p in (foot, head)]


def grab_handle(group, probe, side):
    frame, pitch, bow = bow_frame(probe, side, 4.0, 12.3)
    tag = f"R31 | {side} bow grab handle | "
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
    turned(bar, frame.P(0, 0, rise), frame.v, frame.u, frame.w, profile, 12, RUBBER)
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
    count = max(2, round((t1 - t0) / 18.0) + 1)
    frame = Frame(Vector((0, 0, DECK_TOP)), X.copy(), Y.copy(), Z.copy())
    for i in range(count):
        t = t0 + 2.2 + (t1 - t0 - 4.4) * i / (count - 1)
        flush_screw(part, frame, *((t, fixed) if along == "x" else (fixed, t)), top, 0.42, 8, OXIDE)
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
            name = f"R31 | deck seam | {label} retaining strip {i}"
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
    part = Part(f"R31 | deck tie-down {tag} | pan, staple and ring", SHELL, (panel,))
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
    tube(part, [frame.P(a * s, b, 0.2 + r) for a, b in path], r, 6, STAINLESS, Z, closed=True)
    axis = frame.P(leg * s, 0, 0.2 + r)
    arc_bar(part, axis, Y, X, Z, -38, 218, r + 0.03, r + 0.15, -0.9, 0.9, 12, PHOSPHATE)
    for a in (-0.62, 0.62):
        part.box(Frame(axis, X, Y, Z), (a - 0.32, a + 0.32), (-0.9, 0.9), (-r - 0.02, -r + 0.1), PHOSPHATE)
    return part.build(group)


def inspection_cover(group, probe):
    frame, panel = deck_patch(probe, 556.0, 178.0, 18.4, 13.9, "inspection cover")
    tag = "R31 | deck inspection cover | "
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
                + Z * (0.25 + r) for i in range(28)], r, 8, STAINLESS, Z, closed=True)
    axis = hub + X * -1.55 + Z * (0.25 + r)
    arc_bar(ring, axis, Y, X, Z, -38, 218, r + 0.02, r + 0.12, -0.8, 0.8, 12, PHOSPHATE)
    for a in (-0.56, 0.56):
        ring.box(Frame(axis, X, Y, Z), (a - 0.3, a + 0.3), (-0.8, 0.8), (-r - 0.02, -r + 0.08), PHOSPHATE)
    plate = Frame(frame.P(-8.0, 0, 0), X, Y, Z)
    ring.loft([[plate.P(a, b, c) for a, b in rrect(1.4, 2.6, 0.25, 3)] for c in (0.22, 0.29)], STEEL)
    for b in (-2.2, 2.2):
        turned(ring, plate.P(0, b, 0), Z, X, Y, ((0.27, 0.16), (0.32, 0.16), (0.34, 0.1)), 10, STAINLESS)
    return [p.build(group) for p in (surround, lid, ring)]


def build():
    global ALLOWED_FINISHES, DECK_TOP
    ALLOWED_FINISHES = set(json.loads(FINISH_LIST.read_text(encoding="utf8")))
    if len(ALLOWED_FINISHES) != 180:
        raise ValueError(("Unexpected installed finish list", len(ALLOWED_FINISHES)))
    if any(c.name.startswith("R31 |") for c in bpy.data.collections):
        raise ValueError("R31 parts already present")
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
    bpy.context.view_layer.update()
    return rows


if __name__ == "__main__":
    print(build())
