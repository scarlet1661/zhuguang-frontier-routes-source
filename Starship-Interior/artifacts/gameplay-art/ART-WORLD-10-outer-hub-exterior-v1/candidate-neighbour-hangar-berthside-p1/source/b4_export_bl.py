# MAIN646 increment: editable .blend (gallery parts + the P0 hangar parts as a locked, non-exported reference) and one FBX of the increment only, exported
# with the WORLD-04 exporter settings (as P0's b1_blend_bl.py / w04_export.py).   Usage: run_bl.ps1 -Script b4_export_bl.py -ScriptArgs "<gallery dir>|<P0 hangar dir>|<out dir>"
import bpy, sys, os, json, math
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; GL, HG, OUT = A[0], A[1], A[2]; os.makedirs(os.path.join(OUT, 'fbx'), exist_ok=True); os.makedirs(os.path.join(OUT, 'blend'), exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.preferences.filepaths.save_version = 0; SC = bpy.context.scene
SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
G = json.load(open(os.path.join(GL, 'gallery.json'), encoding='utf-8')); SLOTS = G['slots']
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
def load_parts(npz, coll, prefix, hide=False):
    Z = np.load(npz); names = sorted({k.split('__')[0] for k in Z.files}); c = bpy.data.collections.new(coll); SC.collection.children.link(c); out = []
    for n in names:
        ob = bpy.data.objects.new(prefix + n, mesh(prefix + n, Z[n + '__V'], Z[n + '__F'], Z[n + '__S'])); c.objects.link(ob); out.append((n, Z[n + '__V'], Z[n + '__F'], Z[n + '__S']))
        if hide: ob.hide_select = True; ob.display_type = 'WIRE'
    return out
gal = load_parts(os.path.join(GL, 'parts.npz'), 'MAIN646_berthside_increment', 'NG_'); load_parts(os.path.join(HG, 'parts.npz'), 'P0_hangar_reference_locked_not_exported', 'NH_', hide=True)
Vs, Fs, Ss, n0 = [], [], [], 0
for n, V, F, S in gal: Vs.append(V); Fs.append(F + n0); Ss.append(S); n0 += len(V)
NAME = 'SM_W10_NeighbourHangar_Gallery_Grey'; jo = bpy.data.objects.new(NAME, mesh(NAME, np.concatenate(Vs), np.concatenate(Fs), np.concatenate(Ss))); SC.collection.objects.link(jo)
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
KW = dict(use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z', use_space_transform=True, bake_space_transform=False,
          object_types={'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='FACE', use_tspace=True, use_triangles=True, add_leaf_bones=False, path_mode='STRIP', embed_textures=False, use_custom_props=False, bake_anim=False, colors_type='NONE')
for o in SC.objects: o.select_set(False)
jo.select_set(True); bpy.context.view_layer.objects.active = jo; bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, 'fbx', NAME + '.fbx'), **KW); SC.collection.objects.unlink(jo); bpy.data.objects.remove(jo)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'blend', 'NeighbourHangar_BerthSide.blend'), compress=True); print('B4_DONE', NAME, len(gal))
