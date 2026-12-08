# MAIN-132 art (Claude): re-import every delivered FBX into an empty scene (FBX importer, same axis settings as
# the export) and compare with the placed sign mesh: vertex positions after (pivot, Rz(-90)) and slot names.
# Usage: blender -b --factory-startup --python verify_fbx.py -- <scene-after-B.blend> <signs.json> <fbx dir> <out.json>
import bpy, json, sys, math
import numpy as np
from mathutils import Matrix, Vector
a = sys.argv[sys.argv.index("--") + 1:]
SCENE, SJ, FD, OUT = a
SG = json.load(open(SJ, encoding="utf-8"))
ITEMS = SG.get("signs", []) + SG.get("details", []) + SG.get("items", [])       # signs, cabin detail fixes and exterior items share the convention
with bpy.data.libraries.load(SCENE) as (src, dst):
    dst.objects = [s["name"] for s in ITEMS]
def RZ(p): return Vector((p[1], -p[0], p[2]))   # same exact -90 deg about Z as the build scripts' export
res = {}
B2U = np.array([[100, 0, 0], [0, -100, 0], [0, 0, 100]], float)
for s, ob in zip(ITEMS, dst.objects):
    ref = np.array([RZ(v.co - Vector(s["pivot_blender"])) for v in ob.data.vertices])
    before = set(bpy.data.objects.keys())
    bpy.ops.import_scene.fbx(filepath=FD + "/" + s["name"] + ".fbx", axis_forward="-Y", axis_up="Z")
    new = [bpy.data.objects[k] for k in set(bpy.data.objects.keys()) - before]
    m = [o for o in new if o.type == "MESH"]
    assert len(m) == 1, (s["name"], [o.name for o in new])
    o = m[0]; got = np.array([o.matrix_world @ v.co for v in o.data.vertices])
    ok_n = len(got) == len(ref)
    err = float(np.abs(np.sort(got, axis=0) - np.sort(ref, axis=0)).max()) if ok_n else None
    U = got @ B2U.T
    import re                                                                    # Blender suffixes names already loaded
    res[s["name"]] = {"vertices": len(got), "expected": len(ref), "maxAbsError_m": err, "slots": [re.sub(r"\.\d{3}$", "", x.name) for x in o.data.materials],
                      "expectedSlots": s["slots"], "triangles": sum(len(p.vertices) - 2 for p in o.data.polygons),
                      "ueBoundsFromFbx_cm": [U.min(axis=0).round(3).tolist(), U.max(axis=0).round(3).tolist()],
                      "declared_cm": [s["boundsMinLocal_ue_cm"], s["boundsMaxLocal_ue_cm"]], "objectsInFile": len(new)}
    for x in new: bpy.data.objects.remove(x, do_unlink=True)
    print("FBX", s["name"], res[s["name"]]["vertices"], res[s["name"]]["maxAbsError_m"], res[s["name"]]["slots"])
json.dump(res, open(OUT, "w", encoding="utf-8"), indent=1)
print("V132_FBX_OK", all(r["maxAbsError_m"] is not None and r["maxAbsError_m"] < 1e-5 and sorted(r["slots"]) == sorted(r["expectedSlots"]) for r in res.values()))
