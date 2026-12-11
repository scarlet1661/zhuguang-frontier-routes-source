"""Builds K01-HAB-H22-cloth.blend, changes-h22.json and weights/: the tie-back curtain and the rail towel of the Red
Kestrel habitat as same-position replacements, and deformation weights for the curtain foot, the folding stool cushion
and the berth backrest.

blender --python h22_build.py -- <package dir>

Every dimension is ship cm (+X nose, +Y starboard, Z up) and comes from context/ (h22_context.py): the objects of the
baseline file and the client readback. Objects follow the baseline scripts' emit(): name "H22 | <zone> | <label>",
y stored negated, one material by the bare finish name, closed manifold shells with positive volume, one row in
`changes`. The cloth is a double skin around a mid surface: no plane stands in for cloth anywhere.
"""
import hashlib
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bmesh
import bpy
import numpy as np

TICKET = "ZG-K01-HAB-H22-CLOTH-LOAD"
TAG = "H22"
SATIN, OXIDE, TWILL, LINEN = "Satin1033", "Anodic1036", "Twill1036", "Linen1032"
UV = {SATIN: "Turned steel", OXIDE: "Surface", TWILL: "Surface", LINEN: "Wet fit"}

# ---- measured from context/ (object, face) ---------------------------------------------------------------------------
OLD_CURTAIN = ["H14 | Sleep | gather", "H14 | Sleep | piped seam.002"]
OLD_TOWEL = ["H06 | Roll towel | double hem over rail"]
PINS = [298.0, 308.0, 318.0, 328.0, 338.0]      # H14 | Sleep | snap strap(.001-.004): pin axis along Y at Z 233.36, r .573
PIN_Z, PIN_R = 233.36, .573
PIN_FREE = (-179.0, -177.115)                   # the pin end that stands clear of H14 track shoe (Y -177.115..-172.785) on the berth side
BELT = dict(x0=309.835, x1=327.105, y0=-179.71, y1=-171.1, z0=152.8, z1=160.7)   # inner faces: tab returns, belt back, waist tab
LOCKER = -178.92                                # keep-out part_02639 (client mesh over the berth), face toward the aisle, Z 161.82..189.45
RAIL = dict(x=27.0, z=91.0, r=1.595)            # part_01415 bar, axis along Y from -287.26 to -224.74
TOWEL_Y = (-274.62, -237.23)                    # the baseline towel's extent along the rail
CUSHION = "H23 | Table retained | mat_0023"
BOARD_TOP = 48.125                              # H23 | Table retained | mat_0019, top face: the board inside the cushion
BACKREST = "part_00153"

rows, state, extra = [], {}, {}
coll = None


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def smooth(t):
    t = np.clip(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def place(support, rests, contact, measured, purpose, motion="none"):
    """rests: [[baseline object, client part or H22 object, largest gap in cm that still counts as touching], ...]"""
    state.update(support=support, rests=rests, contact=contact, measured=measured, purpose=purpose, motion=motion)


def emit(zone, label, mat, verts, faces, uv=None, smooth_faces=True, groups=None, more=None):
    """verts: N x 3 ship cm; faces: index tuples of closed shells; uv: N x 2 per vertex for the cloth finishes."""
    mesh = bpy.data.meshes.new(label)
    mesh.from_pydata((np.asarray(verts) * [1, 1, 1]).tolist(), [], [tuple(int(i) for i in f) for f in faces])
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()
    shells, seen = 0, set()
    for vert in bm.verts:
        if vert in seen:
            continue
        shells += 1
        stack, island = [vert], set()
        while stack:
            v = stack.pop()
            if v in island:
                continue
            island.add(v)
            stack.extend(e.other_vert(v) for e in v.link_edges)
        seen |= island
        part = {f for v in island for f in v.link_faces}
        if sum(f.calc_center_median().dot(f.normal) * f.calc_area() for f in part) < 0:
            bmesh.ops.reverse_faces(bm, faces=list(part))
    bm.normal_update()
    assert bm.calc_volume(signed=True) > 0, label
    assert all(e.is_manifold for e in bm.edges), label
    assert not [f for f in bm.faces if f.calc_area() < 1e-10], label + " has collapsed faces"
    for v in bm.verts:
        v.co.y *= -1
    bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
    bm.normal_update()
    for face in bm.faces:
        face.smooth = smooth_faces
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
    mesh.update()
    layer = mesh.uv_layers.new(name=UV[mat])
    for poly in mesh.polygons:
        for i in poly.loop_indices:
            k = mesh.loops[i].vertex_index
            x, y, z = mesh.vertices[k].co
            if uv is not None:
                layer.data[i].uv = (float(uv[k][0]), float(uv[k][1]))
            elif mat == SATIN:                                 # model_h07.py emit(), general branch
                layer.data[i].uv = ((x * .82 + y * .56) / 18, (z if abs(poly.normal.z) < .75 else y * .8 - x * .2) / 18)
            else:                                              # model_hab1036.py emit(), 'Surface', scale 20
                layer.data[i].uv = ((x if abs(poly.normal.x) < .74 else y) / 20, (z if abs(poly.normal.z) < .74 else y) / 20)
    obj = bpy.data.objects.new(f"{TAG} | {zone} | {label}", mesh)
    coll.objects.link(obj)
    obj["h22_ticket"] = TICKET
    for name, weights in (groups or {}).items():
        group = obj.vertex_groups.new(name=name)
        for k, w in enumerate(weights):
            if w > 0:
                group.add([k], float(w), "REPLACE")
    pts = np.asarray(verts)
    row = dict(object=obj.name, action="add", zone=zone, finish=mat, materialSlots=[mat], uvLayer=UV[mat], shells=shells,
               vertices=len(mesh.vertices), triangles=sum(len(f.vertices) - 2 for f in mesh.polygons),
               boundsMin=np.round(pts.min(0), 4).tolist(), boundsMax=np.round(pts.max(0), 4).tolist(),
               vertexGroups=sorted(groups or {}), support=state["support"], contact=state["contact"], rests=state["rests"],
               motion=state["motion"], measuredFrom=state["measured"], purpose=state["purpose"])
    row.update(more or {})
    rows.append(row)
    return obj


# ---- cloth helpers ----------------------------------------------------------------------------------------------------
def resample(x, y, n):
    """Polyline (x, y) -> n points at equal arc fractions, and its length."""
    s = np.concatenate([[0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
    f = np.linspace(0, s[-1], n)
    return np.interp(f, s, x), np.interp(f, s, y), s[-1]


def length(x, y):
    return float(np.hypot(np.diff(x), np.diff(y)).sum())


def solve(fn, target, lo, hi):
    """fn(p) -> (x, y) dense; bisect p for arc length = target (length grows with p)."""
    for _ in range(60):
        mid = (lo + hi) / 2
        if length(*fn(mid)) < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def shell(mid, normal, thick, uv):
    """mid, normal: R x C x 3; thick: R x C. Returns the closed double skin: verts, quads, uv per vertex, index of front skin."""
    rows_, cols = thick.shape
    front = mid + normal * thick[..., None] / 2
    back = mid - normal * thick[..., None] / 2
    verts = np.concatenate([front.reshape(-1, 3), back.reshape(-1, 3)])
    n = rows_ * cols
    faces = []
    for r in range(rows_ - 1):
        for c in range(cols - 1):
            a, b, d, e = r * cols + c, r * cols + c + 1, (r + 1) * cols + c + 1, (r + 1) * cols + c
            faces.append((a, b, d, e))
            faces.append((n + a, n + e, n + d, n + b))
    edge = [r * cols for r in range(rows_)] + [(rows_ - 1) * cols + c for c in range(1, cols)] + \
           [r * cols + cols - 1 for r in range(rows_ - 2, -1, -1)] + [c for c in range(cols - 2, 0, -1)]
    for i, a in enumerate(edge):
        b = edge[(i + 1) % len(edge)]
        faces.append((a, n + a, n + b, b))
    return verts, faces, np.concatenate([uv.reshape(-1, 2), uv.reshape(-1, 2)])


def grid_normals(mid):
    du = np.gradient(mid, axis=1)
    dv = np.gradient(mid, axis=0)
    n = np.cross(du, dv)
    return n / np.linalg.norm(n, axis=2, keepdims=True)


def tube(path, radius, sides=8):
    """Closed tube with flat ends along a polyline (K x 3)."""
    path = np.asarray(path, dtype=float)
    tang = np.gradient(path, axis=0)
    tang /= np.linalg.norm(tang, axis=1, keepdims=True)
    side = np.cross(tang, [0, 1, 0])
    if np.linalg.norm(side, axis=1).min() < 1e-6:
        side = np.cross(tang, [1, 0, 0])
    side /= np.linalg.norm(side, axis=1, keepdims=True)
    up = np.cross(side, tang)
    verts, faces = [], []
    for k in range(len(path)):
        for i in range(sides):
            a = 2 * math.pi * i / sides
            verts.append(path[k] + radius * (math.cos(a) * side[k] + math.sin(a) * up[k]))
    for k in range(len(path) - 1):
        for i in range(sides):
            j = (i + 1) % sides
            faces.append((k * sides + i, k * sides + j, (k + 1) * sides + j, (k + 1) * sides + i))
    faces.append(tuple(range(sides)))
    faces.append(tuple((len(path) - 1) * sides + i for i in range(sides)))
    return np.array(verts), faces


def merge(parts):
    verts, faces, base = [], [], 0
    for v, f in parts:
        verts.append(np.asarray(v, dtype=float))
        faces += [tuple(i + base for i in face) for face in f]
        base += len(v)
    return np.concatenate(verts), faces


def section_length(v, t, z):
    """Length of the cut of a triangle mesh by the plane Z = z."""
    p = v[t]
    d = p[:, :, 2] - z
    total = 0.0
    for a, b, c in ((0, 1, 2), (1, 2, 0), (2, 0, 1)):
        m = (np.sign(d[:, a]) != np.sign(d[:, b])) & (np.sign(d[:, a]) != np.sign(d[:, c]))
        q = p[m]
        da, db, dc = d[m, a], d[m, b], d[m, c]
        p1 = q[:, a] + (q[:, b] - q[:, a]) * (da / (da - db))[:, None]
        p2 = q[:, a] + (q[:, c] - q[:, a]) * (da / (da - dc))[:, None]
        total += float(np.linalg.norm(p1 - p2, axis=1).sum())
    return total


# ---- the curtain --------------------------------------------------------------------------------------------------------
def curtain(ctx):
    zone = "Sleep curtain"
    old_v, old_t = ctx("H14 | Sleep | gather")
    cuts = {z: round(section_length(old_v, old_t, z) / 2, 2) for z in (230.0, 200.0, 175.0, 156.75, 130.0, 100.0, 90.0)}
    WIDTH = cuts[230.0]                         # flat width of the cloth = what the baseline gather measures across its top
    T0, HEM, TAPE = .16, .44, .40               # one ply twill; turned side and foot hems; header with its tape
    Z_TOP, HEADER, Z_FOOT = 231.9, 4.0, 89.0    # header edge under the pins; stiff header; the baseline gather's lowest point
    YC = (PIN_FREE[0] + PIN_FREE[1]) / 2        # the header hangs under the free end of the pins
    yb = (BELT["y0"] + BELT["y1"]) / 2
    xb = (BELT["x0"] + BELT["x1"]) / 2
    C, R_UP, R_DN = 177, 21, 25
    DENSE = 6001
    frac = np.linspace(0, 1, C)
    edge_cm = np.minimum(frac, 1 - frac) * WIDTH
    side = smooth((1.5 - edge_cm) / .5)                                        # 1 on the turned side hems (1.2 cm), 0 in the field

    def bump(xi, land=.16, waves_per_bay=1):
        return np.where((xi < land) | (xi > 1 - land), 0.0, (1 - np.cos(2 * np.pi * waves_per_bay * (xi - land) / (1 - 2 * land))) / 2)

    over = 2.8                                                                  # cloth beyond the end pins

    def top(a):
        x = np.linspace(PINS[0] - over, PINS[-1] + over, DENSE)
        k = np.clip(np.floor((x - PINS[0]) / 10), 0, 3)
        xi = (x - PINS[0]) / 10 - k
        inside = (x >= PINS[0]) & (x <= PINS[-1])
        return x, YC + np.where(inside, a * bump(xi, waves_per_bay=2), 0.0)      # two folds a bay, all toward the aisle: flat at the pins

    a_top = solve(top, WIDTH, 0.0, 12.0)
    tx, ty, _ = resample(*top(a_top), C)
    sag = np.interp(tx, *(lambda x: (x, .55 * bump(np.clip((x - PINS[0]) / 10 - np.clip(np.floor((x - PINS[0]) / 10), 0, 3), 0, 1))))(np.linspace(PINS[0], PINS[-1], 801)))
    sag = np.where(tx < PINS[0], .8 * smooth((PINS[0] - tx) / over), np.where(tx > PINS[-1], .8 * smooth((tx - PINS[-1]) / over), sag))

    margin = .40                                                                # to the tab returns
    amp_belt = (BELT["y1"] - BELT["y0"]) / 2 - T0 / 2                           # the outer skin lies on the belt's two inner faces

    def waves(n, x0, x1, yc, amp):
        x = np.linspace(x0, x1, DENSE)
        return x, yc + amp * np.tanh(1.6 * np.sin(2 * np.pi * n * ((x - x0) / (x1 - x0) - .5))) / math.tanh(1.6)

    n_belt = solve(lambda n: waves(n, BELT["x0"] + margin, BELT["x1"] - margin, yb, amp_belt), WIDTH, 1.0, 9.0)
    bx, by, _ = resample(*waves(n_belt, BELT["x0"] + margin, BELT["x1"] - margin, yb, amp_belt), C)
    by = yb + (by - yb) * (1 - (HEM - T0) / 2 / amp_belt * side)                 # the thicker side hems stay inside the belt too
    foot_half = 20.0
    a_foot = solve(lambda a: waves(n_belt, xb - foot_half, xb + foot_half, yb, a), WIDTH, 0.0, 12.0)
    hx, hy, _ = resample(*waves(n_belt, xb - foot_half, xb + foot_half, yb, a_foot), C)

    def blend(ax, ay, cx, cy, w):
        """Row between two sections at the same cloth fractions; the fold depth is then restored so the row keeps the flat width."""
        x, y = ax * (1 - w) + cx * w, ay * (1 - w) + cy * w
        if w <= 0 or w >= 1:
            return x, y, 1.0
        centre = np.convolve(np.pad(y, 24, mode="edge"), np.ones(49) / 49, mode="valid")
        lo, hi = 1.0, 2.2
        for _ in range(40):
            k = (lo + hi) / 2
            if length(x, centre + (y - centre) * k) < WIDTH:
                lo = k
            else:
                hi = k
        k = (lo + hi) / 2
        return x, centre + (y - centre) * k, k

    belt_hi, belt_lo = BELT["z1"] + .5, BELT["z0"] - .5
    drops = [0.0, 1.3, 2.6, HEADER]
    upper = [Z_TOP - HEADER - (Z_TOP - HEADER - belt_hi) * (1 - (1 - i / R_UP) ** 1.25) for i in range(1, R_UP)]
    belt_rows = [belt_hi, BELT["z1"], 159.4, 158.1, 156.75, 155.4, 154.1, BELT["z0"], belt_lo]
    lower = [belt_lo - (belt_lo - Z_FOOT) * (i / R_DN) ** .82 for i in range(1, R_DN - 3)] + [Z_FOOT + 3.4, Z_FOOT + 2.9, Z_FOOT + 1.4, Z_FOOT]
    levels = [Z_TOP - d for d in drops] + upper + belt_rows + lower
    R = len(levels)
    mid = np.zeros((R, C, 3))
    scale = []
    for r, z in enumerate(levels):
        if z >= Z_TOP - HEADER:
            x, y, k, w = tx, ty, 1.0, 0.0
        elif z > belt_hi:
            w = ((Z_TOP - HEADER - z) / (Z_TOP - HEADER - belt_hi)) ** 1.1
            x, y, k = blend(tx, ty, bx, by, w)
        elif z >= belt_lo:
            x, y, k, w = bx, by, 1.0, 1.0
        else:
            d = belt_lo - z
            e = lambda q: math.exp(-(q / 26.0) ** 1.15)
            w = (e(d) - e(belt_lo - Z_FOOT)) / (1 - e(belt_lo - Z_FOOT))
            x, y, k = blend(hx, hy, bx, by, w)
        if z > 157.0:                                                           # stay in front of the locker face over the belt (keep-out part_02639: Y -178.92 from Z 161.82 to 189.45)
            limit = BELT["y0"] + T0 / 2 + (LOCKER + HEM / 2 + .15 - BELT["y0"] - T0 / 2) * float(smooth((z - 157.0) / 4.0)) - 4.0 * float(smooth((z - 193.5) / 3.5))
            y = limit + .3 * np.logaddexp(0, (y - limit) / .3)
            if z > belt_hi:                                                     # what the locker takes from the folds, the aisle side gets
                centre, lo, hi = float(y.mean()), 1.0, 1.8
                for _ in range(40):
                    q = (lo + hi) / 2
                    if length(x, np.where(y > centre, centre + (y - centre) * q, y)) < WIDTH:
                        lo = q
                    else:
                        hi = q
                y = np.where(y > centre, centre + (y - centre) * (lo + hi) / 2, y)
        scale.append(round(k, 3))
        mid[r, :, 0], mid[r, :, 1] = x, y
        mid[r, :, 2] = z - sag * (1 - w if z > belt_hi else 0.0)
    # warp: every column keeps the cloth's own length; what the diagonal run to the belt takes up, the foot gives back
    first = levels.index(belt_lo)
    above = np.linalg.norm(np.diff(mid[:first + 1], axis=0), axis=2).sum(0)
    drop = float(above[C // 2] + (belt_lo - Z_FOOT))                             # cloth length of the middle column
    for c in range(C):
        want = drop - above[c]
        lo, hi = .5, 1.2
        for _ in range(40):
            s = (lo + hi) / 2
            col = mid[first:, c].copy()
            col[:, 2] = belt_lo - (belt_lo - np.array(levels[first:])) * s
            if np.linalg.norm(np.diff(col, axis=0), axis=1).sum() < want:
                lo = s
            else:
                hi = s
        mid[first:, c, 2] = belt_lo - (belt_lo - np.array(levels[first:])) * (lo + hi) / 2
    warp = np.linalg.norm(np.diff(mid, axis=0), axis=2).sum(0)
    weft = np.array([length(mid[r, :, 0], mid[r, :, 1]) for r in range(R)])
    run = np.concatenate([np.zeros((1, C)), np.cumsum(np.linalg.norm(np.diff(mid, axis=0), axis=2), axis=0)])
    thick = np.full((R, C), T0)
    thick = np.maximum(thick, T0 + (HEM - T0) * side[None, :])
    thick = np.maximum(thick, T0 + (TAPE - T0) * smooth((HEADER + .35 - run) / .7))
    thick = np.maximum(thick, T0 + (HEM - T0) * smooth((2.75 - (run[-1][None, :] - run)) / .5))
    uv = np.stack([np.broadcast_to((frac * 2 - 1) * .88, (R, C)), (1 - 2 * run / drop) * 2.93], axis=2)   # the baseline cloth()'s developed span
    verts, faces, uvs = shell(mid, grid_normals(mid), thick, uv)

    pivot_z = belt_lo
    w = np.clip((pivot_z - verts[:, 2]) / (pivot_z - verts[:, 2].min()), 0, 1) ** 1.5
    header_t = float(thick[0, np.abs(tx - PINS[0]).argmin()])
    place("five header clips on hooks over the free ends of the H14 snap strap pins; clamped by the H14 tie-back belt",
          [["H14 | Sleep | belt back", .03], ["H14 | Sleep | waist tab", .03], [f"{TAG} | {zone} | header clips", .005]],
          f"header edge Z {Z_TOP} seated in the five clips (gap 0); fold crests pressed on the waist tab Y {BELT['y1']} over the belt height Z {BELT['z0']}..{BELT['z1']} and on the belt back Y {BELT['y0']} up to Z 157, above which the cloth draws forward of the locker face Y {LOCKER}; "
          "free everywhere else; foot hangs clear of the duvet",
          f"H14 snap straps: pins at X {PINS}, Z {PIN_Z}; H14 belt inner opening X {BELT['x0']}..{BELT['x1']}, Y {BELT['y0']}..{BELT['y1']}; baseline gather: lowest point Z {Z_FOOT}, "
          f"cut lengths per skin by height {cuts}",
          "tie-back curtain of the berth: replaces the baseline gather and its piped seam in place",
          motion="foot sways below the belt: vertex group 'sway' and weights/curtain-sway.json; everything at and above the belt is held")
    obj = emit(zone, "tied curtain", TWILL, verts, faces, uvs, groups=dict(sway=w),
               more=dict(grid=dict(rows=R, columns=C, order="front skin row by row from the header, then the back skin the same way; the rim joins them"),
                         cloth=dict(flatWidthCm=WIDTH, lengthCm=round(drop, 3), plyCm=T0, sideAndFootHemCm=HEM, headerCm=TAPE,
                                    headerAmplitudeCm=round(a_top, 3), wavesInBelt=round(n_belt, 3), footAmplitudeCm=round(a_foot, 3),
                                    weftLengthCm=[round(float(weft.min()), 3), round(float(weft.max()), 3)],
                                    warpLengthCm=[round(float(warp.min()), 3), round(float(warp.max()), 3)],
                                    footZ=[round(float(mid[-1, :, 2].min()), 3), round(float(mid[-1, :, 2].max()), 3)],
                                    foldDepthFactorByRow=scale),
                         uv="'Surface': developed cloth coordinates as the baseline cloth(): U = -.88...88 across the flat width, V = 2.93..-2.93 down the cloth length; both skins alike"))
    extra["curtain"] = dict(object=obj.name, verts=verts, weights=w, pivot=[xb, yb, pivot_z], foot=float(verts[:, 2].min()))

    # hooks over the pins and clips on the header
    hooks, clips = [], []
    r_wire = .11
    ring = PIN_R + r_wire + .012
    top_clip = Z_TOP + .24
    for x in PINS:
        path = [(x - ring, YC, top_clip), (x - ring, YC, PIN_Z - .25)]
        path += [(x - ring * math.cos(a), YC, PIN_Z + ring * math.sin(a)) for a in np.linspace(0, math.pi, 25)]
        path += [(x + ring, YC, PIN_Z - .25), (x + ring, YC, top_clip)]
        hooks.append(tube(path, r_wire))
        i, o, zb = header_t / 2, header_t / 2 + .14, Z_TOP - 1.2
        poly = [(-o, zb), (-i, zb), (-i, Z_TOP), (i, Z_TOP), (i, zb), (o, zb), (o, top_clip), (-o, top_clip)]
        v = [(x + sx, YC + p[0], p[1]) for sx in (-.9, .9) for p in poly]
        cap = [(0, 1, 2), (0, 2, 7), (7, 2, 3), (7, 3, 6), (6, 3, 4), (6, 4, 5)]
        f = [c for c in cap] + [tuple(8 + k for k in c[::-1]) for c in cap] + [(k, (k + 1) % 8, 8 + (k + 1) % 8, 8 + k) for k in range(8)]
        clips.append((v, f))
    place("H14 snap strap pins, free end on the berth side of the track shoes", [[f"H14 | Sleep | snap strap{s}", .03] for s in ("", ".001", ".002", ".003", ".004")] + [[f"{TAG} | {zone} | header clips", .005]],
          f"each hook lies over its pin (wire on the pin, r {PIN_R}); both legs end on the clip top Z {round(top_clip, 2)}",
          f"H14 snap straps: pin r {PIN_R}, Z {PIN_Z}, free of the track shoe from Y {PIN_FREE[0]} to {PIN_FREE[1]}",
          "carries the header clips from the pins: rail - ring - pin - hook - clip - header")
    emit(zone, "header hooks", SATIN, *merge(hooks))
    place("H22 header hooks", [[f"{TAG} | {zone} | header hooks", .005], [f"{TAG} | {zone} | tied curtain", .005]],
          f"jaws on both faces of the header tape ({round(header_t, 3)} cm), bridge on the header edge Z {Z_TOP}", "H22 tied curtain: header flat for 1.6 cm either side of each pin",
          "grips the header under each hook", motion="none")
    emit(zone, "header clips", OXIDE, *merge(clips), smooth_faces=False)
    return dict(baselineCutLengthPerSkinCm=cuts, note="cut of 'H14 | Sleep | gather' by horizontal planes, halved for its two skins: the baseline cloth is "
                f"{cuts[230.0]} cm wide under the rail and {cuts[156.75]} cm in the belt, i.e. it loses cloth where it is tied; the H22 cloth keeps the {WIDTH} cm in every row")


# ---- the towel ----------------------------------------------------------------------------------------------------------
def towel():
    zone = "Rail towel"
    BODY, BAND, HEM = .30, .20, .50
    BEAD = .34                                                                  # width of the overlocked selvedge
    BACK, FRONT = 32.1, 43.9                                                    # falls below the rail axis: back as the baseline, front to the baseline's lowest point
    r_mid = RAIL["r"] + BODY / 2 + .008
    y0, y1 = TOWEL_Y[0] + BEAD, TOWEL_Y[1] - BEAD
    COLS = 41
    ys = np.linspace(y0, y1, COLS)

    def stations(fall):
        d = [0.0]
        while d[-1] < fall:
            left = fall - d[-1]
            d.append(d[-1] + (.3 if left < 10.5 or d[-1] < 1 else .9 if left > 12 else .5))
        d[-1] = fall
        if d[-1] - d[-2] < .05:
            d.pop(-2)
        return np.array(d)

    def ply_thickness(d, fall):
        e = fall - d                                                            # distance from the hemmed end
        t = BODY + (HEM - BODY) * smooth((2.2 - e) / .3)                        # double turned hem, 2 cm
        t -= (HEM - .36) * smooth(1 - np.abs(e - 1.75) / .12) * (e < 2.2)        # its stitch line
        t -= (BODY - BAND) * smooth((e - 5.6) / .3) * smooth((9.4 - e) / .3)     # dobby border, woven flat
        return t

    both = sorted(set(np.round(stations(BACK), 4).tolist()) | set(np.round(stations(FRONT), 4).tolist()))   # the two plies share their stations
    df = [both[0]]
    for d in both[1:]:
        if d - df[-1] >= .08 or d in (BACK, FRONT):
            if d - df[-1] < .08 and df[-1] not in (BACK, FRONT):
                df.pop()
            df.append(d)
    df = np.array(df)
    db = df[df <= BACK]
    arc = np.linspace(0, math.pi, 29)[1:-1]
    # contact between the plies where both hang: half of each thickness plus .012
    def gap(d):
        tb = np.where(d <= BACK, ply_thickness(np.minimum(d, BACK), BACK), ply_thickness(BACK, BACK))
        touch = (tb + ply_thickness(np.minimum(d, FRONT), FRONT)) / 2 + .012
        return touch + (2 * r_mid - touch) * (1 - smooth(d / 13.0))

    def wave(d, y):
        return .38 * smooth((d - 2) / 22.0) * (np.sin(2 * np.pi * (y - y0) / 19.3 + .7) + .35 * np.sin(2 * np.pi * (y - y0) / 7.1 + 2.0) * smooth((d - 12) / 20.0))

    path, thick = [], []                                                        # from the back hem up, over the rail, down to the front hem
    for d in db[::-1][:-1]:
        path.append(np.stack([RAIL["x"] - gap(d) / 2 + wave(d, ys), ys, np.full(COLS, RAIL["z"] - d)], axis=1))
        thick.append(ply_thickness(d, BACK))
    for a in np.concatenate([[0.0], arc, [math.pi]]):
        path.append(np.stack([np.full(COLS, RAIL["x"] - r_mid * math.cos(a)), ys, np.full(COLS, RAIL["z"] + r_mid * math.sin(a))], axis=1))
        thick.append(BODY)
    for d in df[1:]:
        path.append(np.stack([RAIL["x"] + gap(d) / 2 + wave(d, ys), ys, np.full(COLS, RAIL["z"] - d)], axis=1))
        thick.append(ply_thickness(d, FRONT))
    mid = np.array(path)
    thick = np.repeat(np.array(thick, dtype=float)[:, None], COLS, axis=1)
    run = np.concatenate([np.zeros((1, COLS)), np.cumsum(np.linalg.norm(np.diff(mid, axis=0), axis=2), axis=0)])
    total = float(run[-1].mean())
    across = (ys - TOWEL_Y[0]) / (TOWEL_Y[1] - TOWEL_Y[0])
    uv = np.stack([np.broadcast_to(across, mid.shape[:2]), 1 - run / run[-1]], axis=2)
    normal = grid_normals(mid)
    if normal[len(db) + 13, COLS // 2, 2] < 0:                                  # outward = away from the rail
        normal = -normal
    for column in (0, COLS - 1):                                                # square cut edges: the selvedge beads sit on them
        normal[:, column, 1] = 0
        normal[:, column] /= np.linalg.norm(normal[:, column], axis=1, keepdims=True)
    verts, faces, uvs = shell(mid, normal, thick, uv)
    place("part_01415 rail bar (ship part, client readback identical)", [["part_01415", .03]],
          f"inner skin wrapped on the upper half of the bar (r {RAIL['r']}); below it the two plies close and hang face to face from 13 cm under the bar axis to the back hem",
          f"part_01415: bar axis X {RAIL['x']}, Z {RAIL['z']}, r {RAIL['r']}, along Y -287.26..-224.74; baseline towel: Y {TOWEL_Y[0]}..{TOWEL_Y[1]}, back fall 32.1, lowest point Z 47.04",
          "hand towel folded over the galley side rail: replaces the baseline towel in place", motion="none delivered; hangs free below the bar")
    body = emit(zone, "folded towel", LINEN, verts, faces, uvs,
                more=dict(grid=dict(rows=mid.shape[0], columns=COLS, order="front (outer) skin row by row from the back hem over the rail to the front hem, then the inner skin"),
                          cloth=dict(lengthCm=round(total, 3), widthCm=round(TOWEL_Y[1] - TOWEL_Y[0], 3), bodyCm=BODY, hemCm=HEM, borderCm=BAND, backFallCm=BACK, frontFallCm=FRONT,
                                     doubleLayerFromZ=round(RAIL["z"] - 13.0, 2), doubleLayerToZ=round(RAIL["z"] - BACK, 2)),
                          uv="'Wet fit': developed, U 0..1 across the width (selvedge to selvedge), V 1..0 along the cloth length from the back hem to the front hem; both skins alike"))

    # overlocked selvedges: a ribbed bead on each side, its flat face on the body's edge
    fine = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(mid[:, 0], axis=0), axis=1))])
    steps = np.arange(0, fine[-1], .175)
    steps = np.append(steps[:-1], fine[-1])
    beads = []
    bead_uv = []
    for column, sign, u in ((0, -1, 0.0), (COLS - 1, 1, 1.0)):
        centre = np.stack([np.interp(steps, fine, mid[:, column, k]) for k in range(3)], axis=1)
        nrm = np.stack([np.interp(steps, fine, normal[:, column, k]) for k in range(3)], axis=1)
        nrm[:, 1] = 0
        nrm /= np.linalg.norm(nrm, axis=1, keepdims=True)
        th = np.interp(steps, fine, thick[:, column])
        rib = .5 + .5 * np.cos(2 * np.pi * steps / .7)                           # one overlock loop every .7 cm
        ring = []
        for out, half in ((0.0, .5), (.34, .5), (1.0, .22), (1.0, -.22), (.34, -.5), (0.0, -.5)):
            p = centre + nrm * (half * th * (1 if out == 0 else .78 + .22 * rib))[:, None]
            p[:, 1] += sign * out * BEAD * (.72 + .28 * rib)
            ring.append(p)
        ring = np.stack(ring, axis=1)                                           # K x 6 x 3
        k = len(steps)
        v = ring.reshape(-1, 3)
        f = [(a * 6 + i, a * 6 + (i + 1) % 6, (a + 1) * 6 + (i + 1) % 6, (a + 1) * 6 + i) for a in range(k - 1) for i in range(6)]
        f += [tuple(range(6)), tuple((k - 1) * 6 + i for i in range(6))]
        beads.append((v, f))
        bead_uv.append(np.stack([np.full(k * 6, u), np.repeat(1 - steps / steps[-1], 6)], axis=1))
    place("H22 folded towel, both selvedges", [[body.name, .005]], "flat face on the towel's cut edge over its whole length (gap 0); follows the towel over the rail",
          "H22 folded towel: edges at Y " + f"{round(y0, 2)} and {round(y1, 2)}", "overlocked selvedge: one loop every .7 cm along both long edges")
    emit(zone, "overlocked selvedges", LINEN, *merge(beads), np.concatenate(bead_uv),
         more=dict(uv="'Wet fit': U 0 on the selvedge at Y -274.62 and 1 at Y -237.23, V as the towel"))


# ---- weights for meshes that stay --------------------------------------------------------------------------------------
def cushion(ctx, package):
    v, t = ctx(CUSHION)
    top = float(v[:, 2].max())
    cx, cy = (v[:, 0].min() + v[:, 0].max()) / 2, (v[:, 1].min() + v[:, 1].max()) / 2
    hx, hy = (v[:, 0].max() - v[:, 0].min()) / 2, (v[:, 1].max() - v[:, 1].min()) / 2
    press = smooth((v[:, 2] - BOARD_TOP) / (53.2 - BOARD_TOP))                   # 0 at and below the board, 1 on the seat face
    rel = (v[:, 2] - BOARD_TOP) / (top - BOARD_TOP)
    bulge = np.where((rel > 0) & (rel < 1), 4 * rel * (1 - rel), 0.0) * smooth((np.maximum(np.abs(v[:, 0] - cx) / hx, np.abs(v[:, 1] - cy) / hy) - .86) / .12)
    out = np.stack([(v[:, 0] - cx) / hx, (v[:, 1] - cy) / hy, np.zeros(len(v))], axis=1)
    out /= np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-9)
    np.savez_compressed(package / "weights/stool-cushion.npz", position=v.astype(np.float32), press=press.astype(np.float32), bulge=bulge.astype(np.float32),
                        bulgeDirection=out.astype(np.float32))
    return dict(target=CUSHION, targetIs="baseline object (H23 split of the restored stool part_00180, slot mat_0023): not replaced, not edited",
                file="weights/stool-cushion.npz", vertices=len(v), triangles=len(t),
                arrays=dict(position="ship cm, in the baseline object's vertex order (match by index, verify by position)", press="0..1", bulge="0..1", bulgeDirection="unit, horizontal, outward"),
                boundsMin=np.round(v.min(0), 3).tolist(), boundsMax=np.round(v.max(0), 3).tolist(),
                formula="p' = p - (0, 0, D * press * F(x, y)) + bulgeDirection * (.18 * D * bulge * Fmax); D = depth under the load in cm, F = the client's 0..1 load footprint",
                footprintTested="uniform F = 1 (worst case) and a seated footprint exp(-((x - cx) / 15)^2 - ((y - cy) / 13)^2)", centre=[round(float(cx), 3), round(float(cy), 3)],
                seatFaceZ=round(top, 3), boardTopZ=BOARD_TOP, weightedVertices=dict(press=int((press > 0).sum()), bulge=int((bulge > 0).sum())))


def backrest(read, package):
    v, t = read(BACKREST)
    a, b, c = (v[t[:, k]] for k in range(3))
    fn = -np.cross(b - a, c - a)                                                # the readback winds its triangles inward
    vn = np.zeros_like(v)
    for k in range(3):
        np.add.at(vn, t[:, k], fn)
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-9)
    lo, hi = v.min(0), v.max(0)
    z0, z1, x0, x1 = 89.1, 139.78, 160.0, 285.0                                 # the plain pad between the head end and the book niche
    border = np.minimum.reduce([v[:, 2] - z0, z1 - v[:, 2], v[:, 0] - x0, x1 - v[:, 0]])
    lean = smooth(border / 7.0) * (v[:, 1] > -286.5)                            # by position only: creases and seams move as one
    edge = smooth((93.0 - v[:, 2]) / 3.9) * (v[:, 1] > -286.0) * smooth((v[:, 0] - 196.0) / 6.0) * smooth((x1 - v[:, 0]) / 6.0) * (v[:, 2] >= z0 - .01)
    np.savez_compressed(package / "weights/backrest.npz", position=v.astype(np.float32), lean=lean.astype(np.float32), lowerEdge=edge.astype(np.float32))
    return dict(target=BACKREST, targetIs="client mesh batch_001_part_00153 (StaticMeshActor_113, mat_0017), read back by the probe: positions and triangles only, no UV, no normals",
                file="weights/backrest.npz", vertices=len(v), triangles=len(t),
                arrays=dict(position="ship cm, in the readback's vertex order (match by index, verify by position)", lean="0..1", lowerEdge="0..1"),
                boundsMin=np.round(lo, 3).tolist(), boundsMax=np.round(hi, 3).tolist(),
                formula="p' = p - (0, D * lean * F(x, z), 0) + (0, 0, E * lowerEdge); D = lean depth in cm toward the wall, E = lift of the lower front edge in cm",
                field=dict(x=[x0, x1], z=[z0, z1], seamMarginCm=7.0, note="the pad face between the head-end step and the book niche; weight 0 on the seams, the niche, the ends, top and underside"),
                weightedVertices=dict(lean=int((lean > 0).sum()), lowerEdge=int((edge > 0).sum())))


def main():
    global coll
    package = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    baseline = json.loads((package / "context/baseline.json").read_text(encoding="utf8"))
    back = json.loads((package / "context/readback.json").read_text(encoding="utf8"))
    arrays = np.load(package / "context/baseline.npz")
    readback = np.load(package / "context/readback.npz")
    by_name = {r["object"]: r for r in baseline["objects"]}

    def ctx(name):
        return arrays[by_name[name]["key"] + "_v"].astype(float), arrays[by_name[name]["key"] + "_t"]

    def read(part):
        return readback[part + "_v"].astype(float), readback[part + "_t"]

    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.collections):
        for item in list(block):
            block.remove(item)
    coll = bpy.data.collections.new(f"{TAG} | cloth under load")
    bpy.context.scene.collection.children.link(coll)
    (package / "weights").mkdir(exist_ok=True)
    measured = dict(curtain=curtain(ctx))
    towel()
    weights = dict(cushion=cushion(ctx, package), backrest=backrest(read, package))
    cur = extra["curtain"]
    np.savez_compressed(package / "weights/curtain-sway.npz", position=cur["verts"].astype(np.float32), sway=cur["weights"].astype(np.float32))
    weights["curtain"] = dict(target=cur["object"], targetIs="H22 object; the same weights are the vertex group 'sway' in the library", file="weights/curtain-sway.npz",
                              vertices=len(cur["verts"]), arrays=dict(position="ship cm, in the library object's vertex order", sway="0..1"),
                              pivot=[round(float(c), 3) for c in cur["pivot"]],
                              formula="p' = pivot + R(axis, angle * sway) * (p - pivot); axis X through the pivot = swing across the ship (in Y), axis Y = swing along the ship (in X); "
                                      "sway = ((pivotZ - z) / (pivotZ - footZ)) ^ 1.5 below the belt, 0 at and above it",
                              footZ=round(cur["foot"], 3), weightedVertices=int((cur["weights"] > 0).sum()))
    assert len({r["object"] for r in rows}) == len(rows)
    for block in (bpy.data.images, bpy.data.worlds, bpy.data.cameras, bpy.data.lights, bpy.data.brushes, bpy.data.palettes, bpy.data.linestyles):
        for item in list(block):
            block.remove(item)
    out = package / "K01-HAB-H22-cloth.blend"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True)

    names = set(by_name)
    assert not {r["object"] for r in rows} & names
    layers = {}
    for r in baseline["objects"]:
        if r["inChanges"]:
            layers.setdefault(r["finish"], set()).add(tuple(r["uvLayers"]))
    for r in rows:
        assert r["finish"] in baseline["materials"], r["finish"]
        assert (r["uvLayer"],) in layers[r["finish"]], (r["object"], layers[r["finish"]])
        for target, _ in r["rests"]:
            assert target in back["parts"] or target in names or target in {q["object"] for q in rows}, target
    delete = []
    for name, by in [(n, f"{TAG} | Sleep curtain | tied curtain") for n in OLD_CURTAIN] + [(n, f"{TAG} | Rail towel | folded towel") for n in OLD_TOWEL]:
        b = by_name[name]
        delete.append(dict(object=name, replacedBy=by, finish=b["finish"], uvLayers=b["uvLayers"], triangles=b["triangles"], boundsMin=b["boundsMin"], boundsMax=b["boundsMax"]))
    record = dict(
        ticket=TICKET, author="Claude", installed=False, library=out.name, librarySHA256=digest(out), collection=coll.name,
        frame="ship cm, +X nose, +Y starboard, Z up; the .blend stores y = -ship Y (as the baseline)",
        baseline=dict(model=baseline["source"], modelSHA256=baseline["sourceSHA256"], changesSHA256=baseline["changesSHA256"]),
        append=[r["object"] for r in rows], delete=delete,
        keep=[dict(what="H14 tie-back belt and hangers: belt back, waist tab, tab return(.001), sliding buckle, toggle, snap strap(.001-.004), track shoe(.001-.004); rail part_01316, rings part_01317-01321",
                   why="kept as they are: the new curtain is fitted to their measured faces"),
              dict(what="H18 pillowcase, duvet, fitted sheet; mattress part_00147, berth base part_00146", why="verified in H18: untouched; the curtain foot and its sway are tested against them"),
              dict(what="part_01415 rail and the H06 rail anchors", why="kept: the towel is wrapped on the bar as measured"),
              dict(what=f"{CUSHION} and the other 'H23 | Table retained' objects, H14 Dining seat rim and upholstery welt, the H23 stool additions",
                   why="the folding stool's own mesh is a restored original: not replaced, not edited; only weights and limits are delivered (weights/stool-cushion.*)"),
              dict(what="backrest part_00153", why="client mesh without UV or normals in the readback and no source in the baseline file: a replacement could not keep its material mapping; "
                                                   "only weights and limits are delivered (weights/backrest.*)"),
              dict(what="tabletop, meals, galley metal, door heads", why="out of scope by the order: no H22 object is near them")],
        measured=measured, weights=weights,
        materialMap={r["object"]: dict(finish=r["finish"], uvLayer=r["uvLayer"]) for r in rows},
        finishesNotInBaselineFile=sorted({r["finish"] for r in rows} - set(baseline["materials"])),
        changes=rows, triangles=dict(added=sum(r["triangles"] for r in rows), deleted=sum(d["triangles"] for d in delete)))
    (package / "changes-h22.json").write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print("H22 BUILD", len(rows), "objects", record["triangles"])
    for r in rows:
        print(" ", r["object"], r["triangles"], r["boundsMin"], r["boundsMax"], r["shells"])
    print(json.dumps(measured, ensure_ascii=False))
    print(json.dumps({k: v for k, v in rows[0]["cloth"].items() if k != "foldDepthFactorByRow"}), rows[0]["cloth"]["foldDepthFactorByRow"])
    print(json.dumps(rows[3]["cloth"]))
    print(json.dumps({k: v["weightedVertices"] for k, v in weights.items()}))


if __name__ == "__main__":
    main()
