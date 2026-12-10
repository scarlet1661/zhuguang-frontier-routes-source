"""Maintenance bay M01: add-only fittings on the Kestrel aft bay base (main developer's own modelling).

blender --background --factory-startup K01-AFT-BASE.blend --python m01_detail.py -- <out.blend> <changes.json>

All coordinates below are ship centimetres (+X nose, +Y starboard, Z up); the scene is Blender (x, -Y, z).
Every part is new ("M01 | ..."), no base object is edited. Each part names what carries it (support).
Mirrored pairs are written once with side s = -1 (port) / +1 (starboard).
"""
import hashlib
import json
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

OUT, CHANGES = (Path(p).resolve() for p in sys.argv[sys.argv.index("--") + 1:][:2])
BASE_SHA = hashlib.file_digest(open(bpy.data.filepath, "rb"), "sha256").hexdigest()
base_objects = {o.name: (len(o.data.vertices), len(o.data.polygons)) for o in bpy.data.objects if o.type == "MESH"}

AFT, FWD, CEIL, FLOOR = -970.0, -739.0, 243.5, 1.6     # inner faces of the bay
LIGHT, STEEL, DARK, PIPE, TRIM, FRAME = "mat_0004", "mat_0003", "mat_0027", "mat_0012", "mat_0238", "mat_0233"
RIB, DUCT = "mat_0028", "mat_0232"   # one step off the bulkhead paint: structure stays behind the equipment (review M01-1)
coll = bpy.data.collections.new("M01 | new parts")
bpy.context.scene.collection.children.link(coll)
parts, meshes = [], {}


def flip(p):
    return Vector((p[0], -p[1], p[2]))


def emit(name, zone, finish, mesh, support, lo, hi, instance=None):
    mesh.materials.clear()
    mesh.materials.append(bpy.data.materials[finish])
    obj = bpy.data.objects.new("M01 | " + name, mesh)
    coll.objects.link(obj)
    parts.append(dict(object=obj.name, action="add", zone=zone, finish=finish, triangles=sum(len(p.vertices) - 2 for p in mesh.polygons),
                      boundsMin=[round(v, 3) for v in lo], boundsMax=[round(v, 3) for v in hi], support=support,
                      **({"instanceOf": instance} if instance else {})))
    return obj


def box(name, zone, finish, lo, hi, support, bevel=0.25):
    lo, hi = [min(a, b) for a, b in zip(lo, hi)], [max(a, b) for a, b in zip(lo, hi)]
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    size = [h - l for l, h in zip(lo, hi)]
    centre = [(l + h) / 2 for l, h in zip(lo, hi)]
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    b = min(bevel, min(size) * 0.3)
    if b > 0.04:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=b, segments=1, affect="EDGES")
    bmesh.ops.translate(bm, vec=flip(centre), verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("M01 " + name)
    bm.to_mesh(mesh)
    bm.free()
    return emit(name, zone, finish, mesh, support, lo, hi)


def rod(name, zone, finish, a, b, radius, support, sides=16, instance=None):
    """Cylinder between ship points a and b."""
    a, b = Vector(a), Vector(b)
    key = instance and (instance, round(radius, 3), round((b - a).length, 3), finish)
    lo = [min(p, q) - radius * (0 if abs(p - q) > 1e-6 else 1) for p, q in zip(a, b)]
    hi = [max(p, q) + radius * (0 if abs(p - q) > 1e-6 else 1) for p, q in zip(a, b)]
    fa, fb = flip(a), flip(b)
    if key and key in meshes:
        mesh = meshes[key]
    else:
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=sides, radius1=radius, radius2=radius, depth=(b - a).length)
        for f in bm.faces:
            f.smooth = len(f.verts) == 4
        mesh = bpy.data.meshes.new("M01 " + (instance or name))
        bm.to_mesh(mesh)
        bm.free()
        if key:
            meshes[key] = mesh
    obj = emit(name, zone, finish, mesh, support, lo, hi, instance if key else None)
    axis = (fb - fa).normalized()
    obj.matrix_world = Matrix.Translation((fa + fb) / 2) @ Vector((0, 0, 1)).rotation_difference(axis).to_matrix().to_4x4()
    return obj


def bolts(prefix, zone, points, axis, support, radius=0.9, depth=0.5):
    """Hex-ish fastener heads standing proud of a face along axis (unit ship vector)."""
    for i, p in enumerate(points):
        q = [c + depth * d for c, d in zip(p, axis)]
        rod(f"{prefix} fastener {i + 1:02d}", zone, TRIM, p, q, radius, support, sides=6, instance="fastener head")


for s, side in ((-1, "port"), (1, "starboard")):
    Y = lambda v, s=s: s * v
    # ---- aft bulkhead, between the distribution cabinet (|Y| 82.5) and the equipment cabinet (|Y| 210)
    z = "aft bulkhead " + side
    wall = "aft bulkhead part_01151"
    for y in (96.0, 185.0):
        box(f"{z} | frame rib Y{y:g}", z, RIB, (AFT, Y(y - 2.5), FLOOR), (AFT + 4, Y(y + 2.5), 233.0), wall)
        bolts(f"{z} | rib Y{y:g}", z, [(AFT + 4, Y(y), h) for h in (14, 44, 74, 104, 134, 164, 194, 224)], (1, 0, 0),
              "frame rib")
    box(f"{z} | kick rail", z, STEEL, (AFT, Y(99.0), 8.0), (AFT + 2.5, Y(182.0), 20.0), wall)
    box(f"{z} | upper rail", z, RIB, (AFT, Y(99.0), 191.0), (AFT + 3, Y(182.0), 198.0), wall)
    box(f"{z} | lower rail", z, RIB, (AFT, Y(99.0), 30.0), (AFT + 3, Y(182.0), 37.0), wall)
    box(f"{z} | corner panel", z, RIB, (AFT, Y(188.0), 40.0), (AFT + 1.2, Y(208.0), 188.0), wall, bevel=0.15)
    bolts(f"{z} | corner panel", z, [(AFT + 1.2, Y(y), h) for y in (191.0, 205.0) for h in (46, 114, 182)], (1, 0, 0),
          "corner panel", radius=0.6, depth=0.3)
    box(f"{z} | junction box", z, STEEL, (AFT, Y(189.0), 204.0), (AFT + 7, Y(207.0), 226.0), wall, bevel=0.5)
    box(f"{z} | junction box cover", z, LIGHT, (AFT + 7, Y(190.5), 205.5), (AFT + 7.6, Y(205.5), 224.5), "junction box", bevel=0.2)
    bolts(f"{z} | junction cover", z, [(AFT + 7.6, Y(y), h) for y in (192.0, 204.0) for h in (207.0, 223.0)], (1, 0, 0),
          "junction box cover", radius=0.5, depth=0.3)
    rod(f"{z} | conduit to distribution cabinet", z, FRAME, (AFT + 5.5, Y(189.0), 215.0), (AFT + 5.5, Y(84.9), 215.0), 1.5,
        "junction box and three saddles")
    rod(f"{z} | conduit gland", z, TRIM, (AFT + 5.5, Y(84.9), 215.0), (AFT + 5.5, Y(82.5), 215.0), 2.3,
        "distribution cabinet part_00253 side")
    for i, y in enumerate((112.0, 140.0, 168.0)):
        box(f"{z} | conduit saddle base {i + 1}", z, TRIM, (AFT, Y(y - 1.4), 212.4), (AFT + 3.9, Y(y + 1.4), 217.6), wall, bevel=0.1)
        rod(f"{z} | conduit saddle strap {i + 1}", z, TRIM, (AFT + 5.5, Y(y - 1.1), 215.0), (AFT + 5.5, Y(y + 1.1), 215.0), 1.9,
            "saddle base", instance="conduit saddle strap")
    rod(f"{z} | drop conduit", z, FRAME, (AFT + 2.2, Y(200.0), 204.0), (AFT + 2.2, Y(200.0), 30.0), 1.2, "junction box and outlet box")
    box(f"{z} | outlet box", z, STEEL, (AFT, Y(194.0), 18.0), (AFT + 6, Y(206.0), 30.0), wall, bevel=0.4)
    box(f"{z} | outlet box cover", z, LIGHT, (AFT + 6, Y(195.0), 19.0), (AFT + 6.5, Y(205.0), 29.0), "outlet box", bevel=0.15)
    box(f"{z} | blank data plate", z, TRIM, (AFT + 4, Y(92.5), 150.0), (AFT + 4.3, Y(99.5), 160.0), "frame rib Y96", bevel=0.05)
    # ---- forward bulkhead, between the door post (|Y| 101) and the equipment cabinet return
    z = "forward bulkhead " + side
    wall = "forward bulkhead part_010%s" % ("59" if s < 0 else "64")
    for y in (128.0, 178.0):
        box(f"{z} | frame rib Y{y:g}", z, RIB, (FWD - 4, Y(y - 2.5), FLOOR), (FWD, Y(y + 2.5), 240.0), wall)
        bolts(f"{z} | rib Y{y:g}", z, [(FWD - 4, Y(y), h) for h in (14, 44, 74, 104, 134, 164, 194, 224)], (-1, 0, 0), "frame rib")
    box(f"{z} | kick rail", z, STEEL, (FWD - 2.5, Y(104.0), 8.0), (FWD, Y(125.0), 20.0), wall)
    box(f"{z} | chair rail", z, RIB, (FWD - 3, Y(131.0), 112.0), (FWD, Y(175.0), 119.0), wall)
    box(f"{z} | upper rail", z, RIB, (FWD - 3, Y(131.0), 196.0), (FWD, Y(175.0), 203.0), wall)
    if s < 0:
        # stowage locker between the ribs
        box(f"{z} | wall locker body", z, STEEL, (FWD - 13, Y(136.0), 128.0), (FWD, Y(170.0), 186.0), wall, bevel=0.6)
        box(f"{z} | wall locker door", z, LIGHT, (FWD - 14.2, Y(137.5), 129.5), (FWD - 13, Y(168.5), 184.5), "locker body via two hinges", bevel=0.3)
        for i, h in enumerate((138.0, 172.0)):
            rod(f"{z} | locker hinge {i + 1}", z, TRIM, (FWD - 14.0, Y(169.3), h), (FWD - 14.0, Y(169.3), h + 6), 0.7, "locker body",
                instance="locker hinge")
        box(f"{z} | locker latch", z, TRIM, (FWD - 15.4, Y(139.0), 153.0), (FWD - 14.2, Y(142.5), 161.0), "locker door", bevel=0.3)
        # low return-air grille
        box(f"{z} | grille frame", z, STEEL, (FWD - 2.2, Y(136.0), 34.0), (FWD, Y(170.0), 66.0), wall, bevel=0.3)
        for i in range(7):
            h = 38.0 + i * 3.8
            box(f"{z} | grille louvre {i + 1}", z, DARK, (FWD - 3.2, Y(138.0), h), (FWD - 2.2, Y(168.0), h + 1.6), "grille frame", bevel=0.1)
    else:
        box(f"{z} | bottle bracket plate", z, STEEL, (FWD - 1.2, Y(143.0), 126.0), (FWD, Y(163.0), 182.0), wall, bevel=0.2)
        rod(f"{z} | extinguisher bottle", z, "mat_0012", (FWD - 8.2, Y(153.0), 132.0), (FWD - 8.2, Y(153.0), 170.0), 6.5, "bracket cup and strap", sides=24)
        rod(f"{z} | extinguisher neck", z, TRIM, (FWD - 8.2, Y(153.0), 170.0), (FWD - 8.2, Y(153.0), 176.0), 2.4, "bottle")
        box(f"{z} | extinguisher lever", z, DARK, (FWD - 12.5, Y(151.6), 176.0), (FWD - 5.0, Y(154.4), 178.2), "bottle neck", bevel=0.3)
        box(f"{z} | bottle cup", z, TRIM, (FWD - 15.2, Y(146.0), 129.0), (FWD - 1.2, Y(160.0), 132.0), "bracket plate", bevel=0.3)
        rod(f"{z} | bottle strap", z, TRIM, (FWD - 8.2, Y(153.0), 153.0), (FWD - 8.2, Y(153.0), 156.0), 6.9, "bracket plate", sides=24)
        box(f"{z} | strap anchor", z, TRIM, (FWD - 3.0, Y(150.5), 152.5), (FWD - 1.2, Y(155.5), 156.5), "bracket plate", bevel=0.1)
        box(f"{z} | low access cover", z, RIB, (FWD - 0.8, Y(136.0), 34.0), (FWD, Y(170.0), 62.0), wall, bevel=0.15)
        bolts(f"{z} | access cover", z, [(FWD - 0.8, Y(y), h) for y in (139.0, 153.0, 167.0) for h in (37.0, 59.0)], (-1, 0, 0),
              "low access cover", radius=0.6, depth=0.3)
    # grab rail by the door
    rod(f"{z} | grab rail", z, TRIM, (FWD - 7.5, Y(112.0), 88.0), (FWD - 7.5, Y(112.0), 138.0), 1.5, "two standoffs")
    for i, h in enumerate((92.0, 134.0)):
        rod(f"{z} | grab rail standoff {i + 1}", z, TRIM, (FWD, Y(112.0), h), (FWD - 7.5, Y(112.0), h), 1.1, wall,
            instance="grab rail standoff")
        rod(f"{z} | grab rail foot {i + 1}", z, TRIM, (FWD, Y(112.0), h), (FWD - 0.6, Y(112.0), h), 2.6, wall,
            instance="grab rail foot")
    # high conduit from the door header to a junction box at the cabinet return
    box(f"{z} | junction box", z, STEEL, (FWD - 7, Y(186.0), 212.0), (FWD, Y(206.0), 232.0), wall, bevel=0.5)
    box(f"{z} | junction box cover", z, LIGHT, (FWD - 7.6, Y(187.5), 213.5), (FWD - 7, Y(204.5), 230.5), "junction box", bevel=0.2)
    rod(f"{z} | header conduit", z, FRAME, (FWD - 5.6, Y(186.0), 222.0), (FWD - 5.6, Y(103.5), 222.0), 1.5, "junction box and two saddles")
    for i, y in enumerate((116.0, 152.0)):
        box(f"{z} | conduit saddle base {i + 1}", z, TRIM, (FWD - 4.0, Y(y - 1.4), 219.4), (FWD, Y(y + 1.4), 224.6), wall, bevel=0.1)
        rod(f"{z} | conduit saddle strap {i + 1}", z, TRIM, (FWD - 5.6, Y(y - 1.1), 222.0), (FWD - 5.6, Y(y + 1.1), 222.0), 1.9,
            "saddle base", instance="conduit saddle strap")
    rod(f"{z} | header conduit elbow cap", z, TRIM, (FWD - 5.6, Y(103.5), 222.0), (FWD - 5.6, Y(101.2), 222.0), 2.2, "door post part_0106x")
    # ---- cabinet return (the dark pocket between cabinet end X -775 and the forward bulkhead)
    z = "cabinet return " + side
    for i, y in enumerate((236.0, 262.0)):
        rod(f"{z} | riser {i + 1}", z, PIPE, (-757.0, Y(y), FLOOR), (-757.0, Y(y), CEIL), 3.0, "deck flange, ceiling collar, three clamps", sides=20)
        rod(f"{z} | riser {i + 1} deck flange", z, TRIM, (-757.0, Y(y), FLOOR), (-757.0, Y(y), FLOOR + 1.4), 5.2, "deck", sides=20,
            instance="riser flange")
        rod(f"{z} | riser {i + 1} ceiling collar", z, TRIM, (-757.0, Y(y), CEIL - 1.4), (-757.0, Y(y), CEIL), 5.2, "ceiling", sides=20,
            instance="riser flange")
        for j, h in enumerate((45.0, 125.0, 195.0)):
            box(f"{z} | riser {i + 1} clamp arm {j + 1}", z, TRIM, (-753.9, Y(y - 1.2), h - 2.0), (FWD, Y(y + 1.2), h + 2.0),
                "forward bulkhead", bevel=0.1)
            rod(f"{z} | riser {i + 1} clamp band {j + 1}", z, TRIM, (-757.0, Y(y), h - 1.6), (-757.0, Y(y), h + 1.6), 3.5,
                "clamp arm", sides=20, instance="riser clamp band")
    box(f"{z} | valve body", z, STEEL, (-761.5, Y(231.5), 96.0), (-752.5, Y(240.5), 108.0), "riser 1", bevel=0.6)
    rod(f"{z} | valve stem", z, TRIM, (-757.0, Y(231.5), 102.0), (-757.0, Y(224.0), 102.0), 0.9, "valve body")
    rod(f"{z} | valve handwheel rim", z, PIPE, (-757.0, Y(224.0), 102.0), (-757.0, Y(222.8), 102.0), 5.5, "valve stem", sides=20)
    rod(f"{z} | valve handwheel hub", z, TRIM, (-757.0, Y(222.8), 102.0), (-757.0, Y(221.8), 102.0), 1.6, "handwheel")
    # risers are the downcomers of the existing header pipe (centre X -775, Z 225): a branch with two collars each
    for i, y in enumerate((236.0, 262.0)):
        rod(f"{z} | header branch {i + 1}", z, PIPE, (-771.6, Y(y), 225.0), (-759.9, Y(y), 225.0), 2.6, "header part_016xx and riser", sides=18)
        rod(f"{z} | header branch {i + 1} saddle", z, TRIM, (-771.6, Y(y), 225.0), (-770.2, Y(y), 225.0), 3.6, "header", sides=18,
            instance="branch collar")
        rod(f"{z} | header branch {i + 1} riser boss", z, TRIM, (-761.3, Y(y), 225.0), (-759.9, Y(y), 225.0), 3.6, "riser", sides=18,
            instance="branch collar")
    # ---- the four existing header pipes (X -775 and -948): their inboard legs stopped in mid-air at Z 204.4 and their
    # outboard ends were open at |Y| 293. Legs now run to a deck flange; outboard ends reach a flange on the side lining.
    z = "header pipes " + side
    for i, x in enumerate((-775.0, -948.0)):
        rod(f"{z} | drop leg {i + 1}", z, PIPE, (x, Y(192.4), 204.2), (x, Y(192.4), FLOOR + 1.4), 3.35, "deck flange and two clamps", sides=20)
        rod(f"{z} | drop leg {i + 1} coupling", z, TRIM, (x, Y(192.4), 200.6), (x, Y(192.4), 204.2), 4.1, "header leg", sides=20,
            instance="leg coupling")
        rod(f"{z} | drop leg {i + 1} deck flange", z, TRIM, (x, Y(192.4), FLOOR), (x, Y(192.4), FLOOR + 1.4), 5.6, "deck", sides=20,
            instance="leg flange")
        for j, h in enumerate((58.0, 150.0)):
            box(f"{z} | drop leg {i + 1} clamp arm {j + 1}", z, TRIM, (x - 1.2, Y(196.1), h - 2.0), (x + 1.2, Y(210.0), h + 2.0),
                "cabinet front part_002xx", bevel=0.1)
            rod(f"{z} | drop leg {i + 1} clamp band {j + 1}", z, TRIM, (x, Y(192.4), h - 1.6), (x, Y(192.4), h + 1.6), 3.9,
                "clamp arm", sides=20, instance="leg clamp band")
        if i == 0:   # forward header: on to a flange on the side lining (face |Y| 309)
            rod(f"{z} | outboard end {i + 1}", z, PIPE, (x, Y(293.0), 225.0), (x, Y(306.4), 225.0), 3.35, "header and wall flange", sides=20)
            rod(f"{z} | outboard flange {i + 1}", z, TRIM, (x, Y(306.4), 225.0), (x, Y(307.8), 225.0), 5.6, "side lining part_000xx", sides=20,
                instance="leg flange")
        else:        # aft header: the engine cowl shell crosses the space outboard of it, so it ends in a blind flange
            rod(f"{z} | blind flange {i + 1}", z, TRIM, (x, Y(293.0), 225.0), (x, Y(294.4), 225.0), 5.2, "header end", sides=20)
    for i, x in enumerate((-928.0, -802.0)):
        e = x + (2.2 if i == 0 else -2.2)
        rod(f"{z} | raceway feed {i + 1}", z, FRAME, (e, Y(213.5), 231.0), (e, Y(213.5), CEIL), 1.5, "raceway and ceiling collar")
        rod(f"{z} | raceway feed collar {i + 1}", z, TRIM, (e, Y(213.5), CEIL - 1.0), (e, Y(213.5), CEIL), 2.4, "ceiling",
            instance="feed collar")
    for i, x in enumerate((-905.0, -878.0, -826.0)):
        rod(f"{z} | cable drop {i + 1}", z, FRAME, (x, Y(213.5), 218.0), (x, Y(213.5), 205.0), 0.8, "raceway gland and cabinet top")
        rod(f"{z} | cable gland {i + 1}", z, TRIM, (x, Y(213.5), 216.6), (x, Y(213.5), 218.0), 1.5, "raceway", instance="cable gland")
        rod(f"{z} | cabinet entry {i + 1}", z, TRIM, (x, Y(213.5), 205.0), (x, Y(213.5), 206.2), 1.5, "cabinet top", instance="cable gland")
    # ---- tool board on the aft bulkhead: spare pegs and a parts tray
    z = "tool board " + side
    for i, y in enumerate((117.0, 135.0, 153.0)):
        rod(f"{z} | spare peg {i + 1}", z, TRIM, (-955.5, Y(y), 168.0), (-951.0, Y(y), 168.0), 0.6, "tool board part_0026x", sides=8,
            instance="tool peg")
        rod(f"{z} | spare peg tip {i + 1}", z, TRIM, (-951.0, Y(y), 168.0), (-950.4, Y(y), 168.0), 1.0, "peg", sides=8,
            instance="tool peg tip")
    box(f"{z} | parts tray back", z, STEEL, (-955.5, Y(114.0), 54.0), (-954.7, Y(156.0), 68.0), "tool board", bevel=0.1)
    box(f"{z} | parts tray floor", z, STEEL, (-954.7, Y(114.0), 54.0), (-947.5, Y(156.0), 54.8), "tray back", bevel=0.1)
    box(f"{z} | parts tray lip", z, STEEL, (-948.3, Y(114.0), 54.8), (-947.5, Y(156.0), 60.0), "tray floor", bevel=0.1)
    for i, y in enumerate((114.0, 155.2)):
        box(f"{z} | parts tray end {i + 1}", z, STEEL, (-954.7, Y(y), 54.8), (-948.3, Y(y + 0.8), 60.0), "tray floor", bevel=0.1)
    # ---- ceiling between the pipe run and the soffit
    z = "ceiling " + side
    for i, x in enumerate((-945.0, -900.0, -800.0, -758.0)):
        box(f"{z} | frame {i + 1}", z, "mat_0232", (x - 2.0, Y(130.0), 240.3), (x + 2.0, Y(209.0), CEIL), "ceiling part_02256", bevel=0.3)
    box(f"{z} | access panel", z, "mat_0232", (-882.0, Y(140.0), 242.7), (-818.0, Y(200.0), CEIL), "ceiling part_02256", bevel=0.15)
    bolts(f"{z} | access panel", z, [(x, Y(y), 242.7) for x in (-878.0, -850.0, -822.0) for y in (144.0, 196.0)], (0, 0, -1),
          "access panel", radius=0.6, depth=0.3)
    # ---- deck in front of each cabinet
    z = "deck " + side
    box(f"{z} | tread plate", z, STEEL, (-940.0, Y(150.0), FLOOR), (-790.0, Y(203.0), FLOOR + 0.4), "deck part_0075x", bevel=0.1)
    for i in range(9):
        y = 154.0 + i * 5.6
        box(f"{z} | tread bar {i + 1}", z, TRIM, (-936.0, Y(y), FLOOR + 0.4), (-794.0, Y(y + 1.2), FLOOR + 0.8), "tread plate", bevel=0.1)
    bolts(f"{z} | tread plate", z, [(x, Y(y), FLOOR + 0.4) for x in (-938.0, -865.0, -792.0) for y in (151.5, 201.6)], (0, 0, 1),
          "tread plate", radius=0.6, depth=0.3)
    for i, (x0, x1) in enumerate(((-953.0, -897.5), (-822.5, -777.0)) if s < 0 else ((-953.0, -777.0),)):  # port: clear of the pump base
        box(f"{z} | cabinet plinth {i + 1}", z, DARK, (x0, Y(205.4), FLOOR), (x1, Y(210.0), 15.0), "deck", bevel=0.3)

bpy.context.view_layer.update()
unchanged = all(base_objects[n] == (len(bpy.data.objects[n].data.vertices), len(bpy.data.objects[n].data.polygons)) for n in base_objects)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT), compress=True)
unique = len({o.data.name for o in coll.objects})
CHANGES.write_text(json.dumps(dict(
    ticket="MAIN-K01-AFT-M01", author="main developer (Claude Desktop Code)", base="K01-AFT-BASE.blend", baseSHA256=BASE_SHA,
    model=OUT.name, modelSHA256=hashlib.file_digest(open(OUT, "rb"), "sha256").hexdigest(),
    frame="ship cm, +X nose, +Y starboard, Z up", baseObjects=len(base_objects), baseObjectsUnchanged=unchanged,
    parts=len(parts), uniqueMeshes=unique, triangleDelta=sum(p["triangles"] for p in parts),
    finishes=sorted({p["finish"] for p in parts}), newFinishes=0, changes=parts), ensure_ascii=False, indent=1) + "\n", encoding="utf8")
print("M01", len(parts), "parts", unique, "meshes", sum(p["triangles"] for p in parts), "tris", "base unchanged", unchanged)
