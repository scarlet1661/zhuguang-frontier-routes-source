# ART-WORLD-13 candidate-rocks-p0 (Claude, MAIN568 main): second, independent reader. Blender's own FBX importer loads every candidate FBX and its locked
# WORLD-04 staging-p0 source; per piece it compares the object name, world matrix, material slot names / order, UV layer names / count, world bounds, triangle count,
# every vertex position and every loop normal (the authored normals must come back unchanged), and reads the new UV0 range and the UV-space winding.
# Nothing is written except the report. Usage: run_bl.ps1 -Script t3_check_bl.py -ScriptArgs "<build-report.json>|<candidate dir>|<out json>"
import bpy, sys, os, json
A = sys.argv[sys.argv.index('--') + 1:]; REP = json.load(open(A[0], encoding='utf-8')); CAND = A[1]; OUT = A[2]
def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=path); return [o for o in bpy.context.scene.objects if o.type == 'MESH']
def info(o):
    me = o.data; M = o.matrix_world; W = [M @ v.co for v in me.vertices]; uv = me.uv_layers[0].data
    wind = set()
    for p in me.polygons:
        a, b, c = (uv[i].uv for i in p.loop_indices[:3]); wind.add((b - a).cross(c - a) > 0)
    return {'name': o.name, 'matrix': [round(x, 6) for r in M for x in r], 'slots': [s.material.name if s.material else None for s in o.material_slots], 'uvLayers': [u.name for u in me.uv_layers],
            'tris': sum(len(p.vertices) - 2 for p in me.polygons), 'lo': [min(p[k] for p in W) for k in range(3)], 'hi': [max(p[k] for p in W) for k in range(3)], 'co': [tuple(v.co) for v in me.vertices],
            'ln': [tuple(l.normal) for l in me.loops], 'uvlo': [min(d.uv[k] for d in uv) for k in range(2)], 'uvhi': [max(d.uv[k] for d in uv) for k in range(2)], 'wind': sorted(wind)}
res, ok = {}, True
for name, p in REP['pieces'].items():
    o0 = load(p['source']['path']); assert len(o0) == 1; a = info(o0[0]); o1 = load(os.path.join(CAND, *p['fbx'].split('/'))); assert len(o1) == 1; b = info(o1[0])
    dco = max(max(abs(x - y) for x, y in zip(u, v)) for u, v in zip(a['co'], b['co'])) if len(a['co']) == len(b['co']) else 1e9
    dln = max(max(abs(x - y) for x, y in zip(u, v)) for u, v in zip(a['ln'], b['ln'])) if len(a['ln']) == len(b['ln']) else 1e9
    d = {'sameName': a['name'] == b['name'] == name, 'sameMatrix': a['matrix'] == b['matrix'], 'sameSlots': a['slots'] == b['slots'], 'sameUvLayers': a['uvLayers'] == b['uvLayers'],
         'boundsMaxDiff': max(max(abs(x - y) for x, y in zip(a['lo'], b['lo'])), max(abs(x - y) for x, y in zip(a['hi'], b['hi']))), 'vertexMaxDiff': dco, 'loopNormalMaxDiff': dln,
         'trisOriginal': a['tris'], 'trisCandidate': b['tris'], 'slots': b['slots'], 'uvLayers': b['uvLayers'], 'uv0Range': [b['uvlo'], b['uvhi']], 'uvWindingSigns': b['wind']}
    d['pass'] = (d['sameName'] and d['sameMatrix'] and d['sameSlots'] and d['sameUvLayers'] and d['boundsMaxDiff'] == 0 and dco == 0 and dln < 1e-6 and a['tris'] == b['tris'] == p['triangles']
                 and min(b['uvlo']) >= 0 and max(b['uvhi']) <= 1 and len(b['wind']) == 1)
    ok &= d['pass']; res[name] = d
json.dump({'reader': 'Blender %s import_scene.fbx (default options)' % bpy.app.version_string, 'allPass': ok, 'pieces': res}, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1)
print('T3_CHECK', ok, sum(r['pass'] for r in res.values()), '/', len(res))
