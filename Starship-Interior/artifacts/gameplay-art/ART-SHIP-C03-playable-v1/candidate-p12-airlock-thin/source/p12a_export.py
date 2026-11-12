# ART-SHIP-C03 candidate-p12-airlock-thin (Claude, copy of the frozen P12 p12_export.py): Blender step - export the two fixture meshes and save an editable .blend with the placed
# instances (preview only). Meshes are authored in local UE cm, so they go to the build frame (x, -y, z) with their faces reversed (as every
# UE-authored C-03 piece); export as all C-03 parts: axis_forward -Y, axis_up Z, unit scale 1. Two box-projected UV channels in metres (the
# installed M_Industrial family reads the second), no texture, no collision, no LOD. Slots: 0 'mat_0004' (housing, grey-white installed),
# 1 'C03_FixtureLens' (lens, engineering-owned emission). Usage: run_bl.ps1 -Script p12a_export.py -ScriptArgs "<work>"
import bpy, bmesh, sys, os, json
import numpy as np
from mathutils import Matrix
WORK = sys.argv[sys.argv.index('--') + 1:][0]; FX = json.load(open(os.path.join(WORK, 'fixtures.json'), encoding='utf-8')); INS = json.load(open(os.path.join(WORK, 'instances.json'), encoding='utf-8'))
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
MAT = {}
for nm, rgb in (('mat_0004', (0.33, 0.38, 0.35)), ('C03_FixtureLens', (0.9, 0.9, 0.85))):
    m = bpy.data.materials.new(nm); m.use_nodes = True; m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*rgb, 1); MAT[nm] = m
OBJ = {}
for name, d in FX['meshes'].items():
    V = [(x, -y, z) for x, y, z in d['V']]; F = [f[::-1] for f in d['F']]                 # build frame + reversed winding
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update(); me.materials.append(MAT['mat_0004']); me.materials.append(MAT['C03_FixtureLens'])
    for p, s in zip(me.polygons, d['slot']): p.material_index = s; p.use_smooth = False
    for uvn in ('UVMap', 'UV1'):
        uv = me.uv_layers.new(name=uvn)
        for p in me.polygons:
            n = p.normal; ax = max(range(3), key=lambda i: abs(n[i]))
            for li in p.loop_indices: co = me.vertices[me.loops[li].vertex_index].co; pr = [(co[1], co[2]), (co[0], co[2]), (co[0], co[1])][ax]; uv.data[li].uv = (pr[0] / 100.0, pr[1] / 100.0)
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); OBJ[name] = ob
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
os.makedirs(os.path.join(WORK, 'fbx'), exist_ok=True)
for name, ob in OBJ.items():
    for o in bpy.data.objects: o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(WORK, 'fbx', name + '.fbx'), use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z',
                             use_space_transform=True, bake_space_transform=False, object_types={'MESH'}, use_mesh_modifiers=True, mesh_smooth_type='OFF', add_leaf_bones=False, bake_anim=False, path_mode='STRIP')
col = bpy.data.collections.new('C03_fixture_instances_preview'); SC.collection.children.link(col); MIR = np.diag([1.0, -1.0, 1.0])
for i in INS['instances']:
    R = np.array(i['rotationMatrixColumnsXYZ']).T; t = np.array(i['locationUECm']); Rb = MIR @ R @ MIR; M = np.eye(4); M[:3, :3] = Rb; M[:3, 3] = MIR @ t
    o = bpy.data.objects.new(i['id'], OBJ[i['mesh']].data); o.matrix_world = Matrix(M.tolist()); col.objects.link(o)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'C03_p12_airlock_fixture.blend'), compress=True)
print('P12_EXPORT', {k: len(v.data.polygons) for k, v in OBJ.items()}, 'instances', len(INS['instances']))
