# ART-FUT-TRANSIT-01 (Claude): read-only dump of the K-01 exterior source - object list, bounds, and every evaluated triangle (world space,
# Blender metres) into an .npz for CPU silhouettes (no GPU, the .blend is never saved). Usage: blender -b <KestrelExterior.blend> --python dump_k01.py -- <out.npz> <out.json>
import bpy, sys, json
import numpy as np
OUTZ, OUTJ = sys.argv[sys.argv.index("--") + 1:][:2]
dg = bpy.context.evaluated_depsgraph_get(); tris, objs = [], []
for o in bpy.context.scene.objects:
    if o.type != "MESH" or o.hide_render: continue
    e = o.evaluated_get(dg); m = e.to_mesh(); m.calc_loop_triangles(); M = np.array(o.matrix_world)
    if len(m.vertices) == 0: e.to_mesh_clear(); continue
    V = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", V); V = V.reshape(-1, 3); V = (np.c_[V, np.ones(len(V))] @ M.T)[:, :3]
    T = np.empty(len(m.loop_triangles) * 3, np.int64); m.loop_triangles.foreach_get("vertices", T); T = T.reshape(-1, 3)
    tris.append(V[T]); objs.append({"name": o.name, "triangles": int(len(T)), "boundsMin": V.min(0).round(3).tolist(), "boundsMax": V.max(0).round(3).tolist(),
                                    "collections": [c.name for c in o.users_collection], "materials": [s.material.name for s in o.material_slots if s.material]})
    e.to_mesh_clear()
A = np.concatenate(tris); np.savez_compressed(OUTZ, tris=A.astype(np.float32))
json.dump({"objects": objs, "triangles": int(len(A)), "boundsMin": A.reshape(-1, 3).min(0).round(3).tolist(), "boundsMax": A.reshape(-1, 3).max(0).round(3).tolist()},
          open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("K01_DUMP", len(objs), len(A), A.reshape(-1, 3).min(0).round(2).tolist(), A.reshape(-1, 3).max(0).round(2).tolist())
