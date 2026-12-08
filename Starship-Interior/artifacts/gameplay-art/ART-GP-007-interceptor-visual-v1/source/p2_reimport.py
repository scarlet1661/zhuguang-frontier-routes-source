# ART-GP-007-P2 (Claude): Blender re-import round trip of every delivered FBX (stock importer, factory scene).  Each file is placed with
# the frozen P1 assembly translation (UE y negated) and compared with the build's world vertices (lods.npz): position error, Kabsch
# rotation, triangle count, UV layer and slot names.  Nothing is written outside <report json>.
# Usage: blender --background --factory-startup --python p2_reimport.py -- <pkg dir> <work out dir> <P1 assembly.json> <report json>
import bpy, sys, os, json, math
import numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]; PKG, WORK, ASM, RJ = argv[:4]
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
LM = json.load(open(os.path.join(PKG, "lod-mapping.json"), encoding="utf-8")); A = json.load(open(ASM, encoding="utf-8")); D = np.load(os.path.join(WORK, "lods.npz"))
SL = bpy.context.scene.unit_settings.scale_length; REP = {"method": "stock FBX import, world = matrix_world @ co x 100 / scene scale -> cm, + P1 translation (UE y negated)", "files": {}}; ok = True
for cid, lods in LM["components"].items():
    for lod, e in lods.items():
        if "reuseOf" in e: continue
        before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=os.path.join(PKG, e["fbx"])); new = [o for o in bpy.data.objects if o not in before]
        ms = [o for o in new if o.type == 'MESH']; assert len(ms) == 1, (e["fbx"], [o.name for o in new]); ob = ms[0]; bpy.context.view_layer.update(); me = ob.data
        mw = np.array(ob.matrix_world, float); co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3).astype(np.float64)
        W = (co @ mw[:3, :3].T + mw[:3, 3]) * 100.0 / SL + np.array(A["components"][cid]["localTransform"]["translationCm"]) * [1, -1, 1]; Dv = D["%s_L%s_V" % (cid, lod[3])]
        same = W.shape == Dv.shape; err = float(np.abs(W - Dv).max()) if same else None; ang = None
        if same:
            a, b = W - W.mean(0), Dv - Dv.mean(0); u, s, vt = np.linalg.svd(a.T @ b); d = np.sign(np.linalg.det(vt.T @ u.T)); R = vt.T @ np.diag([1, 1, d]) @ u.T
            ang = math.degrees(math.acos(max(-1.0, min(1.0, (np.trace(R) - 1) / 2))))
        me.calc_loop_triangles(); used = sorted({me.materials[p.material_index].name.split(".")[0] for p in me.polygons})   # importer may suffix .001 on reuse
        good = same and err <= 0.1 and ang <= 0.1 and len(me.uv_layers) == 1 and len(me.loop_triangles) == e["triangles"] and set(used) == set(e["slots"]); ok &= good
        REP["files"][e["fbx"]] = {"maxPositionErrorCm": err, "rotationErrorDeg": ang, "triangles": len(me.loop_triangles), "uvLayers": [l.name for l in me.uv_layers], "slotsUsed": used, "pass": bool(good)}
        print("REIMPORT", e["fbx"], err, ang, good, flush=True)
        for o in new: bpy.data.objects.remove(o, do_unlink=True)
        for blk in (bpy.data.meshes, bpy.data.materials):
            for x in list(blk):
                if x.users == 0: blk.remove(x)
REP["pass"] = bool(ok); json.dump(REP, open(RJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("P2_REIMPORT", "PASS" if ok else "FAIL", flush=True)
