# ART-K01-01 candidate-drive-material-p3 (Claude, MAIN577 drive material): second, independent reader. Blender's FBX importer loads the source batch_013.fbx and
# each standalone p3 FBX; per part it checks the object name, that the world matrix equals the same model's in the batch, the slot list / order, triangle count,
# the two UV layers (names, UV1 values identical to the batch), the vertex positions and the imported extents.
# Usage: run_bl.ps1 -Script p3_check_bl.py -ScriptArgs "<build-report.json>|<build dir>|<batch fbx>|<out json>"
import bpy, sys, os, json
A = sys.argv[sys.argv.index('--') + 1:]; REP = json.load(open(A[0], encoding='utf-8')); BD, BATCH, OUT = A[1], A[2], A[3]
def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=path); return {o.name: o for o in bpy.context.scene.objects if o.type == 'MESH'}
def info(o):
    me = o.data; slots = [s.material.name.split('.')[0] if s.material else None for s in o.material_slots]; tris = sum(len(p.vertices) - 2 for p in me.polygons)
    uvs = {u.name: [tuple(round(c, 7) for c in d.uv) for d in u.data] for u in me.uv_layers}
    return {'matrix': [round(x, 6) for r in o.matrix_world for x in r], 'slots': slots, 'triangles': tris, 'uvLayers': list(uvs), 'uv1': uvs.get('SourceProjection'), 'verts': [tuple(round(c, 6) for c in v.co) for v in me.vertices],
            'faceSlots': [p.material_index for p in me.polygons]}
B = load(BATCH); src = {pid: info(B[pid]) for pid in REP['parts']}; res, ok = {}, True
for pid, p in REP['parts'].items():
    objs = load(os.path.join(BD, *p['fbx'].split('/'))); assert list(objs) == [pid], list(objs); n = info(objs[pid]); s = src[pid]
    d = {'name': True, 'sameMatrixAsBatch': n['matrix'] == s['matrix'], 'slots': n['slots'], 'slotsAsSource': n['slots'] == s['slots'] == p['slots'], 'triangles': n['triangles'], 'trianglesOk': n['triangles'] == s['triangles'] == p['triangles'],
         'uvLayers': n['uvLayers'], 'uvLayersOk': n['uvLayers'] == s['uvLayers'] == ['UVMap', 'SourceProjection'], 'uv1Identical': n['uv1'] == s['uv1'], 'verticesIdentical': n['verts'] == s['verts'], 'faceSlotsIdentical': n['faceSlots'] == s['faceSlots']}
    d['pass'] = all(d[k] for k in ('sameMatrixAsBatch', 'slotsAsSource', 'trianglesOk', 'uvLayersOk', 'uv1Identical', 'verticesIdentical', 'faceSlotsIdentical')); ok &= d['pass']; res[pid] = d
json.dump({'reader': 'Blender %s import_scene.fbx (default options)' % bpy.app.version_string, 'allPass': ok, 'parts': res}, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1)
print('P3_CHECK', ok, {k: {kk: v[kk] for kk in ('pass', 'sameMatrixAsBatch', 'uv1Identical', 'verticesIdentical', 'faceSlotsIdentical')} for k, v in res.items()})
