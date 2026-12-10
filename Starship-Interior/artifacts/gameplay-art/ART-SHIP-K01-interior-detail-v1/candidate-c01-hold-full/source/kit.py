"""Part-building kit for the Kestrel bay detail orders (habitat H02; reusable for hold and service bay).

Everything is written in ship centimetres (+X nose, +Y starboard, Z up: the frame of import-manifest.json).
The .blend stores Blender (x, y, z) = ship (X, -Y, Z); the conversion happens here and nowhere else.

Two kinds of object:
* unique(...)  one mesh, drawn where it stands (object origin at the ship origin);
* place(...)   an instance of a kit mesh: the mesh is drawn once in its own local frame (key -> builder)
               and every placement shares that mesh data. The change list names the key as instanceOf and
               gives the placement (origin and the three local axes, ship frame).

Every object records what it is fixed to (support: names of base or new objects it must touch) and how
(fixing: a few words). probe() measures a mounting surface in the scene before something is put on it.
"""
import json
import math
import sys

sys.dont_write_bytecode = True
import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

AXIS = {"x": 0, "y": 1, "z": 2}
FLIP = np.diag([1.0, -1.0, 1.0])
PREFIX = "H02"
STATE = dict(collection=None, meshes={}, rows=[], measured={}, dropped=[], names=set())


# ------------------------------------------------------------------------------------------- scene probes
def base_name(short):
    """Full object name of the base part with this manifest name (must be unique), or the name itself."""
    if short in bpy.data.objects:
        return short
    found = [o.name for o in bpy.data.objects if o.get("ship_name") == short]
    if len(found) != 1:
        raise ValueError(("Base part not found exactly once", short, found))
    return found[0]


def refresh():
    bpy.context.view_layer.update()


def probe(origin, direction, expect=None, at=None, axis=None, tolerance=0.06, reach=2000.0):
    """First surface along a ray (ship cm). With expect/at/axis the hit must be that part at that coordinate."""
    scene, graph = bpy.context.scene, bpy.context.evaluated_depsgraph_get()
    o = Vector((origin[0], -origin[1], origin[2]))
    d = Vector((direction[0], -direction[1], direction[2])).normalized()
    hit, p, _, _, obj, _ = scene.ray_cast(graph, o, d, distance=reach)
    if not hit:
        if expect is not None:
            raise ValueError(("Nothing along the ray", origin, direction))
        return None, None
    point = (p.x, -p.y, p.z)
    name = obj.get("ship_name", obj.name)
    if expect is not None:
        wanted = (expect,) if isinstance(expect, str) else tuple(expect)
        if name not in wanted or abs(point[AXIS[axis]] - at) > tolerance:
            raise ValueError(("Mounting surface is not where expected", origin, direction, name, point, expect, at))
    return point, name


def surface(origin, direction, reach=2000.0):
    """(coordinate along the ray axis, full object name) of the first hit; for measuring, not asserting."""
    scene, graph = bpy.context.scene, bpy.context.evaluated_depsgraph_get()
    o = Vector((origin[0], -origin[1], origin[2]))
    d = Vector((direction[0], -direction[1], direction[2])).normalized()
    hit, p, _, _, obj, _ = scene.ray_cast(graph, o, d, distance=reach)
    if not hit:
        return None, None
    return (p.x, -p.y, p.z), obj.name


# ------------------------------------------------------------------------------------------------ shapes
class Shape:
    """Faces with a finish each. Closed shells only (normals are made outward at the end)."""

    def __init__(self):
        self.verts, self.faces = [], []

    def poly(self, points, finish):
        start = len(self.verts)
        self.verts += [tuple(float(v) for v in p) for p in points]
        self.faces.append((list(range(start, start + len(points))), finish))
        return self

    def loft(self, rings, finish, caps=True):
        n = len(rings[0])
        for a, b in zip(rings, rings[1:]):
            for i in range(n):
                self.poly([a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]], finish)
        if caps:
            self.poly(rings[0], finish)
            self.poly(rings[-1], finish)
        return self

    def box(self, lo, hi, finish):
        return self.slab(lo, hi, "z", 1, 0.0, finish)

    def slab(self, lo, hi, axis, sign, chamfer, finish):
        """Box lo..hi whose exposed face (the `sign` end of `axis`) has its four edges chamfered."""
        k = AXIS[axis]
        u, v = [i for i in range(3) if i != k]
        lo, hi = [min(a, b) for a, b in zip(lo, hi)], [max(a, b) for a, b in zip(lo, hi)]
        back, front = (lo[k], hi[k]) if sign > 0 else (hi[k], lo[k])

        def ring(pos, inset):
            out = []
            for a, b in ((lo[u] + inset, lo[v] + inset), (hi[u] - inset, lo[v] + inset),
                         (hi[u] - inset, hi[v] - inset), (lo[u] + inset, hi[v] - inset)):
                p = [0.0, 0.0, 0.0]
                p[k], p[u], p[v] = pos, a, b
                out.append(p)
            return out
        rings = [ring(back, 0.0)]
        if chamfer > 0:
            rings += [ring(front - sign * chamfer, 0.0), ring(front, chamfer)]
        else:
            rings.append(ring(front, 0.0))
        return self.loft(rings, finish)

    def rounded(self, lo, hi, axis, sign, radius, finish, chamfer=0.0, n=4):
        """Slab with rounded corners in the plane normal to `axis` (a pad, a plate, a cushion outline)."""
        k = AXIS[axis]
        u, v = [i for i in range(3) if i != k]
        lo, hi = [min(a, b) for a, b in zip(lo, hi)], [max(a, b) for a, b in zip(lo, hi)]
        back, front = (lo[k], hi[k]) if sign > 0 else (hi[k], lo[k])
        radius = min(radius, (hi[u] - lo[u]) / 2 - 1e-3, (hi[v] - lo[v]) / 2 - 1e-3)

        def ring(pos, inset):
            out, r = [], max(radius - inset, 1e-3)
            for cu, cv, a0 in ((hi[u] - radius, hi[v] - radius, 0), (lo[u] + radius, hi[v] - radius, 90),
                               (lo[u] + radius, lo[v] + radius, 180), (hi[u] - radius, lo[v] + radius, 270)):
                for i in range(n + 1):
                    t = math.radians(a0 + 90 * i / n)
                    p = [0.0, 0.0, 0.0]
                    p[k], p[u], p[v] = pos, cu + r * math.cos(t), cv + r * math.sin(t)
                    out.append(p)
            return out
        rings = [ring(back, 0.0)]
        if chamfer > 0:
            rings += [ring(front - sign * chamfer, 0.0), ring(front, chamfer)]
        else:
            rings.append(ring(front, 0.0))
        return self.loft(rings, finish)

    def cyl(self, centre, axis, a0, a1, radius, finish, n=10, chamfer=0.0):
        """Cylinder along `axis` from a0 to a1 (coordinates on that axis); chamfer applies to the a1 end."""
        k = AXIS[axis]
        u, v = [i for i in range(3) if i != k]

        def ring(pos, r):
            out = []
            for i in range(n):
                t = 2 * math.pi * i / n
                p = [0.0, 0.0, 0.0]
                p[k], p[u], p[v] = pos, centre[u] + r * math.cos(t), centre[v] + r * math.sin(t)
                out.append(p)
            return out
        rings = [ring(a0, radius)]
        if chamfer > 0:
            rings += [ring(a1 - math.copysign(chamfer, a1 - a0), radius), ring(a1, radius - chamfer)]
        else:
            rings.append(ring(a1, radius))
        return self.loft(rings, finish)

    def cone(self, centre, axis, a0, a1, r0, r1, finish, n=12):
        k = AXIS[axis]
        u, v = [i for i in range(3) if i != k]

        def ring(pos, r):
            out = []
            for i in range(n):
                t = 2 * math.pi * i / n
                p = [0.0, 0.0, 0.0]
                p[k], p[u], p[v] = pos, centre[u] + r * math.cos(t), centre[v] + r * math.sin(t)
                out.append(p)
            return out
        return self.loft([ring(a0, r0), ring(a1, r1)], finish)

    def annulus(self, centre, axis, a0, a1, r_out, r_in, finish, n=24):
        k = AXIS[axis]
        u, v = [i for i in range(3) if i != k]

        def ring(pos, r):
            out = []
            for i in range(n):
                t = 2 * math.pi * i / n
                p = [0.0, 0.0, 0.0]
                p[k], p[u], p[v] = pos, centre[u] + r * math.cos(t), centre[v] + r * math.sin(t)
                out.append(p)
            return out
        a, b, c, d = ring(a0, r_out), ring(a1, r_out), ring(a1, r_in), ring(a0, r_in)
        for i in range(n):
            j = (i + 1) % n
            for p, q in ((a, b), (b, c), (c, d), (d, a)):
                self.poly([p[i], p[j], q[j], q[i]], finish)
        return self

    def prism(self, section, axis, a0, a1, finish):
        """Polygon `section` (pairs on the two other axes, in axis order) extruded from a0 to a1."""
        k = AXIS[axis]
        u, v = [i for i in range(3) if i != k]

        def ring(pos):
            out = []
            for a, b in section:
                p = [0.0, 0.0, 0.0]
                p[k], p[u], p[v] = pos, a, b
                out.append(p)
            return out
        return self.loft([ring(a0), ring(a1)], finish)

    def tube(self, path, radius, finish, n=10):
        """Round tube along a polyline (use fillet() first for bends). Rings lie in the bisector planes."""
        pts = [np.array(p, dtype="f8") for p in path]
        dirs = []
        for i in range(len(pts)):
            a = pts[i] - pts[i - 1] if i else pts[1] - pts[0]
            b = pts[i + 1] - pts[i] if i + 1 < len(pts) else pts[-1] - pts[-2]
            a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
            t = a + b
            dirs.append((t / np.linalg.norm(t), 1.0 / max(math.sqrt((1 + float(a @ b)) / 2), 0.35)))
        ref = np.array([0.0, 0.0, 1.0]) if abs(dirs[0][0][2]) < 0.9 else np.array([1.0, 0.0, 0.0])
        u = np.cross(dirs[0][0], ref)
        u /= np.linalg.norm(u)
        rings = []
        for p, (t, stretch) in zip(pts, dirs):
            u = u - t * float(u @ t)                      # carry the frame along without twist
            u /= np.linalg.norm(u)
            v = np.cross(t, u)
            rings.append([p + radius * (math.cos(2 * math.pi * i / n) * u + math.sin(2 * math.pi * i / n) * v) for i in range(n)])
        return self.loft(rings, finish)

    def merge(self, other, offset=(0, 0, 0)):
        start = len(self.verts)
        self.verts += [(x + offset[0], y + offset[1], z + offset[2]) for x, y, z in other.verts]
        self.faces += [([i + start for i in f], finish) for f, finish in other.faces]
        return self

    def triangles(self):
        return sum(len(f) - 2 for f, _ in self.faces)

    def bounds(self):
        p = np.array(self.verts)
        return p.min(0), p.max(0)

    def area_by_finish(self):
        out = {}
        for f, finish in self.faces:
            p = np.array([self.verts[i] for i in f])
            out[finish] = out.get(finish, 0.0) + sum(
                0.5 * float(np.linalg.norm(np.cross(p[i] - p[0], p[i + 1] - p[0]))) for i in range(1, len(p) - 1))
        return out

    def tris_by_finish(self):
        out = {}
        for f, finish in self.faces:
            out[finish] = out.get(finish, 0) + len(f) - 2
        return out


def fillet(points, radius, steps=4):
    """Polyline with every inner corner replaced by an arc of `radius` (for tubes and cable runs)."""
    pts = [np.array(p, dtype="f8") for p in points]
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        a, b = pts[i - 1] - pts[i], pts[i + 1] - pts[i]
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        a, b = a / la, b / lb
        cosang = float(np.clip(a @ b, -1, 1))
        if cosang < -0.999:
            out.append(pts[i])
            continue
        half = math.acos(cosang) / 2
        dist = min(radius / math.tan(half), la / 2, lb / 2)
        r = dist * math.tan(half)
        centre = pts[i] + (a + b) / np.linalg.norm(a + b) * (r / math.sin(half))
        p0, p1 = pts[i] + a * dist, pts[i] + b * dist
        v0, v1 = p0 - centre, p1 - centre
        sweep = math.acos(float(np.clip(v0 @ v1 / (np.linalg.norm(v0) * np.linalg.norm(v1)), -1, 1)))
        axis = np.cross(v0, v1)
        axis /= np.linalg.norm(axis)
        for s in range(steps + 1):
            t = sweep * s / steps
            out.append(centre + v0 * math.cos(t) + np.cross(axis, v0) * math.sin(t))
    out.append(pts[-1])
    return [tuple(p) for p in out]


def spread(a, b, pitch):
    """Evenly spaced positions from a to b, about `pitch` apart, ends included."""
    count = max(1, round(abs(b - a) / pitch))
    return [a + (b - a) * i / count for i in range(count + 1)]


def basis(z=(0, 0, 1), x=None):
    """Rotation whose third column is `z` (the local up of a kit mesh) and first column is near `x`."""
    z = np.array(z, dtype="f8")
    z /= np.linalg.norm(z)
    if x is None:
        x = (1, 0, 0) if abs(z[0]) < 0.9 else (0, 1, 0)
    x = np.array(x, dtype="f8")
    x = x - z * float(x @ z)
    x /= np.linalg.norm(x)
    y = np.cross(z, x)
    return np.column_stack([x, y, z])


# ----------------------------------------------------------------------------------------------- objects
def start(prefix, group_name):
    STATE.update(collection=None, meshes={}, rows=[], measured={}, dropped=[], names=set())
    globals()["PREFIX"] = prefix
    if any(c.name.startswith(prefix + " |") for c in bpy.data.collections):
        raise ValueError("New parts are already in this scene")
    group = bpy.data.collections.new(f"{prefix} | {group_name}")
    bpy.context.scene.collection.children.link(group)
    STATE["collection"] = group
    return group


def _mesh(name, shape):
    names = []
    for _, finish in shape.faces:
        if finish not in names:
            names.append(finish)
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(FLIP @ np.array(v)) for v in shape.verts], [], [f for f, _ in shape.faces])
    for finish in names:
        if finish not in bpy.data.materials:
            raise ValueError(("Finish is not in the scene", finish))
        mesh.materials.append(bpy.data.materials[finish])
    mesh.polygons.foreach_set("material_index", [names.index(finish) for _, finish in shape.faces])
    mesh.polygons.foreach_set("use_smooth", [False] * len(shape.faces))
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    return mesh


def _supports(support):
    return [s if s.startswith(PREFIX + " |") else base_name(s) for s in support]


def _row(obj, name, zone, shape, support, fixing, moves_with, instance_of, origin, rot, why):
    pts = np.array(shape.verts) @ np.array(rot).T + np.array(origin)
    area = shape.area_by_finish()
    row = dict(object=name, action="add", zone=zone, finish=max(area, key=area.get), finishTriangles=shape.tris_by_finish(),
               triangles=shape.triangles(), boundsMin=[round(float(v), 3) for v in pts.min(0)],
               boundsMax=[round(float(v), 3) for v in pts.max(0)], support=_supports(support), fixing=fixing,
               instanceOf=instance_of, purpose=why)
    if instance_of:
        row["placement"] = dict(origin=[round(float(v), 4) for v in origin],
                                axisX=[round(float(v), 6) for v in np.array(rot)[:, 0]],
                                axisY=[round(float(v), 6) for v in np.array(rot)[:, 1]],
                                axisZ=[round(float(v), 6) for v in np.array(rot)[:, 2]])
    if moves_with:
        row["movesWith"] = moves_with
    obj["new_zone"], obj["new_support"] = zone, json.dumps(row["support"], ensure_ascii=False)
    if moves_with:
        obj["new_moves_with"] = moves_with
    STATE["rows"].append(row)
    return row


def _name(zone, name):
    full = f"{PREFIX} | {zone} | {name}"
    if full in STATE["names"]:
        raise ValueError(("Duplicate object name", full))
    STATE["names"].add(full)
    return full


def unique(zone, name, shape, support, fixing, why, moves_with=None):
    """One object with its own mesh, drawn in place."""
    full = _name(zone, name)
    obj = bpy.data.objects.new(full, _mesh(full, shape))
    STATE["collection"].objects.link(obj)
    _row(obj, full, zone, shape, support, fixing, moves_with, None, (0, 0, 0), np.eye(3), why)
    return full


def define(key, builder):
    """Register a kit mesh (drawn once, local ship-handed frame) under `key`."""
    if key not in STATE["meshes"]:
        shape = builder()
        STATE["meshes"][key] = (shape, _mesh(f"{PREFIX} kit | {key}", shape))
    return key


def place(key, zone, name, at, support, fixing, why, rot=None, moves_with=None):
    """An instance of kit mesh `key` at ship point `at` with local axes `rot` (columns, ship frame)."""
    shape, mesh = STATE["meshes"][key]
    rot = np.eye(3) if rot is None else np.array(rot, dtype="f8")
    if abs(np.linalg.det(rot) - 1) > 1e-6:
        raise ValueError(("Placement is not a rotation", key, name))
    full = _name(zone, name)
    obj = bpy.data.objects.new(full, mesh)
    m = np.eye(4)
    m[:3, :3] = FLIP @ rot @ FLIP
    m[:3, 3] = FLIP @ np.array(at, dtype="f8")
    obj.matrix_world = Matrix(m.tolist())
    STATE["collection"].objects.link(obj)
    _row(obj, full, zone, shape, support, fixing, moves_with, key, at, rot, why)
    return full


def measured(key, value):
    STATE["measured"][key] = value


def dropped(item, reason):
    STATE["dropped"].append(dict(item=item, reason=reason))
