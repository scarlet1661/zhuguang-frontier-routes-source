# ART-WORLD-11 candidate-connections-p1 (Claude, MAIN577 backup): second, independent reader. Blender's FBX importer loads each installed Finish563 source FBX and its
# j5 version; per piece it checks the object name, that the world matrix equals the source's, the slot list (MI_W04_GreyStructure / MI_W04_GreyDark) and per-slot
# triangle counts (source + added), the single UV layer UV0, and that the imported extents equal the source's (every member lies inside the original envelope).
# Usage: run_bl.ps1 -Script j5_check_bl.py -ScriptArgs "<build-report.json>|<build dir>|<out json>"
import bpy, sys, os, json
A = sys.argv[sys.argv.index('--') + 1:]; REP = json.load(open(A[0], encoding='utf-8')); BD = A[1]; OUT = A[2]
GAME = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', '..'))
def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=path); o = [x for x in bpy.context.scene.objects if x.type == 'MESH']; assert len(o) == 1; return o[0]
def info(o):
    me = o.data; slots = [s.material.name if s.material else None for s in o.material_slots]; per = {s: 0 for s in slots}
    for p in me.polygons: per[slots[p.material_index]] += len(p.vertices) - 2
    co = [v.co for v in me.vertices]; ext = [round(max(c[k] for c in co) - min(c[k] for c in co), 3) for k in range(3)]
    return {'name': o.name, 'matrix': [round(x, 6) for r in o.matrix_world for x in r], 'slots': slots, 'slotTriangles': per, 'uvLayers': [u.name for u in me.uv_layers], 'extentRaw': ext}
res, ok = {}, True
for row, p in REP['pieces'].items():
    s = info(load(os.path.join(GAME, *p['source']['path'].split('/')))); n = info(load(os.path.join(BD, *p['fbx'].split('/'))))
    d = {'source': s, 'candidate': n, 'sameName': s['name'] == n['name'], 'sameMatrix': s['matrix'] == n['matrix'], 'sameSlots': s['slots'] == n['slots'], 'uv0Only': n['uvLayers'] == ['UV0'],
         'trianglesAdded': sum(n['slotTriangles'].values()) - sum(s['slotTriangles'].values()), 'sameExtent': all(abs(a - b) < 0.01 for a, b in zip(s['extentRaw'], n['extentRaw']))}
    d['pass'] = d['sameName'] and d['sameMatrix'] and d['sameSlots'] and d['uv0Only'] and d['sameExtent'] and d['trianglesAdded'] == p['added']; ok &= d['pass']; res[row] = d
json.dump({'reader': 'Blender %s import_scene.fbx (default options)' % bpy.app.version_string, 'allPass': ok, 'pieces': res}, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1)
print('J5_CHECK', ok, {k: (v['pass'], v['trianglesAdded'], v['candidate']['slotTriangles']) for k, v in res.items()})
