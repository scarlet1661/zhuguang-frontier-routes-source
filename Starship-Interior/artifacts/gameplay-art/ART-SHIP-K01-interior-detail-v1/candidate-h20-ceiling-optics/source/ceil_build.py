"""Builds the four H20 ceiling-light libraries: light troughs, entry light, downlight, raceway joints.

blender <baseline .blend> --python ceil_build.py -- <package dir>          (the baseline is read, never saved)

Ship cm, +X nose, +Y starboard, Z up; the libraries store y = -ship Y, as the baseline does.
No factory part, lamp face, client light, door or panel is moved or edited. Each library is one group that can be
mounted on its own; what a group removes from the baseline (earlier add-ons only) is listed in its changes file.
Also writes context/baseline.npz (+ .json): the neighbours of every group, for ceil_check.py.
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
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon
import numpy as np

TICKET, TAG = "ZG-K01-HAB-H20-CEILING-OPTICS", "H20"
SHARP = 0.61                                                # smooth shading, edges sharper than 35 degrees kept sharp
UV_CM = 32.0                                                # box projection, 1 unit = 32 cm

# ---- factory lamp faces this order dresses (read from the baseline and asserted): face rectangle X0, X1, Y0, Y1 and face Z
LAMPS = {
    "forward tray, port": dict(part="part_00929 | HabitatMesh_0956", rect=(235.0, 365.0, -64.75, -59.25), z=249.8, seat="part_02350 | Tray_n00956_bezel", top=0.40, bezel=True),
    "forward tray, starboard": dict(part="part_00930 | HabitatMesh_0957", rect=(235.0, 365.0, 59.25, 64.75), z=249.8, seat="part_02351 | Tray_n00957_bezel", top=0.40, bezel=True),
    "aft tray, port": dict(part="part_00945 | HabitatMesh_0972", rect=(-15.0, 115.0, -64.75, -59.25), z=249.8, seat="part_02354 | Tray_n00972_bezel", top=0.40, bezel=True),
    "aft tray, starboard": dict(part="part_00946 | HabitatMesh_0973", rect=(-15.0, 115.0, 59.25, 64.75), z=249.8, seat="part_02355 | Tray_n00973_bezel", top=0.40, bezel=True),
    "airlock alcove": dict(part="part_02237 | HabitatMesh_2183", rect=(-76.0, 76.0, 248.0, 258.0), z=257.3, seat="part_02236 | EntryLightHousing", top=1.20, bezel=False),
}
LAMP_BOX = 1.2                                              # every one of these lamp boxes is 1.2 cm deep
# "top": the seat plane above the lamp face. The tray bezels are solid slabs the lamp box is sunk in (underside 0.40 above the face); the entry housing is 1.20 above
# ---- trough section: (o, dz); o = cm outward from the lamp face's edge, dz = cm from the lamp face (negative = below)
BODY = [(1.27, None), (1.27, -2.14), (1.23, -2.20), (1.15, -2.20), (1.15, -1.70), (1.02, -1.70), (1.02, -0.10), (0.20, -0.10), (0.20, 0.15), (1.02, 0.15), (1.02, None)]
BEAD = [(0.20, -0.35), (0.99, -0.35), (0.99, -1.66), (0.91, -1.66), (0.20, -0.43)]
DIFFUSER = dict(o=0.40, dz=(-0.35, -0.10))
MITRE = 0.02                                                # each mitred length stops 0.02 cm short: 0.028 cm between the two mitre faces
# ---- downlight (axis through the client lamp HabitatOmni; liner underside is the seat)
DOWN = dict(old="H02 | ceiling | port downlight fitting under the client lamp HabitatOmni (100, -140, 240)", axis=(100.0, -140.0), seat=254.50, n=40,
            can=[(254.50, 7.00), (254.22, 7.00), (254.17, 6.95), (254.17, 5.65), (254.12, 5.60), (252.50, 5.60), (252.50, 4.87), (254.16, 4.87)],          # (z, r), capped: back plate on the liner, bore open downward
            ring=[(5.72, 252.50), (5.72, 252.37), (5.67, 252.32), (4.76, 252.32), (4.70, 252.38), (4.70, 252.50)],                                    # (r, z) closed loop
            baffle=[(4.85, 252.50), (4.85, 254.16), (3.70, 254.16), (3.70, 254.04), (4.00, 254.04), (4.00, 253.66), (4.30, 253.66), (4.30, 253.28), (4.60, 253.28), (4.60, 252.90), (4.76, 252.90), (4.76, 252.50)],
            lens=[(254.16, 3.68), (254.06, 3.68)], screws=dict(r=6.30, deg=(90, 210, 330), head=0.38, high=0.12, face=254.17))
# ---- aisle raceway (H02, lengths 1 to 4): collar ends and the gaps between them
RACEWAY = ["H02 | ceiling | port aisle raceway length %d" % k for k in (1, 2, 3, 4)]
CORNICE = "H24 | Head seam | forward bulkhead cornice, port"
AFT_END = dict(x=-142.4, note="capped collar end on the ceiling liner, 2.6 cm forward of the ceiling's edge at X -145; behind it there is open air to the aft bulkhead header band at X -190.8, and the vestibule ceiling steps up to Z 287.6 from X -147; no wall, box or penetration at raceway level to land on (ceil_probe.py), so nothing was added here")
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

    def revolve(self, cx, cy, loop, n):
        """Ring solid: closed (r, z) loop, r > 0, about the vertical axis through (cx, cy)."""
        base, m = len(self.verts), len(loop)
        for k in range(n):
            t = 2 * math.pi * k / n
            self.verts += [(cx + r * math.cos(t), cy + r * math.sin(t), z) for r, z in loop]
        for k in range(n):
            q = (k + 1) % n
            for i in range(m):
                j = (i + 1) % m
                self.faces.append((base + k * m + i, base + k * m + j, base + q * m + j, base + q * m + i))
        return self

    def lathe(self, cx, cy, profile, n):
        """Capped solid of revolution: open (z, r) profile, a flat disc closes each end."""
        base, m = len(self.verts), len(profile)
        for z, r in profile:
            self.verts += [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n), z) for k in range(n)]
        for i in range(m - 1):
            for k in range(n):
                q = (k + 1) % n
                self.faces.append((base + i * n + k, base + i * n + q, base + (i + 1) * n + q, base + (i + 1) * n + k))
        self.faces.append(tuple(base + k for k in range(n))[::-1])
        self.faces.append(tuple(base + (m - 1) * n + k for k in range(n)))
        return self

    def add(self, other):
        base = len(self.verts)
        self.verts += other.verts
        self.faces += [tuple(base + i for i in f) for f in other.faces]
        return self


def body(top):
    return [(o, top if dz is None else dz) for o, dz in BODY]


def frame(rect, z, profile):
    """Four mitred lengths of one section round a lamp face."""
    x0, x1, y0, y1 = rect
    out = Solid()
    for side in "SNWE":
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


def emit(group, zone, label, mat, shells, like, more):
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
    layer = mesh.uv_layers.new(name=like["uv"])
    for poly in mesh.polygons:
        drop = int(np.argmax(np.abs(poly.normal)))
        keep = [k for k in range(3) if k != drop]
        for li in poly.loop_indices:
            co = mesh.vertices[mesh.loops[li].vertex_index].co
            layer.data[li].uv = (co[keep[0]] / UV_CM, co[keep[1]] / UV_CM)
    obj = bpy.data.objects.new(f"{TAG} | {zone} | {label}", mesh)
    colls[group].objects.link(obj)
    obj["h20_ticket"] = TICKET
    sharp = sum(1 for e in mesh.edges if e.use_edge_sharp)
    row = dict(object=obj.name, action="add", group=group, zone=zone, finish=mat, materialSlots=[mat], uvLayer=like["uv"], origin=[0.0, 0.0, 0.0], vertices=len(mesh.vertices),
               triangles=sum(len(p.vertices) - 2 for p in mesh.polygons), shapeKeys=0, shading="smooth, edges over 35 degrees sharp", sharpEdges=sharp, edges=len(mesh.edges),
               volumeCm3=round(volume, 3), boundsMin=np.round(verts.min(0), 4).tolist(), boundsMax=np.round(verts.max(0), 4).tolist(),
               motion="none: fixed to structure that the baseline does not move")
    row.update(more)
    rows[group].append(row)
    return obj


def ship(obj):
    return np.array([tuple(obj.matrix_world @ v.co) for v in obj.data.vertices]) * [1, -1, 1]


def tris_of(obj):
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


def context(package, base_rows, retire):
    boxes = {"troughs": ([-115.0, -112.0, 244.0], [405.0, 112.0, 262.0]), "entry": ([-95.0, 235.0, 250.0], [95.0, 270.0, 270.0]),
             "downlight": ([88.0, -152.0, 248.0], [112.0, -128.0, 262.0]), "raceway": ([-150.0, -112.0, 248.0], [410.0, -96.0, 258.0])}
    out, index = {}, []
    for i, obj in enumerate(sorted(bpy.data.objects, key=lambda o: o.name)):
        if obj.type != "MESH" or not len(obj.data.vertices) or obj.name.startswith("keep-out"):
            continue
        v = ship(obj)
        near = [g for g, (lo, hi) in boxes.items() if not ((v.max(0) < lo).any() or (v.min(0) > hi).any())]
        if not near or (v.max(0) - v.min(0)).max() > 600:
            continue
        obj.data.calc_loop_triangles()
        key = f"o{i}"
        out[key + "_v"] = v.astype(np.float64)
        out[key + "_t"] = np.array([tuple(t.vertices) for t in obj.data.loop_triangles], dtype=np.int32)
        index.append(dict(object=obj.name, key=key, near=near, inChanges=obj.name in base_rows, retired=obj.name.split(" | ")[0] in retire, triangles=len(obj.data.loop_triangles),
                          boundsMin=np.round(v.min(0), 4).tolist(), boundsMax=np.round(v.max(0), 4).tolist()))
    (package / "context").mkdir(exist_ok=True)
    np.savez_compressed(package / "context/baseline.npz", **out)
    return dict(boxes={g: dict(lo=lo, hi=hi) for g, (lo, hi) in boxes.items()}, leftOut="keep-out boxes; hull and pressure liner (longer than 600 cm)", objects=index)


def info(name, base_rows):
    obj, v = bpy.data.objects[name], ship(bpy.data.objects[name])
    row = base_rows.get(name, {})
    return dict(object=name, zone=row.get("zone"), finish=row.get("finish"), finishTriangles=row.get("finishTriangles"), support=row.get("support"),
                uvLayers=[l.name for l in obj.data.uv_layers], origin=[round(c, 4) for c in obj.location], triangles=tris_of(obj),
                boundsMin=np.round(v.min(0), 4).tolist(), boundsMax=np.round(v.max(0), 4).tolist())


def material_at(obj, point, reach):
    """Material of the polygon of obj whose centre is nearest to a ship-cm point."""
    best = None
    for poly in obj.data.polygons:
        c = np.array(obj.matrix_world @ poly.center) * [1, -1, 1]
        d = np.linalg.norm(c - point)
        if d < reach and (best is None or d < best[0]):
            best = (d, obj.material_slots[poly.material_index].material.name)
    assert best, (obj.name, point)
    return best[1]


def optics(rect, z):
    """Numbers for the lighting check, from the section alone. Angles are from straight down."""
    lip_o, lip_dz = BODY[3]
    clear_o, low = BEAD[0][0], DIFFUSER["dz"][0]
    tight = min(math.degrees(math.atan(o / -dz)) for o, dz in BODY[1:-1] + BEAD if dz is not None and dz < 0)
    wide, long = rect[3] - rect[2], rect[1] - rect[0]
    depth_face, depth_diff = -lip_dz, low - lip_dz
    return dict(
        lampFace=dict(x=[rect[0], rect[1]], y=[rect[2], rect[3]], z=z, normal=[0, 0, -1], sizeCm=[round(long, 3), round(wide, 3)], areaCm2=round(long * wide, 2), note="factory part, not edited"),
        diffuser=dict(x=[rect[0] - DIFFUSER["o"], rect[1] + DIFFUSER["o"]], y=[rect[2] - DIFFUSER["o"], rect[3] + DIFFUSER["o"]], undersideZ=round(z + low, 3), topZ=round(z + DIFFUSER["dz"][1], 3),
                      gapBelowLampFaceCm=round(-DIFFUSER["dz"][1], 3), normal=[0, 0, -1]),
        clearOpeningAtDiffuser=dict(x=[rect[0] - clear_o, rect[1] + clear_o], y=[rect[2] - clear_o, rect[3] + clear_o], sizeCm=[round(long + 2 * clear_o, 3), round(wide + 2 * clear_o, 3)],
                                    areaCm2=round((long + 2 * clear_o) * (wide + 2 * clear_o), 2), marginOverLampFaceCm=clear_o),
        mouthAtLip=dict(x=[rect[0] - lip_o, rect[1] + lip_o], y=[rect[2] - lip_o, rect[3] + lip_o], z=round(z + lip_dz, 3), sizeCm=[round(long + 2 * lip_o, 3), round(wide + 2 * lip_o, 3)]),
        lipThicknessCm=round(BODY[0][0] - lip_o, 3), lipHeightCm=round(BODY[4][1] - BODY[3][1], 3),
        setBackCm=dict(lipToDiffuserUnderside=round(depth_diff, 3), lipToLampFace=round(depth_face, 3)),
        reflectorBead=dict(fromVerticalDeg=round(math.degrees(math.atan((BEAD[3][0] - BEAD[4][0]) / (BEAD[4][1] - BEAD[3][1]))), 2), heightCm=round(BEAD[4][1] - BEAD[3][1], 3)),
        lampFaceWhollyOpenWithinDeg=round(tight, 2), lampFaceWhollyOpenLimitedBy="the bead's nose under the diffuser's edge (0.20 cm out, 0.43 cm down)",
        lampFaceCutOffAcrossDeg=round(math.degrees(math.atan((lip_o + wide) / depth_face)), 2),
        lampFaceCutOffAlongDeg=round(math.degrees(math.atan((lip_o + long) / depth_face)), 2),
        diffuserWhollySeenWithinDeg=round(math.degrees(math.atan((lip_o - clear_o) / depth_diff)), 2),
        diffuserCutOffAcrossDeg=round(math.degrees(math.atan((lip_o + clear_o + wide) / depth_diff)), 2),
        lowestZ=round(z + lip_dz, 3))


def main():
    package = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    source = Path(bpy.data.filepath)
    base_hash, changes_hash = digest(source), digest(source.with_name("changes.json"))
    base = json.loads(source.with_name("changes.json").read_bytes())
    base_rows = {r["object"]: r for r in base["changes"]}
    ctx = context(package, base_rows, set(base["retire"]))
    ctx.update(source=source.name, sourceSHA256=base_hash)
    (package / "context/baseline.json").write_text(json.dumps(ctx, ensure_ascii=False, indent=1) + "\n", encoding="utf8")

    # ---- read what the design stands on, and stop if the baseline is not what was measured
    for name, lamp in LAMPS.items():
        v = ship(bpy.data.objects[lamp["part"]])
        x0, x1, y0, y1 = lamp["rect"]
        assert np.abs(v.min(0) - [x0, y0, lamp["z"]]).max() < 1e-3 and np.abs(v.max(0) - [x1, y1, lamp["z"] + LAMP_BOX]).max() < 1e-3, name
        seat = ship(bpy.data.objects[lamp["seat"]])
        assert abs(seat[:, 2].min() - (lamp["z"] + lamp["top"])) < 1e-3, (name, "seat plane")
        flat = [sorted(set(np.round(seat[:, k], 3)))[1] for k in (0, 1)] + [sorted(set(np.round(seat[:, k], 3)))[-2] for k in (0, 1)]      # inside the seat's edge chamfer
        lamp["seatFlat"] = dict(x=[float(flat[0]), float(flat[2])], y=[float(flat[1]), float(flat[3])], z=round(float(seat[:, 2].min()), 3))
        assert flat[0] <= x0 - BODY[0][0] and flat[1] <= y0 - BODY[0][0] and flat[2] >= x1 + BODY[0][0] and flat[3] >= y1 + BODY[0][0], (name, flat)
    old_frames = sorted(o.name for o in bpy.data.objects if o.name.startswith("H24 | Light trough | "))
    assert len(old_frames) == 8, old_frames
    old_down = bpy.data.objects[DOWN["old"]]
    dv = ship(old_down)
    assert np.abs((dv.min(0) + dv.max(0))[:2] / 2 - DOWN["axis"]).max() < 1e-3
    lens_mat = material_at(old_down, np.array([DOWN["axis"][0], DOWN["axis"][1], 254.0]), 3.0)
    ring_mat = material_at(old_down, np.array([DOWN["axis"][0] + 6.3, DOWN["axis"][1] + 2.0, 253.3]), 3.0)
    liner = bpy.data.objects["H02 | ceiling | liner panel P3 inboard"]
    liner.data.calc_loop_triangles()
    tree = BVHTree.FromPolygons(ship(liner).tolist(), [tuple(t.vertices) for t in liner.data.loop_triangles], all_triangles=True)
    under = [tree.ray_cast(Vector((DOWN["axis"][0] + r * math.cos(a), DOWN["axis"][1] + r * math.sin(a), 250.0)), Vector((0, 0, 1)))[0].z for r in (0.0, 3.0, 6.9) for a in (0.3, 1.9, 3.5, 5.1)]
    assert max(abs(z - DOWN["seat"]) for z in under) < 1e-3, ("liner underside under the fitting", under)
    race = []
    for name in RACEWAY:
        v = ship(bpy.data.objects[name])
        assert np.abs(v.min(0)[1:] - [-107.0, 252.2]).max() < 1e-3 and np.abs(v.max(0)[1:] - [-101.0, 254.5]).max() < 1e-3, name
        race.append((float(v[:, 0].min()), float(v[:, 0].max())))
    obj = bpy.data.objects[RACEWAY[0]]
    collar_mat = material_at(obj, np.array([race[0][0] + 0.8, -104.0, 252.2]), 2.0)
    body_mat = material_at(obj, np.array([(race[0][0] + race[0][1]) / 2, -104.0, 252.4]), 3.0)
    cv = ship(bpy.data.objects[CORNICE])
    assert cv[:, 1].min() < -107.0 and cv[:, 1].max() > -101.0, "cornice does not span the raceway"
    face_x = 406.2                                           # the cornice's upright face in front of the raceway's forward end, then its cove up to the ceiling lip
    cove = sorted({(round(float(x), 4), round(float(z), 4)) for x, _, z in cv if 405.16 - 1e-3 <= x <= face_x + 1e-3 and 253.46 - 1e-3 <= z <= 254.5 + 1e-3}, key=lambda p: -p[0])
    assert len(cove) == 13 and abs(cove[0][0] - face_x) < 1e-3 and abs(cove[0][1] - 253.46) < 1e-3 and abs(cove[-1][1] - 254.5) < 1e-3, cove
    assert all(abs(math.hypot(x - 405.16, z - 253.46) - 1.04) < 2e-3 for x, z in cove), "cove is not the 1.04 cm quarter round that was measured"
    originals = {n: info(n, base_rows) for n in old_frames + [DOWN["old"]]}
    uv = lambda name: dict(uv=(bpy.data.objects[name].data.uv_layers[0].name if bpy.data.objects[name].data.uv_layers else "UVMap"))
    like_frame, like_down, like_race = uv(old_frames[0]), uv(DOWN["old"]), uv(RACEWAY[0])

    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for item in list(bpy.data.collections):
        bpy.data.collections.remove(item)
    for mesh in list(bpy.data.meshes):
        bpy.data.meshes.remove(mesh)
    for mat in list(bpy.data.materials):
        bpy.data.materials.remove(mat)
    for block in (bpy.data.images, bpy.data.worlds, bpy.data.cameras, bpy.data.lights, bpy.data.node_groups, bpy.data.actions, bpy.data.texts):
        for item in list(block):
            block.remove(item)
    groups = {"troughs": "light troughs", "entry": "entry light", "downlight": "downlight", "raceway": "raceway joints"}
    for g, title in groups.items():
        colls[g] = bpy.data.collections.new(f"{TAG} | {title}")
        bpy.context.scene.collection.children.link(colls[g])
        rows[g] = []

    # ---- light troughs (four) and the entry light (one): the same section round each lamp face
    lamp_optics = {}
    for name, lamp in LAMPS.items():
        g, zone = ("troughs", "Light trough") if lamp["bezel"] else ("entry", "Entry light")
        rect, z = lamp["rect"], lamp["z"]
        x0, x1, y0, y1 = rect
        lamp_optics[name] = optics(rect, z)
        seat = f"top land on the underside of {lamp['seat'].split(' | ')[0]}, Z {round(z + lamp['top'], 2)} (gap 0)"
        fit = (f", {round(lamp['seatFlat']['y'][1] - y1 - BODY[0][0], 2)} cm inside the edge of its flat" if lamp["bezel"] else "; no factory bezel here, the lamp box stands 1.2 cm out of its housing and the body's wall covers that")
        emit(g, zone, f"body, {name}", "mat_0233", frame(rect, z, body(lamp["top"])), like_frame, dict(
            support=lamp["seat"], contact=seat + fit + f"; stop web {BODY[7][0]} cm clear of the sides of lamp box {lamp['part'].split(' | ')[0]}",
            replaces=f"H24 | Light trough | glare frame, {name}" if lamp["bezel"] else None, shells=4,
            purpose="extruded body, four mitred lengths: outer wall, a stop web the diffuser is pushed up against, and at the mouth a 0.12 cm light-shielding lip 0.5 cm high; "
                    "the lamp face is 2.2 cm above the lip instead of 1.1",
            section=dict(points=body(lamp["top"]), frame="(cm outward from the lamp face's edge, cm from the lamp face; negative = below)", mitreGapCm=round(MITRE * math.sqrt(2), 3))))
        emit(g, zone, f"reflector bead, {name}", "Ivory1036", frame(rect, z, BEAD), like_frame, dict(
            support=f"{TAG} | {zone} | body, {name}", contact="top under the diffuser's edge (gap 0): it presses the diffuser against the stop web; 0.03 cm clear of the body wall, 0.04 cm above the lip step",
            replaces=None, shells=4,
            purpose="snap-in retaining bead, four mitred lengths: holds the diffuser's edges and is the sloped white side of the cavity between the lip and the lit face",
            section=dict(points=BEAD, frame="as the body")))
        d = DIFFUSER
        emit(g, zone, f"diffuser, {name}", "Frost1037", Solid().box((x0 - d["o"], y0 - d["o"], z + d["dz"][0]), (x1 + d["o"], y1 + d["o"], z + d["dz"][1])), like_frame, dict(
            support=f"{TAG} | {zone} | body, {name}", contact=f"top edge under the body's stop web (gap 0), underside on the bead (gap 0), {round(-d['dz'][1], 2)} cm below the lamp face",
            replaces=f"H24 | Light trough | diffuser, {name}" if lamp["bezel"] else None, shells=1,
            purpose="opal diffuser plate, 0.25 cm, 1.85 cm up inside the mouth. It covers the emissive strip: bind Frost1037 as a light-passing finish or leave this object out"))

    # ---- downlight
    cx, cy = DOWN["axis"]
    n = DOWN["n"]
    zone = "Downlight"
    emit("downlight", zone, "can", ring_mat, Solid().lathe(cx, cy, DOWN["can"], n), like_down, dict(
        support="H02 | ceiling | liner panel P3 inboard", contact=f"back plate on the liner underside Z {DOWN['seat']} (gap 0)", replaces=DOWN["old"], shells=1,
        purpose="surface can: 14.0 cm mounting flange (the old ring's diameter), 11.2 cm barrel, bore open downward; the barrel ends at Z 252.50, 0.3 cm above the raceway's underside"))
    emit("downlight", zone, "trim ring", "Satin1033", Solid().revolve(cx, cy, DOWN["ring"], n), like_down, dict(
        support=f"{TAG} | {zone} | can", contact="top on the barrel's end and on the baffle's foot, Z 252.50 (gap 0)", replaces=None, shells=1,
        purpose="thin retaining ring, 0.18 cm: closes the barrel's end and keeps the baffle in; stands 0.12 cm proud of the barrel"))
    emit("downlight", zone, "glare baffle", "mat_0027", Solid().revolve(cx, cy, DOWN["baffle"], n), like_down, dict(
        support=f"{TAG} | {zone} | can", contact="0.02 cm clear in the bore, foot on the trim ring (gap 0), top under the bore's roof Z 254.16 (gap 0)", replaces=None, shells=1,
        purpose="dark stepped baffle: four 0.38 cm steps narrowing from 9.52 to 7.40 cm, so the lens is seen only from below and not from along the aisle"))
    emit("downlight", zone, "lens", lens_mat, Solid().lathe(cx, cy, DOWN["lens"], n), like_down, dict(
        support=f"{TAG} | {zone} | glare baffle", contact="top on the bore's roof (gap 0), 0.02 cm clear in the baffle's throat", replaces=None, shells=1,
        purpose="lens disc, 7.36 cm, 1.74 cm up inside the ring; same finish as the old fitting's lens (unlit in the library)"))
    s = DOWN["screws"]
    heads = Solid()
    for deg in s["deg"]:
        t = math.radians(deg)
        heads.lathe(cx + s["r"] * math.cos(t), cy + s["r"] * math.sin(t), [(s["face"], s["head"]), (s["face"] - s["high"] + 0.04, s["head"]), (s["face"] - s["high"], s["head"] - 0.05)], 16)
    emit("downlight", zone, "flange fixings", "mat_0032", heads, like_down, dict(
        support=f"{TAG} | {zone} | can", contact=f"heads on the flange face Z {s['face']} (gap 0)", replaces=None, shells=3,
        purpose="three low heads through the flange into the liner, as the old ring had three"))
    down_optics = dict(axis=[cx, cy], clientLamp="HabitatOmni at (100, -140, 240): not moved; it hangs 12.32 cm below the ring", lensZ=DOWN["lens"][1][0], lensDiameterCm=2 * DOWN["lens"][0][1],
                       mouthZ=DOWN["ring"][2][1], mouthDiameterCm=2 * DOWN["ring"][3][0], lensSetBackCm=round(DOWN["lens"][1][0] - DOWN["ring"][2][1], 3),
                       lensHiddenBeyondDeg=round(math.degrees(math.atan((DOWN["ring"][3][0] + DOWN["lens"][0][1]) / (DOWN["lens"][1][0] - DOWN["ring"][2][1]))), 2),
                       lowestZ=DOWN["ring"][2][1], oldLowestZ=originals[DOWN["old"]]["boundsMin"][2], normal=[0, 0, -1])

    # ---- raceway: a bridge in each gap between two collars, and a shoe where the forward end stops short of the cornice
    zone, gaps = "Raceway", []
    for k in range(3):
        a, b = race[k][1], race[k + 1][0]
        gaps.append(dict(between=[RACEWAY[k], RACEWAY[k + 1]], x=[round(a, 3), round(b, 3)], gapCm=round(b - a, 3)))
        s = Solid().box((a, -106.8, 252.3), (b, -101.2, 254.5))
        emit("raceway", zone, f"joint bridge at X {round((a + b) / 2)}", collar_mat, s, like_race, dict(
            support=RACEWAY[k], contact=f"both end faces on the two collars' faces X {round(a, 2)} and X {round(b, 2)} (gap 0); 0.2 cm inside the collars' outline on the three seen sides", replaces=None, shells=1,
            purpose=f"closes the {round(b - a, 2)} cm open gap between two capped raceway lengths at the liner joint, so the run reads as one"))
    end = race[3][1]
    flat = [(end, 252.4), (face_x, 252.4)] + cove + [(end, 254.5)]
    s = Solid().prism([(x, -106.5, z) for x, z in flat], [(x, -101.5, z) for x, z in flat], flat)
    emit("raceway", zone, "forward end shoe", collar_mat, s, like_race, dict(
        support=CORNICE, contact=f"aft face on the collar's face X {round(end, 2)} (gap 0); forward faces lie on the cornice's upright face X {face_x} and on its 1.04 cm cove, vertex for vertex (gap 0)", replaces=None, shells=1,
        purpose=f"the raceway's forward end stopped {round(face_x - end, 2)} cm short of the cornice's face: a shoe of the raceway's own section, scribed to the cove, carries it in"))

    for mat in list(bpy.data.materials):
        assert mat.name.startswith("blank "), mat.name
        mat.name = mat.name[6:]
    bpy.context.preferences.filepaths.save_version = 0
    files = {"troughs": "K01-HAB-H20-light-troughs.blend", "entry": "K01-HAB-H20-entry-light.blend", "downlight": "K01-HAB-H20-downlight.blend", "raceway": "K01-HAB-H20-raceway-joints.blend"}
    removes = {"troughs": old_frames, "entry": [], "downlight": [DOWN["old"]], "raceway": []}
    summary = {}
    for g, name in files.items():
        out = package / name
        bpy.data.libraries.write(str(out), {colls[g]}, compress=True)
        delete = [dict(originals[n], replacedBy=[r["object"] for r in rows[g] if r.get("replaces") == n]) for n in removes[g]]
        record = dict(
            ticket=TICKET, author="Claude", installed=False, clientVerified=False, group=g, library=name, librarySHA256=digest(out), collection=colls[g].name,
            frame="ship cm, +X nose, +Y starboard, Z up; the .blend stores y = -ship Y (as the baseline)",
            baseline=dict(model=source.name, modelSHA256=base_hash, changesSHA256=changes_hash),
            standsAlone="this group needs none of the other three; mount or leave out each group as a whole",
            append=[r["object"] for r in rows[g]], delete=delete,
            materialMap={r["object"]: dict(finish=r["finish"], uvLayer=r["uvLayer"], zone=r["zone"]) for r in rows[g]},
            finishes=sorted({r["finish"] for r in rows[g]}), newFinishes=[],
            uvNote=f"box projection, 1 unit = {UV_CM:g} cm, one layer per object named as the replaced add-on's layer (or UVMap)",
            changes=rows[g], triangles=dict(added=sum(r["triangles"] for r in rows[g]), deleted=sum(d["triangles"] for d in delete)),
            boundsMin=np.min([r["boundsMin"] for r in rows[g]], 0).tolist(), boundsMax=np.max([r["boundsMax"] for r in rows[g]], 0).tolist())
        if g in ("troughs", "entry"):
            record["optics"] = {k: v for k, v in lamp_optics.items() if LAMPS[k]["bezel"] == (g == "troughs")}
            record["lampFaces"] = {k: dict(part=LAMPS[k]["part"], seat=LAMPS[k]["seat"], seatFlat=LAMPS[k]["seatFlat"], seatAboveLampFaceCm=LAMPS[k]["top"]) for k in record["optics"]}
            record["before"] = "H24 glare frame: mouth Z 248.7, diffuser underside Z 248.95 (0.25 cm up), lamp face 1.1 cm above the mouth" if g == "troughs" else "bare lamp box 1.2 cm proud of its housing, nothing round it"
        if g == "downlight":
            record["optics"] = down_optics
            record["finishFromOldFitting"] = dict(lens=lens_mat, flangeAndBarrel=ring_mat)
        if g == "raceway":
            record["measured"] = dict(collarSection=dict(y=[-107.0, -101.0], z=[252.2, 254.5]), bodySection=dict(y=[-106.5, -101.5], z=[252.4, 254.5]), lengths=[dict(object=n, x=list(map(lambda c: round(c, 3), r))) for n, r in zip(RACEWAY, race)],
                                      gaps=gaps, forwardEnd=dict(x=round(end, 3), corniceFaceX=face_x, shortByCm=round(face_x - end, 3), cove=cove), aftEnd=AFT_END,
                                      finishFromRaceway=dict(collar=collar_mat, body=body_mat))
        (package / f"changes-h20-{g}.json").write_text(json.dumps(record, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
        summary[g] = (len(rows[g]), record["triangles"])
    assert digest(source) == base_hash, "baseline changed"
    print("CEIL BUILD", summary)
    for g in rows:
        for r in rows[g]:
            print(" ", r["object"], r["vertices"], r["triangles"], r["boundsMin"], r["boundsMax"])


if __name__ == "__main__":
    main()
