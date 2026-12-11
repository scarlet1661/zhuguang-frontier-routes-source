"""Builds K01-HAB-H22-frame.blend: the folding stool's pan, rim, link bars, link brackets and pivot hardware.

blender <baseline .blend> --python frame_build.py -- <package dir>          (the baseline is read, never saved)

Ship cm, +X nose, +Y starboard, Z up; the library stores y = -ship Y, as the baseline does. "aft" is the low-X side.
What is taken out of the two retained table meshes is listed by connected shell in CUT; every other face of them is
kept as it is (vertex positions, UVs, smoothing), which frame_check.py verifies face by face.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bmesh
import bpy
import numpy as np

TICKET, TAG, ZONE = "ZG-K01-HAB-H22-SEAT-FRAME-R2", "H22", "Folding seat"
FRAME, PINS, RIM = "H23 | Table retained | mat_0233", "H23 | Table retained | mat_0002", "H14 | Dining | seat rim"
CX, CY = 228.0, 173.4                                       # the pan's centre: its outline is symmetric about both
# Shells cut out of the retained meshes: (bounds lo, bounds hi) in ship cm, matched within 0.02 cm.
CUT = {FRAME: {"pan plate": ([203.1, 152.3, 45.0], [252.9, 194.5, 47.0]),
               "link bracket block, aft": ([201.65, 182.3, 44.0], [205.75, 194.0, 45.6]),
               "link bracket block, forward": ([250.25, 182.3, 44.0], [254.35, 194.0, 45.6]),
               "long link bar, aft": ([202.27, 183.66, 41.46], [203.03, 239.94, 73.94]),
               "short link bar, aft": ([204.44, 190.17, 43.57], [205.2, 230.83, 73.23]),
               "long link bar, forward (inboard, through the pan)": ([250.87, 183.66, 41.46], [251.63, 239.94, 73.94]),
               "short link bar, forward (outboard)": ([253.04, 190.17, 43.57], [253.8, 230.83, 73.23])},
       PINS: {"lower pivot boss, aft": ([201.9, 183.65, 41.45], [205.5, 186.95, 44.75]),
              "upper pivot boss, aft": ([201.9, 190.15, 43.55], [205.5, 193.45, 46.85]),
              "lower pivot boss, forward": ([250.5, 183.65, 41.45], [254.1, 186.95, 44.75]),
              "upper pivot boss, forward": ([250.5, 190.15, 43.55], [254.1, 193.45, 46.85])}}
CORNER = [(209.7, 194.5), (207.66, 194.18), (205.82, 193.24), (204.36, 191.78), (203.42, 189.94), (203.1, 187.9)]   # measured, aft table-side corner
NOTCH_X, NOTCH_Y = 205.6, 189.6                             # relief for the short bar's eye, the upper pin and the bracket ear
LEVELS = [(45.0, 1.3), (45.4, 0.45), (46.25, 0.0), (47.0, 0.0)]          # measured pan section: Z, inset from the outline
LOWER, UPPER = (185.3, 43.1), (191.8, 45.2)                 # pivot axes (Y, Z), from the baseline bosses
# Relief slots in the pan underside for the two locking links' eyes (baseline H14 | Dining | locking link, read only).
# The link is a 1.65 cm rod between two cheeks (inner faces X 208.5 and 210.3) on a pin at (Y, Z) = LINK_PIN; the
# corner of its end farthest from the pin is 1.59 cm away, so any turn about the pin stays inside radius 1.59.
LINK_PIN, SLOT_R, SLOT_X, SLOT_CHAMFER = (178.75, 44.05), 1.8, (208.5, 210.3), 0.06
SLOT_HALF = float(np.sqrt(SLOT_R ** 2 - (45.0 + SLOT_CHAMFER - LINK_PIN[1]) ** 2))          # half width where the arch meets the chamfer
SLOT_Y = (LINK_PIN[0] - SLOT_HALF - SLOT_CHAMFER, LINK_PIN[0] + SLOT_HALF + SLOT_CHAMFER)   # mouth on the underside
rows, coll = [], None


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def mirror_x(points):
    return [(2 * CX - x, y) for x, y in points]


def mirror_y(points):
    return [(x, 2 * CY - y) for x, y in points]


def outline(notched):
    """Pan outline, counter-clockwise seen from above, starting on the table-side edge."""
    aft_table = list(CORNER)
    if notched:
        on_arc = (NOTCH_X, 191.78 + (NOTCH_X - 204.36))                                          # on the 45 degree chord, 0.31 from CORNER[2]
        on_side = (203.1 + 0.32 * (NOTCH_Y - 187.9) / 2.04, NOTCH_Y)
        # CORNER[2] is left out: the 0.31 cm edge to on_arc turned inside out under the 1.3 cm inset of the underside
        # (first delivery: self-crossing triangles at the notches). The outline passes 0.08 cm inside CORNER[2] instead.
        aft_table = [CORNER[0], CORNER[1], on_arc, (NOTCH_X, NOTCH_Y), on_side, CORNER[5]]
    bridge_ends = [(203.1, SLOT_Y[1]), (203.1, SLOT_Y[0])]                    # on the straight side: ends of the two bridge lines across the underside
    aft_aisle = mirror_y(CORNER)[::-1]                                        # aisle corners are whole (the first delivery notched them too, by mistake)
    half = aft_table + bridge_ends + aft_aisle
    return np.array(half + mirror_x(half)[::-1])


def inset(poly, d):
    """Mitred offset of a counter-clockwise polygon toward its inside."""
    if not d:
        return poly.copy()
    out = []
    for i in range(len(poly)):
        a, b, c = poly[i - 1], poly[i], poly[(i + 1) % len(poly)]
        n1 = np.array([-(b - a)[1], (b - a)[0]]) / np.linalg.norm(b - a)
        n2 = np.array([-(c - b)[1], (c - b)[0]]) / np.linalg.norm(c - b)
        out.append(b + d * (n1 + n2) / (1 + n1 @ n2))
    return np.array(out)


class Shells:
    def __init__(self):
        self.verts, self.faces = [], []

    def loft(self, rings, close=True):
        """rings: equal-length loops of 3D points; capped at both ends."""
        base, n = len(self.verts), len(rings[0])
        for ring in rings:
            self.verts.extend([tuple(map(float, p)) for p in ring])
        for k in range(len(rings) - 1):
            for i in range(n if close else n - 1):
                j = (i + 1) % n
                self.faces.append((base + k * n + i, base + k * n + j, base + (k + 1) * n + j, base + (k + 1) * n + i))
        self.faces.append(tuple(base + i for i in range(n))[::-1])
        self.faces.append(tuple(base + (len(rings) - 1) * n + i for i in range(n)))

    def loft_open_bottom(self, rings):
        """As loft, without the cap on the first ring; returns that ring's vertex indices."""
        base, n = len(self.verts), len(rings[0])
        self.loft(rings)
        del self.faces[-2]
        return list(range(base, base + n))

    def box(self, lo, hi):
        ring = lambda z: [(lo[0], lo[1], z), (hi[0], lo[1], z), (hi[0], hi[1], z), (lo[0], hi[1], z)]
        self.loft([ring(lo[2]), ring(hi[2])])

    def disc(self, x0, x1, axis, radius, sides=16):
        """Cylinder along X about (Y, Z) = axis."""
        ring = lambda x: [(x, axis[0] + radius * np.cos(a), axis[1] + radius * np.sin(a)) for a in np.linspace(0, 2 * np.pi, sides, endpoint=False)]
        self.loft([ring(x0), ring(x1)])

    def plate(self, x0, x1, profile):
        """Polygon in (Y, Z) extruded along X."""
        self.loft([[(x0, y, z) for y, z in profile], [(x1, y, z) for y, z in profile]])

    def mirrored(self):
        other = Shells()
        other.verts = [(2 * CX - x, y, z) for x, y, z in self.verts]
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
    row = dict(object=obj.name, action="add", finish=mat, materialSlots=[mat], uvLayer=layer_name, vertices=len(mesh.vertices),
               triangles=sum(len(p.vertices) - 2 for p in mesh.polygons), shapeKeys=0,
               boundsMin=np.round(verts.min(0), 4).tolist(), boundsMax=np.round(verts.max(0), 4).tolist())
    row.update(more)
    rows.append(row)
    return obj


def islands(bm):
    seen, out = set(), []
    weld = {}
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
    """Copy of a baseline object without the shells of CUT; returns (object, removed shells, welded bar geometry)."""
    src = bpy.data.objects[name]
    mesh = src.data.copy()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    removed, taken = {}, {}
    for group in islands(bm):
        pts = np.array([tuple(v.co) for f in group for v in f.verts]) * [1, -1, 1]
        for label, (lo, hi) in CUT[name].items():
            if np.abs(pts.min(0) - lo).max() < 0.02 and np.abs(pts.max(0) - hi).max() < 0.02:
                assert label not in removed, label
                removed[label] = dict(faces=len(group), triangles=sum(len(f.verts) - 2 for f in group),
                                      boundsMin=np.round(pts.min(0), 4).tolist(), boundsMax=np.round(pts.max(0), 4).tolist())
                taken[label] = [[tuple(np.array(v.co) * [1, -1, 1]) for v in f.verts] for f in group]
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
    return obj, removed, taken, slots


def welded(polys, flip=False):
    """Shells from loose polygons (ship cm), optionally mirrored about the pan centre."""
    out, index = Shells(), {}
    for poly in polys:
        face = []
        for p in poly:
            p = (2 * CX - p[0], p[1], p[2]) if flip else p
            key = tuple(round(c, 3) for c in p)
            if key not in index:
                index[key] = len(out.verts)
                out.verts.append(tuple(float(c) for c in p))
            face.append(index[key])
        out.faces.append(tuple(face[::-1] if flip else face))
    return out


def rim_piece(path, ends):
    """Rim section swept along a path on the pan outline (outward offset o, Z)."""
    section = [(1.13, 45.21), (1.4, 45.48), (1.4, 45.98), (1.13, 46.25), (0.01, 46.25), (-0.38, 45.4), (-0.72, 45.21)]     # inner faces 0.06 to 0.13 off the pan bevel
    path = np.array(path, dtype=float)
    rings = []
    for i, p in enumerate(path):
        before = path[i] - path[i - 1] if i else path[1] - path[0]
        after = path[i + 1] - path[i] if i < len(path) - 1 else path[-1] - path[-2]
        n1 = np.array([before[1], -before[0]]) / np.linalg.norm(before)          # outward: right of a counter-clockwise path
        n2 = np.array([after[1], -after[0]]) / np.linalg.norm(after)
        m = (n1 + n2) / (1 + n1 @ n2)
        rings.append([(p[0] + m[0] * o, p[1] + m[1] * o, z) for o, z in section])
    shells = Shells()
    shells.loft(rings)
    return shells


def slotted_pan():
    """Pan lofted through LEVELS; its underside is written out as bands and bridges round the two relief slots.

    Underside (Z 45.0): an aisle band (Y below the slots), a table band (Y beyond them) and, between the two bridge
    lines Y = SLOT_Y[0] and SLOT_Y[1], three bridge faces: side to aft slot, slot to slot, forward slot to side.
    Each slot: a 0.06 chamfer at both Y ends of the mouth, an arch about the link pin, two flat side walls that carry
    on the cheeks' inner faces (the cheeks cover those two mouth edges, so they have no chamfer).
    """
    pan, ring_xy = Shells(), outline(True)
    bottom = pan.loft_open_bottom([[(x, y, z) for x, y in inset(ring_xy, d)] for z, d in LEVELS])
    z0 = LEVELS[0][0]
    at = lambda x, y: next(i for i in bottom if abs(pan.verts[i][0] - x) < 1e-6 and abs(pan.verts[i][1] - y) < 1e-6)
    xs = [SLOT_X[0], SLOT_X[1], 2 * CX - SLOT_X[1], 2 * CX - SLOT_X[0]]
    side = min(pan.verts[i][0] for i in bottom)                                # X of the underside's aft straight edge
    corner = {}
    for y in SLOT_Y:
        corner[(side, y)], corner[(2 * CX - side, y)] = at(side, y), at(2 * CX - side, y)
        for x in xs:
            corner[(x, y)] = len(pan.verts)
            pan.verts.append((x, y, z0))
    line = lambda y: [corner[(x, y)] for x in [side] + xs + [2 * CX - side]]    # aft to forward along a bridge line
    a0, f0, a1, f1 = bottom.index(corner[(side, SLOT_Y[0])]), bottom.index(corner[(2 * CX - side, SLOT_Y[0])]), \
        bottom.index(corner[(side, SLOT_Y[1])]), bottom.index(corner[(2 * CX - side, SLOT_Y[1])])
    assert a1 < a0 < f0 < f1, (a1, a0, f0, f1)                                 # the ring runs counter-clockwise from the table edge
    aisle = bottom[a0:f0 + 1] + line(SLOT_Y[0])[::-1][1:-1]                    # ring from the aft end to the forward end, back along the line
    table = bottom[f1:] + bottom[:a1 + 1] + line(SLOT_Y[1])[1:-1]
    pan.faces.append(tuple(aisle[::-1]))                                       # facing down
    pan.faces.append(tuple(table[::-1]))
    lo, hi = line(SLOT_Y[0]), line(SLOT_Y[1])
    for k in (0, 2, 4):                                                        # the three bridges
        pan.faces.append((lo[k], hi[k], hi[k + 1], lo[k + 1]))
    half_angle = np.arcsin((z0 + SLOT_CHAMFER - LINK_PIN[1]) / SLOT_R)
    arch = [(LINK_PIN[0] + SLOT_R * np.cos(t), LINK_PIN[1] + SLOT_R * np.sin(t)) for t in np.linspace(np.pi - half_angle, half_angle, 11)]
    slots = []
    for xa, xb in ((xs[0], xs[1]), (xs[2], xs[3])):
        wall = {}
        for x in (xa, xb):
            inner = []
            for y, z in arch:
                inner.append(len(pan.verts))
                pan.verts.append((x, float(y), float(z)))
            wall[x] = [corner[(x, SLOT_Y[0])]] + inner + [corner[(x, SLOT_Y[1])]]
        for i in range(len(wall[xa]) - 1):                                     # chamfers and arch, facing into the slot
            pan.faces.append((wall[xa][i], wall[xa][i + 1], wall[xb][i + 1], wall[xb][i]))
        pan.faces.append(tuple(wall[xa]))                                      # side walls
        pan.faces.append(tuple(wall[xb][::-1]))
        slots.append(dict(x=[xa, xb], mouthY=[round(v, 4) for v in SLOT_Y], roofZ=round(LINK_PIN[1] + SLOT_R, 4),
                          plateLeftAboveRoofCm=round(LEVELS[-1][0] - LINK_PIN[1] - SLOT_R, 4)))
    return pan, slots


def bracket():
    """Aft link bracket: foot under the pan, cheek between the two bars, two rivet heads."""
    s = Shells()
    s.plate(203.55, 203.85, [(182.2, 45.0), (182.2, 42.4), (183.6, 41.45), (187.0, 41.45), (193.4, 43.7), (193.4, 46.0),
                             (192.9, 46.5), (190.7, 46.5), (189.95, 45.75), (189.95, 45.0)])
    s.box((203.85, 181.5, 44.72), (207.9, 188.2, 45.0))
    for y in (183.3, 186.6):
        ring = lambda z, r: [(205.9 + r * np.cos(a), y + r * np.sin(a), z) for a in np.linspace(0, 2 * np.pi, 12, endpoint=False)]
        s.loft([ring(44.6, 0.22), ring(44.64, 0.3), ring(44.72, 0.3)])
    return s


def hardware():
    """Aft pivot hardware: per pin a cap outside the bar, a washer and spacer to the cheek, a set head on the cheek."""
    s = Shells()
    s.disc(202.05, 202.27, LOWER, 0.85)                   # cap on the long bar's outer face
    s.disc(203.03, 203.18, LOWER, 0.8)                    # washer between the long bar and the cheek
    s.disc(203.18, 203.55, LOWER, 0.4)                    # pin shank in the gap
    s.disc(203.85, 204.0, LOWER, 0.65)                    # set head on the cheek's inboard face
    s.disc(203.37, 203.55, UPPER, 0.65)                   # set head on the cheek's outboard face
    s.disc(203.85, 204.0, UPPER, 0.8)                     # washer between the cheek and the short bar
    s.disc(204.0, 204.44, UPPER, 0.4)                     # pin shank in the gap
    s.disc(205.2, 205.42, UPPER, 0.85)                    # cap on the short bar's inboard face
    return s


def main():
    global coll
    package = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    source = Path(bpy.data.filepath)
    base_hash, changes_hash = digest(source), digest(source.with_name("changes.json"))
    base_rows = {r["object"]: r for r in json.loads(source.with_name("changes.json").read_bytes())["changes"]}
    coll = bpy.data.collections.new(f"{TAG} | folding seat frame")
    bpy.context.scene.collection.children.link(coll)

    kept, cut_report = {}, {}
    frame, cut_report[FRAME], taken, frame_slots = retained(FRAME, f"{TAG} | Table retained | mat_0233")
    pins, cut_report[PINS], _, pin_slots = retained(PINS, f"{TAG} | Table retained | mat_0002")
    rim_src = bpy.data.objects[RIM]
    rim_info = dict(triangles=sum(len(p.vertices) - 2 for p in rim_src.data.polygons))
    originals = {n: dict(zone=base_rows[n]["zone"], finish=base_rows[n]["finish"], support=base_rows[n].get("support"),
                         uvLayers=[l.name for l in bpy.data.objects[n].data.uv_layers],
                         triangles=sum(len(p.vertices) - 2 for p in bpy.data.objects[n].data.polygons),
                         boundsMin=np.round((np.array([tuple(v.co) for v in bpy.data.objects[n].data.vertices]) * [1, -1, 1]).min(0), 4).tolist(),
                         boundsMax=np.round((np.array([tuple(v.co) for v in bpy.data.objects[n].data.vertices]) * [1, -1, 1]).max(0), 4).tolist())
                 for n in (FRAME, PINS, RIM)}
    for obj in list(bpy.data.objects):
        if obj not in (frame, pins):
            bpy.data.objects.remove(obj, do_unlink=True)
    for block in (bpy.data.collections,):
        for item in list(block):
            if item is not coll:
                block.remove(item)
    for mesh in list(bpy.data.meshes):
        if not mesh.users:
            bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        if not mat.name.startswith("blank "):
            bpy.data.materials.remove(mat)
    for mat in bpy.data.materials:
        mat.name = mat.name[6:]
    for obj, name, slots in ((frame, FRAME, frame_slots), (pins, PINS, pin_slots)):
        coll.objects.link(obj)
        assert [m.name for m in obj.data.materials] == slots
        pts = np.array([tuple(v.co) for v in obj.data.vertices]) * [1, -1, 1]
        rows.append(dict(object=obj.name, action="add", finish=originals[name]["finish"], materialSlots=slots,
                         uvLayer=originals[name]["uvLayers"][0], vertices=len(obj.data.vertices),
                         triangles=sum(len(p.vertices) - 2 for p in obj.data.polygons), shapeKeys=0,
                         boundsMin=np.round(pts.min(0), 4).tolist(), boundsMax=np.round(pts.max(0), 4).tolist(),
                         zone=originals[name]["zone"], support=originals[name]["support"], replaces=name, moves=False,
                         purpose="the retained table mesh without the stool shells listed in 'cut'; every other face unchanged",
                         cut=cut_report[name]))

    frame_finish, frame_zone, layer = originals[FRAME]["finish"], originals[FRAME]["zone"], originals[FRAME]["uvLayers"][0]
    seat = dict(zone=frame_zone, support="folding stool frame", moves=False)

    pan, slots = slotted_pan()
    emit("seat pan", frame_finish, layer, pan, dict(seat, replaces=FRAME + " [pan plate]", reliefSlots=dict(
         forWhat="H14 | Dining | locking link and .001 (moving joints, read only): the end of each link stood 0.61 cm into the plate",
         pin=dict(yz=list(LINK_PIN), note="axis along X, from the baseline pin heads H23 | Dining | link pin head"),
         section="arch of radius %.2f about the pin; the link end sweeps radius 1.59 about it, leaving 0.21 all round" % SLOT_R,
         sideWalls="X %.2f and %.2f (mirrored forward): the inner faces of the two link seat cheeks, 0.075 from the 1.65 cm rod each side" % SLOT_X,
         mouthChamferCm=SLOT_CHAMFER, chamferNote="on the two Y ends of the mouth; the two X edges lie under the cheeks", slots=slots,
         built="written into the underside as bands, bridges, arch and walls (slotted_pan); no boolean, no cover plate"),
         purpose="pan with the measured section and outline; both table-side corners relieved (X within 2.5 cm of the side, Y beyond 189.6) "
                 "so the short link bar's eye, the upper pin and the bracket ear no longer stand inside the plate",
         contact="top face Z 47.00 carries the H22 cushion and edge strip, as before"))

    full = outline(False)
    aft_cut, table_cut = (203.1, 185.0), (206.3, 193.24 + (206.3 - 205.82) * 0.94 / 1.84)
    corner_aisle = mirror_y(CORNER)[::-1]                                              # aft aisle-side corner, going round
    aisle_path = [aft_cut] + corner_aisle + mirror_x(corner_aisle)[::-1] + [(2 * CX - aft_cut[0], aft_cut[1])]
    table_path = [(2 * CX - table_cut[0], table_cut[1]), (2 * CX - 207.66, 194.18), (2 * CX - 209.7, 194.5), (209.7, 194.5), (207.66, 194.18), table_cut]
    rim_rows = dict(zone=base_rows[RIM]["zone"], support=base_rows[RIM].get("support"), moves=False, replaces=RIM)
    emit("seat rim, aisle side", base_rows[RIM]["finish"], originals[RIM]["uvLayers"][0], rim_piece(aisle_path, None),
         dict(rim_rows, purpose="rim round the aisle edge and both sides, ending at Y 185.0 short of the link bars; its inner faces follow the pan's bevel instead of standing in it"))
    emit("seat rim, table side", base_rows[RIM]["finish"], originals[RIM]["uvLayers"][0], rim_piece(table_path, None),
         dict(rim_rows, purpose="rim along the table edge between the two link corners (X 206.3 to 249.7)"))

    bars = {"link bar, long, aft": (taken["long link bar, aft"], False), "link bar, short, aft": (taken["short link bar, aft"], False),
            "link bar, long, forward": (taken["long link bar, aft"], True), "link bar, short, forward": (taken["short link bar, aft"], True)}
    for label, (polys, flip) in bars.items():
        emit(label, frame_finish, layer, welded(polys, flip),
             dict(seat, moves="swings about the pivot axes when the stool folds; no fold data in the repository",
                  replaces=FRAME + (" [long link bar, forward + short link bar, forward]" if flip else f" [{label.split(',')[1].strip()} link bar, aft]"),
                  purpose="mirror image of the aft bar: the baseline pair was a translated copy, which put the long bar inside the pan outline" if flip
                  else "the baseline bar, same vertices, as its own object",
                  pivots=dict(seatEnd=list(LOWER if "long" in label else UPPER), frame="Y, Z; axis along X")))
    for side, flip in (("aft", False), ("forward", True)):
        b, h = bracket(), hardware()
        emit(f"link bracket, {side}", frame_finish, layer, b.mirrored() if flip else b,
             dict(seat, replaces=FRAME + f" [link bracket block, {side}]",
                  purpose="foot riveted under the pan (Z 44.72 to 45.00), cheek between the two bars carrying both pins, ear rising into the corner relief for the upper pin",
                  contact="foot top on the pan underside Z 45.00; cheek faces 0.52 and 0.59 cm from the bars, taken up by the washers"))
        emit(f"pivot hardware, {side}", originals[PINS]["finish"], originals[PINS]["uvLayers"][0], h.mirrored() if flip else h,
             dict(zone=originals[PINS]["zone"], support="link bracket cheek and link bars", moves=False,
                  replaces=PINS + f" [lower pivot boss, {side} + upper pivot boss, {side}]",
                  purpose="caps, washers, visible pin shanks and set heads on the two original axes; the bosses they replace were 3.3 cm drums through bars, bracket, pan and rim",
                  pivots=dict(lower=list(LOWER), upper=list(UPPER), frame="Y, Z; axis along X")))

    for block in (bpy.data.images, bpy.data.worlds, bpy.data.cameras, bpy.data.lights, bpy.data.brushes, bpy.data.palettes, bpy.data.linestyles,
                  bpy.data.node_groups, bpy.data.actions, bpy.data.texts):
        for item in list(block):
            block.remove(item)
    out = package / "K01-HAB-H22-frame.blend"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True, copy=True)
    assert digest(source) == base_hash, "baseline changed"

    seat_load = package.parent / "candidate-h22-seat-load"
    delete = [dict(object=n, zone=originals[n]["zone"], finish=originals[n]["finish"], uvLayers=originals[n]["uvLayers"], triangles=originals[n]["triangles"],
                   boundsMin=originals[n]["boundsMin"], boundsMax=originals[n]["boundsMax"],
                   replacedBy=[r["object"] for r in rows if str(r.get("replaces", "")).startswith(n)]) for n in (FRAME, PINS, RIM)]
    record = dict(
        ticket=TICKET, author="Claude", installed=False, library=out.name, librarySHA256=digest(out), collection=coll.name,
        frame="ship cm, +X nose, +Y starboard, Z up; the .blend stores y = -ship Y (as the baseline); 'aft' is the low-X side of the stool",
        baseline=dict(model=source.name, modelSHA256=base_hash, changesSHA256=changes_hash),
        dependsOn=dict(ticket="ZG-K01-HAB-H22-SEAT-LOAD", receiptSHA256=digest(seat_load / "receipt.json"),
                       librarySHA256=json.loads((seat_load / "receipt.json").read_text(encoding="utf8"))["librarySHA256"],
                       note="apply the seat-load change list first or together; this library does not touch the cushion or the edge strip"),
        append=[r["object"] for r in rows], delete=delete,
        keep=[dict(what="H22 cushion and edge strip (seat-load), H23 | Table retained | mat_0019 (piping), mat_0000, fold hinges, legs, feet, locking links, H23 link seat cheeks, stiffener, rivets", why="not edited"),
              dict(what="table top, table-end hangers, washers and pivot bosses of the links (inside the two retained meshes)", why="kept face for face"),
              dict(what="part_00181 (table pedestal)", why="read only")],
        assembly=dict(pivotAxes=dict(lower=list(LOWER), upper=list(UPPER), frame="Y, Z; both along X; unchanged"),
                      barSlotsX=dict(aft=dict(long=[202.27, 203.03], short=[204.44, 205.2]), forward=dict(long=[252.97, 253.73], short=[250.8, 251.56]),
                                     baselineForward=dict(long=[250.87, 251.63], short=[253.04, 253.8])),
                      panRelief=dict(x=NOTCH_X, y=NOTCH_Y, note="aft corner; the forward one is its mirror about X 228"),
                      lockingLinkSlots=dict(pinYZ=list(LINK_PIN), radius=SLOT_R, x=[list(SLOT_X), [2 * CX - SLOT_X[1], 2 * CX - SLOT_X[0]]], mouthY=[round(v, 4) for v in SLOT_Y]),
                      fixedJoints=["leg sockets (retained mat_0233) set 0.4 cm into the pan underside", "fold hinge leaves (H14) set up to 1.03 cm into the pan underside",
                                   "link bracket feet riveted under the pan (two rivet heads each)", "link seat cheeks, stiffener and seat rivets (H23, not edited) on the underside Z 45.00"]),
        supersedes=dict(ticket="ZG-K01-HAB-H22-SEAT-FRAME", note="complete replacement of that library; same object names, materials, UV layers and replace protocol"),
        materialMap={r["object"]: dict(finish=r["finish"], uvLayer=r["uvLayer"], zone=r["zone"]) for r in rows},
        uvNote="new parts carry a box projection at 1 unit = 32 cm in the layer the replaced mesh used; the two retained meshes keep their own UVs",
        changes=rows, triangles=dict(added=sum(r["triangles"] for r in rows), deleted=sum(d["triangles"] for d in delete)))
    (package / "changes-h22-frame.json").write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print("FRAME BUILD", len(rows), "objects", record["triangles"])
    for r in rows:
        print(" ", r["object"], r["vertices"], r["triangles"], r["boundsMin"], r["boundsMax"])


if __name__ == "__main__":
    main()
