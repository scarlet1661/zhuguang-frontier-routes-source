# ART-WORLD-05 candidate-window-p1 (Claude, MAIN428 follow-up): Blender side. Exports the one replacement FBX (same convention as ART-WORLD-04) and renders two
# CPU frames with the frozen interior and the frozen shell around it (the terminal swapped for the candidate; the hall pane hidden, glass is engineering-owned):
# the look back to the berth from the view standing place, and the window seen from the pad side.
# Usage: blender -b --factory-startup --python w06_export.py -- <游戏 root> <source dir> <work dir>
import bpy, sys, os, json, math, time
import numpy as np
from mathutils import Matrix, Vector
argv = sys.argv[sys.argv.index('--') + 1:]; G, SRC, WORK = argv[:3]; sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w05_fbx
T0 = time.time(); GA = os.path.join(G, 'Starship-Interior', 'artifacts', 'gameplay-art'); W04 = os.path.join(GA, 'ART-WORLD-04-outer-belt-v1', 'staging-p0'); W05 = os.path.join(GA, 'ART-WORLD-05-station-interior-v1', 'staging-p0'); NAME = 'SM_W04_Hub_Terminal'
A4 = json.load(open(os.path.join(W04, 'data', 'assembly.json'), encoding='utf-8'))['sites']['outer_hub']; A5 = json.load(open(os.path.join(W05, 'data', 'assembly.json'), encoding='utf-8'))
for d in ('fbx', 'frames'): os.makedirs(os.path.join(WORK, d), exist_ok=True)
PS = Matrix(((0, 1, 0), (1, 0, 0), (0, 0, 1)))
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
COL = dict(A5['greyPreviewColours']); COL.update(A4['greyPreviewColours']); COL.update({'REF_Pad': (0.20, 0.21, 0.22), 'REF_Ship': (0.75, 0.74, 0.70)})
def material(name):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*COL.get(name, (0.4, 0.4, 0.4)), 1); b.inputs['Roughness'].default_value = 0.7; return m
def mesh(name, V, F, S, slots):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(V, float).tolist(), [], np.asarray(F, int).tolist()); me.update()
    for s in slots: me.materials.append(material(s))
    me.polygons.foreach_set('material_index', np.asarray(S, np.int32)); T = np.asarray(V, float)[np.asarray(F, int)]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); ax = np.abs(n).argmax(1)
    uv = np.where((ax == 0)[:, None, None], T[:, :, [1, 2]], np.where((ax == 1)[:, None, None], T[:, :, [0, 2]], T[:, :, [0, 1]])) / 400.0
    me.uv_layers.new(name='UV0').data.foreach_set('uv', uv.astype(np.float32).reshape(-1)); me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); me.set_sharp_from_angle(angle=math.radians(35.0)); me.update(); return me
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
KW = dict(use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z', use_space_transform=True, bake_space_transform=False,
          object_types={'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='FACE', use_tspace=True, use_triangles=True, add_leaf_bones=False, path_mode='STRIP', embed_textures=False, use_custom_props=False, bake_anim=False, colors_type='NONE')
SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
z = np.load(os.path.join(WORK, 'npz', NAME + '.npz')); slots = next(p['slots'] for p in A4['pieces'] if p['piece'] == NAME); me = mesh(NAME, z['V'], z['F'], z['S'], slots); ob = bpy.data.objects.new(NAME, me); SC.collection.objects.link(ob); bpy.context.view_layer.update()
ob.select_set(True); bpy.context.view_layer.objects.active = ob; bpy.ops.export_scene.fbx(filepath=os.path.join(WORK, 'fbx', NAME + '.fbx'), **KW); SC.collection.objects.unlink(ob); bpy.data.objects.remove(ob); print('W06_EXPORT fbx', len(me.polygons), flush=True)
def place(ob, e):
    R = PS @ Matrix((e['xAxisUe'], e['yAxisUe'], e['zAxisUe'])).transposed() @ PS; M = R.to_4x4() @ Matrix.Diagonal((e.get('scale', 1.0),) * 3).to_4x4(); M.translation = PS @ Vector(e['locationUeCm']); ob.matrix_world = M
def boxmesh(name, lo, hi, slot):
    lo, hi = PS @ Vector(lo), PS @ Vector(hi); lo, hi = Vector(map(min, lo, hi)), Vector(map(max, lo, hi)); V = [(x, y, zz) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for zz in (lo[2], hi[2])]
    F = [t for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)) for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))]; return mesh(name, V, F, np.zeros(12, int), [slot])
MS = {}
for A, root, tag in ((A5, W05, 'W05'), (A4, W04, 'W04')):
    for e in A['instances']:
        if 'Pane' in e['piece']: continue
        k = tag + e['piece']
        if k not in MS:
            if e['piece'] == NAME: MS[k] = me
            else: r = w05_fbx.read(os.path.join(root, e['fbx'].replace('/', os.sep))); MS[k] = mesh(k, r['V'], r['F'], np.zeros(len(r['F']), int), r['materials'][:1])
        o = bpy.data.objects.new(tag + '_' + e['id'].replace('/', '_'), MS[k]); SC.collection.objects.link(o); place(o, e)
for nm, lo, hi, sl in (('REF_Pad', (-7000, -6000, -215), (7000, 6000, -165), 'REF_Pad'), ('REF_Ship', (-900, -362, -165), (905, 362, 284), 'REF_Ship')): SC.collection.objects.link(bpy.data.objects.new(nm, boxmesh(nm, lo, hi, sl)))
d = bpy.data.lights.new('SUN', 'SUN'); d.energy = 3.4; d.angle = math.radians(2.0); so = bpy.data.objects.new('SUN', d); SC.collection.objects.link(so); so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = (PS @ Vector((-0.42, -0.58, 0.70))).normalized().to_track_quat('Z', 'Y')
for k, (at, w) in enumerate((((-520, 10250, 250), 9e5), ((520, 10250, 250), 9e5), ((-520, 10850, 250), 9e5), ((520, 10850, 250), 9e5), ((650, 9200, 200), 2e5))):
    ld = bpy.data.lights.new('LAMP_%d' % k, 'POINT'); ld.energy = w; ld.shadow_soft_size = 30; lo_ = bpy.data.objects.new('LAMP_%d' % k, ld); SC.collection.objects.link(lo_); lo_.location = PS @ Vector(at)
w = bpy.data.worlds.new('W'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.035, 0.04, 0.05, 1); SC.world = w
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 48; SC.cycles.use_denoising = True; SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.max_bounces = 5
SC.render.resolution_x, SC.render.resolution_y, SC.render.resolution_percentage = 1280, 720, 100; SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGB'; SC.view_settings.view_transform = 'AgX'; frames = []
for vk, eye, tgt, fov, what in (('berth_after', (650, 10120, -5), (0, 0, 60), 70, 'same camera as the frozen frames/W05P0_berth.png: look back to the berth through the hall window and the new shell opening (no pane shown)'),
                                ('window_outside', (-900, 6600, 250), (700, 8400, 40), 60, 'the opening in the terminal front wall seen from the pad side, connector on the left')):
    cd = bpy.data.cameras.new(vk); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(fov); cd.clip_start = 5; cd.clip_end = 2.0e6; co = bpy.data.objects.new('CAM_' + vk, cd); SC.collection.objects.link(co)
    co.location = PS @ Vector(eye); co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = (PS @ (Vector(tgt) - Vector(eye))).normalized().to_track_quat('-Z', 'Y'); SC.camera = co
    fn = 'W05W_%s.png' % vk; SC.render.filepath = os.path.join(WORK, 'frames', fn); bpy.ops.render.render(write_still=True); frames.append({'view': vk, 'file': 'frames/' + fn, 'eyeUeCm': list(eye), 'targetUeCm': list(tgt), 'fovH': fov, 'what': what}); print('W06_EXPORT frame', fn, flush=True)
json.dump({'fbxTriangles': len(me.polygons), 'frames': frames, 'render': 'Cycles CPU, 48 samples, 1280 x 720; author preview with grey preview materials and author lamps, not an Unreal capture', 'blender': bpy.app.version_string, 'seconds': round(time.time() - T0, 1)},
          open(os.path.join(WORK, 'data', 'export.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('W06_EXPORT_OK', flush=True)
