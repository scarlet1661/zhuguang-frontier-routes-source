"""Habitat H02 (ZG-K01-HAB-H02-FULL-DENSITY): new parts for the whole habitat bay, X -191..453.

Everything is added; no base object is touched. Ship centimetres throughout (+X nose, +Y starboard, Z up).
Every mounting surface is measured by a ray in the base scene before a part is put on it. The base also
carries the client keep-out boxes (parts whose mesh was replaced by later installs, moving doors, the star
map on the berth ceiling); a ray that meets one of those first means "not a known surface" and the part
is left out and listed, never placed blind. No lettering, no emission, no new finish.
"""
import math
import sys

sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Vector

import kit
from kit import Shape, basis, define, fillet, place, spread, unique

PANEL = "mat_0234"    # PanelPaint    wall panels
CERAMIC = "mat_0232"  # CeramicPaint  soffits, light tray covers
FRAME = "mat_0233"    # FrameMetal    deck frames, tray bezels
GRIP = "mat_0235"     # DeckGrip      deck insets
SEAL = "mat_0230"     # Seals
METAL = "mat_0032"    # bright metal  door header, light bars
DARK = "mat_0081"     # dark          meeting-edge strip of the airlock door
ORANGE = "mat_0033"   # safety orange the two rails along the coves
FINISHES = (PANEL, CERAMIC, FRAME, GRIP, SEAL, METAL, DARK, ORANGE)
AXIS = kit.AXIS
CEIL = basis(z=(0, 0, -1), x=(1, 0, 0))
SKIPPED = []


def wall(normal):
    """Local frame of a wall fitting: z out of the wall, y up, x horizontal."""
    n = np.array(normal, dtype="f8")
    return np.column_stack([np.cross((0, 0, 1), n), (0, 0, 1), n])


def hit(origin, direction):
    p, full = kit.surface(origin, direction)
    if p is None:
        return None, None
    return p, bpy.data.objects[full].get("ship_name", full)


def match(name, names):
    return name is not None and any(name == n or (n.endswith("*") and name.startswith(n[:-1])) for n in names)


def found(origin, direction, names, axis, at, tolerance=0.06):
    p, name = hit(origin, direction)
    return p is not None and match(name, names) and abs(p[AXIS[axis]] - at) <= tolerance


def need(origin, direction, names, axis, at, tolerance=0.06):
    p, name = hit(origin, direction)
    if p is None or not match(name, names) or abs(p[AXIS[axis]] - at) > tolerance:
        raise ValueError(("Mounting surface is not where expected", origin, direction, name, p, names, at))
    return name


def face_free(points, direction, names, axis, at, label):
    """True when every probe meets the named surface at `at`; otherwise the item is recorded as left out."""
    for o in points:
        p, name = hit(o, direction)
        if p is None or not match(name, names) or abs(p[AXIS[axis]] - at) > 0.06:
            SKIPPED.append(dict(item=label, probe=[round(v, 2) for v in o], met=name,
                                at=[round(v, 2) for v in p] if p else None, wanted=list(names)))
            return False
    return True


def head(shape, centre, axis, sign, radius=0.8, height=0.14, finish=METAL, n=8):
    k = AXIS[axis]
    shape.cyl(centre, axis, centre[k], centre[k] + sign * height, radius, finish, n=n, chamfer=min(0.05, height / 2))


def moved(shape, at, rot):
    out = Shape()
    r, t = np.array(rot, dtype="f8"), np.array(at, dtype="f8")
    out.verts = [tuple(r @ np.array(v) + t) for v in shape.verts]
    out.faces = list(shape.faces)
    return out


# ================================================================================================ ceiling
ZC, ZP = 255.0, 254.5
BAYS = (-143.0, -127.0, -42.0, 43.0, 127.0, 220.0, 313.0, 405.0)
JOINT = 0.6
ROWS = {"inboard": (84.0, 189.4), "outboard": (190.6, 293.4)}
ALCOVE_Y = 237.6
STAR_X = (146.4, 286.6)        # opening left in the liner under the star map (zone X 148..285, Y <= -153)
STAR_Y = -151.6
LINER = {}


def liner_key(w, d):
    def make():
        s = Shape().slab((-w / 2, -d / 2, 0), (w / 2, d / 2, 0.5), "z", 1, 0.12, PANEL)
        inset = 3.5 if min(w, d) > 20 else 2.5
        xs = [-w / 2 + inset, w / 2 - inset] if w < 70 else [-w / 2 + inset, 0.0, w / 2 - inset]
        ys = [-d / 2 + inset, d / 2 - inset] if d < 130 else [-d / 2 + inset, 0.0, d / 2 - inset]
        if w < 20:
            xs = [0.0]
        for x in xs:
            for y in ys:
                if x in (xs[0], xs[-1]) or y in (ys[0], ys[-1]):
                    head(s, (x, y, 0.5), "z", 1, 0.9, 0.12)
        return s
    return define(f"liner panel {w:.1f} x {d:.1f}", make)


def liner(label, x0, x1, y0, y1):
    for x in (x0 + 2, (x0 + x1) / 2, x1 - 2):
        for y in (y0 + 2, (y0 + y1) / 2, y1 - 2):
            need((x, y, 253.0), (0, 0, 1), ["Ceiling_n00943"], "z", ZC)
    name = place(liner_key(round(x1 - x0, 1), round(y1 - y0, 1)), "ceiling", f"liner panel {label}",
                 ((x0 + x1) / 2, (y0 + y1) / 2, ZC), ["Ceiling_n00943"],
                 "quarter-turn fasteners into inserts of the ceiling plate",
                 "5 mm liner panel: breaks the bare ceiling plate into removable service panels", rot=CEIL)
    LINER[label] = (name, x0, x1, y0, y1)
    return name


def over(x0, x1, y0, y1):
    """Liner panels overlapping a rectangle."""
    out = [n for n, a, b, c, d in LINER.values() if a < x1 and b > x0 and c < y1 and d > y0]
    if not out:
        raise ValueError(("No liner panel over", x0, x1, y0, y1))
    return out


def ceiling_panels():
    for i, (a, b) in enumerate(zip(BAYS, BAYS[1:])):
        x0, x1 = a + JOINT, b - JOINT
        for side, sign in (("S", 1), ("P", -1)):
            for row, (y0, y1) in ROWS.items():
                if side == "S" and row == "outboard" and 1 <= i <= 3:
                    y1 = ALCOVE_Y
                if side == "P" and i in (4, 5):
                    if row == "outboard":
                        continue
                    y1 = -STAR_Y - 1.2                       # inboard panel stops short of the star map
                lo, hi = sorted((sign * y0, sign * y1))
                liner(f"{side}{i} {row}", x0, x1, lo, hi)
    liner("P4 closure aft of the star map", BAYS[4] + JOINT, STAR_X[0], -293.4, STAR_Y)
    liner("P5 closure forward of the star map", STAR_X[1], BAYS[6] - JOINT, -293.4, STAR_Y)
    liner("C0 aisle aft closure", BAYS[0] + JOINT, BAYS[1] - JOINT, -82.8, 82.8)
    liner("C1 aisle aft", BAYS[1] + JOINT, -52.6, -82.8, 82.8)
    liner("C2 aisle between trays", 152.6, 197.4, -82.8, 82.8)
    kit.measured("ceiling", dict(
        plate="Ceiling_n00943 underside z 255.0, X -145..410, |Y| < 295.4",
        lightTrays="Tray_n00962 X -50..150 and Tray_n00946 X 200..400, |Y| <= 80, housings z 251, light strips z 249.8",
        linerUndersideZ=ZP, jointCm=2 * JOINT, bays=list(BAYS), rows=ROWS, alcoveLimitY=ALCOVE_Y,
        starMapOpening=dict(x=list(STAR_X), yFrom=STAR_Y, yTo="cove", why="the star map is drawn on the ceiling plate itself "
                            "(client-state zone X 148..285, Y -312..-153): the liner leaves it open and frames the opening"),
        panels=len(LINER)))


def ceiling_trim():
    def strip_key(length):
        def make():
            s = Shape().slab((-length / 2, -1.8, 0), (length / 2, 1.8, 0.4), "z", 1, 0.1, FRAME)
            for x in spread(-length / 2 + 4, length / 2 - 4, 30):
                head(s, (x, 0, 0.4), "z", 1, 0.55, 0.08)
            return s
        return define(f"capping strip {length:.1f}", make)
    runs = {"starboard": ((BAYS[0], BAYS[3]), (BAYS[3], BAYS[5]), (BAYS[5], BAYS[7])),
            "port": ((BAYS[0], BAYS[3]), (BAYS[3], BAYS[4]), (BAYS[6], BAYS[7]))}
    for side, sign in (("starboard", 1), ("port", -1)):
        for k, (a, b) in enumerate(runs[side], 1):
            x0, x1, y = a + JOINT, b - JOINT, sign * 190.0
            place(strip_key(round(x1 - x0, 1)), "ceiling", f"{side} longitudinal capping strip {k}", ((x0 + x1) / 2, y, ZP),
                  over(x0, x1, y - 1.8, y + 1.8), "screwed through the joint every 30 cm",
                  "covers the open joint between the inboard and outboard liner rows", rot=CEIL)
    # frame of the star-map opening: three angle trims on the panels that border it
    # (2.2 cm wide: the panel fasteners stand 2.6 cm in from the panel edge)
    for name, lo, hi in (("aft", (STAR_X[0] - 2.2, -293.0), (STAR_X[0], STAR_Y)),
                         ("forward", (STAR_X[1], -293.0), (STAR_X[1] + 2.2, STAR_Y)),
                         ("inboard", (STAR_X[0] - 2.2, STAR_Y + 1.2), (STAR_X[1] + 2.2, STAR_Y + 3.4))):
        s = Shape().slab((lo[0], lo[1], 254.1), (hi[0], hi[1], ZP), "z", -1, 0.1, FRAME)
        long_x = hi[0] - lo[0] > hi[1] - lo[1]
        for v in spread((lo[0] if long_x else lo[1]) + 4, (hi[0] if long_x else hi[1]) - 4, 28):
            c = (v, (lo[1] + hi[1]) / 2, 254.1) if long_x else ((lo[0] + hi[0]) / 2, v, 254.1)
            head(s, c, "z", -1, 0.35, 0.08)
        unique("ceiling", f"star map opening edge trim, {name}", s, over(lo[0], hi[0], lo[1], hi[1]),
               "screwed to the liner panel edge", "finishes the cut edge of the liner around the star map")


def ceiling_fittings():
    def grille():
        s, lx, ly, bar = Shape(), 31.0, 13.0, 2.2
        for lo, hi in (((-lx, -ly), (lx, -ly + bar)), ((-lx, ly - bar), (lx, ly)), ((-lx, -ly + bar), (-lx + bar, ly - bar)),
                       ((lx - bar, -ly + bar), (lx, ly - bar))):
            s.box((lo[0], lo[1], 0), (hi[0], hi[1], 1.6), FRAME)
        s.box((-lx + bar, -ly + bar, 0), (lx - bar, ly - bar, 0.2), DARK)
        span = 2 * (ly - bar)
        for i in range(9):
            y = -ly + bar + span * (i + 0.5) / 9
            s.prism([(y - 0.95, 1.45), (y - 0.75, 1.45), (y + 0.95, 0.2), (y + 0.75, 0.2)], "x", -lx + bar, lx - bar, CERAMIC)
        for x in (-lx + 1.1, lx - 1.1):
            for y in (-ly + 1.1, ly - 1.1):
                head(s, (x, y, 1.6), "z", 1, 0.5, 0.08)
        return s

    def cover():
        s = Shape().slab((-22, -16, 0), (22, 16, 0.45), "z", 1, 0.1, FRAME)
        s.slab((-19.5, -13.5, 0.45), (19.5, 13.5, 0.75), "z", 1, 0.12, CERAMIC)
        for x in (-16.5, 0, 16.5):
            for y in (-10.5, 10.5):
                head(s, (x, y, 0.75), "z", 1, 0.9, 0.1)
        return s

    def detector():
        s = Shape().cyl((0, 0, 0), "z", 0, 0.8, 5.5, CERAMIC, n=20)
        s.annulus((0, 0, 0), "z", 0.8, 1.1, 5.3, 5.0, DARK, n=20)
        s.cone((0, 0, 0), "z", 0.8, 2.6, 5.0, 3.6, PANEL, n=20)
        s.cyl((0, 0, 0), "z", 2.6, 3.0, 3.6, PANEL, n=20, chamfer=0.2)
        s.cyl((2.4, 0, 0), "z", 3.0, 3.1, 0.4, DARK, n=8)
        return s

    def speaker():
        s = Shape().annulus((0, 0, 0), "z", 0, 0.8, 8.0, 6.8, FRAME)
        s.cyl((0, 0, 0), "z", 0, 0.35, 6.8, DARK, n=24)
        for y in (-4.0, -2.0, 0.0, 2.0, 4.0):
            h = math.sqrt(6.6 ** 2 - y ** 2)
            s.box((-h, y - 0.35, 0.35), (h, y + 0.35, 0.6), METAL)
        for i in range(4):
            t = math.pi / 4 + i * math.pi / 2
            head(s, (7.4 * math.cos(t), 7.4 * math.sin(t), 0.8), "z", 1, 0.4, 0.08)
        return s

    def nozzle():
        s = Shape().cyl((0, 0, 0), "z", 0, 0.5, 2.4, FRAME, n=14)
        s.cyl((0, 0, 0), "z", 0.5, 2.4, 0.9, METAL, n=10)
        s.cone((0, 0, 0), "z", 2.4, 3.0, 0.9, 2.0, METAL, n=12)
        s.cyl((0, 0, 0), "z", 3.0, 3.2, 2.0, METAL, n=12)
        return s

    def downlight():
        s = Shape().annulus((0, 0, 0), "z", 0, 1.2, 7.0, 5.6, FRAME)
        s.cyl((0, 0, 0), "z", 0, 0.5, 5.6, CERAMIC, n=24)
        for i in range(3):
            t = math.pi / 2 + i * 2 * math.pi / 3
            head(s, (6.3 * math.cos(t), 6.3 * math.sin(t), 1.2), "z", 1, 0.35, 0.06)
        return s

    define("recessed downlight fitting", downlight)
    define("return-air grille 62 x 26", grille)
    define("ceiling service cover 44 x 32", cover)
    define("smoke detector", detector)
    define("ceiling speaker", speaker)
    define("fire suppression nozzle", nozzle)
    table = (
        ("return-air grille 62 x 26", "starboard return-air grille", (85.0, 137.0), 31, 13, "four screws into the liner panel",
         "cabin air return: frame, dark throat and nine tilted blades"),
        ("return-air grille 62 x 26", "port return-air grille", (359.0, -137.0), 31, 13, "four screws into the liner panel",
         "cabin air return on the port side"),
        ("ceiling service cover 44 x 32", "starboard service cover", (266.5, 137.0), 22, 16, "six quarter-turns into its surround",
         "access to the services above the liner"),
        ("recessed downlight fitting", "port downlight fitting under the client lamp HabitatOmni (100, -140, 240)", (100.0, -140.0), 7, 7,
         "three screws through the trim ring", "the client lights this spot with a lamp that has no fitting; this is its fitting (lens unlit)"),
        ("ceiling service cover 44 x 32", "port service cover", (-85.0, -137.0), 22, 16, "six quarter-turns into its surround",
         "access to the services above the liner"),
        ("smoke detector", "smoke detector aft aisle", (-90.0, 0.0), 5.5, 5.5, "bayonet base screwed to the liner panel", "fire detection"),
        ("smoke detector", "smoke detector mid aisle", (175.0, 0.0), 5.5, 5.5, "bayonet base screwed to the liner panel", "fire detection"),
        ("smoke detector", "smoke detector galley side", (30.0, -160.0), 5.5, 5.5, "bayonet base screwed to the liner panel", "fire detection"),
        ("smoke detector", "smoke detector dining side", (335.0, 150.0), 5.5, 5.5, "bayonet base screwed to the liner panel", "fire detection"),
        ("ceiling speaker", "address speaker aft starboard", (-85.0, 150.0), 8, 8, "four screws through the ring", "cabin address speaker"),
        ("ceiling speaker", "address speaker port", (173.0, -118.0), 8, 8, "four screws through the ring", "cabin address speaker"),
        ("fire suppression nozzle", "suppression nozzle aft port", (-110.0, -172.0), 2.4, 2.4, "threaded into a boss on the liner panel", "fire suppression"),
        ("fire suppression nozzle", "suppression nozzle galley", (-10.0, -137.0), 2.4, 2.4, "threaded into a boss on the liner panel", "fire suppression"),
        ("fire suppression nozzle", "suppression nozzle airlock side", (0.0, 150.0), 2.4, 2.4, "threaded into a boss on the liner panel", "fire suppression"),
        ("fire suppression nozzle", "suppression nozzle mid starboard", (175.0, 137.0), 2.4, 2.4, "threaded into a boss on the liner panel", "fire suppression"),
        ("fire suppression nozzle", "suppression nozzle forward starboard", (372.0, 120.0), 2.4, 2.4, "threaded into a boss on the liner panel", "fire suppression"),
        ("fire suppression nozzle", "suppression nozzle forward port", (300.0, -118.0), 2.4, 2.4, "threaded into a boss on the liner panel", "fire suppression"),
    )
    for key, name, (cx, cy), hx, hy, fixing, why in table:
        panels = over(cx - hx, cx + hx, cy - hy, cy + hy)
        if len(panels) != 1:
            raise ValueError(("Ceiling fitting straddles a joint", name, panels))
        place(key, "ceiling", name, (cx, cy, ZP), panels, fixing, why, rot=CEIL)

    # overhead grab rail beside the aisle in front of the airlock door
    y, z, x0, x1 = 104.0, 248.6, -110.0, 110.0
    s = Shape().cyl((0, y, z), "x", x0, x1, 1.2, METAL, n=12)
    s.cyl((0, y, z), "x", x0, x0 - 0.8, 1.2, METAL, n=12, chamfer=0.5)
    s.cyl((0, y, z), "x", x1, x1 + 0.8, 1.2, METAL, n=12, chamfer=0.5)
    for x in (-100.0, 0.0, 100.0):
        s.cyl((x, y, 0), "z", z, 254.1, 0.85, METAL, n=10)
        s.cyl((x, y, 0), "z", ZP, 254.1, 2.6, FRAME, n=14, chamfer=0.12)
    unique("ceiling", "starboard aisle grab rail", s, [LINER[f"S{i} inboard"][0] for i in (1, 2, 3)],
           "three posts with flanges screwed through the liner panels",
           "hand hold overhead when the airlock door is open and the ship moves")
    kit.measured("grab rail", dict(y=y, xFromTo=[x0, x1], tubeDiameterCm=2.4, undersideZ=round(z - 1.2, 2),
                                   heightAboveDeckCm=round(z - 1.2 - 1.72, 2)))

    # port aisle raceway, and a feed conduit from each light tray into it
    y0, y1 = -106.5, -101.5
    for k, (a, b) in enumerate(((BAYS[0], BAYS[2]), (BAYS[2], BAYS[4]), (BAYS[4], BAYS[6]), (BAYS[6], BAYS[7])), 1):
        x0, x1 = a + JOINT, b - JOINT
        s = Shape().slab((x0 + 1.0, y0, 252.4), (x1 - 1.0, y1, ZP), "z", -1, 0.35, CERAMIC)
        for x in (x0, x1 - 1.6):
            s.slab((x, y0 - 0.5, 252.2), (x + 1.6, y1 + 0.5, ZP), "z", -1, 0.15, FRAME)
        unique("ceiling", f"port aisle raceway length {k}", s, over(x0, x1, y0, y1), "snap base screwed to the liner panels, collar at each end",
               "carries the lighting and detector wiring along the aisle")
    feeds = {}
    for x in (12.0, 100.0, 250.0, 350.0):
        p, name = hit((x, -95.0, 253.0), (0, 1, 0))
        if p is None or not name.startswith("Tray_n009") or not name.endswith("_housing"):
            SKIPPED.append(dict(item=f"tray feed conduit at X {x}", met=name, at=p))
            continue
        length = round(abs(y1 - p[1]), 3)

        def conduit(length=length):
            s = Shape().cyl((0, 0, 1.2), "x", 0.6, length - 0.6, 0.8, DARK, n=10)
            s.cyl((0, 0, 1.2), "x", 0.0, 1.2, 1.1, METAL, n=10)
            s.cyl((0, 0, 1.2), "x", length - 1.2, length, 1.1, METAL, n=10)
            for c in (9.0, length - 5.0):
                s.box((c - 0.8, -2.6, 0), (c + 0.8, 2.6, 0.35), FRAME)
                s.box((c - 0.8, -1.1, 0.35), (c + 0.8, 1.1, 2.15), FRAME)
            return s
        key = define(f"tray feed conduit {length:.2f}", conduit)
        feeds[x] = length
        raceway = [r["object"] for r in kit.STATE["rows"] if "raceway length" in r["object"]
                   and r["boundsMin"][0] <= x <= r["boundsMax"][0]]
        place(key, "ceiling", f"light tray feed conduit at X {x:.0f}", (x, p[1], ZP),
              over(x - 1, x + 1, y1 - 12, y1) + [name] + raceway, "two saddles on the liner panel; ferrules at the tray housing and the raceway",
              "wiring of the ceiling light tray: leaves the tray housing and ends in the aisle raceway",
              rot=basis(z=(0, 0, -1), x=(0, -1, 0)))
    kit.measured("tray feed conduits", feeds)

    # light tray housings: retaining screws on the housing rim
    define("tray rim screw", lambda: Shape().cyl((0, 0, 0), "z", 0, 0.12, 0.7, METAL, n=8, chamfer=0.05))
    count = 0
    for label, x0, x1 in (("aft", -50.0, 150.0), ("forward", 200.0, 400.0)):
        spots = [(x, y) for y in (-74.0, 74.0) for x in spread(x0 + 5, x1 - 5, 38)]
        spots += [(x, y) for x in (x0 + 5, x1 - 5) for y in (-38.0, 0.0, 38.0)]
        for x, y in spots:
            p, name = hit((x, y, 240.0), (0, 0, 1))
            if p is None or not name.endswith("_housing") or abs(p[2] - 251.0) > 0.06:
                continue
            count += 1
            place("tray rim screw", "ceiling", f"{label} light tray rim screw {count:02d}", (x, y, 251.0), [name],
                  "screw head on the housing rim", "shows how the light tray housing is held to the ceiling", rot=CEIL)
    kit.measured("tray rim screws", count)


def recess_fittings():
    """The two raised ceilings: the vestibule inside the hold door (soffits z 287.6) and the airlock door alcove (z 276)."""
    table = (
        ("ceiling service cover 44 x 32", "airlock alcove service cover", (0.0, 283.0), 22, 16, ["Ceiling_n01173_alcove"],
         "six quarter-turns into its surround", "access to the door drive above the alcove ceiling"),
        ("smoke detector", "smoke detector airlock alcove", (-60.0, 283.0), 5.5, 5.5, ["Ceiling_n01173_alcove"],
         "bayonet base screwed to the alcove ceiling", "fire detection at the airlock door"),
        ("fire suppression nozzle", "suppression nozzle airlock alcove", (60.0, 283.0), 2.4, 2.4, ["Ceiling_n01173_alcove"],
         "threaded into a boss on the alcove ceiling", "fire suppression at the airlock door"),
        ("fire suppression nozzle", "suppression nozzle vestibule starboard", (-170.0, 150.0), 2.4, 2.4, ["Soffit_n009751"],
         "threaded into a boss on the vestibule soffit", "fire suppression inside the hold door"),
        ("fire suppression nozzle", "suppression nozzle vestibule port", (-170.0, -150.0), 2.4, 2.4, ["Soffit_n00975-1"],
         "threaded into a boss on the vestibule soffit", "fire suppression inside the hold door"),
        ("smoke detector", "smoke detector vestibule", (-170.0, 205.0), 5.5, 5.5, ["Soffit_n009751"],
         "bayonet base screwed to the vestibule soffit", "fire detection inside the hold door"),
    )
    for key, name, (cx, cy), hx, hy, surfaces, fixing, why in table:
        p, got = hit((cx, cy, 245.0), (0, 0, 1))
        if p is None or got not in surfaces:
            SKIPPED.append(dict(item=name, met=got, at=p))
            continue
        points = [(cx + a * (hx - 0.3), cy + b * (hy - 0.3), p[2] - 8.0) for a in (-1, 0, 1) for b in (-1, 0, 1)]
        if face_free(points, (0, 0, 1), surfaces, "z", p[2], name):
            place(key, "ceiling", name, (cx, cy, p[2]), surfaces, fixing, why, rot=CEIL)


# ================================================================================================== coves
def coves():
    def diffuser():
        s = Shape()
        for lo, hi in (((-28, -3.2), (28, -2.3)), ((-28, 2.3), (28, 3.2)), ((-28, -2.3), (-27.1, 2.3)), ((27.1, -2.3), (28, 2.3))):
            s.box((lo[0], lo[1], 0), (hi[0], hi[1], 0.9), FRAME)
        s.box((-27.1, -2.3, 0), (27.1, 2.3, 0.15), DARK)
        for y in (-1.0, 1.0):
            s.box((-27.1, y - 0.25, 0.15), (27.1, y + 0.25, 0.7), CERAMIC)
        for x in (-27.55, 27.55):
            head(s, (x, 0, 0.9), "z", 1, 0.3, 0.06)
        return s
    define("cove slot diffuser 56", diffuser)
    doc = {}
    for side, sign, soffit in (("starboard", 1, "Soffit_n009431"), ("port", -1, "Soffit_n00943-1")):
        a, na = hit((370.0, sign * 300.0, 240.0), (0, 0, 1))
        b, nb = hit((370.0, sign * 308.0, 240.0), (0, 0, 1))
        if na != soffit or nb != soffit:
            raise ValueError(("Cove not found", side, na, nb))
        k = (b[2] - a[2]) / 8.0
        n = np.array([0.0, sign * k, -1.0]) / math.hypot(k, 1.0)
        rot = basis(z=n, x=(1, 0, 0))
        placed = []
        for i, (x0, x1) in enumerate(zip(BAYS[1:], BAYS[2:]), 1):
            cx, cy = (x0 + x1) / 2, sign * 303.0
            centre = np.array([cx, cy, a[2] + k * (abs(cy) - 300.0)])
            ok = True
            for dx in (-27.0, 0.0, 27.0):
                for dy in (-2.8, 2.8):
                    o = centre + np.array([dx, 0, 0]) + rot[:, 1] * dy + n * 6.0
                    p, name = hit(tuple(o), tuple(-n))
                    if name != soffit or abs(float(np.linalg.norm(np.array(p) - o)) - 6.0) > 0.03:
                        ok = False
                        SKIPPED.append(dict(item=f"{side} cove diffuser bay {i}", met=name, at=[round(v, 2) for v in p] if p else None))
                        break
                if not ok:
                    break
            if ok:
                place("cove slot diffuser 56", "cove", f"{side} cove supply diffuser bay {i}", tuple(centre), [soffit],
                      "two end screws into the cove panel", "supply air outlet in the cove; with the ceiling grilles it gives the air a path",
                      rot=rot)
                placed.append(round(cx, 1))
        doc[side] = dict(soffit=soffit, slopeDzPerDy=round(k, 5), zAtY300=round(a[2], 3), diffusersAtX=placed)
    kit.measured("coves", doc)

    # the orange rail crosses the airlock alcove unsupported for 2.4 m: three drop hangers from the door header
    top, _ = hit((0.0, 317.0, 262.0), (0, 0, -1))
    made = []
    for x in (-75.0, 0.0, 75.0):
        up, up_name = hit((x, 317.0, 262.0), (0, 0, 1))
        down, down_name = hit((x, 317.0, 262.0), (0, 0, -1))
        if up_name != "HabitatMesh_1173" or down_name != "CargoMesh_0941":
            SKIPPED.append(dict(item=f"alcove rail hanger at X {x}", met=[up_name, down_name]))
            continue
        drop = round(up[2] - down[2], 3)

        def hanger(drop=drop):
            s = Shape().box((-3, -2.5, 0), (3, 2.5, 0.4), FRAME)
            s.cyl((0, 0, 0), "z", 0.4, drop - 0.4, 0.6, METAL, n=8)
            s.box((-2.5, -2.5, drop - 0.4), (2.5, 2.5, drop), FRAME)
            return s
        place(define(f"rail drop hanger {drop:.2f}", hanger), "cove", f"alcove rail drop hanger at X {x:.0f}", (x, 317.0, up[2]),
              ["HabitatMesh_1173", "CargoMesh_0941"], "plate under the door header, rod, shoe on the rail",
              "carries the orange rail where it crosses the door alcove", rot=CEIL)
        made.append(dict(x=x, dropCm=drop))
    kit.measured("alcove rail hangers", made)


# ============================================================================================== port band
def port_band():
    """Service trunking on the strip of port wall backing that shows between the furniture and the cove."""
    rot, z = wall((0, 1, 0)), 235.0

    def trunk_key(length):
        def make():
            s = Shape().slab((-length / 2, -3.5, 0), (length / 2, 3.5, 3.2), "z", 1, 0.4, CERAMIC)
            for x in (-length / 2, length / 2 - 1.2):
                s.box((x, -3.8, 0), (x + 1.2, 3.8, 3.4), FRAME)
            for x in spread(-length / 2 + 12, length / 2 - 12, 47):
                s.box((x - 0.8, -3.9, 0), (x + 0.8, 3.9, 3.35), FRAME)
            for x in spread(-length / 2 + 6, length / 2 - 6, 35)[1:-1]:
                head(s, (x + 4, 0, 3.2), "z", 1, 0.5, 0.1)
            return s
        return define(f"wall trunking {length:.0f}", make)

    def plate():
        s = Shape().slab((-2, -4, 0), (2, 4, 1.4), "z", 1, 0.2, FRAME)
        for y in (-1.9, 1.9):
            s.cyl((0, y, 0), "z", 1.4, 2.5, 1.1, METAL, n=6)
        return s
    define("cable penetration plate", plate)
    runs, names = ((-184.0, -90.0), (-70.0, 72.0), (90.0, 232.0), (248.0, 390.0)), []
    for k, (x0, x1) in enumerate(runs, 1):
        backs, depth = set(), None
        for x in spread(x0 + 1, x1 - 1, 20):
            for dz in (-3.4, 3.4):
                p, name = hit((x, -300.0, z + dz), (0, -1, 0))
                if p is None or not (name.startswith("Wall_n") and name.endswith("_backing")):
                    raise ValueError(("Port band is not free backing", x, z + dz, name, p))
                if depth is not None and abs(p[1] - depth) > 0.03:
                    raise ValueError(("Port backing is not flat", x, p, depth))
                depth = p[1]
                backs.add(name)
        names.append((place(trunk_key(x1 - x0), "port band", f"service trunking length {k}", ((x0 + x1) / 2, depth, z), sorted(backs),
                            "strap clips screwed to the wall backing", "cable trunking for the berth and galley services", rot=rot), depth))
    for k, ((_, a), (b, _)) in enumerate(zip(runs, runs[1:]), 1):
        y = names[k][1] + 1.7
        s = Shape().cyl((0, y, z), "x", a, b, 1.0, DARK, n=10)
        s.cyl((0, y, z), "x", a, a + 1.0, 1.4, METAL, n=10)
        s.cyl((0, y, z), "x", b - 1.0, b, 1.4, METAL, n=10)
        unique("port band", f"trunking bridge conduit {k}", s, [names[k - 1][0], names[k][0]], "ferrule into each trunking end cap",
               "carries the cables across the gap between two wall bays")
    for label, x, trunk in (("aft", runs[0][0] - 2.0, names[0]), ("forward", runs[-1][1] + 2.0, names[-1])):
        p, name = hit((x, -300.0, z), (0, -1, 0))
        if p is None or not name.endswith("_backing") or abs(p[1] - trunk[1]) > 0.03:
            SKIPPED.append(dict(item=f"{label} cable penetration plate", met=name, at=p))
            continue
        place("cable penetration plate", "port band", f"{label} cable penetration plate", (x, trunk[1], z), [name, trunk[0]],
              "screwed to the backing against the trunking end", "where the trunking cables enter the wall: the run has an end", rot=rot)
    kit.measured("port band", dict(z=[z - 3.5, z + 3.5], backingY=names[0][1], runs=[list(r) for r in runs],
                                   note="the wall backing shows only between z 227.5 (top of the wall frames) and the cove foot z 245"))


# ============================================================================================ wall fittings
def handle():
    s = Shape()
    for y in (-17.0, 17.0):
        s.cyl((0, y, 0), "z", 0, 0.3, 1.9, FRAME, n=12)
        s.cyl((0, y, 0), "z", 0.3, 4.2, 0.9, METAL, n=10)
    s.cyl((0, 0, 4.2), "y", -20, 20, 1.1, METAL, n=12)
    return s


def control_plate():
    s = Shape().slab((-6, -9, 0), (6, 9, 0.6), "z", 1, 0.2, METAL)
    s.slab((-3.5, -6, 0.6), (3.5, -1, 0.85), "z", 1, 0.1, DARK)
    for y in (2.0, 3.4, 4.8, 6.2):
        s.box((-3.5, y, 0.6), (3.5, y + 0.5, 0.7), DARK)
    for x in (-4.9, 4.9):
        for y in (-7.9, 7.9):
            head(s, (x, y, 0.6), "z", 1, 0.45, 0.08, FRAME)
    return s


def torch():
    s = Shape().box((-2.6, -9, 0), (2.6, 9, 0.5), FRAME)
    s.box((-2.4, -9, 0.5), (2.4, -6, 4.6), DARK)
    s.cyl((0, 0, 2.6), "y", -6, 7.5, 1.9, PANEL, n=12)
    s.cone((0, 0, 2.6), "y", 7.5, 10, 1.9, 2.6, FRAME, n=12)
    s.cyl((0, 0, 2.6), "y", 10, 10.4, 2.6, DARK, n=12)
    s.annulus((0, 0, 2.6), "y", 1.0, 2.4, 2.3, 1.9, METAL, n=12)
    for x in (-1.6, 1.6):
        head(s, (x, -3.5, 0.5), "z", 1, 0.4, 0.08)
    return s


def hook_rail():
    s = Shape().slab((-22, -2.5, 0), (22, 2.5, 0.6), "z", 1, 0.15, FRAME)
    for x in (-16.5, -5.5, 5.5, 16.5):
        s.cyl((x, 0, 0), "z", 0.6, 5.2, 0.7, METAL, n=8)
        s.cyl((x, 0, 0), "z", 5.2, 5.9, 1.2, METAL, n=10, chamfer=0.2)
    for x in (-11.0, 0.0, 11.0):
        head(s, (x, 0, 0.6), "z", 1, 0.5, 0.08)
    return s


def kick_plate():
    s = Shape().slab((-25.0, -12.5, 0), (25.0, 12.5, 0.35), "z", 1, 0.15, METAL)
    for x in spread(-22.5, 22.5, 15):
        for y in (-10.5, 10.5):
            head(s, (x, y, 0.35), "z", 1, 0.5, 0.08, FRAME)
    return s


def jamb_guard():
    s = Shape().slab((-3.2, -55, 0), (3.2, 55, 0.3), "z", 1, 0.12, METAL)
    for y in spread(-50, 50, 25):
        head(s, (0, y, 0.3), "z", 1, 0.45, 0.06, FRAME)
    return s


def extinguisher():
    s = Shape().slab((-8, -25, 0), (8, 25, 0.5), "z", 1, 0.15, FRAME)
    for x in (-6.5, 6.5):
        for y in (-23.0, 23.0):
            head(s, (x, y, 0.5), "z", 1, 0.5, 0.08)
    s.box((-6.5, -22, 0.5), (6.5, -20.5, 13), METAL)                         # foot shelf
    s.cyl((0, 0, 6.6), "y", -20.5, 14, 5.6, ORANGE, n=18)
    s.cone((0, 0, 6.6), "y", 14, 18, 5.6, 2.2, ORANGE, n=18)
    s.cyl((0, 0, 6.6), "y", 18, 20, 2.0, METAL, n=12)
    s.box((-2, 20, 4.8), (2, 22.4, 8.6), METAL)
    s.box((-1, 22.4, 5.6), (1, 23.2, 13), DARK)                              # lever
    s.annulus((0, 0, 6.6), "y", -4, -1.5, 5.95, 5.55, METAL, n=18)           # strap
    s.box((-6.2, -4, 0.5), (6.2, -1.5, 1.2), METAL)
    s.tube(fillet([(2, 21.2, 6.6), (7.0, 21.2, 6.6), (7.0, -10, 6.6)], 2.0), 0.7, DARK, n=8)   # hose
    s.cone((7.0, 0, 6.6), "y", -10, -15, 0.9, 1.5, DARK, n=10)
    return s


def first_aid():
    s = Shape().slab((-15, -12, 0), (15, 12, 8.4), "z", 1, 0.5, PANEL)
    s.slab((-14, -11, 8.4), (14, 11, 9.0), "z", 1, 0.25, CERAMIC)
    for y0, y1 in ((-9, -5), (5, 9)):
        s.cyl((-14.3, 0, 8.7), "y", y0, y1, 0.5, METAL, n=8)
    s.box((11, -2.5, 9.0), (13, 2.5, 9.6), METAL)
    s.slab((-6, 3, 9.0), (6, 8, 9.15), "z", 1, 0.05, FRAME)                 # nameplate holder, left blank
    s.slab((-5.3, 3.7, 9.15), (5.3, 7.3, 9.2), "z", 1, 0.02, PANEL)
    for x in (-16.2, 16.2):
        s.box((x - 1.2, -1.6, 0), (x + 1.2, 1.6, 0.4), FRAME)
        head(s, (x + (0.3 if x > 0 else -0.3), 0, 0.4), "z", 1, 0.45, 0.08)
    return s


def breather():
    s = Shape().slab((-12, -15, 0), (12, 15, 10), "z", 1, 0.6, CERAMIC)
    s.box((-12.15, -1.5, 0), (12.15, 1.5, 10.15), ORANGE)                    # seal strap
    s.box((-2, -1.5, 10.15), (2, 1.5, 10.7), METAL)
    s.slab((-5, 6, 10), (5, 10, 10.15), "z", 1, 0.05, FRAME)                # nameplate holder, left blank
    for x in (-13.2, 13.2):
        for y in (-10.0, 10.0):
            s.box((x - 1.2, y - 1.6, 0), (x + 1.2, y + 1.6, 0.4), FRAME)
            head(s, (x + (0.3 if x > 0 else -0.3), y, 0.4), "z", 1, 0.45, 0.08)
    return s


def locker():
    s = Shape().slab((-18, -26, 0), (18, 26, 7.4), "z", 1, 0.4, PANEL)
    s.slab((-17, -25, 7.4), (17, 25, 8.0), "z", 1, 0.25, CERAMIC)
    for y0, y1 in ((-22, -17), (-2.5, 2.5), (17, 22)):
        s.cyl((-17.3, 0, 7.7), "y", y0, y1, 0.5, METAL, n=8)
    s.box((13, -4, 8.0), (15, 4, 9.0), METAL)
    for y in (-21.0, -19.2, -17.4, -15.6):
        s.box((-10, y, 8.0), (6, y + 0.8, 8.08), DARK)
    s.slab((-7, 16, 8.0), (7, 21, 8.15), "z", 1, 0.05, FRAME)               # nameplate holder, left blank
    s.slab((-6.3, 16.7, 8.15), (6.3, 20.3, 8.2), "z", 1, 0.02, PANEL)
    for x in (-19.2, 19.2):
        for y in (-18.0, 18.0):
            s.box((x - 1.2, y - 1.6, 0), (x + 1.2, y + 1.6, 0.4), FRAME)
            head(s, (x + (0.3 if x > 0 else -0.3), y, 0.4), "z", 1, 0.45, 0.08)
    return s


def joint_strip(length):
    def make():
        s = Shape().slab((-length / 2, -1.2, 0), (length / 2, 1.2, 0.35), "z", 1, 0.1, FRAME)
        for x in spread(-length / 2 + 3, length / 2 - 3, 12.5):
            head(s, (x, 0, 0.35), "z", 1, 0.4, 0.07)
        return s
    return make


KITS = {"bulkhead joint strip 56": (joint_strip(56.0), 28.0, 1.2, 0.42), "bulkhead joint strip 96": (joint_strip(96.0), 48.0, 1.2, 0.42),
        "grab handle 40": (handle, 2.0, 20.0, 5.4), "wall control plate": (control_plate, 6.0, 9.0, 0.95),
        "torch in charging clip": (torch, 2.6, 10.4, 5.3), "coat hook rail, four hooks": (hook_rail, 22.0, 2.5, 5.9),
        "bulkhead kick plate 50": (kick_plate, 25.0, 12.5, 0.45), "door post guard 110": (jamb_guard, 3.2, 55.0, 0.36),
        "fire extinguisher on bracket": (extinguisher, 8.0, 25.0, 13.0), "first aid cabinet": (first_aid, 17.4, 12.0, 9.6),
        "emergency breather box": (breather, 14.4, 15.0, 10.7), "equipment locker": (locker, 20.4, 26.0, 9.0)}


def mount(key, zone, name, normal, centre, surfaces, fixing, why, moves_with=None):
    """Put kit `key` on a vertical face whose outward normal is `normal`; centre = point on the face (ship)."""
    builder, hx, hy, depth = KITS[key]
    define(key, builder)
    n = np.array(normal, dtype="f8")
    across = np.cross((0, 0, 1), n)
    k = int(np.argmax(np.abs(n)))
    points = [tuple(np.array(centre) + across * a * (hx - 0.4) + np.array([0, 0, b * (hy - 0.4)]) + n * (depth + 1.0))
              for a in (-1, 0, 1) for b in (-1, 0, 1)]
    if not face_free(points, tuple(-n), surfaces, "xyz"[k], centre[k], f"{zone}: {name}"):
        return None
    p, base = hit(points[4], tuple(-n))
    return place(key, zone, name, centre, [base], fixing, why, rot=wall(normal), moves_with=moves_with)


def aft_bulkhead():
    x, n = -190.8, (1, 0, 0)
    port, stbd = ["Formed_panel_n010721"], ["Formed_panel_n010771"]
    mount("fire extinguisher on bracket", "aft bulkhead", "fire extinguisher on bracket, port of the hold door", n, (x, -132.0, 88.0), port,
          "backplate with four screws; foot shelf and strap hold the bottle", "fire fighting beside the galley and the hold door")
    mount("wall control plate", "aft bulkhead", "hold door intercom and control plate", n, (x, -111.0, 139.0), port,
          "four screws", "door control and intercom position beside the hold door (no lettering)")
    mount("torch in charging clip", "aft bulkhead", "emergency torch in charging clip, port", n, (x, -132.0, 152.0), port,
          "backplate with two screws; spring ring holds the torch", "emergency torch by the door")
    mount("grab handle 40", "aft bulkhead", "grab handle port of the hold door", n, (x, -109.0, 105.0), port,
          "two rosettes screwed to the bulkhead panel", "hand hold when stepping over the hold door threshold")
    mount("grab handle 40", "aft bulkhead", "grab handle starboard of the hold door", n, (x, 109.0, 105.0), stbd,
          "two rosettes screwed to the bulkhead panel", "hand hold when stepping over the hold door threshold")
    mount("first aid cabinet", "aft bulkhead", "first aid cabinet", n, (x, 140.0, 142.0), stbd,
          "two side lugs screwed to the bulkhead panel", "first aid kit at shoulder height by the door")
    mount("emergency breather box", "aft bulkhead", "emergency breather box", n, (x, 140.0, 92.0), stbd,
          "four lugs screwed to the bulkhead panel", "escape breathing set under the first aid cabinet")
    for label, y, surfaces in (("port", -130.0, port), ("starboard", 138.0, stbd)):
        mount("bulkhead joint strip 56", "aft bulkhead", f"panel joint cover strip, {label}", n, (x, y, 200.0), surfaces,
              "screwed every 12.5 cm", "cover strip over the joint between the upper and lower bulkhead lining")
    for sign, jamb in ((-1, "Replaces_n01075"), (1, "Replaces_n01080")):
        mount("door post guard 110", "aft door", f"hold door post guard, {'port' if sign < 0 else 'starboard'}", n,
              (-187.5, sign * 95.0, 61.5), [jamb], "five countersunk screws", "wear plate where cargo and boots strike the door post")
    kit.measured("aft bulkhead", dict(faceX=x, freeStripPortY=[-157, -103], freeStripStarboardY=[103, 172],
                                      postFaceX=-187.5, note="port of Y -158 the fridge leaf swings; starboard of Y 175 is the spares bench"))


def forward_bulkhead():
    x, n = 406.5, (-1, 0, 0)
    port, stbd = ["HabitatMesh_1030"], ["HabitatMesh_1052"]
    mount("grab handle 40", "forward bulkhead", "grab handle port of the flight deck door", n, (x, -106.0, 105.0), port,
          "two rosettes screwed to the bulkhead", "hand hold at the flight deck door")
    mount("wall control plate", "forward bulkhead", "flight deck door intercom and control plate", n, (x, -112.0, 139.0), port,
          "four screws", "door control and intercom position (no lettering)")
    mount("bulkhead kick plate 50", "forward bulkhead", "kick plate port of the flight deck door", n, (x, -126.0, 17.5), port,
          "screwed along both long edges", "protects the bulkhead foot where boots and the cleaning gear hit it")
    mount("grab handle 40", "forward bulkhead", "grab handle starboard of the flight deck door", n, (x, 106.0, 105.0), stbd,
          "two rosettes screwed to the bulkhead", "hand hold at the flight deck door")
    mount("bulkhead kick plate 50", "forward bulkhead", "kick plate starboard of the flight deck door", n, (x, 126.0, 17.5), stbd,
          "screwed along both long edges", "protects the bulkhead foot")
    mount("equipment locker", "forward bulkhead", "emergency equipment locker", n, (x, 134.0, 146.0), stbd,
          "four lugs screwed to the bulkhead", "shallow locker for emergency gear; nameplate holder left blank")
    mount("coat hook rail, four hooks", "forward bulkhead", "coat hook rail", n, (x, 176.0, 178.0), stbd,
          "three screws through the rail", "somewhere to hang jackets by the table")
    mount("torch in charging clip", "forward bulkhead", "emergency torch in charging clip, starboard", n, (x, 166.0, 128.0), stbd,
          "backplate with two screws; spring ring holds the torch", "emergency torch by the flight deck door")
    for key, label, y, z, surfaces in (("bulkhead joint strip 96", "port upper", -151.0, 213.5, port), ("bulkhead joint strip 56", "port lower", -130.0, 58.0, port),
                                       ("bulkhead joint strip 96", "starboard upper", 150.0, 213.5, stbd), ("bulkhead joint strip 96", "starboard lower", 150.0, 58.0, stbd)):
        mount(key, "forward bulkhead", f"panel joint cover strip, {label}", n, (x, y, z), surfaces,
              "screwed every 12.5 cm", "cover strip over a joint of the bulkhead lining: divides the plain bulkhead face")
    for sign, post in ((-1, "HabitatMesh_1033"), (1, "HabitatMesh_1055")):
        mount("door post guard 110", "flight door", f"flight deck door post guard, {'port' if sign < 0 else 'starboard'}", n,
              (400.5, sign * 94.0, 61.5), [post], "five countersunk screws", "wear plate on the door post")
    kit.measured("forward bulkhead", dict(faceX=x, postFaceX=400.5, signKeptClear="text_part_01383 Y -175..-121, z 184..202",
                                          note="fittings stand at most 9 cm off the bulkhead: the serving cabinet door swings to X 397"))


# ============================================================================================ airlock door
JAMB_Y, LEAF_Y, DOOR_TOP = 321.0, 327.0, 246.0
KEEP_CLEAR = []
LOW = []


def airlock_door():
    for label, s_, jamb in (("forward", 1, "BoardingJamb-1"), ("aft", -1, "BoardingJamb1")):
        for x in (92.0, 101.0, 111.0):
            need((s_ * x, 250, 120), (0, 1, 0), [jamb], "y", JAMB_Y)
        need((s_ * 80, 324, 120), (s_, 0, 0), [jamb], "x", s_ * 89.0)
        s = Shape()
        x0, x1 = sorted((s_ * 90.2, s_ * 93.0))
        s.slab((x0, 320.6, 4.0), (x1, JAMB_Y, DOOR_TOP), "y", -1, 0.1, FRAME)
        for z in spread(12.0, DOOR_TOP - 8.0, 33):
            head(s, (s_ * 91.6, 320.6, z), "y", -1, 0.55, 0.1)
        for z in (96.0, 188.0):
            x0, x1 = sorted((s_ * 93.6, s_ * 111.8))
            s.slab((x0, 320.7, z - 0.6), (x1, JAMB_Y, z + 0.6), "y", -1, 0.08, FRAME)
        unique("airlock door", f"{label} jamb seal retainer, trim bands and screws", s, [jamb], "screwed to the jamb face every 33 cm",
               "holds the door seal and divides the plain jamb face")
        s = Shape()
        x0, x1 = sorted((s_ * 87.9, s_ * 89.0))
        s.box((x0, 321.5, 3.0), (x1, 323.2, DOOR_TOP), SEAL)
        unique("airlock door", f"{label} jamb reveal wiper seal", s, [jamb], "bonded to the jamb reveal", "wiper seal the leaf slides past")
        s = Shape()
        x0, x1 = sorted((s_ * 93.6, s_ * 112.5))
        s.slab((x0, 319.9, 2.4), (x1, JAMB_Y, 16.0), "y", -1, 0.3, METAL)
        for x in (s_ * 97.0, s_ * 109.0):
            head(s, (x, 319.9, 9.2), "y", -1, 0.7, 0.12, FRAME)
        unique("airlock door", f"{label} jamb kick shoe", s, [jamb], "two screws", "wear shoe at the foot of the jamb")
    s = Shape().slab((97.0, 320.2, 150.0), (106.0, JAMB_Y, 166.0), "y", -1, 0.25, FRAME)
    for z in (154.4, 161.6):
        s.cyl((101.5, 0, z), "y", 320.2, 320.05, 1.7, DARK, n=14)
    unique("airlock door", "forward jamb status indicator bezel, two dark lenses", s, ["BoardingJamb-1"], "bezel screwed to the jamb",
           "position for the door status lamps (unlit)")
    s = Shape().slab((96.5, 320.4, 108.0), (106.5, JAMB_Y, 128.0), "y", -1, 0.2, METAL)
    s.slab((98.5, 320.15, 112.0), (104.5, 320.4, 120.0), "y", -1, 0.1, DARK)
    for x in (97.7, 105.3):
        for z in (109.3, 126.7):
            head(s, (x, 320.4, z), "y", -1, 0.45, 0.08, FRAME)
    unique("airlock door", "forward jamb control plate with press pad", s, ["BoardingJamb-1"], "four screws", "door control position")
    mount("grab handle 40", "airlock door", "grab handle on the aft jamb", (0, -1, 0), (-102.0, JAMB_Y, 120.0), ["BoardingJamb1"],
          "two rosettes screwed to the jamb", "hand hold when stepping through the airlock door")

    for x, name in ((0.0, "Grip_n00772"), (-100.0, "Grip_n00776")):
        need((x, 315, 50), (0, 0, -1), [name], "z", 1.72)
    KEEP_CLEAR.append((-88.0, 88.0, 311.0, 320.6))
    s = Shape().slab((-88.0, 311.0, 1.72), (88.0, 320.6, 2.0), "z", 1, 0.15, FRAME)
    for i in range(5):
        y = 312.6 + 1.6 * i
        s.box((-85.0, y - 0.4, 2.0), (85.0, y + 0.4, 2.12), METAL)
    unique("airlock door", "threshold plate with grip ribs", s, ["Grip_n00772", "Grip_n00776"],
           "lies on the deck grip, screwed at the ends", "anti-slip threshold in front of the airlock door")

    def pull():
        s = Shape().slab((-3.5, -13, 0), (3.5, 13, 0.55), "z", 1, 0.2, METAL)
        s.slab((-2, -10.5, 0.55), (2, 10.5, 0.65), "z", 1, 0.05, DARK)
        return s

    def viewport():
        s = Shape().annulus((0, 0, 0), "z", 0, 0.8, 13.0, 10.5, METAL)
        s.cyl((0, 0, 0), "z", 0, 0.35, 10.5, DARK, n=24)
        for i in range(8):
            t = math.pi / 8 + 2 * math.pi * i / 8
            head(s, (11.75 * math.cos(t), 11.75 * math.sin(t), 0.8), "z", 1, 0.5, 0.1, FRAME, 6)
        return s

    def leaf_kick():
        s = Shape().slab((-40, -13.5, 0), (40, 13.5, 0.35), "z", 1, 0.15, FRAME)
        for x in spread(-36, 36, 24):
            for y in (-10.5, 10.5):
                head(s, (x, y, 0.35), "z", 1, 0.5, 0.08)
        return s
    KITS.update({"leaf flush pull": (pull, 3.5, 13.0, 0.65), "leaf viewport ring": (viewport, 13.0, 13.0, 0.9),
                 "leaf kick plate": (leaf_kick, 40.0, 13.5, 0.43)})
    for label, s_, leaf, node in (("aft", -1, "HabitatMesh_1116", "n01115"), ("forward", 1, "HabitatMesh_1128", "n01127")):
        n = (0, -1, 0)
        for key, name, centre, fixing, why in (
                ("leaf flush pull", "flush pull", (s_ * 12.5, LEAF_Y, 113.0), "let into the leaf skin", "finger pull at the meeting edge"),
                ("leaf viewport ring", "viewport ring, dark glass and bolts", (s_ * 45.0, LEAF_Y, 160.0), "eight bolts through the ring", "viewport into the airlock"),
                ("leaf kick plate", "kick plate", (s_ * 46.0, LEAF_Y, 18.5), "screwed along both long edges", "wear plate at the foot of the leaf")):
            if mount(key, "airlock door", f"{label} leaf {name}", n, centre, [leaf], fixing, why, moves_with=node) is None:
                raise ValueError(("Leaf face not free", label, name))
    kit.measured("airlock door", dict(
        jambFaceY=JAMB_Y, leafFaceY=LEAF_Y, openingX=[-89.0, 89.0], leafRecessBehindJambCm=6.0, travelPerLeafCm=95.0,
        leafPartsMaxProudCm=0.9, visibleTopZ=DOOR_TOP,
        note="leaf-borne parts are drawn in the closed pose and must be bound to the leaf nodes n01115 / n01127 (movesWith)"))


# =================================================================================================== deck
def low_keep_outs():
    """Footprints (x0, x1, y0, y1) of the client keep-out boxes that reach down to the deck."""
    out = []
    for obj in bpy.data.objects:
        if obj.get("client_keep_out"):
            p = np.array([list(obj.matrix_world @ Vector(c)) for c in obj.bound_box]) * [1, -1, 1]
            if p[:, 2].min() < 3.0:
                out.append((p[:, 0].min(), p[:, 0].max(), p[:, 1].min(), p[:, 1].max()))
    return out


def on_deck(x, y, name, z):
    if any(x0 - 1.5 < x < x1 + 1.5 and y0 - 1.5 < y < y1 + 1.5 for x0, x1, y0, y1 in KEEP_CLEAR):
        return False
    if any(x0 - 1.0 < x < x1 + 1.0 and y0 - 1.0 < y < y1 + 1.0 for x0, x1, y0, y1 in LOW):
        return False
    p, got = hit((x, y, 18.0), (0, 0, -1))   # from under the oven door zone (z 19)
    return got == name and abs(p[2] - z) < 0.04


def deck():
    def tread():
        s, x0, x1, y0, y1 = Shape(), -21.0, 21.0, -66.0, 66.0
        for lo, hi in (((x0, y0), (x1, y0 + 1.6)), ((x0, y1 - 1.6), (x1, y1)), ((x0, y0 + 1.6), (x0 + 1.6, y1 - 1.6)),
                       ((x1 - 1.6, y0 + 1.6), (x1, y1 - 1.6))):
            s.box((lo[0], lo[1], 0), (hi[0], hi[1], 0.28), FRAME)
        for x in spread(x0 + 4.2, x1 - 4.2, 5.6):
            s.slab((x - 1.2, y0 + 2.6, 0), (x + 1.2, y1 - 2.6, 0.4), "z", 1, 0.12, METAL)
        return s

    def mat():
        s, x0, x1, y0, y1 = Shape(), -65.0, 65.0, -13.0, 13.0
        s.slab((x0 + 1.2, y0 + 1.2, 0), (x1 - 1.2, y1 - 1.2, 0.3), "z", 1, 0.1, GRIP)        # dark rubber, as the deck grip
        for y in spread(y0 + 4.5, y1 - 4.5, 5.5):
            s.box((x0 + 3.0, y - 1.0, 0.3), (x1 - 3.0, y + 1.0, 0.4), GRIP)
        for lo, hi in (((x0, y0), (x1, y0 + 1.2)), ((x0, y1 - 1.2), (x1, y1)), ((x0, y0 + 1.2), (x0 + 1.2, y1 - 1.2)),
                       ((x1 - 1.2, y0 + 1.2), (x1, y1 - 1.2))):
            s.slab((lo[0], lo[1], 0), (hi[0], hi[1], 0.36), "z", 1, 0.1, FRAME)
        return s
    define("door anti-slip tread 42 x 132", tread)
    define("runner mat 130 x 26", mat)
    define("deck fastener", lambda: Shape().cyl((0, 0, 0), "z", 0, 0.15, 0.75, METAL, n=8, chamfer=0.05))
    LOW.extend(low_keep_outs())
    doc = dict(treads={}, mats={}, fasteners={})
    for label, cx, base, z in (("aft (hold) door", -125.0, "Grip_n00774", 1.72), ("forward (flight deck) door", 373.0, "HabitatMesh_0766", 1.65)):
        for x in (cx - 19, cx, cx + 19):
            for y in (-64.0, 0.0, 64.0):
                need((x, y, 40), (0, 0, -1), [base], "z", z)
        KEEP_CLEAR.append((cx - 21, cx + 21, -66.0, 66.0))
        place("door anti-slip tread 42 x 132", "deck", f"{label} anti-slip tread", (cx, 0.0, z), [base], "bonded and screwed to the deck",
              "anti-slip tread where the crew steps through the door")
        doc["treads"][label] = dict(x=[cx - 21, cx + 21], y=[-66, 66], on=base, topZ=round(z + 0.4, 2))
    for label, cx, cy, bases, z in (("galley front", -60.0, -146.0, ["Grip_n00769", "Grip_n00773", "Deck_n00769", "Deck_n00773"], 1.72),
                                    ("berth side", 262.0, -147.5, ["HabitatMesh_0765"], 1.65)):
        touched = set()
        for x in (cx - 62, cx - 30, cx, cx + 30, cx + 62):
            for y in (cy - 10, cy, cy + 10):
                p, name = hit((x, y, 18.0), (0, 0, -1))
                if name not in bases or p[2] > z + 0.04:
                    raise ValueError(("Mat footprint is not free deck", label, x, y, name, p))
                if abs(p[2] - z) < 0.02:
                    touched.add(name)
        KEEP_CLEAR.append((cx - 65, cx + 65, cy - 13, cy + 13))
        place("runner mat 130 x 26", "deck", f"{label} ribbed runner mat", (cx, cy, z), sorted(touched), "lies on the deck, edge trim screwed down",
              "standing mat in front of the galley / berth; breaks the bare deck")
        doc["mats"][label] = dict(x=[cx - 65, cx + 65], y=[cy - 13, cy + 13], topZ=round(z + 0.4, 2))

    def heads(name, spots):
        made = 0
        for x, y in spots:
            if on_deck(x, y, name, 1.65):
                made += 1
                place("deck fastener", "deck", f"fastener {name} {made:03d}", (x, y, 1.65), [name], "flush screw into the deck frame",
                      "shows how the deck panels are held down")
        doc["fasteners"][name] = dict(placed=made, leftOutUnderFurnitureKeepOutOrNewParts=len(spots) - made)
    for obj in sorted((o for o in bpy.data.objects if o.get("ship_name", "").startswith("Deck_n0077")), key=lambda o: o.name):
        lo = [min(c[i] for c in obj.bound_box) for i in range(3)]
        hi = [max(c[i] for c in obj.bound_box) for i in range(3)]
        x0, x1, y0, y1 = max(lo[0], -186.0), hi[0], -hi[1], -lo[1]
        if x1 - x0 < 30:
            continue
        spots = [(x, y) for y in (y0 + 2.25, y1 - 2.25) for x in spread(x0 + 2.25, x1 - 2.25, 41)]
        spots += [(x, y) for x in ((x0 + 2.25, x1 - 2.25) if lo[0] > -186 else (x1 - 2.25,)) for y in spread(y0 + 2.25, y1 - 2.25, 40)[1:-1]]
        heads(obj["ship_name"], spots)
    for short in ("HabitatMesh_0765", "HabitatMesh_0766", "HabitatMesh_0767", "HabitatMesh_0768"):
        obj = bpy.data.objects[kit.base_name(short)]
        lo = [min(c[i] for c in obj.bound_box) for i in range(3)]
        hi = [max(c[i] for c in obj.bound_box) for i in range(3)]
        x0, x1, y0, y1 = lo[0], min(hi[0], 404.0), -hi[1], -lo[1]
        spots = [(x, y) for y in (y0 + 3.0, y1 - 3.0) for x in spread(x0 + 3.0, x1 - 3.0, 44)]
        spots += [(x, y) for x in (x0 + 3.0, x1 - 3.0) for y in spread(y0 + 3.0, y1 - 3.0, 40)[1:-1]]
        heads(short, spots)
    kit.measured("deck", doc)


def build():
    missing = [f for f in FINISHES if f not in bpy.data.materials]
    if missing:
        raise ValueError(("Finishes missing from the base", missing))
    kit.start("H02", "Habitat bay, whole compartment")
    ceiling_panels()
    ceiling_trim()
    ceiling_fittings()
    recess_fittings()
    coves()
    port_band()
    aft_bulkhead()
    forward_bulkhead()
    airlock_door()
    deck()                      # last: fastener heads are left out under treads, mats and the threshold
    kit.measured("left out after probing", SKIPPED)
    return kit.STATE
