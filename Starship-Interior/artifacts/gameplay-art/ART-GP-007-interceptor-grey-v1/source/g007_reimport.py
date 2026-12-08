# ART-GP-007-P1 (Claude): Blender re-import round trip.  Imports every component FBX into a fresh factory scene with the stock importer
# (defaults: -Y forward / Z up, unit scale applied), places it with assembly.json (UE translation -> Blender (x, -y, z)) and compares the
# world vertices with the build's design vertices: position error and Kabsch rotation per component, plus importer object transform,
# triangle count and material names.  Nothing is written outside <report json>.
# Usage: blender --background --factory-startup --python g007_reimport.py -- <work out dir> <report json>
import bpy, sys, os, json, math
import numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]; OUT, RJ = argv[0], argv[1]
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
A = json.load(open(os.path.join(OUT, "data", "assembly.json"), encoding="utf-8")); D = np.load(os.path.join(OUT, "data", "design.npz"))
SL = bpy.context.scene.unit_settings.scale_length; REP = {"method": "stock Blender FBX import (factory scene, metres), world = matrix_world @ co, x 100 / scene scale -> cm, + assembly translation (UE y negated)",
                                                         "sceneScaleLength": SL, "components": {}}
ok = True
for cid, c in A["components"].items():
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=os.path.join(OUT, c["fbx"]))
    new = [o for o in bpy.data.objects if o not in before]; ms = [o for o in new if o.type == 'MESH']; assert len(ms) == 1, (cid, [o.name for o in new])
    ob = ms[0]; bpy.context.view_layer.update(); mw = np.array(ob.matrix_world, float); me = ob.data
    co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3).astype(np.float64)
    Wb = (co @ mw[:3, :3].T + mw[:3, 3]) * 100.0 / SL; t = np.array(c["localTransform"]["translationCm"], float) * [1, -1, 1]; Wa = Wb + t; Dv = D[cid + "_V"]
    same = Wa.shape == Dv.shape; err = float(np.abs(Wa - Dv).max()) if same else None; ang = None
    if same:
        a, b = Wa - Wa.mean(0), Dv - Dv.mean(0); u, s, vt = np.linalg.svd(a.T @ b); d = np.sign(np.linalg.det(vt.T @ u.T)); R = vt.T @ np.diag([1, 1, d]) @ u.T
        ang = math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(R) - 1) / 2))))
    me.calc_loop_triangles(); good = same and err <= 0.1 and ang <= 0.1; ok &= good
    REP["components"][cid] = {"importedObject": ob.name, "matrixWorld": [[round(x, 6) for x in row] for row in mw.tolist()], "vertices": len(me.vertices),
                              "triangles": len(me.loop_triangles), "materials": [m.name for m in me.materials], "maxPositionErrorCm": err, "rotationErrorDeg": ang, "pass": bool(good)}
    print("REIMPORT", cid, err, ang, flush=True)
    for o in new: bpy.data.objects.remove(o, do_unlink=True)
REP["pass"] = bool(ok); json.dump(REP, open(RJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("G007_REIMPORT", "PASS" if ok else "FAIL", flush=True)
