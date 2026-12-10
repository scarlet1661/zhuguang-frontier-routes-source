"""Habitat H01 (ZG-K01-HAB-H01-CEILING-DOOR-DECK): new parts for the ceiling, the airlock inner door,
the starboard wall / table area and the deck. Everything is added; no base object is touched.

All dimensions below are ship centimetres (+X nose, +Y starboard, Z up), the frame of import-manifest.json.
The scene stores Blender y = -ship Y; the conversion happens once, in Part.build().

Every mounting surface is measured by a ray in the base scene before a part is placed on it (probe());
a part whose surface is not where the design expects it raises instead of being placed blind.
No lettering, no emission, no new finish: the seven finishes are manifest materials already carried by
habitat parts of the base.
"""
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bmesh
import bpy
from mathutils import Vector

GROUP = "H01 | Habitat ceiling, airlock inner door, starboard wall and deck"
PANEL = "mat_0234"    # PanelPaint    0.58/0.62/0.60  wall panels
CERAMIC = "mat_0232"  # CeramicPaint  0.29/0.34/0.35  soffits, light tray covers
FRAME = "mat_0233"    # FrameMetal    0.14/0.18/0.19 metal 0.78  deck frames, tray bezels
GRIP = "mat_0235"     # DeckGrip      0.07/0.09/0.10  deck insets
SEAL = "mat_0230"     # Seals         0.018/0.025/0.028
METAL = "mat_0032"    # bright metal  0.51/0.55/0.57 metal 0.9  door header, light bars
DARK = "mat_0081"     # 0.086/0.122/0.149  the meeting-edge strip of the airlock door
FINISHES = (PANEL, CERAMIC, FRAME, GRIP, SEAL, METAL, DARK)

MEASURED = {}
DROPPED = []
PARTS = []
AXIS = {"x": 0, "y": 1, "z": 2}


def base_name(short):
    """Full object name of the base part whose manifest name is `short` (unique among the parts used here)."""
    found = [o.name for o in bpy.data.objects if o.get("ship_name") == short]
    if len(found) != 1:
        raise ValueError(("Base part not found exactly once", short, found))
    return found[0]


def probe(origin, direction, expect=None, at=None, axis=None, tolerance=0.06):
    """First surface along a ray (ship cm). With expect/at/axis the hit must be that part at that coordinate."""
    scene, graph = bpy.context.scene, bpy.context.evaluated_depsgraph_get()
    o = Vector((origin[0], -origin[1], origin[2]))
    d = Vector((direction[0], -direction[1], direction[2])).normalized()
    hit, p, _, _, obj, _ = scene.ray_cast(graph, o, d, distance=2000)
    if not hit:
        raise ValueError(("Nothing along the ray", origin, direction))
    point = (p.x, -p.y, p.z)
    name = obj.get("ship_name", obj.name)
    if expect is not None and (name != expect or abs(point[AXIS[axis]] - at) > tolerance):
        raise ValueError(("Mounting surface is not where expected", origin, direction, name, point, expect, at))
    return point, name


class Part:
    def __init__(self, zone, name, mounts, moves_with=None):
        self.zone, self.name, self.moves_with = zone, f"H01 | {zone} | {name}", moves_with
        self.mounts = [m if m.startswith("H01 |") else base_name(m) for m in mounts]
        self.verts, self.faces = [], []

    def poly(self, points, finish):
        start = len(self.verts)
        self.verts += [tuple(float(v) for v in p) for p in points]
        self.faces.append((list(range(start, start + len(points))), finish))

    def loft(self, rings, finish, caps=True):
        """Closed shell through rings of equal length (each a list of ship points)."""
        n = len(rings[0])
        for a, b in zip(rings, rings[1:]):
            for i in range(n):
                self.poly([a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]], finish)
        if caps:
            self.poly(rings[0], finish)
            self.poly(rings[-1], finish)

    def box(self, lo, hi, finish):
        self.slab(lo, hi, "z", 1, 0.0, finish)

    def slab(self, lo, hi, axis, sign, chamfer, finish):
        """Box lo..hi whose exposed face (the `sign` end of `axis`) has its four edges chamfered."""
        k = AXIS[axis]
        u, v = [i for i in range(3) if i != k]
        lo, hi = [min(a, b) for a, b in zip(lo, hi)], [max(a, b) for a, b in zip(lo, hi)]
        back, front = (lo[k], hi[k]) if sign > 0 else (hi[k], lo[k])

        def ring(pos, inset):
            out = []
            for a, b in ((lo[u] + inset, lo[v] + inset), (hi[u] - inset, lo[v] + inset),
                         (hi[u] - inset, hi[v] - inset), (lo[u] + inset, hi[v] - inset)):
                p = [0.0, 0.0, 0.0]
                p[k], p[u], p[v] = pos, a, b
                out.append(p)
            return out
        rings = [ring(back, 0.0)]
        if chamfer > 0:
            rings += [ring(front - sign * chamfer, 0.0), ring(front, chamfer)]
        else:
            rings.append(ring(front, 0.0))
        self.loft(rings, finish)

    def cyl(self, centre, axis, a0, a1, radius, finish, n=10, chamfer=0.0):
        """Cylinder along `axis` from a0 to a1 (coordinates on that axis); chamfer applies to the a1 end."""
        k = AXIS[axis]
        u, v = [i for i in range(3) if i != k]

        def ring(pos, r):
            out = []
            for i in range(n):
                t = 2 * math.pi * i / n
                p = [0.0, 0.0, 0.0]
                p[k], p[u], p[v] = pos, centre[u] + r * math.cos(t), centre[v] + r * math.sin(t)
                out.append(p)
            return out
        rings = [ring(a0, radius)]
        if chamfer > 0:
            rings += [ring(a1 - math.copysign(chamfer, a1 - a0), radius), ring(a1, radius - chamfer)]
        else:
            rings.append(ring(a1, radius))
        self.loft(rings, finish)

    def annulus(self, centre, axis, a0, a1, r_out, r_in, finish, n=24):
        k = AXIS[axis]
        u, v = [i for i in range(3) if i != k]

        def ring(pos, r):
            out = []
            for i in range(n):
                t = 2 * math.pi * i / n
                p = [0.0, 0.0, 0.0]
                p[k], p[u], p[v] = pos, centre[u] + r * math.cos(t), centre[v] + r * math.sin(t)
                out.append(p)
            return out
        a, b, c, d = ring(a0, r_out), ring(a1, r_out), ring(a1, r_in), ring(a0, r_in)
        for i in range(n):
            j = (i + 1) % n
            for p, q in ((a, b), (b, c), (c, d), (d, a)):
                self.poly([p[i], p[j], q[j], q[i]], finish)

    def prism(self, section, axis, a0, a1, finish):
        """Polygon `section` (pairs on the two other axes, in axis order) extruded from a0 to a1."""
        k = AXIS[axis]
        u, v = [i for i in range(3) if i != k]

        def ring(pos):
            out = []
            for a, b in section:
                p = [0.0, 0.0, 0.0]
                p[k], p[u], p[v] = pos, a, b
                out.append(p)
            return out
        self.loft([ring(a0), ring(a1)], finish)

    def build(self, collection):
        names = []
        for _, finish in self.faces:
            if finish not in names:
                names.append(finish)
        mesh = bpy.data.meshes.new(self.name)
        mesh.from_pydata([(x, -y, z) for x, y, z in self.verts], [], [f for f, _ in self.faces])
        for finish in names:
            if finish not in bpy.data.materials:
                raise ValueError(("Finish is not in the base", finish))
            mesh.materials.append(bpy.data.materials[finish])
        mesh.polygons.foreach_set("material_index", [names.index(finish) for _, finish in self.faces])
        mesh.polygons.foreach_set("use_smooth", [False] * len(self.faces))
        mesh.update()
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)     # every shell is closed: outward after this
        bm.to_mesh(mesh)
        bm.free()
        mesh.update()
        obj = bpy.data.objects.new(self.name, mesh)
        obj["h01_zone"], obj["h01_mounts"] = self.zone, json.dumps(self.mounts, ensure_ascii=False)
        if self.moves_with:
            obj["h01_moves_with"] = self.moves_with
        collection.objects.link(obj)
        PARTS.append(self)
        return obj


def head(part, centre, axis, sign, radius=0.8, height=0.14, finish=METAL, n=8):
    """A low fastener head standing `height` proud of the surface through `centre`."""
    k = AXIS[axis]
    part.cyl(centre, axis, centre[k], centre[k] + sign * height, radius, finish, n=n, chamfer=min(0.05, height / 2))


def spread(a, b, pitch):
    """Evenly spaced positions from a to b, about `pitch` apart, ends included."""
    count = max(1, round((b - a) / pitch))
    return [a + (b - a) * i / count for i in range(count + 1)]


# ---------------------------------------------------------------------------------------------- ceiling
ZC = 255.0                    # underside of the ceiling plate Ceiling_n00943
ZP = 254.5                    # underside of the liner panels
BAYS = (-143.0, -127.0, -42.0, 43.0, 127.0, 220.0, 313.0, 405.0)   # transverse joints
JOINT = 0.6                   # half of the 1.2 cm open joint
ROWS = {"inboard": (84.0, 189.4), "outboard": (190.6, 293.4)}
ALCOVE_Y = 237.6              # starboard outboard panels stop here in front of the door alcove (bays 1..3)


def liner_panel(group, label, x0, x1, y0, y1):
    """One 5 mm liner panel under the ceiling plate, with quarter-turn heads at its corners."""
    for x in (x0 + 2, (x0 + x1) / 2, x1 - 2):
        for y in (y0 + 2, (y0 + y1) / 2, y1 - 2):
            probe((x, y, 253.0), (0, 0, 1), "Ceiling_n00943", ZC, "z")   # from just under the liner: lockers stand higher than 200
    part = Part("ceiling", f"liner panel {label}", ["Ceiling_n00943"])
    part.slab((x0, y0, ZP), (x1, y1, ZC), "z", -1, 0.12, PANEL)
    inset = 3.5 if min(x1 - x0, y1 - y0) > 20 else 2.5
    xs = [x0 + inset, x1 - inset] if x1 - x0 < 70 else [x0 + inset, (x0 + x1) / 2, x1 - inset]
    ys = [y0 + inset, y1 - inset] if y1 - y0 < 130 else [y0 + inset, (y0 + y1) / 2, y1 - inset]
    if x1 - x0 < 20:
        xs = [(x0 + x1) / 2]
    for x in xs:
        for y in ys:
            if x in (xs[0], xs[-1]) or y in (ys[0], ys[-1]):
                head(part, (x, y, ZP), "z", -1, 0.9, 0.12)
    return part.build(group)


def under(panels, side, x0, x1):
    """Names of the liner panels of one side whose bay overlaps x0..x1."""
    return [panels[key].name for key in sorted(panels) if key[0] == side and key[1].isdigit()
            and BAYS[int(key[1])] < x1 and BAYS[int(key[1]) + 1] > x0]


def ceiling_panels(group):
    made = {}
    for i, (a, b) in enumerate(zip(BAYS, BAYS[1:])):
        x0, x1 = a + JOINT, b - JOINT
        for side, sign in (("S", 1), ("P", -1)):
            for row, (y0, y1) in ROWS.items():
                if side == "S" and row == "outboard" and 1 <= i <= 3:
                    y1 = ALCOVE_Y
                lo, hi = sorted((sign * y0, sign * y1))
                made[f"{side}{i} {row}"] = liner_panel(group, f"{side}{i} {row}", x0, x1, lo, hi)
    # the aisle field where no light tray hangs: aft of the aft tray and between the two trays
    for label, x0, x1 in (("C0 aisle aft closure", BAYS[0] + JOINT, BAYS[1] - JOINT),
                          ("C1 aisle aft", BAYS[1] + JOINT, -52.6), ("C2 aisle between trays", 152.6, 197.4)):
        made[label] = liner_panel(group, label, x0, x1, -82.8, 82.8)
    MEASURED["ceiling"] = dict(
        plate="Ceiling_n00943 underside z 255.0, X -145..410, |Y| < 295.4; PetrolPaint 0.075/0.125/0.145",
        lightTrays="Tray_n00962 X -50..150 and Tray_n00946 X 200..400, |Y| <= 80, housings z 251, light strips z 249.8",
        cove="Soffit_n009431 / -1: sloped cove from (|Y| 295.4, z 255) down to (|Y| 322, z 245.1)",
        alcove="Soffit_n01173_alcove: door alcove X -125..125, Y >= 240, ceiling z 276, entry light Y 244..262",
        linerUndersideZ=ZP, jointCm=2 * JOINT, bays=list(BAYS), rows=ROWS, alcoveLimitY=ALCOVE_Y, panels=len(made))
    return made


def ceiling_strips(group, panels):
    """Capping strips over the longitudinal joints at |Y| = 190, screwed every 30 cm."""
    for side, sign in (("starboard", 1), ("port", -1)):
        for k, (x0, x1) in enumerate(((BAYS[0] + JOINT, BAYS[3] - JOINT), (BAYS[3] + JOINT, BAYS[5] - JOINT),
                                      (BAYS[5] + JOINT, BAYS[7] - JOINT)), 1):
            part = Part("ceiling", f"{side} longitudinal capping strip {k}", under(panels, side[0].upper(), x0, x1))
            y = sign * 190.0
            part.slab((x0, y - 1.8, 254.1), (x1, y + 1.8, ZP), "z", -1, 0.1, FRAME)
            for x in spread(x0 + 4, x1 - 4, 30):
                head(part, (x, y, 254.1), "z", -1, 0.55, 0.08)
            part.build(group)


def return_grille(group, label, cx, cy, panel):
    part = Part("ceiling", f"{label} return-air grille", [panel.name])
    lx, ly, bar, top = 31.0, 13.0, 2.2, 252.9
    for lo, hi in (((cx - lx, cy - ly, top), (cx + lx, cy - ly + bar, ZP)), ((cx - lx, cy + ly - bar, top), (cx + lx, cy + ly, ZP)),
                   ((cx - lx, cy - ly + bar, top), (cx - lx + bar, cy + ly - bar, ZP)),
                   ((cx + lx - bar, cy - ly + bar, top), (cx + lx, cy + ly - bar, ZP))):
        part.box(lo, hi, FRAME)
    part.box((cx - lx + bar, cy - ly + bar, 254.3), (cx + lx - bar, cy + ly - bar, ZP), DARK)   # dark throat plate
    span = 2 * (ly - bar)
    for i in range(9):                                       # blades running fore and aft, tilted 35 degrees
        y = cy - ly + bar + span * (i + 0.5) / 9
        part.prism([(y - 0.95, 253.05), (y - 0.75, 253.05), (y + 0.95, 254.3), (y + 0.75, 254.3)],
                   "x", cx - lx + bar, cx + lx - bar, CERAMIC)
    for x in (cx - lx + 1.1, cx + lx - 1.1):
        for y in (cy - ly + 1.1, cy + ly - 1.1):
            head(part, (x, y, top), "z", -1, 0.5, 0.08)
    MEASURED.setdefault("ceiling fittings", {})[part.name] = dict(centre=[cx, cy], sizeCm=[62, 26], depthCm=1.6, blades=9)
    return part.build(group)


def service_cover(group, label, cx, cy, panel):
    part = Part("ceiling", f"{label} service cover", [panel.name])
    part.slab((cx - 22, cy - 16, 254.05), (cx + 22, cy + 16, ZP), "z", -1, 0.1, FRAME)
    part.slab((cx - 19.5, cy - 13.5, 253.75), (cx + 19.5, cy + 13.5, 254.05), "z", -1, 0.12, CERAMIC)
    for x in (cx - 16.5, cx, cx + 16.5):
        for y in (cy - 10.5, cy + 10.5):
            head(part, (x, y, 253.75), "z", -1, 0.9, 0.1)
    MEASURED.setdefault("ceiling fittings", {})[part.name] = dict(centre=[cx, cy], surroundCm=[44, 32], lidCm=[39, 27])
    return part.build(group)


def grab_rail(group, panels):
    """Overhead grab rail beside the aisle, in front of the airlock door (starboard, Y 104)."""
    y, z, x0, x1 = 104.0, 248.6, -110.0, 110.0
    part = Part("ceiling", "starboard aisle grab rail", [panels[f"S{i} inboard"].name for i in (1, 2, 3)])
    part.cyl((0, y, z), "x", x0, x1, 1.2, METAL, n=12)
    part.cyl((0, y, z), "x", x0, x0 - 0.8, 1.2, METAL, n=12, chamfer=0.5)
    part.cyl((0, y, z), "x", x1, x1 + 0.8, 1.2, METAL, n=12, chamfer=0.5)
    for x in (-100.0, 0.0, 100.0):
        part.cyl((x, y, 0), "z", z, 254.1, 0.85, METAL, n=10)
        part.cyl((x, y, 0), "z", ZP, 254.1, 2.6, FRAME, n=14, chamfer=0.12)
    MEASURED["grab rail"] = dict(y=y, xFromTo=[x0, x1], tubeDiameterCm=2.4, undersideZ=round(z - 1.2, 2),
                                 heightAboveDeckCm=round(z - 1.2 - 1.72, 2), posts=3,
                                 note="underside stays above the lowest existing ceiling element of the room (cove foot z 245.1)")
    return part.build(group)


def raceway(group, panels):
    """Snap-cover cable raceway beside the aisle on the port side (Y -104), one length per liner bay group."""
    y0, y1 = -106.5, -101.5
    for k, (x0, x1) in enumerate(((BAYS[0] + JOINT, BAYS[2] - JOINT), (BAYS[2] + JOINT, BAYS[4] - JOINT),
                                  (BAYS[4] + JOINT, BAYS[6] - JOINT), (BAYS[6] + JOINT, BAYS[7] - JOINT)), 1):
        part = Part("ceiling", f"port aisle raceway length {k}", [n for n in under(panels, "P", x0, x1) if "inboard" in n])
        part.slab((x0 + 1.0, y0, 252.4), (x1 - 1.0, y1, ZP), "z", -1, 0.35, CERAMIC)
        for x in (x0, x1 - 1.6):                              # end collars
            part.slab((x, y0 - 0.5, 252.2), (x + 1.6, y1 + 0.5, ZP), "z", -1, 0.15, FRAME)
        part.build(group)
    MEASURED["raceway"] = dict(y=[y0, y1], depthCm=2.1, lengths=4)


# ------------------------------------------------------------------------------------------------- door
JAMB_Y = 321.0                # habitat face of both jambs
LEAF_Y = 327.0                # habitat face of both leaves
DOOR_TOP = 246.0              # visible height: the orange rail crosses in front of the door at z 248.5


def door_frame(group):
    for label, s, jamb in (("forward", 1, "BoardingJamb-1"), ("aft", -1, "BoardingJamb1")):
        for x in (92.0, 101.0, 112.0):
            probe((s * x, 250, 120), (0, 1, 0), jamb, JAMB_Y, "y")
        probe((s * 80, 324, 120), (s, 0, 0), jamb, s * 89.0, "x")
        part = Part("door", f"{label} jamb seal retainer, trim bands and screws", [jamb])
        x0, x1 = sorted((s * 90.2, s * 93.0))
        part.slab((x0, 320.6, 4.0), (x1, JAMB_Y, DOOR_TOP), "y", -1, 0.1, FRAME)
        for z in spread(12.0, DOOR_TOP - 8.0, 33):
            head(part, (s * 91.6, 320.6, z), "y", -1, 0.55, 0.1)
        for z in (96.0, 188.0):
            x0, x1 = sorted((s * 93.6, s * 112.8))
            part.slab((x0, 320.7, z - 0.6), (x1, JAMB_Y, z + 0.6), "y", -1, 0.08, FRAME)
        part.build(group)
        part = Part("door", f"{label} jamb reveal wiper seal", [jamb])
        x0, x1 = sorted((s * 87.9, s * 89.0))
        part.box((x0, 321.5, 3.0), (x1, 323.2, DOOR_TOP), SEAL)
        part.build(group)
        part = Part("door", f"{label} jamb kick shoe", [jamb])
        x0, x1 = sorted((s * 93.6, s * 112.5))
        part.slab((x0, 319.9, 2.4), (x1, JAMB_Y, 16.0), "y", -1, 0.3, METAL)
        for x in (s * 97.0, s * 109.0):
            head(part, (x, 319.9, 9.2), "y", -1, 0.7, 0.12, FRAME)
        part.build(group)
    # status indicator position and control plate: forward jamb, the side the crew reaches walking aft
    part = Part("door", "forward jamb status indicator bezel, two dark lenses", ["BoardingJamb-1"])
    part.slab((97.0, 320.2, 150.0), (106.0, JAMB_Y, 166.0), "y", -1, 0.25, FRAME)
    for z in (154.4, 161.6):
        part.cyl((101.5, 0, z), "y", 320.2, 320.05, 1.7, DARK, n=14)
    part.build(group)
    part = Part("door", "forward jamb control plate with press pad", ["BoardingJamb-1"])
    part.slab((96.5, 320.4, 108.0), (106.5, JAMB_Y, 128.0), "y", -1, 0.2, METAL)
    part.slab((98.5, 320.15, 112.0), (104.5, 320.4, 120.0), "y", -1, 0.1, DARK)
    for x in (97.7, 105.3):
        for z in (109.3, 126.7):
            head(part, (x, 320.4, z), "y", -1, 0.45, 0.08, FRAME)
    part.build(group)


def door_threshold(group):
    for x, name in ((0.0, "Grip_n00772"), (-100.0, "Grip_n00776")):
        probe((x, 315, 50), (0, 0, -1), name, 1.72, "z")
    KEEP_CLEAR.append((-88.0, 88.0, 311.0, 320.6))
    part = Part("door", "threshold plate with grip ribs", ["Grip_n00772", "Grip_n00776", "Deck_n00772", "Deck_n00776"])
    part.slab((-88.0, 311.0, 1.72), (88.0, 320.6, 2.0), "z", 1, 0.15, FRAME)
    for i in range(5):
        y = 312.6 + 1.6 * i
        part.box((-85.0, y - 0.4, 2.0), (85.0, y + 0.4, 2.12), METAL)
    MEASURED["door threshold"] = dict(topZ=2.12, gripZ=1.72, frameZ=1.65, riseOverFrameCm=0.47)
    part.build(group)


def door_leaves(group):
    """Parts that ride on the leaves. They are drawn in the closed pose and must be bound to the leaf nodes."""
    for label, s, leaf, node in (("aft", -1, "HabitatMesh_1116", "n01115"), ("forward", 1, "HabitatMesh_1128", "n01127")):
        for x, z in ((12.5, 113.0), (45.0, 160.0), (46.0, 18.0), (80.0, 200.0)):
            probe((s * x, 250, z), (0, 1, 0), leaf, LEAF_Y, "y")
        part = Part("door", f"{label} leaf flush pull", [leaf], node)
        x0, x1 = sorted((s * 9.0, s * 16.0))
        part.slab((x0, 326.45, 100.0), (x1, LEAF_Y, 126.0), "y", -1, 0.2, METAL)
        x0, x1 = sorted((s * 10.5, s * 14.5))
        part.slab((x0, 326.35, 102.5), (x1, 326.45, 123.5), "y", -1, 0.05, DARK)     # reads as the finger recess
        part.build(group)
        part = Part("door", f"{label} leaf viewport ring, dark glass and bolts", [leaf], node)
        centre = (s * 45.0, 0, 160.0)
        part.annulus(centre, "y", LEAF_Y, 326.2, 13.0, 10.5, METAL)
        part.cyl(centre, "y", LEAF_Y, 326.65, 10.5, DARK, n=24)
        for i in range(8):
            t = math.pi / 8 + 2 * math.pi * i / 8
            head(part, (centre[0] + 11.75 * math.cos(t), 326.2, centre[2] + 11.75 * math.sin(t)), "y", -1, 0.5, 0.1, FRAME, 6)
        part.build(group)
        part = Part("door", f"{label} leaf kick plate", [leaf], node)
        x0, x1 = sorted((s * 6.0, s * 86.0))
        part.slab((x0, 326.65, 5.0), (x1, LEAF_Y, 32.0), "y", -1, 0.15, FRAME)
        for x in spread(x0 + 4, x1 - 4, 24):
            for z in (8.0, 29.0):
                head(part, (x, 326.65, z), "y", -1, 0.5, 0.08)
        part.build(group)
    MEASURED["door"] = dict(
        jambFaceY=JAMB_Y, leafFaceY=LEAF_Y, openingX=[-89.0, 89.0], leafRecessBehindJambCm=6.0,
        closedLeavesX=[[-90.0, 0.0], [0.0, 90.0]], travelPerLeafCm=95.0, openLeavesX=[[-185.0, -95.0], [95.0, 185.0]],
        meetingStrip="part_01093 on the aft leaf, 3.3 cm proud of the leaf face, rides into the aft jamb when open",
        leafPartsMaxProudCm=0.9, visibleTopZ=DOOR_TOP,
        headerNote="CargoMesh_0941 (orange rail, Y 313.5..320.5, z 248.5..255.5) crosses in front of the door head")


# ------------------------------------------------------------------------------------------------- wall
def reading_lamp(group, panels):
    """Reading lamp shape above the table, hung from the starboard outboard liner panel S4. No emission."""
    cx, cy = 196.0, 276.0
    part = Part("wall", "table reading lamp, ceiling plate, stems and head", [panels["S4 outboard"].name])
    part.slab((cx - 15, cy - 6, 254.0), (cx + 15, cy + 6, ZP), "z", -1, 0.15, FRAME)
    for x in (cx - 10, cx + 10):
        part.cyl((x, cy, 0), "z", 254.0, 246.6, 0.9, METAL, n=10)
    part.cyl((0, cy, 244.2), "x", cx - 18, cx + 18, 3.4, CERAMIC, n=16)
    for x, d in ((cx - 18, -0.5), (cx + 18, 0.5)):
        part.cyl((0, cy, 244.2), "x", x, x + d, 3.4, FRAME, n=16, chamfer=0.3)
    part.box((cx - 15, cy - 2.3, 240.55), (cx + 15, cy + 2.3, 241.2), PANEL)       # diffuser, unlit
    MEASURED["reading lamp"] = dict(centre=[cx, cy], headZ=[240.55, 247.6], hungFrom="liner panel S4 outboard",
                                    note="the dining wall of the client (about Y 296, not in the base) is 16 cm outboard of the head")
    return part.build(group)


def wall_service_port(group):
    for x, z in ((362.0, 84.0), (373.0, 98.0), (384.0, 112.0)):
        probe((x, 100, z), (0, 1, 0), "Wall_n00039_panel_lower", 308.6, "y")
    part = Part("wall", "life-support bay service port, surround, lid and quarter-turns", ["Wall_n00039_panel_lower"])
    part.slab((361.0, 308.1, 82.0), (385.0, 308.6, 114.0), "y", -1, 0.12, FRAME)
    part.slab((362.8, 307.8, 83.8), (383.2, 308.1, 112.2), "y", -1, 0.12, CERAMIC)
    for x in (365.4, 380.6):
        for z in (86.4, 109.6):
            head(part, (x, 307.8, z), "y", -1, 0.9, 0.1)
    part.slab((370.5, 307.65, 96.6), (375.5, 307.8, 99.4), "y", -1, 0.05, DARK)        # finger pull
    MEASURED["wall service port"] = dict(panel="Wall_n00039_panel_lower, face Y 308.6, X 358..388, z 66..144.5",
                                         surroundXZ=[[361, 82], [385, 114]])
    return part.build(group)


# ------------------------------------------------------------------------------------------------- deck
KEEP_CLEAR = []               # footprints (x0, x1, y0, y1) of treads, mats and the threshold: no fastener head there


def on_deck(x, y, name, z):
    """True when the first surface below (x, y) is that deck part at that height (nothing stands on it)."""
    if any(x0 - 1.5 < x < x1 + 1.5 and y0 - 1.5 < y < y1 + 1.5 for x0, x1, y0, y1 in KEEP_CLEAR):
        return False
    point, hit = probe((x, y, 40.0), (0, 0, -1))
    return hit == name and abs(point[2] - z) < 0.04


def deck_fasteners(group):
    doc = {}
    for obj in sorted((o for o in bpy.data.objects if o.get("ship_name", "").startswith("Deck_n0077")), key=lambda o: o.name):
        lo = [min(c[i] for c in obj.bound_box) for i in range(3)]
        hi = [max(c[i] for c in obj.bound_box) for i in range(3)]
        x0, x1, y0, y1 = max(lo[0], -186.0), hi[0], -hi[1], -lo[1]          # ship Y = -Blender y
        if x1 - x0 < 30:
            continue
        name = obj["ship_name"]
        part = Part("deck", f"flush fasteners on {name}", [name])
        spots = [(x, y) for y in (y0 + 2.25, y1 - 2.25) for x in spread(x0 + 2.25, x1 - 2.25, 41)]
        spots += [(x, y) for x in ((x0 + 2.25, x1 - 2.25) if lo[0] > -186 else (x1 - 2.25,))
                  for y in spread(y0 + 2.25, y1 - 2.25, 40)[1:-1]]
        count = 0
        for x, y in spots:
            if on_deck(x, y, name, 1.65):
                head(part, (x, y, 1.65), "z", 1, 0.75, 0.15)
                count += 1
        if count:
            part.build(group)
            doc[name] = dict(fasteners=count, leftOutUnderFurnitureOrNewParts=len(spots) - count)
    for short in ("HabitatMesh_0765", "HabitatMesh_0766", "HabitatMesh_0767", "HabitatMesh_0768"):
        obj = bpy.data.objects[base_name(short)]
        lo = [min(c[i] for c in obj.bound_box) for i in range(3)]
        hi = [max(c[i] for c in obj.bound_box) for i in range(3)]
        x0, x1, y0, y1 = lo[0], min(hi[0], 404.0), -hi[1], -lo[1]
        part = Part("deck", f"flush fasteners on forward deck tile {short}", [short])
        spots = [(x, y) for y in (y0 + 3.0, y1 - 3.0) for x in spread(x0 + 3.0, x1 - 3.0, 44)]
        spots += [(x, y) for x in (x0 + 3.0, x1 - 3.0) for y in spread(y0 + 3.0, y1 - 3.0, 40)[1:-1]]
        count = 0
        for x, y in spots:
            if on_deck(x, y, short, 1.65):
                head(part, (x, y, 1.65), "z", 1, 0.75, 0.15)
                count += 1
        if count:
            part.build(group)
            doc[short] = dict(fasteners=count, leftOutUnderFurnitureOrNewParts=len(spots) - count)
    MEASURED["deck fasteners"] = dict(headDiameterCm=1.5, proudCm=0.15, panels=doc,
                                      deck="Deck_n0077x frames top z 1.65 with DeckGrip insets top z 1.72 (X -319..179); "
                                           "forward tiles HabitatMesh_0765..0768 top z 1.65 (X 182..428)")


def tread(group, label, x0, x1, base, z, frame_finish, rib_finish):
    for x in (x0 + 2, (x0 + x1) / 2, x1 - 2):
        for y in (-64.0, 0.0, 64.0):
            probe((x, y, 40), (0, 0, -1), base, z, "z")
    KEEP_CLEAR.append((x0, x1, -66.0, 66.0))
    part = Part("deck", f"{label} door anti-slip tread", [base])
    y0, y1 = -66.0, 66.0
    for lo, hi in (((x0, y0), (x1, y0 + 1.6)), ((x0, y1 - 1.6), (x1, y1)), ((x0, y0 + 1.6), (x0 + 1.6, y1 - 1.6)),
                   ((x1 - 1.6, y0 + 1.6), (x1, y1 - 1.6))):
        part.box((lo[0], lo[1], z), (hi[0], hi[1], z + 0.28), frame_finish)
    for x in spread(x0 + 4.2, x1 - 4.2, 5.6):
        part.slab((x - 1.2, y0 + 2.6, z), (x + 1.2, y1 - 2.6, z + 0.4), "z", 1, 0.12, rib_finish)
    MEASURED.setdefault("treads", {})[label] = dict(x=[x0, x1], y=[y0, y1], on=base, baseZ=z, topZ=round(z + 0.4, 2))
    return part.build(group)


def mat(group, label, x0, x1, y0, y1, bases, z):
    for x in (x0 + 3, (x0 + x1) / 2, x1 - 3):
        for y in (y0 + 3, y1 - 3):
            point, name = probe((x, y, 40), (0, 0, -1))
            if name not in bases or point[2] > z + 0.04:
                raise ValueError(("Mat footprint is not free deck", label, x, y, name, point))
    KEEP_CLEAR.append((x0, x1, y0, y1))
    part = Part("deck", f"{label} ribbed mat with edge trim", bases)
    part.slab((x0 + 1.2, y0 + 1.2, z), (x1 - 1.2, y1 - 1.2, z + 0.3), "z", 1, 0.1, CERAMIC)
    for y in spread(y0 + 4.5, y1 - 4.5, 5.5):
        part.box((x0 + 3.0, y - 1.0, z + 0.3), (x1 - 3.0, y + 1.0, z + 0.4), CERAMIC)
    for lo, hi in (((x0, y0), (x1, y0 + 1.2)), ((x0, y1 - 1.2), (x1, y1)), ((x0, y0 + 1.2), (x0 + 1.2, y1 - 1.2)),
                   ((x1 - 1.2, y0 + 1.2), (x1, y1 - 1.2))):
        part.slab((lo[0], lo[1], z), (hi[0], hi[1], z + 0.36), "z", 1, 0.1, FRAME)
    MEASURED.setdefault("mats", {})[label] = dict(x=[x0, x1], y=[y0, y1], baseZ=z, topZ=round(z + 0.4, 2))
    return part.build(group)


def build():
    if any(c.name.startswith("H01 |") for c in bpy.data.collections):
        raise ValueError("H01 parts are already in this scene")
    missing = [f for f in FINISHES if f not in bpy.data.materials]
    if missing:
        raise ValueError(("Finishes missing from the base", missing))
    group = bpy.data.collections.new(GROUP)
    bpy.context.scene.collection.children.link(group)
    panels = ceiling_panels(group)
    ceiling_strips(group, panels)
    return_grille(group, "starboard", 85.0, 137.0, panels["S3 inboard"])
    return_grille(group, "port", 266.5, -137.0, panels["P5 inboard"])
    service_cover(group, "starboard", 266.5, 137.0, panels["S5 inboard"])
    service_cover(group, "port", 85.0, -137.0, panels["P3 inboard"])
    grab_rail(group, panels)
    raceway(group, panels)
    door_frame(group)
    door_threshold(group)
    door_leaves(group)
    reading_lamp(group, panels)
    wall_service_port(group)
    tread(group, "aft (hold)", -146.0, -104.0, "Grip_n00774", 1.72, FRAME, METAL)
    tread(group, "forward (flight deck)", 352.0, 394.0, "HabitatMesh_0766", 1.65, FRAME, GRIP)
    mat(group, "galley front", -125.0, 5.0, -186.0, -148.0, ["Grip_n00769", "Grip_n00773", "Deck_n00769", "Deck_n00773"], 1.72)
    mat(group, "bunk front", 190.0, 334.0, -170.0, -134.0, ["HabitatMesh_0765"], 1.65)
    deck_fasteners(group)           # last: heads are left out under the treads, mats and threshold
    DROPPED.append(dict(
        item="panel seams and trims on the dining wall between the screen and the cabinet (starboard, X about 101..292)",
        reason="that wall is not in import-manifest.json: the client shows a later dining installation there (beige "
               "three-tier panelling, larger screen, photographs, wider table) while the base holds the earlier desk. "
               "Its face could only be estimated from the two survey photographs (Y about 296, +-8 cm); a seam strip "
               "placed on an estimate would float or sink. The lamp and the service port were put on surfaces the base "
               "does contain."))
    return PARTS
