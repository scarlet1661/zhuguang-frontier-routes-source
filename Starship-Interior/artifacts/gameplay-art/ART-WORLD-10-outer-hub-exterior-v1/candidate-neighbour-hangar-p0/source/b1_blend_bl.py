# 北辰 neighbour hangar: editable .blend (one object per part, author frame cm, W04 units) + one joined FBX exported with the WORLD-04 exporter settings
# (w04_export.py: -Y forward / Z up, unit factor 1, triangles, tangent space, box UV0 4 m, sharp edges > 35 deg) so it imports like the installed pieces.
# Usage: run_bl.ps1 -Script b1_blend_bl.py -ScriptArgs "<hangar dir>|<out dir>"
import bpy, sys, os, json, math
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; HG, OUT = A[0], A[1]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True); os.makedirs(os.path.join(OUT, 'blend'), exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0; SC = bpy.context.scene
SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
Z = np.load(os.path.join(HG, 'parts.npz')); L = json.load(open(os.path.join(HG, 'layout.json'), encoding='utf-8')); SLOTS = L['slots']
GREY = {'MI_W04_GreyStructure': (0.42, 0.44, 0.46), 'MI_W04_GreyDark': (0.13, 0.14, 0.16), 'MI_W04_GreyPanel': (0.56, 0.57, 0.60)}
def material(n):
    m = bpy.data.materials.get(n)
    if m: return m
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*GREY[n], 1); b.inputs['Roughness'].default_value = 0.72; return m
def mesh(name, V, F, S):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(V, float).tolist(), [], np.asarray(F, int).tolist()); me.update()
    for s in SLOTS: me.materials.append(material(s))
    me.polygons.foreach_set('material_index', np.asarray(S, np.int32)); T = np.asarray(V, float)[np.asarray(F, int)]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ax = np.abs(n).argmax(1)
    uv = np.where((ax == 0)[:, None, None], T[:, :, [1, 2]], np.where((ax == 1)[:, None, None], T[:, :, [0, 2]], T[:, :, [0, 1]])) / 400.0
    me.uv_layers.new(name='UV0').data.foreach_set('uv', uv.astype(np.float32).reshape(-1)); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); me.set_sharp_from_angle(angle=math.radians(35.0)); me.update(); return me
names = sorted({k.split('__')[0] for k in Z.files}); objs = []
col = bpy.data.collections.new('NeighbourHangar_parts'); SC.collection.children.link(col)
for n in names:
    ob = bpy.data.objects.new('NH_' + n, mesh('NH_' + n, Z[n + '__V'], Z[n + '__F'], Z[n + '__S'])); col.objects.link(ob); objs.append(ob)
# joined copy for the FBX (parts stay editable in the .blend)
Vs, Fs, Ss, n0 = [], [], [], 0
for n in names: Vs.append(Z[n + '__V']); Fs.append(Z[n + '__F'] + n0); Ss.append(Z[n + '__S']); n0 += len(Z[n + '__V'])
NAME = 'SM_W10_NeighbourHangar_Grey'; jo = bpy.data.objects.new(NAME, mesh(NAME, np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ss))); SC.collection.objects.link(jo)
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
KW = dict(use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z', use_space_transform=True, bake_space_transform=False,
          object_types={'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='FACE', use_tspace=True, use_triangles=True, add_leaf_bones=False, path_mode='STRIP', embed_textures=False, use_custom_props=False, bake_anim=False, colors_type='NONE')
for o in SC.objects: o.select_set(False)
jo.select_set(True); bpy.context.view_layer.objects.active = jo; bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, 'fbx', NAME + '.fbx'), **KW)
SC.collection.objects.unlink(jo); bpy.data.objects.remove(jo)
# reference (hidden from render, not exported): the C-03 parked box and the approach-corridor north edge, in the same author frame relative to the pivot
ref = bpy.data.collections.new('reference_not_exported'); SC.collection.children.link(ref)
pv = np.array(L['pivotSiteM']) * 100.0
def refbox(name, lo_ue_m, hi_ue_m):
    lo, hi = np.array(lo_ue_m) * 100.0 - pv, np.array(hi_ue_m) * 100.0 - pv; lo, hi = lo[[1, 0, 2]], hi[[1, 0, 2]]
    V = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]; F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); ob = bpy.data.objects.new(name, me); ref.objects.link(ob); ob.display_type = 'WIRE'; ob.hide_render = True
fc = L['shipFit']['C03']; refbox('REF_C03_parked_box', (fc['xRange'][0], fc['yRange'][0], -2.05), (fc['xRange'][1], fc['yRange'][1], -2.05 + fc['size']['heightAboveGround']))
refbox('REF_approach_corridor_north_edge', (-170.0, 44.9, -5.0), (-100.0, 45.0, 35.0))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'blend', 'NeighbourHangar_Grey.blend'), compress=True)
print('B1_DONE parts', len(names), 'fbx', NAME)
