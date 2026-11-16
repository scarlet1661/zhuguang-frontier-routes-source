# ART-WORLD-13 candidate-rockmain-p1 (Claude, MAIN583): second, independent reader. Blender's FBX importer loads the source SM_W04_Mine_RockMain (dbf9ee72) and the m9 FBX:
# object name, world matrix, slot list, triangle count, UV layer names, vertex positions, per-face vertices / slots and every corner normal must be identical;
# every loop's UV0 must lie in [0, 1] (the metric atlas) and no UV triangle may be collapsed.
# Usage: run_bl.ps1 -Script m9_check_bl.py -ScriptArgs "<source fbx>|<candidate fbx>|<out json>|<triangles>|<vertices>"
import bpy, sys, json
A = sys.argv[sys.argv.index('--') + 1:]; SRCF, NEWF, OUT, NT, NV = A[0], A[1], A[2], int(A[3]), int(A[4])
def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=path); o = [x for x in bpy.context.scene.objects if x.type == 'MESH']; assert len(o) == 1; return o[0]
def info(o):
    me = o.data; uv = me.uv_layers[0]
    return {'name': o.name, 'matrix': [round(x, 6) for r in o.matrix_world for x in r], 'slots': [s.material.name.split('.')[0] if s.material else None for s in o.material_slots], 'tris': sum(len(p.vertices) - 2 for p in me.polygons),
            'uvNames': [u.name for u in me.uv_layers], 'verts': [tuple(round(c, 5) for c in v.co) for v in me.vertices], 'faces': [tuple(p.vertices) for p in me.polygons], 'faceSlots': [p.material_index for p in me.polygons],
            'cornerNormals': [tuple(round(c, 5) for c in n.vector) for n in me.corner_normals], 'loopUV': [tuple(round(c, 7) for c in d.uv) for d in uv.data], 'loops': [(p.loop_start, p.loop_total) for p in me.polygons]}
s = info(load(SRCF)); n = info(load(NEWF))
def area(L, st): a, b, c = L[st], L[st + 1], L[st + 2]; return abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) / 2
d = {'sameName': n['name'] == s['name'], 'sameMatrix': n['matrix'] == s['matrix'], 'slots': n['slots'], 'slotsOk': n['slots'] == s['slots'], 'trianglesOk': n['tris'] == s['tris'] == NT, 'uvLayersOk': n['uvNames'] == s['uvNames'] and len(n['uvNames']) == 1,
     'verticesIdentical': n['verts'] == s['verts'] and len({v for v in n['verts']}) <= NV, 'importedVertices': len(n['verts']), 'facesIdentical': n['faces'] == s['faces'], 'faceSlotsIdentical': n['faceSlots'] == s['faceSlots'],
     'cornerNormalsIdentical': n['cornerNormals'] == s['cornerNormals'], 'uv0InUnitSquare': all(0.0 <= c <= 1.0 for uvp in n['loopUV'] for c in uvp), 'noCollapsedUvTriangle': min(area(n['loopUV'], st) for st, _ in n['loops']) > 1e-9,
     'uv0Changed': n['loopUV'] != s['loopUV'], 'loops': len(n['loopUV'])}
d['pass'] = all(v for k, v in d.items() if isinstance(v, bool))
json.dump({'reader': 'Blender %s import_scene.fbx (default options)' % bpy.app.version_string, 'allPass': d['pass'], 'checks': d}, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1)
print('M9_CHECK', d)
