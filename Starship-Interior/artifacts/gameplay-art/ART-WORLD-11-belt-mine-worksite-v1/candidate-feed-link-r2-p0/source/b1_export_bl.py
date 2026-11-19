# MAIN659: editable .blend (one object per part) + one FBX of the R2 feed-link greybox with the WORLD-04 exporter settings (as the installed W04 pieces).
# Usage: run_bl.ps1 -Script b1_export_bl.py -ScriptArgs "<build dir>|<out dir>"
import bpy, sys, os, json, math
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; BD, OUT = A[0], A[1]
for d in ('fbx', 'blend'): os.makedirs(os.path.join(OUT, d), exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0; SC = bpy.context.scene
SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
SLOTS = ['MI_W04_GreyStructure', 'MI_W04_GreyDark']; GREY = {'MI_W04_GreyStructure': (0.72, 0.58, 0.22), 'MI_W04_GreyDark': (0.13, 0.14, 0.16)}
def material(n):
    m = bpy.data.materials.get(n)
    if m: return m
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*GREY[n], 1); b.inputs['Roughness'].default_value = 0.72; return m
def mesh(name, V, F, S):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(V, float).tolist(), [], np.asarray(F, int).tolist()); me.update()
    for s in SLOTS: me.materials.append(material(s))
    me.polygons.foreach_set('material_index', np.asarray(S, np.int32)); T = np.asarray(V, float)[np.asarray(F, int)]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ax = np.abs(n).argmax(1)
    uv = np.where((ax == 0)[:, None, None], T[:, :, [1, 2]], np.where((ax == 1)[:, None, None], T[:, :, [0, 2]], T[:, :, [0, 1]])) / 400.0; uv = uv - np.floor(uv.min(1, keepdims=True))      # small |u|
    me.uv_layers.new(name='UV0').data.foreach_set('uv', uv.astype(np.float32).reshape(-1)); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); me.set_sharp_from_angle(angle=math.radians(35.0)); me.update(); return me
Z = np.load(os.path.join(BD, 'parts.npz')); names = sorted({k.split('__')[0] for k in Z.files}); c = bpy.data.collections.new('MAIN659_feed_link_R2'); SC.collection.children.link(c); Vs, Fs, Ss, n0 = [], [], [], 0
for n in names:
    V, F, S = Z[n + '__V'], Z[n + '__F'], Z[n + '__S']; ob = bpy.data.objects.new('FL_' + n, mesh('FL_' + n, V, F, S)); c.objects.link(ob); Vs.append(V); Fs.append(F + n0); Ss.append(S); n0 += len(V)
NAME = 'SM_W11_FeedLink_Grey'; jo = bpy.data.objects.new(NAME, mesh(NAME, np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ss))); SC.collection.objects.link(jo)
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
KW = dict(use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z', use_space_transform=True, bake_space_transform=False,
          object_types={'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='FACE', use_tspace=True, use_triangles=True, add_leaf_bones=False, path_mode='STRIP', embed_textures=False, use_custom_props=False, bake_anim=False, colors_type='NONE')
for o in SC.objects: o.select_set(False)
jo.select_set(True); bpy.context.view_layer.objects.active = jo; bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, 'fbx', NAME + '.fbx'), **KW); SC.collection.objects.unlink(jo); bpy.data.objects.remove(jo)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'blend', 'FeedLink_R2_Grey.blend'), compress=True); print('EXPORT_DONE', NAME, len(names), n0)
