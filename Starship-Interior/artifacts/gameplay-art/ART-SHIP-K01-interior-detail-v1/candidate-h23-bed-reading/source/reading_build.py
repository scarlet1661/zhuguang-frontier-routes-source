"""Builds K01-HAB-H23-reading.blend: four case-bound manuals and two sliding stops for the bedhead book cradle.

blender <baseline .blend> --python reading_build.py -- <package dir>          (the baseline is read, never saved)

Ship cm, +X nose, +Y starboard, Z up; the library stores y = -ship Y, as the baseline does. The niche opens toward
+Y (the aisle): a book's spine faces +Y, its fore-edge the wall. Before anything is built the neighbours and the 28
old book objects are written to context/baseline.npz for reading_check.py.

Book-local frame: x across the thickness (ship X), y from the spine's apex (0) back to the fore-edge (negative),
z up from the tray.
"""
import hashlib
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
import bmesh
import bpy
import numpy as np

TICKET, TAG, ZONE = "ZG-K01-HAB-H23-BED-READING", "H23", "Sleep"
BOX_LO, BOX_HI = np.array([288.0, -300.0, 100.0]), np.array([352.0, -255.0, 140.0])
OLD_KINDS = ("H14 | Sleep | paper block", "H14 | Sleep | binding board", "H14 | Sleep | rounded spine", "H14 | Sleep | foil line")
TRAY_Z = 105.2                    # tray top (Tools/K01Bedding/reading_zone_b_niche.py, TRAY_Z; the baseline's own cradle rows say the same)
SPINE_Y = -279.62                 # front of the old spines: 1.14 cm behind the keeper's sleeve
BAR = dict(y=-277.40, z=113.45, r=1.08)      # keeper sleeve, from H18 | Book cradle | bound sleeve
J, SH, GROOVE, WALL, BULGE, BOARD, SQUARE = 1.0, 0.62, 0.18, 0.10, 0.03, 0.28, 0.30
# label, finish, thickness, depth (apex to fore-edge), height, apex behind SPINE_Y, board corner radius
BOOKS = [dict(n=1, finish="mat_0012", t=3.4, d=11.4, h=23.4, back=0.25, corner=0.30, use="some use: corners eased, one slip tucked inside the back cover"),
         dict(n=2, finish="graphite", t=4.4, d=10.8, h=22.0, back=0.50, corner=0.12, use="little use: square and tight"),
         dict(n=3, finish="Canvas1036", t=5.2, d=11.5, h=24.0, back=0.00, corner=0.55, split=0.56, open=np.radians(2.2),
              use="the working copy: back cover and the leaves behind the marker stand open 2.2 degrees, card marker, rounded corners"),
         dict(n=4, finish="Anodic1036", t=2.5, d=10.2, h=20.2, back=0.35, corner=0.08, use="unused: thin, square")]
ROW_X0, GAP = 311.6, 0.10
rows, coll = [], None


def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


class Shells:
    def __init__(self):
        self.verts, self.faces = [], []

    def loft(self, rings):
        base, n = len(self.verts), len(rings[0])
        for ring in rings:
            self.verts.extend([tuple(map(float, p)) for p in ring])
        for k in range(len(rings) - 1):
            for i in range(n):
                j = (i + 1) % n
                self.faces.append((base + k * n + i, base + k * n + j, base + (k + 1) * n + j, base + (k + 1) * n + i))
        self.faces.append(tuple(base + i for i in range(n))[::-1])
        self.faces.append(tuple(base + (len(rings) - 1) * n + i for i in range(n)))

    def strip(self, outer, inner, z0, z1):
        """Solid between two open polylines of equal length in (x, y), from z0 to z1: quads only."""
        base, n = len(self.verts), len(outer)
        for z in (z0, z1):
            self.verts.extend([(float(x), float(y), z) for x, y in outer])
            self.verts.extend([(float(x), float(y), z) for x, y in inner])
        o0, i0, o1, i1 = base, base + n, base + 2 * n, base + 3 * n
        for k in range(n - 1):
            self.faces += [(o0 + k, o0 + k + 1, o1 + k + 1, o1 + k), (i0 + k + 1, i0 + k, i1 + k, i1 + k + 1),
                           (o1 + k, o1 + k + 1, i1 + k + 1, i1 + k), (o0 + k + 1, o0 + k, i0 + k, i0 + k + 1)]
        self.faces += [(o0, o1, i1, i0), (o0 + n - 1, i0 + n - 1, i1 + n - 1, o1 + n - 1)]

    def ring_solid(self, outer, inner, x0, x1):
        """Solid between two closed loops of equal length in (y, z), from x0 to x1."""
        base, n = len(self.verts), len(outer)
        for x in (x0, x1):
            self.verts.extend([(x, float(y), float(z)) for y, z in outer])
            self.verts.extend([(x, float(y), float(z)) for y, z in inner])
        o0, i0, o1, i1 = base, base + n, base + 2 * n, base + 3 * n
        for k in range(n):
            j = (k + 1) % n
            self.faces += [(o0 + k, o0 + j, o1 + j, o1 + k), (i0 + j, i0 + k, i1 + k, i1 + j), (o1 + k, o1 + j, i1 + j, i1 + k), (o0 + j, o0 + k, i0 + k, i0 + j)]

    def moved(self, fn, start=0):
        self.verts[start:] = [fn(v) for v in self.verts[start:]]


def rounded(y0, y1, z0, z1, radii, steps=5):
    """Rectangle in (y, z) with one radius per corner: (y0,z0), (y1,z0), (y1,z1), (y0,z1)."""
    out = []
    for (cy, cz, a0), r in zip(((y0, z0, 180), (y1, z0, 270), (y1, z1, 0), (y0, z1, 90)), radii):
        sy, sz = (1 if cy == y0 else -1), (1 if cz == z0 else -1)
        for a in np.radians(np.linspace(a0, a0 + 90, steps + 1)):
            out.append((cy + sy * r + r * np.cos(a), cz + sz * r + r * np.sin(a)))
    return out


def case_profile(h):
    """Outer and inner polylines of the spine piece in (x, y): hinge, French groove, shoulder, rounded hollow back."""
    def side(sign, wall):
        return [(sign * (h - 0.02 - wall), -J), (sign * (h - GROOVE - wall), -J + 0.18), (sign * (h - GROOVE - wall), -J + 0.45), (sign * (h + BULGE - wall), -J + SH)]

    def arc(wall):
        return [((h + BULGE - wall) * np.cos(a), -J + SH + (J - SH - wall) * np.sin(a)) for a in np.linspace(np.pi, 0, 15)[1:-1]]
    return side(-1, 0) + arc(0) + side(1, 0)[::-1], side(-1, WALL) + arc(WALL) + side(1, WALL)[::-1]


def leaves(s, x0, x1, hx, d, h):
    """Text block from x0 to x1 as gathered sections: a shallow groove between sections, rounded back, hollow fore-edge."""
    count = max(2, int(round((x1 - x0) / 0.34)))
    edges = np.linspace(x0, x1, count + 1)
    stations = []
    for k, x in enumerate(edges):
        if k:
            stations.append((x - 0.05, 0.0))
        stations.append((x, 0.035))
        if k < count:
            stations.append((x + 0.05, 0.0))
    rings = []
    for x, inset in stations:
        u = min(1.0, abs(x) / hx)
        fore = -d + SQUARE + 0.18 * (1 - u * u) + inset
        back = -J + SH + 0.20 * np.sqrt(1 - u * u) - inset
        rings.append([(x, fore, SQUARE + inset), (x, back, SQUARE + inset), (x, back, h - SQUARE - inset), (x, fore, h - SQUARE - inset)])
    s.loft(rings)
    return count


def book(spec, left):
    """Returns (case shells, page shells, marker shells or None, facts) in ship cm; left = X of the left board's outer face."""
    t, d, h = spec["t"], spec["d"], spec["h"]
    half, hx = t / 2, t / 2 - BOARD - 0.01                  # the leaves stop 0.01 cm short of each board: no coincident faces
    case, pages, marker = Shells(), Shells(), None
    outer, inner = case_profile(half)
    case.strip(outer, inner, 0.0, h)
    r = spec["corner"]
    opened = "open" in spec
    case.loft([[(x, y, z) for y, z in rounded(-d, -J, 0.0, h, (r, 0.05, 0.05, r))] for x in (-half, -half + BOARD)])
    turn_from = len(case.verts)
    front = -J - (0.02 if opened else 0.0)
    case.loft([[(x, y, z) for y, z in rounded(-d, front, 0.0, h, (r, 0.05, 0.05, r))] for x in (half - BOARD, half)])
    facts = dict(sections=0)
    if opened:
        cut = -hx + spec["split"] * 2 * hx
        facts["sections"] = leaves(pages, -hx, cut, hx, d, h)
        page_from = len(pages.verts)
        facts["sections"] += leaves(pages, cut + 0.03, hx, hx, d, h)
        px, py, c, sn = half - 0.14, -J, np.cos(spec["open"]), np.sin(spec["open"])
        turn = lambda v: (px + (v[0] - px) * c - (v[1] - py) * sn, py + (v[0] - px) * sn + (v[1] - py) * c, v[2])
        case.moved(turn, turn_from)
        pages.moved(turn, page_from)
        marker = Shells()
        marker.loft([[(x, y, z) for y, z in rounded(-d + 0.9, -d + 6.9, h - SQUARE - 15.5, h - SQUARE + 1.5, (0.1, 0.1, 0.35, 0.35), 3)] for x in (cut + 0.008, cut + 0.068)])
        facts.update(openAtForeEdgeCm=round(float(0.03 + (d - J) * sn), 3), hinge="back board and the leaves behind the marker turned about the back hinge (local x %.2f, y %.2f)" % (px, py),
                     markerAboveBoardsCm=1.2)
    elif spec["n"] == 1:
        facts["sections"] = leaves(pages, -hx, hx - 0.07, hx, d, h)
        pages.loft([[(x, y, z) for y, z in rounded(-d + 1.2, -d + 4.4, h - 9.0, h + 0.55, (0.05, 0.05, 0.05, 0.05), 2)] for x in (hx - 0.06, hx - 0.006)])
        facts["slipAboveBoardsCm"] = 0.55
    else:
        facts["sections"] = leaves(pages, -hx, hx, hx, d, h)
    place = lambda v: (left + half + v[0], SPINE_Y - spec["back"] + v[1], TRAY_Z + v[2])
    for s in (case, pages, marker):
        if s:
            s.moved(place)
    facts.update(seat=[round(left + half, 3), round(SPINE_Y - spec["back"], 3), TRAY_Z], thicknessCm=t, depthCm=d, heightCm=h,
                 boardCm=BOARD, squaresCm=SQUARE, jointGrooveCm=GROOVE, cornerRadiusCm=r, spineFrontY=round(SPINE_Y - spec["back"], 3), use=spec["use"])
    return case, pages, marker, facts


def stop(face_x, sign):
    """Sliding stop on the keeper's sleeve: split collar, paddle against the outer board, thumb screw. sign = -1 on the low-X end."""
    s = Shells()
    x0, x1 = sorted((face_x + sign * GAP, face_x + sign * (GAP + 0.3)))
    mid = (x0 + x1) / 2
    a, r = 1.5, 0.5

    def square(theta):
        c, sn = np.cos(theta), np.sin(theta)
        k = a / max(abs(c), abs(sn))
        if abs(k * c) > a - r and abs(k * sn) > a - r:
            cy, cz = np.sign(c) * (a - r), np.sign(sn) * (a - r)
            along = c * cy + sn * cz
            k = along + np.sqrt(r * r - (cy * cy + cz * cz - along * along))
        return BAR["y"] + k * c, BAR["z"] + k * sn
    angles = np.linspace(0, 2 * np.pi, 40, endpoint=False)
    s.ring_solid([square(t) for t in angles], [(BAR["y"] + (BAR["r"] + 0.02) * np.cos(t), BAR["z"] + (BAR["r"] + 0.02) * np.sin(t)) for t in angles], mid - 0.7, mid + 0.7)
    s.loft([[(x, y, z) for y, z in rounded(-285.6, BAR["y"] - a, 110.6, 116.3, (1.0, 0.05, 0.05, 1.0), 4)] for x in (x0, x1)])
    ring = lambda z, rad: [(mid + rad * np.cos(t), BAR["y"] + rad * np.sin(t), z) for t in np.linspace(0, 2 * np.pi, 12, endpoint=False)]
    top = BAR["z"] + a
    s.loft([ring(top, 0.42), ring(top + 0.5, 0.42), ring(top + 0.5, 0.75), ring(top + 0.8, 0.75), ring(top + 0.86, 0.68)])
    return s, dict(paddleX=[round(x0, 3), round(x1, 3)], collarX=[round(mid - 0.7, 3), round(mid + 0.7, 3)], boreCm=round(2 * (BAR["r"] + 0.02), 3), sleeveCm=round(2 * BAR["r"], 3))


def emit(label, mat, shells, more):
    verts = np.array(shells.verts, dtype=float)
    mesh = bpy.data.meshes.new(label)
    mesh.from_pydata(verts.tolist(), [], shells.faces)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.normal_update()
    assert bm.calc_volume(signed=True) > 0 and all(e.is_manifold for e in bm.edges), label
    assert not [f for f in bm.faces if f.calc_area() < 1e-9], label
    for v in bm.verts:
        v.co.y *= -1
    bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(bpy.data.materials.get(mat) or bpy.data.materials.new(mat))
    mesh.update()
    layer = mesh.uv_layers.new(name="Surface")
    # 1 unit = 32 cm. V runs up the book on every upright face and toward the spine on the head and tail;
    # U runs along the board's depth on the sides and across the thickness elsewhere.
    for poly in mesh.polygons:
        drop = int(np.argmax(np.abs(poly.normal)))
        u_axis, v_axis = ((1, 2), (0, 2), (0, 1))[drop]
        for li in poly.loop_indices:
            co = mesh.vertices[mesh.loops[li].vertex_index].co
            layer.data[li].uv = (co[u_axis] / 32.0, co[v_axis] / 32.0)
    obj = bpy.data.objects.new(f"{TAG} | {ZONE} | {label}", mesh)
    coll.objects.link(obj)
    obj["h23_ticket"] = TICKET
    row = dict(object=obj.name, action="add", zone=ZONE, finish=mat, materialSlots=[mat], uvLayer="Surface", origin=[0.0, 0.0, 0.0],
               vertices=len(mesh.vertices), triangles=sum(len(p.vertices) - 2 for p in mesh.polygons), shapeKeys=0,
               boundsMin=np.round(verts.min(0), 4).tolist(), boundsMax=np.round(verts.max(0), 4).tolist())
    row.update(more)
    rows.append(row)
    return obj


def context(package):
    """Neighbours and the old books, in ship cm, for the check."""
    arrays, listing = {}, []
    for obj in bpy.data.objects:
        if obj.type != "MESH" or obj.name.startswith("keep-out") or not len(obj.data.vertices):
            continue
        m = np.array(obj.matrix_world)
        v = (np.array([tuple(p.co) for p in obj.data.vertices]) @ m[:3, :3].T + m[:3, 3]) * [1, -1, 1]
        if (v.max(0) < BOX_LO).any() or (v.min(0) > BOX_HI).any() or (v.max(0) - v.min(0)).max() > 400:
            continue
        obj.data.calc_loop_triangles()
        key = "m%03d" % len(listing)
        arrays[key + "_v"], arrays[key + "_t"] = v.astype(np.float64), np.array([tuple(t.vertices) for t in obj.data.loop_triangles], dtype=np.int32)
        listing.append(dict(object=obj.name, key=key, old=obj.name.startswith(OLD_KINDS), triangles=len(obj.data.loop_triangles),
                            materials=[s.material.name if s.material else None for s in obj.material_slots], uvLayers=[l.name for l in obj.data.uv_layers],
                            origin=[round(c, 4) for c in obj.location], boundsMin=np.round(v.min(0), 4).tolist(), boundsMax=np.round(v.max(0), 4).tolist()))
    (package / "context").mkdir(exist_ok=True)
    np.savez_compressed(package / "context/baseline.npz", **arrays)
    return listing


def main():
    global coll
    package = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    source = Path(bpy.data.filepath)
    base_hash, changes_hash = digest(source), digest(source.with_name("changes.json"))
    base_rows = {r["object"]: r for r in json.loads(source.with_name("changes.json").read_bytes())["changes"]}
    listing = context(package)
    old = [r for r in listing if r["old"]]
    assert len(old) == 28, len(old)
    (package / "context/baseline.json").write_text(json.dumps(dict(
        source=source.name, sourceSHA256=base_hash, changesSHA256=changes_hash, box=dict(lo=BOX_LO.tolist(), hi=BOX_HI.tolist()),
        frame="ship cm; arrays already in ship Y", leftOut="keep-out boxes; meshes longer than 400 cm (hull, pressure liner)", objects=listing), ensure_ascii=False, indent=1) + "\n", encoding="utf8")

    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for block in (bpy.data.collections, bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.worlds, bpy.data.cameras, bpy.data.lights, bpy.data.node_groups,
                  bpy.data.actions, bpy.data.texts, bpy.data.brushes, bpy.data.palettes, bpy.data.linestyles):
        for item in list(block):
            block.remove(item)
    coll = bpy.data.collections.new(f"{TAG} | bedhead reading set")
    bpy.context.scene.collection.children.link(coll)

    left, placed = ROW_X0, []
    for spec in BOOKS:
        case, pages, marker, facts = book(spec, left)
        name = f"manual {spec['n']}"
        was = [r["object"] for r in old if facts["seat"] and r["materials"] == [spec["finish"]]]
        common = dict(support=f"tray top Z {TRAY_Z}: both boards' tail edges stand on it", fixing="loose; held by the keeper bar in front and the two sliding stops", moves=False, book=facts)
        emit(f"{name}, case", spec["finish"], case, dict(common, replaces=was,
             purpose="case binding as one object of three closed shells: two boards and the spine piece (hinge, French groove, shoulder, rounded hollow back); "
                     "the boards stand 0.3 cm proud of the leaves at head, tail and fore-edge",
             shells="the boards' hinge ends lie against the spine piece's two ends (coplanar contact, no overlap)"))
        emit(f"{name}, leaves", "Ivory1036", pages, dict(common, replaces=["one of the four H14 | Sleep | paper block objects"],
             purpose="text block in %d gathered sections with a shallow groove between sections, rounded back, hollow fore-edge" % facts["sections"]))
        if marker:
            emit(f"{name}, marker", "graphite", marker, dict(common, support="held between the leaves where the book stands open", replaces=[],
                 purpose="card marker, 0.06 cm thick, 1.2 cm above the boards at the head"))
        placed.append((left, left + spec["t"]))
        left += spec["t"] + GAP + (0.45 if "open" in spec else 0.0)
    for label, face, sign in (("book stop, aft", placed[0][0], -1), ("book stop, forward", left - GAP, 1)):
        s, facts = stop(face, sign)
        emit(label, "Anodic1036", s, dict(support="clamped on the keeper's sleeve (H18 | Book cradle | bound sleeve, read only)", fixing="thumb screw; slides along the sleeve when slack",
             moves=False, replaces=[], stop=facts,
             purpose="keeps the shorter row of four upright between the keeper's ends: collar with a 2.20 cm bore on the 2.16 cm sleeve, paddle 0.1 cm from the outer board, thumb screw",
             optional="a separate object: leave both stops out and the books still seat, but nothing holds the row sideways (the old row had nothing either)"))

    out = package / "K01-HAB-H23-reading.blend"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(out), compress=True, copy=True)
    assert digest(source) == base_hash, "baseline changed"

    delete = [dict(object=r["object"], zone=base_rows[r["object"]]["zone"], finish=base_rows[r["object"]]["finish"], uvLayers=r["uvLayers"], origin=r["origin"],
                   triangles=r["triangles"], boundsMin=r["boundsMin"], boundsMax=r["boundsMax"],
                   why="decorative line, not replaced" if "foil line" in r["object"] else "replaced by the manual of the same finish" if r["materials"] != ["Ivory1036"] else "replaced by the manuals' leaves")
              for r in sorted(old, key=lambda r: r["object"])]
    record = dict(
        ticket=TICKET, author="Claude", installed=False, library=out.name, librarySHA256=digest(out), collection=coll.name,
        frame="ship cm, +X nose, +Y starboard, Z up; the .blend stores y = -ship Y (as the baseline); every object's origin is the ship origin, as the baseline's are",
        baseline=dict(model=source.name, modelSHA256=base_hash, changesSHA256=changes_hash),
        append=[r["object"] for r in rows], delete=delete,
        keep=[dict(what="H18 | Book cradle (keeper, bound sleeve, feet, spigots), H18 | Tape cradle, the optic pod and tray (part_02638, part_00155), the upholstered back (part_00153)", why="not edited"),
              dict(what="part_01301 piece behind the books (X 281 to 319, Y -292.9 to -291.4, Z 107.4 to 108.6)", why="read only; the old leaves stood 1.29 cm into it, the new books stop short of it")],
        shipMeshes=dict(note="none of the 28 old objects is part of a merged ship mesh; each is its own object in collection 'H14 | field fittings', so nothing had to be cut out of a larger mesh",
                        nicheSource="tray, recess and upholstered back are not in the .blend as meshes (keep-out boxes only); their sizes are read from Tools/K01Bedding/reading_zone_b_niche.py"),
        assembly=dict(trayTopZ=TRAY_Z, keeperSleeve=BAR, rowX=[ROW_X0, round(left - GAP, 3)], gapBetweenBooksCm=GAP, oldRowX=[302.555, 338.4],
                      order="aft to forward: manual 1 (mat_0012), 2 (graphite), 3 (Canvas1036), 4 (Anodic1036): the old order and finishes"),
        materialMap={r["object"]: dict(finish=r["finish"], uvLayer=r["uvLayer"], zone=r["zone"]) for r in rows},
        uvNote="layer 'Surface' on every new object, 1 unit = 32 cm: V runs up the book on upright faces and toward the spine on head and tail faces; U along the board's depth on the sides, across the thickness elsewhere",
        changes=rows, triangles=dict(added=sum(r["triangles"] for r in rows), deleted=sum(d["triangles"] for d in delete)))
    (package / "changes-h23-reading.json").write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    print("READING BUILD", len(rows), "objects", record["triangles"], "delete", len(delete))
    for r in rows:
        print(" ", r["object"], r["finish"], r["vertices"], r["triangles"], r["boundsMin"], r["boundsMax"])


if __name__ == "__main__":
    main()
