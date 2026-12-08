# ART-GP-006A (Claude): read every delivered FBX back into an empty scene (Blender importer, axis_forward -Y, up Z as exported)
# and compare with the vertices that were written (work/verts_<name>.npy), the material-slot ORDER recorded in build.json and
# the socket positions. Writes <staging>/data/fbx-verify.json.
# Usage: blender -b --factory-startup --python verify_fbx_006a.py -- <staging dir> <work dir>
import bpy, sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import coplanar_raw_ref as cr
from mathutils.kdtree import KDTree
STAGE, WORK = [os.path.abspath(p) for p in sys.argv[sys.argv.index("--") + 1:][:2]]
B = json.load(open(os.path.join(STAGE, "data", "build.json"), encoding="utf-8")); out = {}
for pc in B["pieces"]:
    for l in pc["lods"]:
        for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
        bpy.ops.import_scene.fbx(filepath=os.path.join(STAGE, l["fbxFile"]), axis_forward="-Y", axis_up="Z")
        meshes = [o for o in bpy.data.objects if o.type == "MESH"]; empties = [o for o in bpy.data.objects if o.type == "EMPTY"]
        got = np.concatenate([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in meshes])
        name = os.path.splitext(os.path.basename(l["fbxFile"]))[0]; ref = np.load(os.path.join(WORK, "verts_%s.npy" % name))
        def nn(a, b):
            kd = KDTree(len(b))
            for i, p in enumerate(b): kd.insert(p, i)
            kd.balance(); return max(kd.find(p)[2] for p in a)
        slots = [m.name.split(".")[0] for o in meshes for m in o.data.materials]
        # 006C far chunks reach 18 km: the importer's float32 transform path rounds at the float32 spacing of the coordinate, so the
        # importer tolerance is max(0.1 mm, 4 float32 spacings at the piece's largest |coordinate|); the raw FBX values must match exactly
        tol = max(1e-4, 4 * float(np.spacing(np.float32(np.abs(ref).max()))))
        top = cr.parse_fbx(os.path.join(STAGE, l["fbxFile"])); g_ = [x for x in cr.find(cr.find(top, "Objects")[0][2], "Geometry") if x[1][2] == b"Mesh"][0][2]
        raw = np.asarray(cr.find(g_, "Vertices")[0][1][0]).reshape(-1, 3)
        r = {"meshes": len(meshes), "vertices": int(len(got)), "expectedVertices": int(len(ref)), "maxErrorRefToFbx_m": float(nn(ref, got)), "maxErrorFbxToRef_m": float(nn(got, ref)),
             "tolerance_m": tol, "rawFbxVsWrittenMaxAbs_m": float(np.abs(raw - ref).max()) if raw.shape == ref.shape else None, "slots": slots, "slotsMatchOrder": slots == l["materialSlots"]}
        if empties:
            pv = np.asarray(pc["pivotSiteM"]); r["sockets"] = {}
            for e in empties:
                w = np.array(e.matrix_world.translation); site = np.array((-w[1], w[0], w[2])) + pv        # file holds RZ(local); inverse RZ, then the pivot
                exp = np.asarray(pc["sockets"][e.name.split(".")[0]]["siteM"]); r["sockets"][e.name] = {"siteM": site.round(4).tolist(), "errorM": round(float(np.linalg.norm(site - exp)), 5)}
        out[name] = r
ok = all(v["maxErrorRefToFbx_m"] < v["tolerance_m"] and v["maxErrorFbxToRef_m"] < v["tolerance_m"] and v["rawFbxVsWrittenMaxAbs_m"] == 0.0 and v["slotsMatchOrder"] and all(s["errorM"] < 1e-3 for s in v.get("sockets", {}).values()) for v in out.values())
json.dump({"passed": ok, "pieces": out}, open(os.path.join(STAGE, "data", "fbx-verify.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("AGP006A_FBX_VERIFY", ok, json.dumps({k: [round(v["maxErrorRefToFbx_m"], 7), v["slotsMatchOrder"], v.get("sockets")] for k, v in out.items()}))
