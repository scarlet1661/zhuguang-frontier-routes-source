# ART-OPT-02 candidate-p1 (Claude): Blender export of the replacement part. Background Blender, factory startup, nothing else is touched.
# 1 pivot control: the ORIGINAL part_01838 is rebuilt from data/candidate-geometry.json (vertices = raw FBX values, object at the origin,
#   flat faces, UV layers UVMap / SourceProjection, one material mat_0202) and exported with the DETAIL-02 settings to logs/pivot/;
#   c1_check.py compares that file with batch_010.fbx (positions, polygons, normals, UVs, Lcl) - only if it reproduces is the method trusted;
# 2 the candidate is built the same way and exported to fbx/batch_010_part_01838.fbx;
# 3 the editable source is saved: source/OPT02_C1_part_01838.blend (candidate object part_01838; the original rebuilt as
#   part_01838_original_ref in an excluded collection, for comparison only).
# Usage: blender -b --factory-startup --python c1_export.py -- <candidate dir>
import bpy, sys, os, json
C = sys.argv[sys.argv.index('--') + 1:][0]
G = json.load(open(os.path.join(C, 'data', 'candidate-geometry.json'), encoding='utf-8'))
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene
bpy.context.preferences.filepaths.save_version = 0                      # no .blend1 backup next to the editable source
MAT = bpy.data.materials.new('mat_0202')
def build(name, d):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(v) for v in d['vertices']], [], [tuple(p) for p in d['polygons']]); me.update()
    for p in me.polygons: p.use_smooth = False
    for L in ('UVMap', 'SourceProjection'):
        lay = me.uv_layers.new(name=L)
        for pi, poly in enumerate(me.polygons):                          # UVs are stored per polygon corner (3 * polygon + corner), in polygon order
            for k, li in enumerate(poly.loop_indices):
                assert me.loops[li].vertex_index == d['polygons'][pi][k]
                lay.data[li].uv = d['uvs'][L][3 * pi + k]
    me.uv_layers.active = me.uv_layers['UVMap']; me.materials.append(MAT)
    o = bpy.data.objects.new(name, me); SC.collection.objects.link(o); return o
def export(o, path):                                                   # DETAIL-02 p1_build.py settings
    for x in list(SC.objects): x.select_set(False)
    o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, axis_forward='-Y', axis_up='Z', global_scale=1, apply_unit_scale=True,
                             apply_scale_options='FBX_SCALE_UNITS', bake_space_transform=False, use_mesh_modifiers=True, mesh_smooth_type='EDGE', use_tspace=True,
                             add_leaf_bones=False, bake_anim=False, path_mode='AUTO')
os.makedirs(os.path.join(C, 'logs', 'pivot'), exist_ok=True); os.makedirs(os.path.join(C, 'fbx'), exist_ok=True)
orig = build('part_01838', G['original']); export(orig, os.path.join(C, 'logs', 'pivot', 'part_01838_original_reexport.fbx'))
orig.name = 'part_01838_original_ref'; orig.data.name = 'part_01838_original_ref'
cand = build('part_01838', G['candidate']); assert cand.name == 'part_01838', cand.name
export(cand, os.path.join(C, 'fbx', 'batch_010_part_01838.fbx'))
ref = bpy.data.collections.new('reference_original_not_exported'); SC.collection.children.link(ref)
SC.collection.objects.unlink(orig); ref.objects.link(orig); orig.hide_render = True; orig.hide_viewport = True
bpy.context.view_layer.layer_collection.children[ref.name].exclude = True
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(C, 'source', 'OPT02_C1_part_01838.blend'), compress=True)
print('C1_EXPORT ok', len(cand.data.polygons), 'triangles')
