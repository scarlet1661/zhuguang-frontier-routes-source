# ART-WORLD-14 candidate-connectors-p1 (Claude, MAIN572 main): second, independent reader. Blender's FBX importer loads the frozen template (WORLD-04 CutFace)
# and every candidate; per mesh it checks the object name, that the world matrix equals the template's (same node transform / raw convention), the single
# slot MI_W04_GreyDark, the single UV layer UV0, the triangle count, no boundary (open) edge, and that the imported vertex extents equal the build report's
# piece-local bounds mapped through the template convention (raw = (UE.y, UE.x, UE.z)). Usage: run_bl.ps1 -Script c2_check_bl.py -ScriptArgs "<build-report.json>|<build dir>|<out json>"
import bpy, bmesh, sys, os, json
A = sys.argv[sys.argv.index('--') + 1:]; REP = json.load(open(A[0], encoding='utf-8')); BD = A[1]; OUT = A[2]
GAME = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', '..'))
def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=path); return [o for o in bpy.context.scene.objects if o.type == 'MESH']
t = load(os.path.join(GAME, *REP['template']['path'].split('/')))[0]; TM = [round(x, 6) for r in t.matrix_world for x in r]
res, ok = {}, True
for name, m in REP['meshes'].items():
    o = load(os.path.join(BD, *m['fbx'].split('/'))); assert len(o) == 1; o = o[0]; me = o.data; bm = bmesh.new(); bm.from_mesh(me)
    openE = sum(1 for e in bm.edges if len(e.link_faces) < 2); nonman = sum(1 for e in bm.edges if not e.is_manifold); bm.free()
    co = [v.co for v in me.vertices]; lo = [min(c[k] for c in co) for k in range(3)]; hi = [max(c[k] for c in co) for k in range(3)]
    b = m['boundsLocalCm']; rawlo = [b[0][1], b[0][0], b[0][2]]; rawhi = [b[1][1], b[1][0], b[1][2]]
    ext = [round(hi[k] - lo[k], 3) for k in range(3)]; want = [round(rawhi[k] - rawlo[k], 3) for k in range(3)]
    d = {'name': o.name, 'sameMatrixAsTemplate': [round(x, 6) for r in o.matrix_world for x in r] == TM, 'slots': [s.material.name if s.material else None for s in o.material_slots], 'uvLayers': [u.name for u in me.uv_layers],
         'tris': sum(len(p.vertices) - 2 for p in me.polygons), 'openEdges': openE, 'nonManifoldEdges': nonman, 'meshExtentRaw': ext, 'expectedExtentRaw': want,
         'uvRange': [[min(l.uv[k] for l in me.uv_layers[0].data) for k in range(2)], [max(l.uv[k] for l in me.uv_layers[0].data) for k in range(2)]]}
    d['pass'] = d['name'] == name and d['sameMatrixAsTemplate'] and d['slots'] == ['MI_W04_GreyDark'] and d['uvLayers'] == ['UV0'] and d['tris'] == m['triangles'] and openE == 0 and all(abs(a - b) < 0.01 for a, b in zip(ext, want))
    ok &= d['pass']; res[name] = d
json.dump({'reader': 'Blender %s import_scene.fbx (default options)' % bpy.app.version_string, 'allPass': ok, 'meshes': res}, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1)
print('C2_CHECK', ok, sum(r['pass'] for r in res.values()), '/', len(res))
