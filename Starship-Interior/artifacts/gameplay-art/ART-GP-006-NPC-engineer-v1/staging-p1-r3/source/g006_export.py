# ART-GP-006-NPC engineer v1 (Claude): FBX export from the source .blend - one skeletal mesh FBX per LOD (armature + that LOD, bind pose,
# no animation) and one armature-only FBX per clip (every frame baked, no simplification, no NLA, frames 0..N where N equals frame 0).
# Same axis settings as the accepted DETAIL static meshes (-Y forward / Z up). r2 (MAIN214 E214-01): the source must be native centimetres
# (scene unit scale 0.01, made by g006_cm.py) with an identity root bone, so the exporter applies no unit scale anywhere: FBX UnitScaleFactor 1,
# file values are cm (UE = file x (1, -1, 1)), and the root bone is written with translation 0 / rotation 0 / scale 1 in models and clips alike.
# Usage: blender -b Engineer_source.blend --python g006_export.py -- <fbx out dir>
import bpy, sys, os, json
import numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]; OUT = argv[0]; os.makedirs(OUT, exist_ok=True)
SC = bpy.context.scene; arm = bpy.data.objects["Armature"]
if abs(SC.unit_settings.scale_length - 0.01) > 1e-7: raise SystemExit("export refused: source is not native cm (run g006_cm.py)")
if not np.allclose(np.array(arm.data.bones["root"].matrix_local), np.eye(4), atol=1e-7): raise SystemExit("export refused: root bone rest is not identity")
if not np.allclose(np.array(arm.matrix_world), np.eye(4), atol=1e-9): raise SystemExit("export refused: armature object transform is not identity")
import io_scene_fbx.export_fbx_bin as fbx_export               # Blender's bundled exporter (the operator reuses this module object)
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0       # native-cm source: unit factor exactly 1 (stock code gives 100 x float32 0.01 = 0.99999998)
# FBX_SCALE_UNITS + apply_unit_scale with the unit factor fixed to 1.0 above: no scale on any object and UnitScaleFactor exactly 1 (cm).
# (apply_unit_scale=False or unit system NONE make the stock exporter assume metres and write UnitScaleFactor 100.)
COMMON = dict(use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z',
              use_space_transform=True, bake_space_transform=False, add_leaf_bones=False, primary_bone_axis='Y', secondary_bone_axis='X', use_armature_deform_only=False,
              armature_nodetype='NULL', path_mode='STRIP', embed_textures=False, use_custom_props=False)
def select(objs):
    for o in bpy.data.objects: o.select_set(False)
    for o in objs: o.hide_set(False); o.hide_viewport = False; o.select_set(True)
    bpy.context.view_layer.objects.active = arm
def rest():
    arm.animation_data_create(); arm.animation_data.action = None
    for pb in arm.pose.bones: pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0); pb.scale = (1, 1, 1)
    SC.frame_set(0)
done = []
for i in range(3):
    rest(); lod = bpy.data.objects["SK_Engineer_LOD%d" % i]; select([arm, lod]); p = os.path.join(OUT, "SK_Engineer_LOD%d.fbx" % i)
    bpy.ops.export_scene.fbx(filepath=p, object_types={'ARMATURE', 'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='EDGE', use_tspace=True, use_triangles=True,
                             bake_anim=False, **COMMON); done.append(p)
for clip in ("engineer_idle", "engineer_walk", "engineer_wait"):
    rest(); act = bpy.data.actions[clip]; arm.animation_data.action = act
    if hasattr(arm.animation_data, "action_slot") and act.slots: arm.animation_data.action_slot = act.slots[0]
    fr = act.frame_range; SC.frame_start, SC.frame_end = int(round(fr[0])), int(round(fr[1])); select([arm]); p = os.path.join(OUT, clip + ".fbx")
    bpy.ops.export_scene.fbx(filepath=p, object_types={'ARMATURE'}, bake_anim=True, bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False, bake_anim_use_all_actions=False,
                             bake_anim_force_startend_keying=True, bake_anim_step=1.0, bake_anim_simplify_factor=0.0, **COMMON); done.append(p)
rest(); print("G006_EXPORT_OK", done, flush=True)
