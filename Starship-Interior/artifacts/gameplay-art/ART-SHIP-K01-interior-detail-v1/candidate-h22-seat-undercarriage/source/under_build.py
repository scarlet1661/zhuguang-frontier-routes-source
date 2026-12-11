"""Builds K01-HAB-H22-undercarriage.blend: the folding stool's table hangers, link bars, legs, rail joints and feet.

blender <baseline .blend> --python under_build.py -- <package dir>          (the baseline is read, never saved)

Ship cm, +X nose, +Y starboard, Z up; the library stores y = -ship Y, as the baseline does. "aft" is the low-X side;
every forward part is the mirror image of the aft one about X = 228. Pivot axes, pan, cushion and strip are not touched.
What is taken out of the retained factory meshes is listed by connected shell in CUT; every other face of them is kept
as it is, which under_kept.py verifies face by face. Also writes context/baseline.npz for under_check.py.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bmesh
import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon
import numpy as np

TICKET, TAG, ZONE = "ZG-K01-HAB-H22-SEAT-UNDERCARRIAGE", "H22", "Seat undercarriage"
CX = 228.0
FRAME, PINS, CUPS = "H22 | Table retained | mat_0233", "H22 | Table retained | mat_0002", "H23 | Table retained | mat_0000"
BARS = {"long": "H22 | Folding seat | link bar, long, aft", "short": "H22 | Folding seat | link bar, short, aft"}
BARS_FORWARD = ["H22 | Folding seat | link bar, long, forward", "H22 | Folding seat | link bar, short, forward"]
FITTINGS = ["H14 | Dining | elastomer foot", "H14 | Dining | elastomer foot.001", "H14 | Dining | link transverse", "H14 | Dining | link transverse.001", "H14 | Dining | shoe rest"]
# Shells cut out of the retained meshes: (bounds lo, bounds hi) in ship cm, matched within 0.02 cm; aft, then mirrored.
AFT = {FRAME: {"hanger block": ([200.7, 220.5, 77.21], [206.7, 246.0, 83.99]), "hanger plate": ([202.8, 224.0, 70.25], [204.6, 240.5, 75.8]),
               "hanger washer, near": ([202.53, 224.33, 75.05], [204.87, 226.67, 75.77]), "hanger washer, far": ([202.53, 239.33, 75.05], [204.87, 241.67, 75.77]),
               "leg tube": ([207.68, 156.38, 3.12], [211.12, 159.82, 44.7])},
       CUPS: {"foot cup": ([206.95, 155.65, 1.65], [211.85, 160.55, 4.32])}}
CUT = {name: {f"{label}, {side}": (lo, hi) if side == "aft" else ([2 * CX - hi[0], lo[1], lo[2]], [2 * CX - lo[0], hi[1], hi[2]])
              for label, (lo, hi) in shells.items() for side in ("aft", "forward")} for name, shells in AFT.items()}
PINS_SHELLS = 9                                             # everything in the mat_0002 mesh belongs to the stool: two leg collars, the cross tube, two pads, four bosses
TABLE_Z = 83.95                                             # table underside: the plane of H23 | Table retained | mat_0020 (part_00180, the 9.5 cm slab, is retired)
FLOOR_Z = 1.65                                              # deck: top of part_00740
P_SHORT, P_LONG = (229.2, 71.6), (238.3, 72.3)              # table-end pivot axes (Y, Z), from the baseline bosses; along X; unchanged
HOLE, SHANK = 0.45, 0.40                                    # every pivot hole and pin shank
WEB = dict(outer=(203.23, 203.71), inner=(203.75, 204.23))  # the two lug webs, back to back between the bars (bars: 202.27-203.03 and 204.44-205.20)
LUG_T, BEND_IN, LUG_Y, SHOULDER = 0.48, 0.35, (222.0, 244.5), 1.6
LEG, LINK_PIN = (209.4, 158.1), (158.1, 26.0)               # leg axis (X, Y); locking link's lower pin (Y, Z), axis along X
SLOT = (208.5, 210.3)                                       # as the seat cheeks: 0.075 cm each side of the 1.65 cm rod
KNUCKLE = dict(x=(207.9, 210.9), y=(156.6, 159.6), z=(24.1, 29.6), chamfer=0.4, wall=0.5, bridge=0.8)   # as wide as the tube: nothing stands out of the leg but the pin heads
RAIL_UP, RAIL_LOW = dict(yz=(158.1, 19.1), r=1.07, z=(17.85, 20.35)), dict(yz=(158.0, 14.0), r=1.64, neck=1.05, z=(12.75, 15.25))
COLLAR_HALF, COLLAR_BORE, LEG_R = 1.70, 1.50, 1.48
SHARP = 0.61                                                # smooth shading, edges sharper than 35 degrees kept sharp
rows, coll = [], None


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inset(poly, d):
    """Mitred offset of a counter-clockwise polygon toward its inside."""
    poly = np.asarray(poly, dtype=float)
    if not d:
        return poly.copy()
    out = []
    for i in range(len(poly)):
        a, b, c = poly[i - 1], poly[i], poly[(i + 1) % len(poly)]
        n1 = np.array([-(b - a)[1], (b - a)[0]]) / np.linalg.norm(b - a)
        n2 = np.array([-(c - b)[1], (c - b)[0]]) / np.linalg.norm(c - b)
        out.append(b + d * (n1 + n2) / (1 + n1 @ n2))
    return np.array(out)


def hull(points):
    """Convex hull, counter-clockwise."""
    pts = sorted(set(map(tuple, np.round(points, 6).tolist())))
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 1e-9:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 1e-9:
            upper.pop()
        upper.append(p)
    return np.array(lower[:-1] + upper[:-1])


def circle(u, v, r, n=20):
    return np.array([(u + r * np.cos(t), v + r * np.sin(t)) for t in np.linspace(0, 2 * np.pi, n, endpoint=False)])


def octagon(u0, u1, v0, v1, c):
    return np.array([(u0 + c, v0), (u1 - c, v0), (u1, v0 + c), (u1, v1 - c), (u1 - c, v1), (u0 + c, v1), (u0, v1 - c), (u0, v0 + c)])


def area(poly):
    x, y = np.asarray(poly)[:, 0], np.asarray(poly)[:, 1]
    return float(abs(x @ np.roll(y, -1) - y @ np.roll(x, -1)) / 2)


class Shells:
    def __init__(self):
        self.verts, self.faces = [], []

    def loft(self, rings):
        """rings: equal-length closed loops of 3D points; capped at both ends."""
        base, n = len(self.verts), len(rings[0])
        for ring in rings:
            self.verts.extend([tuple(map(float, p)) for p in ring])
        for k in range(len(rings) - 1):
            for i in range(n):
                j = (i + 1) % n
                self.faces.append((base + k * n + i, base + k * n + j, base + (k + 1) * n + j, base + (k + 1) * n + i))
        self.faces.append(tuple(base + i for i in range(n))[::-1])
        self.faces.append(tuple(base + (len(rings) - 1) * n + i for i in range(n)))

    def lathe(self, axis, centre, profile, n=32):
        """Solid of revolution about the ship axis 'x', 'y' or 'z' through centre (the two other coordinates, in order); profile: (along, radius)."""
        def ring(a, r):
            out = []
            for t in np.linspace(0, 2 * np.pi, n, endpoint=False):
                p, q = centre[0] + r * np.cos(t), centre[1] + r * np.sin(t)
                out.append({"x": (a, p, q), "y": (p, a, q), "z": (p, q, a)}[axis])
            return out
        self.loft([ring(a, r) for a, r in profile])

    def plate(self, axis, a0, a1, outer, holes=(), chamfer=0.0):
        """Counter-clockwise outline with real holes, extruded along 'x' (outline in Y, Z), 'y' (X, Z) or 'z' (X, Y); chamfer on the outline's two edges."""
        to3 = {"x": lambda a, u, v: (a, u, v), "y": lambda a, u, v: (u, a, v), "z": lambda a, u, v: (u, v, a)}[axis]
        outer, holes = np.asarray(outer, dtype=float), [np.asarray(h, dtype=float) for h in holes]
        caps = []
        for a in (a0, a1):
            loops, index = [inset(outer, chamfer)] + holes, []
            for loop in loops:
                index.append(list(range(len(self.verts), len(self.verts) + len(loop))))
                self.verts.extend([to3(a, float(u), float(v)) for u, v in loop])
            flat = [i for loop in index for i in loop]
            tris = tessellate_polygon([[Vector((float(u), float(v), 0.0)) for u, v in loop] for loop in loops])
            flat_pts = np.concatenate(loops)
            got = sum(area(flat_pts[list(t)]) for t in tris)
            want = area(loops[0]) - sum(area(h) for h in holes)
            assert abs(got - want) < 1e-6 * max(1.0, want), ("cap fill", got, want)
            self.faces.extend([tuple(flat[i] for i in t) for t in tris])
            caps.append(index)
        chain = [caps[0][0]]
        if chamfer:
            for a in (a0 + chamfer, a1 - chamfer):
                chain.append(list(range(len(self.verts), len(self.verts) + len(outer))))
                self.verts.extend([to3(a, float(u), float(v)) for u, v in outer])
        chain.append(caps[1][0])
        walls = [(chain[k], chain[k + 1]) for k in range(len(chain) - 1)] + [(caps[0][h + 1], caps[1][h + 1]) for h in range(len(holes))]
        for lo, hi in walls:
            for i in range(len(lo)):
                j = (i + 1) % len(lo)
                self.faces.append((lo[i], lo[j], hi[j], hi[i]))

    def add(self, other):
        base = len(self.verts)
        self.verts.extend(other.verts)
        self.faces.extend([tuple(base + i for i in f) for f in other.faces])
        return self

    def mirrored(self, about=CX):
        other = Shells()
        other.verts = [(2 * about - x, y, z) for x, y, z in self.verts]
        other.faces = [f[::-1] for f in self.faces]
        return other


def emit(label, mat, layer_name, shells, more):
    verts = np.array(shells.verts, dtype=float)
    mesh = bpy.data.meshes.new(label)
    mesh.from_pydata(verts.tolist(), [], shells.faces)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()
    assert bm.calc_volume(signed=True) > 0 and all(e.is_manifold for e in bm.edges), label
    assert not [f for f in bm.faces if f.calc_area() < 1e-10], label
    for v in bm.verts:
        v.co.y *= -1
    bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
    mesh.update()
    for poly in mesh.polygons:
        poly.use_smooth = True
    mesh.set_sharp_from_angle(angle=SHARP)
    layer = mesh.uv_layers.new(name=layer_name)                      # box projection, 1 unit = 32 cm
    for poly in mesh.polygons:
        drop = int(np.argmax(np.abs(poly.normal)))
        keep = [k for k in range(3) if k != drop]
        for li in poly.loop_indices:
            co = mesh.vertices[mesh.loops[li].vertex_index].co
            layer.data[li].uv = (co[keep[0]] / 32.0, co[keep[1]] / 32.0)
    obj = bpy.data.objects.new(f"{TAG} | {ZONE} | {label}", mesh)
    coll.objects.link(obj)
    obj["h22_ticket"] = TICKET
    row = dict(object=obj.name, action="add", finish=mat, materialSlots=[mat], uvLayer=layer_name, origin=[0.0, 0.0, 0.0], vertices=len(mesh.vertices),
               triangles=sum(len(p.vertices) - 2 for p in mesh.polygons), shapeKeys=0, shading="smooth, edges over 35 degrees sharp",
               boundsMin=np.round(verts.min(0), 4).tolist(), boundsMax=np.round(verts.max(0), 4).tolist())
    row.update(more)
    rows.append(row)
    return obj


def islands(bm):
    seen, out, weld = set(), [], {}
    for v in bm.verts:
        weld.setdefault(tuple(round(c, 3) for c in v.co), []).append(v)
    for start in bm.faces:
        if start in seen:
            continue
        group, stack = [], [start]
        seen.add(start)
        while stack:
            face = stack.pop()
            group.append(face)
            for v in face.verts:
                for twin in weld[tuple(round(c, 3) for c in v.co)]:
                    for other in twin.link_faces:
                        if other not in seen:
                            seen.add(other)
                            stack.append(other)
        out.append(group)
    return out


def retained(name, new_label):
    """Copy of a baseline object without the shells of CUT[name]; returns (object, removed shells, material slots)."""
    src = bpy.data.objects[name]
    mesh = src.data.copy()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    removed = {}
    for group in islands(bm):
        pts = np.array([tuple(v.co) for f in group for v in f.verts]) * [1, -1, 1]
        for label, (lo, hi) in CUT[name].items():
            if np.abs(pts.min(0) - lo).max() < 0.02 and np.abs(pts.max(0) - hi).max() < 0.02:
                assert label not in removed, label
                removed[label] = dict(faces=len(group), triangles=sum(len(f.verts) - 2 for f in group),
                                      boundsMin=np.round(pts.min(0), 4).tolist(), boundsMax=np.round(pts.max(0), 4).tolist())
                bmesh.ops.delete(bm, geom=group, context="FACES")
                break
    assert set(removed) == set(CUT[name]), (name, set(CUT[name]) - set(removed))
    bm.to_mesh(mesh)
    bm.free()
    slots = [m.name for m in mesh.materials]
    mesh.materials.clear()
    for slot in slots:
        mesh.materials.append(bpy.data.materials.get("blank " + slot) or bpy.data.materials.new("blank " + slot))
    obj = bpy.data.objects.new(new_label, mesh)
    for key in src.keys():
        obj[key] = src[key]
    obj["h22_ticket"] = TICKET
    return obj, removed, slots


def ship(obj):
    return np.array([tuple(v.co) for v in obj.data.vertices]) * [1, -1, 1]


def tris_of(obj):
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


# ---------------------------------------------------------------- parts (aft; forward is the mirror image)

def hanger():
    """Two bent lugs back to back: a web with round shoulders and real holes, a bend and a flange under the table; two screws each."""
    s = Shells()
    top = TABLE_Z - LUG_T - BEND_IN                                  # where the web ends and the bend begins
    outline = hull(np.concatenate([[(LUG_Y[0], top), (LUG_Y[0], 79.5), (LUG_Y[1], 79.5), (LUG_Y[1], top)], circle(*P_SHORT, SHOULDER, 28), circle(*P_LONG, SHOULDER, 28)]))
    arc = lambda cy, a0, a1: [(cy + 1.3 * np.cos(t), 78.3 + 1.3 * np.sin(t)) for t in np.linspace(a0, a1, 9)]
    window = np.array(arc(239.3, -np.pi / 2, np.pi / 2) + arc(228.2, np.pi / 2, 3 * np.pi / 2))      # lightening slot, Y 226.9 to 240.6, Z 77.0 to 79.6
    holes = [circle(*P_SHORT, HOLE), circle(*P_LONG, HOLE), window]
    for key, sign in (("outer", -1), ("inner", 1)):
        xa, xb = WEB[key] if sign < 0 else WEB[key][::-1]            # xa: the face the flange turns toward; xb: the face against the other lug
        s.plate("x", min(xa, xb), max(xa, xb), outline, holes, 0.05)
        cx = xa + sign * BEND_IN                                     # bend centre
        arc = lambda r, a0, a1: [(cx - sign * r * np.cos(t), top + r * np.sin(t)) for t in np.linspace(a0, a1, 7)]
        edge = xa + sign * 2.53                                      # flange edge: 200.70 outboard, 206.76 inboard (the old block spanned 200.70 to 206.70)
        profile = arc(BEND_IN, 0, np.pi / 2) + [(edge, TABLE_Z - LUG_T), (edge, TABLE_Z)] + arc(BEND_IN + LUG_T, np.pi / 2, 0)
        s.loft([[(x, y, z) for x, z in profile] for y in LUG_Y])
        for y in (225.5, 240.5):                                     # where the old washers sat
            s.lathe("z", ((cx + edge) / 2, y), [(TABLE_Z - LUG_T, 0.5), (TABLE_Z - LUG_T - 0.1, 0.5), (TABLE_Z - LUG_T - 0.15, 0.38)], 16)
    return s


def table_pins():
    """One turned pin per axis: low head on the bar, shank through bar and both webs, spacer collar, set head on the far web."""
    s = Shells()
    s.lathe("x", P_LONG, [(202.02, 0.70), (202.08, 0.85), (202.27, 0.85), (202.27, SHANK), (203.03, SHANK), (203.03, 0.80), (203.23, 0.80), (203.23, SHANK),
                          (204.23, SHANK), (204.23, 0.65), (204.33, 0.65), (204.38, 0.55)], 24)
    s.lathe("x", P_SHORT, [(205.45, 0.70), (205.39, 0.85), (205.20, 0.85), (205.20, SHANK), (204.44, SHANK), (204.44, 0.80), (204.23, 0.80), (204.23, SHANK),
                           (203.23, SHANK), (203.23, 0.65), (203.13, 0.65), (203.08, 0.55)], 24)
    return s


def bar(obj, pin):
    """The baseline bar's own outline as a plate with a real hole at its table end and a 0.06 cm edge break."""
    v = ship(obj)
    face = v[np.abs(v[:, 0] - v[:, 0].min()) < 0.01][:, 1:]
    c = face.mean(0)
    outline = face[np.argsort(np.arctan2(face[:, 1] - c[1], face[:, 0] - c[0]))]
    s = Shells()
    s.plate("x", float(v[:, 0].min()), float(v[:, 0].max()), outline, [circle(*pin, HOLE)], 0.06)
    return s, outline


def leg():
    """Lower tube with a rolled bead at the reduction, a forked knuckle for the locking link, upper tube; the baseline radii and ends."""
    s = Shells()
    k = KNUCKLE
    s.lathe("z", LEG, [(3.12, 1.64), (7.90, 1.64), (8.02, 1.78), (8.38, 1.78), (8.55, 1.64), (9.05, LEG_R), (k["z"][0], LEG_R)])
    c = k["chamfer"]
    cheek = octagon(k["y"][0], k["y"][1], k["z"][0], k["z"][1], c)
    eye = [circle(*LINK_PIN, HOLE)]
    s.plate("x", k["x"][0], SLOT[0], cheek, eye, 0.06)
    s.plate("x", SLOT[1], k["x"][1], cheek, eye, 0.06)
    y0, y1, z0, z1 = *k["y"], *k["z"]                                 # web: wall on the aisle side and a bridge under the link's eye; open above and toward the table
    web = [(y0 + c, z0), (y1 - c, z0), (y1, z0 + c), (y1, z0 + k["bridge"]), (y0 + k["wall"], z0 + k["bridge"]), (y0 + k["wall"], z1), (y0 + c, z1), (y0, z1 - c), (y0, z0 + c)]
    s.plate("x", SLOT[0], SLOT[1], web)
    s.lathe("z", LEG, [(k["z"][1], LEG_R), (40.5, LEG_R), (41.4, 1.72), (44.7, 1.72)])
    return s


def foot():
    """Moulded boot: flat sole on the deck, flared skirt, collar, blind bore the leg stands in."""
    s = Shells()
    s.lathe("z", LEG, [(FLOOR_Z, 2.80), (1.80, 2.98), (2.70, 2.98), (3.05, 2.75), (3.60, 2.12), (4.75, 2.05), (4.90, 1.95), (4.90, 1.72), (4.80, 1.66), (3.12, 1.66)])
    return s


def leg_hardware():
    """Two clamp collars with real bores where the rails meet the leg, a pair of low heads on each, and the link pin's two stubs."""
    s = Shells()
    for rail in (RAIL_UP, RAIL_LOW):
        collar = octagon(LEG[0] - COLLAR_HALF, LEG[0] + COLLAR_HALF, LEG[1] - COLLAR_HALF, LEG[1] + COLLAR_HALF, 0.5)
        s.plate("z", rail["z"][0], rail["z"][1], collar, [circle(*LEG, COLLAR_BORE, 32)], 0.08)
        for sign in (-1, 1):                                          # binding post: one low head on each side
            face = LEG[1] + sign * COLLAR_HALF
            s.lathe("y", (LEG[0], rail["yz"][1]), [(face, 0.45), (face + sign * 0.10, 0.45), (face + sign * 0.15, 0.34)], 16)
    k = KNUCKLE
    for face, slot, sign in ((k["x"][0], SLOT[0], -1), (k["x"][1], SLOT[1], 1)):
        s.lathe("x", LINK_PIN, [(face + sign * 0.16, 0.50), (face + sign * 0.10, 0.68), (face, 0.68), (face, SHANK), (slot, SHANK)], 20)
    return s


def rail_ends(rail, stop_x):
    """The visible end of a cross rail, from the collar's flat face to the part it butts against; aft end, mirrored for the forward one."""
    x0 = LEG[0] + COLLAR_HALF
    if "neck" in rail:                                               # swaged down to enter the collar
        profile = [(x0, rail["neck"]), (x0 + 1.5, rail["neck"]), (x0 + 2.3, rail["r"]), (stop_x, rail["r"])]
    else:                                                            # rolled bead beside the collar
        profile = [(x0, rail["r"]), (x0 + 0.55, rail["r"]), (x0 + 0.65, rail["r"] + 0.15), (x0 + 1.0, rail["r"] + 0.15), (x0 + 1.1, rail["r"]), (stop_x, rail["r"])]
    s = Shells()
    s.lathe("x", rail["yz"], profile, 24)
    return s.add(s.mirrored())


def context(package, base_rows, retire):
    """Neighbours and the objects this order deletes, in ship cm, for under_check.py."""
    lo, hi = np.array([150.0, 100.0, -2.0]), np.array([300.0, 300.0, 100.0])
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
    return dict(box=dict(lo=lo.tolist(), hi=hi.tolist()), leftOut="keep-out boxes; hull, pressure liner and cargo floor (longer than 600 cm)", objects=index)


def main():
    global coll
    package = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    source = Path(bpy.data.filepath)
    base_hash, changes_hash = digest(source), digest(source.with_name("changes.json"))
    base = json.loads(source.with_name("changes.json").read_bytes())
    base_rows = {r["object"]: r for r in base["changes"]}
    ctx = context(package, base_rows, set(base["retire"]))
    ctx.update(source=source.name, sourceSHA256=base_hash)
    (package / "context/baseline.json").write_text(json.dumps(ctx, ensure_ascii=False, indent=1) + "\n", encoding="utf8")

    coll = bpy.data.collections.new(f"{TAG} | seat undercarriage")
    bpy.context.scene.collection.children.link(coll)
    gone = [FRAME, PINS, CUPS] + list(BARS.values()) + BARS_FORWARD + FITTINGS
    originals = {}
    for n in gone:
        obj, v = bpy.data.objects[n], ship(bpy.data.objects[n])
        originals[n] = dict(zone=base_rows[n]["zone"], finish=base_rows[n]["finish"], support=base_rows[n].get("support"), uvLayers=[l.name for l in obj.data.uv_layers],
                            origin=[round(c, 4) for c in obj.location], triangles=tris_of(obj), boundsMin=np.round(v.min(0), 4).tolist(), boundsMax=np.round(v.max(0), 4).tolist())
    bm = bmesh.new()
    bm.from_mesh(bpy.data.objects[PINS].data)
    pin_shells = [(np.array([tuple(v.co) for f in g for v in f.verts]) * [1, -1, 1], sum(len(f.verts) - 2 for f in g)) for g in islands(bm)]
    bm.free()
    assert len(pin_shells) == PINS_SHELLS and all(p[:, 1].max() < 245 and p[:, 2].max() < 77.3 for p, _ in pin_shells), "mat_0002 holds something else"
    pins_cut = {f"shell {i + 1}": dict(triangles=t, boundsMin=np.round(p.min(0), 4).tolist(), boundsMax=np.round(p.max(0), 4).tolist()) for i, (p, t) in enumerate(pin_shells)}

    frame, frame_cut, frame_slots = retained(FRAME, f"{TAG} | Undercarriage retained | mat_0233")
    cups, cups_cut, cups_slots = retained(CUPS, f"{TAG} | Undercarriage retained | mat_0000")
    bar_shells = {kind: bar(bpy.data.objects[name], P_LONG if kind == "long" else P_SHORT) for kind, name in BARS.items()}
    for obj in list(bpy.data.objects):
        if obj not in (frame, cups):
            bpy.data.objects.remove(obj, do_unlink=True)
    for item in list(bpy.data.collections):
        if item is not coll:
            bpy.data.collections.remove(item)
    for mesh in list(bpy.data.meshes):
        if not mesh.users:
            bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        if not mat.name.startswith("blank "):
            bpy.data.materials.remove(mat)
    for mat in bpy.data.materials:
        mat.name = mat.name[6:]
    for obj, name, slots, cut in ((frame, FRAME, frame_slots, frame_cut), (cups, CUPS, cups_slots, cups_cut)):
        coll.objects.link(obj)
        assert [m.name for m in obj.data.materials] == slots
        pts = ship(obj)
        rows.append(dict(object=obj.name, action="add", finish=originals[name]["finish"], materialSlots=slots, uvLayer=originals[name]["uvLayers"][0], origin=originals[name]["origin"],
                         vertices=len(obj.data.vertices), triangles=tris_of(obj), shapeKeys=0, boundsMin=np.round(pts.min(0), 4).tolist(), boundsMax=np.round(pts.max(0), 4).tolist(),
                         zone=originals[name]["zone"], support=originals[name]["support"], replaces=name, moves=False, group="retained",
                         purpose="the retained factory mesh without the stool shells listed in 'cut'; every other face unchanged", cut=cut))

    f, p, h = originals[FRAME], originals[PINS], originals["H14 | Dining | link transverse"]
    frame_row = dict(zone=f["zone"], support="folding stool frame", moves=False)
    for side, flip in (("aft", False), ("forward", True)):
        m = (lambda s: s.mirrored()) if flip else (lambda s: s)
        emit(f"table hanger, {side}", f["finish"], f["uvLayers"][0], m(hanger()), dict(
            frame_row, group="table end", replaces=FRAME + f" [hanger block, hanger plate and two washers, {side}] and " + PINS + f" [pad under the block, {side}]",
            purpose="two bent lugs back to back: 0.48 cm webs between the two link bars with round shoulders and real 0.90 cm holes on both pivot axes, "
                    "0.35 cm inside bends, flanges flat on the table underside, two screw heads on each flange, one lightening slot through both webs",
            contact=f"flange tops on the table underside Z {TABLE_Z}; the two webs 0.04 cm apart", fixed=True))
        emit(f"table pivot pins, {side}", p["finish"], p["uvLayers"][0], m(table_pins()), dict(
            zone=p["zone"], support="table hanger lugs and link bars", moves=False, group="table end", replaces=PINS + f" [two pivot bosses, {side}]",
            purpose="one turned pin per axis: 0.25 cm head on the bar's outer face, 0.80 cm shank through the bar and both webs, 0.20 cm spacer collar between bar and web, set head on the far web; "
                    "the bosses they replace were 3.3 cm drums 3.6 cm long through bars and plate",
            pivots=dict(short=list(P_SHORT), long=list(P_LONG), frame="Y, Z; axis along X; unchanged"), holeCm=2 * HOLE, shankCm=2 * SHANK))
        for kind in ("long", "short"):
            shells, outline = bar_shells[kind]
            old = (BARS[kind] if not flip else BARS[kind].replace(", aft", ", forward"))
            emit(f"link bar, {kind}, {side}", originals[old]["finish"], originals[old]["uvLayers"][0], m(shells), dict(
                zone=originals[old]["zone"], support="folding stool frame", group="table end", replaces=old,
                moves="swings about the pivot axes when the stool folds; no fold data in the repository",
                purpose="the baseline bar's outline and faces X, with a real 0.90 cm hole on its table-end axis and a 0.06 cm edge break; the seat end is as in frame-r2",
                pivots=dict(tableEnd=list(P_LONG if kind == "long" else P_SHORT), frame="Y, Z; axis along X")))
        emit(f"leg, {side}", f["finish"], f["uvLayers"][0], m(leg()), dict(
            frame_row, group="legs", replaces=FRAME + f" [leg tube, {side}] and " + PINS + f" [collar at the reduction, {side}]",
            purpose="32-sided tube with the baseline radii and ends (1.64 / 1.48 / 1.72 cm, Z 3.12 to 44.70); a rolled bead at the lower reduction; "
                    "a fork as wide as the tube at the locking link's pin, so the link's eye sits in a 1.80 cm slot instead of inside a closed tube",
            knuckle=dict(KNUCKLE, slotX=list(SLOT), pinYZ=list(LINK_PIN), holeCm=2 * HOLE, openTo="+Y (the table) and upward, where the link leaves"), fixed=True))
        e = originals["H14 | Dining | elastomer foot"]
        emit(f"foot, {side}", e["finish"], e["uvLayers"][0], m(foot()), dict(
            zone=e["zone"], support=e["support"], moves=False, group="legs",
            replaces="H14 | Dining | elastomer foot" + (".001" if flip else "") + " and " + CUPS + f" [foot cup, {side}]",
            purpose="one moulded boot instead of a cup nested in a pad: sole on the deck, skirt 5.96 cm across (the old pad was 6.64), collar, blind bore 1.78 cm deep the leg stands in",
            contact=f"sole on the deck Z {FLOOR_Z}; the leg's end on the bore's floor Z 3.12"))
        emit(f"leg hardware, {side}", h["finish"], h["uvLayers"][0], m(leg_hardware()), dict(
            zone=h["zone"], support=h["support"], moves=False, group="legs", replaces="H14 | Dining | link transverse" + (".001" if flip else ""),
            purpose="clamp collars with real bores where the two rails meet the leg, a low head on each side of each collar, and the locking link's pin as two stubs with low heads",
            collars=dict(boreCm=2 * COLLAR_BORE, legCm=2 * LEG_R, upperZ=list(RAIL_UP["z"]), lowerZ=list(RAIL_LOW["z"]), acrossCm=2 * COLLAR_HALF),
            linkPin=dict(yz=list(LINK_PIN), shankCm=2 * SHANK, note="the stubs end at the slot faces: the link's eye is a solid rod end in the baseline (read only)"), fixed=True))
    s = originals["H14 | Dining | shoe rest"]
    emit("upper rail ends", p["finish"], p["uvLayers"][0], rail_ends(RAIL_UP, 216.3), dict(
        zone=p["zone"], support="leg collars", moves=False, group="legs", replaces=PINS + " [cross tube]",
        purpose="the two visible ends of the upper rail, from each collar's flat face to the end of the retained sleeve (mat_0000), with a rolled bead; "
                "the old tube ran from leg axis to leg axis, through both legs and the sleeve's ends", fixed=True))
    emit("lower rail ends", s["finish"], s["uvLayers"][0], rail_ends(RAIL_LOW, 214.3), dict(
        zone=s["zone"], support=s["support"], moves=False, group="legs", replaces="H14 | Dining | shoe rest",
        purpose="the two visible ends of the shoe rest, swaged from 3.28 cm down to 2.10 cm where they enter the collars; the old tube ran into both legs and through both stops", fixed=True))

    for block in (bpy.data.images, bpy.data.worlds, bpy.data.cameras, bpy.data.lights, bpy.data.brushes, bpy.data.palettes, bpy.data.linestyles,
                  bpy.data.node_groups, bpy.data.actions, bpy.data.texts):
        for item in list(block):
            block.remove(item)
    out = package / "K01-HAB-H22-undercarriage.blend"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True, copy=True)
    assert digest(source) == base_hash, "baseline changed"

    delete = []
    for n in gone:
        o = originals[n]
        delete.append(dict(object=n, zone=o["zone"], finish=o["finish"], uvLayers=o["uvLayers"], origin=o["origin"], triangles=o["triangles"], boundsMin=o["boundsMin"], boundsMax=o["boundsMax"],
                           replacedBy=[r["object"] for r in rows if n in str(r.get("replaces", ""))], **(dict(shells=pins_cut) if n == PINS else {})))
    groups = {g: [r["object"] for r in rows if r.get("group") == g] for g in ("retained", "table end", "legs")}
    record = dict(
        ticket=TICKET, author="Claude", installed=False, library=out.name, librarySHA256=digest(out), collection=coll.name,
        frame="ship cm, +X nose, +Y starboard, Z up; the .blend stores y = -ship Y (as the baseline); 'aft' is the low-X side of the stool; forward parts mirror the aft ones about X 228",
        baseline=dict(model=source.name, modelSHA256=base_hash, changesSHA256=changes_hash),
        dependsOn=dict(seatLibraries=base.get("seatLibraries"), note="the baseline already holds seat-load and frame-r2; pan, rim, cushion, strip, seat-end brackets and hardware are not in this library"),
        append=[r["object"] for r in rows], delete=delete, groups=groups,
        keep=[dict(what="seat pan, rims, cushion, edge strip, seat-end link brackets and pivot hardware (H22 | Folding seat | ...)", why="locked by the order"),
              dict(what="fold hinges, pivot shoulders, retainers, hexes, leg sockets, swage rings, foot stops, rubber sleeve, locking links, seat cheeks, stiffener, rivets", why="not edited"),
              dict(what="table top, rim, tray and every other face of the two retained factory meshes", why="kept face for face (kept.json)"),
              dict(what="part_00181 (table pedestal)", why="read only; an optional relieved copy is a separate library in optional-pedestal/")],
        assembly=dict(tablePivots=dict(short=list(P_SHORT), long=list(P_LONG), frame="Y, Z; along X; unchanged"), tableUndersideZ=TABLE_Z, deckZ=FLOOR_Z,
                      webX=WEB, barX=dict(aft=dict(long=[202.27, 203.03], short=[204.44, 205.2])), holeCm=2 * HOLE, shankCm=2 * SHANK,
                      legAxisXY=dict(aft=list(LEG), forward=[2 * CX - LEG[0], LEG[1]]), lockingLinkPinYZ=list(LINK_PIN), knuckle=KNUCKLE, slotX=list(SLOT),
                      rails=dict(upper=RAIL_UP, lower=RAIL_LOW)),
        materialMap={r["object"]: dict(finish=r["finish"], uvLayer=r["uvLayer"], zone=r["zone"]) for r in rows},
        uvNote="new parts carry a box projection at 1 unit = 32 cm in the layer the replaced mesh used; the two retained meshes keep their own UVs",
        changes=rows, triangles=dict(added=sum(r["triangles"] for r in rows), deleted=sum(d["triangles"] for d in delete)))
    (package / "changes-h22-undercarriage.json").write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print("UNDER BUILD", len(rows), "objects", record["triangles"])
    for r in rows:
        print(" ", r["object"], r["vertices"], r["triangles"], r["boundsMin"], r["boundsMax"])


if __name__ == "__main__":
    main()
