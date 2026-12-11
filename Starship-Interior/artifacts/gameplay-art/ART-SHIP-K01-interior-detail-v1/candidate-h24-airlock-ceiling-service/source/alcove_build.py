"""Builds the three H24 airlock-alcove ceiling libraries: detector hatch, nozzle hatch, perimeter closure.

blender <baseline .blend> --background --python alcove_build.py -- <package dir>      (the baseline is read, never saved)

Ship cm, +X nose, +Y starboard, Z up; the libraries store y = -ship Y, as the baseline does.
No factory part, lamp, client light or door is moved or edited. Each library is one group that can be mounted on its
own; what a group removes from the baseline (two earlier H02 add-ons) is listed in its changes file.
Also writes context/baseline.npz (+ .json): the neighbours, for alcove_check.py.
"""
import hashlib
import json
import math
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bmesh
import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
import numpy as np

TICKET, TAG = "ZG-K01-HAB-H24-AIRLOCK-CEILING-SERVICE", "H24"
SHARP = 0.61                                                # smooth shading, edges sharper than 35 degrees kept sharp
UV_CM = 32.0                                                # box projection, 1 unit = 32 cm
MITRE = 0.02

# ---- what the design stands on (read from the baseline and asserted in main)
CEILING = dict(part="part_02259 | Ceiling_n01173_alcove", z=276.0, x=(-125.0, 125.0), y=(240.0, 322.0))
SOFFIT = dict(part="part_02343 | Soffit_n01173_alcove", front=242.0, side=123.0)
HEADER = dict(part="part_01148 | HabitatMesh_1173", face=307.5, half=110.0, flatHalf=108.8, underside=267.5)   # its upright edges are rounded: the forward face is flat to X +-108.8
COVER = dict(part="H02 | ceiling | airlock alcove service cover", x=(-22.0, 22.0), y=(267.0, 299.0))
OLD = dict(detector="H02 | ceiling | smoke detector airlock alcove", nozzle="H02 | ceiling | suppression nozzle airlock alcove")
AXIS = dict(detector=(-60.0, 283.0), nozzle=(60.0, 283.0))  # the old parts' axes: kept
# ---- hatch (the same on both sides, the centre cover's 44 x 32 outline)
Z0 = CEILING["z"]
HATCH = dict(halfX=22.0, y=(267.0, 299.0), bar=2.5, frameDrop=0.55, frameBevel=0.10,
             gasket=(0.15, 0.85), gasketDrop=0.80,          # under the frame bars: from 0.15 to 0.85 cm outside the opening, down to Z0 - 0.80
             overlap=1.0, doorThick=0.30, doorBevel=0.10,   # the door laps 1.0 cm under the frame bars and sits on the gasket
             hingeY=297.8, hingeZ=275.0, hingeR=0.24, hingeAt=(-12.0, 12.0), swingDeg=90.0,
             turns=[(-14.0, 269.9), (0.0, 269.9), (14.0, 269.9), (-19.3, 283.0), (19.3, 283.0)])   # quarter-turns: x from the hatch centre, ship y
DOOR_TOP = Z0 - HATCH["gasketDrop"]                         # 275.20
DOOR_FACE = DOOR_TOP - HATCH["doorThick"]                   # 274.90
FIN = dict(n=16, r=(4.02, 5.10), thick=0.14)
HOLE_R = 4.5                                                # the nozzle hatch door's hole: wider than the guard (6.8 cm across)
rows, colls = {}, {}


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


class Solid:
    def __init__(self):
        self.verts, self.faces = [], []

    def prism(self, a, b, flat):
        """a, b: the same outline at the two ends (3D points, same order); flat: that outline in 2D, for the end caps."""
        n, base = len(a), len(self.verts)
        self.verts += [tuple(map(float, p)) for p in a] + [tuple(map(float, p)) for p in b]
        for i in range(n):
            j = (i + 1) % n
            self.faces.append((base + i, base + j, base + n + j, base + n + i))
        tris = tessellate_polygon([[Vector((float(u), float(v), 0.0)) for u, v in flat]])
        assert len(tris) == n - 2, "cap fill"
        for t in tris:
            self.faces.append(tuple(base + i for i in t))
            self.faces.append(tuple(base + n + i for i in t)[::-1])
        return self

    def box(self, lo, hi):
        flat = [(lo[1], lo[2]), (hi[1], lo[2]), (hi[1], hi[2]), (lo[1], hi[2])]
        return self.prism([(lo[0], u, v) for u, v in flat], [(hi[0], u, v) for u, v in flat], flat)

    def revolve(self, cx, cy, loop, n, a0=0.0, a1=360.0):
        """Ring solid: closed convex (r, z) loop about the vertical axis through (cx, cy); a part turn gets flat ends."""
        base, m = len(self.verts), len(loop)
        whole = abs(a1 - a0 - 360.0) < 1e-9
        steps = n if whole else n + 1
        for k in range(steps):
            t = math.radians(a0 + (a1 - a0) * k / n)
            self.verts += [(cx + r * math.cos(t), cy + r * math.sin(t), z) for r, z in loop]
        for k in range(n):
            q = (k + 1) % steps
            for i in range(m):
                j = (i + 1) % m
                self.faces.append((base + k * m + i, base + k * m + j, base + q * m + j, base + q * m + i))
        if not whole:
            self.faces.append(tuple(base + i for i in range(m))[::-1])
            self.faces.append(tuple(base + n * m + i for i in range(m)))
        return self

    def lathe(self, cx, cy, profile, n, turn=0.0):
        """Capped solid of revolution: open (z, r) profile, a flat disc closes each end."""
        base, m = len(self.verts), len(profile)
        for z, r in profile:
            self.verts += [(cx + r * math.cos(turn + 2 * math.pi * k / n), cy + r * math.sin(turn + 2 * math.pi * k / n), z) for k in range(n)]
        for i in range(m - 1):
            for k in range(n):
                q = (k + 1) % n
                self.faces.append((base + i * n + k, base + i * n + q, base + (i + 1) * n + q, base + (i + 1) * n + k))
        self.faces.append(tuple(base + k for k in range(n))[::-1])
        self.faces.append(tuple(base + (m - 1) * n + k for k in range(n)))
        return self

    def stack(self, rings):
        """Closed solid from loops of equal length joined in order; the first and last loops are capped (convex loops)."""
        base, n = len(self.verts), len(rings[0])
        for ring in rings:
            self.verts += [tuple(map(float, p)) for p in ring]
        for i in range(len(rings) - 1):
            for k in range(n):
                q = (k + 1) % n
                self.faces.append((base + i * n + k, base + i * n + q, base + (i + 1) * n + q, base + (i + 1) * n + k))
        self.faces.append(tuple(base + k for k in range(n))[::-1])
        self.faces.append(tuple(base + (len(rings) - 1) * n + k for k in range(n)))
        return self

    def pan(self, x0, x1, y0, y1, z_top, z_face, bevel):
        """Rectangular door: flat top, returned edge, bevelled lower arris."""
        rect = lambda d, z: [(x0 + d, y0 + d, z), (x1 - d, y0 + d, z), (x1 - d, y1 - d, z), (x0 + d, y1 - d, z)]
        return self.stack([rect(bevel, z_face), rect(0.0, z_face + bevel), rect(0.0, z_top)])

    def holed_pan(self, x0, x1, y0, y1, z_top, z_face, bevel, cx, cy, r, per_side=8):
        """The same door with a round hole through it."""
        base = len(self.verts)
        outline = []
        corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        for k in range(4):
            a, b = corners[k], corners[(k + 1) % 4]
            outline += [(a[0] + (b[0] - a[0]) * i / per_side, a[1] + (b[1] - a[1]) * i / per_side) for i in range(per_side)]
        n = len(outline)
        inset = []
        for x, y in outline:
            inset.append((min(max(x, x0 + bevel), x1 - bevel), min(max(y, y0 + bevel), y1 - bevel)))
        circle = []
        for x, y in outline:
            t = math.atan2(y - cy, x - cx)
            circle.append((cx + r * math.cos(t), cy + r * math.sin(t)))
        loops = [[(x, y, z_face) for x, y in circle], [(x, y, z_face) for x, y in inset], [(x, y, z_face + bevel) for x, y in outline],
                 [(x, y, z_top) for x, y in outline], [(x, y, z_top) for x, y in circle]]
        for loop in loops:
            self.verts += loop
        for i in range(len(loops)):
            j = (i + 1) % len(loops)
            for k in range(n):
                q = (k + 1) % n
                self.faces.append((base + i * n + k, base + i * n + q, base + j * n + q, base + j * n + k))
        return self

    def bar(self, p0, p1, w, up):
        """Square bar of side w from p0 to p1; 'up' picks the roll."""
        p0, p1, up = Vector(p0), Vector(p1), Vector(up)
        d = (p1 - p0).normalized()
        s = d.cross(up).normalized()
        t = s.cross(d).normalized()
        flat = [(-w / 2, -w / 2), (w / 2, -w / 2), (w / 2, w / 2), (-w / 2, w / 2)]
        return self.prism([p0 + s * u + t * v for u, v in flat], [p1 + s * u + t * v for u, v in flat], flat)

    def rod_x(self, x0, x1, y, z, r, n=12):
        flat = [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n)) for k in range(n)]
        return self.prism([(x0, y + u, z + v) for u, v in flat], [(x1, y + u, z + v) for u, v in flat], flat)


def mitred(rect, z, profile, sides="SNWE"):
    """Mitred lengths of one section round a rectangle: o = cm outward from the rectangle's edge, dz = cm from z."""
    x0, x1, y0, y1 = rect
    out = Solid()
    for side in sides:
        a, b = [], []
        for o, dz in profile:
            if side in "SN":
                y = y0 - o if side == "S" else y1 + o
                a.append((x0 - o + MITRE, y, z + dz))
                b.append((x1 + o - MITRE, y, z + dz))
            else:
                x = x0 - o if side == "W" else x1 + o
                a.append((x, y0 - o + MITRE, z + dz))
                b.append((x, y1 + o - MITRE, z + dz))
        out.prism(a, b, profile)
    return out


def emit(group, zone, label, mat, shells, more):
    verts = np.array(shells.verts, dtype=float)
    mesh = bpy.data.meshes.new(label)
    mesh.from_pydata(verts.tolist(), [], shells.faces)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()
    assert bm.calc_volume(signed=True) > 0 and all(e.is_manifold for e in bm.edges), label
    assert not [f for f in bm.faces if f.calc_area() < 1e-10], label
    volume = bm.calc_volume(signed=True)
    for v in bm.verts:
        v.co.y *= -1
    bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(bpy.data.materials.get("blank " + mat) or bpy.data.materials.new("blank " + mat))
    mesh.update()
    for poly in mesh.polygons:
        poly.use_smooth = True
    mesh.set_sharp_from_angle(angle=SHARP)
    layer = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        drop = int(np.argmax(np.abs(poly.normal)))
        keep = [k for k in range(3) if k != drop]
        for li in poly.loop_indices:
            co = mesh.vertices[mesh.loops[li].vertex_index].co
            layer.data[li].uv = (co[keep[0]] / UV_CM, co[keep[1]] / UV_CM)
    obj = bpy.data.objects.new(f"{TAG} | {zone} | {label}", mesh)
    colls[group].objects.link(obj)
    obj["h24_ticket"] = TICKET
    row = dict(object=obj.name, action="add", group=group, zone=zone, finish=mat, materialSlots=[mat], uvLayer="UVMap", origin=[0.0, 0.0, 0.0], vertices=len(mesh.vertices),
               triangles=sum(len(p.vertices) - 2 for p in mesh.polygons), shapeKeys=0, shading="smooth, edges over 35 degrees sharp",
               sharpEdges=sum(1 for e in mesh.edges if e.use_edge_sharp), edges=len(mesh.edges), volumeCm3=round(volume, 3),
               boundsMin=np.round(verts.min(0), 4).tolist(), boundsMax=np.round(verts.max(0), 4).tolist(), motion="none: fixed to the alcove ceiling")
    row.update(more)
    rows[group].append(row)
    return obj


def ship(obj):
    return np.array([tuple(obj.matrix_world @ v.co) for v in obj.data.vertices]) * [1, -1, 1]


def context(package, base_rows, retire):
    lo, hi = [-128.0, 238.0, 240.0], [128.0, 324.0, 282.0]
    out, index = {}, []
    for i, obj in enumerate(sorted(bpy.data.objects, key=lambda o: o.name)):
        if obj.type != "MESH" or not len(obj.data.vertices) or obj.name.startswith("keep-out"):
            continue
        v = ship(obj)
        if (v.max(0) < lo).any() or (v.min(0) > hi).any() or (v.max(0) - v.min(0)).max() > 600:
            continue
        obj.data.calc_loop_triangles()
        key = f"o{i}"
        out[key + "_v"] = v.astype(np.float64)
        out[key + "_t"] = np.array([tuple(t.vertices) for t in obj.data.loop_triangles], dtype=np.int32)
        index.append(dict(object=obj.name, key=key, inChanges=obj.name in base_rows, retired=obj.name.split(" | ")[0] in retire, triangles=len(obj.data.loop_triangles),
                          boundsMin=np.round(v.min(0), 4).tolist(), boundsMax=np.round(v.max(0), 4).tolist()))
    (package / "context").mkdir(exist_ok=True)
    np.savez_compressed(package / "context/baseline.npz", **out)
    return dict(box=dict(lo=lo, hi=hi), leftOut="keep-out boxes; hull and pressure liner (longer than 600 cm)", objects=index)


def info(name, base_rows):
    obj, v = bpy.data.objects[name], ship(bpy.data.objects[name])
    row = base_rows.get(name, {})
    return dict(object=name, zone=row.get("zone"), finish=row.get("finish"), finishTriangles=row.get("finishTriangles"), support=row.get("support"),
                triangles=sum(len(p.vertices) - 2 for p in obj.data.polygons), boundsMin=np.round(v.min(0), 4).tolist(), boundsMax=np.round(v.max(0), 4).tolist())


def hatch(group, zone, cx, hole=None):
    """Frame, gasket, door, hinges and quarter-turns of one side hatch centred on x = cx. Returns the names that swing."""
    h = HATCH
    y0, y1 = h["y"]
    opening = (cx - h["halfX"] + h["bar"], cx + h["halfX"] - h["bar"], y0 + h["bar"], y1 - h["bar"])
    side = "port" if cx < 0 else "starboard"
    d, b = h["frameDrop"], h["frameBevel"]
    emit(group, zone, f"hatch frame, {side}", "mat_0233", mitred(opening, Z0, [(0.0, 0.0), (h["bar"], 0.0), (h["bar"], -d + b), (h["bar"] - b, -d), (0.0, -d)]), dict(
        support=CEILING["part"], contact=f"top on the alcove ceiling's underside Z {Z0} (gap 0)", replaces=None, shells=4,
        purpose=f"fixed surround, four mitred bars 2.5 x 0.55 cm, the outline of the centre service cover (44 x 32); the ceiling slab itself is not cut, as under the centre cover"))
    g0, g1 = h["gasket"]
    emit(group, zone, f"hatch gasket, {side}", "mat_0027", mitred(opening, Z0, [(g0, -d), (g1, -d), (g1, -h["gasketDrop"]), (g0, -h["gasketDrop"])]), dict(
        support=f"{TAG} | {zone} | hatch frame, {side}", contact=f"top on the frame bars' underside Z {Z0 - d} (gap 0)", replaces=None, shells=4,
        purpose="compression seal the door closes on, 0.7 x 0.25 cm: the dark line between frame and door"))
    dx0, dx1, dy0, dy1 = opening[0] - h["overlap"], opening[1] + h["overlap"], opening[2] - h["overlap"], opening[3] + h["overlap"]
    door = Solid().pan(dx0, dx1, dy0, dy1, DOOR_TOP, DOOR_FACE, h["doorBevel"]) if hole is None else Solid().holed_pan(dx0, dx1, dy0, dy1, DOOR_TOP, DOOR_FACE, h["doorBevel"], hole[0], hole[1], HOLE_R)
    swing = dict(motion=f"swings down with the {side} hatch door", hinge=dict(axisPoint=[cx, h["hingeY"], h["hingeZ"]], axisDirection=[1, 0, 0], openDeg=h["swingDeg"],
                                                                         sense="free edge (toward the aisle, low Y) drops; at 90 degrees the door hangs below the hinge line with its outer face toward the airlock door"))
    emit(group, zone, f"hatch door, {side}", "mat_0232", door, dict(
        support=f"{TAG} | {zone} | hatch gasket, {side}", contact=f"top on the gasket Z {DOOR_TOP} (gap 0), lapping {h['overlap']} cm under the frame bars", replaces=None, shells=1,
        purpose="lap-over access door 41 x 29 cm, a shallow pan with a returned edge, 0.5 cm proud of the frame; hinged on the airlock-door side, held by five quarter-turns"
                + ("" if hole is None else f"; a {2 * HOLE_R:g} cm hole lets it swing down past the fixed nozzle and guard"), **swing))
    fixed, moving = Solid(), Solid()
    for off in h["hingeAt"]:
        x = cx + off
        fixed.rod_x(x - 0.7, x + 0.7, h["hingeY"], h["hingeZ"], h["hingeR"])
        fixed.box((x - 0.7, h["hingeY"] - 0.1, h["hingeZ"]), (x + 0.7, h["hingeY"] + 0.3, Z0 - d - 0.06))
        fixed.box((x - 1.6, h["hingeY"] - 0.1, Z0 - d - 0.06), (x + 1.6, h["hingeY"] + 1.0, Z0 - d))
        for s in (-1, 1):
            a, c = x + s * 0.75, x + s * 1.55
            moving.rod_x(min(a, c), max(a, c), h["hingeY"], h["hingeZ"], h["hingeR"])
            moving.box((min(a, c), dy1 + 0.01, DOOR_FACE - 0.08), (max(a, c), h["hingeY"], h["hingeZ"]))
        moving.box((x - 1.6, dy1 - 1.3, DOOR_FACE - 0.08), (x + 1.6, dy1 + 0.01, DOOR_FACE))
    emit(group, zone, f"hinge, frame halves, {side}", "mat_0081", fixed, dict(
        support=f"{TAG} | {zone} | hatch frame, {side}", contact=f"leaves on the frame bar's underside Z {Z0 - d} (gap 0)", replaces=None, shells=6,
        purpose="two hinges: the fixed centre knuckle and its leaf on the frame's airlock-door-side bar"))
    emit(group, zone, f"hinge, door halves, {side}", "mat_0081", moving, dict(
        support=f"{TAG} | {zone} | hatch door, {side}", contact=f"leaves on the door's face Z {DOOR_FACE} (gap 0); knuckles 0.05 cm from the fixed knuckle each side", replaces=None, shells=10,
        purpose="the door's outer knuckles and leaves", **swing))
    turns = Solid()
    for tx, ty in h["turns"]:
        turns.lathe(cx + tx, ty, [(DOOR_FACE, 0.55), (DOOR_FACE - 0.10, 0.55), (DOOR_FACE - 0.14, 0.50)], 12)
        along = (0.45, 0.09) if abs(tx) < 19 else (0.09, 0.45)
        turns.box((cx + tx - along[0], ty - along[1], DOOR_FACE - 0.26), (cx + tx + along[0], ty + along[1], DOOR_FACE - 0.13))
    emit(group, zone, f"quarter-turns, {side}", "mat_0081", turns, dict(
        support=f"{TAG} | {zone} | hatch door, {side}", contact=f"heads on the door's face Z {DOOR_FACE} (gap 0), over the frame bars", replaces=None, shells=10,
        purpose="five wing-head quarter-turn fasteners into the frame bars: three on the free edge, one at each end", **swing))
    return swing


def main():
    package = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    source = Path(bpy.data.filepath)
    base_hash, changes_hash = digest(source), digest(source.with_name("changes.json"))
    base = json.loads(source.with_name("changes.json").read_bytes())
    base_rows = {r["object"]: r for r in base["changes"]}
    ctx = context(package, base_rows, set(base["retire"]))
    ctx.update(source=source.name, sourceSHA256=base_hash)
    (package / "context/baseline.json").write_text(json.dumps(ctx, ensure_ascii=False, indent=1) + "\n", encoding="utf8")

    # ---- stop if the baseline is not what was measured
    v = ship(bpy.data.objects[CEILING["part"]])
    assert abs(v[:, 2].min() - Z0) < 1e-3 and abs(v[:, 0].min() - CEILING["x"][0]) < 1e-3 and abs(v[:, 1].max() - CEILING["y"][1]) < 1e-3, "alcove ceiling"
    v = ship(bpy.data.objects[SOFFIT["part"]])
    xs, ys = sorted(set(np.round(np.abs(v[:, 0]), 3))), sorted(set(np.round(v[:, 1], 3)))
    assert SOFFIT["side"] in xs and SOFFIT["front"] in ys, "soffit inner faces"
    v = ship(bpy.data.objects[HEADER["part"]])
    assert abs(v[:, 1].min() - HEADER["face"]) < 1e-3 and abs(v[:, 0].max() - HEADER["half"]) < 1e-3 and abs(v[:, 2].min() - HEADER["underside"]) < 1e-3, "door header"
    v = ship(bpy.data.objects[COVER["part"]])
    assert np.abs(v.min(0)[:2] - [COVER["x"][0], COVER["y"][0]]).max() < 1e-3 and np.abs(v.max(0)[:2] - [COVER["x"][1], COVER["y"][1]]).max() < 1e-3, "centre cover"
    for key, name in OLD.items():
        v = ship(bpy.data.objects[name])
        assert np.abs((v.min(0) + v.max(0))[:2] / 2 - AXIS[key]).max() < 1e-2 and abs(v[:, 2].max() - Z0) < 1e-3, name
    originals = {n: info(n, base_rows) for n in OLD.values()}
    for name in ("mat_0233", "mat_0232", "mat_0027", "mat_0081", "mat_0033"):
        assert bpy.data.materials.get(name) is not None, name

    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for block in (bpy.data.collections, bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.worlds, bpy.data.cameras, bpy.data.lights, bpy.data.node_groups, bpy.data.actions, bpy.data.texts):
        for item in list(block):
            block.remove(item)
    groups = {"detector": "detector hatch", "nozzle": "nozzle hatch", "closure": "perimeter closure"}
    for g, title in groups.items():
        colls[g] = bpy.data.collections.new(f"{TAG} | {title}")
        bpy.context.scene.collection.children.link(colls[g])
        rows[g] = []

    # ---- port side: hatch with the smoke detector on its door
    zone = "Alcove detector"
    cx, cy = AXIS["detector"]
    swing = hatch("detector", zone, cx)
    f = DOOR_FACE
    base_z, inlet_z, low = f - 0.55, f - 1.75, f - 2.75
    back = Solid().lathe(cx, cy, [(f, 5.6), (f - 0.45, 5.6), (f - 0.55, 5.5)], 64)
    back.box((cx - 0.55, cy - 6.15, f - 0.40), (cx + 0.55, cy - 5.45, f))
    emit("detector", zone, "detector back base", "mat_0233", back, dict(
        support=f"{TAG} | {zone} | hatch door, port", contact=f"back on the door's face Z {f} (gap 0)", replaces=OLD["detector"], shells=2,
        purpose="screwed-on back base 11.2 cm across, 0.55 cm deep, with the bayonet's release tab on the aisle side: the head twists off it, the base and its wiring stay on the door", **swing))
    emit("detector", zone, "detector inlet screen", "mat_0027", Solid().lathe(cx, cy, [(base_z - 0.01, 4.0), (inlet_z + 0.01, 4.0)], 48), dict(
        support=f"{TAG} | {zone} | detector back base", contact="0.01 cm under the base and over the cap", replaces=None, shells=1,
        purpose="dark insect screen round the sensing chamber, 8 cm across: what is seen through the inlet all the way round", **swing))
    fins = Solid()
    for k in range(FIN["n"]):
        t = 2 * math.pi * (k + 0.5) / FIN["n"]
        c, s = math.cos(t), math.sin(t)
        r0, r1, w = FIN["r"][0], FIN["r"][1], FIN["thick"] / 2
        flat = [(r0, -w), (r1, -w), (r1, w), (r0, w)]
        pts = lambda z: [(cx + r * c - u * s, cy + r * s + u * c, z) for r, u in flat]
        fins.prism(pts(base_z - 0.01), pts(inlet_z + 0.01), flat)
    emit("detector", zone, "detector inlet fins", "mat_0232", fins, dict(
        support=f"{TAG} | {zone} | detector back base", contact="0.01 cm under the base and over the cap; 0.02 cm outside the screen", replaces=None, shells=FIN["n"],
        purpose="sixteen radial fins carrying the cap: between them a 1.2 cm high inlet open all round (clear slot about 1.9 cm wide at the rim), so smoke drifting along the ceiling enters from any side", **swing))
    emit("detector", zone, "detector cap", "mat_0232", Solid().lathe(cx, cy, [(inlet_z, 5.2), (inlet_z - 0.30, 5.2), (inlet_z - 0.52, 5.0), (inlet_z - 0.75, 4.6), (low + 0.06, 3.6), (low, 3.4)], 64), dict(
        support=f"{TAG} | {zone} | detector inlet fins", contact=f"top on the fins' lower ends Z {round(inlet_z, 2)} (0.01 cm)", replaces=None, shells=1,
        purpose="closed cap under the chamber, 10.4 cm across, coned to a 6.8 cm flat; lowest point of the detector", **swing))
    emit("detector", zone, "detector indicator", "mat_0033", Solid().lathe(cx, cy - 2.4, [(low, 0.30), (low - 0.08, 0.30), (low - 0.10, 0.22)], 12), dict(
        support=f"{TAG} | {zone} | detector cap", contact=f"on the cap's flat Z {round(low, 2)} (gap 0), 2.4 cm toward the aisle", replaces=None, shells=1,
        purpose="status lens, 0.6 cm, amber phenolic: an unlit part, not an emissive", **swing))

    # ---- starboard side: hatch with a hole, the nozzle and its guard fixed to the ceiling through it
    zone = "Alcove nozzle"
    cx, cy = AXIS["nozzle"]
    swing = hatch("nozzle", zone, cx, hole=(cx, cy))
    emit("nozzle", zone, "nozzle drop boss", "mat_0233", Solid().lathe(cx, cy, [(Z0, 1.6), (274.22, 1.6), (274.20, 1.58)], 24), dict(
        support=CEILING["part"], contact=f"top on the alcove ceiling's underside Z {Z0} (gap 0); passes through the door's hole with {HOLE_R - 1.6:g} cm all round", replaces=OLD["nozzle"], shells=1,
        purpose="threaded drop boss, 3.2 cm across: carries the nozzle and the guard on the ceiling, not on the door"))
    noz = Solid().lathe(cx, cy, [(274.20, 1.5), (273.70, 1.5)], 6)
    noz.lathe(cx, cy, [(273.70, 0.9), (272.90, 0.9)], 24)
    noz.lathe(cx, cy, [(272.90, 1.9), (272.74, 1.9), (272.70, 1.86)], 24)
    noz.lathe(cx, cy, [(272.70, 0.5), (272.50, 0.3)], 24)
    emit("nozzle", zone, "nozzle", "mat_0081", noz, dict(
        support=f"{TAG} | {zone} | nozzle drop boss", contact="hexagon on the boss's end Z 274.2 (gap 0)", replaces=None, shells=4,
        purpose="suppression nozzle: 3 cm hexagon, 1.8 cm body, 3.8 cm deflector disc with the orifice tip below it"))
    guard = Solid().revolve(cx, cy, [(1.62, 274.60), (2.5, 274.60), (2.5, 274.25), (1.62, 274.25)], 32)
    for k in range(6):
        t = math.radians(30 + 60 * k)
        at = lambda r, z: (cx + r * math.cos(t), cy + r * math.sin(t), z)
        tang = (-math.sin(t), math.cos(t), 0.0)
        guard.bar(at(2.40, 274.42), at(3.30, 273.90), 0.2, tang)
        guard.bar(at(3.30, 274.00), at(3.30, 272.10), 0.2, tang)
        guard.bar(at(3.30, 272.20), at(1.30, 271.72), 0.2, tang)
    guard.revolve(cx, cy, [(3.21, 273.14), (3.39, 273.14), (3.39, 272.96), (3.21, 272.96)], 48)
    guard.revolve(cx, cy, [(1.19, 271.83), (1.41, 271.83), (1.41, 271.61), (1.19, 271.61)], 32)
    emit("nozzle", zone, "nozzle guard", "mat_0081", guard, dict(
        support=f"{TAG} | {zone} | nozzle drop boss", contact="clamp collar round the boss (0.02 cm), under the rose", replaces=None, shells=21,
        purpose="wire guard: clamp collar on the boss, six 0.2 cm wires, a girth ring and a foot ring; 6.8 cm across, 4.4 cm below the ceiling; open below the deflector so the spray is not blocked"))
    rose = Solid()
    loop = [(1.75, f), (5.6, f), (5.6, f - 0.16), (5.52, f - 0.24), (1.75, f - 0.24)]
    rose.revolve(cx, cy, loop, 28, 2.0, 178.0)
    rose.revolve(cx, cy, loop, 28, 182.0, 358.0)
    for sgn in (-1, 1):
        rose.lathe(cx, cy + sgn * 5.05, [(f - 0.24, 0.32), (f - 0.31, 0.32), (f - 0.34, 0.27)], 12)
    emit("nozzle", zone, "nozzle rose, two halves", "mat_0081", rose, dict(
        support=f"{TAG} | {zone} | hatch door, starboard", contact=f"on the door's face Z {f} (gap 0), covering the hole; 0.15 cm round the boss, 0.06 cm above the guard's collar", replaces=None, shells=4,
        purpose="split cover ring 11.2 cm across, one screw each half: taken off sideways before the door is opened, so the door's hole can pass the guard", removeBeforeOpening=True,
        motion="taken off before the starboard hatch door is opened; does not swing with it"))

    # ---- closure: a scribed angle where the alcove ceiling meets the soffit walls and the door header
    zone = "Alcove closure"
    prof = [(0.0, 0.0), (1.2, 0.0), (1.2, -0.18), (0.18, -1.2), (0.0, -1.2)]
    xs, yf, ya, yh, hh = SOFFIT["side"], SOFFIT["front"], CEILING["y"][1] - 0.4, HEADER["face"], HEADER["flatHalf"]
    trim = Solid()
    trim.prism([(-xs + o + MITRE, yf + o, Z0 + dz) for o, dz in prof], [(xs - o - MITRE, yf + o, Z0 + dz) for o, dz in prof], prof)
    for sgn in (-1, 1):
        trim.prism([(sgn * (xs - o), yf + o + MITRE, Z0 + dz) for o, dz in prof], [(sgn * (xs - o), ya, Z0 + dz) for o, dz in prof], prof)
    emit("closure", zone, "ceiling angle, soffit walls", "mat_0233", trim, dict(
        support=SOFFIT["part"], contact=f"backs on the soffit's inner faces Y {yf} and X +-{xs}, tops on the ceiling's underside Z {Z0} (gap 0); mitred at the two forward corners", replaces=None, shells=3,
        purpose="1.2 x 1.2 cm scribed angle with a chamfered face along the three soffit walls: closes the bare butt joint between ceiling slab and wall"))
    head = Solid().prism([(-hh, yh - o, Z0 + dz) for o, dz in prof], [(hh, yh - o, Z0 + dz) for o, dz in prof], prof)
    emit("closure", zone, "ceiling angle, door header", "mat_0233", head, dict(
        support=HEADER["part"], contact=f"back on the header's forward face Y {yh}, top on the ceiling's underside Z {Z0} (gap 0); square ends where the header's flat face ends, X +-{hh} (its upright edges are rounded beyond that)", replaces=None, shells=1,
        purpose="the same angle where the ceiling meets the door header"))

    for mat in list(bpy.data.materials):
        assert mat.name.startswith("blank "), mat.name
        mat.name = mat.name[6:]
    bpy.context.preferences.filepaths.save_version = 0
    files = {"detector": "K01-HAB-H24-alcove-detector-hatch.blend", "nozzle": "K01-HAB-H24-alcove-nozzle-hatch.blend", "closure": "K01-HAB-H24-alcove-closure.blend"}
    removes = {"detector": [OLD["detector"]], "nozzle": [OLD["nozzle"]], "closure": []}
    summary = {}
    for g, name in files.items():
        out = package / name
        bpy.data.libraries.write(str(out), {colls[g]}, compress=True)
        delete = [dict(originals[n], replacedBy=[r["object"] for r in rows[g] if r.get("replaces") == n]) for n in removes[g]]
        record = dict(
            ticket=TICKET, author="Claude", installed=False, clientVerified=False, group=g, library=name, librarySHA256=digest(out), collection=colls[g].name,
            frame="ship cm, +X nose, +Y starboard, Z up; the .blend stores y = -ship Y (as the baseline)",
            baseline=dict(model=source.name, modelSHA256=base_hash, changesSHA256=changes_hash),
            standsAlone="this group needs neither of the other two; mount or leave out each group as a whole",
            undo="leave the library out and keep the objects listed under delete",
            append=[r["object"] for r in rows[g]], delete=delete,
            materialMap={r["object"]: dict(finish=r["finish"], uvLayer=r["uvLayer"], zone=r["zone"]) for r in rows[g]},
            finishes=sorted({r["finish"] for r in rows[g]}), newFinishes=[],
            uvNote=f"box projection, 1 unit = {UV_CM:g} cm, one layer per object named UVMap",
            changes=rows[g], triangles=dict(added=sum(r["triangles"] for r in rows[g]), deleted=sum(d["triangles"] for d in delete)),
            boundsMin=np.min([r["boundsMin"] for r in rows[g]], 0).tolist(), boundsMax=np.max([r["boundsMax"] for r in rows[g]], 0).tolist())
        if g in ("detector", "nozzle"):
            h = HATCH
            record["hatch"] = dict(centre=[AXIS[g][0], sum(h["y"]) / 2], outline=dict(x=[AXIS[g][0] - h["halfX"], AXIS[g][0] + h["halfX"]], y=list(h["y"])), frameUndersideZ=Z0 - h["frameDrop"],
                                   doorTopZ=DOOR_TOP, doorFaceZ=DOOR_FACE, hinge=dict(axisPoint=[AXIS[g][0], h["hingeY"], h["hingeZ"]], axisDirection=[1, 0, 0], openDeg=h["swingDeg"]),
                                   swingsWithDoor=[r["object"] for r in rows[g] if "hinge" in r], removeBeforeOpening=[r["object"] for r in rows[g] if r.get("removeBeforeOpening")],
                                   note="the library holds the closed state; the client need not animate it")
            record["lowestZ"] = min(r["boundsMin"][2] for r in rows[g])
            record["oldLowestZ"] = originals[OLD[g]]["boundsMin"][2]
        (package / f"changes-h24-alcove-{g}.json").write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
        summary[g] = (len(rows[g]), record["triangles"])
    assert digest(source) == base_hash, "baseline changed"
    print("ALCOVE BUILD", summary)
    for g in rows:
        for r in rows[g]:
            print(" ", r["object"], r["vertices"], r["triangles"], r["boundsMin"], r["boundsMax"])


if __name__ == "__main__":
    main()
