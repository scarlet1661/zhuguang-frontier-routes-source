"""Rest shapes of the berth soft goods, settled under gravity against the measured mattress.

blender --python h18_sim.py -- <package dir> <stage>

stage  sheet    fitted sheet laid on the client mattress (part_00147 with its seam part_01411); no solver
       pillow   pressure-filled bag dropped on the sheet (Blender cloth, gravity -Z)
       duvet    quilt laid flat over sheet and bed base, edges left to fall (Blender cloth, gravity -Z)

Each stage writes sim/<stage>.npz (ship cm, +Y starboard) and sim/<stage>.json (settings, what it read,
how far the last frames still moved). Later stages read the earlier ones. The solver runs in metres;
everything stored is centimetres. Nothing outside the package is written.
"""
import hashlib
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# ---- measured mattress (part_00147), from context/readback.npz sections ---------------------------------------
CX, CY = 215.0, -240.0            # plan centre
HX, HY = 114.88, 55.88            # plan half extents at the widest height
RC = 18.0                         # plan corner radius at the widest height
ROLL_A, ROLL_B = 4.4, 7.1         # upper edge roll: horizontal and vertical half axes
ZT = 80.5                         # top plane at the edge roll
Z_SIDE_LOW = 66.0                 # below this the side turns in again
LOW_A, LOW_B = 3.0, 6.56
Z_HEM = 63.6                      # sheet stops just above the bed base rim (rim top 62.62)
SHEET_GAP = 0.36                  # inner skin above the mattress
SHEET_BODY = 0.16                 # cloth thickness


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def readback(package):
    data = np.load(package / "context/readback.npz")
    return lambda ident: (data[ident + "_v"].astype(float), data[ident + "_t"])


def tree_of(meshes):
    verts, tris, base = [], [], 0
    for v, t in meshes:
        verts.append(v)
        tris.append(t + base)
        base += len(v)
    verts, tris = np.concatenate(verts), np.concatenate(tris)
    return BVHTree.FromPolygons(verts.tolist(), tris.tolist(), all_triangles=True), verts, tris


# ---- sheet -----------------------------------------------------------------------------------------------------
def side_profile():
    """Polyline (arc length, outward offset from the top-flat boundary, z) from the roll start down to the hem."""
    pts = [(ROLL_A * math.sin(a), ZT - ROLL_B * (1 - math.cos(a))) for a in np.linspace(0, math.pi / 2, 40)]
    pts += [(ROLL_A, z) for z in np.linspace(ZT - ROLL_B, Z_SIDE_LOW, 12)[1:]]
    end = math.asin((Z_SIDE_LOW - Z_HEM) / LOW_B)
    pts += [(ROLL_A - LOW_A * (1 - math.cos(a)), Z_SIDE_LOW - LOW_B * math.sin(a)) for a in np.linspace(0, end, 10)[1:]]
    pts = np.array(pts)
    arc = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    return arc, pts[:, 0], pts[:, 1]


def lines(straight_half, n_straight, flat, n_flat, skirt, n_skirt):
    """Grid coordinate lines along one axis: straight middle, corner flat, then the skirt."""
    mid = np.linspace(-straight_half, straight_half, n_straight + 1)
    a = straight_half + np.linspace(0, flat, n_flat + 1)[1:]
    b = straight_half + flat + np.linspace(0, skirt, n_skirt + 1)[1:]
    pos = np.concatenate([a, b])
    return np.concatenate([-pos[::-1], mid, pos])


def pleats(seed, count=6):
    rng = np.random.default_rng(seed)
    centres = np.sort((np.arange(count) + 0.5 + rng.uniform(-0.28, 0.28, count)) / count) * (math.pi / 2)
    return [dict(at=float(c), width=float(rng.uniform(0.10, 0.15)), height=float(rng.uniform(0.22, 0.5)),
                 reach=float(rng.uniform(0.35, 0.95)), lean=float(rng.uniform(-0.12, 0.12))) for c in centres]


def stage_sheet(package):
    part = readback(package)
    tree, _, _ = tree_of([part("part_00147"), part("part_01411")])
    arc, off, zed = side_profile()
    skirt = float(arc[-1])
    flat = RC - ROLL_A
    ax, ay = HX - RC, HY - RC
    gx = lines(ax, 36, flat, 4, skirt, 24)
    gy = lines(ay, 14, flat, 4, skirt, 24)
    corner_pleats = {(sx, sy): pleats(1800 + 10 * (sx > 0) + (sy > 0)) for sx in (-1, 1) for sy in (-1, 1)}
    ny, nx = len(gy), len(gx)
    outer = np.zeros((ny, nx, 3))
    inner = np.zeros((ny, nx, 3))
    pattern = np.zeros((ny, nx, 2))
    depth = np.zeros((ny, nx))
    lift = np.zeros((ny, nx))
    missed = 0
    for j, v in enumerate(gy):
        for i, u in enumerate(gx):
            dx, dy = max(abs(u) - ax, 0.0), max(abs(v) - ay, 0.0)
            sx, sy = (1 if u >= 0 else -1), (1 if v >= 0 else -1)
            rho = max(dx, dy)
            phi = math.atan2(dy, dx) if rho > 0 else 0.0
            nx_, ny_ = sx * math.cos(phi), sy * math.sin(phi)
            base = np.array([CX + (min(abs(u), ax)) * sx, CY + (min(abs(v), ay)) * sy])
            e = max(rho - flat, 0.0)
            out = np.interp(e, arc, off)
            z = np.interp(e, arc, zed)
            radial = min(rho, flat) + out
            pos = np.array([base[0] + nx_ * radial, base[1] + ny_ * radial, z])
            # surface normal of the analytic profile
            k = min(np.searchsorted(arc, e), len(arc) - 1)
            if e <= 0:
                normal = np.array([0.0, 0.0, 1.0])
            else:
                k0 = max(k - 1, 0)
                d_out, d_z = off[k] - off[k0], zed[k] - zed[k0]
                length = math.hypot(d_out, d_z) or 1.0
                normal = np.array([nx_ * (-d_z / length), ny_ * (-d_z / length), d_out / length])
            hit = tree.ray_cast(Vector(pos + normal * 4.0), Vector(-normal), 9.0)
            if hit[0] is not None:
                pos = np.array(hit[0])
            else:                                   # glancing ray at the hem: take the closest mattress point
                missed += 1
                pos = np.array(tree.find_nearest(Vector(pos))[0])
            # gathers: rounded pleats fanning up from the elastic hem at the four corners
            rise = 0.0
            if dx > 0 and dy > 0 and e > 0:
                t = e / skirt
                for p in corner_pleats[(sx, sy)]:
                    start = 1.0 - p["reach"]
                    if t <= start:
                        continue
                    grow = (t - start) / (1.0 - start)
                    across = (phi - p["at"] - p["lean"] * (1 - t)) / (p["width"] * (0.55 + 0.45 * grow))
                    if abs(across) < 1:
                        rise += p["height"] * math.cos(across * math.pi / 2) ** 2 * (grow * grow * (3 - 2 * grow))
            # the elastic pulls the last centimetre in; long shallow scallops along the straight sides
            if e > 0 and not (dx > 0 and dy > 0):
                along = u if dy > 0 else v
                t = e / skirt
                rise += 0.11 * (0.5 + 0.5 * math.sin(along / 7.3 + 1.7 * sy)) * t * t
            outer[j, i] = pos + normal * (SHEET_GAP + SHEET_BODY + rise)
            inner[j, i] = pos + normal * SHEET_GAP
            pattern[j, i] = (base[0] + nx_ * (min(rho, flat) + e), base[1] + ny_ * (min(rho, flat) + e))
            depth[j, i] = e
            lift[j, i] = rise
    (package / "sim").mkdir(exist_ok=True)
    np.savez_compressed(package / "sim/sheet.npz", outer=outer, inner=inner, pattern=pattern, depth=depth, lift=lift)
    record = dict(stage="sheet", method="analytic rounded-box wrap, then each point ray-cast onto part_00147+part_01411 along the wrap normal",
                  grid=[ny, nx], skirtArcCm=round(skirt, 3), hemZ=Z_HEM, gapToMattressCm=SHEET_GAP, clothCm=SHEET_BODY,
                  raysMissedThenSnappedToNearest=missed, maxGatherCm=round(float(lift.max()), 3),
                  pleats={f"{'fwd' if k[0] > 0 else 'aft'}/{'inboard' if k[1] > 0 else 'wall'}": v for k, v in corner_pleats.items()},
                  inputs={"context/readback.npz": digest(package / "context/readback.npz")})
    (package / "sim/sheet.json").write_text(json.dumps(record, indent=1) + "\n", encoding="utf8")
    print("SHEET", ny, nx, "missed", missed, "bounds", outer.reshape(-1, 3).min(0).round(2), outer.reshape(-1, 3).max(0).round(2))


# ---- solver helpers --------------------------------------------------------------------------------------------
def fresh_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    scene = bpy.context.scene
    scene.gravity = (0, 0, -9.81)
    scene.render.fps = 24
    return scene


def add_mesh(name, verts_cm, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata((np.asarray(verts_cm) * 0.01).tolist(), [], [list(map(int, f)) for f in faces])
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def collider(name, verts_cm, faces, outer=0.0015, friction=40.0):
    obj = add_mesh(name, verts_cm, faces)
    obj.modifiers.new("Collision", "COLLISION")
    obj.collision.thickness_outer = outer
    obj.collision.thickness_inner = 0.01
    obj.collision.cloth_friction = friction
    obj.collision.damping = 0.3
    return obj


def grid_faces(ny, nx, offset=0, flip=False):
    faces = []
    for j in range(ny - 1):
        for i in range(nx - 1):
            a, b, c, d = j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i
            quad = (a, d, c, b) if flip else (a, b, c, d)
            faces.append(tuple(q + offset for q in quad))
    return faces


def sheet_collider(package):
    sheet = np.load(package / "sim/sheet.npz")["outer"]
    ny, nx, _ = sheet.shape
    return collider("sheet", sheet.reshape(-1, 3), grid_faces(ny, nx)), sheet


def run(obj, frames, sample=16):
    """Steps the solver; the rest shape is the mean of the last `sample` frames (the solver never stops trembling)."""
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, frames
    cloth = obj.modifiers["Cloth"]
    cloth.point_cache.frame_start, cloth.point_cache.frame_end = 1, frames
    kept = []
    for frame in range(1, frames + 1):
        scene.frame_set(frame)
        if frame > frames - 2 * sample or frame % 20 == 0:
            ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
            now = np.array([tuple(v.co) for v in ev.data.vertices]) * 100.0
            if frame > frames - 2 * sample:
                kept.append(now)
            if frame % 20 == 0:
                print("  frame", frame, now.min(0).round(1), now.max(0).round(1), flush=True)
    kept = np.array(kept)
    earlier, last = kept[:sample].mean(0), kept[sample:].mean(0)
    drift = np.linalg.norm(last - earlier, axis=1)
    tremble = np.linalg.norm(kept[sample:] - last, axis=2).max(0)
    return last, dict(frames=frames, fps=scene.render.fps, restIsMeanOfLastFrames=sample,
                      driftBetweenLastTwoWindowsCm=dict(max=round(float(drift.max()), 4), p99=round(float(np.percentile(drift, 99)), 4), mean=round(float(drift.mean()), 5)),
                      trembleAroundRestCm=dict(max=round(float(tremble.max()), 4), p99=round(float(np.percentile(tremble, 99)), 4), mean=round(float(tremble.mean()), 5)))

# ---- pillow ----------------------------------------------------------------------------------------------------
PILLOW = dict(centre=(134.1, -240.4), flat=(55.0, 85.0), cell=1.1, yawDeg=-1.6, corner=3.2,
              volume=0.034, factor=1.0, mass=0.0008, tension=22.0, compression=22.0, shear=6.0, bending=0.3,
              airDamping=7.0, grip=0.25, gripRadius=13.0, frames=220)


def stage_pillow(package):
    scene = fresh_scene()
    part = readback(package)
    _, sheet = sheet_collider(package)
    p = PILLOW
    w, l = p["flat"]
    na, nb = round(w / p["cell"]), round(l / p["cell"])
    r = p["corner"]
    yaw = math.radians(p["yawDeg"])
    sheet_tree = BVHTree.FromPolygons(sheet.reshape(-1, 3).tolist(), grid_faces(*sheet.shape[:2]))
    under = sheet_tree.ray_cast(Vector((p["centre"][0], p["centre"][1], 95.0)), Vector((0, 0, -1)), 30.0)[0].z
    mid_z = under + 0.3 + 2.2                      # the underside starts on the sheet (2.2 = start bulge)

    def place(a, b, side):
        """Flat pattern with rounded corners, lens-shaped start so the bag has volume."""
        u, v = (a / na - 0.5) * w, (b / nb - 0.5) * l
        ex, ey = max(abs(u) - (w / 2 - r), 0.0), max(abs(v) - (l / 2 - r), 0.0)
        if ex > 0 and ey > 0:                                  # squircle corner -> round corner of radius r
            rho, phi = max(ex, ey), math.atan2(ey, ex)
            u = math.copysign(w / 2 - r + rho * math.cos(phi), u)
            v = math.copysign(l / 2 - r + rho * math.sin(phi), v)
        edge = min(a, na - a, b, nb - b) / (min(na, nb) / 2)
        bulge = 2.2 * math.sin(min(edge * 3.0, 1.0) * math.pi / 2)
        x = p["centre"][0] + u * math.cos(yaw) - v * math.sin(yaw)
        y = p["centre"][1] + u * math.sin(yaw) + v * math.cos(yaw)
        return (x, y, mid_z + side * bulge), (u, v)

    index, verts, pattern, sides = {}, [], [], []
    for side in (1, -1):
        for b in range(nb + 1):
            for a in range(na + 1):
                rim = a in (0, na) or b in (0, nb)
                if rim and side == -1:
                    index[(side, a, b)] = index[(1, a, b)]
                    continue
                pos, uv = place(a, b, 0 if rim else side)
                index[(side, a, b)] = len(verts)
                verts.append(pos)
                pattern.append(uv)
                sides.append(0 if rim else side)
    faces = []
    for side in (1, -1):
        for b in range(nb):
            for a in range(na):
                quad = [index[(side, a, b)], index[(side, a + 1, b)], index[(side, a + 1, b + 1)], index[(side, a, b + 1)]]
                faces.append(quad if side == 1 else quad[::-1])
    obj = add_mesh("pillow", verts, faces)
    group = obj.vertex_groups.new(name="fill")
    pattern = np.array(pattern)
    sides = np.array(sides)
    for k, ((u, v), side) in enumerate(zip(pattern, sides)):
        group.add([k], 1.0, "REPLACE")
    # weak springs under the middle stand in for friction (the solver lets a resting bag creep)
    grip = obj.vertex_groups.new(name="grip")
    for k, ((u, v), side) in enumerate(zip(pattern, sides)):
        if side == -1 and math.hypot(u, v) < p["gripRadius"]:
            grip.add([k], p["grip"], "REPLACE")
    cloth = obj.modifiers.new("Cloth", "CLOTH")
    s = cloth.settings
    s.quality = 14
    s.mass = p["mass"]
    s.tension_stiffness, s.compression_stiffness, s.shear_stiffness, s.bending_stiffness = p["tension"], p["compression"], p["shear"], p["bending"]
    s.tension_damping = s.compression_damping = s.shear_damping = 8.0
    s.bending_damping = 0.5
    s.air_damping = p["airDamping"]
    s.vertex_group_mass = "grip"
    s.pin_stiffness = 1.0
    s.use_pressure = True
    s.uniform_pressure_force = 0.0
    s.use_pressure_volume = True
    s.target_volume = p["volume"]
    s.pressure_factor = p["factor"]
    c = cloth.collision_settings
    c.use_collision, c.distance_min, c.collision_quality, c.friction = True, 0.0012, 4, 30.0
    c.use_self_collision = False
    last, rest = run(obj, p["frames"])
    np.savez_compressed(package / "sim/pillow.npz", verts=last, pattern=pattern, side=sides,
                        index=np.array([[index[(side, a, b)] for a in range(na + 1)] for side in (1, -1) for b in range(nb + 1)]).reshape(2, nb + 1, na + 1))
    record = dict(stage="pillow", solver="Blender cloth, pressure bag, gravity -Z 9.81 m/s2, run in metres", settings=p,
                  grid=dict(na=na, nb=nb), rest=rest, boundsMin=last.min(0).round(3).tolist(), boundsMax=last.max(0).round(3).tolist(),
                  inputs={"sim/sheet.npz": digest(package / "sim/sheet.npz")}, blender=bpy.app.version_string)
    (package / "sim/pillow.json").write_text(json.dumps(record, indent=1) + "\n", encoding="utf8")
    print("PILLOW", last.min(0).round(2), last.max(0).round(2), rest)


# ---- duvet -----------------------------------------------------------------------------------------------------
TILE = 41.28                       # plaid repeat of Canvas1036 on the baseline duvet (80.91 / 1.96)
DUVET = dict(head=165.6, wall=-292.4, length=173.0, width=119.2, cells=32, corner=12.0,
             tuck=5.0, release=3.0, hold=0.18, start=81.6, mass=0.02, tension=40.0, compression=40.0, shear=20.0, bending=8.0,
             frames=170)


def duvet_pattern():
    """Pattern lines sit on the plaid: 32 cells per repeat, plaid lines of the baseline UV stay where they were."""
    d = DUVET
    cell = TILE / d["cells"]
    s0 = 247.45 + TILE * (0.5 - 2.0)              # baseline stripe at x = 185.53
    t0 = -235.74 + TILE * (0.5 - 1.0)             # baseline stripe at y = -256.38
    s_lines = s0 + cell * np.arange(math.ceil((d["head"] - s0) / cell), math.floor((d["head"] + d["length"] - s0) / cell) + 1)
    t_lines = t0 + cell * np.arange(math.ceil((d["wall"] - t0) / cell), math.floor((d["wall"] + d["width"] - t0) / cell) + 1)
    s_lines = np.concatenate([[d["head"]], s_lines[s_lines > d["head"] + 0.35 * cell]])
    t_lines = np.concatenate([[d["wall"]], t_lines[t_lines > d["wall"] + 0.35 * cell]])
    if d["head"] + d["length"] - s_lines[-1] > 0.35 * cell:
        s_lines = np.concatenate([s_lines, [d["head"] + d["length"]]])
    else:
        s_lines[-1] = d["head"] + d["length"]
    if d["wall"] + d["width"] - t_lines[-1] > 0.35 * cell:
        t_lines = np.concatenate([t_lines, [d["wall"] + d["width"]]])
    else:
        t_lines[-1] = d["wall"] + d["width"]
    S, T = np.meshgrid(s_lines, t_lines)
    # round the four pattern corners
    r = d["corner"]
    lo_s, hi_s, lo_t, hi_t = s_lines[0] + r, s_lines[-1] - r, t_lines[0] + r, t_lines[-1] - r
    ex = np.maximum(np.maximum(lo_s - S, S - hi_s), 0)
    ey = np.maximum(np.maximum(lo_t - T, T - hi_t), 0)
    both = (ex > 0) & (ey > 0)
    rho, phi = np.maximum(ex, ey), np.arctan2(ey, ex)
    S2 = np.where(both, np.where(S < lo_s, lo_s - rho * np.cos(phi), hi_s + rho * np.cos(phi)), S)
    T2 = np.where(both, np.where(T < lo_t, lo_t - rho * np.sin(phi), hi_t + rho * np.sin(phi)), T)
    return np.stack([S2, T2], -1), s_lines, t_lines


def stage_duvet(package):
    scene = fresh_scene()
    part = readback(package)
    _, sheet = sheet_collider(package)
    for ident in ("part_00146", "part_00150"):
        v, t = part(ident)
        collider(ident, v, t, outer=0.002, friction=15.0)
    d = DUVET
    pattern, s_lines, t_lines = duvet_pattern()
    nt, ns, _ = pattern.shape
    # Held parts. The wall edge is tucked between mattress and wall pad (fixed). The field lying on the bed is held
    # by weak springs standing in for the friction the solver does not model; the last centimetres before the
    # aisle and foot edges, and everything that overhangs, are free.
    sheet_tree = BVHTree.FromPolygons(sheet.reshape(-1, 3).tolist(), grid_faces(*sheet.shape[:2]))
    S, T = pattern[..., 0], pattern[..., 1]
    tuck = np.clip(1.0 - (T - d["wall"] - d["tuck"]) / 6.0, 0.0, 1.0) * np.clip((CX + HX - RC - S) / 6.0, 0.0, 1.0)
    free_edge = np.minimum((CY + HY - ROLL_A - d["release"]) - T, (CX + HX - ROLL_A - d["release"]) - S)
    hold = np.clip(free_edge / 10.0, 0.0, 1.0)
    weight = np.maximum(tuck, hold * d["hold"])
    start = np.stack([S, T, np.full(S.shape, d["start"])], -1)
    for j in range(nt):
        for i in range(ns):
            if weight[j, i] > 0:
                hit = sheet_tree.ray_cast(Vector((S[j, i], T[j, i], 95.0)), Vector((0, 0, -1)), 30.0)
                if hit[0] is None or hit[0].z < ZT - 2.5:
                    weight[j, i] = 0.0
                    continue
                start[j, i, 2] = hit[0].z + 0.32
    obj = add_mesh("duvet", start.reshape(-1, 3), grid_faces(nt, ns))
    pin = obj.vertex_groups.new(name="held")
    for k, value in enumerate(weight.reshape(-1)):
        if value > 0:
            pin.add([k], float(value), "REPLACE")
    cloth = obj.modifiers.new("Cloth", "CLOTH")
    s = cloth.settings
    s.quality = 12
    s.mass = d["mass"]
    s.tension_stiffness, s.compression_stiffness, s.shear_stiffness, s.bending_stiffness = d["tension"], d["compression"], d["shear"], d["bending"]
    s.tension_damping = s.compression_damping = s.shear_damping = 25.0
    s.bending_damping = 0.5
    s.air_damping = 1.5
    s.vertex_group_mass = "held"
    s.pin_stiffness = 1.0
    c = cloth.collision_settings
    c.use_collision, c.distance_min, c.collision_quality, c.friction = True, 0.0015, 4, 15.0
    c.use_self_collision = False
    last, rest = run(obj, d["frames"])
    np.savez_compressed(package / "sim/duvet.npz", verts=last.reshape(nt, ns, 3), pattern=pattern, s_lines=s_lines, t_lines=t_lines, held=weight)
    record = dict(stage="duvet", solver="Blender cloth, gravity -Z 9.81 m/s2, run in metres; colliders: sheet outer skin, part_00146, part_00150",
                  settings=d, grid=[nt, ns], cellCm=round(TILE / d["cells"], 4), rest=rest,
                  boundsMin=last.min(0).round(3).tolist(), boundsMax=last.max(0).round(3).tolist(),
                  inputs={"sim/sheet.npz": digest(package / "sim/sheet.npz"), "context/readback.npz": digest(package / "context/readback.npz")},
                  blender=bpy.app.version_string)
    (package / "sim/duvet.json").write_text(json.dumps(record, indent=1) + "\n", encoding="utf8")
    print("DUVET", nt, ns, last.min(0).round(2), last.max(0).round(2), rest)


if __name__ == "__main__":
    rest_args = sys.argv[sys.argv.index("--") + 1:]
    target = Path(rest_args[0]).resolve()
    {"sheet": stage_sheet, "pillow": stage_pillow, "duvet": stage_duvet}[rest_args[1]](target)
