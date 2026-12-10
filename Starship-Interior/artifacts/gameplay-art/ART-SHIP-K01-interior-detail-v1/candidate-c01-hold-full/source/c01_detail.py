"""Cargo hold C01 (ZG-K01-HOLD-C01-FULL-DENSITY): new parts for the whole hold, X -721..-209.

Everything is added; no base object is touched. Ship centimetres throughout (+X nose, +Y starboard, Z up).
Every mounting surface is measured by a ray in the base scene before a part is put on it. The base also
carries the client keep-out boxes (cargo slot volumes, upgrade racks, the loading path, service spaces,
runtime signs); a ray that meets one of those first means "not a known surface" and the part is left out
and listed, never placed blind. No lettering, no emission, no new finish.

Two groups:
* fixed parts (walls, ceiling, deck, bulkheads, doors, cold-chain unit, slot-fixed securing points);
* crate-borne securing (zone "crate-borne securing"): parts that exist only while a slot holds cargo.
  They are drawn against stand-in boxes of the runtime pallet and crates (collection "C01 stand-in",
  not delivered, not in changes.json) and carry movesWith = the slot and fill condition.
"""
import fnmatch
import math
import sys

sys.dont_write_bytecode = True
import bpy
import numpy as np

import kit
from kit import Shape, basis, define, fillet, place, spread, unique

PANEL = "mat_0234"     # PanelPaint    wall panels
CERAMIC = "mat_0232"   # CeramicPaint  wall backing, soffits, tray covers
FRAME = "mat_0233"     # FrameMetal    kick plates, door posts, tray bezels
GRIP = "mat_0235"      # DeckGrip      deck insets
SEAL = "mat_0230"      # Seals         bulkhead base, rubber
PETROL = "mat_0231"    # PetrolPaint   wall frames, light tray housings, header bands
METAL = "mat_0032"     # bright metal  bolts, door posts aft, knee brackets
DARK = SEAL            # dark throats and slots use the seal black (mat_0081 exists only in the service bay, not in the hold)
ORANGE = "mat_0033"    # safety orange the two rails along the coves
OCHRE = "mat_0236"     # SafetyOchre   aisle lines: used for webbing and pull tabs
STEEL = "mat_0026"     # rail steel    the tie-down rails on the plinths
BULKHEAD = "mat_0034"  # dark paint    aft bulkhead, aft threshold
FINISHES = (PANEL, CERAMIC, FRAME, GRIP, SEAL, PETROL, METAL, DARK, ORANGE, OCHRE, STEEL, BULKHEAD)
AXIS = kit.AXIS
CEIL = basis(z=(0, 0, -1), x=(1, 0, 0))
CEIL_Y = basis(z=(0, 0, -1), x=(0, 1, 0))     # local x athwartships (beams)
SKIPPED = []
SIDES = (("port", -1), ("starboard", 1))
CARGO_ZONE = "crate-borne securing"


def wall(normal, flip=False, upright=False):
    """Local frame of a wall fitting: z out of the wall, y up, x horizontal.
    flip turns it half a turn about the normal; upright stands the local x axis up (vertical tracks)."""
    n = np.array(normal, dtype="f8")
    if upright:
        return np.column_stack([(0, 0, 1), np.cross(n, (0, 0, 1)), n])
    r = np.column_stack([np.cross((0, 0, 1), n), (0, 0, 1), n])
    if flip:
        r = np.column_stack([-r[:, 0], -r[:, 1], r[:, 2]])
    return r


def hit(origin, direction):
    p, full = kit.surface(origin, direction)
    if p is None:
        return None, None, None
    return p, bpy.data.objects[full].get("ship_name", full), full


def match(name, names):
    return name is not None and any(fnmatch.fnmatchcase(name, n) for n in names)


def face_free(points, direction, names, axis, at, label, tolerance=0.06):
    """True when every probe meets a named surface at `at`; otherwise the item is recorded as left out."""
    for o in points:
        p, name, _ = hit(o, direction)
        if p is None or not match(name, names) or abs(p[AXIS[axis]] - at) > tolerance:
            SKIPPED.append(dict(item=label, probe=[round(float(v), 2) for v in o], met=name,
                                at=[round(float(v), 2) for v in p] if p else None, wanted=list(names)))
            return False
    return True


def head(shape, centre, axis, sign, radius=0.8, height=0.14, finish=METAL, n=8):
    k = AXIS[axis]
    shape.cyl(centre, axis, centre[k], centre[k] + sign * height, radius, finish, n=n, chamfer=min(0.05, height / 2))


KITS = {}


def kit_def(key, builder, hx, hy, depth):
    KITS[key] = (builder, hx, hy, depth)


def put(key, zone, name, rot, centre, surfaces, fixing, why, rows=(-1, 0, 1), cols=(-1, 0, 1), extra=(), moves_with=None, clear=1.0):
    """Kit `key` on a face: local z of `rot` is the outward normal, `centre` a point on the face (ship cm).
    The footprint is probed from 1 cm beyond the part's depth; anything in the way leaves the part out."""
    builder, hx, hy, depth = KITS[key]
    define(key, builder)
    r = np.array(rot, dtype="f8")
    ax, ay, n = r[:, 0], r[:, 1], r[:, 2]
    k = int(np.argmax(np.abs(n)))
    c = np.array(centre, dtype="f8")
    points = [tuple(c + ax * a * (hx - 0.4) + ay * b * (hy - 0.4) + n * (depth + clear)) for a in cols for b in rows]
    if not face_free(points, tuple(-n), surfaces, "xyz"[k], centre[k], f"{zone}: {name}"):
        return None
    for o in points:                      # a probe that starts inside something (a riser, the cold-chain unit) meets it on the way out
        p, met, full = hit(o, tuple(n))
        if p is not None and not full.startswith("keep-out") and float(np.linalg.norm(np.array(p) - np.array(o))) < 14.0 - depth:
            SKIPPED.append(dict(item=f"{zone}: {name}", probe=[round(float(v), 2) for v in o], met=met, at=[round(float(v), 2) for v in p],
                                wanted=["nothing within 14 cm in front of the face"]))
            return None
    supports = []
    for o in points:
        _, _, full = hit(o, tuple(-n))
        if full not in supports:
            supports.append(full)
    return place(key, zone, name, centre, supports + list(extra), fixing, why, rot=rot, moves_with=moves_with)


def full_name(short_or_point, direction=None):
    return kit.base_name(short_or_point)


# ============================================================================================ kit shapes
def fastener_row():
    s = Shape()
    for i in range(5):
        head(s, ((i - 2) * 28.0, 0, 0), "z", 1, 0.9, 0.14)
    return s


def rub_rail(length):
  def make():
    h = length / 2
    s = Shape().slab((-h + 2, -3.5, 0), (h - 2, 3.5, 2.2), "z", 1, 0.7, SEAL)
    for x in (-h + 1.0, h - 1.0):
        s.slab((x - 1.2, -3.9, 0), (x + 1.2, 3.9, 2.5), "z", 1, 0.3, FRAME)
        head(s, (x, 0, 2.5), "z", 1, 0.5, 0.08)
    for x in (-h * 0.62, 0.0, h * 0.62):
        s.slab((x - 1.0, -3.7, 0), (x + 1.0, 3.7, 2.35), "z", 1, 0.2, FRAME)
        head(s, (x, 0, 2.35), "z", 1, 0.45, 0.08)
    return s
  return make


def track_slots(length):
    return spread(-length / 2 + 7, length / 2 - 7, 10)


def slot_near(length, want):
    return min(track_slots(length), key=lambda v: abs(v - want))


def lashing_track(length):
  def make():
    h = length / 2
    s = Shape().slab((-h, -2.5, 0), (h, 2.5, 0.45), "z", 1, 0.1, FRAME)
    s.slab((-h + 1, -1.3, 0.45), (h - 1, 1.3, 1.75), "z", 1, 0.25, METAL)
    for x in track_slots(length):
        s.box((x - 2.2, -0.55, 1.75), (x + 2.2, 0.55, 1.8), DARK)
    for x in spread(-h + 3.5, h - 3.5, 29.25):
        for y in (-1.95, 1.95):
            head(s, (x, y, 0.45), "z", 1, 0.38, 0.07)
    return s
  return make


def track_ring():
    """Tie-down ring on a lashing track; its fitting sits on a track slot (slot face at local z 1.8); the ring hangs along local -y."""
    s = Shape().slab((-3, -2.4, 1.8), (3, 2.4, 3.0), "z", 1, 0.3, METAL)
    s.cyl((0, -1.5, 2.4), "x", -2.2, 2.2, 0.45, FRAME, n=8)
    s.annulus((0, -5.3, 0), "z", 1.95, 2.75, 3.4, 2.5, METAL, n=16)
    for x in (-2.1, 2.1):
        head(s, (x, 1.2, 3.0), "z", 1, 0.4, 0.07, FRAME)
    return s


def return_grille():
    s, lx, ly, bar = Shape(), 32.0, 8.0, 1.6
    for lo, hi in (((-lx, -ly), (lx, -ly + bar)), ((-lx, ly - bar), (lx, ly)), ((-lx, -ly + bar), (-lx + bar, ly - bar)),
                   ((lx - bar, -ly + bar), (lx, ly - bar))):
        s.box((lo[0], lo[1], 0), (hi[0], hi[1], 1.4), FRAME)
    s.box((-lx + bar, -ly + bar, 0), (lx - bar, ly - bar, 0.2), DARK)
    span = 2 * (ly - bar)
    for i in range(6):
        y = -ly + bar + span * (i + 0.5) / 6
        s.prism([(y - 0.9, 1.25), (y - 0.7, 1.25), (y + 0.9, 0.2), (y + 0.7, 0.2)], "x", -lx + bar, lx - bar, CERAMIC)
    for x in (-lx + 0.8, 0.0, lx - 0.8):
        for y in (-ly + 0.8, ly - 0.8):
            head(s, (x, y, 1.4), "z", 1, 0.4, 0.07)
    return s


def plate_holder():
    s = Shape().slab((-7, -3.2, 0), (7, 3.2, 0.3), "z", 1, 0.08, FRAME)
    s.slab((-6.2, -2.4, 0.3), (6.2, 2.4, 0.38), "z", 1, 0.03, PANEL)
    for x in (-6.5, 6.5):
        head(s, (x, 0, 0.3), "z", 1, 0.28, 0.06)
    return s


def wall_rib():
    """Hat-section frame between two wall bays; local y up (length 206), z out of the backing."""
    s = Shape().prism([(-6, 0), (6, 0), (6, 1.2), (3.5, 1.2), (3.5, 14.6), (-3.5, 14.6), (-3.5, 1.2), (-6, 1.2)], "y", -103, 103, PETROL)
    for y in spread(-100, 100, 40):
        for x in (-4.85, 4.85):
            head(s, (x, y, 1.2), "z", 1, 0.55, 0.12)
    return s


def p_clip(r, d, f, xh):
    """One-ear pipe clip for a riser of radius r whose axis stands d off the wall face; the ear lies along local -x.
    f, xh: the measured point of the riser nearest the aisle (local z, x); the liner rib of the band bears on it."""
    def make():
        s = Shape()
        r_in, r_out, a0, a1, n = r + 0.12, r + 0.6, -20.0, 200.0, 14
        rings = []
        for i in range(n + 1):
            t = math.radians(a0 + (a1 - a0) * i / n)
            c, q = math.cos(t), math.sin(t)
            rings.append([(r_in * c, -1.3, d + r_in * q), (r_out * c, -1.3, d + r_out * q), (r_out * c, 1.3, d + r_out * q), (r_in * c, 1.3, d + r_in * q)])
        s.loft(rings, METAL)
        s.prism([(xh, f), (xh + 0.6, f + 0.3), (xh - 0.6, f + 0.3)], "y", -1.3, 1.3, SEAL)
        edge = -r_out * math.cos(math.radians(20.0))
        top = d - r_out * math.sin(math.radians(20.0)) + 0.25
        s.box((edge - 0.5, -1.3, 0), (edge + 0.3, 1.3, top), METAL)
        s.slab((-(r + 8.0), -1.6, 0), (edge + 0.3, 1.6, 0.5), "z", 1, 0.12, METAL)
        head(s, (-(r + 5.6), 0, 0.5), "z", 1, 0.6, 0.14, FRAME)
        return s
    return make


def beam(length):
    """Ceiling beam, local x along its length, z down from the ceiling face."""
    def make():
        h = length / 2
        s = Shape().prism([(-11, 0), (11, 0), (11, 1.2), (3, 1.2), (3, 7.8), (5.5, 7.8), (5.5, 9), (-5.5, 9), (-5.5, 7.8), (-3, 7.8), (-3, 1.2), (-11, 1.2)],
                          "x", -h, h, PETROL)
        for x in spread(-h + 6, h - 6, 30):
            for y in (-8.6, 8.6):
                head(s, (x, y, 1.2), "z", 1, 0.7, 0.2)
        for x in spread(-h + 21, h - 21, 47):
            for sign in (-1, 1):
                s.prism([(sign * 3, 1.2), (sign * 7.2, 1.2), (sign * 3, 7.8)], "x", x - 0.3, x + 0.3, FRAME)
        return s
    return make


def knee_plate():
    s = Shape().slab((-5, -13, 0), (5, 13, 0.6), "z", 1, 0.15, METAL)
    for x in (-3.2, 3.2):
        for y in (-10.5, -3.5, 3.5, 10.5):
            head(s, (x, y, 0.6), "z", 1, 0.7, 0.2, FRAME)
    return s


def pad_eye():
    s = Shape().slab((-5, -5, 0), (5, 5, 0.8), "z", 1, 0.2, FRAME)
    for x in (-3.6, 3.6):
        for y in (-3.6, 3.6):
            head(s, (x, y, 0.8), "z", 1, 0.6, 0.18)
    s.box((-0.7, -1.8, 0.8), (0.7, 1.8, 2.4), METAL)
    s.annulus((0, 0, 3.9), "x", -0.7, 0.7, 2.7, 1.5, METAL, n=16)
    return s


def detector():
    s = Shape().cyl((0, 0, 0), "z", 0, 0.8, 5.5, CERAMIC, n=20)
    s.annulus((0, 0, 0), "z", 0.8, 1.1, 5.3, 5.0, DARK, n=20)
    s.cone((0, 0, 0), "z", 0.8, 2.6, 5.0, 3.6, PANEL, n=20)
    s.cyl((0, 0, 0), "z", 2.6, 3.0, 3.6, PANEL, n=20, chamfer=0.2)
    s.cyl((2.4, 0, 0), "z", 3.0, 3.1, 0.4, DARK, n=8)
    return s


def downlight():
    """Housing of a ceiling downlight; local z down from the tray cover. No lamp, no emissive face: the client's lamp hangs below it."""
    s = Shape().cyl((0, 0, 0), "z", 0, 0.6, 10.0, FRAME, n=24)
    s.cyl((0, 0, 0), "z", 0.6, 8.6, 8.0, PETROL, n=24)
    s.annulus((0, 0, 0), "z", 8.6, 9.6, 8.4, 6.4, METAL, n=24)
    s.cyl((0, 0, 0), "z", 8.6, 8.9, 6.4, CERAMIC, n=24)
    for i in range(4):
        t = math.pi / 4 + i * math.pi / 2
        head(s, (9.0 * math.cos(t), 9.0 * math.sin(t), 0.6), "z", 1, 0.45, 0.1)
    return s


def diffuser():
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


def stringer():
    s = Shape().prism([(-3.2, 0), (3.2, 0), (3.2, 0.4), (1.4, 0.4), (1.1, 2.4), (-1.1, 2.4), (-1.4, 0.4), (-3.2, 0.4)], "x", -55, 55, BULKHEAD)
    for x in spread(-51, 51, 17):
        for y in (-2.4, 2.4):
            head(s, (x, y, 0.4), "z", 1, 0.4, 0.1)
    return s


def service_cover():
    s = Shape().slab((-22, -16, 0), (22, 16, 0.45), "z", 1, 0.1, FRAME)
    s.slab((-19.5, -13.5, 0.45), (19.5, 13.5, 0.75), "z", 1, 0.12, CERAMIC)
    for x in (-16.5, 0, 16.5):
        for y in (-10.5, 10.5):
            head(s, (x, y, 0.75), "z", 1, 0.9, 0.1)
    s.box((-3, -0.6, 0.75), (3, 0.6, 1.05), METAL)
    return s


def rail_cap(width):
    def make():
        s = Shape().slab((0, 0, 0), (3.0, width, 5.6), "x", 1, 0.6, STEEL)
        head(s, (3.0, width / 2, 2.8), "x", 1, 0.8, 0.15, FRAME)
        return s
    return make


def riser_ring():
    """Fixed tie-down eye on the plinth face: the eye stands on its lug (local y up)."""
    s = Shape().slab((-5, -5.5, 0), (5, 5.5, 0.5), "z", 1, 0.12, FRAME)
    for x in (-3.7, 3.7):
        for y in (-4.2, 4.2):
            head(s, (x, y, 0.5), "z", 1, 0.45, 0.08)
    s.slab((-1.6, -3.7, 0.5), (1.6, -1.3, 2.1), "z", 1, 0.25, METAL)
    s.annulus((0, 1.2, 0), "z", 0.85, 1.65, 3.1, 2.3, METAL, n=16)
    return s


def riser_strip():
    s = Shape().slab((-40, -6, 0), (40, 6, 0.4), "z", 1, 0.15, METAL)
    for x in spread(-36, 36, 18):
        for y in (-4.5, 4.5):
            head(s, (x, y, 0.4), "z", 1, 0.5, 0.07, FRAME)
    return s


def wear_plate():
    s = Shape().slab((-48, -4.25, 0), (48, 4.25, 0.4), "z", 1, 0.15, METAL)
    for x in spread(-44, 44, 22):
        for y in (-2.9, 2.9):
            head(s, (x, y, 0.4), "z", 1, 0.5, 0.06, FRAME)
    return s


def rail_stop():
    s = Shape().slab((-3, -3.5, 0), (3, 3.5, 3.3), "z", 1, 0.5, FRAME)
    s.box((-3, 2.2, 0.6), (3, 3.56, 2.6), OCHRE)
    s.cyl((0, -0.4, 0), "z", 3.3, 3.7, 1.0, METAL, n=10, chamfer=0.1)
    s.annulus((0, -2.0, 0), "z", 3.3, 3.55, 1.5, 1.05, METAL, n=12)
    return s


def rail_ring():
    """Saddle ring fitting on the wall-side tie-down rail; local y from the rail's inboard edge outboard, z up from the rail top."""
    s = Shape().box((-4, 0.2, 0), (4, 2.6, 1.55), STEEL)
    s.slab((-4, 0.2, 1.4), (4, 7.8, 2.9), "z", 1, 0.3, STEEL)
    for x in (-2.8, 2.8):
        head(s, (x, 1.4, 2.9), "z", 1, 0.5, 0.12, FRAME)
    s.box((-0.9, 1.5, 2.9), (0.9, 3.7, 4.6), METAL)
    s.annulus((0, 2.6, 6.6), "y", 2.2, 3.0, 3.0, 2.2, METAL, n=16)
    return s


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


def kick_plate():
    s = Shape().slab((-29.0, -17.0, 0), (29.0, 17.0, 0.35), "z", 1, 0.15, METAL)
    for x in spread(-26, 26, 13):
        for y in (-15.0, 15.0):
            head(s, (x, y, 0.35), "z", 1, 0.5, 0.08, FRAME)
    return s


def jamb_guard():
    s = Shape().slab((-3.2, -55, 0), (3.2, 55, 0.3), "z", 1, 0.12, METAL)
    for y in spread(-50, 50, 25):
        head(s, (0, y, 0.3), "z", 1, 0.45, 0.06, FRAME)
    return s


def architrave():
    s = Shape().slab((-3, -133, 0), (3, 133, 1.2), "z", 1, 0.35, FRAME)
    for y in spread(-126, 126, 36):
        head(s, (0, y, 1.2), "z", 1, 0.5, 0.1)
    return s


def joint_strip(length):
    def make():
        s = Shape().slab((-length / 2, -1.2, 0), (length / 2, 1.2, 0.35), "z", 1, 0.1, FRAME)
        for x in spread(-length / 2 + 3, length / 2 - 3, 12.5):
            head(s, (x, 0, 0.35), "z", 1, 0.4, 0.07)
        return s
    return make


def extinguisher():
    s = Shape().slab((-8, -25, 0), (8, 25, 0.5), "z", 1, 0.15, FRAME)
    for x in (-6.5, 6.5):
        for y in (-23.0, 23.0):
            head(s, (x, y, 0.5), "z", 1, 0.5, 0.08)
    s.box((-6.5, -22, 0.5), (6.5, -20.5, 13), METAL)
    s.cyl((0, 0, 6.6), "y", -20.5, 14, 5.6, ORANGE, n=18)
    s.cone((0, 0, 6.6), "y", 14, 18, 5.6, 2.2, ORANGE, n=18)
    s.cyl((0, 0, 6.6), "y", 18, 20, 2.0, METAL, n=12)
    s.box((-2, 20, 4.8), (2, 22.4, 8.6), METAL)
    s.box((-1, 22.4, 5.6), (1, 23.2, 13), DARK)
    s.annulus((0, 0, 6.6), "y", -4, -1.5, 5.95, 5.55, METAL, n=18)
    s.box((-6.2, -4, 0.5), (6.2, -1.5, 1.2), METAL)
    s.tube(fillet([(2, 21.2, 6.6), (7.0, 21.2, 6.6), (7.0, -10, 6.6)], 2.0), 0.7, DARK, n=8)
    s.cone((7.0, 0, 6.6), "y", -10, -15, 0.9, 1.5, DARK, n=10)
    return s


def first_aid():
    s = Shape().slab((-15, -12, 0), (15, 12, 8.4), "z", 1, 0.5, PANEL)
    s.slab((-14, -11, 8.4), (14, 11, 9.0), "z", 1, 0.25, CERAMIC)
    for y0, y1 in ((-9, -5), (5, 9)):
        s.cyl((-14.3, 0, 8.7), "y", y0, y1, 0.5, METAL, n=8)
    s.box((11, -2.5, 9.0), (13, 2.5, 9.6), METAL)
    s.slab((-6, 3, 9.0), (6, 8, 9.15), "z", 1, 0.05, FRAME)
    s.slab((-5.3, 3.7, 9.15), (5.3, 7.3, 9.2), "z", 1, 0.02, PANEL)
    for x in (-16.2, 16.2):
        s.box((x - 1.2, -1.6, 0), (x + 1.2, 1.6, 0.4), FRAME)
        head(s, (x + (0.3 if x > 0 else -0.3), 0, 0.4), "z", 1, 0.45, 0.08)
    return s


def breather():
    s = Shape().slab((-12, -15, 0), (12, 15, 10), "z", 1, 0.6, CERAMIC)
    s.box((-12.15, -1.5, 0), (12.15, 1.5, 10.15), ORANGE)
    s.box((-2, -1.5, 10.15), (2, 1.5, 10.7), METAL)
    s.slab((-5, 6, 10), (5, 10, 10.15), "z", 1, 0.05, FRAME)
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
    s.slab((-7, 16, 8.0), (7, 21, 8.15), "z", 1, 0.05, FRAME)
    s.slab((-6.3, 16.7, 8.15), (6.3, 20.3, 8.2), "z", 1, 0.02, PANEL)
    for x in (-19.2, 19.2):
        for y in (-18.0, 18.0):
            s.box((x - 1.2, y - 1.6, 0), (x + 1.2, y + 1.6, 0.4), FRAME)
            head(s, (x + (0.3 if x > 0 else -0.3), y, 0.4), "z", 1, 0.45, 0.08)
    return s


def strap_rack():
    """Rail with four pegs, a coiled lashing strap with its ratchet on each."""
    s = Shape().slab((-24, -2.5, 0), (24, 2.5, 0.6), "z", 1, 0.15, FRAME)
    for x in (-12.0, 0.0, 12.0):
        head(s, (x, 1.4, 0.6), "z", 1, 0.5, 0.08)
    for x in (-18.0, -6.0, 6.0, 18.0):
        s.cyl((x, 0, 0), "z", 0.6, 7.0, 0.7, METAL, n=8)
        s.cyl((x, 0, 0), "z", 7.0, 7.6, 1.3, METAL, n=10, chamfer=0.2)
        s.annulus((x, -2.3, 0), "z", 1.3, 6.3, 5.0, 3.1, OCHRE, n=18)
        s.box((x - 2.2, -12.6, 1.8), (x + 2.2, -7.4, 5.4), FRAME)
        s.cyl((x, -10.0, 3.6), "x", -2.6, 2.6, 1.3, METAL, n=10)
        s.box((x - 1.7, -15.2, 4.6), (x + 1.7, -12.0, 5.4), METAL)
    return s


def net_roll():
    """Rolled cargo net on two cradle brackets."""
    s = Shape()
    for x in (-40.0, 40.0):
        s.slab((x - 4, -11, 0), (x + 4, 9, 0.6), "z", 1, 0.15, FRAME)
        for y in (-9.0, 7.0):
            head(s, (x, y, 0.6), "z", 1, 0.55, 0.1)
        s.box((x - 1.5, -9.8, 0.6), (x + 1.5, -8.2, 18.0), FRAME)
        s.box((x - 1.5, -9.8, 16.8), (x + 1.5, -3.5, 18.0), FRAME)
        s.prism([(-8.2, 0.6), (-8.2, 9.0), (-1.5, 0.6)], "x", x - 0.3, x + 0.3, FRAME)
    s.cyl((0, 0, 9.4), "x", -55, 55, 7.6, SEAL, n=14)
    for x in (-27.0, 0.0, 27.0):
        s.annulus((x, 0, 9.4), "x", -1.6, 1.6, 8.0, 7.5, OCHRE, n=14)
        s.box((x - 1.2, -2.0, 17.3), (x + 1.2, 2.0, 18.2), FRAME)
    return s


def placard():
    s = Shape().slab((-15, -10, 0), (15, 10, 0.4), "z", 1, 0.1, FRAME)
    s.slab((-13.5, -8.5, 0.4), (13.5, 8.5, 0.52), "z", 1, 0.04, PANEL)
    for x in (-14.2, 14.2):
        for y in (-9.2, 9.2):
            head(s, (x, y, 0.4), "z", 1, 0.35, 0.07)
    return s


kit_def("liner fastener row, five", fastener_row, 56.9, 0.9, 0.14)
kit_def("rub rail 124", rub_rail(124.0), 62.2, 3.9, 2.6)
kit_def("rub rail 96", rub_rail(96.0), 48.2, 3.9, 2.6)
kit_def("lashing track 124", lashing_track(124.0), 62.0, 2.5, 1.8)
kit_def("lashing track 96", lashing_track(96.0), 48.0, 2.5, 1.8)
kit_def("joint cover strip 80", joint_strip(80.0), 40.0, 1.2, 0.42)
kit_def("wall return-air grille 64 x 16", return_grille, 32.0, 8.0, 1.5)
kit_def("nameplate holder, blank", plate_holder, 7.0, 3.2, 0.4)
kit_def("hoist pad-eye", pad_eye, 5.0, 5.0, 6.6)
kit_def("smoke detector", detector, 5.5, 5.5, 3.1)
kit_def("supply-air diffuser 62 x 26", diffuser, 31.0, 13.0, 1.7)
kit_def("downlight housing", downlight, 10.0, 10.0, 9.6)
kit_def("ceiling stringer 110", stringer, 55.0, 3.2, 2.5)
kit_def("ceiling service cover 44 x 32", service_cover, 22.0, 16.0, 1.05)
kit_def("plinth tie-down eye", riser_ring, 5.0, 5.5, 2.1)
kit_def("plinth scuff strip 80", riser_strip, 40.0, 6.0, 0.47)
kit_def("slot entry wear plate 96", wear_plate, 48.0, 4.25, 0.46)
kit_def("guide rail end stop with lock pin", rail_stop, 3.0, 3.56, 3.7)
kit_def("grab handle 40", handle, 2.0, 20.0, 5.4)
kit_def("wall control plate", control_plate, 6.0, 9.0, 0.95)
kit_def("bulkhead kick plate 58", kick_plate, 29.0, 17.0, 0.45)
kit_def("door post guard 110", jamb_guard, 3.2, 55.0, 0.36)
kit_def("door architrave 266", architrave, 3.0, 133.0, 1.3)
kit_def("joint cover strip 200", joint_strip(200.0), 100.0, 1.2, 0.42)
kit_def("fire extinguisher on bracket", extinguisher, 8.0, 25.0, 13.0)
kit_def("first aid cabinet", first_aid, 17.4, 12.0, 9.6)
kit_def("emergency breather box", breather, 14.4, 15.0, 10.7)
kit_def("equipment locker", locker, 20.4, 26.0, 9.0)
kit_def("lashing strap rack, four straps", strap_rack, 24.0, 2.5, 7.6)
kit_def("cargo net roll on cradles", net_roll, 44.0, 9.0, 18.2)
kit_def("placard frame, blank", placard, 15.0, 10.0, 0.52)


# ================================================================================================== walls
WALL_Y, KICK_Y, BACKING_Y = 308.6, 308.5, 321.0
# bay: panel centre X, name, X of the fastener rows, X and length of rub rail and track (the risers stand in front of the
# forward 12 cm of the fwd panels and at X -680 in front of the aft panels)
BAYS = ((-320.0, "fwd", -324.0, -320.0, 96), (-480.0, "mid", -480.0, -480.0, 124), (-640.0, "aft", -640.0, -626.0, 96))
RIB_X = (-402.7, -562.7)
TRACKS = {}


def walls():
    define("tie-down ring on track", track_ring)
    define("wall frame rib 206", wall_rib)
    for side, sign in SIDES:
        zone, n = f"{side} wall", (0, -sign, 0)
        rot = wall(n)
        panels, kicks = ["Wall_n*_panel_lower", "Wall_n*_panel_upper"], ["Wall_n*_kick"]
        y = sign * WALL_Y
        for x, bay, x_rows, x_rail, length in BAYS:
            for z, label in ((71.0, "lower panel, foot"), (141.0, "lower panel, head"), (149.5, "upper panel, foot"), (187.6, "upper panel, head")):
                put("liner fastener row, five", zone, f"{bay} bay fastener row, {label}", rot, (x_rows, y, z), panels,
                    "quarter-turn fasteners into the wall frame", "the liner panels are held to the frame along their long edges")
            put(f"rub rail {length}", zone, f"{bay} bay rub rail", rot, (x_rail, y, 105.0), panels,
                "two end shoes and three saddles screwed through the liner into the frame",
                "rubber rub rail at crate height: takes the knocks of cargo being slid against the wall")
            track = put(f"lashing track {length}", zone, f"{bay} bay lashing track", rot, (x_rail, y, 145.0), panels,
                        "screwed every 29 cm through the panel joint into the frame",
                        "tie-down track over the joint of the upper and lower liner panels", rows=(-1, 1))
            if track:
                TRACKS[(side, bay)] = track
                for dx in (slot_near(length, -34.0), slot_near(length, 34.0)):
                    place("tie-down ring on track", zone, f"{bay} bay tie-down ring, X {x_rail + dx:.0f}", (x_rail + dx, y, 145.0), [track],
                          "double-stud fitting locked into the track", "lashing point for straps and nets", rot=rot)
            put("wall return-air grille 64 x 16", zone, f"{bay} bay return-air grille", rot, (x, sign * KICK_Y, 43.0), kicks,
                "six screws into the kick plate", "low-level air return of the hold: frame, dark throat and six tilted blades")
            put("nameplate holder, blank", zone, f"{bay} bay panel data plate holder", rot, (x + 40.0, y, 131.0), panels,
                "two rivets", "holder for the panel's data plate (left blank)")
        for x in RIB_X:
            backs = []
            for dx in (-5.2, 5.2):
                p, name, full = hit((x + dx, sign * 310.0, 100.0), (0, sign, 0))
                if p is None or not name.startswith("Wall_n") or not name.endswith("_backing") or abs(abs(p[1]) - BACKING_Y) > 0.06:
                    raise ValueError(("Wall backing is not where expected", x + dx, name, p))
                backs.append(full)
            rib = place("wall frame rib 206", zone, f"frame rib at X {x:.0f}", (x, sign * BACKING_Y, 133.0), backs,
                        "bolted through both flanges into the two wall backings every 40 cm",
                        "frame station between two wall bays: closes the open joint of the backings and carries the vertical lashing track", rot=rot)
            define("lashing track 124", lashing_track(124.0))
            track = place("lashing track 124", zone, f"vertical lashing track on the rib at X {x:.0f}", (x, sign * (BACKING_Y - 14.6), 100.0), [rib],
                          "screwed to the rib face every 29 cm", "vertical tie-down track on the frame station", rot=wall(n, upright=True))
            for z in (100.0 + slot_near(124.0, -34.0), 100.0 + slot_near(124.0, 34.0)):
                place("tie-down ring on track", zone, f"tie-down ring on the rib at X {x:.0f}, Z {z:.0f}", (x, sign * (BACKING_Y - 14.6), z), [track],
                      "double-stud fitting locked into the track", "lashing point on the frame station", rot=rot)
    kit.measured("walls", dict(panelFaceY=WALL_Y, kickFaceY=KICK_Y, backingFaceY=BACKING_Y, bayCentresX=[b[0] for b in BAYS],
                               notBehind="the cold-chain unit (port mid bay), the cargo status board (starboard, X -647..-513) and the risers: "
                                         "a part whose footprint meets one of them is left out by the probe and listed in leftOutByProbe",
                               ribCentresX=list(RIB_X), ribFaceY=BACKING_Y - 14.6,
                               note="everything on the side walls stays outboard of |Y| 296 (crate volumes reach |Y| 282, upgrade racks 291, "
                                    "insulation cassettes Y -306..-279 above Z 168)"))


def tube_at(names, x_guess, sign, z):
    """Centre (x, y) and radius of a vertical tube standing near the side wall, from rays shot outboard."""
    xs, front = [], None
    x = x_guess - 9.0
    while x <= x_guess + 9.0:
        p, name, full = hit((x, sign * 250.0, z), (0, sign, 0))
        if p is not None and match(name, names):
            xs.append(x)
            if front is None or abs(p[1]) < abs(front[0][1]):
                front = (p, full)
        x += 0.125
    if not xs:
        raise ValueError(("No riser found", names, x_guess, z))
    r = (max(xs) - min(xs)) / 2 + 0.06
    return ((max(xs) + min(xs)) / 2, front[0][1] + sign * r), r, front[1], front[0]


def risers():
    got = {}
    for side, sign in SIDES:
        names = ["HabitatMesh_1467", "HabitatMesh_1468"] if sign < 0 else ["HabitatMesh_1530", "HabitatMesh_1531"]
        for x_guess in (-260.0, -680.0):
            for z in (92.0, 160.0):
                (cx, cy), r, full, apex = tube_at(names, x_guess, sign, z)
                d = round(WALL_Y - abs(cy), 2)
                r = round(r, 2)
                got[f"{side} {x_guess:.0f} z{z:.0f}"] = dict(centre=[round(cx, 2), round(cy, 2)], radius=r, offWall=d)
                rot = wall((0, -sign, 0), flip=sign < 0)
                f = round(WALL_Y - abs(apex[1]), 3)
                xh = round(float((np.array([apex[0] - cx, 0.0, 0.0]) @ rot)[0]), 2)
                key = f"riser clip r{r:.2f} d{d:.2f} f{f:.3f} x{xh:+.2f}"
                define(key, p_clip(r, d, f, xh))
                ear = [(cx - r - e, sign * (WALL_Y - 1.6), z + dz) for e in (2.5, 7.5) for dz in (-1.2, 1.2)]
                label = f"{side} wall: riser clip at X {x_guess:.0f}, Z {z:.0f}"
                if not face_free(ear, (0, sign, 0), ["Wall_n*_panel_lower", "Wall_n*_panel_upper"], "y", sign * WALL_Y, label):
                    continue
                _, _, panel = hit(ear[0], (0, sign, 0))
                place(key, f"{side} wall", f"riser clip at X {x_guess:.0f}, Z {z:.0f}", (cx, sign * WALL_Y, z), [panel, full],
                      "band round the riser, one ear screwed to the liner panel", "holds the riser pipe to the wall", rot=rot)
    kit.measured("risers", got)


def pipe_ends():
    """The two cove pipes on each side stop 26 cm short of the forward bulkhead: carry them into it."""
    got = {}
    for side, sign in SIDES:
        found = {}
        z = 216.0
        while z <= 268.0:
            p, name, full = hit((-237.0, sign * 262.0, z), (0, sign, 0))
            if p is not None and name in ("HabitatMesh_1469", "HabitatMesh_1486", "HabitatMesh_1532", "HabitatMesh_1549"):
                f = found.setdefault(full, dict(front=p[1], zs=[]))
                f["zs"].append(z)
                if abs(p[1]) < abs(f["front"]):
                    f["front"] = p[1]
            z += 0.125
        if len(found) != 2:
            raise ValueError(("Expected two cove pipes", side, list(found)))
        s, supports = Shape(), []
        for full, f in sorted(found.items()):
            r = (max(f["zs"]) - min(f["zs"])) / 2 + 0.06
            cy, cz = f["front"] + sign * r, (max(f["zs"]) + min(f["zs"])) / 2
            obj = bpy.data.objects[full]
            f["x"] = max((obj.matrix_world @ __import__("mathutils").Vector(c)).x for c in obj.bound_box)
            got[bpy.data.objects[full].get("ship_name")] = dict(endX=round(f["x"], 2), centre=[round(cy, 2), round(cz, 2)], radius=round(r, 2))
            s.cyl((0, cy, cz), "x", f["x"] + 0.015, -210.6, r + 0.2, CERAMIC, n=16)    # butt joint: 0.15 mm off the pipe end
            s.annulus((0, cy, cz), "x", f["x"] - 3.0, f["x"] + 3.0, r + 1.1, r + 0.4, METAL, n=16)
            s.cyl((0, cy, cz), "x", -210.6, -209.2, r + 2.6, FRAME, n=16)
            for i in range(6):
                t = math.pi / 6 + i * math.pi / 3
                head(s, (-210.6, cy + (r + 1.6) * math.cos(t), cz + (r + 1.6) * math.sin(t)), "x", -1, 0.5, 0.2)
            supports.append(full)
        for z in (240.0, 256.0):
            p, name, full = hit((-222.0, sign * 288.0, z), (1, 0, 0))
            if p is None or abs(p[0] + 209.2) > 0.06:
                raise ValueError(("Forward bulkhead face not where expected", side, z, name, p))
            if full not in supports:
                supports.append(full)
        unique(f"{side} wall", "cove pipes: sleeves and bulkhead flanges at the forward bulkhead", s, supports,
               "sleeves butt on the pipe ends; flanges bolted to the bulkhead lining",
               "the two cove pipes ended in mid-air 26 cm short of the bulkhead: sleeve couplings and penetration flanges carry them through")
    kit.measured("cove pipe ends", got)


# ================================================================================================ ceiling
Z_PLATE, Z_SOFFIT = 290.0, 287.6
BEAMS = ((-248.0, Z_SOFFIT, False), (-406.0, Z_PLATE, True), (-566.0, Z_PLATE, False))
CEILING = ["CargoMesh_0991", "Soffit_n00975*", "Ceiling_n00975"]


def ceiling_z(x, y):
    p, name, full = hit((x, y, 262.0), (0, 0, 1))
    if p is None or not match(name, CEILING):
        return None, name, full
    return p[2], name, full


def ceiling():
    define("ceiling beam 183", beam(183.0))
    define("ceiling beam stub 79", beam(79.0))
    beams = {}
    for x, z, centre in BEAMS:
        for side, sign in SIDES:
            supports = []
            for dx in (-9.0, 0.0, 9.0):
                for y in (92.0, 180.0, 270.0):
                    zz, name, full = ceiling_z(x + dx, sign * y)
                    if zz is not None and abs(zz - z) < 0.06 and full not in supports:
                        supports.append(full)
            if not supports:
                raise ValueError(("No ceiling over the beam", x, side))
            beams[(x, side)] = place("ceiling beam 183", "ceiling", f"{side} ceiling beam at X {x:.0f}", (x, sign * 180.5, z), supports,
                                     "top flange bolted to the ceiling plate every 30 cm",
                                     "transverse beam at the frame station, in line with the knee bracket in the cove", rot=CEIL_Y)
            if centre:
                supports = []
                for dx in (-9.0, 9.0):
                    zz, name, full = ceiling_z(x + dx, sign * 50.0)
                    if zz is not None and abs(zz - z) < 0.06:
                        supports.append(full)
                place("ceiling beam stub 79", "ceiling", f"{side} centre beam stub at X {x:.0f}", (x, sign * 49.5, z), supports,
                      "top flange bolted to the ceiling plate", "carries the beam across the aisle up to the cable raceway cut-out", rot=CEIL_Y)

    # fittings
    table = []
    for side, sign in SIDES:
        for x in (-335.0, -425.0, -535.0, -625.0):
            table.append(("hoist pad-eye", f"{side} hoist pad-eye at X {x:.0f}", (x, sign * 222.0), "four bolts through the ceiling plate into a doubler",
                          "overhead lifting point above the cargo positions"))
        for x in (-380.0, -598.0):
            table.append(("smoke detector", f"{side} smoke detector at X {x:.0f}", (x, sign * 245.0), "twist-lock base screwed to the ceiling",
                          "fire detection above the cargo positions"))
        for x in (-300.0, -500.0, -630.0):
            table.append(("supply-air diffuser 62 x 26", f"{side} supply-air diffuser at X {x:.0f}", (x, sign * 112.0), "four screws into the ceiling plate",
                          "air supply along the aisle edge: frame, dark throat and nine tilted blades"))
        for x in (-315.0, -486.0, -636.0):
            table.append(("ceiling stringer 110", f"{side} ceiling stringer at X {x:.0f}", (x, sign * 180.0), "riveted along both flanges",
                          "hat-section stiffener of the ceiling plate between two beams"))
        table.append(("ceiling service cover 44 x 32", f"{side} ceiling service cover", (-486.0, sign * 225.0), "six quarter-turns",
                      "access to the wiring above the ceiling plate"))
    table.append(("smoke detector", "aisle smoke detector, forward", (-428.0, -45.0), "twist-lock base screwed to the ceiling", "fire detection over the aisle"))
    table.append(("smoke detector", "aisle smoke detector, aft", (-680.0, 40.0), "twist-lock base screwed to the ceiling", "fire detection over the aisle by the service door"))
    for key, name, (x, y), fixing, why in table:
        z, surface_name, _ = ceiling_z(x, y)
        if z is None:
            SKIPPED.append(dict(item=f"ceiling: {name}", probe=[x, y, 262.0], met=surface_name, at=None, wanted=CEILING))
            continue
        put(key, "ceiling", name, CEIL, (x, y, z), CEILING, fixing, why)
    # the two light trays: the plain cover plate between the light strips of each
    covers = ["Tray_n00994_cover", "Tray_n00978_cover"]
    tray = []
    for x in (-550.0, -250.0):
        tray.append(("downlight housing", f"downlight housing at X {x:.0f}", CEIL, (x, 0.0), "flange with four screws into the tray cover",
                     "housing above the aisle lamp: the lamp of the client hangs 9.6 cm below its rim and had no fitting"))
    for x in (-600.0, -500.0, -290.0):
        tray.append(("joint cover strip 80", f"light tray cover joint strip at X {x:.0f}", CEIL_Y, (x, 0.0), "screwed every 12.5 cm",
                     "the tray cover is made of removable sections: cover strip over their joint"))
    for sign in (-1, 1):
        tray.append(("liner fastener row, five", f"light tray cover fasteners, {'port' if sign < 0 else 'starboard'} edge", CEIL, (-550.0, sign * 48.5),
                     "quarter-turn fasteners into the tray housing", "the cover sections are held along their long edges"))
    for key, name, rot, (x, y), fixing, why in tray:
        p, surface_name, _ = hit((x, y, 262.0), (0, 0, 1))
        if p is None or surface_name not in covers:
            SKIPPED.append(dict(item=f"ceiling: {name}", probe=[x, y, 262.0], met=surface_name, at=None, wanted=covers))
            continue
        put(key, "ceiling", name, rot, (x, y, p[2]), covers, fixing, why)
    kit.measured("ceiling", dict(plateZ=Z_PLATE, soffitZ=Z_SOFFIT, beamStationsX=[b[0] for b in BEAMS], beamDepth=9.0,
                                 lowestNewUndersideZ=Z_SOFFIT - 9.0, openJoint="X -405..-395 between CargoMesh_0991 and Ceiling_n00975: covered by the beam at X -406",
                                 runtimeLights="spots at (-250,0,266) and (-550,0,266), omni at (-470,0,235): all below every new ceiling part; "
                                               "the two downlight housings end 9.6 cm above the spots (positions read from the sources, not measured in the client)"))


def raceways_and_closure():
    # closing plate over the aft bulkhead (the bulkhead stops at Z 270, the header at Z 280; the ceiling is at 290/298)
    for y in (-250.0, -120.0, 120.0, 250.0):
        p, name, full = hit((-730.0, y, 285.0), (0, 0, -1))
        if p is None or name not in ("ServiceMesh_1086", "ServiceMesh_1091") or abs(p[2] - 270.0) > 0.06:
            raise ValueError(("Aft bulkhead top not where expected", y, name, p))
    p, name, header = hit((-730.0, 0.0, 285.0), (0, 0, -1))
    if p is None or name != "ServiceMesh_1096" or abs(p[2] - 280.0) > 0.06:
        raise ValueError(("Aft door header top not where expected", name, p))
    x0, x1 = -723.0, -721.5
    s = Shape()
    s.box((x0, -273.0, 270.0), (x1, -92.5, 297.0), BULKHEAD)
    s.box((x0, -92.5, 280.0), (x1, 92.5, 297.0), BULKHEAD)
    s.box((x0, 92.5, 270.0), (x1, 273.0, 297.0), BULKHEAD)
    for y in (-268.0, -230.0, -190.0, -150.0, -110.0, 110.0, 150.0, 190.0, 230.0, 268.0):
        s.slab((x1, y - 1.5, 271.0), (x1 + 1.2, y + 1.5, 296.0), "x", 1, 0.3, BULKHEAD)
    for y in (-70.0, -30.0, 30.0, 70.0):
        s.slab((x1, y - 1.5, 281.0), (x1 + 1.2, y + 1.5, 296.0), "x", 1, 0.3, BULKHEAD)
    for y in spread(-262.0, -100.0, 18.0) + spread(100.0, 262.0, 18.0):
        if min(abs(abs(y) - v) for v in (268.0, 230.0, 190.0, 150.0, 110.0)) > 3.0:
            head(s, (x1, y, 273.0), "x", 1, 0.6, 0.18)
    for y in spread(-84.0, 84.0, 14.0):
        if min(abs(abs(y) - v) for v in (70.0, 30.0)) > 3.0 and abs(y) > 16.0:      # the raceway gland plate sits at |Y| < 11.5
            head(s, (x1, y, 283.0), "x", 1, 0.6, 0.18)
    closure = unique("aft bulkhead", "closing plate over the aft bulkhead", s,
                     ["ServiceMesh_1086", "ServiceMesh_1091", "ServiceMesh_1096"],
                     "stands on the bulkhead top and the door header, bolted along its foot; fourteen stiffeners",
                     "the bulkhead stopped 20 to 28 cm short of the ceiling and left an open slot into the void over the service bay")
    # raceway between the two light trays
    pa, na, tray_aft = hit((-400.0, 0.0, 288.0), (-1, 0, 0))
    pf, nf, tray_fwd = hit((-400.0, 0.0, 288.0), (1, 0, 0))
    if na != "Tray_n00994_housing" or nf != "Tray_n00978_housing":
        raise ValueError(("Light tray housings not where expected", na, pa, nf, pf))
    xa, xf = pa[0], pf[0]
    s = Shape().box((xa, -8.0, 286.0), (xf, 8.0, 290.0), PETROL)
    for x in (xa + 14.0, -428.0, -384.0, xf - 14.0):
        s.box((x - 1.5, -8.4, 285.7), (x + 1.5, 8.4, 290.0), FRAME)
        for y in (-5.5, 5.5):
            head(s, (x, y, 285.7), "z", -1, 0.45, 0.1)
    supports = [tray_aft, tray_fwd]
    for x in (-430.0, -370.0):
        z, name, full = ceiling_z(x, 0.0)
        if z is None or abs(z - Z_PLATE) > 0.06:
            raise ValueError(("Ceiling over the raceway not where expected", x, name, z))
        supports.append(full)
    unique("ceiling", "cable raceway between the two light trays", s, supports,
           "butts into both tray housings; four straps screwed to the ceiling plate",
           "the wiring of the two light trays runs in this raceway; it passes the centre beam through the cut-out between the two stubs")
    pb, nb, _ = hit((-690.0, 0.0, 288.0), (1, 0, 0))
    if nb != "Tray_n00994_housing":
        raise ValueError(("Aft end of the light tray not where expected", nb, pb))
    xb = pb[0]
    s = Shape().box((x1, -8.0, 286.0), (xb, 8.0, 290.0), PETROL)
    s.slab((x1, -11.5, 283.5), (x1 + 1.0, 11.5, 292.5), "x", 1, 0.25, FRAME)
    for y in (-10.0, 10.0):
        for z in (284.6, 291.4):
            head(s, (x1 + 1.0, y, z), "x", 1, 0.45, 0.1)
    for x in (xb - 14.0, -702.0):
        s.box((x - 1.5, -8.4, 285.7), (x + 1.5, 8.4, 290.0), FRAME)
        for y in (-5.5, 5.5):
            head(s, (x, y, 285.7), "z", -1, 0.45, 0.1)
    z, name, full = ceiling_z(-680.0, 0.0)
    if z is None or abs(z - Z_PLATE) > 0.06:
        raise ValueError(("Ceiling over the aft raceway not where expected", name, z))
    unique("ceiling", "cable raceway from the aft light tray to the bulkhead, with gland plate", s, [_full(nb), full, closure],
           "butts into the tray housing; strap to the ceiling plate; gland plate screwed to the closing plate",
           "the tray wiring leaves the hold aft through a gland plate in the closing plate over the bulkhead")
    kit.measured("raceways", dict(betweenTraysX=[round(xa, 2), round(xf, 2)], aftX=[x1, round(xb, 2)], section="16 x 4 cm, Z 286..290",
                                  closingPlate=dict(x=[x0, x1], z=[270.0, 297.0], overHeaderFromZ=280.0, halfWidth=273.0,
                                                    note="the pressure liner slopes in to |Y| 273.4 at Z 297.4; the plate stops at 297")))


def _full(short):
    return kit.base_name(short)


# ========================================================================================== deck and slots
SLOTS = ((0, "port forward", -380.0, -1), (1, "starboard forward", -380.0, 1), (3, "port aft", -580.0, -1))
LASH_DX = 47.75          # crate-local |X| 19.5..23.5: clear of the crates' own bands (14.25..17.75) and of the label (|X| < 13)
RINGS = {}
EYE_Z = 13.3             # centre of the plinth tie-down eyes


def deck():
    define("tie-down rail end cap 11.0", rail_cap(11.0))
    define("tie-down rail end cap 7.9", rail_cap(7.9))
    define("tie-down ring on the wall-side rail", rail_ring)
    tops = {}
    for side, sign in SIDES:
        zone = "deck and slots"
        plinth = _full("CargoMesh_0235" if sign < 0 else "CargoMesh_0244")
        inner = _full("CargoMesh_0236" if sign < 0 else "CargoMesh_0245")
        outer = _full("CargoMesh_0237" if sign < 0 else "CargoMesh_0246")
        for rail, label, y_lo, width in ((inner, "aisle-side", 134.5, 11.0), (outer, "wall-side", 300.5, 7.9)):
            key = f"tie-down rail end cap {width:.1f}"
            for end, x, turn in (("aft", -694.0, True), ("forward", -246.0, False)):
                # local +x is the outward end face; mirrored placement is a half turn about Z
                if turn:
                    rot = np.array([[-1, 0, 0], [0, -1, 0], [0, 0, 1]], dtype="f8")
                    at = (x, (y_lo + width) if sign > 0 else -y_lo, 23.0)
                else:
                    rot = np.eye(3)
                    at = (x, y_lo if sign > 0 else -(y_lo + width), 23.0)
                place(key, zone, f"{side} {label} rail end cap, {end}", at, [plinth, rail],
                      "pressed onto the rail end, one screw; stands on the plinth", "closes the open end of the tie-down rail", rot=rot)
        # plinth face to the aisle
        rot = wall((0, -sign, 0))
        for x in (-285.0, -480.0) + ((-600.0,) if sign > 0 else ()):
            put("plinth scuff strip 80", zone, f"{side} plinth scuff strip at X {x:.0f}", rot, (x, sign * 137.0, 11.0), ["CargoMesh_0235", "CargoMesh_0244"],
                "countersunk screws along both edges", "steel wear strip where boots and the loader strike the plinth face")
        p, name, _ = hit((-300.0, sign * 303.0, 40.0), (0, 0, -1))
        tops[side] = round(p[2], 3)
    for index, label, xc, sign in SLOTS:
        side = "port" if sign < 0 else "starboard"
        zone = "deck and slots"
        rot = wall((0, -sign, 0))
        outer = _full("CargoMesh_0237" if sign < 0 else "CargoMesh_0246")
        for dx in (-LASH_DX, LASH_DX):
            x = xc + dx
            front = put("plinth tie-down eye", zone, f"slot {index} front tie-down eye, X {x:.1f}", rot, (x, sign * 137.0, EYE_Z), ["CargoMesh_0235", "CargoMesh_0244"],
                        "backplate with four screws into the plinth frame; sits under the overhang of the tie-down rail",
                        f"front anchor of the lashing over the cargo of slot {index} ({label}); fixed to the slot")
            turn = np.eye(3) if sign > 0 else np.array([[-1, 0, 0], [0, -1, 0], [0, 0, 1]], dtype="f8")
            rear = place("tie-down ring on the wall-side rail", zone, f"slot {index} rear tie-down ring, X {x:.1f}", (x, sign * 300.5, tops[side]), [outer],
                         "saddle clamped over the rail, two screws", f"rear anchor of the lashing over the cargo of slot {index} ({label}); fixed to the slot", rot=turn)
            RINGS[(index, dx)] = (front, rear)
        put("slot entry wear plate 96", zone, f"slot {index} entry wear plate", np.eye(3), (xc, sign * 151.25, 23.0), ["CargoMesh_0235", "CargoMesh_0244"],
            "countersunk screws", f"wear plate where the pallet is dragged over the plinth edge into slot {index}")
        for gx in (xc + 60.0, xc - 60.0):
            turn = np.eye(3) if sign < 0 else np.array([[-1, 0, 0], [0, -1, 0], [0, 0, 1]], dtype="f8")
            put("guide rail end stop with lock pin", zone, f"slot {index} guide rail end stop, X {gx:.0f}", turn, (gx, sign * 150.5, 23.0), ["CargoMesh_0235", "CargoMesh_0244"],
                "bolted to the plinth; lock pin with pull ring", f"end stop in line with the guide rail of slot {index}: the pin is drawn to let the pallet in",
                clear=0.25)
    kit.measured("deck and slots", dict(plinthTopZ=23.0, plinthFaceY=137.0, wallSideRailTopZ=tops, railOverhangsPlinthBy=2.5,
                                        slots={str(i): dict(centre=[x, s * 222.0, 30.0], lashingsAtX=[x - LASH_DX, x + LASH_DX]) for i, _, x, s in SLOTS},
                                        note="nothing is put on the aisle deck (parts 00755, 02297, 02313 and the two hatches are listed as replaced by receipts; "
                                             "the loader runs there). Slot fittings stay below Z 27 or outboard of |Y| 291: the upgrade racks fill the rest."))


def terminal():
    base, post = _full("CargoMesh_0253"), None
    p, name, grip_in = hit((-305.0, -110.0, 30.0), (0, 0, -1))
    p2, name2, grip_out = hit((-305.0, -133.0, 20.0), (0, 0, -1))
    if abs(p[2] - 1.72) > 0.06 or abs(p2[2] - 1.72) > 0.06:
        raise ValueError(("Deck by the terminal not where expected", name, p, name2, p2))
    pt, nt, _ = hit((-310.0, -85.0, 30.0), (0, 0, -1))
    z = 1.72
    s = Shape()
    s.prism([(-308.6, z), (-301.4, z), (-302.6, z + 1.5), (-307.4, z + 1.5)], "y", -137.0, -96.5, SEAL)
    for y in (-131.0, -114.0, -102.0):
        s.box((-309.0, y - 0.8, z), (-301.0, y + 0.8, z + 0.25), FRAME)
        for x in (-308.6, -301.4):
            head(s, (x, y, z + 0.25), "z", 1, 0.3, 0.06)
    s.slab((-309.0, -137.0, z), (-301.0, -136.3, 4.6), "y", 1, 0.15, FRAME)
    s.box((-306.5, -97.7, z + 1.5), (-303.5, -96.5, 5.9), FRAME)          # cable gland on the side of the post foot
    unique("cargo terminal", "terminal feed cable protector on the deck", s, [base, grip_in, grip_out, _full("CargoMesh_0235")],
           "three straps screwed to the deck; gland plate on the plinth face", "the terminal post had no feed: a low ramped protector carries its cable from the plinth to the post foot")
    s = Shape()
    for x in (-317.5, -302.5):           # off the diagonals of the foot block's top face
        for y in (-94.6, -75.4):
            head(s, (x, y, 9.0), "z", 1, 1.0, 0.5, METAL, n=6)
            s.cyl((x, y, 0), "z", 9.5, 9.9, 0.5, FRAME, n=8)
    unique("cargo terminal", "terminal post foot anchor bolts", s, [base], "four anchor bolts through the foot plate", "the post foot was a bare block")
    kit.measured("cargo terminal", dict(deckZ=z, cableX=[-308.6, -301.4], note="outboard of the post; the screen side and the aisle stay clear"))


# ============================================================================================== cold chain
def cold_chain():
    body, front = _full("CargoMesh_0297"), _full("CargoMesh_0298")
    plinth = _full("CargoMesh_0235")
    for x in (-509.0, -451.0):
        p, name, _ = hit((x, -298.2, 60.0), (0, 0, 1))
        if name != "CargoMesh_0297" or abs(p[2] - 75.5) > 0.06:
            raise ValueError(("Cold-chain unit underside not where expected", x, name, p))
        p, name, _ = hit((x, -298.2, 60.0), (0, 0, -1))
        if name != "CargoMesh_0235" or abs(p[2] - 23.0) > 0.06:
            raise ValueError(("Plinth under the cold-chain unit not where expected", x, name, p))
    s = Shape()
    for x in (-509.0, -451.0):
        s.slab((x - 4.5, -300.3, 23.0), (x + 4.5, -292.0, 23.6), "z", 1, 0.15, FRAME)
        for bx in (x - 3.4, x + 3.4):
            head(s, (bx, -293.3, 23.6), "z", 1, 0.6, 0.2)
        s.box((x - 2.0, -300.2, 23.6), (x + 2.0, -296.2, 74.9), FRAME)
        s.box((x - 4.0, -300.2, 74.9), (x + 4.0, -296.1, 75.5), FRAME)
        s.prism([(-296.2, 23.6), (-292.6, 23.6), (-296.2, 33.0)], "x", x - 0.3, x + 0.3, FRAME)
    s.box((-507.0, -299.2, 48.0), (-453.0, -297.2, 50.5), FRAME)
    s.tube([(-507.0, -298.2, 71.0), (-455.0, -298.2, 27.5)], 0.8, METAL, n=6)
    unique("cold-chain unit", "cold-chain unit floor support frame", s, [plinth, body],
           "two legs with foot plates bolted to the plinth, cross rail and diagonal brace; cap plates under the unit",
           "the unit hung on the wall with nothing under it: a floor frame takes its weight")
    # refrigerant lines from the unit's forward side down to a gland in the kick plate
    # (upward is shut: the header rail, its label plate and the cove pipe leave no way past)
    p, name, _ = hit((-420.0, -297.8, 96.0), (-1, 0, 0))
    if name != "CargoMesh_0297" or abs(p[0] + 441.0) > 0.06:
        raise ValueError(("Cold-chain unit side not where expected", name, p))
    p, name, kick = hit((-432.0, -299.0, 50.0), (0, -1, 0))
    if name != "Wall_n00842_kick" or abs(p[1] + KICK_Y) > 0.06:
        raise ValueError(("Kick plate beside the unit not where expected", name, p))
    p, name, panel = hit((-432.0, -299.0, 78.0), (0, -1, 0))
    if name != "Wall_n00023_panel_lower" or abs(p[1] + WALL_Y) > 0.06:
        raise ValueError(("Liner panel beside the unit not where expected", name, p))
    s = Shape()
    s.tube(fillet([(-441.0, -297.8, 96.0), (-434.5, -297.8, 96.0), (-434.5, -297.8, 51.0), (-434.5, -307.9, 51.0)], 2.2), 1.3, SEAL, n=10)
    s.tube(fillet([(-441.0, -297.8, 90.0), (-430.5, -297.8, 90.0), (-430.5, -297.8, 46.0), (-430.5, -307.9, 46.0)], 1.8), 0.7, METAL, n=8)
    for z in (96.0, 90.0):
        s.cyl((0, -297.8, z), "x", -441.0, -440.2, 2.0 if z > 93 else 1.3, FRAME, n=10)
    s.slab((-440.0, -308.5, 41.5), (-425.0, -307.9, 55.5), "y", 1, 0.15, METAL)
    for x in (-438.6, -426.4):
        for z in (42.9, 54.1):
            head(s, (x, -307.9, z), "y", 1, 0.45, 0.1, FRAME)
    s.cyl((-434.5, 0, 51.0), "y", -307.9, -306.9, 2.0, FRAME, n=10)
    s.cyl((-430.5, 0, 46.0), "y", -307.9, -306.9, 1.3, FRAME, n=10)
    s.box((-436.6, -308.6, 76.8), (-428.9, -296.2, 79.2), FRAME)
    unique("cold-chain unit", "refrigerant lines from the unit to the gland in the kick plate", s, [body, kick, panel],
           "unions on the unit's side; standoff saddle on the liner panel; gland plate screwed to the kick plate",
           "insulated suction line and liquid line: they start at the unit and end in a gland plate through the kick plate")
    # access door trim, kept aft of X -468 (the upgrade rack box begins at X -467)
    for x, z in ((-470.0, 148.0), (-510.0, 100.0), (-510.0, 196.0), (-499.0, 150.0)):
        p, name, _ = hit((x, -286.5, z), (0, -1, 0))
        if name != "CargoMesh_0298" or abs(p[1] + 291.2) > 0.06:
            raise ValueError(("Cold-chain unit front not where expected", x, z, name, p))
    y = round(float(p[1]), 4)
    s = Shape()
    for z in (138.0, 158.0):
        s.cyl((-470.0, 0, z), "y", y, y + 0.3, 1.7, FRAME, n=12)
        s.cyl((-470.0, 0, z), "y", y + 0.3, y + 3.9, 0.8, METAL, n=10)
    s.cyl((-470.0, y + 3.9, 0), "z", 135.0, 161.0, 1.0, METAL, n=12)
    unique("cold-chain unit", "cold-chain unit access door pull handle", s, [front], "two rosettes screwed to the unit's front panel",
           "the front panel is the service access: a hand hold to open it")
    s = Shape()
    for z in (100.0, 196.0):
        s.cyl((-511.6, y + 0.8, 0), "z", z - 4.0, z + 4.0, 0.8, METAL, n=10)
        s.box((-511.6, y, z - 4.0), (-506.5, y + 0.3, z + 4.0), FRAME)
        for hz in (z - 2.6, z + 2.6):
            head(s, (-508.2, y + 0.3, hz), "y", 1, 0.35, 0.07)
    unique("cold-chain unit", "cold-chain unit access door hinges", s, [front], "hinge leaves screwed to the unit's front panel",
           "the access door swings on two hinges at its aft edge")
    s = Shape()
    s.slab((-505.5, y, 147.0), (-492.5, y + 0.3, 153.0), "y", 1, 0.08, FRAME)
    s.slab((-504.7, y + 0.3, 147.8), (-493.3, y + 0.38, 152.2), "y", 1, 0.03, PANEL)
    unique("cold-chain unit", "cold-chain unit data plate holder, blank", s, [front], "two rivets", "position for the unit's data plate (left blank)")
    kit.measured("cold-chain unit", dict(body="CargoMesh_0297 X -519..-441, Y -309..-296, Z 75.5..220.5", frontFaceY=y,
                                         serviceSpace="X -519..-441 from the front face to the slot line stays empty (zone 'cold-chain unit service space'); "
                                                      "the handle stands 5.2 cm proud, the legs stay behind the front face",
                                         note="the P4 cold-unit set (24 parts) was rejected earlier and is not installed; nothing here depends on it"))


# ============================================================================================== bulkheads
def aft_bulkhead():
    x, n = -721.0, (1, 0, 0)
    rot = wall(n)
    port, stbd = ["ServiceMesh_1086"], ["ServiceMesh_1091"]
    zone = "aft bulkhead"
    for side, sign, surfaces in (("port", -1, port), ("starboard", 1, stbd)):
        put("door architrave 266", "aft door", f"service door architrave, {side}", rot, (x, sign * 104.2, 135.5), surfaces,
            "screwed every 36 cm", "closes the step between the door post and the bulkhead plate")
        put("grab handle 40", "aft door", f"grab handle {side} of the service door", rot, (x, sign * 113.0, 105.0), surfaces,
            "two rosettes screwed to the bulkhead", "hand hold when stepping over the service door threshold")
        for y in (158.0, 252.0):
            put("joint cover strip 200", zone, f"{side} plate joint cover strip, Y {sign * y:.0f}", wall(n, upright=True), (x, sign * y, 150.0), surfaces,
                "screwed every 12.5 cm", "cover strip over a butt joint of the bulkhead plating")
        for y in (138.5, 205.0, 271.0):
            put("bulkhead kick plate 58", zone, f"{side} bulkhead kick plate, Y {sign * y:.0f}", rot, (x, sign * y, 21.0), surfaces,
                "screwed along both long edges", "steel kick plate at the foot of the bulkhead, in the trench behind the plinth")
        put("door post guard 110", "aft door", f"service door post guard, {side}", rot, (-717.5, sign * 95.0, 61.5),
            ["ServiceMesh_1089", "ServiceMesh_1094"], "five countersunk screws", "wear plate where cargo and boots strike the door post")
        put("joint cover strip 80", "aft door", f"service door header fixing strip, {side}", rot, (-717.5, sign * 44.0, 277.4), ["ServiceMesh_1096"],
            "screwed every 12.5 cm", "fixing line of the door header to the bulkhead frame, above the sign")
    put("fire extinguisher on bracket", zone, "fire extinguisher on bracket, port of the service door", rot, (x, -134.0, 88.0), port,
        "backplate with four screws; foot shelf and strap hold the bottle", "fire fighting at the service door")
    put("wall control plate", zone, "service door intercom and control plate", rot, (x, -127.0, 142.0), port,
        "four screws", "door control and intercom position beside the service door (no lettering)")
    put("lashing strap rack, four straps", zone, "lashing strap rack with four coiled straps", rot, (x, -205.0, 190.0), port,
        "rail with three screws; each strap hangs on its peg by the coil", "stowage for the spare lashing straps and their ratchets")
    put("placard frame, blank", zone, "stowage plan placard frame, port", rot, (x, -205.0, 128.0), port,
        "four screws", "frame for the lashing plan placard (left blank)")
    put("first aid cabinet", zone, "first aid cabinet", rot, (x, 136.0, 142.0), stbd,
        "two side lugs screwed to the bulkhead", "first aid kit at shoulder height by the service door")
    put("emergency breather box", zone, "emergency breather box", rot, (x, 136.0, 92.0), stbd,
        "four lugs screwed to the bulkhead", "escape breathing set under the first aid cabinet")
    put("cargo net roll on cradles", zone, "rolled cargo net on two cradles", rot, (x, 205.0, 196.0), stbd,
        "two cradle brackets, two bolts each; three straps round the roll", "stowage for the cargo net")
    put("placard frame, blank", zone, "stowage plan placard frame, starboard", rot, (x, 205.0, 128.0), stbd,
        "four screws", "frame for the net rigging placard (left blank)")
    kit.measured("aft bulkhead", dict(faceX=x, postFaceX=-717.5, plateTopZ=270.0,
                                      note="the plinths begin at X -700: the fittings stand over the 21 cm trench between bulkhead and plinth, "
                                           "clear of slot 3 (X >= -635) and of the service keep-clear box (X >= -667)"))


def forward_bulkhead():
    x, n = -209.2, (-1, 0, 0)
    rot = wall(n)
    zone = "forward bulkhead"
    for side, sign in SIDES:
        panel = ["Formed_panel_n01072-1" if sign < 0 else "Formed_panel_n01077-1"]
        kick = ["Kickplate_n01072-1" if sign < 0 else "Kickplate_n01077-1"]
        band = ["Header_band_n01072-1" if sign < 0 else "Header_band_n01077-1"]
        put("door architrave 266", "forward door", f"habitat door architrave, {side}", rot, (x, sign * 104.2, 136.5), panel + kick + band,
            "screwed every 36 cm", "closes the step between the door post and the bulkhead lining")
        put("grab handle 40", "forward door", f"grab handle {side} of the habitat door", rot, (x, sign * 113.0, 105.0), panel,
            "two rosettes screwed to the bulkhead", "hand hold when stepping over the habitat door threshold")
        for y in (140.0, 205.0, 270.0):
            put("bulkhead kick plate 58", zone, f"{side} bulkhead kick plate, Y {sign * y:.0f}", rot, (x, sign * y, 22.5), kick,
                "screwed along both long edges", "steel kick plate at the foot of the bulkhead")
        put("door post guard 110", "forward door", f"habitat door post guard, {side}", rot, (-212.5, sign * 95.0, 61.5),
            ["Replaces_n01075", "Replaces_n01080"], "five countersunk screws", "wear plate where cargo and boots strike the door post")
        put("joint cover strip 80", "forward door", f"habitat door header fixing strip, {side}", rot, (-212.5, sign * 44.0, 281.0), ["Replaces_n01082"],
            "screwed every 12.5 cm", "fixing line of the door header to the bulkhead frame, above the sign")
        put("joint cover strip 200", zone, f"{side} lining joint cover strip", wall(n, upright=True), (x, sign * 236.0, 152.0), panel + kick + band,
            "screwed every 12.5 cm", "cover strip over the joint of the bulkhead lining")
    port, stbd = ["Formed_panel_n01072-1"], ["Formed_panel_n01077-1"]
    put("equipment locker", zone, "lashing gear locker", rot, (x, -170.0, 132.0), port,
        "four lugs screwed to the bulkhead", "locker for shackles, edge protectors and spare fittings")
    put("placard frame, blank", zone, "load plan placard frame", rot, (x, -170.0, 190.0), port, "four screws", "frame for the load plan (left blank)")
    put("wall control plate", zone, "habitat door intercom and control plate", rot, (x, 127.0, 142.0), stbd,
        "four screws", "door control and intercom position beside the habitat door (no lettering)")
    put("fire extinguisher on bracket", zone, "fire extinguisher on bracket, starboard of the habitat door", rot, (x, 134.0, 88.0), stbd,
        "backplate with four screws; foot shelf and strap hold the bottle", "fire fighting at the habitat door")
    put("lashing strap rack, four straps", zone, "lashing strap rack with four coiled straps, forward", rot, (x, 190.0, 190.0), stbd,
        "rail with three screws; each strap hangs on its peg by the coil", "stowage for lashing straps by the forward cargo positions")
    kit.measured("forward bulkhead", dict(faceX=x, postFaceX=-212.5,
                                          note="the habitat side of this bulkhead (X -190.8) belongs to the H02 candidate; nothing here reaches through the door"))


def build(cargo=None):
    kit.start("C01", "Cargo hold, whole compartment")
    walls()
    risers()
    pipe_ends()
    ceiling()
    raceways_and_closure()
    deck()
    terminal()
    cold_chain()
    aft_bulkhead()
    forward_bulkhead()
    if cargo:
        cargo()
    return kit.STATE
