# ART-GP-006 MAIN-173 closeout (Claude): second, independent read-back of the berth-07 sockets - this time through Blender's own FBX
# importer (factory settings, automatic axis conversion) instead of the raw binary parser of socket_check.py. For every SOCKET_* empty:
# its parent, its transform relative to the parent mesh object, its +X axis in the mesh's local space, and the normal of the board
# polygon it sits in front of (mesh-local, from the imported mesh data). Both are in the same space, so "socket +X == outward board
# normal" does not depend on the importer's axis choice. The UE facing then follows the ART-GP-005/006 convention on the mesh-local
# values (UE = (x, -y, z)), which holds because the importer keeps the raw vertex values in the mesh data (unit scale 1).
# Usage: blender -b --factory-startup --python socket_readback_blender.py -- <fbx> <manifest.json> <part id> <out json>
import bpy, sys, os, json
from mathutils import Vector
FBX, MAN, PID, OUTJ = sys.argv[sys.argv.index("--") + 1:][:4]
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.import_scene.fbx(filepath=FBX)
man = json.load(open(MAN, encoding="utf-8")); part = next(p for p in man["parts"] if p["id"] == PID)
meshes = [o for o in bpy.data.objects if o.type == "MESH"]; assert len(meshes) == 1, [o.name for o in bpy.data.objects]
M = meshes[0]; me = M.data; Minv = M.matrix_world.inverted()
rep = {"fbx": os.path.basename(FBX), "importer": "Blender %s io_scene_fbx, default options" % bpy.app.version_string, "meshObject": M.name,
       "meshMatrixWorld": [list(map(float, r)) for r in M.matrix_world], "sockets": {}}
vco = [v.co.copy() for v in me.vertices]
for o in bpy.data.objects:
    if not o.name.startswith("SOCKET_"): continue
    R = Minv @ o.matrix_world; t = R.to_translation(); x = (R.to_3x3() @ Vector((1, 0, 0))).normalized(); z = (R.to_3x3() @ Vector((0, 0, 1))).normalized()
    best = None
    for p in me.polygons:
        n = p.normal; P = [vco[i] for i in p.vertices]; d = (t - P[0]).dot(n)
        if 0 < d < .05:
            q = t - n * d; lo = [min(v[k] for v in P) for k in range(3)]; hi = [max(v[k] for v in P) for k in range(3)]
            if all(lo[k] - 1e-5 <= q[k] <= hi[k] + 1e-5 for k in range(3)) and (best is None or d < best[0]): best = (d, n.copy())
    exp = part["sockets"].get(o.name, {}); pv = part["pivotUeCm"]
    ue_pos = [100 * t.x + pv[0], -100 * t.y + pv[1], 100 * t.z + pv[2]]; ue_face = [x.x, -x.y, x.z]
    row = {"parent": o.parent.name if o.parent else None, "parentIsMesh": o.parent == M, "translationInMeshM": list(map(float, t)), "xAxisInMesh": [round(float(c), 9) for c in x],
           "zAxisInMesh": [round(float(c), 9) for c in z], "boardFaceNormalInMesh": [round(float(c), 9) for c in best[1]] if best else None,
           "socketInFrontOfFaceM": round(float(best[0]), 6) if best else None, "xAxisMatchesBoardNormal": bool(best is not None and x.dot(best[1]) > 1 - 1e-6),
           "zAxisUp": bool(z.z > 1 - 1e-6), "uePositionCm": [round(c, 3) for c in ue_pos], "ueFacingByConvention": [round(float(c), 7) for c in ue_face],
           "manifestUeLocalCm": exp.get("ueLocalCm"), "manifestFacingUe": exp.get("facingUe"),
           "positionMatchesManifest": bool(exp) and all(abs(ue_pos[k] - pv[k] - exp["ueLocalCm"][k]) < .01 for k in range(3)),
           "facingMatchesManifest": bool(exp) and all(abs(ue_face[k] - exp["facingUe"][k]) < 1e-6 for k in range(3))}
    rep["sockets"][o.name] = row
rep["passed"] = len(rep["sockets"]) == len(part["sockets"]) and all(s["parentIsMesh"] and s["xAxisMatchesBoardNormal"] and s["zAxisUp"] and s["positionMatchesManifest"] and s["facingMatchesManifest"] for s in rep["sockets"].values())
json.dump(rep, open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("SOCKET_READBACK_BLENDER passed", rep["passed"], {k: (v["xAxisInMesh"], v["boardFaceNormalInMesh"], v["ueFacingByConvention"]) for k, v in rep["sockets"].items()})
