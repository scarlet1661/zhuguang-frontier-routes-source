# ART-K01-04 (Claude, MAIN604): FBX export of the assembled candidate meshes of k4_parts.py and the editable .blend. Blender background.
# One FBX per part and LOD. Inside every file the model keeps the SOURCE node name (the part id, as in the batch FBX) and the SOURCE slot
# name (mat_0005 / mat_0229); pivot at the ship origin like the source parts (origin 0, 0, 0), same axes and units as every earlier K-01
# export (identical exporter settings to DETAIL-03 / pump / tools). No new material, texture or collision; the slot material in the
# .blend is a plain placeholder that only carries the slot name.
# Usage: blender --background --factory-startup --python k4_export.py -- <cand dir with *_lod?.npz> <out dir> <group: main|return>
import bpy, sys, os, json
import numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]; CAND, OUT, GROUP = argv[:3]; os.makedirs(os.path.join(OUT, "fbx"), exist_ok=True); os.makedirs(os.path.join(OUT, "blend"), exist_ok=True)
SC = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
MATS = {}
def slot(name):
    if name not in MATS: MATS[name] = bpy.data.materials.new(name)
    return MATS[name]
def coll(name):
    c = bpy.data.collections.get(name)
    if not c: c = bpy.data.collections.new(name); SC.collection.children.link(c)
    return c
REP = {"group": GROUP, "files": {}}; OBJ = []
for lod in range(3):
    z = np.load(os.path.join(CAND, "%s_lod%d.npz" % (GROUP, lod))); meta = json.loads(str(z["meta"]))
    for k, m in enumerate(meta):
        V = z["v%d" % k]; N = z["n%d" % k].reshape(-1, 3); U0 = z["uv0_%d" % k].reshape(-1, 2); U1 = z["uv1_%d" % k].reshape(-1, 2); nt = len(V) // 3
        me = bpy.data.meshes.new("%s_LOD%d" % (m["id"], lod)); me.from_pydata([tuple(float(c) for c in v) for v in V], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(nt)]); me.update()
        assert len(me.loops) == len(N) == len(U0) and all(me.loops[i].vertex_index == i for i in range(0, len(me.loops), 997)), m["id"]
        me.polygons.foreach_set("use_smooth", [True] * nt); me.normals_split_custom_set([tuple(float(c) for c in n) for n in N])
        a = me.uv_layers.new(name="UVMap"); a.data.foreach_set("uv", U0.astype(np.float32).ravel()); b = me.uv_layers.new(name="SourceProjection"); b.data.foreach_set("uv", U1.astype(np.float32).ravel())
        me.uv_layers["UVMap"].active = True; me.uv_layers["UVMap"].active_render = True; me.materials.append(slot(m["slot"]))
        me.attributes.new("source_triangle", 'INT', 'FACE').data.foreach_set("value", z["src_%d" % k].astype(np.int32))
        o = bpy.data.objects.new(me.name, me); coll("%s_LOD%d" % (GROUP.upper(), lod)).objects.link(o); OBJ.append((o, m["id"], lod, m))
def export(o, node, path):
    keep = o.name; o.name = node                              # the model inside the file carries the source node name
    assert o.name == node, (o.name, node)
    for x in list(SC.objects): x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, axis_forward='-Y', axis_up='Z', global_scale=1, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='EDGE', use_tspace=True,
                             add_leaf_bones=False, bake_anim=False, path_mode='AUTO')
    o.name = keep
for o, pid, lod, m in OBJ:
    f = "fbx/%s_LOD%d.fbx" % (pid, lod); export(o, pid, os.path.join(OUT, *f.split("/"))); REP["files"][f] = {"part": pid, "lod": lod, "node": pid, "slot": m["slot"], "triangles": m["triangles"], "sourceTrianglesKept": m["sourceTriangles"]}; print("EXPORTED", f, m["triangles"], flush=True)
for l in (1, 2): bpy.data.collections["%s_LOD%d" % (GROUP.upper(), l)].hide_render = True
bname = "K0104_%s.blend" % ("LeftLiner" if GROUP == "main" else "ConsoleReturn"); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "blend", bname), compress=True); REP["blend"] = "blend/" + bname
json.dump(REP, open(os.path.join(OUT, "export-report.json"), "w"), indent=1); print("K4_EXPORT_OK", GROUP, len(OBJ))
