# ART-WORLD-13 candidate-decks-p0 (Claude, MAIN568 backup): second, independent reader. Blender's FBX importer loads each candidate deck and its locked WORLD-04
# staging-p0 source and compares object name, world matrix, slot names / order, UV layer names, world bounds, triangle count, every vertex, every loop normal,
# and checks that every loop UV is exactly the source UV x 400 / 2400 (same directions, same per-face winding). Nothing is written except the report.
# Usage: run_bl.ps1 -Script d3_check_bl.py -ScriptArgs "<build-report.json>|<candidate dir>|<out json>"
import bpy, sys, os, json
A = sys.argv[sys.argv.index('--') + 1:]; REP = json.load(open(A[0], encoding='utf-8')); CAND = A[1]; OUT = A[2]
def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=path); return [o for o in bpy.context.scene.objects if o.type == 'MESH']
def info(o):
    me = o.data; M = o.matrix_world; W = [M @ v.co for v in me.vertices]
    return {'name': o.name, 'matrix': [round(x, 6) for r in M for x in r], 'slots': [s.material.name if s.material else None for s in o.material_slots], 'uvLayers': [u.name for u in me.uv_layers],
            'tris': sum(len(p.vertices) - 2 for p in me.polygons), 'lo': [min(p[k] for p in W) for k in range(3)], 'hi': [max(p[k] for p in W) for k in range(3)], 'co': [tuple(v.co) for v in me.vertices],
            'ln': [tuple(l.normal) for l in me.loops], 'uv': [tuple(d.uv) for d in me.uv_layers[0].data]}
res, ok = {}, True
for name, p in REP['pieces'].items():
    a = info(load(p['source']['path'])[0]); b = info(load(os.path.join(CAND, *p['fbx'].split('/')))[0]); s = p['uvScale']
    dco = max(max(abs(x - y) for x, y in zip(u, v)) for u, v in zip(a['co'], b['co'])); dln = max(max(abs(x - y) for x, y in zip(u, v)) for u, v in zip(a['ln'], b['ln']))
    duv = max(max(abs(x * s - y) for x, y in zip(u, v)) for u, v in zip(a['uv'], b['uv']))
    d = {'sameName': a['name'] == b['name'] == name, 'sameMatrix': a['matrix'] == b['matrix'], 'sameSlots': a['slots'] == b['slots'], 'sameUvLayers': a['uvLayers'] == b['uvLayers'],
         'boundsMaxDiff': max(max(abs(x - y) for x, y in zip(a['lo'], b['lo'])), max(abs(x - y) for x, y in zip(a['hi'], b['hi']))), 'vertexMaxDiff': dco, 'loopNormalMaxDiff': dln, 'uvVsSourceTimesScaleMaxDiff': duv,
         'trisOriginal': a['tris'], 'trisCandidate': b['tris'], 'slots': b['slots'], 'uvLayers': b['uvLayers'], 'uvRange': [[min(u[k] for u in b['uv']) for k in range(2)], [max(u[k] for u in b['uv']) for k in range(2)]]}
    d['pass'] = d['sameName'] and d['sameMatrix'] and d['sameSlots'] and d['sameUvLayers'] and d['boundsMaxDiff'] == 0 and dco == 0 and dln < 1e-6 and duv < 1e-5 and a['tris'] == b['tris'] == p['triangles']
    ok &= d['pass']; res[name] = d
json.dump({'reader': 'Blender %s import_scene.fbx (default options)' % bpy.app.version_string, 'allPass': ok, 'pieces': res}, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1)
print('D3_CHECK', ok, sum(r['pass'] for r in res.values()), '/', len(res))
