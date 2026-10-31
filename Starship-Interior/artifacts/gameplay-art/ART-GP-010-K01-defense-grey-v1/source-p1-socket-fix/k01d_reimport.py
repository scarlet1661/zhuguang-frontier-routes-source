# ART-GP-010-P0 (Claude): Blender re-import round trip of every part FBX (stock importer, factory scene, default -Y forward / Z up, unit
# scale applied). Compares the imported world vertices (x 100 / scene scale -> cm) with the build's design vertices (part-local, cm, B frame):
# position error and Kabsch rotation, importer object transform, triangle count and material names. Writes only <report json>.
# Usage: blender --background --factory-startup --python k01d_reimport.py -- <work dir> <report json>
import bpy, sys, os, json, math
import numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]; WORK, RJ = argv[0], argv[1]
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
D = np.load(os.path.join(WORK, 'data', 'design.npz'))
PIDS = sorted({k[:-2] for k in D.files if k.endswith('_V')})
SL = bpy.context.scene.unit_settings.scale_length
REP = {'method': 'stock Blender FBX import into a factory scene (metres); world = matrix_world @ co, x 100 / scene scale -> cm; compared with design.npz (part-local cm)',
       'sceneScaleLength': SL, 'parts': {}}
ok = True
for pid in PIDS:
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=os.path.join(WORK, 'fbx', 'SM_K01Def_%s.fbx' % pid))
    new = [o for o in bpy.data.objects if o not in before]; ms = [o for o in new if o.type == 'MESH']
    assert len(ms) == 1, (pid, [o.name for o in new])
    ob = ms[0]; bpy.context.view_layer.update(); mw = np.array(ob.matrix_world, float); me = ob.data
    co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3).astype(np.float64)
    W = (co @ mw[:3, :3].T + mw[:3, 3]) * 100.0 / SL; Dv = D[pid + '_V']
    same = W.shape == Dv.shape; err = float(np.abs(W - Dv).max()) if same else None; ang = None
    if same:
        a, b = W - W.mean(0), Dv - Dv.mean(0); u, s, vt = np.linalg.svd(a.T @ b); d = np.sign(np.linalg.det(vt.T @ u.T)); R = vt.T @ np.diag([1, 1, d]) @ u.T
        ang = math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(R) - 1) / 2))))
    me.calc_loop_triangles(); good = bool(same and err <= 0.01 and ang <= 0.01); ok &= good
    REP['parts'][pid] = {'importedObject': ob.name, 'matrixWorld': [[round(x, 6) for x in row] for row in mw.tolist()], 'vertices': len(me.vertices),
                         'triangles': len(me.loop_triangles), 'materials': [m.name for m in me.materials], 'maxPositionErrorCm': err, 'rotationErrorDeg': ang, 'pass': good}
    print('REIMPORT', pid, err, ang, flush=True)
    for o in new:
        bpy.data.objects.remove(o, do_unlink=True)
REP['pass'] = bool(ok)
json.dump(REP, open(RJ, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('K01D_REIMPORT', 'PASS' if ok else 'FAIL', flush=True)
