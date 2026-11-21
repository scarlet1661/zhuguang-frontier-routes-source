# 红隼货舱收紧扣样件: write the private sample FBX from the geometry npz (prototype-local UE cm of supplies_S1_secured).
# Frame: native-cm scene (scale_length 0.01), UnitScaleFactor exactly 1 (K-01 P1 / GP-011 convention), axis_forward -Y, axis_up Z, so the file
# stores raw = (UE x, -UE y, UE z) cm - the RuntimeCargo raw convention (UE = raw * (1, -1, 1) here in cm; batch FBX store the same axes in m).
# The y mirror reverses the winding, so triangles are written reversed to keep outward normals. Three material slots, named after the
# RuntimeCargo slots they reuse: 0 cmat_0004 (webbing; the per-actor MAIN384 strap MID), 1 cmat_0000 (steel), 2 cmat_0001 (dark plate).
# UV0 = per-face 0..1, UV1 = metres projection (SourceProjection role, as the runtime cargo parts). Flat face normals.
# Usage: blender -b --python s7_fbx_bl.py -- <geom npz> <out fbx>
import bpy, sys, os
import numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; G = np.load(a[0]); OUT = a[1]
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
V = G["V"] * [1.0, -1.0, 1.0]; F = G["F"][:, ::-1]
me = bpy.data.meshes.new("SM_CargoS1_StrapTensioner_Sample"); me.from_pydata([tuple(v) for v in V], [], [tuple(int(i) for i in f) for f in F]); me.update()
for nm, key in (("UVMap", "UV0"), ("SourceProjection", "UV1")):
    L = me.uv_layers.new(name=nm); L.data.foreach_set("uv", [float(c) for c in G[key][:, ::-1, :].ravel()])
for nm in ("cmat_0004", "cmat_0000", "cmat_0001"):
    m = bpy.data.materials.get(nm) or bpy.data.materials.new(nm); me.materials.append(m)
me.polygons.foreach_set("material_index", [int(m) for m in G["MAT"]]); me.polygons.foreach_set("use_smooth", [False] * len(F)); me.update()
ob = bpy.data.objects.new("SM_CargoS1_StrapTensioner_Sample", me); SC.collection.objects.link(ob)
for o in SC.objects: o.select_set(o == ob)
bpy.context.view_layer.objects.active = ob
from io_scene_fbx import export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.export_scene.fbx(filepath=OUT, use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS',
                         axis_forward='-Y', axis_up='Z', use_space_transform=True, bake_space_transform=False, object_types={'MESH'}, use_mesh_modifiers=True,
                         mesh_smooth_type='FACE', add_leaf_bones=False, bake_anim=False)
print("FBX_OK", OUT, len(F), flush=True)
