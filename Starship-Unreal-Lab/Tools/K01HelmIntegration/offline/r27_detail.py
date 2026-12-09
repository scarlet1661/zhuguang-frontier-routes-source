"""R27 geometry: press real stiffening ribs into the five factory centre roof panels.

The accepted R26 ceiling still uses the original 44-polygon headliner sheets: flat
0.8-1.2 m panels with no relief. This pass lays conforming pressed beads on each panel
(seven per panel, 1.8 cm wide, 3 mm proud, tapered at both ends) as one mesh per panel.
"""
import math
from pathlib import Path
import sys

import bmesh
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r24_cabin as room

PANELS = ("Hull lining | Cockpit_n00141_roof_1", "Hull lining | Cockpit_n00141_roof_2",
          "Hull lining | Cockpit_n00141_roof_3", "Hull lining | Cockpit_n00143_roof_2",
          "Hull lining | Cockpit_n00143_roof_3")
SHELL = "Cabin | lining, side services and window header"
HEADLINER = "Cabin | flax grey pin-grain headliner"
PROFILE = [(math.cos(math.pi * i / 6), math.sin(math.pi * i / 6)) for i in range(7)]


def panel_mesh(name, panel, group):
    """Seven tapered beads across the panel, sampled onto its real lower surface."""
    mesh = bpy.data.meshes.new(name)
    verts, faces = [], []
    matrix = panel.matrix_world
    lo = Vector((1e9, 1e9, 1e9))
    hi = Vector((-1e9, -1e9, -1e9))
    for v in panel.data.vertices:
        w = matrix @ v.co
        lo = Vector((min(lo.x, w.x), min(lo.y, w.y), min(lo.z, w.z)))
        hi = Vector((max(hi.x, w.x), max(hi.y, w.y), max(hi.z, w.z)))
    x0, x1 = lo.x + 7.0, hi.x - 7.0
    y_lo, y_hi = lo.y + 9.0, hi.y - 9.0
    count = max(3, int((y_hi - y_lo) / 22.0) + 1)
    ys = [y_lo + (y_hi - y_lo) * i / (count - 1) for i in range(count)]
    for y in ys:
        stations = []
        xs = [x0 + (x1 - x0) * i / 14 for i in range(15)]
        for x in xs:
            hit, point, normal, _ = panel.ray_cast(Vector((x, y, lo.z - 30.0)), Vector((0, 0, 1)))
            if not hit:
                break
            surface = matrix @ point
            taper = min(1.0, (x - x0) / 8.0, (x1 - x) / 8.0)
            taper = max(0.0, taper)
            ring = []
            for dx, dz in PROFILE:
                ring.append(surface + Vector((0, dx * 0.9, -dz * 0.30 * taper)))
            ring.append(surface + Vector((0, 0.85, 0.02)))
            ring.append(surface + Vector((0, -0.85, 0.02)))
            stations.append(ring)
        if len(stations) < 3:
            raise ValueError(("Panel bead could not follow the surface", name, y))
        base = len(verts)
        n = len(stations[0])
        for ring in stations:
            verts.extend(ring)
        for i in range(len(stations) - 1):
            for j in range(n):
                k = (j + 1) % n
                faces.append((base + i * n + j, base + i * n + k,
                              base + (i + 1) * n + k, base + (i + 1) * n + j))
        faces.append(tuple(range(base, base + n)))
        last = base + (len(stations) - 1) * n
        faces.append(tuple(reversed(range(last, last + n))))
    mesh.from_pydata([tuple(v) for v in verts], [], faces)
    mesh.materials.append(bpy.data.materials[HEADLINER])
    bm = bmesh.new()
    try:
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(mesh)
    finally:
        bm.free()
    mesh.update()
    for poly in mesh.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    group.objects.link(obj)
    return obj


def build():
    if Path(bpy.data.filepath).resolve() != (room.OUT.parent / "R26/K01-R26.blend").resolve():
        raise ValueError("R27 builds on the accepted R26 scene")
    group = bpy.data.collections.get("R27 | Pressed roof ribs")
    if group is not None:
        raise ValueError("R27 roof ribs already present")
    group = bpy.data.collections.new("R27 | Pressed roof ribs")
    bpy.context.scene.collection.children.link(group)
    rows = []
    for index, name in enumerate(PANELS):
        panel = bpy.data.objects[name]
        tag = "port" if panel.bound_box[0][1] >= 0 else "starboard"
        label = f"R27 | {tag} roof panel {index + 1} pressed ribs"
        panel_mesh(label, panel, group)
        rows.append(dict(object=label, module=SHELL, action="add"))
    bpy.context.view_layer.update()
    return rows


if __name__ == "__main__":
    print(build())
