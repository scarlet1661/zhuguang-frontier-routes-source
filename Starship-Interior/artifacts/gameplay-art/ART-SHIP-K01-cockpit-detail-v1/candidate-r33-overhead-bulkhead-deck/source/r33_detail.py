"""K01 cockpit R33 (ZG-K01-R33-OVERHEAD-BULKHEAD-DECK): four large plain surfaces get their construction.

The 45 parts of R32 are rebuilt first by the unmodified r32_detail.py (same names, same geometry);
this file then adds the "R33 |" parts in their own collection. Everything is action=add on R29b:
no retained object is edited and no finish or material is created.

  overhead     capping strips over the measured headliner panel joints (frame 587, frame 669 and the
               centreline), an aisle grab rail on the centre strip, a return-air grille and a service cover
  rear frame   screws of the door seal retainer on both jambs, top and toe quarter-turn fasteners of
               both bulkhead liners, an emergency door release pull beside the starboard jamb (no lettering)
  starboard    a vertical panel joint at x=505, a wiring raceway cover under the window return in two
  wall         lengths, a hinged service door in the middle bay
  deck         a bolted entry tread with grit bars inside the door, fastener rows along the deck panels
  crash axe    a ground bit with bevels and a curved edge that sleeves the straight-edged head

Every part uses finishes that retained parts of its own module already carry (checked at build time
against the native-r32 source map), so no module gains a material section.
Dropped after measuring (see README): door race end caps, seat rail end caps.
"""
import json
import math
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r32_detail as d  # unmodified copy of the R32 generator

Frame, Part, rrect = d.Frame, d.Part, d.rrect
X, Y, Z = d.X, d.Y, d.Z
SHELL = d.SHELL
CREW = "K01 | cockpit soft trim and crew equipment"
GROUP = "R33 | Overhead joints, door surround, starboard lining, entry tread and axe bit"
SOURCE_MAP = d.LAB / "Automation/Evidence/K01HelmIntegration/native-r32/source-map.json"

GRP, RAIL, SEAL, SERVICE, STEEL, CHAMPAGNE = d.GRP, d.RAIL, d.SEAL, d.SERVICE, d.STEEL, d.CHAMPAGNE
ALLOY, DARK, AMBER, TREAD = d.ALLOY, d.DARK, d.AMBER, d.TREAD
GRIT = "Pedal well | bonded charcoal phenolic grit"

ROOFS = {("port", 1): "Hull lining | Cockpit_n00141_roof_1", ("port", 2): "Hull lining | Cockpit_n00141_roof_2",
         ("port", 3): "Hull lining | Cockpit_n00141_roof_3", ("starboard", 1): "Hull lining | Cockpit_n00143_roof_1",
         ("starboard", 2): "Hull lining | Cockpit_n00143_roof_2", ("starboard", 3): "Hull lining | Cockpit_n00143_roof_3"}
BACKING = "Hull lining | CockpitRoofBacking"
LINER = "Starboard | inner liner and returns to the retained outer facing"
AXE = "R29 | starboard crash axe | insulated handle and forged head"
RACE = "R24 | pressure door continuous fixed slide race"
ROOF_Z = None
WALL_Y = None
MEASURED = d.MEASURED


# ---------------------------------------------------------------- overhead

def roof_hit(probe, x, y):
    name, p, _ = probe.ray((x, y, 225.0), Z, 40)
    return name, (p.z if p else None)


def roof_flat(probe, x, y):
    name, z = roof_hit(probe, x, y)
    return name if name in ROOFS.values() and abs(z - ROOF_Z) < 0.01 else None


def joint(probe, along, fixed, lo, hi):
    """Open gap between two headliner panels: scan across it, return (first, last) position on the backing."""
    inside, t = [], lo
    while t <= hi + 1e-6:
        name, _ = roof_hit(probe, *((t, fixed) if along == "x" else (fixed, t)))
        if name == BACKING:
            inside.append(t)
        t += 0.05
    if not inside or inside[-1] - inside[0] > 1.6:
        raise ValueError(("Headliner joint not found", along, fixed, lo, hi))
    return round(inside[0], 2), round(inside[-1], 2)


def roof_strip(name, along, fixed, t0, t1, panels, hw):
    """Pressed capping strip, 3.6 mm proud of the cloth, with countersunk screws on the joint line."""
    part = Part(name, SHELL, panels)
    top = 0.36
    section = ((-hw, -0.05), (-hw, 0.12), (-hw + 0.3, top), (hw - 0.3, top), (hw, 0.12), (hw, -0.05))

    def point(t, a, h):
        return Vector((t, fixed + a, ROOF_Z - h)) if along == "x" else Vector((fixed + a, t, ROOF_Z - h))

    k = (hw - 0.3) / hw
    part.loft([[point(t, a * s, min(h, cap)) for a, h in section]
               for t, s, cap in ((t0, k, 0.12), (t0 + 0.3, 1, 1), (t1 - 0.3, 1, 1), (t1, k, 0.12))], GRP)
    frame = Frame(Vector((0, 0, ROOF_Z)), X.copy(), Y.copy(), -Z)
    count = max(2, round((t1 - t0) / 17.0) + 1)
    for i in range(count):
        t = t0 + 1.8 + (t1 - t0 - 3.6) * i / (count - 1)
        d.flush_screw(part, frame, *((t, fixed) if along == "x" else (fixed, t)), top, 0.32, 8)
    return part


def overhead_joints(group, probe):
    hw = 1.6
    j1 = joint(probe, "x", 30.0, 583.0, 592.0)
    j2 = joint(probe, "x", 30.0, 664.0, 675.0)
    jc = joint(probe, "y", 628.0, -4.0, 4.0)
    x1, x2, yc = sum(j1) / 2, sum(j2) / 2, sum(jc) / 2
    MEASURED["headliner joints"] = dict(frame587GapX=list(j1), frame669GapX=list(j2), centreGapY=list(jc),
                                        roofZ=round(ROOF_Z, 4), stripHalfWidthCm=hw)
    tag = "R33 | overhead joints | "
    parts, record = [], {}
    # Centre strip: from the frame-587 joint to the end of the flat headliner at the canopy return.
    end, x = None, x1
    panels = set()
    while x <= 760:
        found = [roof_flat(probe, x, yc + a) for a in (-hw, -hw + 0.25, hw - 0.25, hw)]
        if all(found):
            end = x
            panels |= set(found)
        elif not (x < x1 + 1.2 or abs(x - x2) < 1.2):
            break
        x += 0.25
    centre = (round(x1 - hw, 2), round(end - 0.6, 2))
    for side in ("port", "starboard"):                 # its aft end laps the bevel of the first panels too
        name, _ = roof_hit(probe, centre[0] + 0.3, yc + (1.4 if side == "port" else -1.4))
        if name != ROOFS[(side, 1)]:
            raise ValueError(("Centre strip does not start on the first headliner panel", side, name))
        panels.add(name)
    record["centre"] = list(centre)
    parts.append(roof_strip(tag + "centreline capping strip", "x", yc, centre[0], centre[1], sorted(panels), hw))
    for label, x0 in (("frame 587", x1), ("frame 669", x2)):
        for side, s in (("port", 1), ("starboard", -1)):
            runs, start, t, names = [], None, hw, set()
            while t <= 166:
                found = [roof_flat(probe, x0 + a, yc + s * t) for a in (-hw, -hw + 0.25, hw - 0.25, hw)]
                # 0.8 cm of bare cloth beside the strip as well: the liner pads carry a hidden flange
                # above the cloth plane just outside their visible edge
                beside = [roof_flat(probe, x0 + a, yc + s * t) for a in (-hw - 0.8, hw + 0.8)]
                if all(found) and all(beside):
                    if start is None:
                        start, names = t, set()
                    names |= set(found)
                    last = t
                elif start is not None:
                    runs.append((start, last, sorted(names)))
                    start = None
                t += 0.25
            if start is not None:
                runs.append((start, last, sorted(names)))
            pieces = [(a - (0.2 if a == hw else -0.5), b - 0.5, n) for a, b, n in runs if b - a >= 20.0]   # shorter stubs between a pad and a lamp are left out
            record[f"{label} {side}"] = [[round(a, 2), round(b, 2)] for a, b, _ in pieces]
            for i, (a, b, names) in enumerate(pieces, 1):
                lo, hi = sorted((yc + s * a, yc + s * b))
                parts.append(roof_strip(f"{tag}{label} {side} capping strip {i}", "y", x0, lo, hi, names, hw))
    MEASURED["headliner strip lengths"] = record

    # Aisle grab rail: three standoffs through the centre strip, bar 4.4 cm below the cloth.
    rail = Part(tag + "aisle grab rail on three standoffs", SHELL)
    a0, a1 = x1 + 10.0, x2 - 9.0
    drop = 4.4
    d.tube(rail, [Vector((a0 + (a1 - a0) * i / 4, yc, ROOF_Z - drop)) for i in range(5)], 1.0, 12, STEEL, Y)
    for x in (a0, a1):
        s = -1 if x == a0 else 1
        d.turned(rail, Vector((x, yc, ROOF_Z - drop)), X * s, Y, Z, ((0, 1.0), (0.25, 1.12), (0.55, 1.12), (0.8, 0.8)),
                 12, RAIL)
    for x in (a0 + 3.5, (a0 + a1) / 2, a1 - 3.5):
        d.turned(rail, Vector((x, yc, ROOF_Z)), -Z, X, Y,
                 ((0.3, 1.5), (0.62, 1.5), (0.95, 0.72), (drop - 1.6, 0.72), (drop - 0.9, 1.05), (drop, 1.05)), 14, RAIL)
    MEASURED["aisle grab rail"] = dict(fromX=round(a0, 2), toX=round(a1, 2), barCentreZ=round(ROOF_Z - drop, 2),
                                       barDiameterCm=2.0, underBarZ=round(ROOF_Z - drop - 1.0, 2))
    return [p.build(group) for p in parts + [rail]]


def roof_patch(probe, cx, cy, hx, hy, label):
    names = set()
    for i in range(-4, 5):
        for j in range(-4, 5):
            names.add(roof_flat(probe, cx + hx * i / 4, cy + hy * j / 4))
    if len(names) != 1 or None in names:
        raise ValueError(("Headliner patch is not one clear panel", label, sorted(map(str, names))))
    panel = next(iter(names))
    MEASURED[label] = dict(surface=panel, centre=[cx, cy], halfSizeCm=[hx, hy])
    return Frame(Vector((cx, cy, ROOF_Z)), X.copy(), Y.copy(), -Z), panel


def ring(part, frame, outer, inner, c0, c1, finish):
    part.loft([[frame.P(o[0], o[1], c0), frame.P(o[0], o[1], c1), frame.P(i[0], i[1], c1), frame.P(i[0], i[1], c0)]
               for o, i in zip(outer, inner)], finish, closed=True)


def return_grille(group, probe):
    frame, panel = roof_patch(probe, 628.0, 27.0, 19.4, 13.4, "overhead return grille")
    part = Part("R33 | overhead return grille | frame, louvre blades and screws", SHELL, (panel,))
    depth = 1.8
    ring(part, frame, rrect(19.0, 13.0, 2.0), rrect(17.6, 11.6, 1.2), -0.05, depth, GRP)
    part.loft([[frame.P(a, b, c) for a, b in rrect(17.7, 11.7, 1.2)] for c in (0.04, 0.1)], SEAL)
    tilt = math.radians(35)
    ca, sa = math.cos(tilt), math.sin(tilt)
    for i in range(10):
        a = -15.3 + 3.4 * i
        quad = [(a + ca * l - sa * t, 0.95 + sa * l + ca * t) for l, t in ((-1.1, -0.07), (1.1, -0.07), (1.1, 0.07),
                                                                         (-1.1, 0.07))]
        part.loft([[frame.P(p, b, c) for p, c in quad] for b in (-11.7, 11.7)], GRP)   # light blades on a dark throat
    for a, b in ((-18.3, -7.0), (-18.3, 7.0), (18.3, -7.0), (18.3, 7.0), (-9.0, -12.3), (9.0, -12.3), (-9.0, 12.3),
                 (9.0, 12.3)):
        d.flush_screw(part, frame, a, b, depth, 0.28, 8)
    return [part.build(group)]


def access_cover(group, probe):
    frame, panel = roof_patch(probe, 628.0, -27.0, 19.4, 13.4, "overhead service cover")
    part = Part("R33 | overhead service cover | surround, lid and quarter-turns", SHELL, (panel,))
    part.loft([[frame.P(a, b, c) for a, b in rrect(19.0 - k, 13.0 - k, 2.0)]
               for c, k in ((-0.05, 0), (0.16, 0), (0.22, 0.08))], GRP)
    part.loft([[frame.P(a, b, c) for a, b in rrect(18.0, 12.0, 1.6)] for c in (0.16, 0.25)], SEAL)
    part.loft([[frame.P(a, b, c) for a, b in rrect(17.6 - k, 11.6 - k, 1.4)]
               for c, k in ((0.2, 0), (0.3, 0), (0.34, 0.07))], SERVICE)
    part.loft([[frame.P(a, b, c) for a, b in rrect(9.0 - k, 3.2 - k, 1.6)]
               for c, k in ((0.32, 0), (0.4, 0.12), (0.43, 0.3))], SERVICE)     # pressed stiffening swage
    for a, b in ((-15.2, -9.4), (0.0, -9.4), (15.2, -9.4), (-15.2, 9.4), (0.0, 9.4), (15.2, 9.4)):
        d.quarter_turn(part, frame, a, b, 0.34, 0.72)
    return [part.build(group)]


def trim_buttons(group, probe):
    """Push-in retainers of the forward headliner panels (the only panels with no pad, cover or hatch)."""
    spots = [(x, y) for x in (688.0, 728.0) for y in (-44.0, -22.0, 22.0, 44.0)]
    panels = set()
    for x, y in spots:
        found = {roof_flat(probe, x + a, y + b) for a, b in ((0, 0), (1.3, 0), (-1.3, 0), (0, 1.3), (0, -1.3))}
        if len(found) != 1 or None in found:
            raise ValueError(("No clear headliner for a trim button", x, y))
        panels |= found
    part = Part("R33 | overhead trim buttons | forward headliner panel retainers", SHELL, sorted(panels))
    for x, y in spots:
        d.turned(part, Vector((x, y, ROOF_Z)), -Z, X, Y,
                 ((-0.05, 1.15), (0.1, 1.15), (0.24, 0.95), (0.3, 0.5), (0.3, 0.3), (0.2, 0.26)), 14,
                 [GRP, GRP, GRP, GRP, SEAL])
    MEASURED["headliner trim buttons"] = dict(surfaces=sorted(panels), spotsXY=[list(s) for s in spots])
    return [part.build(group)]


# ---------------------------------------------------------------- rear frame and door surround

def wall_face(probe, y, z, points, name, label, tolerance=0.02):
    """Aft bulkhead surface at the given offsets; returns the lowest and proudest x."""
    xs = []
    for dy, dz in points:
        hit, p, _ = probe.ray((480.0, y + dy, z + dz), -X, 60)
        if hit != name:
            raise ValueError(("Unexpected surface", label, y + dy, z + dz, hit))
        xs.append(p.x)
    if tolerance is not None and max(xs) - min(xs) > tolerance:
        raise ValueError(("Surface is not flat here", label, y, z, round(max(xs) - min(xs), 3)))
    return min(xs), max(xs)


def jamb_screws(group, probe, side):
    s = 1 if side == "port" else -1
    jamb = f"R24 | {side} door jamb with captured seal and rolled end"
    part = Part(f"R33 | door jamb | {side} seal retainer screws", SHELL, (jamb,))
    y, stations = s * 96.1, []
    for i in range(13):
        z = 20.0 + 15.0 * i
        lo, hi = wall_face(probe, y, z, ((0, 0), (-0.25, 0), (0.25, 0), (0, -0.3), (0, 0.3)), jamb,
                           f"{side} seal retainer", 0.12)
        d.pan_screw(part, Frame(Vector((lo, y, z)), Y.copy(), Z.copy(), X.copy()), 0, 0, 0.0, 0.34, 8)
        stations.append(round(lo, 3))
    MEASURED[f"{side} seal retainer"] = dict(surface=jamb, retainerCentreY=y, screwZ=[20.0, 200.0], pitchCm=15.0,
                                             faceX=[min(stations), max(stations)])
    return [part.build(group)]


def liner_fasteners(group, probe, side):
    s = 1 if side == "port" else -1
    liner = f"R24 | {side} bulkhead liner with service aperture and toe draw"
    part = Part(f"R33 | bulkhead liner | {side} top and toe quarter-turn fasteners", SHELL, (liner,))
    around = ((0, 0), (-0.8, 0), (0.8, 0), (0, -0.8), (0, 0.8))
    # no toe fastener under the extinguisher bracket (y 140-160): nothing new within reach of the bottle
    spots = ((112.0, 210.0), (141.0, 210.0), (170.0, 210.0), (112.0, 20.0), (182.0, 20.0))
    for y, z in spots:
        lo, _ = wall_face(probe, s * y, z, around, liner, f"{side} liner fastener")
        d.quarter_turn(part, Frame(Vector((lo, s * y, z)), Y.copy(), Z.copy(), X.copy()), 0, 0, 0.0, 0.78, 16)
    MEASURED[f"{side} liner fasteners"] = dict(surface=liner, spotsYZ=[[s * y, z] for y, z in spots])
    return [part.build(group)]


def emergency_release(group, probe):
    liner = "R24 | starboard bulkhead liner with service aperture and toe draw"
    y, z = -104.75, 131.0
    grid = [(a, b) for a in (-2.3, 0.0, 2.3) for b in (-13.0, -9.75, -6.5, -3.25, 0.0, 3.25, 6.5, 9.75, 13.0)]
    lo, _ = wall_face(probe, y, z, grid, liner, "emergency release", 0.06)   # the liner is 0.3 mm crowned here
    frame = Frame(Vector((lo, y, z)), Y.copy(), Z.copy(), X.copy())
    part = Part("R33 | door emergency release | backplate, pull handle and screws", CREW, (liner,))
    part.loft([[frame.P(a, b, c) for a, b in rrect(2.3 - k, 13.0 - k, 0.8)]
               for c, k in ((-0.05, 0), (0.14, 0), (0.2, 0.07))], ALLOY)
    part.loft([[frame.P(a, b, c) for a, b in rrect(1.45, 9.6, 0.6)] for c in (0.18, 0.215)], DARK)
    reach = 3.5
    path = [(-8.0, 0.15), (-8.0, 2.2), (-7.7, 2.9), (-7.0, 3.35), (-6.0, reach), (6.0, reach), (7.0, 3.35), (7.7, 2.9),
            (8.0, 2.2), (8.0, 0.15)]
    d.tube(part, [frame.P(0, b, c) for b, c in path], 0.5, 10, STEEL, frame.u)
    d.turned(part, frame.P(0, -5.6, reach), frame.v, frame.u, frame.w,
             ((0, 0.55), (0.15, 0.74), (11.05, 0.74), (11.2, 0.55)), 12, AMBER)
    for b in (-8.0, 8.0):
        d.turned(part, frame.P(0, b, 0), frame.w, frame.u, frame.v, ((0.15, 1.0), (0.45, 1.0), (0.6, 0.72)), 12, STEEL)
    for b in (-11.4, 11.4):
        d.pan_screw(part, frame, 0, b, 0.2, 0.36, 8)
    MEASURED["emergency release"] = dict(surface=liner, centre=[round(lo, 3), y, z], plateCm=[4.6, 26.0],
                                         handleProudCm=round(reach + 0.74, 2), jambFaceX=458.0, lettering="none")
    return [part.build(group)]


def race_visibility(probe):
    """The door's slide race from the cabin: which lengths of it any standing or seated eye can see."""
    race = bpy.data.objects[RACE]
    pts = [race.matrix_world @ Vector(c) for c in race.bound_box]
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    seen = []
    for eye in ((644, 0, 174), (520, 0, 172), (470, 0, 150), (725, 0, 187), (560, 60, 170), (560, -60, 170)):
        for i in range(-186, 187, 2):
            for z in (lo[2] + 0.2, (lo[2] + hi[2]) / 2, hi[2] - 0.2):
                target = Vector((hi[0], float(i), z))
                name, _, _ = probe.ray(eye, target - Vector(eye), 900)
                if name == RACE:
                    seen.append(abs(i))
    MEASURED["door slide race"] = dict(
        object=RACE, boundsCm=[[round(v, 1) for v in lo], [round(v, 1) for v in hi]],
        visibleMaxAbsY=max(seen) if seen else None, endsAtAbsY=round(hi[1], 1),
        note="rays from six cabin eye points to the race every 2 cm; its two ends lie in the door pockets "
             "behind the bulkhead, so an end cap or stop there would never be seen")


# ---------------------------------------------------------------- starboard wall

def wall_flat(probe, x, z):
    name, p, _ = probe.ray((x, -200.0, z), -Y, 40)
    return name == LINER and abs(p.y - WALL_Y) < 0.01


def wall_clear(probe, x0, x1, z0, z1, label):
    nx, nz = max(2, int((x1 - x0) / 1.5) + 1), max(2, int((z1 - z0) / 1.5) + 1)
    for i in range(nx + 1):
        for j in range(nz + 1):
            x, z = x0 + (x1 - x0) * i / nx, z0 + (z1 - z0) * j / nz
            if not wall_flat(probe, x, z):
                raise ValueError(("Starboard liner is not clear and flat", label, round(x, 1), round(z, 1)))


def raceway(group, probe, tag, x0, x1):
    zc = 180.0
    wall_clear(probe, x0 - 0.3, x1 + 0.3, zc - 2.6, zc + 2.6, f"raceway {tag}")
    part = Part(f"R33 | starboard wall raceway | {tag} snap cover, end caps and screws", SHELL, (LINER,))
    frame = Frame(Vector((0.0, WALL_Y, zc)), X.copy(), Z.copy(), Y.copy())
    section = ((-2.2, -0.05), (-2.2, 0.75), (-1.8, 1.1), (1.8, 1.1), (2.2, 0.75), (2.2, -0.05))
    d.prism(part, frame, x0 + 0.5, x1 - 0.5, section, SERVICE)
    cap = [(b * 1.1, c if c < 0 else c + 0.16) for b, c in section]
    for a in (x0, x1 - 1.0):
        d.prism(part, frame, a, a + 1.0, cap, RAIL)
    count = max(2, round((x1 - x0) / 22.0) + 1)
    for i in range(count):
        d.pan_screw(part, frame, x0 + 4.0 + (x1 - x0 - 8.0) * i / (count - 1), 0, 1.1, 0.34, 6)
    return part.build(group)


def wall_joint(group, probe):
    x0, z0, z1 = 505.0, 129.4, 177.2
    wall_clear(probe, x0 - 1.8, x0 + 1.8, z0, z1, "joint 505")
    part = Part("R33 | starboard wall joint 505 | capping strip and screws", SHELL, (LINER,))
    frame = Frame(Vector((x0, WALL_Y, 0.0)), X.copy(), Z.copy(), Y.copy())
    section = ((-1.5, -0.05), (-1.5, 0.2), (-1.1, 0.3), (-0.55, 0.3), (-0.4, 0.42), (0.4, 0.42), (0.55, 0.3), (1.1, 0.3),
               (1.5, 0.2), (1.5, -0.05))
    part.loft([[frame.P(a, b, c) for a, c in section] for b in (z0, z1)], GRP)
    for z in (133.0, 153.0, 173.0):
        d.pan_screw(part, frame, 0, z, 0.42, 0.3, 6)
    return part.build(group)


def service_door(group, probe):
    cx, cz = 608.0, 154.0
    wall_clear(probe, cx - 12.9, cx + 12.9, cz - 16.9, cz + 16.9, "service door")
    part = Part("R33 | starboard wall service door | surround, lid, hinge and quarter-turns", SHELL, (LINER,))
    frame = Frame(Vector((cx, WALL_Y, cz)), X.copy(), Z.copy(), Y.copy())
    part.loft([[frame.P(a, b, c) for a, b in rrect(12.5 - k, 16.5 - k, 2.0)]
               for c, k in ((-0.05, 0), (0.14, 0), (0.2, 0.07))], GRP)
    part.loft([[frame.P(a, b, c) for a, b in rrect(11.55, 15.55, 1.6)] for c in (0.14, 0.23)], SEAL)
    part.loft([[frame.P(a, b, c) for a, b in rrect(11.2 - k, 15.2 - k, 1.4)]
               for c, k in ((0.18, 0), (0.3, 0), (0.34, 0.07))], SERVICE)
    for b in (-11.0, -1.6, 7.8):
        d.turned(part, frame.P(-11.85, b, 0.36), frame.v, frame.u, frame.w, ((0, 0.3), (0.1, 0.34), (3.1, 0.34), (3.2, 0.3)),
                 10, RAIL)
    for b in (-12.2, 0.0, 12.2):
        d.quarter_turn(part, frame, 8.9, b, 0.34, 0.72)
    MEASURED["starboard service door"] = dict(surface=LINER, centre=[cx, round(WALL_Y, 3), cz], sizeCm=[25.0, 33.0],
                                              hingeAft=True)
    return part.build(group)


def starboard_wall(group, probe):
    rows = [raceway(group, probe, "aft", 464.0, 583.6), raceway(group, probe, "middle", 590.4, 632.6)]
    rows.append(wall_joint(group, probe))
    rows.append(service_door(group, probe))
    MEASURED["starboard wall"] = dict(surface=LINER, wallY=round(WALL_Y, 4), racewayZ=[177.8, 182.2],
                                      racewayLengthsX=[[464.0, 583.6], [590.4, 632.6]], joint505Z=[129.4, 177.2])
    return rows


# ---------------------------------------------------------------- deck

def entry_tread(group, probe):
    frame, panel = d.deck_patch(probe, 485.0, 0.0, 24.4, 44.4, "entry tread")
    part = Part("R33 | deck entry tread | bolted alloy plate with bonded grit bars", SHELL, (panel,))
    part.loft([[frame.P(a, b, c) for a, b in rrect(24.0 - k, 44.0 - k, 2.2)]
               for c, k in ((-0.05, 0), (0.12, 0), (0.18, 0.07))], TREAD)
    for a in (-17.5, -10.5, -3.5, 3.5, 10.5, 17.5):
        part.loft([[frame.P(p, q, c) for p, q in rrect(2.7 - k, 40.4 - k, 0.9, 3, a, 0.0)]
                   for c, k in ((0.16, 0), (0.34, 0), (0.38, 0.06))], GRIT)
    for b in (-42.4, 42.4):
        for a in (-21.0, -14.0, -7.0, 0.0, 7.0, 14.0, 21.0):
            d.flush_screw(part, frame, a, b, 0.18, 0.3)
    for a in (-22.4, 22.4):
        for b in (-28.0, -14.0, 0.0, 14.0, 28.0):
            d.flush_screw(part, frame, a, b, 0.18, 0.3)
    return [part.build(group)]


def deck_fasteners(group, probe):
    along = [468.0 + 22.0 * i for i in range(8)]
    rows = (("port inner row", [(x, 116.0) for x in along]), ("port outer row", [(x, 131.0) for x in along]),
            ("starboard inner row", [(x, -116.0) for x in along]), ("starboard outer row", [(x, -131.0) for x in along]),
            ("aft row", [(457.3, y) for y in (-104.0, -80.0, -58.0, 58.0, 80.0, 104.0)]),
            ("forward row", [(626.0, y) for y in (-91.0, -65.0, -39.0, -13.0, 13.0, 39.0, 65.0, 91.0)]))
    built, record = [], {}
    frame = Frame(Vector((0, 0, d.DECK_TOP)), X.copy(), Y.copy(), Z.copy())
    for label, points in rows:
        placed, panels = [], set()
        for x, y in points:
            found = [d.deck_names(probe, x + a, y + b) for a, b in ((0, 0), (1.05, 0), (-1.05, 0), (0, 1.05), (0, -1.05))]
            if len({n for n, _ in found}) == 1 and found[0][0] in d.DECKS \
                    and all(abs(z - d.DECK_TOP) < 0.005 for _, z in found):
                placed.append((x, y))
                panels.add(found[0][0])
        record[label] = dict(placed=len(placed), skippedOverOtherParts=len(points) - len(placed))
        if not placed:
            continue
        part = Part(f"R33 | deck fasteners | {label} dished washers and screws", SHELL, sorted(panels))
        for x, y in placed:
            d.turned(part, Vector((x, y, d.DECK_TOP)), Z, X, Y, ((-0.05, 0.95), (0.07, 0.95), (0.11, 0.78), (0.05, 0.5)),
                     10, TREAD)
            d.flush_screw(part, frame, x, y, 0.05, 0.4, 8)
        built.append(part.build(group))
    MEASURED["deck fastener rows"] = record
    return built


def seat_rail_survey():
    rails, stops = [], []
    for obj in bpy.data.objects:
        low = obj.name.lower()
        if obj.type != "MESH" or "seat rail" not in low:
            continue
        pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        row = dict(object=obj.name, boundsCm=[[round(min(p[i] for p in pts), 1) for i in range(3)],
                                              [round(max(p[i] for p in pts), 1) for i in range(3)]])
        (stops if "stop" in low or "cap" in low else rails).append(row)
    MEASURED["seat rails"] = dict(rails=rails, existingEndFittings=stops,
                                  note="the rails stand 36-41.5 cm above the deck on the seat base, not on the deck")


# ---------------------------------------------------------------- crash axe

def axe_bit(group):
    axe = bpy.data.objects[AXE]
    slot = [m.name for m in axe.data.materials].index(ALLOY)
    head = [axe.matrix_world @ axe.data.vertices[v].co for p in axe.data.polygons if p.material_index == slot
            for v in p.vertices]
    low = min(p.z for p in head)
    edge = [p for p in head if p.z < low + 0.75]
    yc = (min(p.y for p in head) + max(p.y for p in head)) / 2
    half = (max(p.y for p in head) - min(p.y for p in head)) / 2
    heel, toe = min(p.x for p in edge), max(p.x for p in edge)
    if abs(low - 75.3) > 0.05 or abs(heel - 570.0) > 0.05 or abs(toe - 576.8) > 0.05 or abs(half - 1.455) > 0.3:
        raise ValueError(("Axe head differs from the surveyed one", low, heel, toe, half))
    mid = 573.4
    belly, rise, span = low - 0.8, 0.87, 3.85

    def arc(x):
        return belly + rise * ((x - mid) / span) ** 2

    n = 10
    levels = []                                   # (heel x, toe x, half thickness, height above the edge or None)
    # The sleeve follows the surveyed head outline 1 mm proud and closes onto it with a chamfer at the top.
    for hx, tx, h, z in ((heel + 0.75, toe - 1.13, 1.08, low + 5.4), (heel + 0.63, toe - 0.95, 1.2, low + 5.1),
                         (heel + 0.38, toe - 0.5, 1.2, low + 3.2),
                         (heel - 0.15, toe + 0.15, 0.62, None), (heel - 0.3, toe + 0.3, 0.03, None)):
        front, back = [], []
        for j in range(n + 1):
            x = hx + (tx - hx) * j / n
            zz = z if z is not None else arc(x) + (1.9 if h > 0.1 else 0.0)
            front.append(Vector((x, yc + h, zz)))
            back.append(Vector((x, yc - h, zz)))
        levels.append(front + back[::-1])
    part = Part("R33 | crash axe | ground bit with bevels and curved edge", CREW, (AXE,))
    part.loft(levels, [ALLOY, ALLOY, ALLOY, STEEL])
    MEASURED["crash axe bit"] = dict(sleeves=AXE, oldEdgeZ=round(low, 2), oldEdgeX=[round(heel, 2), round(toe, 2)],
                                     newEdgeBellyZ=round(belly, 2), newEdgeEndsZ=[round(arc(heel - 0.3), 2),
                                                                                  round(arc(toe + 0.3), 2)],
                                     bevelHeightCm=1.9, cheekHalfThicknessCm=1.2, sleeveTopZ=round(low + 5.4, 2),
                                     note="the R29 head is untouched; the bit is a closed shell around its lower 5 cm")
    return [part.build(group)]


# ---------------------------------------------------------------- build

def module_finishes():
    """Finishes carried by the retained (pre-R32) parts of each installed module, from the native-r32 map."""
    retained = {}
    for row in json.loads(SOURCE_MAP.read_text(encoding="utf8"))["objects"]:
        if not row["object"].startswith("R32 |"):
            retained.setdefault(row["module"], set()).update(r[0] for r in row["primitiveRanges"])
    return retained


def build():
    global ROOF_Z, WALL_Y
    rows32 = d.build()
    if len(rows32) != 45:
        raise ValueError(("R32 generator no longer yields 45 parts", len(rows32)))
    if any(c.name.startswith("R33 |") for c in bpy.data.collections):
        raise ValueError("R33 parts already present")
    bpy.context.view_layer.update()
    probe = d.Probe()                                  # these rays see R29b and the rebuilt R32 parts
    ROOF_Z = roof_hit(probe, 628.0, 27.0)[1]
    WALL_Y = probe.ray((520.0, -200.0, 178.0), -Y, 40)[1].y
    group = bpy.data.collections.new(GROUP)
    bpy.context.scene.collection.children.link(group)
    rows = overhead_joints(group, probe) + return_grille(group, probe) + access_cover(group, probe)
    rows += trim_buttons(group, probe)
    for side in ("port", "starboard"):
        rows += jamb_screws(group, probe, side) + liner_fasteners(group, probe, side)
    rows += emergency_release(group, probe)
    race_visibility(probe)
    rows += starboard_wall(group, probe)
    rows += entry_tread(group, probe) + deck_fasteners(group, probe)
    seat_rail_survey()
    rows += axe_bit(group)
    retained = module_finishes()
    for row in rows:
        used = {m.name for m in bpy.data.objects[row["object"]].data.materials}
        extra = used - retained.get(row["module"], set())
        if extra:
            raise ValueError(("Finish not carried by retained parts of the module", row["object"], sorted(extra)))
    bpy.context.view_layer.update()
    return rows32, rows


if __name__ == "__main__":
    print(build())
