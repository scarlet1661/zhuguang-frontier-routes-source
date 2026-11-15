# ART-WORLD-11 candidate-main-p0 (Claude, MAIN563): second, independent reader. Blender's own FBX importer loads every candidate FBX and its locked source (WORLD-04 staging-p0 / the installed window shell)
# source; per piece it compares object (node) name, world matrix (pivot / Lcl transform), material slot names and order, UV layer names and count, world bounds,
# and counts triangles. Nothing is written except the report. Usage: run_bl.ps1 -Script m1_check_bl.py -ScriptArgs "<build-report.json>|<candidate dir>|<out json>"
import bpy, sys, os, json
A = sys.argv[sys.argv.index('--') + 1:]; REP = json.load(open(A[0], encoding='utf-8')); CAND = A[1]; OUT = A[2]
def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=path); return [o for o in bpy.context.scene.objects if o.type == 'MESH']
def info(o):
    me = o.data; M = o.matrix_world; W = [M @ v.co for v in me.vertices]
    return {'name': o.name, 'matrix': [round(x, 6) for r in M for x in r], 'slots': [s.material.name if s.material else None for s in o.material_slots], 'uvLayers': [u.name for u in me.uv_layers],
            'tris': sum(len(p.vertices) - 2 for p in me.polygons), 'lo': [round(min(p[k] for p in W), 5) for k in range(3)], 'hi': [round(max(p[k] for p in W), 5) for k in range(3)]}
res, ok = {}, True
for name, p in REP['pieces'].items():
    o0 = load(p['source']['path']); assert len(o0) == 1; a = info(o0[0]); o1 = load(os.path.join(CAND, *p['fbx'].split('/'))); assert len(o1) == 1; b = info(o1[0])
    d = {'sameName': a['name'] == b['name'] == name, 'sameMatrix': a['matrix'] == b['matrix'], 'sameSlots': a['slots'] == b['slots'], 'sameUvLayers': a['uvLayers'] == b['uvLayers'],
         'boundsMaxDiff': round(max(max(abs(x - y) for x, y in zip(a['lo'], b['lo'])), max(abs(x - y) for x, y in zip(a['hi'], b['hi']))), 6), 'trisOriginal': a['tris'], 'trisCandidate': b['tris'], 'slots': b['slots'], 'uvLayers': b['uvLayers']}
    d['pass'] = d['sameName'] and d['sameMatrix'] and d['sameSlots'] and d['sameUvLayers'] and d['boundsMaxDiff'] < 1e-4 and b['tris'] == p['trianglesAfter']; ok &= d['pass']; res[name] = d
json.dump({'reader': 'Blender %s import_scene.fbx (default options)' % bpy.app.version_string, 'allPass': ok, 'pieces': res}, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1)
print('M1_CHECK', ok, sum(r['pass'] for r in res.values()), '/', len(res))
