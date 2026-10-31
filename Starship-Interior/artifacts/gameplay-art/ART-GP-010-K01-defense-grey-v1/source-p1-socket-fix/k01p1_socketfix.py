# ART-GP-010-P1-A socket fix (Claude, MAIN250): re-export SM_K01Def_barrels_LOD0.fbx from the frozen K01Def_P1A.blend with the two muzzle
# sockets turned 180 deg about their local Z. Codex's native import of the frozen file (Turret250) put both sockets at the right place but
# facing -X: the barrels mesh node carries the -Y-forward Lcl Rotation (0, 0, 180) and the importer leaves that turn on the socket rotation.
# The socket's own Rz(180) cancels it, so the native socket +X runs along the barrel. The mesh, its node transform and every other object
# stay as they are; the .blend is opened read-only and never saved. Export settings are the frozen P1 ones (k01p1_build.py).
# Usage: blender -b <frozen K01Def_P1A.blend> --python k01p1_socketfix.py -- <work dir>
import bpy, sys, os, json, math
argv = sys.argv[sys.argv.index('--') + 1:]; WORK = argv[0]
os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True)
SC = bpy.context.scene
mesh = bpy.data.objects['SM_K01Def_barrels_LOD0']
socks = [bpy.data.objects['SOCKET_muzzle_l'], bpy.data.objects['SOCKET_muzzle_r']]
rep = {'before': {}, 'after': {}}
for e in socks:
    if e.parent is not mesh or e.type != 'EMPTY':
        raise RuntimeError('%s is not an empty parented to %s' % (e.name, mesh.name))
    rep['before'][e.name] = {'location': list(e.location), 'rotationEulerDeg': [math.degrees(a) for a in e.rotation_euler], 'scale': list(e.scale)}
    e.rotation_mode = 'XYZ'; e.rotation_euler = (0.0, 0.0, math.pi)                # the only change
    rep['after'][e.name] = {'location': list(e.location), 'rotationEulerDeg': [math.degrees(a) for a in e.rotation_euler], 'scale': list(e.scale)}
rep['mesh'] = {'name': mesh.name, 'location': list(mesh.location), 'rotationEulerDeg': [math.degrees(a) for a in mesh.rotation_euler], 'scale': list(mesh.scale),
               'vertices': len(mesh.data.vertices), 'polygons': len(mesh.data.polygons), 'materials': [m.name for m in mesh.data.materials]}
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0             # native-cm scene: UnitScaleFactor exactly 1 (as P0 / P1)
for x in SC.objects:
    x.select_set(False)
for o in [mesh] + socks:
    o.hide_set(False); o.select_set(True)
bpy.context.view_layer.objects.active = mesh
bpy.ops.export_scene.fbx(filepath=os.path.join(WORK, 'fbx', 'SM_K01Def_barrels_LOD0.fbx'), use_selection=True, use_active_collection=False,
                         object_types={'MESH', 'EMPTY'}, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y',
                         axis_up='Z', use_space_transform=True, bake_space_transform=False, use_mesh_modifiers=False, mesh_smooth_type='EDGE', use_tspace=False,
                         use_triangles=True, use_custom_props=False, add_leaf_bones=False, bake_anim=False, path_mode='STRIP', embed_textures=False)
json.dump(rep, open(os.path.join(WORK, 'socketfix-export.json'), 'w', encoding='utf-8'), indent=1)
print('K01P1_SOCKETFIX_OK', json.dumps(rep['after']), flush=True)
