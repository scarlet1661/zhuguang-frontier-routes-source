# ART-GP-005 (Claude): read every exported FBX back into an empty scene and compare against the vertices that were written
# (build_agp005.py saved them per piece). Also lists material slots, sockets and the floor's vertex-colour layer.
# Usage: blender -b --factory-startup --python verify_fbx.py -- <staging dir> <work dir>
import bpy, sys, os, json
import numpy as np
from mathutils.kdtree import KDTree
STAGE, WORK = [os.path.abspath(p) for p in sys.argv[sys.argv.index("--") + 1:][:2]]
build = json.load(open(os.path.join(STAGE, "data", "build.json"), encoding="utf-8")); out = {}
for row in build["pieces"]:
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(STAGE, row["fbx"]), axis_forward="-Y", axis_up="Z", colors_type="LINEAR")   # vertex colours are linear data
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]; empties = [o for o in bpy.data.objects if o.type == "EMPTY"]
    got = np.concatenate([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in meshes])
    ref = np.load(os.path.join(WORK, "verts_%s.npy" % row["name"]))
    def nn(a, b):
        kd = KDTree(len(b))
        for i, p in enumerate(b): kd.insert(p, i)
        kd.balance(); return max(kd.find(p)[2] for p in a)
    slots = [m.name.split(".")[0] for o in meshes for m in o.data.materials]
    tol = max(1e-4, 2.5e-7 * float(np.abs(ref).max()))                   # float32 spacing grows with distance (vista reaches 2.5 km)
    r = {"meshes": len(meshes), "vertices": int(len(got)), "expectedVertices": int(len(ref)), "maxErrorRefToFbx_m": float(nn(ref, got)), "maxErrorFbxToRef_m": float(nn(got, ref)),
         "tolerance_m": tol, "slotsMatch": slots == row["slots"], "slots": slots}
    if any(len(o.data.color_attributes) for o in meshes):                    # every mesh carrying vertex colour (floor; MAIN-159 guides)
        ca = meshes[0].data.color_attributes; r["colourLayers"] = [c.name for c in ca]
        if len(ca):
            c = np.array([d.color[:] for d in ca[0].data]); r["colourRange"] = {"R": [round(float(c[:, 0].min()), 3), round(float(c[:, 0].max()), 3)], "G": [round(float(c[:, 1].min()), 3), round(float(c[:, 1].max()), 3)]}
    if empties: r["sockets_fbx_m"] = {e.name: [round(c, 4) for c in e.matrix_world.translation] for e in empties}
    out[row["name"]] = r
ok = all(v["maxErrorRefToFbx_m"] < v["tolerance_m"] and v["maxErrorFbxToRef_m"] < v["tolerance_m"] and v["slotsMatch"] for v in out.values())
json.dump({"passed": ok, "pieces": out}, open(os.path.join(STAGE, "data", "fbx-verify.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("AGP005_FBX_VERIFY", ok, json.dumps({k: [v["maxErrorRefToFbx_m"], v["slotsMatch"]] for k, v in out.items()}))
