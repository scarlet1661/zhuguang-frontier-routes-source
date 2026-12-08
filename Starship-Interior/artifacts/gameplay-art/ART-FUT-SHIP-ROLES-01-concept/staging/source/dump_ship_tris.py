# ART-FUT-SHIP-ROLES-01 (Claude): read-only dump of a ship concept .blend - every mesh object's evaluated triangles (world space, Blender
# metres) with its collections, for CPU same-scale silhouettes. Hidden / excluded collections are switched on IN MEMORY ONLY so the hidden
# comparison hulls and gear are evaluated too; the original flags are recorded and the .blend is never saved.
# Usage: blender -b <file.blend> --python dump_ship_tris.py -- <out.npz> <out.json>
import bpy, sys, json
import numpy as np
OUTZ, OUTJ = sys.argv[sys.argv.index("--") + 1:][:2]
def walk(lc):
    yield lc
    for c in lc.children: yield from walk(c)
flags = {}
for lc in walk(bpy.context.view_layer.layer_collection):
    flags[lc.name] = {"exclude": lc.exclude, "hideViewport": lc.collection.hide_viewport, "hideRender": lc.collection.hide_render}
    lc.exclude = False; lc.collection.hide_viewport = False
for o in bpy.data.objects: o.hide_viewport = False
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get(); tris, objs = [], []
for o in bpy.context.view_layer.objects:
    if o.type != "MESH": continue
    e = o.evaluated_get(dg); m = e.to_mesh(); m.calc_loop_triangles(); M = np.array(o.matrix_world)
    if len(m.vertices) == 0 or len(m.loop_triangles) == 0: e.to_mesh_clear(); continue
    V = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", V); V = V.reshape(-1, 3); V = (np.c_[V, np.ones(len(V))] @ M.T)[:, :3]
    T = np.empty(len(m.loop_triangles) * 3, np.int64); m.loop_triangles.foreach_get("vertices", T); T = T.reshape(-1, 3)
    tris.append(V[T]); objs.append({"name": o.name, "triangles": int(len(T)), "boundsMin": V.min(0).round(3).tolist(), "boundsMax": V.max(0).round(3).tolist(),
                                    "collections": [c.name for c in o.users_collection], "hideRender": o.hide_render})
    e.to_mesh_clear()
A = np.concatenate(tris); np.savez_compressed(OUTZ, tris=A.astype(np.float32))
json.dump({"blend": bpy.data.filepath, "collectionFlags": flags, "objects": objs, "triangles": int(len(A)),
           "boundsMin": A.reshape(-1, 3).min(0).round(3).tolist(), "boundsMax": A.reshape(-1, 3).max(0).round(3).tolist()},
          open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("SHIP_DUMP", len(objs), len(A), sorted({c for o in objs for c in o["collections"]}))
