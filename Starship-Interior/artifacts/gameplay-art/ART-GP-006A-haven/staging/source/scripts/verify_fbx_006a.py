# ART-GP-006A (Claude): read every delivered FBX back into an empty scene (Blender importer, axis_forward -Y, up Z as exported)
# and compare with the vertices that were written (work/verts_<name>.npy), the material-slot ORDER recorded in build.json and
# the socket positions. Writes <staging>/data/fbx-verify.json.
# Usage: blender -b --factory-startup --python verify_fbx_006a.py -- <staging dir> <work dir>
import bpy, sys, os, json
import numpy as np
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
        r = {"meshes": len(meshes), "vertices": int(len(got)), "expectedVertices": int(len(ref)), "maxErrorRefToFbx_m": float(nn(ref, got)), "maxErrorFbxToRef_m": float(nn(got, ref)),
             "tolerance_m": 1e-4, "slots": slots, "slotsMatchOrder": slots == l["materialSlots"]}
        if empties:
            pv = np.asarray(pc["pivotSiteM"]); r["sockets"] = {}
            for e in empties:
                w = np.array(e.matrix_world.translation); site = np.array((-w[1], w[0], w[2])) + pv        # file holds RZ(local); inverse RZ, then the pivot
                exp = np.asarray(pc["sockets"][e.name.split(".")[0]]["siteM"]); r["sockets"][e.name] = {"siteM": site.round(4).tolist(), "errorM": round(float(np.linalg.norm(site - exp)), 5)}
        out[name] = r
ok = all(v["maxErrorRefToFbx_m"] < 1e-4 and v["maxErrorFbxToRef_m"] < 1e-4 and v["slotsMatchOrder"] and all(s["errorM"] < 1e-3 for s in v.get("sockets", {}).values()) for v in out.values())
json.dump({"passed": ok, "pieces": out}, open(os.path.join(STAGE, "data", "fbx-verify.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("AGP006A_FBX_VERIFY", ok, json.dumps({k: [round(v["maxErrorRefToFbx_m"], 7), v["slotsMatchOrder"], v.get("sockets")] for k, v in out.items()}))
