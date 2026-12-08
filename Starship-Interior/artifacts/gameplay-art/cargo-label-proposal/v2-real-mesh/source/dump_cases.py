# Cargo-label PROPOSAL v2 (Claude): read-only dump of the real runtime crate meshes. Imports every SourceData/RuntimeCargo/FBX file that
# holds a CasePrototypes part (batch_004.fbx, and batch_005.fbx for four trade_S1_secured straps) into an empty scene (never modified or
# saved) and writes every part's vertices and polygons, as imported, to JSON for measurement.
# Object <-> part mapping comes from runtime-cargo-bindings.json ("asset" = /Game/.../batch_00N_cpart_NNNNN).
# Usage: blender -b --factory-startup --python dump_cases.py -- <FBX dir> <runtime-cargo-bindings.json> <out json>
import bpy, sys, json, re, os, hashlib
FBXDIR, BIND, OUT = sys.argv[sys.argv.index("--") + 1:][:3]
B = json.load(open(BIND, encoding="utf-8"))
want = {m["id"]: m for m in B["models"] if m["sourcePath"].startswith("CasePrototypes/")}
files = sorted({m["fbx"] for m in want.values()})
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
out = {"importAxis": "axis_forward -Y, axis_up Z (as the project's convert_meshes convention)", "files": {}, "parts": {}}
for f in files:
    path = os.path.join(FBXDIR, f); before = sha(path)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=path, axis_forward="-Y", axis_up="Z"); n = 0
    for o in bpy.data.objects:
        if o.type != "MESH": continue
        m_ = re.search(r"cpart_\d{5}", o.name)
        if not m_ or m_.group(0) not in want or want[m_.group(0)]["fbx"] != f: continue
        me = o.data; M = o.matrix_world; w = want[m_.group(0)]; n += 1
        out["parts"][m_.group(0)] = {"object": o.name, "fbx": f, "sourcePath": w["sourcePath"], "bindingsMin": w["boundsMin"], "bindingsMax": w["boundsMax"],
                                     "origin": w["origin"], "verts": [[round(c, 6) for c in (M @ v.co)] for v in me.vertices], "polys": [list(p.vertices) for p in me.polygons]}
    out["files"][f] = {"sha256Before": before, "sha256After": sha(path), "partsDumped": n, "partsWanted": sum(1 for m in want.values() if m["fbx"] == f)}
json.dump(out, open(OUT, "w", encoding="utf-8")); print("DUMP_OK", len(out["parts"]), "of", len(want), json.dumps(out["files"]))
