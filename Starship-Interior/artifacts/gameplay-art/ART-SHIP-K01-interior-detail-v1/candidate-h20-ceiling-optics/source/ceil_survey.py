"""Lists every baseline mesh that reaches above a height, with ship-cm bounds, materials and emission.

blender <baseline .blend> --python ceil_survey.py -- <out json> [zmin]          (the baseline is read, never saved)
Ship cm, +X nose, +Y starboard, Z up; the library stores y = -ship Y.
"""
import json
import sys

sys.dont_write_bytecode = True
import bpy
import numpy as np

args = sys.argv[sys.argv.index("--") + 1:]
out, zmin = args[0], float(args[1]) if len(args) > 1 else 190.0
scale = bpy.context.scene.unit_settings.scale_length


def emission(mat):
    if not mat or not mat.node_tree:
        return None
    for node in mat.node_tree.nodes:
        if node.type == "BSDF_PRINCIPLED":
            strength = node.inputs["Emission Strength"].default_value
            colour = list(node.inputs["Emission Color"].default_value)[:3]
            if strength > 0 and max(colour) > 0:
                return [round(strength, 3)] + [round(c, 3) for c in colour]
        if node.type == "EMISSION":
            return [round(node.inputs["Strength"].default_value, 3)]
    return None


rows = []
for ob in bpy.data.objects:
    if ob.type != "MESH" or not len(ob.data.vertices):
        continue
    co = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    m = np.array(ob.matrix_world)
    w = co @ m[:3, :3].T + m[:3, 3]
    w[:, 1] *= -1
    if w[:, 2].max() < zmin:
        continue
    ob.data.calc_loop_triangles()
    rows.append(dict(name=ob.name, lo=np.round(w.min(0), 2).tolist(), hi=np.round(w.max(0), 2).tolist(), tris=len(ob.data.loop_triangles),
                     mats=[s.material.name if s.material else None for s in ob.material_slots],
                     emit={s.material.name: emission(s.material) for s in ob.material_slots if s.material and emission(s.material)},
                     props={k: (v if isinstance(v, (str, int, float)) else str(v)) for k, v in ob.items() if not k.startswith("_")},
                     coll=[c.name for c in ob.users_collection], hidden=bool(ob.hide_render or ob.hide_viewport)))
json.dump(dict(scale=scale, objects=len(bpy.data.objects), rows=rows,
               lights=[dict(name=o.name, type=o.data.type, at=[round(o.matrix_world.translation.x, 2), round(-o.matrix_world.translation.y, 2), round(o.matrix_world.translation.z, 2)]) for o in bpy.data.objects if o.type == "LIGHT"]),
          open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("SURVEY", len(rows))
