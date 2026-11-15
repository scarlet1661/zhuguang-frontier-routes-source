# ART-WORLD-08 candidate-wall-p0 (Claude, MAIN556): second, independent reader. Blender's own FBX importer loads every candidate FBX and the
# part's original record inside its installed batch FBX; per part it compares object (node) name, parent-free world matrix (pivot / Lcl transform),
# material slot names and order, UV layer names and order, world bounds, and counts triangles. No geometry or file is written except the report.
# Usage: run_bl.ps1 -Script h8_check_bl.py -ScriptArgs "<build-report.json>|<candidate dir>|<out json>"
import bpy, sys, os, json
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; REP = json.load(open(A[0], encoding='utf-8')); CAND = A[1]; OUT = A[2]
def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=path); return {o.name: o for o in bpy.context.scene.objects if o.type == 'MESH'}
def info(o):
    me = o.data; M = o.matrix_world; W = [M @ v.co for v in me.vertices]; lo = [min(p[k] for p in W) for k in range(3)]; hi = [max(p[k] for p in W) for k in range(3)]
    return {'matrix': [round(x, 6) for r in M for x in r], 'slots': [s.material.name if s.material else None for s in o.material_slots], 'uvLayers': [u.name for u in me.uv_layers],
            'tris': sum(len(p.vertices) - 2 for p in me.polygons), 'lo': [round(x, 5) for x in lo], 'hi': [round(x, 5) for x in hi]}
orig = {}
for src in sorted({p['sourceFbx']['path'] for p in REP['parts'].values()}):
    objs = load(src)
    for pid, p in REP['parts'].items():
        if p['sourceFbx']['path'] == src: orig[pid] = info(objs[pid])
res, ok = {}, True
for pid, p in REP['parts'].items():
    objs = load(os.path.join(CAND, *p['fbx'].split('/'))); assert list(objs) == [pid], list(objs); c = info(objs[pid]); o = orig[pid]
    d = {'sameNodeName': True, 'sameMatrix': c['matrix'] == o['matrix'], 'sameSlots': c['slots'] == o['slots'], 'sameUvLayers': c['uvLayers'] == o['uvLayers'],
         'boundsMaxDiffBlenderUnits': round(max(max(abs(a - b) for a, b in zip(c['lo'], o['lo'])), max(abs(a - b) for a, b in zip(c['hi'], o['hi']))), 6),
         'trisOriginal': o['tris'], 'trisCandidate': c['tris'], 'slots': c['slots'], 'uvLayers': c['uvLayers']}
    d['pass'] = d['sameMatrix'] and d['sameSlots'] and d['sameUvLayers'] and d['boundsMaxDiffBlenderUnits'] < 1e-4 and d['trisCandidate'] == p['trianglesAfter']; ok &= d['pass']; res[pid] = d
json.dump({'reader': 'Blender %s import_scene.fbx (default options)' % bpy.app.version_string, 'allPass': ok, 'parts': res}, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1)
print('H8_CHECK', ok, sum(r['pass'] for r in res.values()), '/', len(res))
