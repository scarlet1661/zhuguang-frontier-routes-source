import bpy, json, sys, re
sys.dont_write_bytecode = True
from pathlib import Path
import numpy as np
from mathutils import Vector
out = Path(sys.argv[sys.argv.index('--') + 1])
lab = Path(sys.argv[sys.argv.index('--') + 2])
graph = bpy.context.evaluated_depsgraph_get()
rows = {}
for o in bpy.context.scene.objects:
    if o.type != 'MESH' or not len(o.data.polygons): continue
    ev = o.evaluated_get(graph); me = ev.to_mesh(); me.calc_loop_triangles()
    co = np.array([ev.matrix_world @ v.co for v in me.vertices])
    rows[o.name] = dict(lo=np.round(co.min(0), 1).tolist(), hi=np.round(co.max(0), 1).tolist(), tris=len(me.loop_triangles), mats=[m.name if m else None for m in o.data.materials][:6], hidden=bool(o.hide_render), cols=[c.name for c in o.users_collection])
    ev.to_mesh_clear()
json.dump(dict(objects=rows, materials=sorted(m.name for m in bpy.data.materials), collections=[c.name for c in bpy.data.collections]), open(out / 'scene.json', 'w', encoding='utf8'), ensure_ascii=False)
pat = re.compile(r'windscreen|Windshield|part_01838|0756|0757|part_02287|visor|shade|jamb|threshold|sill|scuff|wear|Deck|deck', re.I)
for n, r in sorted(rows.items()):
    if pat.search(n): print(n, r['lo'], r['hi'], r['tris'], r['mats'][:3], 'HID' if r['hidden'] else '')
print('MATERIALS', len(bpy.data.materials)); print('COLLECTIONS', [c.name for c in bpy.data.collections])
