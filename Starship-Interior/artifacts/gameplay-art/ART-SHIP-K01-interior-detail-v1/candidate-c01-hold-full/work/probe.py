import sys
sys.dont_write_bytecode = True
import bpy, bmesh
import numpy as np
from mathutils import Vector

scene, graph = bpy.context.scene, bpy.context.evaluated_depsgraph_get()


def ray(o, d, reach=3000):
    hit, p, n, _, obj, _ = scene.ray_cast(graph, Vector((o[0], -o[1], o[2])), Vector((d[0], -d[1], d[2])).normalized(), distance=reach)
    if not hit:
        return None
    return (round(p.x, 2), round(-p.y, 2), round(p.z, 2)), obj.get("ship_name", obj.name)


def by_name(short):
    return [o for o in bpy.data.objects if o.get("ship_name") == short]


def islands(short):
    for obj in by_name(short):
        bm = bmesh.new(); bm.from_mesh(obj.data)
        seen, out = set(), []
        for v in bm.verts:
            if v.index in seen:
                continue
            stack, pts = [v], []
            seen.add(v.index)
            while stack:
                a = stack.pop(); pts.append(obj.matrix_world @ a.co)
                for e in a.link_edges:
                    b = e.other_vert(a)
                    if b.index not in seen:
                        seen.add(b.index); stack.append(b)
            p = np.array([[q.x, -q.y, q.z] for q in pts])
            out.append((p.min(0).round(2).tolist(), p.max(0).round(2).tolist(), len(pts)))
        print("ISLANDS", short, obj.name, len(out))
        for lo, hi, n in sorted(out)[:40]:
            print("    ", lo, hi, n)
        bm.free()


print("== materials")
used = {}
for o in bpy.data.objects:
    if o.type == "MESH" and not o.get("client_keep_out"):
        for m in o.data.materials:
            if m:
                used.setdefault(m.name, 0); used[m.name] += 1
for name in sorted(used):
    m = bpy.data.materials[name]
    col = None
    if m.use_nodes:
        for node in m.node_tree.nodes:
            if node.type == "BSDF_PRINCIPLED":
                c = node.inputs["Base Color"].default_value
                e = node.inputs["Emission Strength"].default_value if "Emission Strength" in node.inputs else 0
                col = ([round(v, 3) for v in c[:3]], round(node.inputs["Roughness"].default_value, 2), round(node.inputs["Metallic"].default_value, 2), round(e, 2),
                       bool(node.inputs["Base Color"].links))
    print("  ", name, m.get("ship_material_name"), used[name], col)

print("== aft bulkhead top")
for z in (262, 268, 272, 276, 282, 288, 294, 297):
    print(z, [ray((-600, y, z), (-1, 0, 0)) for y in (0, 60, 95, 150, 250, 285)])
print("== fwd bulkhead top")
for z in (262, 276, 288, 294, 297):
    print(z, [ray((-300, y, z), (1, 0, 0)) for y in (0, 95, 150, 250)])
print("== cove profile at x -480 / -300 / -710, rays +y and -y")
for x in (-480, -300, -710, -400, -560):
    for z in (200, 215, 226, 230, 236, 246, 252, 258, 264, 268, 271, 274, 277, 280, 283, 286, 288.5, 289.5):
        print(x, z, ray((x, 262, z), (0, 1, 0)), ray((x, -262, z), (0, -1, 0)))
print("== up rays at x -480,-300,-400,-710,-700")
for x in (-480, -300, -400, -710, -700, -690):
    print(x, [(y, ray((x, y, 200), (0, 0, 1))) for y in (0, 85, 120, 200, 260, 270, 274, 277, 285, 295, 305)])
print("== gap between wall bays x -400, -560: rays -y from y -250")
for x in (-408, -404, -400, -396, -392, -568, -560, -552, -245, -715):
    print(x, [(z, ray((x, -250, z), (0, -1, 0))) for z in (30, 45, 60, 100, 200, 232, 245, 252)])
print("== plinth & deck at aft/fwd ends, down rays")
for x in (-715, -705, -699, -230, -220):
    print(x, [(y, ray((x, y, 100), (0, 0, -1))) for y in (110, 150, 220, 300, 315)])
print("== door openings, rays along x at y 0 / 50 / 85")
for y in (0, 50, 80, 87):
    print(y, ray((-450, y, 120), (-1, 0, 0)), ray((-450, y, 120), (1, 0, 0)))
for name in ("HabitatMesh_1467", "HabitatMesh_1469", "CargoMesh_0236", "CargoMesh_1470", "Formed_panel_n01072-1", "CargoMesh_0297", "HabitatMesh_1723",
             "CargoMesh_1478", "CargoMesh_1479", "HabitatMesh_1570", "CargoMesh_0253", "ServiceMesh_1086", "CargoMesh_0834", "CargoMesh_0854", "Wall_n00018_frame",
             "Wall_n00238_rail", "CargoOverview", "CargoMesh_0017", "CargoMesh_1947", "Tray_n00994_housing", "BackStop", "LatchBody", "GuideRail",
             "ServiceMesh_1090", "CargoMesh_0879"):
    try:
        islands(name)
    except Exception as e:
        print("ERR", name, e)
print("PROBE DONE")
