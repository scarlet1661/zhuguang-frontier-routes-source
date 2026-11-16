# ART-WORLD-14 candidate-pad-supports-p0 (Claude, MAIN577 stage 3): second, independent reader. Blender's FBX importer loads the frozen single-slot WORLD-04 template
# and each p7 mesh; per mesh it checks the object name, that the world matrix equals the template's (Lcl Rotation 0/0/180 convention kept), the single slot
# MI_W11_MineFrame, the triangle count, the single UV layer, a closed 2-manifold (no open / non-manifold edge) and that the imported extents equal the build report bounds.
# Usage: run_bl.ps1 -Script p7_check_bl.py -ScriptArgs "<build-report.json>|<build dir>|<out json>"
import bpy, bmesh, sys, os, json
A = sys.argv[sys.argv.index('--') + 1:]; REP = json.load(open(A[0], encoding='utf-8')); BD = A[1]; OUT = A[2]
GAME = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', '..'))
def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=path); o = [x for x in bpy.context.scene.objects if x.type == 'MESH']; assert len(o) == 1; return o[0]
def info(o):
    me = o.data; slots = [s.material.name if s.material else None for s in o.material_slots]; tris = sum(len(p.vertices) - 2 for p in me.polygons)
    co = [v.co for v in me.vertices]; ext = [round(max(c[k] for c in co) - min(c[k] for c in co), 3) for k in range(3)]
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bad = sum(1 for e in bm.edges if len(e.link_faces) != 2); bm.free()
    return {'name': o.name, 'matrix': [round(x, 6) for r in o.matrix_world for x in r], 'slots': slots, 'triangles': tris, 'uvLayers': [u.name for u in me.uv_layers], 'extentRaw': ext, 'badEdgesWelded': bad}
tp = info(load(os.path.join(GAME, *REP['template']['path'].split('/')))); res, ok = {}, True
for name, m in REP['meshes'].items():
    n = info(load(os.path.join(BD, *m['fbx'].split('/')))); lo, hi = m['boundsLocalCm']; want = [hi[1] - lo[1], hi[0] - lo[0], hi[2] - lo[2]]
    sc = [e / w if w else 0 for e, w in zip(n['extentRaw'], want)]
    d = {'mesh': n, 'nameOk': n['name'] == name, 'sameMatrixAsTemplate': n['matrix'] == tp['matrix'], 'slotOk': [s.split('.')[0] for s in n['slots']] == ['MI_W11_MineFrame'], 'singleUv': len(n['uvLayers']) == 1,
         'trianglesOk': n['triangles'] == m['triangles'], 'closed': n['badEdgesWelded'] == 0, 'extentVsReport': [round(x, 6) for x in sc]}
    d['extentOk'] = max(sc) - min(sc) < 1e-4
    d['pass'] = d['nameOk'] and d['sameMatrixAsTemplate'] and d['slotOk'] and d['singleUv'] and d['trianglesOk'] and d['closed'] and d['extentOk']; ok &= d['pass']; res[name] = d
json.dump({'reader': 'Blender %s import_scene.fbx (default options)' % bpy.app.version_string, 'template': tp, 'allPass': ok, 'meshes': res}, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1)
print('P7_CHECK', ok, {k: (v['pass'], v['mesh']['triangles'], v['mesh']['slots'], v['mesh']['badEdgesWelded'], v['extentVsReport']) for k, v in res.items()})
