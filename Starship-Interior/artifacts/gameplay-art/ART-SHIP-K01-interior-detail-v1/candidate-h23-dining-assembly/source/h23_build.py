"""Builds K01-HAB-H23-dining.blend and changes-h23.json: the meal left half eaten on the Red Kestrel mess table,
the table edge returns and the stool link seats.

blender --python h23_build.py -- <package dir>

Every dimension is ship cm (+X nose, +Y starboard, Z up), taken from the client readback of part_00180 (table, tray,
stool) and the K baseline rows in context/. Objects follow the baseline scripts' emit(): name "H23 | Dining | <label>",
y stored negated, one material by the bare finish name, closed manifold with positive volume, a row in `changes`.

The old bowl, mug, drink, fork and food are triangles of the client mesh part_00180, which also is the table, the
tray and the stool. Nothing of it is overwritten: `hide` in changes-h23.json lists the triangle ranges to hide.
"""
import hashlib
import json
import math
from pathlib import Path
import random
import sys

sys.dont_write_bytecode = True
import bmesh
import bpy
import numpy as np

TICKET = "ZG-K01-HAB-H23-DINING-ASSEMBLY"
TAG, ZONE = "H23", "Dining"
GLAZE, SATIN, OXIDE, EDGE, TEA, FOOD = "Glaze1035", "Satin1033", "Anodic1036", "mat_0238", "mat_0132", "M_K01_Breakfast"
UV = {GLAZE: "Throw lines", SATIN: "Turned steel", OXIDE: "Surface", FOOD: "UVMap"}
CELLS = ("EggWhite", "Lace", "Yolk", "RiceBed", "RiceGrain", "Stem", "Leaf", "Seared")     # breakfast_a_model.py

LINER = 87.51                                  # top of the tray liner, part_00180 triangles 8746-8885
BOWL = (184.2, 227.9)                          # centre of the old bowl: the place setting is kept
MUG = (201.8, 237.0)                           # centre of the old mug

rows = []
state = dict(support="", purpose="", contact="", tint=None, band=0, centre=(0, 0, 0))
coll = None


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def atlas(cell, u, v):
    i = CELLS.index(cell)
    u, v = min(1, max(0, u)), min(1, max(0, v))
    return ((i % 4 + .04 + .92 * u) / 4., (1 - i // 4 + .04 + .92 * v) / 2.)


def emit(label, mat, bm, smooth=True, cell=None, frame=None):
    """cell(face centre in ship cm) -> atlas cell name, for the food finish; frame = (origin, axis u, axis v, size)."""
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()
    if bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
        bm.normal_update()
    assert bm.calc_volume(signed=True) > 0, label
    assert all(e.is_manifold for e in bm.edges), label
    assert not [f for f in bm.faces if f.calc_area() < 1e-9], label + " has collapsed faces"
    if mat == FOOD:
        layer = bm.loops.layers.uv.new(UV[FOOD])
        (ox, oy), (ux, uy), (vx, vy), size = frame
        for face in bm.faces:
            c = face.calc_center_median()
            name = cell(c) if callable(cell) else cell
            for loop in face.loops:
                dx, dy = loop.vert.co.x - ox, loop.vert.co.y - oy
                loop[layer].uv = atlas(name, .5 + (dx * ux + dy * uy) / size, .5 + (dx * vx + dy * vy) / size)
    for v in bm.verts:
        v.co.y *= -1
    bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
    bm.normal_update()
    assert bm.calc_volume(signed=True) > 0, label
    for face in bm.faces:
        face.smooth = smooth
    if smooth:
        for edge in bm.edges:
            edge.smooth = edge.calc_face_angle(0) < 0.62
    mesh = bpy.data.meshes.new(label)
    mesh.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    if mat in (GLAZE, SATIN, OXIDE):
        layer = mesh.uv_layers.new(name=UV[mat])
        cx, cy, cz = state["centre"]
        for poly in mesh.polygons:
            for i in poly.loop_indices:
                x, y, z = mesh.vertices[mesh.loops[i].vertex_index].co
                if mat == GLAZE:                                   # model_h08_cabinet.py unwrapRound()
                    layer.data[i].uv = ((state["band"] + .5 + ((x - cx) * .76 - (y + cy) * .55) / 23) / 4, (z - cz) / 22 + .03)
                elif mat == SATIN:                                 # model_h07.py emit(), general branch
                    layer.data[i].uv = ((x * .82 + y * .56) / 18, (z if abs(poly.normal.z) < .75 else y * .8 - x * .2) / 18)
                else:                                              # model_hab1036.py emit(), 'Surface', scale 20
                    layer.data[i].uv = ((x if abs(poly.normal.x) < .74 else y) / 20, (z if abs(poly.normal.z) < .74 else y) / 20)
    obj = bpy.data.objects.new(f"{TAG} | {ZONE} | {label}", mesh)
    coll.objects.link(obj)
    obj["h23_ticket"] = TICKET
    pts = [(v.co.x, -v.co.y, v.co.z) for v in mesh.vertices]
    row = dict(object=obj.name, action="add", zone=ZONE, finish=mat, uvLayer=UV.get(mat),
               triangles=sum(len(f.vertices) - 2 for f in mesh.polygons),
               boundsMin=[round(min(c), 4) for c in zip(*pts)], boundsMax=[round(max(c), 4) for c in zip(*pts)],
               support=state["support"], contact=state["contact"], motion=state["motion"], purpose=state["purpose"])
    if state["tint"]:
        row["previewTint"] = state["tint"]
    rows.append(row)


def place(support, contact, purpose, tint=None, motion="none: rests on the tray of part_00180, which the baseline does not move"):
    state.update(support=support, contact=contact, purpose=purpose, tint=tint, motion=motion)


# ---- generic solids ------------------------------------------------------------------------------------------------
def lathe(label, mat, cx, cy, zb, profile, segs):
    """Profile (r, z) from the axis round to the axis again, turned about the vertical through (cx, cy)."""
    bm = bmesh.new()
    rings = []
    for r, z in profile:
        if r < 1e-9:
            rings.append([bm.verts.new((cx, cy, zb + z))])
        else:
            rings.append([bm.verts.new((cx + r * math.cos(math.tau * j / segs), cy + r * math.sin(math.tau * j / segs), zb + z)) for j in range(segs)])
    for a, b in zip(rings, rings[1:]):
        for j in range(segs):
            if len(a) == 1:
                bm.faces.new([a[0], b[j - 1], b[j]])
            elif len(b) == 1:
                bm.faces.new([a[j - 1], a[j], b[0]])
            else:
                bm.faces.new([a[j - 1], a[j], b[j], b[j - 1]])
    emit(label, mat, bm)


def ring(label, mat, cx, cy, zb, profile, segs):
    bm = bmesh.new()
    rings = [[bm.verts.new((cx + r * math.cos(math.tau * j / segs), cy + r * math.sin(math.tau * j / segs), zb + z)) for j in range(segs)] for r, z in profile]
    for a, b in zip(rings, rings[1:] + rings[:1]):
        for j in range(segs):
            bm.faces.new([a[j - 1], a[j], b[j], b[j - 1]])
    emit(label, mat, bm)


def patch(label, mat, centre, radius, top, bottom, na, nr, **kw):
    """Solid between two height fields over a star-shaped plan: radius(angle), top(x, y), bottom(x, y)."""
    bm = bmesh.new()
    cx, cy = centre
    layers = []
    for field in (top, bottom):
        mid = bm.verts.new((cx, cy, field(cx, cy)))
        grid = []
        for i in range(na):
            a = math.tau * i / na
            R = radius(a)
            grid.append([bm.verts.new((cx + R * j / nr * math.cos(a), cy + R * j / nr * math.sin(a), field(cx + R * j / nr * math.cos(a), cy + R * j / nr * math.sin(a))))
                         for j in range(1, nr + 1)])
        for i in range(na):
            bm.faces.new([mid, grid[i - 1][0], grid[i][0]])
            for j in range(nr - 1):
                bm.faces.new([grid[i - 1][j], grid[i - 1][j + 1], grid[i][j + 1], grid[i][j]])
        layers.append(grid)
    for i in range(na):
        bm.faces.new([layers[0][i - 1][-1], layers[0][i][-1], layers[1][i][-1], layers[1][i - 1][-1]])
    emit(label, mat, bm, **kw)


def sweep(label, mat, stations, **kw):
    """stations: list of closed sections (lists of xyz with equal counts); both ends capped."""
    bm = bmesh.new()
    loops = [[bm.verts.new(p) for p in section] for section in stations]
    bm.faces.new(loops[0])
    bm.faces.new(loops[-1])
    for a, b in zip(loops, loops[1:]):
        for j in range(len(a)):
            bm.faces.new([a[j - 1], a[j], b[j], b[j - 1]])
    emit(label, mat, bm, **kw)


def prism(label, mat, profile, lo, hi, along, **kw):
    def point(a, b, c):
        return {"x": (c, a, b), "y": (a, c, b), "z": (a, b, c)}[along]
    sweep(label, mat, [[point(a, b, c) for a, b in profile] for c in (lo, hi)], **kw)


# ---- bowl and what is left in it -----------------------------------------------------------------------------------
BOWL_OUT = [(0, .45), (3.35, .45), (3.55, .05), (3.75, 0), (4.5, 0), (4.7, .08), (4.78, .62), (6.5, 1.05), (8.6, 2.2), (10.3, 3.7),
            (11.3, 4.85), (11.5, 5.05), (11.42, 5.2)]
BOWL_IN = [(11.2, 5.18), (10.95, 4.98), (9.9, 3.75), (8.2, 2.35), (6.2, 1.5), (4.0, 1.12), (0, 1.05)]
RIM_TOP = (11.42, 5.2)
MOUND, SCOOP, SCOOP_R = (-0.8, 1.0), (4.4, -2.6), 4.6
EGG, YOLK = (-2.6, -2.4), (-3.6, -1.9)
GAP = .03                                      # food above the glaze; egg, greens and meat .06 above the rice


def z_in(r):
    pts = BOWL_IN[::-1]
    for (r0, z0), (r1, z1) in zip(pts, pts[1:]):
        if r <= r1:
            return z0 + (z1 - z0) * (r - r0) / (r1 - r0)
    return 99.0


def mound_radius(a):
    return 7.9 + .3 * math.sin(3 * a + 1) + .15 * math.sin(7 * a)


def rice_height(x, y):
    """Thickness of rice over the glaze at bowl-local (x, y); tapers to nothing just outside the mound."""
    dx, dy = x - MOUND[0], y - MOUND[1]
    q = math.hypot(dx, dy) / mound_radius(math.atan2(dy, dx))
    if q >= 1:
        return .14 * max(0.0, 1 - (q - 1) / .08)
    bite = max(0.0, 1 - (math.hypot(x - SCOOP[0], y - SCOOP[1]) / SCOOP_R) ** 2) ** .6
    lumps = .05 * (math.sin(1.9 * x + .6) * math.cos(2.3 * y - 1.1) + .6 * math.sin(3.1 * x - 2.2 * y)) * (1 - q * q)
    return .14 + (5.4 * (1 - q ** 2.6) ** 1.3 + lumps) * (1 - .95 * bite)


def support(x, y):
    """Top of whatever is in the bowl at bowl-local (x, y), above the bowl base."""
    return z_in(math.hypot(x, y)) + GAP + rice_height(x, y)


def egg_radius(a):
    R = 4.1 + .45 * math.sin(2 * a + .7) + .25 * math.sin(5 * a + 2)
    # the bite went through egg and rice together: clip the plan by the scoop circle
    ux, uy = math.cos(a), math.sin(a)
    fx, fy = EGG[0] - SCOOP[0], EGG[1] - SCOOP[1]
    b, c = fx * ux + fy * uy, fx * fx + fy * fy - (SCOOP_R + .15) ** 2
    disc = b * b - c
    if disc > 0 and -b - math.sqrt(disc) > 0:
        return min(R, -b - math.sqrt(disc)), True
    return R, False


def egg_thickness(x, y):
    dx, dy = x - EGG[0], y - EGG[1]
    rho = math.hypot(dx, dy)
    R, cut = egg_radius(math.atan2(dy, dx))
    if rho > R + 1e-6:
        return None
    edge = .2 if cut else .07
    swell = .22 * math.exp(-((x - YOLK[0]) ** 2 + (y - YOLK[1]) ** 2) / 3.2)
    return edge + (.4 - edge) * (1 - (rho / R) ** 2) + swell


def egg_under(x, y):
    """Underside of the egg: 0.06 above the rice, the crisp uncut edge curling up off it."""
    dx, dy = x - EGG[0], y - EGG[1]
    a = math.atan2(dy, dx)
    R, cut = egg_radius(a)
    curl = 0 if cut else .2 * (math.hypot(dx, dy) / R) ** 8 * (.5 + .5 * math.sin(9 * a + 1))
    return support(x, y) + .06 + curl


def egg_top(x, y):
    return egg_under(x, y) + egg_thickness(x, y)


def bowl():
    cx, cy = BOWL
    b = lambda f: (lambda x, y: LINER + f(x - cx, y - cy))
    state.update(band=2, centre=(cx, cy, LINER))
    place("tray liner of part_00180, top Z 87.51", "foot ring r 3.75-4.5 stands on the liner, gap 0; base recessed 0.45 inside the ring",
          "bowl with a real wall (0.38-0.45) and a turned foot ring, same centre and 23 cm rim as the bowl it replaces")
    lathe("bowl, thrown wall and foot ring", GLAZE, cx, cy, LINER, BOWL_OUT + BOWL_IN, 96)
    food = dict(frame=((cx, cy), (1, 0), (0, 1), 21.0))
    place("bowl inner glaze", f"underside follows the glaze {GAP} above it", "rice bed with the near right side eaten down to the glaze", "rice")
    patch("steamed rice, half eaten", FOOD, (cx + MOUND[0], cy + MOUND[1]), mound_radius,
          b(support), b(lambda x, y: z_in(math.hypot(x, y)) + GAP), 96, 26, cell="RiceBed", **food)
    place("rice bed", "underside 0.06 above the rice; plan clipped by the bite", "fried egg, the bite taken through egg and rice together", "egg white")
    eg = (cx + EGG[0], cy + EGG[1])
    patch("fried egg white, bitten", FOOD, eg, lambda a: egg_radius(a)[0], b(egg_top), b(egg_under), 96, 14,
          cell=lambda c: "EggWhite" if math.hypot(c.x - eg[0], c.y - eg[1]) < 2.4 else "Lace", frame=(eg, (1, 0), (0, 1), 10.4))
    place("fried egg white", "underside 0.02 above the white", "yolk, whole: the bite stopped short of it", "yolk")
    yk = (cx + YOLK[0], cy + YOLK[1])
    patch("yolk", FOOD, yk, lambda a: 1.72 + .06 * math.sin(2 * a), b(lambda x, y: egg_top(x, y) + .07 + .92 * max(0.0, 1 - ((x - YOLK[0]) ** 2 + (y - YOLK[1]) ** 2) / 1.8 ** 2) ** .5),
          b(lambda x, y: egg_top(x, y) + .02), 40, 8, cell="Yolk", frame=(yk, (1, 0), (0, 1), 3.8))
    greens(cx, cy)
    meat(cx, cy)
    grains(cx, cy)


def greens(cx, cy):
    g, n = (.78, .62), (-.62, .78)
    for k in range(3):
        ax, ay = -6.2 + n[0] * k * 1.05, 1.6 + n[1] * k * 1.05
        length = 4.3 - .35 * k
        place("rice bed", "lowest fibre 0.06 above the rice", "blanched stalk laid across the far left of the rice, three left of the helping", "greens")
        stations = []
        for i in range(10):
            t = i / 9
            s = t * length
            px, py = ax + g[0] * s + n[0] * .12 * math.sin(3 * t + k), ay + g[1] * s + n[1] * .12 * math.sin(3 * t + k)
            w, h = (.34 - .1 * t) * (1 if 0 < i < 9 else .55), (.2 - .05 * t) * (1 if 0 < i < 9 else .55)
            base = max(support(px + n[0] * o, py + n[1] * o) for o in (-w, 0, w)) + .06
            stations.append([(cx + px + n[0] * w * math.cos(q), cy + py + n[1] * w * math.cos(q), LINER + base + h * (1 + math.sin(q)))
                             for q in [math.tau * j / 8 for j in range(8)]])
        sweep("greens stalk", FOOD, stations, cell="Stem", frame=((cx + ax + g[0] * length / 2, cy + ay + g[1] * length / 2), n, g, length * 1.05))
        # leaf: a thin blade from the end of the stalk, lying on the rice
        place("rice bed", "underside 0.06 above the rice", "leaf of the same stalk", "greens")
        lx, ly, blade = ax + g[0] * (length + .05), ay + g[1] * (length + .05), 2.5 - .2 * k
        stations = []
        for i in range(9):
            t = i / 8
            half = .08 + .38 * math.sin(math.pi * min(1, t * 1.15)) ** .8 * (1 - .25 * t)
            px, py = lx + g[0] * blade * t, ly + g[1] * blade * t
            section = []
            for side in (0, 1):
                for j in range(5):
                    o = half * (j / 2 - 1) * (1 if side == 0 else -1)
                    qx, qy = px + n[0] * o, py + n[1] * o
                    lift = .06 + .09 * abs(math.sin(2.6 * t * 3 + o * 2 + k)) + (.07 if side == 0 else 0) * (1 - abs(o) / (half + 1e-6) * .6)
                    section.append((cx + qx, cy + qy, LINER + support(qx, qy) + lift))
            stations.append(section)
        sweep("greens leaf", FOOD, stations, cell="Leaf", frame=((cx + lx + g[0] * blade / 2, cy + ly + g[1] * blade / 2), n, g, blade * 1.05))


def meat(cx, cy):
    for (px, py, yaw, sx, label) in [(2.5, 4.7, .5, 1.9, "seared cube"), (4.9, 3.0, -.35, 1.0, "seared cube, cut in half")]:
        sy, sz = 1.6, 1.45
        c, s = math.cos(yaw), math.sin(yaw)
        ux, uy, vx, vy = c, s, -s, c
        # rest plane: least squares through the rice under the footprint, then lifted clear
        samples = [(a * sx / 2, b2 * sy / 2) for a in (-1, 0, 1) for b2 in (-1, 0, 1)]
        pts = np.array([(a, b2, support(px + ux * a + vx * b2, py + uy * a + vy * b2)) for a, b2 in samples])
        A = np.c_[pts[:, 0], pts[:, 1], np.ones(9)]
        ga, gb, g0 = np.linalg.lstsq(A, pts[:, 2], rcond=None)[0]
        g0 += max(pts[:, 2] - A @ np.array([ga, gb, g0])) + .06
        nrm = np.array([-ga, -gb, 1.0]) / math.sqrt(ga * ga + gb * gb + 1)
        place("rice bed", "lowest corner 0.06 above the rice, tilted to the slope it lies on",
              "seared cube" if "cut" not in label else "the half of a cube left after the other half was eaten", "meat")
        bm = bmesh.new()
        r = .22
        verts = {}
        for i, a in enumerate((-1, 1)):
            for j, b2 in enumerate((-1, 1)):
                for k, h in enumerate((0, 1)):
                    for axis in range(3):                              # chamfered corner: three vertices per corner
                        da, db, dh = [(r if axis != 0 else 0), (r if axis != 1 else 0), (r if axis != 2 else 0)]
                        la, lb, lh = a * (sx / 2 - da), b2 * (sy / 2 - db), (dh if k == 0 else sz - dh)
                        base = np.array([cx + px + ux * la + vx * lb, cy + py + uy * la + vy * lb, LINER + ga * la + gb * lb + g0])
                        verts[i, j, k, axis] = bm.verts.new(tuple(base + nrm * lh * np.array([1, 1, 1]) * [0, 0, 1] + np.array([nrm[0], nrm[1], 0]) * lh))
        bmesh.ops.convex_hull(bm, input=list(bm.verts))
        emit(label, FOOD, bm, smooth=False, cell="Seared", frame=((cx + px, cy + py), (ux, uy), (vx, vy), 2.4))


def grain(bm, centre, axis, length=.6, radius=.125):
    ax = np.array(axis) / np.linalg.norm(axis)
    side = np.cross(ax, [0, 0, 1.0])
    side /= np.linalg.norm(side)
    up = np.cross(side, ax)
    loops = []
    for t, f in ((-.5, 0), (-.36, .78), (-.12, 1), (.14, 1), (.36, .8), (.5, 0)):
        p = np.array(centre) + ax * length * t
        loops.append([bm.verts.new(tuple(p))] if f == 0 else
                     [bm.verts.new(tuple(p + radius * f * (side * math.cos(q) + up * math.sin(q)))) for q in [math.tau * j / 6 for j in range(6)]])
    for a, b in zip(loops, loops[1:]):
        for j in range(6):
            if len(a) == 1:
                bm.faces.new([a[0], b[j - 1], b[j]])
            elif len(b) == 1:
                bm.faces.new([a[j - 1], a[j], b[0]])
            else:
                bm.faces.new([a[j - 1], a[j], b[j], b[j - 1]])


def grains(cx, cy):
    rnd = random.Random(23)
    bm = bmesh.new()
    count, placed = 0, []
    blocked = [(2.5, 4.7, 1.7), (4.9, 3.0, 1.5)]
    tries = 0
    while count < 420 and tries < 60000:
        tries += 1
        x, y = rnd.uniform(-9, 9), rnd.uniform(-9, 9)
        dx, dy = x - MOUND[0], y - MOUND[1]
        q = math.hypot(dx, dy) / mound_radius(math.atan2(dy, dx))
        in_bite = math.hypot(x - SCOOP[0], y - SCOOP[1]) < SCOOP_R
        if q > .96 and not (in_bite and math.hypot(x, y) < 8.6 and rnd.random() < .12):
            continue
        if in_bite and q <= .96 and rnd.random() > .3:
            continue
        if egg_thickness(x, y) is not None or math.hypot(x - EGG[0], y - EGG[1]) < egg_radius(math.atan2(y - EGG[1], x - EGG[0]))[0] + .45:
            continue
        if any(math.hypot(x - bx, y - by) < br for bx, by, br in blocked) or (x < 2.4 and y > x * .8 + 5.5 and y < x * .8 + 10.5):
            continue
        yaw = rnd.uniform(0, math.pi)
        ux, uy = math.cos(yaw), math.sin(yaw)
        # the surface under the grain must be close to a plane, or the grain would bridge or dig in
        pts = np.array([(a, b2, support(x + ux * a - uy * b2, y + uy * a + ux * b2)) for a in (-.34, -.17, 0, .17, .34) for b2 in (-.16, 0, .16)])
        A = np.c_[pts[:, 0], pts[:, 1], np.ones(len(pts))]
        ga, gb, g0 = np.linalg.lstsq(A, pts[:, 2], rcond=None)[0]
        resid = pts[:, 2] - A @ np.array([ga, gb, g0])
        if abs(ga) > 1.3 or abs(gb) > 1.3 or resid.max() - resid.min() > .12:
            continue
        nrm = np.array([-ga * ux + gb * uy, -ga * uy - gb * ux, 1.0])
        nrm /= np.linalg.norm(nrm)
        centre = np.array([x, y, g0 + resid.max()]) + nrm * (.125 + .035)
        axis = np.array([ux, uy, ga])
        axis /= np.linalg.norm(axis)
        samples = np.array([centre + axis * t for t in (-.3, -.15, 0, .15, .3)])
        if len(placed) and np.linalg.norm(np.concatenate(placed)[None, :, :] - samples[:, None, :], axis=2).min() < .3:
            continue
        grain(bm, (cx + centre[0], cy + centre[1], LINER + centre[2]), tuple(axis))
        placed.append(samples)
        count += 1
    place("rice bed and the bared glaze", "each grain lies in the local plane of the surface, 0.035 above its highest point under the grain; no two grains touch",
          f"{count} separate grains on the rice and in the eaten patch: the cooked-rice surface at arm's length", "rice")
    emit("loose rice grains", FOOD, bm, cell="RiceGrain", frame=((cx, cy), (1, 0), (0, 1), 21.0))
    print("GRAINS", count, "after", tries, "tries", flush=True)


# ---- mug -----------------------------------------------------------------------------------------------------------
MUG_PROFILE = [(0, .35), (2.55, .35), (2.7, .04), (2.8, 0), (3.2, 0), (3.3, .08), (3.34, .4), (3.64, 8.0), (3.74, 8.4), (3.72, 8.62), (3.58, 8.72),
               (3.44, 8.66), (3.36, 8.45), (3.02, 1.25), (2.9, 1.06), (2.6, 1.0), (0, 1.0)]
LEVEL, OLD_LEVEL = 4.4, 7.1                    # drink surface above the mug base: now, and where it stood when poured


def mug_inner(z):
    return 3.02 + (3.36 - 3.02) * (z - 1.25) / (8.45 - 1.25)


def mug_outer(z):
    return 3.34 + (3.64 - 3.34) * (z - .4) / (8.0 - .4)


def mug():
    cx, cy = MUG
    state.update(band=1, centre=(cx, cy, LINER))
    place("tray liner of part_00180, top Z 87.51", "foot ring r 2.8-3.2 stands on the liner, gap 0; base recessed 0.35",
          "mug with a real wall (0.30-0.34), rolled lip and foot ring; same centre, height and handle side as the mug it replaces")
    lathe("mug, wall, lip and foot ring", GLAZE, cx, cy, LINER, MUG_PROFILE, 64)
    # handle: one drawn loop, its two roots shaped to the mug wall
    place("mug wall, roots at 2.5 and 6.8 above the base", "root faces lie 0.004 outside the wall, no overlap", "pulled handle on the +X side, as before")
    path = [(0.0, 6.8), (.55, 6.95), (1.45, 6.85), (2.2, 6.3), (2.62, 5.3), (2.62, 4.2), (2.3, 3.3), (1.6, 2.7), (.7, 2.45), (0.0, 2.5)]
    knots = [path[0]] + path + [path[-1]]
    path = [path[0]]
    for k in range(1, len(knots) - 2):                              # Catmull-Rom through the knots, three steps a span
        for step in (1, 2, 3):
            u = step / 3
            path.append(tuple(.5 * (2 * knots[k][c] + (knots[k + 1][c] - knots[k - 1][c]) * u + (2 * knots[k - 1][c] - 5 * knots[k][c] + 4 * knots[k + 1][c] - knots[k + 2][c]) * u * u
                                    + (3 * knots[k][c] - knots[k - 1][c] - 3 * knots[k + 1][c] + knots[k + 2][c]) * u ** 3) for c in (0, 1)))
    stations = []
    for i, (out, z) in enumerate(path):
        a, b2 = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]
        tx, tz = b2[0] - a[0], b2[1] - a[1]
        norm = math.hypot(tx, tz)
        nx, nz = -tz / norm, tx / norm                              # in-plane normal of the path
        end = i in (0, len(path) - 1)
        section = []
        for j in range(12):
            q = math.tau * j / 12
            lat, thick = .46 * math.cos(q) * (1.25 if end else 1), .19 * math.sin(q) * (1.3 if end else 1)
            zz = z + ((thick if i == 0 else -thick) if end else nz * thick)
            if end:
                rr = math.sqrt((mug_outer(zz) + .004) ** 2 - lat * lat)
            else:
                rr = mug_outer(z) + out + nx * thick
            section.append((cx + rr, cy + lat, LINER + zz))
        stations.append(section)
    # root faces: the cap of a 1.15 wide root would cut 0.047 into the round wall as one flat fan, so each root gets
    # a half-size ring and a centre, all three on the wall surface (largest chord sag 0.003, under the 0.004 stand-off)
    bm = bmesh.new()
    loops = [[bm.verts.new(p) for p in section] for section in stations]
    for a, b2 in zip(loops, loops[1:]):
        for j in range(12):
            bm.faces.new([a[j - 1], a[j], b2[j], b2[j - 1]])
    for which, (out, z) in ((0, path[0]), (-1, path[-1])):
        inner = []
        for j in range(12):
            q = math.tau * j / 12
            lat, thick = .46 * 1.25 * .5 * math.cos(q), .19 * 1.3 * .5 * math.sin(q) * (1 if which == 0 else -1)
            inner.append(bm.verts.new((cx + math.sqrt((mug_outer(z + thick) + .004) ** 2 - lat * lat), cy + lat, LINER + z + thick)))
        mid = bm.verts.new((cx + mug_outer(z) + .004, cy, LINER + z))
        for j in range(12):
            bm.faces.new([loops[which][j - 1], loops[which][j], inner[j], inner[j - 1]])
            bm.faces.new([inner[j - 1], inner[j], mid])
    emit("mug handle", GLAZE, bm)
    # the drink: half gone, meniscus climbing the wall
    rw = mug_inner(LEVEL) - .012
    place("mug inner wall and floor", "0.012 inside the glaze all round; surface 4.4 above the mug base, 3.38 deep",
          "half a mug of the watch's drink: flat surface with a 0.14 meniscus climbing the wall",
          "drink")
    body = [(0, 1.012), (2.58, 1.012), (2.885, 1.075), (3.005, 1.26)]
    body += [(mug_inner(z) - .012, z) for z in (2.0, 3.0, 4.0)]
    body += [(mug_inner(LEVEL + .14) - .012, LEVEL + .14), (rw - .07, LEVEL + .07), (rw - .19, LEVEL + .026), (rw - .4, LEVEL + .006), (rw - .75, LEVEL), (0, LEVEL)]
    lathe("drink, half left, with meniscus", TEA, cx, cy, LINER, body, 64)
    place("mug inner wall", "on the glaze, 0.004 inside it", "dried tide line where the drink stood when the mug was full (7.1 above the base)", "drink")
    ring("drink tide line", TEA, cx, cy, LINER, [(mug_inner(OLD_LEVEL - .07) - .004, OLD_LEVEL - .07), (mug_inner(OLD_LEVEL + .05) - .004, OLD_LEVEL + .05),
                                                 (mug_inner(OLD_LEVEL) - .03, OLD_LEVEL - .005)], 64)


# ---- fork ----------------------------------------------------------------------------------------------------------
TAIL = (203.5, 216.5)


def fork():
    dx, dy = BOWL[0] - TAIL[0], BOWL[1] - TAIL[1]
    reach = math.hypot(dx, dy)
    d = (dx / reach, dy / reach)
    lat = (-d[1], d[0])
    s_rim = reach - RIM_TOP[0]
    slope = RIM_TOP[1] / s_rim
    ang0 = math.atan(slope)
    state["centre"] = (TAIL[0], TAIL[1], LINER)

    def under(s):
        """Underside of the fork in the vertical plane through tail and bowl centre: straight to the neck, then the
        head rolls over to nearly level."""
        if s <= 12.2:
            return s, slope * s, ang0
        t = (s - 12.2) / 5.2
        ang = ang0 * (1 - t) + math.radians(4) * t
        steps, x, z = 24, 12.2, slope * 12.2
        for i in range(steps):
            tt = (i + .5) / steps * t
            a = ang0 * (1 - tt) + math.radians(4) * tt
            x += math.cos(a) * (s - 12.2) / steps
            z += math.sin(a) * (s - 12.2) / steps
        return x, z, ang

    def section(s, w, t, crown=True, shift=0.0):
        x, z, ang = under(s)
        nx, nz = -math.sin(ang), math.cos(ang)
        shape = [(-.42, 0), (.42, 0), (.5, .4), (.3, .88), (0, 1), (-.3, .88), (-.5, .4)] if crown else \
                [(-.4, 0), (.4, 0), (.5, .3), (.5, .7), (.4, 1), (-.4, 1), (-.5, .7), (-.5, .3)]
        return [(TAIL[0] + d[0] * (x + nx * v * t) + lat[0] * (shift + u * w), TAIL[1] + d[1] * (x + nx * v * t) + lat[1] * (shift + u * w),
                 LINER + z + nz * v * t) for u, v in shape]

    place("tray liner (tail) and bowl rim (neck)", f"tail edge on the liner at Z 87.51, gap 0; underside on the rim top {s_rim:.2f} along, "
          f"gap <= 0.006 (rim is a 96-sided turning); lies at {math.degrees(ang0):.1f} deg",
          "fork put down mid-meal: handle on the tray, neck on the bowl rim, tines over the eaten side. Forged section: crowned back, "
          "thick neck (0.34), thin spatulate tail (0.2) and head (0.17)")
    spec = [(0, .7, .12), (.12, 1.25, .17), (.4, 1.7, .2), (.9, 1.9, .2), (2.5, 1.8, .21), (5.0, 1.3, .25), (7.5, .9, .31), (9.5, .74, .34), (11.2, .74, .34),
            (12.2, .95, .3), (13.0, 1.7, .22), (13.6, 2.3, .18), (14.1, 2.4, .17)]
    sweep("fork, forged handle and head", SATIN, [section(s, w, t) for s, w, t in spec])
    place("fork head, root face at 14.1 along", "butts the root face, gap 0", "one of four tines, tapered in width and thickness, following the roll of the head")
    for k in range(4):
        shift = (k - 1.5) * .68
        sweep("fork tine", SATIN, [section(s, w, t, False, shift) for s, w, t in [(14.1, .36, .17), (15.2, .33, .15), (16.3, .27, .12), (17.1, .2, .1), (17.4, .12, .08)]])
    return dict(tailShip=[TAIL[0], TAIL[1], LINER], rimContactAlongCm=round(s_rim, 3), angleDeg=round(math.degrees(ang0), 2), direction=[round(c, 4) for c in d])


# ---- table edge and stool ------------------------------------------------------------------------------------------
TABLE = None                                   # vertices of the table top, part_00180 triangles 0-1471


def edge_returns():
    """The satin leading edge (H03, Y 199.568-199.992, Z 85.2-86.3) stopped square 0.8 short of each table corner."""
    section = [(0, 85.4), (0, 86.1), (.2, 86.3), (.224, 86.3), (.424, 86.1), (.424, 85.4), (.224, 85.2), (.2, 85.2)]     # (outward, z)
    for label, x_strip, x_corner, x_end, sign in [("aft", 169.0, 168.2, 165.0, -1), ("forward", 386.96, 388.3, 391.5, 1)]:
        place("front face Y 200.0 and end face of the table top, part_00180 triangles 0-1471",
              f"butts the end of the H03 satin leading edge at X {x_strip}, gap 0; back on the table face, gap 0",
              "edge trim carried round the corner (radius 3.2) and along the table end, closing the square-cut strip end",
              motion="none: fixed to the table top")
        # the table's own corner vertices at the height of the strip: the return lies on the table's facets
        corner = sorted({(round(float(p[0]), 3), round(float(p[1]), 3)) for p in TABLE
                         if abs(p[2] - 85.45) < .006 and p[1] < 203.21 and (p[0] < 168.21 if sign < 0 else p[0] > x_corner - .01)},
                        key=lambda p: sign * p[0])
        assert corner[0][1] == 200.0 and corner[-1][0] == x_end and len(corner) >= 5, corner
        line = [(x_strip, 200.0)] + corner + [(x_end, 286.0)]
        path = []
        for i, p in enumerate(line):
            a, b2 = line[max(0, i - 1)], line[min(len(line) - 1, i + 1)]
            tx, ty = b2[0] - a[0], b2[1] - a[1]
            if i == 1:
                tx, ty = sign, 0                                    # keep the butt joint square to the H03 strip
            norm = math.hypot(tx, ty)
            path.append((p, (sign * ty / norm, -sign * tx / norm)))
        stations = [[(px + nx * o, py + ny * o, z) for o, z in section] for (px, py), (nx, ny) in path]
        # rounded stop at the wall end
        (px, py), (nx, ny) = path[-1]
        stations.append([(px + nx * o * .45, py + .3 + ny * o * .45, 85.75 + (z - 85.75) * .6) for o, z in section])
        state["centre"] = (x_end, 200.0, 85.75)
        sweep(f"edge return, {label} corner", EDGE, stations)


def stool():
    moves = "with the seat pan of part_00180 if the integrator ever folds the stool; the baseline does not move it"
    for label, x0 in (("aft", 209.4), ("forward", 246.6)):
        for side in (-1, 1):
            place("underside of the seat pan Z 45.0 (part_00180 triangles 2040-2227)", "foot flat on the pan, gap 0; cheek 0.08 from the H14 locking link",
                  "pressed seat for the upper end of the locking link, which ended against the bare pan", motion=moves)
            inner = x0 + side * .9
            profile = [(inner, 45.0), (inner, 43.1), (inner + side * .22, 43.1), (inner + side * .22, 44.78), (inner + side * 1.7, 44.78), (inner + side * 1.7, 45.0)]
            state["centre"] = (x0, 179.0, 45.0)
            prism(f"link seat cheek, {label}", SATIN, profile, 176.7, 181.1, "y", smooth=False)
            place("link seat cheek, outer face", "on the cheek face, gap 0", "head of the link pin", motion=moves)
            sweep("link pin head", SATIN, [[(inner + side * (.22 + h), 178.75 + r * math.cos(q), 44.05 + r * math.sin(q)) for q in [math.tau * j / 12 for j in range(12)]]
                                           for h, r in ((0, .34), (.07, .34), (.11, .27))], smooth=False)
            place("link seat foot", "on the foot, gap 0", "rivet holding the link seat to the pan", motion=moves)
            for y in (177.6, 180.2):
                sweep("seat rivet", SATIN, [[(inner + side * 1.1 + r * math.cos(q), y + r * math.sin(q), 44.78 - h) for q in [math.tau * j / 10 for j in range(10)]]
                                            for h, r in ((0, .26), (.05, .26), (.1, .16))], smooth=False)
    place("underside of the seat pan Z 45.0 between the two link seats", "flanges flat on the pan, gap 0; ends 0.1 from the link seat feet",
          "hat-section stiffener across the pan on the line where the two locking links push up", motion=moves)
    hat = [(176.8, 45.0), (176.8, 44.86), (177.75, 44.86), (178.05, 43.95), (179.75, 43.95), (180.05, 44.86), (181.0, 44.86), (181.0, 45.0),
           (179.93, 45.0), (179.65, 44.09), (178.15, 44.09), (177.87, 45.0)]
    state["centre"] = (228.0, 179.0, 45.0)
    prism("seat pan stiffener", OXIDE, hat, 212.1, 243.9, "x", smooth=False)


HIDE = [("fork, handle", 9874, 9933, "mat_0002"), ("fork, tine", 9934, 9953, "mat_0002"), ("fork, tine", 9954, 9973, "mat_0002"),
        ("fork, tine", 9974, 9993, "mat_0002"), ("fork, tine", 9994, 10013, "mat_0002"), ("bowl", 10014, 11505, "mat_0130"),
        ("mug", 11506, 12269, "mat_0130"), ("mug handle", 12270, 12481, "mat_0130"), ("drink surface", 12482, 12605, "mat_0132"),
        ("food: egg, greens, meat, rice bed and loose grains", 12606, 261645, "M_K01_Breakfast")]


def main():
    global coll, TABLE
    package = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.collections):
        for item in list(block):
            block.remove(item)
    coll = bpy.data.collections.new(f"{TAG} | dining assembly")
    bpy.context.scene.collection.children.link(coll)
    state["motion"] = ""
    source = np.load(package / "context/readback.npz")
    TABLE = source["part_00180_v"][np.unique(source["part_00180_t"][:1472])].astype(float)
    bowl()
    mug()
    rest = fork()
    edge_returns()
    stool()
    assert len({r["object"] for r in rows}) == len(rows)
    for block in (bpy.data.images, bpy.data.worlds, bpy.data.cameras, bpy.data.lights, bpy.data.brushes, bpy.data.palettes, bpy.data.linestyles):
        for item in list(block):
            block.remove(item)
    out = package / "K01-HAB-H23-dining.blend"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)

    baseline = json.loads((package / "context/baseline.json").read_text(encoding="utf8"))
    back = json.loads((package / "context/readback.json").read_text(encoding="utf8"))
    assert not {r["object"] for r in rows} & {r["object"] for r in baseline["objects"]}
    readback = np.load(package / "context/readback.npz")
    v, t = readback["part_00180_v"], readback["part_00180_t"]
    assert len(t) == 261646
    hide = []
    for item, a, b, slot in HIDE:
        pts = v[np.unique(t[a:b + 1])]
        hide.append(dict(part="part_00180", item=item, triangles=[a, b], count=b - a + 1, materialSlot=slot,
                         boundsMin=[round(float(c), 3) for c in pts.min(0)], boundsMax=[round(float(c), 3) for c in pts.max(0)]))
    kept = v[np.unique(t[:9874])]
    known = set(baseline["materials"])
    record = dict(
        ticket=TICKET, author="Claude", installed=False, library=out.name, librarySHA256=digest(out), collection=coll.name,
        frame="ship cm, +X nose, +Y starboard, Z up; the .blend stores y = -ship Y (as the baseline)",
        baseline=dict(model=baseline["source"], modelSHA256=baseline["sourceSHA256"], changesSHA256=baseline["changesSHA256"]),
        append=[r["object"] for r in rows], delete=[],
        keep=["every object of the baseline: H23 deletes and edits no baseline object",
              "part_00180 triangles 0-9873: table top, brackets, stool, tray, tray liner and feet", "part_00193/00194 and 01365-01370: tablet and its stand",
              "part_00197: wall unit, hot plate dish and gratin"],
        hide=hide,
        hideEvidence=dict(
            part="part_00180", mesh=back["parts"]["part_00180"]["mesh"], readback=back["parts"]["part_00180"]["from_"] + "/geometry.json",
            readbackSHA256=back["inputs"].get("K01Interior1031\\probe-M02R2-H03R2-C02\\geometry.json") or back["inputs"].get("K01Interior1031/probe-M02R2-H03R2-C02/geometry.json"),
            trianglesInPart=int(len(t)), hiddenTriangles=[9874, 261645], hiddenCount=261646 - 9874,
            keptTriangles=[0, 9873], keptBoundsMin=[round(float(c), 3) for c in kept.min(0)], keptBoundsMax=[round(float(c), 3) for c in kept.max(0)],
            componentLog="logs/components-part_00180.log",
            why="the old tableware and food are not parts of their own: they are connected components of the client mesh part_00180, which also "
                "is the table top, the stool and the tray. Retiring part_00180 by its number would remove the table. The ranges are LOD0 index "
                "order of the readback; the slot names are those the lab's own model scripts assign (Tools/K01Bedding/galley_dining_meal_b.py, "
                "breakfast_a_model.py), not read from the mesh, because the readback carries no per-triangle slot.",
            bySlot="equivalent, if hiding by material section is easier: all of M_K01_Breakfast (249040 triangles), all of mat_0132 (124) and all "
                   "of mat_0130 (2468: bowl, mug, handle) inside part_00180; the fork (140 triangles) shares mat_0002 with other steel of the part "
                   "and can only go by triangle range"),
        materialMap={r["object"]: dict(finish=r["finish"], uvLayer=r["uvLayer"]) for r in rows},
        finishesNotInBaselineFile=sorted({r["finish"] for r in rows} - known),
        finishNote="M_K01_Breakfast is the client material of the food in part_00180 (atlas 4x2 cells: EggWhite, Lace, Yolk, RiceBed / RiceGrain, "
                   "Stem, Leaf, Seared, 4 % inset); the K file has no object of that finish, so appending creates an empty material of that "
                   "name for the integrator to bind. Glaze1035 band 2 (off-white) on the bowl, band 1 (grey green) on the mug.",
        forkRest=rest, changes=rows,
        triangles=dict(added=sum(r["triangles"] for r in rows), deleted=0, hiddenInClientPart=261646 - 9874))
    (package / "changes-h23.json").write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print("H23 BUILD", len(rows), "objects", record["triangles"], "new finishes", record["finishesNotInBaselineFile"])


if __name__ == "__main__":
    main()
