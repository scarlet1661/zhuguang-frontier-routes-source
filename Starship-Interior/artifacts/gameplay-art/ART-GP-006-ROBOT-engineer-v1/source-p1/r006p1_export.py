# ART-GP-006-ROBOT P1 (Claude): FBX and interface files of the P1 production candidate.
#   fbx/SK_RobotA_LOD0.fbx, _LOD1.fbx, _LOD2.fbx   Armature (the frozen 21 bones, bind = ready_idle) + one rigid-skinned mesh each, two material
#                                                  slots, one UV map; no animation, no physics, no collision, no root motion
#   fbx/diagnostic/SK_RobotA_DemoClips.fbx         armature-only takes of the demonstration actions (clearly diagnostic: the runtime drives the
#                                                  joints procedurally from F and the actual displacement; see motion.json)
#   rig.json      bones, pivots, joint axes (E236-01: axisUEPseudoVector = (-bx, by, -bz) of the Blender axis, i.e. (0, +1, 0) for the eight
#                 +Y joints), drive relations, fold mapping
#   motion.json   procedural contract: F mapping, rates, scan capture, wheel clock from actual displacement incl. body yaw, freeze rules
#   materials.json  two slots, zones, the texture set with relative paths, colour spaces, ORM packing, DirectX normal convention
# Same exporter settings as P0-fold (native cm, unit factor patched to 1.0, -Y forward / Z up, triangulated, no leaf bones).
# Usage: blender -b Robot_P1_source.blend --python r006p1_export.py -- <fbx dir> <out dir for json>
import bpy, sys, os, json, math
import numpy as np
argv = sys.argv[sys.argv.index('--') + 1:]; OUT, REP = argv[0], argv[1]
os.makedirs(os.path.join(OUT, 'diagnostic'), exist_ok=True); os.makedirs(REP, exist_ok=True)
SC = bpy.context.scene; arm = bpy.data.objects['Armature']
META = json.loads(bpy.data.texts['r006p1_meta.json'].as_string())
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
          use_triangles=True, colors_type='NONE', prioritize_active_color=False)


def select_only(objs):
    for o in bpy.data.objects:
        o.select_set(False)
    for o in objs:
        o.hide_set(False); o.hide_viewport = False; o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]


for l in range(3):
    ob = bpy.data.objects['SK_RobotA_LOD%d' % l]
    select_only([arm, ob])
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, 'SK_RobotA_LOD%d.fbx' % l), object_types={'ARMATURE', 'MESH'}, bake_anim=False, **KW)
select_only([arm])
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, 'diagnostic', 'SK_RobotA_DemoClips.fbx'), object_types={'ARMATURE'}, bake_anim=True,
                         bake_anim_use_all_bones=True, bake_anim_use_nla_strips=False, bake_anim_use_all_actions=True, bake_anim_force_startend_keying=True,
                         bake_anim_step=1.0, bake_anim_simplify_factor=0.0, **KW)
arm.animation_data.action = None
for pb in arm.pose.bones:
    pb.matrix_basis.identity()


def pseudo_ue(b):
    """E236-01: a rotation axis is a pseudo-vector; under UE = (x, -y, z) the same physical rotation is about (-bx, by, -bz) by the same angle"""
    return [-b[0] + 0.0, b[1] + 0.0, -b[2] + 0.0]


bones = []
for b in META['rig']:
    e = {k: v for k, v in b.items() if k != 'axisUE'}
    if b.get('axisUE'):
        a = b['axisUE']                                                    # the frozen table stores the point-mapped axis (x, -y, z)
        bl = [a[0], -a[1] + 0.0, a[2]]
        e['axisBlenderWorld'] = bl
        e['axisUEPseudoVector'] = pseudo_ue(bl) if b['joint'] == 'rot' else None
        e['axisUEPointMappedOppositeAngle'] = [bl[0], -bl[1] + 0.0, bl[2]] if b['joint'] == 'rot' else None
        e['slideDirectionUE'] = [bl[0], -bl[1] + 0.0, bl[2]] if b['joint'] == 'slide' else None
    bones.append(e)
A = META['A']
rig = {'object': 'SK_RobotA_LOD0 / LOD1 / LOD2 (one Skeleton)', 'units': 'UE cm; x forward, y right, z up; origin = centre of the support area on the floor (bind pose = ready_idle)',
       'bones': bones,
       'correction': {'E236-01': 'axisUEPseudoVector of wheel_fl / fr / bl / br, sensor_tilt, arm_upper / fore / tool is (0, +1, 0): the pseudo-vector formula is '
                                 'applied to the Blender axis, not to the point-mapped axis. reports/rig-signed.json carries the measured +30 deg endpoints and '
                                 'r006p1_check.py rotates them about this axis (and fails the old (0, -1, 0)).'},
       'signConvention': 'joint values are authoring values: right-hand rotation about axisBlenderWorld (Blender +Y = robot LEFT). In UE the same rotation is about '
                         'axisUEPseudoVector by the same angle, or about axisUEPointMappedOppositeAngle by the opposite angle. Use quaternions, not Rotator labels.',
       'binding': 'frozen MAIN236: 21 bones, names, parents, bind positions / orientations / scale and root unchanged; rigid one-bone weights; no corrective bones',
       'drive': {'wheelRadiusCm': A['wheelRadiusCm'], 'refSpeedCmS': META['speedRefCmS'], 'straightOmegaRadS': round(META['speedRefCmS'] / A['wheelRadiusCm'], 4),
                 'steerAxesCmUE': A['steerAxesCm'], 'contactRadiusCm': A['contactRadiusCm']},
       'fold': META['fold'],
       'actions': {a.name: {'frames': int(round(a.frame_range[1] - a.frame_range[0])) + 1, 'fps': META['fps']} for a in bpy.data.actions if a.name.startswith('A_')},
       'note': 'P1 production candidate for Codex review; unrealVerified / gpuVerified / installed false'}
json.dump(rig, open(os.path.join(REP, 'rig.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
motion = {
    'schema': 'robotA-motion/1',
    'states': {'parked_folded': 'F = 1', 'deploying': 'F decreasing', 'ready_idle': 'F = 0', 'moving': 'F = 0, wheels from displacement', 'waiting': 'F = 0, scan',
               'stowing': 'F increasing'},
    'fold': {'scalar': 'F in [0, 1]', 'rateS': 0.5, 'deployS': 2.0, 'stowS': 2.0, 'smooth': 's(x) = c^2 (3 - 2 c), c = clamp(x, 0, 1)',
             'mast_1': {'axisUE': [0, 0, 1], 'cm': '-34.5 * s((F - 0.15) / 0.70)'},
             'steer': {'authoringDeg': META['fold']['parkedStanceDeg'], 'value': 'authoringDeg * s((F - 0.8) / 0.2)', 'ueYaw': 'opposite of the authoring degrees'},
             'scan': 'entry pan / tilt captured once when F leaves 0; value = entry * (1 - s(F / 0.2)); a reversal keeps the entry; free scan resumes from the '
                     'entry when F is back at 0',
             'unchanged': ['root', 'chassis', 'trunk', 'drawer_1..3 (0)', 'mast_2 (0)', 'arm_upper / fore / tool (0, in the bay)', 'wheel roll (held, never reset)'],
             'stopReverse': 'stop = hold F; reverse = change the sign of dF/dt from the current F; no clip restart, no jump'},
    'wheels': {'radiusCm': A['wheelRadiusCm'], 'refSpeedCmS': META['speedRefCmS'],
               'clock': 'per frame from the actual successful displacement of the pawn (not a timer): delta_deg = degrees((dx_forward - dyaw_rad * y_contact_ue) / R), '
                        'dx_forward = displacement along the body forward this frame, dyaw = UE yaw change (positive turns +X toward +Y), y_contact_ue = -13 left / +13 right',
               'sign': 'positive authoring angle rolls the wheel forward (about axisUEPseudoVector (0, +1, 0) in UE)',
               'stopped': 'no displacement -> no spin (blocked, waiting, paused)', 'fold': 'accumulated angle held through stow / deploy',
               'steerNow': 'the current mover yaws the body to Travel, so steer stays 0 outside the fold; general per-wheel steering is in rig-signed.json'},
    'freeze': 'pause / terminal / report / save failure / read-only freeze F, scan and wheel roll; load / teleport resets the displacement baseline and starts from a '
              'safe pose without replaying a deploy',
    'rootMotion': False,
    'clips': {'A_P1_sequence': 'demo: parked -> deploy -> ready -> move 150 cm -> wait -> move 60 cm, blocked stop -> resume 40 cm -> ready -> stow -> parked',
              'A_fold_cycle': 'demo: deploy 2 s, ready 2 s, stow 2 s (wheel phase held at 123 deg)', 'A_fold_interrupt': 'demo: deploy stopped at 0.45 and reversed, '
              'full deploy, stow stopped at 0.4 and redeployed (rate 0.5 / s, wheel phase held)', 'A_move': '1.6 s loop at 47.89 cm/s (one wheel revolution)',
              'A_wait': '6 s scan loop', 'A_work': 'arm / drawer / mast mechanism candidate only (not enabled by default, no contact)', 'A_ready': 'bind', 'A_folded': 'F = 1'},
    'demoClipsFbx': 'fbx/diagnostic/SK_RobotA_DemoClips.fbx (diagnostic takes; not the runtime contract)'}
json.dump(motion, open(os.path.join(REP, 'motion.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
mats = {'slots': {'M_RobotA_Shell': {'index': 0, 'zones': ['coated', 'bare metal', 'ID colour']}, 'M_RobotA_Dark': {'index': 1, 'zones': ['rubber', 'sensor glass']}},
        'shading': 'opaque, single sided, default lit; both slots sample the same texture set (separate slots only so the dark parts can take their own '
                   'specular / emissive tweaks)',
        'textures': {'BaseColor': {'path': 'textures/T_RobotA_BaseColor.png', 'sRGB': True, 'channels': 'RGB'},
                     'Normal': {'path': 'textures/T_RobotA_Normal.png', 'sRGB': False, 'convention': 'DirectX (green = -dH/dv, Unreal default)', 'compression': 'Normalmap'},
                     'ORM': {'path': 'textures/T_RobotA_ORM.png', 'sRGB': False, 'channels': {'R': 'ambient occlusion', 'G': 'roughness', 'B': 'metallic'},
                             'compression': 'Masks'}},
        'size': META['textureSize'], 'uv': 'UVMap (channel 0), one atlas for LOD0 / LOD1 / LOD2', 'texelPerCm': META['texelPerCm'], 'tangents': 'MikkTSpace (import-time)',
        'fbxTexturePaths': 'none embedded; the FBX carries only the two material names'}
json.dump(mats, open(os.path.join(REP, 'materials.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('R006P1_EXPORT_OK', sorted(os.listdir(OUT)), flush=True)
