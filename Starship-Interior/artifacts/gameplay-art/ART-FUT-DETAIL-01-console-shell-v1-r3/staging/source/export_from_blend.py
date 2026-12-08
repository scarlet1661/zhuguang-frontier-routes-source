# ART-FUT-DETAIL-01 console-shell-v1-r3 (Claude): re-export B LOD0 / LOD1 from a saved .blend with the delivery settings (convert_meshes.py,
# smoothing 'EDGE'), to prove that the delivered FBX are exactly what the editable source exports. Opened read-only, never saved.
# Usage: blender --background --factory-startup <ConsoleShell_v1_r3.blend> --python export_from_blend.py -- <out dir>
import bpy, sys, os
OUT = sys.argv[sys.argv.index("--") + 1:][0]; os.makedirs(OUT, exist_ok=True); SC = bpy.context.scene
for nm in ("SM_ConsoleShell_B_LOD0", "SM_ConsoleShell_B_LOD1"):
    o = bpy.data.objects[nm]; keep = list(o.data.materials); o.data.materials.clear(); o.data.materials.append(bpy.data.materials["MI_ConsoleShell_B"])
    for x in list(SC.objects): x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, nm + ".fbx"), use_selection=True, object_types={'MESH'}, axis_forward='-Y', axis_up='Z', global_scale=1,
                             apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='EDGE',
                             use_tspace=True, add_leaf_bones=False, bake_anim=False, path_mode='AUTO')
    o.data.materials.clear(); [o.data.materials.append(m) for m in keep]
    print("EXPORTED", nm, len(o.data.polygons), flush=True)
print("EXPORT_FROM_BLEND_OK", bpy.data.filepath, flush=True)
