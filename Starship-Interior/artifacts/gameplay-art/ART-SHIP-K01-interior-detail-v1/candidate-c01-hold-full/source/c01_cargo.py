"""Crate-borne securing for the hold (zone "crate-borne securing") and the stand-ins it is drawn against.

The runtime puts a pallet and up to eight small crates (or large ones) into a slot; none of that is in the
import manifest. Sizes and fill order as read from Starship-Unreal-Lab (not re-measured in a client run):
  SourceData/runtime-cargo-bindings.json models[] and motion.cargoSlots, WayfarerCargo.cpp:127-129,
  WayfarerCargoPresentation.cpp:60-66.
  pallet  deck X+-54 Y+-59 Z 12.75..17.25, three runners along Y (X 44..54, -5..5, -54..-44; Z 0..13), slot root Z 30
  S1      body X+-25 Y+-27 Z 0..50; two bands round X at |X| 14.25..17.75, 1.4..1.5 cm proud
  L4      body X+-25 Y+-55.75 Z 0..103.5
  crate J row = J//4 (0 fore X +26.25, 1 aft X -26.25), column = J%2 (Y -28.75 / +28.75), level = (J//2)%2 (Z +18 / +71.5)
The stand-ins are plain boxes in the collection "C01 stand-in | ..."; they are not delivered and not in changes.json.
One load state is drawn (slot 0: 8 small crates, slot 1: 6, slot 3: 4); cargo-mounts.json lists every slot / row /
height combination with its placement, for the main developer to wire into the runtime.
"""
import math
import sys

sys.dont_write_bytecode = True
import bpy
import numpy as np

import kit
from kit import Shape, define, place
import c01_detail as d
from c01_detail import FRAME, METAL, OCHRE, PANEL, SEAL, STEEL, head

ZONE = d.CARGO_ZONE
STAND = "C01 stand-in | runtime cargo (not delivered)"
DRAWN = {0: 8, 1: 6, 3: 4}
TURN = np.array([[-1, 0, 0], [0, -1, 0], [0, 0, 1]], dtype="f8")
SLOT_Z, PALLET_TOP, CRATE_Z = 30.0, 47.25, (48.0, 101.5)
TOPS = {"low": 98.0, "high": 151.5}
EDGE = 55.75           # crate stack face from the slot centre line
PAD = 0.4              # edge protector thickness
MOUNTS = []


def stand_in(name, lo, hi, finish):
    group = bpy.data.collections.get(STAND)
    if group is None:
        group = bpy.data.collections.new(STAND)
        bpy.context.scene.collection.children.link(group)
    full = f"C01 stand-in | {name}"
    obj = bpy.data.objects.new(full, kit._mesh(full, Shape().box(lo, hi, finish)))
    obj["stand_in"] = "runtime cargo, not delivered"
    group.objects.link(obj)
    return full


def ribbon(shape, path, width, thick, finish):
    """Flat webbing along a polyline in the local (y, z) plane, `width` wide along x."""
    pts = [np.array(p, dtype="f8") for p in path]
    rings = []
    for i, p in enumerate(pts):
        a = pts[i] - pts[i - 1] if i else pts[1] - pts[0]
        b = pts[i + 1] - pts[i] if i + 1 < len(pts) else pts[-1] - pts[-2]
        a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
        t = a + b
        t /= np.linalg.norm(t)
        n = np.array([-t[1], t[0]])
        s = (thick / 2) / max(float(a @ t), 0.4)
        u, v = p + n * s, p - n * s
        rings.append([(-width / 2, u[0], u[1]), (width / 2, u[0], u[1]), (width / 2, v[0], v[1]), (-width / 2, v[0], v[1])])
    shape.loft(rings, finish)


def slab_along(shape, centre, direction, half_len, half_w, t0, t1, finish):
    """Box lying along `direction` in the local (y, z) plane; t is measured along the left-hand normal."""
    c, t = np.array(centre, dtype="f8"), np.array(direction, dtype="f8")
    t /= np.linalg.norm(t)
    n = np.array([-t[1], t[0]])
    rings = []
    for s in (-half_len, half_len):
        q = c + t * s
        a, b = q + n * t0, q + n * t1
        rings.append([(-half_w, a[0], a[1]), (half_w, a[0], a[1]), (half_w, b[0], b[1]), (-half_w, b[0], b[1])])
    shape.loft(rings, finish)


def lashing(top, eye_z, ring_top_z):
    """Ratchet lashing over one crate row. Local frame: x across the strap, y outboard from the slot centre line, z = ship Z.
    eye_z: inside top of the plinth eye; ring_top_z: inside top of the wall-side rail ring."""
    def make():
        s = Shape()
        fy = lambda y_abs: y_abs - 222.0
        # front hook in the plinth eye (eye ring |Y| 135.35..136.15)
        s.prism([(-0.8, eye_z - 0.7), (0.8, eye_z - 0.7), (0.0, eye_z)], "y", fy(135.15), fy(136.4), METAL)
        s.box((-1.5, fy(134.6), eye_z - 1.1), (1.5, fy(135.15), eye_z + 3.9), METAL)
        # rear hook in the rail ring (ring |Y| 302.7..303.5)
        s.prism([(-0.8, ring_top_z - 0.7), (0.8, ring_top_z - 0.7), (0.0, ring_top_z)], "y", fy(302.2), fy(303.9), METAL)
        s.box((-1.5, fy(301.6), ring_top_z - 1.1), (1.5, fy(302.2), ring_top_z + 4.4), METAL)
        zt = top + PAD + 0.15
        front = [(fy(134.85), eye_z + 3.7), (fy(133.9), eye_z + 5.9), (fy(133.9), 28.8), (-(EDGE + PAD + 0.15), zt)]
        # two points on the straight top run, over the edge protectors: the strap lies flat on them there
        path = front + [(-(EDGE - 3.0), zt), (EDGE - 3.0, zt), (EDGE + PAD + 0.15, zt), (fy(301.9), ring_top_z + 4.2)]
        ribbon(s, path, 4.0, 0.3, OCHRE)
        # ratchet on the front run, at hand height
        a, b = np.array(front[2]), np.array(front[3])
        c = a + (b - a) * (0.42 if top > 120 else 0.55)
        t = (b - a) / np.linalg.norm(b - a)
        slab_along(s, c, t, 5.0, 2.8, 0.15, 1.1, FRAME)
        slab_along(s, c + t * 1.0, t, 0.9, 3.1, 0.15, 2.9, FRAME)
        n = np.array([-t[1], t[0]])
        axle = c + t * 1.0 + n * 2.0
        s.cyl((0, axle[0], axle[1]), "x", -3.4, 3.4, 0.9, METAL, n=10)
        slab_along(s, c - t * 3.2 + n * 2.1, t + n * 0.35, 4.6, 2.2, -0.25, 0.25, METAL)
        return s
    return make


def protector():
    """Edge protector under the strap. Local: x along the crate edge, y away from the stack, z up; origin on the edge."""
    s = Shape().box((-3.0, -6.0, 0), (3.0, PAD, PAD), SEAL)
    s.box((-3.0, 0, -6.0), (3.0, PAD, PAD), SEAL)
    return s


def pallet_lock(reach):
    """Side lock on a guide rail, bearing on the pallet runner `reach` cm from the rail centre line (local -x)."""
    def make():
        s = Shape().box((-2.2, -3.0, 0), (-1.15, 3.0, 0.9), STEEL)
        s.box((1.15, -3.0, 0), (2.2, 3.0, 0.9), STEEL)
        s.slab((-2.2, -3.0, 0.75), (2.2, 3.0, 3.0), "z", 1, 0.3, STEEL)
        s.slab((-2.2, -2.4, 0.95), (-reach, 2.4, 7.9), "x", -1, 0.0, STEEL)
        s.box((-reach, -2.4, 3.2), (-reach + 0.5, 2.4, 7.9), SEAL)
        s.cyl((0, 0, 0), "z", 3.0, 5.6, 0.55, METAL, n=8)
        s.box((-0.5, -2.6, 5.6), (0.5, 2.6, 6.5), OCHRE)
        return s
    return make


def guide_rails():
    out = {}
    for obj in bpy.data.objects:
        if obj.get("ship_name") in ("GuideRail", "GuideRail2") and not obj.get("client_keep_out"):
            p = np.array([list(obj.matrix_world @ __import__("mathutils").Vector(c)) for c in obj.bound_box]) * [1, -1, 1]
            lo, hi = p.min(0), p.max(0)
            out[obj.name] = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, hi[2])
    return out


def crate_cells(n):
    return [(j, 26.25 if j // 4 == 0 else -26.25, -28.75 if j % 2 == 0 else 28.75, (j // 2) % 2) for j in range(n)]


def build():
    rails = guide_rails()
    eye_z = d.EYE_Z + 1.2 + 2.3
    define("edge protector under the strap", protector)
    for index, label, xc, sign in d.SLOTS:
        side = "port" if sign < 0 else "starboard"
        yc = sign * 222.0
        n = DRAWN.get(index, 0)
        ring_top_z = kit.STATE["measured"]["deck and slots"]["wallSideRailTopZ"][side] + 6.6 + 2.2
        # ---- stand-ins of the runtime pallet and crates
        pallet, crates = [], {}
        if n:
            pallet.append(stand_in(f"slot {index} pallet deck", (xc - 54, yc - 59, SLOT_Z + 12.75), (xc + 54, yc + 59, SLOT_Z + 17.25), FRAME))
            for k, (a, b) in enumerate(((44, 54), (-5, 5), (-54, -44))):
                pallet.append(stand_in(f"slot {index} pallet runner {k}", (xc + a, yc - 58, SLOT_Z), (xc + b, yc + 58, SLOT_Z + 13), FRAME))
            for j, dx, dy, level in crate_cells(n):
                x, y, z = xc + dx, yc + dy, CRATE_Z[level]
                crates[j] = stand_in(f"slot {index} crate {j}", (x - 25, y - 27, z), (x + 25, y + 27, z + 50), PANEL)
                for bx in (-16.0, 16.0):
                    stand_in(f"slot {index} crate {j} band {bx:+.0f} top", (x + bx - 1.75, y - 28.1, z + 50.2), (x + bx + 1.75, y + 28.1, z + 51.4), OCHRE)
                    for by in (-1, 1):
                        stand_in(f"slot {index} crate {j} band {bx:+.0f} side {by:+d}", (x + bx - 1.75, y + by * 27.9 - 0.6, z),
                                 (x + bx + 1.75, y + by * 27.9 + 0.6, z + 50), OCHRE)
        # ---- pallet side locks: with any cargo in the slot
        for gx_nominal in (xc + 60.0, xc - 60.0):
            name, (gx, gy, gz) = min(((k, v) for k, v in rails.items() if abs(v[1] - yc) < 5), key=lambda kv: abs(kv[1][0] - gx_nominal))
            toward = -1.0 if gx > xc else 1.0
            reach = round(abs(gx - (xc - toward * 54.0)), 3)
            key = f"pallet side lock, reach {reach:.2f}"
            define(key, pallet_lock(reach))
            rot = np.eye(3) if toward < 0 else TURN
            for dy in (-30.0, 30.0):
                at = (round(gx, 3), yc + dy, round(gz, 3))
                title = f"slot {index} pallet side lock, X {gx:.0f}, Y {yc + dy:.0f}"
                cond = f"slot {index} holds any cargo (pallet present)"
                MOUNTS.append(dict(slot=index, part=key, condition=cond, origin=list(at), axisX=rot[:, 0].tolist(), axisY=rot[:, 1].tolist(),
                                   axisZ=rot[:, 2].tolist(), drawn=bool(n), bearsOn="guide rail (fixed) and pallet runner (runtime)"))
                if n:
                    runner = pallet[1] if gx > xc else pallet[3]
                    place(key, ZONE, title, at, [name, runner], "saddle over the guide rail wear strip, clamped by its T-screw; rubber face bears on the pallet runner",
                          "locks the pallet sideways between the two guide rails; goes in after the pallet and leaves with it", rot=rot, moves_with=cond)
        # ---- lashings: one per crate row, by the row's height
        rot = np.eye(3) if sign > 0 else TURN
        for row, dx in (("fore", d.LASH_DX), ("aft", -d.LASH_DX)):
            x = xc + dx
            first = 0 if row == "fore" else 4
            in_row = max(0, min(4, n - first))
            front, rear = d.RINGS[(index, dx)]
            for height, count in (("low", 2), ("high", 4)):
                key = f"ratchet lashing over a crate row, {height}"
                define(key, lashing(TOPS[height], eye_z, ring_top_z))
                cond = (f"slot {index}, {row} row holds exactly 2 small crates (one level)" if height == "low" else
                        f"slot {index}, {row} row holds 4 small crates or 1 large crate (two levels)")
                drawn = in_row == count
                at = (x, yc, 0.0)
                MOUNTS.append(dict(slot=index, part=key, condition=cond, origin=list(at), axisX=rot[:, 0].tolist(), axisY=rot[:, 1].tolist(),
                                   axisZ=rot[:, 2].tolist(), drawn=drawn, hooksInto=[front, rear]))
                top = TOPS[height]
                edges = []
                for outward, tag in ((-1, "aisle"), (1, "wall")):
                    r = rot if outward > 0 else rot @ TURN
                    at_e = (x, yc + sign * outward * EDGE, top)
                    MOUNTS.append(dict(slot=index, part="edge protector under the strap", condition=cond, origin=list(at_e), axisX=r[:, 0].tolist(),
                                       axisY=r[:, 1].tolist(), axisZ=r[:, 2].tolist(), drawn=drawn))
                    if drawn:
                        level = 1 if height == "high" else 0
                        col_y = yc + sign * outward * 28.75
                        j = next(j for j, cx, cy, lv in crate_cells(n) if abs(xc + cx - (xc + math.copysign(26.25, dx))) < 0.1 and abs(yc + cy - col_y) < 0.1 and lv == level)
                        edges.append(place("edge protector under the strap", ZONE, f"slot {index} {row} row edge protector, {tag} side", at_e, [crates[j]],
                                           "held under the strap on the crate's top edge", "keeps the strap off the crate edge; travels with the lashing",
                                           rot=r, moves_with=cond))
                if drawn:
                    place(key, ZONE, f"slot {index} {row} row ratchet lashing", at, edges + [front, rear],
                          "flat hooks in the plinth eye and in the wall-side rail ring; tensioned by its ratchet over two edge protectors",
                          "ties the crate row down to the slot's two fixed anchors; put on after loading and taken off with the crates",
                          rot=rot, moves_with=cond)
    kit.measured(ZONE, dict(
        drawnLoad={str(k): v for k, v in DRAWN.items()}, strapAtCrateLocalX=[19.75, 23.75], crateBandsAtCrateLocalX=[14.25, 17.75], crateLabelHalfWidthX=13.0,
        rule="per occupied slot: four pallet side locks. Per crate row: 'high' lashing when the row is full to two levels (4 small or 1 large), "
             "'low' lashing when it holds exactly 2 small crates, none when it holds 1 or 3 (a strap would hang over a missing crate); "
             "the crates keep their own bands in every case.",
        fixedToTheSlot="plinth tie-down eyes, wall-side rail rings, guide rail end stops, entry wear plates (zone 'deck and slots')",
        upperSlots="slots 2 and 4 belong to the upgrade racks (hold level 1 and 2); no securing is drawn for them"))
    return MOUNTS
