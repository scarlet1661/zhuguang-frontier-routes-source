# ART-K01-01 candidate-stern-surface-p4 (Claude, MAIN577 stern surface): second, independent reader. Blender's FBX importer loads the source (engineering-corrected
# r7 part_02484) and the p4 FBX: object name, world matrix, slot list (five unchanged + mat_k01stern), triangle count, UV layer names, vertex positions, UV1 values,
# per-face slot of every unselected face, the 160 selected faces on slot 5, and UV0 of every corner of the unselected faces.
# Usage: run_bl.ps1 -Script p4_check_bl.py -ScriptArgs "<build-report.json>|<build dir>|<source fbx>|<out json>"
import bpy, sys, os, json
A = sys.argv[sys.argv.index('--') + 1:]; REP = json.load(open(A[0], encoding='utf-8')); BD, SRCF, OUT = A[1], A[2], A[3]
def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=path); o = [x for x in bpy.context.scene.objects if x.type == 'MESH']; assert len(o) == 1; return o[0]
def info(o):
    me = o.data; uv = {u.name: [tuple(round(c, 7) for c in d.uv) for d in u.data] for u in me.uv_layers}
    return {'name': o.name, 'matrix': [round(x, 6) for r in o.matrix_world for x in r], 'slots': [s.material.name.split('.')[0] if s.material else None for s in o.material_slots], 'tris': sum(len(p.vertices) - 2 for p in me.polygons),
            'uvNames': list(uv), 'uv0': uv.get('UVMap'), 'uv1': uv.get('SourceProjection'), 'verts': [tuple(round(c, 6) for c in v.co) for v in me.vertices], 'faceSlots': [p.material_index for p in me.polygons], 'loops': [(p.loop_start, p.loop_total) for p in me.polygons]}
s = info(load(SRCF)); n = info(load(os.path.join(BD, *REP['fbx']['file'].split('/')))); FSET = set(REP['faceSet']['polygons'])
uns = [i for i in range(len(n['faceSlots'])) if i not in FSET]
def loops_of(x, fs): return [l for f in fs for l in range(x['loops'][f][0], x['loops'][f][0] + x['loops'][f][1])]
d = {'sameName': n['name'] == s['name'], 'sameMatrix': n['matrix'] == s['matrix'], 'slots': n['slots'], 'slotsOk': n['slots'] == s['slots'] + ['mat_k01stern'], 'trianglesOk': n['tris'] == s['tris'] == REP['fbx']['triangles'],
     'uvLayersOk': n['uvNames'] == s['uvNames'], 'verticesIdentical': n['verts'] == s['verts'], 'uv1Identical': n['uv1'] == s['uv1'],
     'unselectedFaceSlotsIdentical': all(n['faceSlots'][i] == s['faceSlots'][i] for i in uns), 'selectedOnSlot5': all(n['faceSlots'][i] == 5 for i in FSET),
     'unselectedUv0Identical': [n['uv0'][l] for l in loops_of(n, uns)] == [s['uv0'][l] for l in loops_of(s, uns)]}
d['pass'] = all(v for k, v in d.items() if isinstance(v, bool))
json.dump({'reader': 'Blender %s import_scene.fbx (default options)' % bpy.app.version_string, 'allPass': d['pass'], 'checks': d}, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1)
print('P4_CHECK', d)
