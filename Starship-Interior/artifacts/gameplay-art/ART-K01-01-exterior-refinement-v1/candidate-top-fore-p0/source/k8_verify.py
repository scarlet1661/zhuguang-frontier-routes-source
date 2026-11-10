# ART-K01-01 top fore T1 (Claude, MAIN419): second reader. Blender's own FBX importer (not k1_fbx, not k6_fbxio) loads the base and the candidate;
# the two imported meshes are compared loop by loop. One question from outside the build tools: does an ordinary importer see the same mesh and
# the same five slots, the 700 contract triangles moved to the fourth slot with new UV0, and nothing else different? Import only, no render, CPU.
# Usage: blender -b --factory-startup --python k8_verify.py -- <游戏 root> <dir with fbx/ and data/>
import bpy, sys, os, json, hashlib
import numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]; G, OUT = argv[:2]; SRC = os.path.dirname(os.path.abspath(__file__))
PR = json.load(open(os.path.join(SRC, 'k8_params.json'), encoding='utf-8')); PID = PR['part']
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def load(path):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials):
        for d in list(coll): coll.remove(d)
    bpy.ops.import_scene.fbx(filepath=path); obs = [o for o in bpy.data.objects if o.type == 'MESH']; assert len(obs) == 1, len(obs); o = obs[0]; me = o.data
    def get(coll, attr, n, dt=np.float32):
        a = np.zeros(len(coll) * n, dt); coll.foreach_get(attr, a); return a.reshape(-1, n) if n > 1 else a
    return {'name': o.name, 'matrix': [list(r) for r in o.matrix_world], 'co': get(me.vertices, 'co', 3), 'vi': get(me.loops, 'vertex_index', 1, np.int32),
            'ls': get(me.polygons, 'loop_start', 1, np.int32), 'lt': get(me.polygons, 'loop_total', 1, np.int32), 'mi': get(me.polygons, 'material_index', 1, np.int32),
            'cn': get(me.corner_normals, 'vector', 3), 'uv': {L.name: get(L.data, 'uv', 2) for L in me.uv_layers}, 'slots': [m.name for m in me.materials]}
BASEP = os.path.join(G, PR['base']['fbx'].replace('/', os.sep)); CANDP = os.path.join(OUT, 'fbx', PID + '.fbx'); assert sha(BASEP) == PR['base']['sha256']
A = load(BASEP); B = load(CANDP)
CON = json.load(open(os.path.join(G, PR['contract']['path'].replace('/', os.sep)), encoding='utf-8')); tri = np.array(CON['sourceScope']['baseTriangleIds']); TS = CON['material']['targetSlotIndex']; OS = CON['material']['oldSelectedSlotIndex']
D = json.load(open(os.path.join(OUT, 'data', 'delta.json'), encoding='utf-8')); vu = {v[0]: (v[1], v[2]) for v in D['uv0']['vertices']}
want = np.array([vu[c[5]] for c in D['uv0']['corners']], np.float32); assert [c[0] for c in D['uv0']['corners'][::3]] == tri.tolist()
sel = np.zeros(len(A['ls']), bool); sel[tri] = True; lsel = np.repeat(sel, A['lt'])
def same(k): return bool(A[k].shape == B[k].shape and np.array_equal(A[k], B[k]))
uvn = list(B['uv']); got = B['uv'][uvn[0]][(B['ls'][tri][:, None] + np.arange(3)[None, :]).ravel()]; U = CON['material']['uv0']
R = {'importer': 'Blender %s import_scene.fbx, default options' % bpy.app.version_string, 'baseSha256': PR['base']['sha256'], 'candidateSha256': sha(CANDP),
     'base': {'polygons': int(len(A['ls'])), 'vertices': int(len(A['co'])), 'loops': int(len(A['vi'])), 'slots': A['slots'], 'uvLayers': list(A['uv'])},
     'candidate': {'polygons': int(len(B['ls'])), 'vertices': int(len(B['co'])), 'loops': int(len(B['vi'])), 'slots': B['slots'], 'uvLayers': uvn},
     'sameObjectName': A['name'] == B['name'], 'sameWorldMatrix': A['matrix'] == B['matrix'],
     'sameVertexPositions': same('co'), 'sameLoopVertices': same('vi'), 'samePolygonLoops': same('ls') and same('lt'), 'sameCornerNormals': same('cn'),
     'sameSlots': B['slots'] == A['slots'] and len(B['slots']) == len(CON['material']['slots']),
     'materialIndex': {'polygonsChanged': int((A['mi'] != B['mi']).sum()), 'changedAreTheSelection': bool(np.array_equal(np.nonzero(A['mi'] != B['mi'])[0], np.sort(tri))),
                       'changedAllOnTargetSlot': bool((B['mi'][tri] == TS).all()), 'baseSlotsOfSelection': sorted(set(A['mi'][tri].tolist())), 'targetSlotName': B['slots'][TS],
                       'polygonsPerSlot': {'base': np.bincount(A['mi'], minlength=len(A['slots'])).tolist(), 'candidate': np.bincount(B['mi'], minlength=len(B['slots'])).tolist()}},
     'uv1': {'layer': uvn[1], 'same': bool(np.array_equal(A['uv'][uvn[1]], B['uv'][uvn[1]]))},
     'uv0': {'layer': uvn[0], 'unselectedLoopsSame': bool(np.array_equal(A['uv'][uvn[0]][~lsel], B['uv'][uvn[0]][~lsel])), 'unselectedLoops': int((~lsel).sum()),
             'selectedLoopsChanged': int((np.abs(A['uv'][uvn[0]][lsel] - B['uv'][uvn[0]][lsel]).max(1) > 0).sum()), 'selectedLoops': int(lsel.sum()),
             'selectedEqualTheDelta': bool(np.array_equal(got, want)), 'maxDiffToDelta': float(np.abs(got - want).max()),
             'selectedInsideContractBounds': bool((got[:, 0] > U['uBounds'][0]).all() and (got[:, 0] < U['uBounds'][1]).all() and (got[:, 1] > U['vBounds'][0]).all() and (got[:, 1] < U['vBounds'][1]).all())}}
ok = (R['base']['polygons'] == R['candidate']['polygons'] == CON['geometry']['triangles'] and all(R[k] for k in ('sameObjectName', 'sameWorldMatrix', 'sameVertexPositions', 'sameLoopVertices', 'samePolygonLoops', 'sameCornerNormals', 'sameSlots'))
      and R['materialIndex']['changedAreTheSelection'] and R['materialIndex']['changedAllOnTargetSlot'] and R['materialIndex']['baseSlotsOfSelection'] == [OS] and R['uv1']['same'] and R['uv0']['unselectedLoopsSame']
      and R['uv0']['selectedEqualTheDelta'] and R['uv0']['selectedInsideContractBounds'])
R['passed'] = bool(ok)
json.dump(R, open(os.path.join(OUT, 'data', 'blender-import.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('K8_VERIFY', 'passed' if ok else 'FAILED', json.dumps({k: R[k] for k in ('materialIndex', 'uv0', 'uv1', 'sameSlots')}), flush=True)
