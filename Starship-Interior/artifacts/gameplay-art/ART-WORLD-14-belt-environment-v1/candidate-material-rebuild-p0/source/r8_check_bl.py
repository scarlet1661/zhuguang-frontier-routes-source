# ART-WORLD-14 candidate-material-rebuild-p0 (Claude, MAIN578): second, independent reader. Blender's FBX importer loads the source SM_W14_MotherRock (4ddf9133) and the r8
# FBX: object name, world matrix, slot list, triangle count, UV layer names, vertex positions, per-face slots and the UV0 of every cut-face (slot 1) loop must be identical;
# every natural (slot 0) loop's UV0 must lie in [0, 1] (the metric atlas).
# Usage: run_bl.ps1 -Script r8_check_bl.py -ScriptArgs "<build-report.json>|<build dir>|<source fbx>|<out json>"
import bpy, sys, os, json
A = sys.argv[sys.argv.index('--') + 1:]; REP = json.load(open(A[0], encoding='utf-8')); BD, SRCF, OUT = A[1], A[2], A[3]
def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=path); o = [x for x in bpy.context.scene.objects if x.type == 'MESH']; assert len(o) == 1; return o[0]
def info(o):
    me = o.data; uv = me.uv_layers[0]
    return {'name': o.name, 'matrix': [round(x, 6) for r in o.matrix_world for x in r], 'slots': [s.material.name.split('.')[0] if s.material else None for s in o.material_slots], 'tris': sum(len(p.vertices) - 2 for p in me.polygons),
            'uvNames': [u.name for u in me.uv_layers], 'verts': [tuple(round(c, 5) for c in v.co) for v in me.vertices], 'faceSlots': [p.material_index for p in me.polygons],
            'loopUV': [tuple(round(c, 7) for c in d.uv) for d in uv.data], 'loops': [(p.loop_start, p.loop_total, p.material_index) for p in me.polygons]}
s = info(load(SRCF)); n = info(load(os.path.join(BD, *REP['fbx']['file'].split('/'))))
cutL = [l for st, tot, m in s['loops'] if m == 1 for l in range(st, st + tot)]; natL = [l for st, tot, m in n['loops'] if m == 0 for l in range(st, st + tot)]
d = {'sameName': n['name'] == s['name'], 'sameMatrix': n['matrix'] == s['matrix'], 'slots': n['slots'], 'slotsOk': n['slots'] == s['slots'], 'trianglesOk': n['tris'] == s['tris'] == REP['fbx']['triangles'], 'uvLayersOk': n['uvNames'] == s['uvNames'],
     'verticesIdentical': n['verts'] == s['verts'], 'faceSlotsIdentical': n['faceSlots'] == s['faceSlots'], 'cutLoopUV0Identical': [n['loopUV'][l] for l in cutL] == [s['loopUV'][l] for l in cutL],
     'naturalUV0InUnitSquare': all(0.0 <= c <= 1.0 for l in natL for c in n['loopUV'][l]), 'cutLoops': len(cutL), 'naturalLoops': len(natL)}
d['pass'] = all(v for k, v in d.items() if isinstance(v, bool))
json.dump({'reader': 'Blender %s import_scene.fbx (default options)' % bpy.app.version_string, 'allPass': d['pass'], 'checks': d}, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1)
print('R8_CHECK', d)
