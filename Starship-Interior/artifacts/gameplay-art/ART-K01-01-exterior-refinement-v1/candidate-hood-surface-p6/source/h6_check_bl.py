# ART-K01-01 candidate-hood-surface-p6 (Claude, MAIN588 hood surface): second, independent reader. Blender's FBX importer loads the part twice - from the batch file
# (source) and from the h6 single-part FBX: object name, world matrix, slot list (two unchanged + mat_k01hood588), triangle count, UV layer names, vertex positions,
# per-face vertices, corner normals, UV1 values, the slot of every unselected face, the 115 selected faces on slot 2, and UV0 of every corner of the unselected faces.
# Usage: run_bl.ps1 -Script h6_check_bl.py -ScriptArgs "<build-report.json>|<build dir>|<batch fbx>|<out json>"
import bpy, sys, os, json
A = sys.argv[sys.argv.index('--') + 1:]; REP = json.load(open(A[0], encoding='utf-8')); BD, SRCF, OUT = A[1], A[2], A[3]; PID = os.path.splitext(os.path.basename(REP['fbx']['file']))[0]
def load(path, want=None):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=path); o = [x for x in bpy.context.scene.objects if x.type == 'MESH' and (want is None or x.name.split('.')[0] == want)]; assert len(o) == 1, [x.name for x in bpy.context.scene.objects][:5]; return o[0]
def info(o):
    me = o.data; uv = {u.name: [tuple(round(c, 7) for c in d.uv) for d in u.data] for u in me.uv_layers}
    return {'name': o.name.split('.')[0], 'matrix': [round(x, 6) for r in o.matrix_world for x in r], 'slots': [s.material.name.split('.')[0] if s.material else None for s in o.material_slots], 'tris': sum(len(p.vertices) - 2 for p in me.polygons),
            'uvNames': list(uv), 'uv0': uv.get('UVMap'), 'uv1': uv.get('SourceProjection'), 'verts': [tuple(round(c, 6) for c in v.co) for v in me.vertices], 'faces': [tuple(p.vertices) for p in me.polygons], 'faceSlots': [p.material_index for p in me.polygons],
            'cornerNormals': [tuple(round(c, 5) for c in n.vector) for n in me.corner_normals], 'loops': [(p.loop_start, p.loop_total) for p in me.polygons]}
SRCNAME = REP.get('modelName', PID); s = info(load(SRCF, SRCNAME)); n = info(load(os.path.join(BD, *REP['fbx']['file'].split('/')))); FSET = set(REP['faceSet']['polygons'])
uns = [i for i in range(len(n['faceSlots'])) if i not in FSET]; ul = [l for i in uns for l in range(n['loops'][i][0], n['loops'][i][0] + n['loops'][i][1])]; sl = [l for i in sorted(FSET) for l in range(n['loops'][i][0], n['loops'][i][0] + n['loops'][i][1])]
def area(L, st): a, b, c = L[st], L[st + 1], L[st + 2]; return abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) / 2
d = {'sameName': n['name'] == s['name'], 'sameMatrix': n['matrix'] == s['matrix'], 'slots': n['slots'], 'slotsOk': n['slots'] == s['slots'] + [REP['fbx']['newSlot']['name']], 'trianglesOk': n['tris'] == s['tris'] == REP['fbx']['triangles'], 'uvLayersOk': n['uvNames'] == s['uvNames'] == ['UVMap', 'SourceProjection'],
     'verticesIdentical': n['verts'] == s['verts'], 'facesIdentical': n['faces'] == s['faces'], 'cornerNormalsIdentical': n['cornerNormals'] == s['cornerNormals'], 'uv1Identical': n['uv1'] == s['uv1'],
     'unselectedFaceSlotsIdentical': [n['faceSlots'][i] for i in uns] == [s['faceSlots'][i] for i in uns], 'unselectedFaces': len(uns), 'selectedOnNewSlot': all(n['faceSlots'][i] == REP['fbx']['newSlot']['index'] for i in FSET), 'selectedFaces': len(FSET),
     'unselectedUv0Identical': [n['uv0'][l] for l in ul] == [s['uv0'][l] for l in ul], 'selectedUv0InUnitSquare': all(0.0 <= c <= 1.0 for l in sl for c in n['uv0'][l]), 'noCollapsedSelectedUvTriangle': min(area(n['uv0'], n['loops'][i][0]) for i in FSET) > 1e-9}
d['pass'] = all(v for k, v in d.items() if isinstance(v, bool))
json.dump({'reader': 'Blender %s import_scene.fbx (default options)' % bpy.app.version_string, 'allPass': d['pass'], 'checks': d}, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1)
print('H6_CHECK', d)
