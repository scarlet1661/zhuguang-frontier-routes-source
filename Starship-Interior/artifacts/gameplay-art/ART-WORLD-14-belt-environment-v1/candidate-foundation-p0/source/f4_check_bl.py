# ART-WORLD-14 candidate-foundation-p0 (Claude, MAIN574 main): second, independent reader (adapted from the frozen MAIN572 c2_check_bl.py). Blender's FBX importer
# loads the frozen template (WORLD-04 LoaderGantry) and SM_W14_MotherRock; it checks the object name, that the world matrix equals the template's (same node
# transform / raw convention), the two slots MI_W13_RockMass / MI_W11_CutFace with their triangle counts, the single UV layer UV0, the triangle count,
# no open or non-manifold edge, and that the imported vertex extents equal the build report's bounds mapped through the template convention (raw = (UE.y, UE.x, UE.z)).
# Usage: run_bl.ps1 -Script f4_check_bl.py -ScriptArgs "<build-report.json>|<build dir>|<out json>"
import bpy, bmesh, sys, os, json
A = sys.argv[sys.argv.index('--') + 1:]; REP = json.load(open(A[0], encoding='utf-8')); BD = A[1]; OUT = A[2]
GAME = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', '..'))
def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=path); return [o for o in bpy.context.scene.objects if o.type == 'MESH']
t = load(os.path.join(GAME, *REP['template']['path'].split('/')))[0]; TM = [round(x, 6) for r in t.matrix_world for x in r]
m = REP['mesh']; o = load(os.path.join(BD, *m['fbx'].split('/'))); assert len(o) == 1; o = o[0]; me = o.data; bm = bmesh.new(); bm.from_mesh(me)
openE = sum(1 for e in bm.edges if len(e.link_faces) < 2); nonman = sum(1 for e in bm.edges if not e.is_manifold); bm.free()
co = [v.co for v in me.vertices]; lo = [min(c[k] for c in co) for k in range(3)]; hi = [max(c[k] for c in co) for k in range(3)]
b = m['boundsCm']; ext = [round(hi[k] - lo[k], 3) for k in range(3)]; want = [round(b[1][k] - b[0][k], 3) for k in (1, 0, 2)]
slots = [s.material.name if s.material else None for s in o.material_slots]; per = {s: 0 for s in slots}
for p in me.polygons: per[slots[p.material_index]] += len(p.vertices) - 2
d = {'name': o.name, 'sameMatrixAsTemplate': [round(x, 6) for r in o.matrix_world for x in r] == TM, 'slots': slots, 'slotTriangles': per, 'uvLayers': [u.name for u in me.uv_layers],
     'tris': sum(len(p.vertices) - 2 for p in me.polygons), 'openEdges': openE, 'nonManifoldEdges': nonman, 'meshExtentRaw': ext, 'expectedExtentRaw': want,
     'uvRange': [[min(l.uv[k] for l in me.uv_layers[0].data) for k in range(2)], [max(l.uv[k] for l in me.uv_layers[0].data) for k in range(2)]]}
d['pass'] = (d['name'] == m['name'] and d['sameMatrixAsTemplate'] and slots == m['slots'] and per == m['slotTriangles'] and d['uvLayers'] == ['UV0'] and d['tris'] == m['triangles']
             and openE == 0 and nonman == 0 and all(abs(x - y) < 0.06 for x, y in zip(ext, want)))      # build-report bounds are rounded to 0.1 cm (two ends: <= 0.05)
json.dump({'reader': 'Blender %s import_scene.fbx (default options)' % bpy.app.version_string, 'allPass': d['pass'], 'mesh': d}, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1)
print('F4_CHECK', d['pass'], json.dumps(d))
