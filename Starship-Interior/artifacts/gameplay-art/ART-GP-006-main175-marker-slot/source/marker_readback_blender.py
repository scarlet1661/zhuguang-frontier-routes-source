# ART-GP-006 MAIN-175 marker slot patch (Claude): independent read-back of the patch FBX through Blender's own FBX importer (factory
# settings): material slot names / order, triangles per slot, and which geometry each slot holds (mesh-local |x| = site |y| after the
# quarter turn: boards 51.8..52.6, guide strips 47.9..48.5), vertex / triangle counts, and the imported recipe of both slots.
# Usage: blender -b --factory-startup --python marker_readback_blender.py -- <fbx> <out json>
import bpy, sys, os, json
FBX, OUTJ = sys.argv[sys.argv.index("--") + 1:][:2]
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.import_scene.fbx(filepath=FBX)
M = [o for o in bpy.data.objects if o.type == "MESH"]; assert len(M) == 1; me = M[0].data
slots = [m.name if m else None for m in me.materials]; per = {}; rng = {}
for p in me.polygons:
    s = slots[p.material_index]; per[s] = per.get(s, 0) + p.loop_total - 2
    ax = abs(sum(me.vertices[v].co.x for v in p.vertices) / p.loop_total); r = rng.setdefault(s, [ax, ax]); r[0] = min(r[0], ax); r[1] = max(r[1], ax)
def rec(m):
    b = m.node_tree.nodes.get("Principled BSDF") if m.use_nodes else None
    return {k: (list(b.inputs[k].default_value) if hasattr(b.inputs[k].default_value, "__len__") else b.inputs[k].default_value) for k in ("Base Color", "Roughness", "Metallic", "Emission Color", "Emission Strength")} if b else None
recipes = {s: rec(m) for s, m in zip(slots, me.materials)}
rep = {"fbx": os.path.basename(FBX), "importer": "Blender %s io_scene_fbx, default options" % bpy.app.version_string, "vertices": len(me.vertices), "triangles": sum(p.loop_total - 2 for p in me.polygons),
       "slots": slots, "trianglesPerSlot": per, "slotMeshAbsXRangeM": {k: [round(a, 3), round(b, 3)] for k, (a, b) in rng.items()}, "recipes": recipes,
       "recipesIdentical": len(set(json.dumps(v, sort_keys=True) for v in recipes.values())) == 1}
rep["passed"] = rep["vertices"] == 48 and rep["triangles"] == 72 and slots == ["MI_AGP006_Berth07Green", "MI_AGP006_Berth07Guide"] and per == {"MI_AGP006_Berth07Green": 24, "MI_AGP006_Berth07Guide": 48} \
    and 51.79 <= rng["MI_AGP006_Berth07Green"][0] and rng["MI_AGP006_Berth07Green"][1] <= 52.61 and 47.89 <= rng["MI_AGP006_Berth07Guide"][0] and rng["MI_AGP006_Berth07Guide"][1] <= 48.51 and rep["recipesIdentical"]
json.dump(rep, open(OUTJ, "w", encoding="utf-8"), indent=1)
print("MARKER_READBACK passed", rep["passed"], per, rep["slotMeshAbsXRangeM"], rep["recipesIdentical"])
