# ART-GP-006-ROBOT P0 (Claude): FBX of the recommended greybox A, two candidate drive forms for Codex to choose from (bind pose = stowed,
# no animation; the demonstration actions stay in Robot_source.blend):
#   SK_RobotA_Greybox.fbx  skeletal: Armature (21 bones) + one rigid-skinned mesh (every vertex weight 1.0 on one bone)
#   SM_RobotA_Parts.fbx    split parts: one mesh node per bone ('SM_RobotA_<bone>', pivot = joint pivot = bone head, axes = world axes),
#                          parented in the bone hierarchy (empty node where a bone carries no geometry), for a rigid component hierarchy
# Same settings as the accepted engineer r3 export: native cm source (scene unit scale 0.01), identity root bone and armature object,
# exporter unit factor patched to exactly 1.0, -Y forward / Z up, triangulated, no leaf bones. Also writes reports/rig.json (bones,
# pivots, axes, demo ranges, drive relations, actions).
# Usage: blender -b Robot_source.blend --python r006_export.py -- <fbx out dir> <reports dir>
import bpy, bmesh, sys, os, json, math
import numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]; OUT, REP = argv[0], argv[1]; os.makedirs(OUT, exist_ok=True); os.makedirs(REP, exist_ok=True)
SC = bpy.context.scene; arm = bpy.data.objects['Armature']; ob = bpy.data.objects['SK_RobotA_Greybox']
META = json.loads(bpy.data.texts['r006_parts.json'].as_string())
if abs(SC.unit_settings.scale_length - 0.01) > 1e-7: raise SystemExit('export refused: source is not native cm')
if not np.allclose(np.array(arm.data.bones['root'].matrix_local), np.eye(4), atol=1e-7): raise SystemExit('export refused: root bone rest is not identity')
if not np.allclose(np.array(arm.matrix_world), np.eye(4), atol=1e-9): raise SystemExit('export refused: armature object transform is not identity')
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
arm.animation_data_create(); arm.animation_data.action = None
for pb in arm.pose.bones:
    pb.matrix_basis.identity()
SC.frame_set(0)
KW = dict(use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z',
          use_space_transform=True, bake_space_transform=False, add_leaf_bones=False, primary_bone_axis='Y', secondary_bone_axis='X', use_armature_deform_only=False,
          armature_nodetype='NULL', path_mode='STRIP', embed_textures=False, use_custom_props=False, use_mesh_modifiers=False, mesh_smooth_type='FACE', use_tspace=False,
          use_triangles=True, bake_anim=False, colors_type='SRGB')


def select_only(objs):
    for o in bpy.data.objects:
        o.select_set(False)
    for o in objs:
        o.hide_set(False); o.hide_viewport = False; o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]


select_only([arm, ob])
p1 = os.path.join(OUT, 'SK_RobotA_Greybox.fbx')
bpy.ops.export_scene.fbx(filepath=p1, object_types={'ARMATURE', 'MESH'}, **KW)
# split parts: faces grouped by their (single) bone, vertices re-centred on the bone head
me = ob.data; vg = {g.index: g.name for g in ob.vertex_groups}
vbone = [vg[max(v.groups, key=lambda g: g.weight).group] for v in me.vertices]
zone = [a.value for a in me.attributes['zone'].data]
col = bpy.data.collections.new('R006_Parts'); SC.collection.children.link(col)
nodes = {}
for b in arm.data.bones:                                                  # parents come before children in bones order
    faces = [p for p in me.polygons if vbone[p.vertices[0]] == b.name]
    head = b.head_local.copy()
    if faces:
        bm = bmesh.new(); vmap = {}
        zl = bm.faces.layers.int.new('zone')
        for p in faces:
            vs = []
            for vi in p.vertices:
                if vi not in vmap:
                    vmap[vi] = bm.verts.new(me.vertices[vi].co - head)
                vs.append(vmap[vi])
            f = bm.faces.new(vs); f.material_index = p.material_index; f[zl] = zone[p.index]
        m = bpy.data.meshes.new('SM_RobotA_' + b.name); bm.to_mesh(m); bm.free()
        for mat in me.materials:
            m.materials.append(mat)
        for poly in m.polygons:
            poly.use_smooth = False
        o = bpy.data.objects.new('SM_RobotA_' + b.name, m)
    else:
        o = bpy.data.objects.new('SM_RobotA_' + b.name, None); o.empty_display_size = 4
    col.objects.link(o)
    if b.parent:
        o.parent = nodes[b.parent.name]; o.location = head - b.parent.head_local
    else:
        o.location = head
    nodes[b.name] = o
bpy.context.view_layer.update()
select_only(list(nodes.values()))
p2 = os.path.join(OUT, 'SM_RobotA_Parts.fbx')
bpy.ops.export_scene.fbx(filepath=p2, object_types={'MESH', 'EMPTY'}, **KW)
# rig / drive description
A = META['A']
rig = {'object': 'SK_RobotA_Greybox', 'units': 'UE cm; x forward, y right, z up; origin = centre of the support area on the floor (bind pose = stowed)',
       'bones': META['rigs']['SK_RobotA_Greybox'],
       'partsFbx': {'naming': 'SM_RobotA_<bone>', 'pivot': 'bone head = joint pivot', 'axes': 'world axes (no rest rotation)', 'emptyNodes': [b.name for b in arm.data.bones if b.name not in {vb for vb in vbone}]},
       'drive': {'wheelRadiusCm': A['wheelRadiusCm'], 'wheelRevolutionSAtRefSpeed': A['wheelRevolutionS'], 'refSpeedCmS': META['speedRefCmS'],
                 'steerAxesCmUE': A['steerAxesCm'], 'contactRadiusCm': A['contactRadiusCm'],
                 'relations': ['wheel_* spin (deg/s) = speed (cm/s) / wheelRadiusCm x 57.2958, in the steered heading',
                               'forward / backward: steer_* = 0',
                               'sideways (yield step): steer_* = +90 (left) or -90 (right); body heading unchanged',
                               'turn in place: steer fl -45 / fr +45 / bl +45 / br -45, wheel speed = yaw rate (rad/s) x contactRadiusCm; fl / bl roll backward for a left turn',
                               'any 45-degree heading of the existing 40 cm grid planner: steer_* = heading - body yaw (no body turn needed)',
                               'work: mast_1 0..16, mast_2 0..10.6 cm, sensor_tilt toward the target, drawer_* 0..16 cm, arm along a straight wrist path (r006_model.py a_arm)']},
       'actions': {a.name: {'frames': int(round(a.frame_range[1] - a.frame_range[0])) + 1, 'fps': META['fps']} for a in bpy.data.actions if a.name.startswith('A_')},
       'note': 'candidate interface: bone names, axes and ranges are frozen only after Codex confirms P0'}
json.dump(rig, open(os.path.join(REP, 'rig.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('R006_EXPORT_OK', p1, p2, len(nodes), flush=True)
