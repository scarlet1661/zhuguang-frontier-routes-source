# ART-WORLD-05 北辰 station interior P0 (Claude, MAIN426): Blender side. No geometry is created here: every piece comes from the build step's npz.
#   FBX      one file per piece, native centimetres relative to the piece pivot, author frame (x right, y forward, z up), the ART-WORLD-04 convention
#   .blend   the interior pieces at their places; the frozen WORLD-04 hub pieces (new greybox pieces only, read from the frozen FBX) as a read-only viewing
#            copy; engineering pad and a K-01 sized box as reference
#   frames   four CPU frames (Cycles, CPU, 1280 x 720): section from above without ceilings and shell, entry walk view, hall, look back to the berth
# Usage: blender -b --factory-startup --python w05_export.py -- <游戏 root> <source dir> <work dir>
import bpy, sys, os, json, math, time
import numpy as np
from mathutils import Matrix, Vector
argv = sys.argv[sys.argv.index('--') + 1:]; G, SRC, WORK = argv[:3]; sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w05_fbx
T0 = time.time(); ASM = json.load(open(os.path.join(WORK, 'data', 'assembly.json'), encoding='utf-8')); REU = json.load(open(os.path.join(WORK, 'data', 'reuse.json'), encoding='utf-8'))
W04 = os.path.dirname(os.path.join(G, REU['exteriorShell']['path'].replace('/', os.sep))); A4 = json.load(open(os.path.join(W04, 'data', 'assembly.json'), encoding='utf-8'))['sites']['outer_hub']
FBXD = os.path.join(WORK, 'fbx'); FRD = os.path.join(WORK, 'frames'); BLD = os.path.join(WORK, 'blend')
for d in (FBXD, FRD, BLD): os.makedirs(d, exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0; PS = Matrix(((0, 1, 0), (1, 0, 0), (0, 0, 1)))
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
for c in list(bpy.data.collections): bpy.data.collections.remove(c)
COL = dict(ASM['greyPreviewColours']); COL.update(A4['greyPreviewColours']); COL.update({'REF_Pad': (0.20, 0.21, 0.22), 'REF_Ship': (0.75, 0.74, 0.70)})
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
SC = bpy.context.scene; SC.name = 'outer_hub_interior'; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'; ME = {}; rep = {}
for p in sorted(ASM['pieces'], key=lambda p: p['piece']):
    z = np.load(os.path.join(WORK, 'npz', p['piece'] + '.npz')); me = mesh(p['piece'], z['V'], z['F'], z['S'], p['slots']); ME[p['piece']] = me; ob = bpy.data.objects.new(p['piece'], me); SC.collection.objects.link(ob); bpy.context.view_layer.update()
    for o in SC.objects:
        if o is not None and o is not ob: o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob; bpy.ops.export_scene.fbx(filepath=os.path.join(FBXD, p['piece'] + '.fbx'), **KW); SC.collection.objects.unlink(ob); bpy.data.objects.remove(ob)
    rep[p['piece']] = {'triangles': len(me.polygons), 'materials': [m.name for m in me.materials]}
print('W05_EXPORT fbx', len(rep), flush=True)
def place(ob, e):
    R = PS @ Matrix((e['xAxisUe'], e['yAxisUe'], e['zAxisUe'])).transposed() @ PS; M = R.to_4x4() @ Matrix.Diagonal((e.get('scale', 1.0),) * 3).to_4x4(); M.translation = PS @ Vector(e['locationUeCm']); ob.matrix_world = M
def boxmesh(name, lo, hi, slot):
    lo, hi = PS @ Vector(lo), PS @ Vector(hi); lo, hi = Vector(map(min, lo, hi)), Vector(map(max, lo, hi)); V = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    F = [t for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)) for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))]; return mesh(name, V, F, np.zeros(12, int), [slot])
ci = bpy.data.collections.new('W05_Interior'); cc = bpy.data.collections.new('W05_Interior_Ceilings'); cs = bpy.data.collections.new('W04_Hub_Shell (frozen, viewing copy, not exported)'); cf = bpy.data.collections.new('Reference (engineering pad, ship box)')
for c in (ci, cc, cs, cf): SC.collection.children.link(c)
INT, CEIL, SHELL = [], [], []
for e in ASM['instances']:
    ob = bpy.data.objects.new(e['id'].replace('/', '_') + '_' + e['piece'], ME[e['piece']]); (cc if 'Ceiling' in e['piece'] else ci).objects.link(ob); place(ob, e); (CEIL if 'Ceiling' in e['piece'] else INT).append(ob)
M4 = {}
for e in A4['instances']:
    if e['piece'] not in M4: r = w05_fbx.read(os.path.join(W04, e['fbx'].replace('/', os.sep))); M4[e['piece']] = mesh('W04_' + e['piece'], r['V'], r['F'], np.zeros(len(r['F']), int), r['materials'][:1])
    ob = bpy.data.objects.new('W04_' + e['id'].replace('/', '_'), M4[e['piece']]); cs.objects.link(ob); place(ob, e); SHELL.append(ob)
pad = bpy.data.objects.new('REF_EngineeringPad', boxmesh('REF_Pad', (-7000, -6000, -215), (7000, 6000, -165), 'REF_Pad')); cf.objects.link(pad); ship = bpy.data.objects.new('REF_K01_box', boxmesh('REF_Ship', (-900, -362, -165), (905, 362, 284), 'REF_Ship')); cf.objects.link(ship)
d = bpy.data.lights.new('SUN', 'SUN'); d.energy = 3.4; d.angle = math.radians(2.0); so = bpy.data.objects.new('SUN', d); SC.collection.objects.link(so); so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = (PS @ Vector((-0.42, -0.58, 0.70))).normalized().to_track_quat('Z', 'Y')
for k, (at, w) in enumerate((((0, 6800, 150), 4e5), ((0, 7800, 150), 4e5), ((0, 8750, 110), 3e5), ((0, 9450, 110), 4e5), ((-520, 10250, 250), 9e5), ((520, 10250, 250), 9e5), ((-520, 10850, 250), 9e5), ((520, 10850, 250), 9e5), ((1100, 10500, 90), 1.5e5))):
    ld = bpy.data.lights.new('LAMP_%d' % k, 'POINT'); ld.energy = w; ld.shadow_soft_size = 30; lo = bpy.data.objects.new('LAMP_%d' % k, ld); SC.collection.objects.link(lo); lo.location = PS @ Vector(at)
w = bpy.data.worlds.new('W'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.035, 0.04, 0.05, 1); SC.world = w
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 48; SC.cycles.use_denoising = True; SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.max_bounces = 5
SC.render.resolution_x, SC.render.resolution_y, SC.render.resolution_percentage = 1280, 720, 100; SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGB'; SC.view_settings.view_transform = 'AgX'
EYE = -5.0                                                              # 160 cm above the nominal floor
VIEWS = [('section', (-2600, 6200, 3600), (250, 9700, -165), 46, True, 'section from above: ceilings and the frozen shell hidden; pad edge at the lower left'),
         ('entry', (0, 6350, EYE), (0, 9000, EYE - 20), 78, False, 'walking in: connector towards the outer door (the frozen connector skin and terminal shell are shown)'),
         ('hall', (-60, 9930, EYE), (160, 10950, -30), 88, False, 'service hall from the spine mouth: counter ahead, supply window on the left (+X), view window behind the camera on the left'),
         ('berth', (650, 10120, EYE), (0, 0, 60), 70, False, 'look back to the berth through the view window (pane hidden for this frame): the frozen shell front wall closes the sight line, conflict W05-C01')]
frames = []
for vk, eye, tgt, fov, cut, what in VIEWS:
    for o in CEIL + SHELL: o.hide_render = cut
    for o in INT: o.hide_render = (vk == 'berth' and 'Pane' in o.name)
    cd = bpy.data.cameras.new(vk); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(fov); cd.clip_start = 5; cd.clip_end = 2.0e6; co = bpy.data.objects.new('CAM_' + vk, cd); SC.collection.objects.link(co)
    co.location = PS @ Vector(eye); co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = (PS @ (Vector(tgt) - Vector(eye))).normalized().to_track_quat('-Z', 'Y'); SC.camera = co
    fn = 'W05P0_%s.png' % vk; SC.render.filepath = os.path.join(FRD, fn); t = time.time(); bpy.ops.render.render(write_still=True)
    frames.append({'view': vk, 'file': 'frames/' + fn, 'eyeUeCm': list(eye), 'targetUeCm': list(tgt), 'fovH': fov, 'ceilingsAndShellHidden': cut, 'what': what, 'seconds': round(time.time() - t, 1)}); print('W05_EXPORT frame', fn, frames[-1]['seconds'], flush=True)
for o in CEIL + SHELL + INT: o.hide_render = False
SC.render.filepath = '//'; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BLD, 'ART-WORLD-05_P0_interior.blend'))
json.dump({'fbx': rep, 'frames': frames, 'render': {'engine': 'Cycles CPU', 'samples': 48, 'size': [1280, 720], 'note': 'author CPU preview: grey preview materials, preview lamps placed by the author, no engine lighting'}, 'blender': bpy.app.version_string, 'seconds': round(time.time() - T0, 1)},
          open(os.path.join(WORK, 'data', 'export.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('W05_EXPORT_OK', len(rep), 'fbx', len(frames), 'frames', round(time.time() - T0, 1), flush=True)
