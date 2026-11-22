# K-01 P03 bay base candidate: write the private FBX from a geometry npz (part-local UE cm). Same writer as ART-OPT-01 sample-tensioner-p0 s7_fbx_bl.py:
# native-cm scene, UnitScaleFactor 1, axis_forward -Y, axis_up Z, so the file stores raw = (UE x, -UE y, UE z) cm about the part origin - the batch
# part convention (UE = raw_m x (100, -100, 100)) in cm. The y mirror reverses the winding, so triangles are written reversed (outward normals kept).
# Slots are named after the installed K-01 slots they reuse (npz SLOTS order). UVMap = UV0, SourceProjection = UV1 (source batch rules). Flat normals.
# Usage: run_bl.ps1 -Script p03_fbx_bl.py -ScriptArgs "<geom npz>|<out fbx>|<mesh name>"
import bpy, sys, os
import numpy as np
a = sys.argv[sys.argv.index("--") + 1:]; G = np.load(a[0]); OUT = a[1]; NAME = a[2]
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
V = G["V"] * [1.0, -1.0, 1.0]; F = G["F"][:, ::-1]
me = bpy.data.meshes.new(NAME); me.from_pydata([tuple(v) for v in V], [], [tuple(int(i) for i in f) for f in F]); me.update()
for nm, key in (("UVMap", "UV0"), ("SourceProjection", "UV1")):
    L = me.uv_layers.new(name=nm); L.data.foreach_set("uv", [float(c) for c in G[key][:, ::-1, :].ravel()])
used = sorted(set(int(m) for m in G["MAT"])); remap = {m: i for i, m in enumerate(used)}
for m in used:
    nm = str(G["SLOTS"][m]); mt = bpy.data.materials.get(nm) or bpy.data.materials.new(nm); me.materials.append(mt)
me.polygons.foreach_set("material_index", [remap[int(m)] for m in G["MAT"]]); me.polygons.foreach_set("use_smooth", [False] * len(F)); me.update()
ob = bpy.data.objects.new(NAME, me); SC.collection.objects.link(ob)
for o in SC.objects: o.select_set(o == ob)
bpy.context.view_layer.objects.active = ob
from io_scene_fbx import export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
os.makedirs(os.path.dirname(OUT), exist_ok=True)
bpy.ops.export_scene.fbx(filepath=OUT, use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS',
                         axis_forward='-Y', axis_up='Z', use_space_transform=True, bake_space_transform=False, object_types={'MESH'}, use_mesh_modifiers=True,
                         mesh_smooth_type='FACE', add_leaf_bones=False, bake_anim=False)
print("FBX_OK", OUT, len(F), [str(G["SLOTS"][m]) for m in used], flush=True)
