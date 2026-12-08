# ART-GP-006D r3 (Claude, MAIN-181): vertex-colour PROBE for measuring what the engine actually reads from the terrain's "Col" layer.
# 4 rows (R only, G only, B only, grey R = G = B) x 11 columns of 1 x 1 m quads, column k carrying the linear value k / 10; every quad has
# its own 4 vertices so no value is interpolated across quads. Exported exactly like the terrain chunks (float colour layer "Col", linear,
# ByPolygonVertex; exact quarter turn, UnitScaleFactor 100). The expected values - float as written, and the 8-bit value an importer
# would store if it keeps linear or if it sRGB-encodes - go to data/vc-probe-expected.json. Not a game piece; no collision.
# Usage: blender -b --factory-startup --python build_vc_probe.py -- <staging dir>
import bpy, sys, os, json
import numpy as np
ST = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
for d in ("fbx", "obj", "source", "data"): os.makedirs(os.path.join(ST, d), exist_ok=True)
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
ROWS = [("R", (1, 0, 0)), ("G", (0, 1, 0)), ("B", (0, 0, 1)), ("Grey", (1, 1, 1))]
V, F, C, Q = [], [], [], []
for r, (name, m) in enumerate(ROWS):
    for k in range(11):
        x0, y0 = k * 1.2 - 6.0, (1.5 - r) * 1.2; b = len(V); val = k / 10.0
        V += [(x0, y0, 0), (x0 + 1, y0, 0), (x0 + 1, y0 + 1, 0), (x0, y0 + 1, 0)]; F.append((b, b + 1, b + 2, b + 3))
        C += [(m[0] * val, m[1] * val, m[2] * val, 1.0)] * 4; Q.append({"row": name, "column": k, "polygon": len(F) - 1, "centreLocalM": [x0 + .5, y0 + .5, 0], "linear": [m[0] * val, m[1] * val, m[2] * val]})
me = bpy.data.meshes.new("SM_QH_VertexColourProbe"); me.from_pydata(V, [], F)
ma = bpy.data.materials.new("M_QH_VertexColourProbe"); ma.use_nodes = True; nt = ma.node_tree; at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "Col"
nt.links.new(at.outputs["Color"], nt.nodes["Principled BSDF"].inputs["Base Color"]); me.materials.append(ma)
Vw = np.asarray(V); loops = np.array([i for f in F for i in f]); me.uv_layers.new(name="UVMap").data.foreach_set("uv", ((Vw[loops][:, :2] + (7, 3)) / 10.0).astype(np.float32).ravel())
me.color_attributes.new("Col", "FLOAT_COLOR", "POINT").data.foreach_set("color", np.asarray(C, np.float32).ravel()); me.validate()
ob = bpy.data.objects.new("SM_QH_VertexColourProbe", me); bpy.context.scene.collection.objects.link(ob)
ex = me.copy(); co = np.empty(len(ex.vertices) * 3, np.float32); ex.vertices.foreach_get("co", co); co = co.reshape(-1, 3); ex.vertices.foreach_set("co", np.stack([co[:, 1], -co[:, 0], co[:, 2]], 1).ravel()); ex.update()
tmp = bpy.data.objects.new("x", ex); bpy.context.scene.collection.objects.link(tmp); ob.name = "SM_QH_VertexColourProbe__src"; tmp.name = "SM_QH_VertexColourProbe"
for o in bpy.context.scene.objects: o.select_set(False)
tmp.select_set(True); bpy.context.view_layer.objects.active = tmp
bpy.ops.export_scene.fbx(filepath=os.path.join(ST, "fbx", "SM_QH_VertexColourProbe.fbx"), use_selection=True, object_types={"MESH"}, axis_forward="-Y", axis_up="Z", global_scale=1, apply_unit_scale=True,
                         apply_scale_options="FBX_SCALE_UNITS", bake_space_transform=False, mesh_smooth_type="FACE", use_tspace=False, colors_type="LINEAR", add_leaf_bones=False, bake_anim=False, path_mode="STRIP")
bpy.data.objects.remove(tmp, do_unlink=True); ob.name = "SM_QH_VertexColourProbe"
with open(os.path.join(ST, "obj", "SM_QH_VertexColourProbe.obj"), "w", encoding="utf-8") as f:
    f.write("# SM_QH_VertexColourProbe - local metres, triangulated; vertex colours are in the FBX only\n"); f.write("".join("v %.6f %.6f %.6f\n" % p for p in V))
    f.write("".join("f %d %d %d\nf %d %d %d\n" % (a + 1, b + 1, c + 1, a + 1, c + 1, d + 1) for a, b, c, d in F))
def srgb(x): return 12.92 * x if x <= .0031308 else 1.055 * x ** (1 / 2.4) - .055
exp = [{"linear": round(k / 10, 2), "float32AsWritten": float(np.float32(k / 10)), "byteIfLinearKept": int(round(k / 10 * 255)), "byteIfSRGBEncoded": int(round(srgb(k / 10) * 255)),
        "materialReadsIfLinearKept": round(k / 10, 4), "materialReadsIfSRGBEncodedAndNotDecoded": round(srgb(k / 10), 4)} for k in range(11)]
json.dump({"mesh": "SM_QH_VertexColourProbe", "layout": "4 rows (R, G, B, grey) x 11 columns, quad (row, k) carries k / 10 in its channel(s); quads 1 x 1 m, 0.2 m gaps, every quad its own vertices",
           "howToRead": "import the FBX with the terrain's settings, read the static mesh colour buffer (FColor) or output VertexColor to an unlit debug material; column k = 5 decides it: 128 / 0.5 -> linear kept (use the value directly), 188 / 0.735 -> sRGB-encoded (decode with the exact sRGB curve, not a blind pow 2.2 if the engine path differs)",
           "quads": Q, "expectedPerColumn": exp}, open(os.path.join(ST, "data", "vc-probe-expected.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ST, "source", "ART-GP-006D_vc_probe.blend"), compress=True)
print("VC_PROBE_OK", len(V), len(F))
