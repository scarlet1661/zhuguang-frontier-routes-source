# ART-K01-01 starboard surface continuity, trial 3 (Claude, MAIN423): second reader. Blender's own FBX importer (not k1_fbx, not k6_fbxio) loads the installed
# part and the candidate; the two imported meshes are compared loop by loop. Blender keeps custom normals in a 16-bit encoding relative to each corner fan, so
# normals are compared by angle with a stated tolerance. The pass rule looks at the candidate side (every listed corner reads as the table's new normal; every
# unlisted corner reads as in the base); the read error on the base side is reported only. Import only, no render, CPU. Tangents are not imported by Blender.
# Usage: blender -b --factory-startup --python k14_verify.py -- <游戏 root> <candidate dir with fbx/ and data/>
import bpy, sys, os, json, hashlib
import numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]; G, OUT = argv[:2]; SRC = os.path.dirname(os.path.abspath(__file__)); PR = json.load(open(os.path.join(SRC, 'k14_params.json'), encoding='utf-8')); PID = PR['part']
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def load(path):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials):
        for d in list(coll): coll.remove(d)
    bpy.ops.import_scene.fbx(filepath=path); obs = [o for o in bpy.data.objects if o.type == 'MESH']; assert len(obs) == 1, len(obs); o = obs[0]; me = o.data
    def get(coll, attr, n, dt=np.float32):
        a = np.zeros(len(coll) * n, dt); coll.foreach_get(attr, a); return a.reshape(-1, n) if n > 1 else a
    return {'name': o.name, 'matrix': [list(r) for r in o.matrix_world], 'co': get(me.vertices, 'co', 3), 'vi': get(me.loops, 'vertex_index', 1, np.int32), 'ls': get(me.polygons, 'loop_start', 1, np.int32),
            'lt': get(me.polygons, 'loop_total', 1, np.int32), 'mi': get(me.polygons, 'material_index', 1, np.int32), 'cn': get(me.corner_normals, 'vector', 3).astype(np.float64), 'uv': {L.name: get(L.data, 'uv', 2) for L in me.uv_layers}, 'slots': [m.name for m in me.materials]}
def angd(a, b): return np.degrees(np.arccos(np.clip((a * b).sum(-1) / np.maximum(np.linalg.norm(a, axis=-1) * np.linalg.norm(b, axis=-1), 1e-30), -1, 1)))
TOL = 0.1; bp = os.path.join(G, PR['base']['fbx'].replace('/', os.sep)); cp = os.path.join(OUT, 'fbx', PID + '.fbx'); A = load(bp); B = load(cp); D = json.load(open(os.path.join(OUT, 'data', 'changed-corners.json'), encoding='utf-8'))
same = lambda k: bool(A[k].shape == B[k].shape and np.array_equal(A[k], B[k])); li = np.array([A['ls'][r[0]] + r[1] for r in D['corners']], dtype=np.int64); old = np.array([r[2:5] for r in D['corners']], dtype=np.float64); new = np.array([r[5:8] for r in D['corners']], dtype=np.float64)
d = angd(A['cn'], B['cn']); listed = np.zeros(len(d), bool); listed[li] = True; eb = angd(A['cn'][li], old); ec = angd(B['cn'][li], new)
R = {'importer': 'Blender %s import_scene.fbx, default options' % bpy.app.version_string, 'toleranceDeg': TOL, 'baseSha256': sha(bp), 'candidateSha256': sha(cp), 'polygons': int(len(B['ls'])), 'loops': int(len(B['vi'])), 'slots': B['slots'], 'uvLayers': list(B['uv']),
     'sameObjectName': A['name'] == B['name'], 'sameWorldMatrix': A['matrix'] == B['matrix'], 'sameVertexPositions': same('co'), 'sameLoopVertices': same('vi'), 'samePolygonLoops': same('ls') and same('lt'), 'sameMaterialIndices': same('mi'), 'sameSlots': A['slots'] == B['slots'],
     'sameUvLayers': list(A['uv']) == list(B['uv']) and all(np.array_equal(A['uv'][k], B['uv'][k]) for k in A['uv']),
     'cornerNormals': {'listedCorners': int(len(li)), 'unlistedCorners': int((~listed).sum()), 'unlistedMaxDiffDeg': round(float(d[~listed].max()), 4), 'unlistedOverTolerance': int((d[~listed] > TOL).sum()), 'listedCandidateReadErrorMaxDeg': round(float(ec.max()), 4),
                       'listedOverTolerance': int((ec > TOL).sum()), 'listedMaxMoveDeg': round(float(d[li].max()), 2), 'information': {'baseReadErrorMaxDeg': round(float(eb.max()), 4), 'baseCornersReadMoreThan0.2DegOff': int((eb > 0.2).sum())}}}
R['passed'] = bool(all(R[k] for k in ('sameObjectName', 'sameWorldMatrix', 'sameVertexPositions', 'sameLoopVertices', 'samePolygonLoops', 'sameMaterialIndices', 'sameSlots', 'sameUvLayers')) and R['polygons'] == 2332 and R['cornerNormals']['unlistedOverTolerance'] == 0 and R['cornerNormals']['listedOverTolerance'] == 0)
json.dump(R, open(os.path.join(OUT, 'data', 'blender-import.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('K14_VERIFY', 'passed' if R['passed'] else 'FAILED', json.dumps(R['cornerNormals']), flush=True)
