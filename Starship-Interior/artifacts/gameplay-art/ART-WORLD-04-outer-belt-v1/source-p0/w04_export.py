# ART-WORLD-04 outer belt P0 (Claude, MAIN425): Blender side. No geometry is created here: every piece comes from the build step's npz.
#   FBX      one file per piece, native centimetres relative to the piece pivot, author frame (x right, y forward, z up); Blender's exporter with -Y forward /
#            Z up and the unit factor fixed to 1.0 (UnitScaleFactor 1): the node convention of the accepted 006A / 006B / WORLD-02 station pieces
#   UV0      plain box projection, 4 m per unit (no texture is used; the set only keeps importers quiet); smooth faces with sharp edges above 35 degrees
#   .blend   one scene per site, every piece instance at its place, the reused WORLD-02 LOD2 units as read-only viewing copies (not exported), the
#            engineering pad, a K-01 sized box and the two keep-clear boxes as reference (hidden in renders except pad and ship box)
#   frames   two CPU frames per site (Cycles, CPU): arrival and overview; grey preview materials, one sun, no texture
# Usage: blender -b --factory-startup --python w04_export.py -- <游戏 root> <source dir> <work dir>
import bpy, sys, os, json, math, time
import numpy as np
from mathutils import Matrix, Vector
argv = sys.argv[sys.argv.index('--') + 1:]; G, SRC, WORK = argv[:3]; sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import fbx_raw
T0 = time.time(); ASM = json.load(open(os.path.join(WORK, 'data', 'assembly.json'), encoding='utf-8')); CON = json.load(open(os.path.join(G, ASM['contract']['path'].replace('/', os.sep)), encoding='utf-8'))
FBXD = os.path.join(WORK, 'fbx'); FRD = os.path.join(WORK, 'frames'); BLD = os.path.join(WORK, 'blend')
for d in (FBXD, FRD, BLD): os.makedirs(d, exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0; PS = Matrix(((0, 1, 0), (1, 0, 0), (0, 0, 1)))                    # UE <-> author frame
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
for c in list(bpy.data.collections): bpy.data.collections.remove(c)
GREY = {}
for s in ASM['sites'].values(): GREY.update(s['greyPreviewColours'])
REF = {'REF_Pad': (0.20, 0.21, 0.22), 'REF_Ship': (0.75, 0.74, 0.70)}
def material(name):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; col = GREY.get(name) or REF.get(name) or (0.4, 0.4, 0.4)
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.72; b.inputs['Metallic'].default_value = 0.0; return m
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
CTX = bpy.context.scene; CTX.unit_settings.system = 'METRIC'; CTX.unit_settings.scale_length = 0.01; CTX.unit_settings.length_unit = 'CENTIMETERS'; ME = {}; rep = {}
pieces = {}
for s in ASM['sites'].values():
    for p in s['pieces']: pieces[p['piece']] = p
for name, p in sorted(pieces.items()):
    z = np.load(os.path.join(WORK, 'npz', name + '.npz')); me = mesh(name, z['V'], z['F'], z['S'], p['slots']); ME[name] = me; ob = bpy.data.objects.new(name, me); CTX.collection.objects.link(ob); bpy.context.view_layer.update()
    for o in CTX.objects:
        if o is not None and o is not ob: o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob; bpy.ops.export_scene.fbx(filepath=os.path.join(FBXD, name + '.fbx'), **KW); CTX.collection.objects.unlink(ob); bpy.data.objects.remove(ob)
    rep[name] = {'triangles': len(me.polygons), 'materials': [m.name for m in me.materials]}
print('W04_EXPORT fbx', len(rep), round(time.time() - T0, 1), flush=True)
# ---------------------------------------------------------------- scenes
def place(ob, e):
    R = PS @ Matrix((e['xAxisUe'], e['yAxisUe'], e['zAxisUe'])).transposed() @ PS; M = R.to_4x4() @ Matrix.Diagonal((e['scale'],) * 3).to_4x4(); M.translation = PS @ Vector(e['locationUeCm']); ob.matrix_world = M
def boxmesh(name, lo, hi, slot):
    lo, hi = PS @ Vector(lo), PS @ Vector(hi); lo, hi = Vector(map(min, lo, hi)), Vector(map(max, lo, hi)); V = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    F = [t for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)) for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))]; return mesh(name, V, F, np.zeros(12, int), [slot])
RME = {}
def reuse_mesh(e, site_slots):
    k = e['unit']
    if k not in RME:
        m = fbx_raw.model_mesh(os.path.join(G, e['fbx'].replace('/', os.sep)), os.path.splitext(os.path.basename(e['fbx']))[0]); V = np.array(m['vertices'], float); F = np.array(m['polygons'], int)
        RME[k] = (V, F, m['materials'])
    V, F, mats = RME[k]; me = bpy.data.meshes.new('REF_' + k); me.from_pydata(V.tolist(), [], F.tolist()); me.update()
    for s in site_slots: me.materials.append(material(s))                              # one flat grey per unit in the preview: Structure
    me.polygons.foreach_set('use_smooth', np.ones(len(F), bool)); me.set_sharp_from_angle(angle=math.radians(35.0)); me.update(); return me
VIEWS = {'arrival': {'eye': (-26000, -2600, 2400), 'target': (3000, 5200, 1700), 'fovH': 62, 'what': 'from the approach corridor, 260 m out'},
         'overview': {'eye': (-25000, -31000, 21000), 'target': (800, 7000, 2600), 'fovH': 50, 'what': 'raised three-quarter view across the pad'}}
SUN = Vector((-0.42, -0.58, 0.70)); frames = []; first = True
for sid, s in ASM['sites'].items():
    sc = CTX if first else bpy.data.scenes.new(sid); first = False; sc.name = sid; sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 0.01; sc.unit_settings.length_unit = 'CENTIMETERS'
    sc['frame'] = 'author frame, native cm: x right (UE +Y), y forward (UE +X), z up; origin = docked ship origin'
    cg = bpy.data.collections.new('W04_%s_Greybox' % sid); cr = bpy.data.collections.new('W04_%s_Reuse_WORLD02_LOD2 (viewing copies, not exported)' % sid); cf = bpy.data.collections.new('W04_%s_Reference (engineering pad, ship box, keep-clear)' % sid)
    for c in (cg, cr, cf): sc.collection.children.link(c)
    for e in s['instances']: ob = bpy.data.objects.new(e['id'].replace('/', '_') + '_' + e['piece'], ME[e['piece']]); cg.objects.link(ob); place(ob, e)
    for e in s['reuse']: ob = bpy.data.objects.new(e['id'].replace('/', '_') + '_' + e['unit'], reuse_mesh(e, s['greySlots'])); cr.objects.link(ob); place(ob, e)
    pad = bpy.data.objects.new('REF_EngineeringPad_%s' % sid, boxmesh('REF_Pad_%s' % sid, (-7000, -6000, -215), (7000, 6000, -165), 'REF_Pad')); cf.objects.link(pad)
    ship = bpy.data.objects.new('REF_K01_box_%s' % sid, boxmesh('REF_Ship_%s' % sid, (-900, -362, -165), (905, 362, 284), 'REF_Ship')); cf.objects.link(ship)
    for k, v in CON['keepClearCm'].items():
        ob = bpy.data.objects.new('REF_KeepClear_%s_%s' % (k, sid), boxmesh('REF_KC_%s_%s' % (k, sid), v['min'], v['max'], 'REF_Pad')); ob.display_type = 'WIRE'; ob.hide_render = True; cf.objects.link(ob)
    d = bpy.data.lights.new('SUN_' + sid, 'SUN'); d.energy = 3.4; d.angle = math.radians(2.0); so = bpy.data.objects.new('SUN_' + sid, d); sc.collection.objects.link(so); so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = (PS @ SUN).normalized().to_track_quat('Z', 'Y')
    w = bpy.data.worlds.new('W_' + sid); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.035, 0.04, 0.05, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0; sc.world = w
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 40; sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'; sc.cycles.max_bounces = 4
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1280, 720, 100; sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'; sc.view_settings.view_transform = 'AgX'
    for vk, v in VIEWS.items():
        cd = bpy.data.cameras.new('%s_%s' % (sid, vk)); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(v['fovH']); cd.clip_start = 50; cd.clip_end = 2.0e6; co = bpy.data.objects.new('CAM_%s_%s' % (sid, vk), cd); sc.collection.objects.link(co)
        co.location = PS @ Vector(v['eye']); co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = (PS @ (Vector(v['target']) - Vector(v['eye']))).normalized().to_track_quat('-Z', 'Y'); sc.camera = co
        fn = 'W04P0_%s_%s.png' % (sid, vk); sc.render.filepath = os.path.join(FRD, fn); t = time.time(); bpy.ops.render.render(write_still=True, scene=sc.name)
        frames.append({'site': sid, 'view': vk, 'file': 'frames/' + fn, 'eyeUeCm': list(v['eye']), 'targetUeCm': list(v['target']), 'fovH': v['fovH'], 'what': v['what'], 'seconds': round(time.time() - t, 1)}); print('W04_EXPORT frame', fn, frames[-1]['seconds'], flush=True)
    sc.render.filepath = '//'
BLEND = os.path.join(BLD, 'ART-WORLD-04_P0_greybox.blend'); bpy.ops.wm.save_as_mainfile(filepath=BLEND)
json.dump({'fbx': rep, 'frames': frames, 'render': {'engine': 'Cycles CPU', 'samples': 40, 'size': [1280, 720], 'sunFromUe': list(SUN), 'note': 'author CPU preview: grey preview materials, no hangar, no engine lighting; reused units shown in one flat grey'},
           'blender': bpy.app.version_string, 'seconds': round(time.time() - T0, 1)}, open(os.path.join(WORK, 'data', 'export.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('W04_EXPORT_OK', len(rep), 'fbx', len(frames), 'frames', round(time.time() - T0, 1), flush=True)
