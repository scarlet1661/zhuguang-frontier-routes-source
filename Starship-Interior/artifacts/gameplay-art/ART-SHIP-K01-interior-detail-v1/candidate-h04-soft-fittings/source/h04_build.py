"""Builds K01-HAB-H04.blend: the replacement towel, four replacement books, two shelf keepers,
and the client readback parts they are checked against.

blender --background --factory-startup --python h04_build.py

Inputs   context/readback.npz + readback.json   (h04_context.py; client mesh readbacks, ship cm)
         textures/textures.json + PNG maps       (h04_textures.py)
         Starship-Unreal-Lab/SourceData/import-manifest.json  (read only: material colours for the preview)
Outputs  K01-HAB-H04.blend, meshes/*.obj (ship cm written as X, -Y, Z like the scene), changes-h04.json

Scene frame: Blender (x, y, z) = (ship X, -ship Y, ship Z), numbers are centimetres.
Everything this order adds is in the collection "H04 delivery". The collection "CONTEXT client readback"
is the main developer's measured geometry, copied in for fitting and pictures only; it is not delivered
as new art and nothing in it is edited.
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

PACKAGE = Path(__file__).resolve().parents[1]
LAB = PACKAGE.parents[4] / "Starship-Unreal-Lab"
TICKET = "ZG-K01-HAB-H04-SOFT-FITTINGS"

# ---- measured from the readback (see check.json for the numbers re-measured on the built scene) ----
RAIL_X, RAIL_Z, RAIL_R = 27.0, 91.0, 1.59          # towel rail part_01415: bar axis along ship Y
RAIL_FREE_Y = (-285.4, -226.6)                     # between the two standoff arms
TRAY_Z = 105.2                                     # top of the shelf tray in the niche (part_00155)
# the tray front is curved in plan; its raised edge is measured where each keeper clamps (tray_edge)

RETIRE = ["part_00201", "part_01416", "part_01417", "part_01310", "part_01309", "part_01308", "part_01307"]
PREVIEW = {  # preview colours for the context only (display sRGB); the client binds its own materials
    "part_00153": (0.36, 0.37, 0.27), "part_00155": (0.78, 0.80, 0.78), "part_00162": (0.80, 0.82, 0.80),
    "part_00199": (0.80, 0.81, 0.78), "part_00152": (0.36, 0.37, 0.27),
}


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


def srgb_to_linear(c):
    return tuple(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c)


def blend_point(p):
    return (p[0], -p[1], p[2])


# --------------------------------------------------------------------------- materials
class Finishes:
    def __init__(self, manifest, textures):
        self.rows = {m["id"]: m for m in manifest["materials"]}
        self.textures = textures
        self.made = {}

    def image(self, name, colour):
        path = PACKAGE / "textures" / name
        image = bpy.data.images.get(name) or bpy.data.images.load(str(path))
        image.filepath = "//textures/" + name
        image.colorspace_settings.name = "sRGB" if colour else "Non-Color"
        return image

    def plain(self, ident, colour=None):
        key = "CTX " + ident if colour else ident
        if key in self.made:
            return self.made[key]
        row = self.rows.get(ident)
        mat = bpy.data.materials.new(key if colour else f"{ident} (existing finish)")
        mat.use_nodes = True
        shader = mat.node_tree.nodes["Principled BSDF"]
        rgb = colour or (row["color"]["r"], row["color"]["g"], row["color"]["b"])
        shader.inputs["Base Color"].default_value = (*srgb_to_linear(rgb), 1)
        shader.inputs["Roughness"].default_value = row["roughness"] if row and not colour else 0.6
        shader.inputs["Metallic"].default_value = row["metallic"] if row and not colour else 0.0
        if row and row["color"]["a"] < 0.99 and not colour:
            shader.inputs["Alpha"].default_value = max(0.35, row["color"]["a"])
        mat["h04_base"] = ident
        self.made[key] = mat
        return mat

    def detailed(self, name, base, tile_set, layout=False):
        """Existing colour (or the towel layout colour) plus one tiling detail set."""
        if name in self.made:
            return self.made[name]
        mat = bpy.data.materials.new(name)
        mat.use_nodes = True
        tree = mat.node_tree
        shader = tree.nodes["Principled BSDF"]
        row = self.rows[base]
        shader.inputs["Base Color"].default_value = (*srgb_to_linear((row["color"]["r"], row["color"]["g"], row["color"]["b"])), 1)
        shader.inputs["Metallic"].default_value = 0.0
        span = self.textures["sets"][tile_set]["heightSpanCm"]

        def texture(file, colour, uv_name):
            uv = tree.nodes.new("ShaderNodeUVMap")
            uv.uv_map = uv_name
            node = tree.nodes.new("ShaderNodeTexImage")
            node.image = self.image(file, colour)
            tree.links.new(uv.outputs["UV"], node.inputs["Vector"])
            return node

        def bump(height_node, distance, below=None):
            node = tree.nodes.new("ShaderNodeBump")
            node.inputs["Strength"].default_value = 1.0
            node.inputs["Distance"].default_value = distance      # scene numbers are centimetres
            tree.links.new(height_node.outputs["Color"], node.inputs["Height"])
            if below:
                tree.links.new(below.outputs["Normal"], node.inputs["Normal"])
            return node

        tile_height = texture(tile_set + "_Height.png", False, "tile")
        tile_orm = texture(tile_set + "_ORM.png", False, "tile")
        split = tree.nodes.new("ShaderNodeSeparateColor")
        tree.links.new(tile_orm.outputs["Color"], split.inputs["Color"])
        tree.links.new(split.outputs["Green"], shader.inputs["Roughness"])
        last = bump(tile_height, span)
        if layout:
            lo, hi = self.textures["sets"]["T_H04_TowelLayout"]["heightRangeCm"]
            colour = texture("T_H04_TowelLayout_BaseColor.png", True, "layout")
            # the weave's occlusion darkens the pockets of the layout colour a little
            mix = tree.nodes.new("ShaderNodeMix")
            mix.data_type = "RGBA"
            mix.blend_type = "MULTIPLY"
            mix.inputs[0].default_value = 0.55
            tree.links.new(colour.outputs["Color"], mix.inputs[6])      # A, colour
            tree.links.new(split.outputs["Red"], mix.inputs[7])         # B, colour
            tree.links.new(mix.outputs[2], shader.inputs["Base Color"])
            last = bump(texture("T_H04_TowelLayout_Height.png", False, "layout"), hi - lo, last)
            shader.inputs["Sheen Weight"].default_value = 0.25
            shader.inputs["Sheen Roughness"].default_value = 0.6
        tree.links.new(last.outputs["Normal"], shader.inputs["Normal"])
        mat["h04_base"] = base
        mat["h04_detail"] = tile_set
        if layout:
            mat["h04_layout"] = "T_H04_TowelLayout"
        self.made[name] = mat
        return mat


# --------------------------------------------------------------------------- mesh helpers
class Shell:
    """Vertices in ship cm; faces carry a material name. Becomes one Blender object."""

    def __init__(self):
        self.v, self.f, self.m = [], [], []

    def vert(self, p):
        self.v.append(tuple(float(c) for c in p))
        return len(self.v) - 1

    def face(self, idx, mat):
        self.f.append(tuple(idx))
        self.m.append(mat)

    def prism(self, section, stations, mat, place, cap=True, deform=None):
        """Loft a closed 2-D section through stations (each a float handed to place(point2d, station))."""
        rings = []
        for station in stations:
            ring = []
            for point in section:
                p = place(point, station)
                ring.append(self.vert(deform(p, point, station) if deform else p))
            rings.append(ring)
        n = len(section)
        for a, b in zip(rings, rings[1:]):
            for k in range(n):
                self.face((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]), mat)
        if cap == "strip":
            # the section is an outer line followed by the matching inner line reversed: close the ends with quads
            half = n // 2
            for ring in (rings[0], rings[-1]):
                for k in range(half - 1):
                    self.face((ring[k], ring[k + 1], ring[n - 2 - k], ring[n - 1 - k]), mat)
        elif cap:
            flat = [Vector((p[0], p[1], 0)) for p in section]
            for tri in tessellate_polygon([flat]):
                self.face(tuple(rings[0][i] for i in tri), mat)
                self.face(tuple(rings[-1][i] for i in tri), mat)
        return rings

    def box(self, lo, hi, mat):
        section = [(lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1])]
        self.prism(section, [lo[2], hi[2]], mat, lambda p, z: (p[0], p[1], z))


def make_object(name, shell, finishes, slots, collection, repeats, smooth_angle=None):
    """slots: material name -> bpy material. repeats: material name -> (cm per U, cm per V) for the box-projected
    'tile' UV; None leaves (0, 0)."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    verts = [bm.verts.new(blend_point(p)) for p in shell.v]
    order = list(slots)
    for idx, mat in zip(shell.f, shell.m):
        try:
            face = bm.faces.new([verts[i] for i in idx])
        except ValueError:
            continue
        face.material_index = order.index(mat)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    uv = bm.loops.layers.uv.new("tile")
    for face in bm.faces:
        rep = repeats.get(order[face.material_index])
        if not rep:
            continue
        n = face.normal
        axis = max(range(3), key=lambda i: abs(n[i]))
        for loop in face.loops:
            x, y, z = loop.vert.co.x, -loop.vert.co.y, loop.vert.co.z
            a, b = ((y, z) if axis == 0 else (x, z) if axis == 1 else (x, y))
            loop[uv].uv = (a / rep[0], b / rep[1])
        if smooth_angle is not None:
            face.smooth = True
    bm.to_mesh(mesh)
    bm.free()
    for mat in order:
        mesh.materials.append(slots[mat])
    if smooth_angle is not None:
        mesh.set_sharp_from_angle(angle=smooth_angle)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    return obj


# --------------------------------------------------------------------------- towel
ON_RAIL = 0.08                                        # fold depth where the cloth crosses the rail, cm
# mean of f'(x)^2 / 2 for the unit fold profile below: fractional width taken up per (fold depth)^2
FOLD_TAKE_UP = 0.25 * sum((a * 2 * math.pi / w) ** 2 for a, w in ((0.55, 11.5), (0.30, 6.3), (0.35, 19.0)))


def towel_surface(spec):
    """Returns the mid-surface point for flat coordinates (s along the length from the back hem end, u 0..1)."""
    W, L = spec["widthCm"], spec["lengthCm"]
    body, gap = 0.28, 0.02
    rho = RAIL_R + gap + body / 2
    arc = math.pi * rho
    back = 24.0
    front = L - back - arc
    y0, skew = -256.0, 1.4

    def point(s, u):
        t = s + skew * (u - 0.5)                         # pulled over the rail a little crooked
        if t < back:
            side, h = -1, back - t
            bx, bz, nx, nz = RAIL_X - rho, RAIL_Z - h, -1.0, 0.0
        elif t < back + arc:
            angle = math.pi * (1 - (t - back) / arc)
            side, h = 0, 0.0
            nx, nz = math.cos(angle), math.sin(angle)
            bx, bz = RAIL_X + rho * nx, RAIL_Z + rho * nz
        else:
            side, h = 1, t - back - arc
            bx, bz, nx, nz = RAIL_X + rho, RAIL_Z - h, 1.0, 0.0
        x = u * W
        # The towel was thrown over the rail slightly bunched: shallow folds start on the rail itself and
        # deepen as the cloth hangs free. Width taken up follows from the fold depth (FOLD_TAKE_UP), so
        # the cloth is neither stretched nor compressed across its width.
        low = 1.30 if side > 0 else 0.90
        amp = ON_RAIL + (low - ON_RAIL) * smooth(h / 9.0)
        end = min(s, L - s)
        amp *= 1 - 0.25 * smooth(1 - end / (2 * spec["hemCm"]))         # the doubled hem is stiffer
        drift = 0.035 * h * (1.0 if side >= 0 else -1.0)                 # folds wander a little as they fall
        flute = (0.55 * math.sin(2 * math.pi * x / 11.5 + 0.9 + drift)
                 + 0.30 * math.sin(2 * math.pi * x / 6.3 + 2.1 - 0.6 * drift)
                 + 0.35 * math.sin(2 * math.pi * x / 19.0 + 4.0))
        crease = 0.0
        for k, centre in enumerate(spec["creasesAtU"]):                  # memory of the lengthwise folds
            crease += (-0.30 if k == 0 else 0.26) * math.exp(-((x - centre * W) / 0.8) ** 2)
        crease *= smooth(h / 6.0)
        lift = 1.12 * ON_RAIL * (1 - smooth(h / 3.0))                    # fold valleys rest on the rail, crests stand off it
        d = amp * flute + crease + lift
        if side > 0:                                                    # the free front corners kick out a little
            for corner in (0.0, W):
                d += 0.55 * math.exp(-(math.hypot(x - corner, L - s) / 3.5) ** 2)
        elif side < 0:
            for corner in (0.0, W):
                d += 0.25 * math.exp(-(math.hypot(x - corner, s) / 3.0) ** 2)
        gather = 1 - FOLD_TAKE_UP * amp * amp
        y = y0 + (u - 0.5) * W * gather + 0.15 * math.sin(0.21 * h + 5 * u) * smooth(h / 9.0)
        return (bx + nx * d, y, bz + nz * d), (nx, 0.0, nz)

    return point, dict(bodyCm=body, gapToRailCm=gap, midRadiusCm=rho, arcCm=arc, backDropCm=back, frontDropCm=front,
                       centreY=y0, skewCm=skew, foldDepthOnRailCm=ON_RAIL, foldDepthFrontCm=1.30, foldDepthBackCm=0.90,
                       widthTakeUpPerDepthSquared=FOLD_TAKE_UP)


def build_towel(spec, finishes, collection):
    W, L, HEM, SELV = spec["widthCm"], spec["lengthCm"], spec["hemCm"], spec["selvedgeCm"]
    point, shape = towel_surface(spec)
    back, arc = shape["backDropCm"], shape["arcCm"]
    rows = set(np.round(np.arange(0, back, 0.75), 4)) | set(np.round(np.arange(back, back + arc, 0.3), 4))
    rows |= set(np.round(np.arange(back + arc, L, 0.75), 4))
    for end in (0.0, L):
        for d in (0.0, 0.08, 0.3, spec["stitchRowFromEndCm"] - 0.15, spec["stitchRowFromEndCm"],
                  spec["stitchRowFromEndCm"] + 0.15, HEM - 0.06, HEM + 0.06):
            rows.add(round(abs(end - d), 4))
    rows = sorted(rows)
    rows = [s for i, s in enumerate(rows) if i == 0 or s - rows[i - 1] > 0.04]
    cols = sorted(set(np.round(np.linspace(0, 1, 65), 6)) | {0.08 / W, 1 - 0.08 / W, SELV / W, 1 - SELV / W})
    ns, nu = len(rows), len(cols)

    def thickness(s, u):
        end = min(s, L - s)
        side = min(u, 1 - u) * W
        t = shape["bodyCm"] + 0.22 * smooth((HEM - end) / 0.12 + 0.5) + 0.05 * smooth((SELV - side) / 0.1 + 0.5) * (end > HEM)
        return t * (0.62 if min(end, side) < 1e-6 else 1.0)             # rounded edge

    mid = np.zeros((ns, nu, 3))
    hint = np.zeros((ns, nu, 3))
    for i, s in enumerate(rows):
        for j, u in enumerate(cols):
            mid[i, j], hint[i, j] = point(s, u)
    ds = np.gradient(mid, np.array(rows), axis=0)
    du = np.gradient(mid, np.array(cols) * W, axis=1)
    normal = np.cross(du, ds)
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    flip = (normal * hint).sum(2) < 0
    normal[flip] *= -1
    thick = np.array([[thickness(s, u) for u in cols] for s in rows])
    outer = mid + normal * thick[..., None] / 2
    inner = mid - normal * thick[..., None] / 2

    mesh = bpy.data.meshes.new("H04 towel")
    bm = bmesh.new()
    vo = [[bm.verts.new(blend_point(outer[i, j])) for j in range(nu)] for i in range(ns)]
    vi = [[bm.verts.new(blend_point(inner[i, j])) for j in range(nu)] for i in range(ns)]
    tile = bm.loops.layers.uv.new("tile")
    layout = bm.loops.layers.uv.new("layout")
    flat = {}
    for i in range(ns):
        for j in range(nu):
            flat[vo[i][j]] = flat[vi[i][j]] = (cols[j] * W, rows[i])
    for i in range(ns - 1):
        for j in range(nu - 1):
            bm.faces.new((vo[i][j], vo[i][j + 1], vo[i + 1][j + 1], vo[i + 1][j]))
            bm.faces.new((vi[i][j], vi[i + 1][j], vi[i + 1][j + 1], vi[i][j + 1]))
    # rounded rim: one extra ring pushed out in the plane of the cloth
    ring = [(0, j) for j in range(nu)] + [(i, nu - 1) for i in range(1, ns)] \
        + [(ns - 1, j) for j in range(nu - 2, -1, -1)] + [(i, 0) for i in range(ns - 2, 0, -1)]
    rim = []
    for i, j in ring:
        out = np.zeros(3)
        if i == 0:
            out -= ds[i, j] / np.linalg.norm(ds[i, j])
        if i == ns - 1:
            out += ds[i, j] / np.linalg.norm(ds[i, j])
        if j == 0:
            out -= du[i, j] / np.linalg.norm(du[i, j])
        if j == nu - 1:
            out += du[i, j] / np.linalg.norm(du[i, j])
        out /= np.linalg.norm(out)
        vert = bm.verts.new(blend_point(mid[i, j] + out * 0.30 * thick[i, j] / 0.62))
        flat[vert] = (cols[j] * W, rows[i])
        rim.append(vert)
    count = len(ring)
    for k in range(count):
        (i0, j0), (i1, j1) = ring[k], ring[(k + 1) % count]
        bm.faces.new((vo[i0][j0], rim[k], rim[(k + 1) % count], vo[i1][j1]))
        bm.faces.new((rim[k], vi[i0][j0], vi[i1][j1], rim[(k + 1) % count]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for face in bm.faces:
        face.smooth = True
        for loop in face.loops:
            x, s = flat[loop.vert]
            loop[tile].uv = (x / 4.0, s / 4.0)                      # 1 UV unit = 4 cm, the weave repeat
            loop[layout].uv = (x / W, s / L)
    bm.verts.index_update()
    order = {v: v.index for v in bm.verts}
    flat_by_index = [None] * len(order)
    for v, k in order.items():
        flat_by_index[k] = flat[v]
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(finishes.detailed("H04 towel cotton (mat_0019 family + T_H04_TowelWeave + T_H04_TowelLayout)",
                                            "mat_0019", "T_H04_TowelWeave", layout=True))
    obj = bpy.data.objects.new("H04 | towel | part_00201 double-layer towel over rail", mesh)
    collection.objects.link(obj)
    # editing aids: the flat pattern as an attribute and a shape key, and groups for pinning a cloth solve
    attribute = mesh.attributes.new("flat_cm", "FLOAT2", "POINT")
    attribute.data.foreach_set("vector", [c for p in flat_by_index for c in p])
    obj.shape_key_add(name="Basis (hung)")
    key = obj.shape_key_add(name="flat pattern 40 x 66 cm")
    half = ns * nu
    for k, (x, s) in enumerate(flat_by_index):
        lift = 0.0 if k >= 2 * half else (0.14 if k < half else -0.14)
        key.data[k].co = (RAIL_X + 6 + lift, 256 - W / 2 + x, 120 - s)        # laid out beside the rail, ship Y -276..-236
    key.value = 0.0
    groups = {name: obj.vertex_groups.new(name=name) for name in ("over rail (pin)", "hem back", "hem front", "selvedge")}
    for k, (x, s) in enumerate(flat_by_index):
        if back - 0.4 <= s + shape["skewCm"] * (x / W - 0.5) <= back + arc + 0.4:
            groups["over rail (pin)"].add([k], 1.0, "REPLACE")
        if s <= HEM:
            groups["hem back"].add([k], 1.0, "REPLACE")
        if s >= L - HEM:
            groups["hem front"].add([k], 1.0, "REPLACE")
        if min(x, W - x) <= SELV:
            groups["selvedge"].add([k], 1.0, "REPLACE")
    obj["h04_rows"], obj["h04_cols"] = ns, nu
    obj["h04_shape"] = json.dumps(shape)
    return obj, shape


# --------------------------------------------------------------------------- books
def cover_section_hard(T, D, board=0.25, joint=0.62):
    """Closed section (a across the thickness, d depth from the spine face) of a rounded-back case binding."""
    stations = [D, D - 0.8, D - 1.6, D * 0.55, joint + 0.55, joint + 0.16]
    left = [(0.0, d) for d in stations] + [(0.13, joint), (0.02, joint - 0.17)]       # french groove
    arc = [(T / 2 - (T / 2 - 0.02) * math.cos(a), (joint - 0.17) * (1 - math.sin(a)))
           for a in np.linspace(0, math.pi, 15)[1:-1]]
    right = [(T - a, d) for a, d in reversed(left)]
    outer = left + arc + right
    spine_skin = 0.14
    inner_left = [(board, d) for d in stations] + [(board, joint + 0.02), (board, joint - 0.05)]
    inner_arc = [(T / 2 - (T / 2 - board) * math.cos(a), spine_skin + (joint - 0.05 - spine_skin) * (1 - math.sin(a)))
                 for a in np.linspace(0, math.pi, 15)[1:-1]]
    inner_right = [(T - a, d) for a, d in reversed(inner_left)]
    inner = inner_left + inner_arc + inner_right
    assert len(inner) == len(outer)
    return outer + inner[::-1], dict(board=board, joint=joint)


def cover_section_soft(T, D, fan, creases, sheet=0.06):
    extra = T * fan / 2

    def splay(d):
        return extra * d / D

    stations = [D, D - 1.1, D - 2.2, D * 0.5, 1.4, 0.78, 0.70, 0.62, 0.22]
    left = []
    for d in stations:
        dent = 0.035 if abs(d - 0.70) < 1e-6 else 0.0                    # hinge crease from being opened flat
        left.append((-splay(d) + dent, d))
    left += [(0.035, 0.07)]
    spine = []
    cuts = sorted(creases)
    for a in np.linspace(0.14, T - 0.14, 2 + 6 * (len(cuts) + 1)):
        depth = sum(0.022 * math.exp(-((a - c * T) / 0.05) ** 2) for c in cuts)      # reading creases
        spine.append((a, depth))
    right = [(T - a, d) for a, d in reversed(left)]
    outer = left + spine + right
    inner = [(a + sheet if k < len(left) else a - sheet if k >= len(left) + len(spine) else a,
              d if (k < len(left) - 1 or k > len(left) + len(spine)) else d + sheet) for k, (a, d) in enumerate(outer)]
    return outer + inner[::-1], dict(sheet=sheet, extra=extra, splay=splay)


def build_book(spec, finishes, collection):
    """spec: id, kind, T thickness at the spine, D depth, H height, x0 (aft face at the spine, ship X),
    spineY, lean degrees (top toward +X), cloth, thread, extras."""
    T, D, H = spec["T"], spec["D"], spec["H"]
    shell = Shell()
    cloth, paper, thread = "cover", "pages", "thread"
    rng = np.random.default_rng(spec["seed"])
    hard = spec["kind"] == "hard"
    if hard:
        section, info = cover_section_hard(T, D)
        square = 0.3
        a0, a1 = info["board"] + 0.04, T - info["board"] - 0.04
        d0 = 0.52
        fan = 0.0
    else:
        section, info = cover_section_soft(T, D, spec["fan"], spec["creases"])
        square = 0.0
        a0, a1 = info["sheet"] + 0.01, T - info["sheet"] - 0.01
        d0 = 0.09
        fan = spec["fan"]
    zs = [0.0, 0.7, 1.5, H * 0.5, H - 2.4, H - 1.6, H - 0.8, H]

    def place(p, z):
        return (p[0], p[1], z)

    bump = spec.get("bumpedCorner")          # hardback: one board corner knocked in
    ear = spec.get("coverEar")               # softcover: cover corner curled away from the pages

    def deform(p, point, z):
        a, d, zz = p
        if bump and (a > T / 2) == (bump["side"] > 0) and abs(a - T / 2) > T / 2 - 0.3:
            w = smooth((d + zz - (D + H - bump["size"])) / bump["size"])
            a += bump["side"] * 0.06 * w                 # the board splits and flares a little
            zz -= bump["depth"] * w                      # and the corner itself is crushed back
            d -= bump["depth"] * w
        if ear and (a > T / 2) == (ear["side"] > 0) and abs(a - T / 2) > T / 2 - 0.2:
            w = smooth((d + zz - (D + H - ear["size"])) / ear["size"])
            a += ear["side"] * ear["lift"] * w * w
        return (a, d, zz)

    shell.prism(section, zs, cloth, place, cap="strip", deform=deform)

    # text block: gatherings pinched at the spine and looser at the fore-edge
    count = spec["gatherings"]
    weights = rng.uniform(0.75, 1.25, count)
    weights /= weights.sum()
    gaps = rng.uniform(0.012, 0.035, count - 1)
    for k in spec.get("openGaps", []):
        gaps[k] = spec["openGapCm"]                                    # where the book falls open
    inner_spine = a1 - a0
    inner_fore = inner_spine + (T * fan if not hard else 0.0)
    fore_total = inner_fore - gaps.sum()
    edges_spine = a0 + np.concatenate([[0], np.cumsum(weights)]) * inner_spine
    cursor = a0 - (inner_fore - inner_spine) / 2
    top_cut = spec.get("pageEar")            # one gathering with its top corner folded down
    for k in range(count):
        lo_s, hi_s = edges_spine[k], edges_spine[k + 1]
        lo_f, hi_f = cursor, cursor + weights[k] * fore_total
        cursor = hi_f + (gaps[k] if k < count - 1 else 0)
        centre = (k + 0.5) / count
        fore = D - square - (0.24 * (1 - (2 * centre - 1) ** 2) if hard else 0.0) - rng.uniform(0, 0.05)
        z0 = square + (0.0 if hard else 0.0) + rng.uniform(0, 0.015)
        z1 = H - square - rng.uniform(0, 0.03)
        poly = [(d0, z0), (fore, z0), (fore, z1), (d0, z1)]
        if top_cut and top_cut["gathering"] == k:
            c = top_cut["size"]
            poly = [(d0, z0), (fore, z0), (fore, z1 - c), (fore - c, z1), (d0, z1)]

        def side(a_spine, a_fore):
            return [shell.vert((a_spine + (a_fore - a_spine) * (d - d0) / (D - d0), d, z)) for d, z in poly]

        low, high = side(lo_s, lo_f), side(hi_s, hi_f)
        n = len(poly)
        shell.face(low[::-1], paper)
        shell.face(high, paper)
        for i in range(n):
            shell.face((low[i], low[(i + 1) % n], high[(i + 1) % n], high[i]), paper)
    if hard:                                                           # headbands
        half_in = T / 2 - info["board"]
        angles = np.linspace(0.30, math.pi - 0.30, 11)
        inside = [(T / 2 - half_in * math.cos(a), 0.14 + (info["joint"] - 0.05 - 0.14) * (1 - math.sin(a)) + 0.03) for a in angles]
        crescent = inside + [(a, max(d + 0.06, d0 + 0.02)) for a, d in reversed(inside)]
        for z in (square - 0.02, H - square - 0.26):
            shell.prism(crescent, [z, z + 0.28], thread, place)
        for frac in spec.get("bands", []):                             # raised sewn bands across the spine
            ring = [(T / 2 - (T / 2 + 0.035) * math.cos(a), 0.45 * (1 - math.sin(a)) - 0.035 * math.sin(a))
                    for a in np.linspace(0.12, math.pi - 0.12, 13)]
            back = [(T / 2 - (T / 2 - 0.015) * math.cos(a), 0.45 * (1 - math.sin(a)) - 0.005 * math.sin(a))
                    for a in np.linspace(0.12, math.pi - 0.12, 13)]
            shell.prism(ring + back[::-1], [H * frac, H * frac + 0.16], thread, place)
    slip = spec.get("slip")                 # a plain paper slip left between the pages; no print on it
    if slip:
        a = a0 + (a1 - a0) * slip["at"]
        shell.box((a, slip["d"], H - square - 3.0), (a + 0.018, slip["d"] + slip["w"], H - square + slip["out"]), paper)

    # local (a, d, z) -> ship: a along +X from x0, d from the spine face toward -Y, lean about the bottom aft edge
    lean = math.radians(spec["lean"])
    pts = np.array(shell.v)
    a, d, z = pts[:, 0], pts[:, 1], pts[:, 2]
    x = a * math.cos(lean) + z * math.sin(lean)
    zz = z * math.cos(lean) - a * math.sin(lean)
    zz += -zz.min()
    shell.v = [tuple(p) for p in np.column_stack([spec["x0"] + x - x.min() + 0.0, spec["spineY"] - d, TRAY_Z + spec["lift"] + zz])]
    slots = {
        cloth: finishes.detailed(f"H04 book cover {spec['cloth']} + T_H04_BookCloth", spec["cloth"], "T_H04_BookCloth"),
        paper: finishes.detailed("H04 book pages mat_0128 + T_H04_PageEdge", "mat_0128", "T_H04_PageEdge"),
        thread: finishes.plain(spec["thread"]),
    }
    repeats = {cloth: (2.0, 2.0), paper: (1.0, 4.0), thread: None}
    obj = make_object(f"H04 | books | {spec['id']} {spec['label']}", shell, finishes, slots, collection, repeats, smooth_angle=0.6)
    obj["h04_spec"] = json.dumps({k: v for k, v in spec.items() if k != "seed"})
    return obj


def tray_edge(tray, x):
    """Measured on the readback tray at ship X: front face Y, back of the raised edge Y, its top Z, underside Z."""
    from mathutils.bvhtree import BVHTree
    tree = tray_edge.cache.get(tray.name)
    if tree is None:
        depsgraph = bpy.context.evaluated_depsgraph_get()
        tree = tray_edge.cache[tray.name] = BVHTree.FromObject(tray, depsgraph)
    hit = tree.ray_cast(Vector((x, 255.0, TRAY_Z - 0.4)), Vector((0, 1, 0)))[0]      # blender +y = ship -Y
    front = -hit.y
    top, back = TRAY_Z, None
    y = front - 0.01
    while y > front - 1.5:
        point = tree.ray_cast(Vector((x, -y, TRAY_Z + 5)), Vector((0, 0, -1)))[0]
        if point is not None:
            top = max(top, point.z)
            if point.z > TRAY_Z + 0.03:
                back = y
        y -= 0.01
    under = tree.ray_cast(Vector((x, -(front - 0.8), TRAY_Z - 5)), Vector((0, 0, 1)))[0].z
    return dict(front=front, back=back, top=top, under=under)


tray_edge.cache = {}


def build_keeper(name, plate_x, finishes, collection, pad_toward, tray):
    """Clip-on shelf keeper: a 3 mm plate standing on the tray, clamped to the tray's raised front edge.
    plate_x: ship X of the plate face that touches the books; pad_toward: +1 if the books are at +X.
    The tray front is curved in plan, so the clamp is sized from the edge measured at both of its sides."""
    shell = Shell()
    metal, dark = "metal", "dark"
    t = 0.30
    x0, x1 = (plate_x - t, plate_x) if pad_toward > 0 else (plate_x, plate_x + t)
    shift = -0.10 if pad_toward > 0 else 0.10             # main() moves the keeper so the liner meets the books
    c0, c1 = (x0 + x1) / 2 - 0.9, (x0 + x1) / 2 + 0.9
    edges = [tray_edge(tray, c0 + shift), tray_edge(tray, c1 + shift)]
    front = max(e["front"] for e in edges)
    lip_back = min(e["back"] for e in edges)
    hem_top = max(e["top"] for e in edges)
    under = min(e["under"] for e in edges)
    nose = lip_back - 0.3
    outline = [(nose, TRAY_Z), (-299.2, TRAY_Z), (-299.2, TRAY_Z + 8.0), (-298.6, TRAY_Z + 8.7),
               (-283.4, TRAY_Z + 8.7), (-282.4, TRAY_Z + 8.2), (-279.2, TRAY_Z + 1.7), (-278.2, TRAY_Z + 1.2),
               (nose, TRAY_Z + 1.2)]
    shell.prism([(y, z) for y, z in outline], [x0, x1], metal, lambda p, x: (x, p[0], p[1]))
    # rolled top edge
    ring = [(0.34 * math.cos(a), 0.34 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 13)[:-1]]
    roll_x = (x0 + x1) / 2 - 0.25 * pad_toward             # the roll turns away from the books
    shell.prism(ring, [-298.6, -283.4], metal, lambda p, y: (roll_x + p[0], y, TRAY_Z + 8.7 + p[1]))
    # thin liner on the book side
    pad = (x1, x1 + 0.10) if pad_toward > 0 else (x0 - 0.10, x0)
    shell.box((pad[0], -298.4, TRAY_Z + 0.6), (pad[1], -283.6, TRAY_Z + 7.9), dark)
    # clamp over the raised front edge of the tray
    shell.box((c0, lip_back - 2.4, TRAY_Z), (c1, lip_back - 0.05, hem_top + 0.9), metal)        # heel behind the edge, on the tray
    shell.box((c0, lip_back - 0.05, hem_top + 0.05), (c1, front + 0.65, hem_top + 0.9), metal)  # top jaw over the edge
    shell.box((c0, front + 0.05, under - 0.75), (c1, front + 0.65, hem_top + 0.05), metal)      # front leg
    shell.box((c0, front - 2.0, under - 0.75), (c1, front + 0.05, under - 0.22), metal)         # lower jaw
    screw = [(0.32 * math.cos(a), 0.32 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 13)[:-1]]
    centre = ((x0 + x1) / 2, front - 1.1)
    shell.prism(screw, [under - 1.55, under], metal, lambda p, z: (centre[0] + p[0], centre[1] + p[1], z))
    knob = [(0.72 * math.cos(a) * (1 + 0.07 * math.cos(6 * a)), 0.72 * math.sin(a) * (1 + 0.07 * math.cos(6 * a)))
            for a in np.linspace(0, 2 * math.pi, 25)[:-1]]
    shell.prism(knob, [under - 2.1, under - 1.55], dark, lambda p, z: (centre[0] + p[0], centre[1] + p[1], z))
    slots = {metal: finishes.plain("mat_0002"), dark: finishes.plain("mat_0000")}
    obj = make_object(name, shell, finishes, slots, collection, {metal: None, dark: None}, smooth_angle=0.6)
    obj["h04_clamp"] = json.dumps(dict(trayFrontY=front, edgeBackY=lip_back, edgeTopZ=hem_top, trayUnderZ=under))
    return obj


# --------------------------------------------------------------------------- scene
def digest(path):
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def ship_bounds(obj):
    pts = np.array([obj.matrix_world @ v.co for v in obj.data.vertices])
    lo, hi = pts.min(0), pts.max(0)
    return [[round(float(lo[0]), 3), round(float(-hi[1]), 3), round(float(lo[2]), 3)],
            [round(float(hi[0]), 3), round(float(-lo[1]), 3), round(float(hi[2]), 3)]]


def triangles(obj):
    return sum(len(p.vertices) - 2 for p in obj.data.polygons)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.unit_settings.system = "NONE"
    manifest = json.loads((LAB / "SourceData" / "import-manifest.json").read_text(encoding="utf8"))
    textures = json.loads((PACKAGE / "textures" / "textures.json").read_text(encoding="utf8"))
    readback = json.loads((PACKAGE / "context" / "readback.json").read_text(encoding="utf8"))
    arrays = np.load(PACKAGE / "context" / "readback.npz")
    finishes = Finishes(manifest, textures)

    context = bpy.data.collections.new("CONTEXT client readback (not delivered art)")
    delivery = bpy.data.collections.new("H04 delivery")
    scene.collection.children.link(context)
    scene.collection.children.link(delivery)
    for ident, row in readback["parts"].items():
        mesh = bpy.data.meshes.new("CTX " + ident)
        verts = arrays[ident + "_v"].astype(float)
        mesh.from_pydata([blend_point(p) for p in verts], [], [tuple(t) for t in arrays[ident + "_t"]])
        mesh.update()
        slot = row["materialSlots"][0]
        mesh.materials.append(finishes.plain(slot, PREVIEW.get(ident)))
        obj = bpy.data.objects.new(f"CTX | {ident} | {row['what']}", mesh)
        obj["ship_id"] = ident
        obj["h04_role"] = "retire" if ident in RETIRE else "keep"
        context.objects.link(obj)

    spec = textures["sets"]["T_H04_TowelLayout"]["towel"]
    towel, shape = build_towel(spec, finishes, delivery)
    towel["h04_role"], towel["h04_replaces"] = "replace", "part_00201 (+ part_01416, part_01417 retired with it)"

    # the row is gathered between two keepers, aft of the star optic pod (part_02638, X 331.83..341.43)
    forward_face = 330.00
    books = [
        dict(id="part_01307", label="clothbound, tan", kind="hard", T=5.2, D=17.6, H=24.0, lean=0.0, spineY=-280.0 - 1.1,
             cloth="mat_0012", thread="mat_0008", gatherings=10, bands=[0.22], seed=7, lift=0.0,
             bumpedCorner=dict(side=-1, size=1.7, depth=0.20)),
        dict(id="part_01308", label="softcover, grey", kind="soft", T=3.9, D=16.0, H=22.6, lean=2.0, spineY=-280.0 - 0.3,
             cloth="mat_0023", thread="mat_0019", gatherings=8, fan=0.12, creases=[0.30, 0.62], seed=8, lift=0.0,
             openGaps=[4], openGapCm=0.10, coverEar=dict(side=-1, size=3.0, lift=0.45)),
        dict(id="part_01309", label="softcover, green-grey", kind="soft", T=3.2, D=15.0, H=21.4, lean=0.0, spineY=-280.0 - 0.7,
             cloth="mat_0006", thread="mat_0019", gatherings=7, fan=0.20, creases=[0.24, 0.50, 0.71], seed=9, lift=0.0,
             openGaps=[2, 4], openGapCm=0.13, pageEar=dict(gathering=3, size=1.8),
             coverEar=dict(side=1, size=2.6, lift=0.38), slip=dict(at=0.42, d=6.0, w=2.3, out=1.3)),
        dict(id="part_01310", label="clothbound, dark teal", kind="hard", T=4.6, D=17.2, H=23.6, lean=0.0, spineY=-280.0,
             cloth="mat_0035", thread="mat_0019", gatherings=9, bands=[0.78, 0.82], seed=10, lift=0.0,
             bumpedCorner=dict(side=1, size=1.5, depth=0.16)),
    ]
    made = []
    cursor = forward_face                                             # ship X of the next free face, going aft
    play = [0.05, 0.10, 0.07, 0.12]
    for book, gap in zip(books, play):
        book["x0"] = 0.0
        obj = build_book(book, finishes, delivery)
        lo, hi = ship_bounds(obj)
        shift = cursor - gap - hi[0]
        for v in obj.data.vertices:
            v.co.x += shift
        cursor = lo[0] + shift
        obj["h04_role"], obj["h04_replaces"] = "replace", book["id"]
        made.append(obj)
    aft_face = cursor - 0.06
    tray = next(o for o in context.objects if o["ship_id"] == "part_00155")
    bpy.context.view_layer.update()
    keepers = [build_keeper("H04 | books | keeper forward (new)", forward_face, finishes, delivery, -1, tray),
               build_keeper("H04 | books | keeper aft (new)", aft_face, finishes, delivery, 1, tray)]
    # the liners are 1 mm proud of the plates on the book side: move each keeper so its liner, not the plate, is at the face
    for obj, sign in zip(keepers, (1, -1)):
        for v in obj.data.vertices:
            v.co.x += sign * 0.10
        obj["h04_role"], obj["h04_replaces"] = "new", ""

    scene["h04_ticket"] = TICKET
    scene["h04_retire"] = json.dumps(RETIRE)
    blend = PACKAGE / "K01-HAB-H04.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))

    (PACKAGE / "meshes").mkdir(exist_ok=True)
    rows = []
    for obj in [towel] + made + keepers:
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        name = obj.name.split(" | ")[1] + "-" + obj.name.split(" | ")[2].split(" ")[0 if obj["h04_role"] != "new" else 1]
        name = "SM_H04_" + name.replace("(", "").replace(")", "")
        path = PACKAGE / "meshes" / (name + ".obj")
        bpy.ops.wm.obj_export(filepath=str(path), export_selected_objects=True, export_materials=False,
                              export_uv=True, export_normals=True, forward_axis="Y", up_axis="Z",
                              export_triangulated_mesh=True, apply_modifiers=True)
        rows.append(dict(
            object=obj.name, role=obj["h04_role"], replaces=obj["h04_replaces"], mesh="meshes/" + path.name,
            meshSHA256=digest(path), vertices=len(obj.data.vertices), triangles=triangles(obj),
            boundsShipCm=ship_bounds(obj), uvChannels=[uv.name for uv in obj.data.uv_layers],
            slots=[dict(slot=i, material=m.name, baseFinish=m.get("h04_base"), detailSet=m.get("h04_detail"),
                        layoutSet=m.get("h04_layout")) for i, m in enumerate(obj.data.materials)]))
    changes = dict(
        ticket=TICKET, installed=False,
        frame="ship cm, +X nose, +Y starboard, Z up; the .blend and the OBJ files store (X, -Y, Z)",
        model=blend.name, modelSHA256=digest(blend), retire=RETIRE,
        towelShape=shape, towelPattern=spec, rowGatheredBetweenXCm=[round(aft_face, 3), forward_face],
        parts=rows, triangles=sum(r["triangles"] for r in rows))
    (PACKAGE / "changes-h04.json").write_text(json.dumps(changes, indent=1, ensure_ascii=False), encoding="utf-8")
    for row in rows:
        print(row["object"], row["triangles"], row["boundsShipCm"])
    print("H04 BUILD DONE", len(rows), "objects", changes["triangles"], "triangles")


if __name__ == "__main__":
    main()
