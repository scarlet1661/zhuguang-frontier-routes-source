# ART-GP-002 / 005B formal cargo labels (Claude), MAIN-163 contract revision 1: the two shared single-sided label quads.
#   SM_CargoLabel_P2  26 x 9 cm      SM_CargoLabel_P3  30 x 20 cm
# Mesh frame (contract meshFrame): normal +X, viewer's right -Y, up +Z, origin at the quad centre, scale 1, Unreal cm. No offset is
# baked in (Codex places the quad 1 mm out along the face normal), no back face, no thickness, NoCollision, one slot
# MI_CargoLabel_Graphic. Two triangles with a fixed diagonal. UV0: (0,0) = the label's top-left as the viewer sees it, (1,1) =
# bottom-right, in Unreal's top-left UV convention (stored V-up here; the FBX importer flips V); the atlas cell is chosen in the
# material (uv-table.json). Export: the same exporter settings and frame as the ART-GP-005 port pieces (raw FBX (x, -y, z) m = UE
# local), so Codex's existing import path applies. Also saves the editable .blend with the atlas on the preview material.
# Usage: blender -b --factory-startup --python build_label_quads.py -- <contract.json> <atlas png> <out staging dir>
import bpy, bmesh, sys, os, json
A = sys.argv[sys.argv.index("--") + 1:]; CONTRACT, ATLAS, ST = A[:3]
C = json.load(open(CONTRACT, encoding="utf-8")); os.makedirs(os.path.join(ST, "fbx"), exist_ok=True); os.makedirs(os.path.join(ST, "source"), exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); scn = bpy.context.scene
scn.unit_settings.system = "METRIC"; scn.unit_settings.scale_length = 1.0
mat = bpy.data.materials.new("MI_CargoLabel_Graphic"); mat.use_nodes = False   # export: a bare slot, so the FBX carries no texture reference
mat.use_backface_culling = True
def W(u_cm):                                                        # Unreal local cm (X, Y, Z) -> exported frame (m): raw FBX (x, -y, z) = UE / 100
    X, Y, Z = u_cm; return (X / 100.0, -Y / 100.0, Z / 100.0)
rows = {}
for kind in ("P2", "P3"):
    w, h = C["layouts"][kind]["size"]
    # viewer at +X looking toward -X: top-left is +Y (viewer's right is -Y)
    TL, TR, BR, BL = (0, w / 2, h / 2), (0, -w / 2, h / 2), (0, -w / 2, -h / 2), (0, w / 2, -h / 2)
    me = bpy.data.meshes.new("SM_CargoLabel_" + kind); bm = bmesh.new(); V = [bm.verts.new(W(p)) for p in (TL, BL, BR, TR)]
    faces = [bm.faces.new((V[0], V[1], V[2])), bm.faces.new((V[0], V[2], V[3]))]   # (TL, BL, BR), (TL, BR, TR): winding normal +X
    uvl = bm.loops.layers.uv.new("UVMap"); UV = {0: (0.0, 1.0), 1: (0.0, 0.0), 2: (1.0, 0.0), 3: (1.0, 1.0)}   # V-up: TL (0,1) -> UE (0,0)
    for f in faces:
        for l in f.loops: l[uvl].uv = UV[V.index(l.vert)]
    bm.normal_update(); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    for p in me.polygons: p.use_smooth = False
    o = bpy.data.objects.new(me.name, me); scn.collection.objects.link(o)
    for x in scn.objects: x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    path = os.path.join(ST, "fbx", me.name + ".fbx")
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={"MESH"}, axis_forward="-Y", axis_up="Z", global_scale=1, apply_unit_scale=True,
                             apply_scale_options="FBX_SCALE_UNITS", bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type="FACE", use_tspace=True,
                             add_leaf_bones=False, bake_anim=False, path_mode="STRIP")
    rows[kind] = {"mesh": me.name, "fbx": "fbx/%s.fbx" % me.name, "size_cm": [w, h], "triangles": len(me.polygons), "vertices": len(me.vertices),
                  "cornersUE_cm": {"topLeft": list(TL), "topRight": list(TR), "bottomRight": list(BR), "bottomLeft": list(BL)}}
    o.location = (0, 0.4 if kind == "P3" else 0, 0)                # keep both visible side by side in the source .blend only
mat.use_nodes = True; nt = mat.node_tree; bsdf = nt.nodes["Principled BSDF"]                 # source .blend only: atlas on the preview material
tex = nt.nodes.new("ShaderNodeTexImage"); tex.image = bpy.data.images.load(ATLAS); tex.image.colorspace_settings.name = "sRGB"; tex.interpolation = "Linear"
nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"]); bsdf.inputs["Roughness"].default_value = .62; bsdf.inputs["Metallic"].default_value = 0.0
json.dump(rows, open(os.path.join(ST, "data", "quads-build.json"), "w", encoding="utf-8"), indent=1)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ST, "source", "CargoLabels_quads.blend"), compress=True)
bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile(compress=True)
print("QUADS_OK", json.dumps(rows))
