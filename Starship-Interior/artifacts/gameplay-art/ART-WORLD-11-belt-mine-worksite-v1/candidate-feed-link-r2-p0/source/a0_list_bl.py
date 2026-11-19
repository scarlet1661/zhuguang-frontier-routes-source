# MAIN659 survey: list every object of the engineering MineMouth.blend (read only) with site-metre bounds (site = Blender x, -y, z) and triangle counts.
import bpy, sys, json
import numpy as np
OUT = sys.argv[sys.argv.index('--') + 1:][0]; dg = bpy.context.evaluated_depsgraph_get(); rows = []
for o in bpy.data.objects:
    r = {'name': o.name, 'type': o.type, 'hidden': bool(o.hide_render), 'parent': o.parent.name if o.parent else None, 'collection': [c.name for c in o.users_collection]}
    if o.type == 'MESH':
        ev = o.evaluated_get(dg); me = ev.to_mesh(); M = np.array(o.matrix_world); V = np.array([v.co[:] for v in me.vertices]);
        if len(V):
            W = (np.c_[V, np.ones(len(V))] @ M.T)[:, :3]; W[:, 1] *= -1; r['siteMin'] = W.min(0).round(2).tolist(); r['siteMax'] = W.max(0).round(2).tolist()
        r['tris'] = sum(len(p.vertices) - 2 for p in me.polygons); r['mats'] = [m.name for m in o.data.materials if m]; ev.to_mesh_clear()
    if o.type in ('LIGHT', 'CAMERA'): L = o.matrix_world.translation; r['loc'] = [round(L.x, 2), round(-L.y, 2), round(L.z, 2)]
    rows.append(r)
json.dump(rows, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print('LISTED', len(rows))
