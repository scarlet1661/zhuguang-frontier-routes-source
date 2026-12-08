# ART-GP-006 MAIN-175 marker slot patch (Claude): berth07-material-interface-v1 (revision 1) - give the four guide strips of
# SM_AGP006_Haven_Berth07Marker their own material slot so engineering can bind board and guides separately. Nothing else changes.
#   - opens the delivered ART-GP-006A-haven-r4 editable .blend (read only; saved under a NEW name, the r4 file is never written)
#   - slot 0 MI_AGP006_Berth07Green stays on the two board solids; slot 1 MI_AGP006_Berth07Guide (an exact copy of the slot-0 recipe:
#     same base colour, roughness, metallic, emission colour and preview strength) goes on the guide-strip polygons (|y| < 50 m)
#   - vertices, polygon order, loops, UVs, smoothing and the object pivot are untouched (asserted before / after)
#   - export repeats build_haven.py lines 334-352 exactly: exact quarter-turn copy (x, y) -> (y, -x), the two SOCKET_* empties as
#     children at RZ(site) with local yaw atan2 of the turned facing, same exporter options. The Unreal axis fix stays with Codex.
#   - writes the same-frame triangulated review OBJ (r4 vertex lines and triangle order, plus usemtl lines per run)
# Usage: blender -b <r4 .blend> --python make_marker_slot.py -- <r4 manifest.json> <staging dir>
import bpy, sys, os, json, math, hashlib
import numpy as np
MAN, ST = [os.path.abspath(p) for p in sys.argv[sys.argv.index("--") + 1:][:2]]
for d in ("fbx", "obj", "source", "data"): os.makedirs(os.path.join(ST, d), exist_ok=True)
scn = bpy.context.scene; man = json.load(open(MAN, encoding="utf-8")); part = next(p for p in man["parts"] if p["id"] == "SM_AGP006_Haven_Berth07Marker")
ON = "SM_AGP006_Haven_Berth07Marker_LOD0"; ob = bpy.data.objects[ON]; me = ob.data
def snap(m):
    co = np.empty(len(m.vertices) * 3); m.vertices.foreach_get("co", co)
    lv = np.empty(len(m.loops), int); m.loops.foreach_get("vertex_index", lv)
    ls = np.empty(len(m.polygons), int); m.polygons.foreach_get("loop_start", ls); lt = np.empty(len(m.polygons), int); m.polygons.foreach_get("loop_total", lt)
    uv = np.empty(len(m.loops) * 2); m.uv_layers["UVMap"].data.foreach_get("uv", uv)
    sm = np.empty(len(m.polygons), bool); m.polygons.foreach_get("use_smooth", sm)
    mi = np.empty(len(m.polygons), int); m.polygons.foreach_get("material_index", mi)
    return {"co": co.copy(), "loops": lv.copy(), "ls": ls.copy(), "lt": lt.copy(), "uv": uv.copy(), "smooth": sm.copy(), "mat": mi.copy()}
before = snap(me); assert len(me.vertices) == 48 and len(me.polygons) == 36, (len(me.vertices), len(me.polygons))
assert [m.name for m in me.materials] == ["MI_AGP006_Berth07Green"], [m.name for m in me.materials]
assert tuple(ob.location) == (0.0, 0.0, 0.0) and tuple(ob.rotation_euler) == (0.0, 0.0, 0.0) and tuple(ob.scale) == (1.0, 1.0, 1.0)
# slot 1: exact copy of the slot-0 recipe under the interface name
src = me.materials[0]; guide = src.copy(); guide.name = "MI_AGP006_Berth07Guide"; assert guide.name == "MI_AGP006_Berth07Guide"
me.materials.append(guide)
cy = np.array([sum(me.vertices[v].co.y for v in p.vertices) / len(p.vertices) for p in me.polygons])
idx = (np.abs(cy) < 50.0).astype(int)                                                    # guide strips at |y| 47.9..48.5, boards at |y| 51.8..52.6
me.polygons.foreach_set("material_index", idx.tolist()); me.update()
after = snap(me)
for k in ("co", "loops", "ls", "lt", "uv", "smooth"): assert np.array_equal(before[k], after[k]), k
tri = {s: int(sum(p.loop_total - 2 for p, m in zip(me.polygons, idx) if m == s)) for s in (0, 1)}; assert tri == {0: 24, 1: 48}, tri
def recipe(m):
    b = m.node_tree.nodes["Principled BSDF"].inputs
    return {"base": list(b["Base Color"].default_value), "rough": b["Roughness"].default_value, "metal": b["Metallic"].default_value,
            "emitColour": list(b["Emission Color"].default_value), "emitStrength": b["Emission Strength"].default_value}
assert recipe(src) == recipe(guide), (recipe(src), recipe(guide))
# export, exactly as build_haven.py 334-352
def RZ(p): return (p[1], -p[0], p[2])
ex = me.copy(); co = np.empty(len(ex.vertices) * 3, np.float32); ex.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
ex.vertices.foreach_set("co", np.stack([co[:, 1], -co[:, 0], co[:, 2]], 1).ravel()); ex.update()
tmp = bpy.data.objects.new(ON + "__x", ex); scn.collection.objects.link(tmp); kids = []
for sn, sk in part["sockets"].items():
    fr = RZ(sk["facingSite"]); yaw = math.atan2(fr[1], fr[0])
    e = bpy.data.objects.new(sn, None); e.empty_display_size = .5; scn.collection.objects.link(e); e.parent = tmp; e.location = RZ(np.asarray(sk["siteM"]) - np.asarray(part["pivotSiteM"]))
    e.rotation_euler = (0.0, 0.0, yaw); kids.append(e)
ob.name = ON + "__src"; tmp.name = ON
for x in scn.objects: x.select_set(False)
tmp.select_set(True)
for k in kids: k.select_set(True)
bpy.context.view_layer.objects.active = tmp; path = os.path.join(ST, "fbx", ON + ".fbx")
bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH", "EMPTY"}, axis_forward="-Y", axis_up="Z", global_scale=1, apply_unit_scale=True,
                         apply_scale_options="FBX_SCALE_UNITS", bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type="FACE", use_tspace=False,
                         add_leaf_bones=False, bake_anim=False, path_mode="AUTO")
for k in kids: bpy.data.objects.remove(k, do_unlink=True)
bpy.data.objects.remove(tmp, do_unlink=True); ob.name = ON
# review OBJ: same triangles and vertex lines as build_haven.py (fan per polygon, explicit corners), material runs marked
V = np.array([tuple(v.co) for v in me.vertices]); T, S = [], []
for p, m in zip(me.polygons, idx):
    vs = list(p.vertices)
    for i in range(1, len(vs) - 1): T.append([V[vs[0]], V[vs[i]], V[vs[i + 1]]]); S.append(int(m))
names = ["MI_AGP006_Berth07Green", "MI_AGP006_Berth07Guide"]; objp = os.path.join(ST, "obj", ON + ".obj")
with open(objp, "w", encoding="utf-8") as f:
    f.write("# %s - review mesh, site-local Blender metres (station165), explicit triangles, no further matrix; MAIN-175 slot patch: usemtl = FBX material slot\n" % ON)
    f.write("".join("v %.6f %.6f %.6f\n" % tuple(p) for t in T for p in t)); cur = None
    for i, s in enumerate(S):
        if s != cur: f.write("usemtl %s\n" % names[s]); cur = s
        f.write("f %d %d %d\n" % (3 * i + 1, 3 * i + 2, 3 * i + 3))
json.dump({"object": ON, "slots": [{"index": s, "name": names[s], "triangles": tri[s], "polygons": int((idx == s).sum())} for s in (0, 1)], "polygonMaterialIndex": idx.tolist(),
           "unchangedInBlend": ["vertex co", "loop vertex indices", "polygon loop_start / loop_total", "UVMap", "use_smooth", "object transform"], "recipeEqual": True},
          open(os.path.join(ST, "data", "slot-assignment.json"), "w", encoding="utf-8"), indent=1)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ST, "source", "ART-GP-006A_haven_near_marker-slot.blend"), compress=True, copy=True)
print("MARKER_SLOT_OK", tri, hashlib.sha256(open(path, "rb").read()).hexdigest())
