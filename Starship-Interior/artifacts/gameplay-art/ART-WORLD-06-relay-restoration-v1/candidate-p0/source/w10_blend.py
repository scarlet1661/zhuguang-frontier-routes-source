# ART-WORLD-06 relay restoration candidate-p0 (Claude, MAIN435): Blender side. No geometry is created here: the piece comes from the build step's npz.
#   1 one FBX with the frozen exporter settings of ART-WORLD-04 staging-p0 (native centimetres, author frame, the two slot names of the source piece)
#   2 two before / after pairs at 1280 x 720, Cycles CPU, 40 samples: the silent_relay site of the frozen assembly with the ART-WORLD-04 material candidate
#     on its own pieces (reused WORLD-02 units flat grey, the beacon buoys as they are, as in the strict reading of that candidate). Only the mesh at
#     silent_relay/004 differs between the passes; sun, world and colour transform are those of the frozen staging-p0 frames.
# Usage: blender -b --factory-startup --python w10_blend.py -- <游戏 root> <source dir> <work dir>
import bpy, sys, os, json, math, time
import numpy as np
from mathutils import Matrix, Vector
argv = sys.argv[sys.argv.index('--') + 1:]; G, SRC, WORK = argv[:3]; sys.dont_write_bytecode = True; gp = lambda rel: os.path.join(G, rel.replace('/', os.sep)); GA = 'Starship-Interior/artifacts/gameplay-art/'
W04M = GA + 'ART-WORLD-04-outer-belt-v1/candidate-material-p1'; sys.path.insert(0, gp(W04M + '/source'))
import w07_plan as PL
T0 = time.time(); SID = 'silent_relay'; S = json.load(open(gp(PL.W04 + '/data/assembly.json'), encoding='utf-8'))['sites'][SID]; EXP0 = json.load(open(gp(PL.W04 + '/data/export.json'), encoding='utf-8')); CON = json.load(open(gp('Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-06-relay-restoration-main435.json'), encoding='utf-8'))
NAME = CON['main']['mesh']; TARGET = CON['instance']['id']; SRCP = CON['instance']['piece']; SLOTS = CON['main']['slots']
for d in ('fbx', 'frames', 'data'): os.makedirs(os.path.join(WORK, d), exist_ok=True)
PS = Matrix(((0, 1, 0), (1, 0, 0), (0, 0, 1)))
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01; SC.unit_settings.length_unit = 'CENTIMETERS'
import io_scene_fbx.export_fbx_bin as fbx_export
fbx_export.units_blender_to_fbx_factor = lambda scene: 1.0
KW = dict(use_selection=True, use_active_collection=False, global_scale=1.0, apply_unit_scale=True, apply_scale_options='FBX_SCALE_UNITS', axis_forward='-Y', axis_up='Z', use_space_transform=True, bake_space_transform=False,
          object_types={'MESH'}, use_mesh_modifiers=False, mesh_smooth_type='FACE', use_tspace=True, use_triangles=True, add_leaf_bones=False, path_mode='STRIP', embed_textures=False, use_custom_props=False, bake_anim=False, colors_type='NONE')
def imp(path):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path); new = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']; assert len(new) == 1; me = new[0].data
    for o in [o for o in bpy.data.objects if o not in before]: bpy.data.objects.remove(o)
    for i, m in enumerate(list(me.materials)):                                        # the importer renames a material that already exists (.001): put the canonical slot material back
        base = m.name.split('.')[0]; c = bpy.data.materials.get(base)
        if c is None: m.name = base
        elif c is not m: me.materials[i] = c
    return me
ME = {p['piece']: imp(gp(PL.W04 + '/fbx/' + p['piece'] + '.fbx')) for p in S['pieces']}; assert [m.name for m in ME[SRCP].materials] == SLOTS
z = np.load(os.path.join(WORK, 'npz', NAME + '.npz')); new = bpy.data.meshes.new(NAME); new.from_pydata(z['V'].tolist(), [], z['F'].tolist()); new.update()
for s in SLOTS: new.materials.append(bpy.data.materials[s])
new.polygons.foreach_set('material_index', z['S'].astype(np.int32)); new.uv_layers.new(name='UV0').data.foreach_set('uv', z['UV'].astype(np.float32).reshape(-1)); new.polygons.foreach_set('use_smooth', np.ones(len(z['F']), bool)); new.set_sharp_from_angle(angle=math.radians(35.0)); new.update()
ob = bpy.data.objects.new(NAME, new); SC.collection.objects.link(ob); bpy.context.view_layer.update()
for o in SC.objects: o.select_set(o is ob)
bpy.context.view_layer.objects.active = ob; bpy.ops.export_scene.fbx(filepath=os.path.join(WORK, 'fbx', NAME + '.fbx'), **KW); SC.collection.objects.unlink(ob); bpy.data.objects.remove(ob); print('W10_BLEND fbx', NAME, len(new.polygons), flush=True)
IMG = {}
def img(rel, cs):
    if rel not in IMG: IMG[rel] = bpy.data.images.load(gp(W04M + '/' + rel)); IMG[rel].colorspace_settings.name = cs
    return IMG[rel]
def lin(c): return [((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c]
def inst_mat(name):
    m = bpy.data.materials.get(name)
    if m: return m
    p = PL.INSTANCES[name]; t = PL.IND if p['set'] == 'industrial' else PL.ROCK; m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uv = nt.nodes.new('ShaderNodeUVMap')
    def tex(rel, cs): n = nt.nodes.new('ShaderNodeTexImage'); n.image = img(rel, cs); nt.links.new(uv.outputs['UV'], n.inputs['Vector']); return n
    bc = tex(t['bc'], 'sRGB'); mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0; nt.links.new(bc.outputs['Color'], mul.inputs['A']); mul.inputs['B'].default_value = (*lin(p['tintSrgb']), 1)
    nt.links.new(mul.outputs['Result'], b.inputs['Base Color']); orm = tex(t['orm'], 'Non-Color'); sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(orm.outputs['Color'], sep.inputs['Color'])
    rm = nt.nodes.new('ShaderNodeMath'); rm.operation = 'MULTIPLY'; rm.use_clamp = True; rm.inputs[1].default_value = p['roughnessScale']; nt.links.new(sep.outputs['Green'], rm.inputs[0]); nt.links.new(rm.outputs['Value'], b.inputs['Roughness']); b.inputs['Metallic'].default_value = p['metallic']
    nm = tex(t['n'], 'Non-Color'); sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(nm.outputs['Color'], sp.inputs['Color']); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(sp.outputs['Green'], inv.inputs[1])
    cm = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sp.outputs['Red'], cm.inputs['Red']); nt.links.new(inv.outputs['Value'], cm.inputs['Green']); nt.links.new(sp.outputs['Blue'], cm.inputs['Blue'])
    nn = nt.nodes.new('ShaderNodeNormalMap'); nn.inputs['Strength'].default_value = p['normalStrength']; nt.links.new(cm.outputs['Color'], nn.inputs['Color']); nt.links.new(nn.outputs['Normal'], b.inputs['Normal']); return m
def flat(name, col):
    m = bpy.data.materials.get(name)
    if not m: m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.72
    return m
def place(ob, e):
    R = PS @ Matrix((e['xAxisUe'], e['yAxisUe'], e['zAxisUe'])).transposed() @ PS; M = R.to_4x4() @ Matrix.Diagonal((e.get('scale', 1.0),) * 3).to_4x4(); M.translation = PS @ Vector(e['locationUeCm']); ob.matrix_world = M
def boxmesh(name, lo, hi, mat):
    lo, hi = PS @ Vector(lo), PS @ Vector(hi); lo, hi = Vector(map(min, lo, hi)), Vector(map(max, lo, hi)); V = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    F = [t for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)) for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))]; me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.materials.append(mat); return me
grey = S['greyPreviewColours']; OLD = NEW = None; PSL = {p['piece']: p['slots'] for p in S['pieces']}
for e in S['instances']:
    for tag in (('p0', 'new') if e['id'] == TARGET else ('p0',)):
        me = (new if tag == 'new' else ME[e['piece']]).copy()
        for i, sl in enumerate(PSL[e['piece']]): me.materials[i] = flat('KEEP_' + sl, grey.get(sl, (0.42, 0.44, 0.46))) if e['piece'] in PL.EXCLUDED else inst_mat(PL.bind(e['piece'], sl, SID))
        ob = bpy.data.objects.new(e['id'].replace('/', '_') + '_' + tag, me); SC.collection.objects.link(ob); place(ob, e)
        if e['id'] == TARGET: OLD, NEW = (ob, NEW) if tag == 'p0' else (OLD, ob)
RM = {}
for e in S['reuse']:
    if e['unit'] not in RM: RM[e['unit']] = imp(gp(e['fbx']))
    me = RM[e['unit']].copy(); g0 = grey[S['greySlots'][0]]
    for i in range(len(me.materials)): me.materials[i] = flat('KEEP_reuse', g0)
    ob = bpy.data.objects.new(e['id'].replace('/', '_'), me); SC.collection.objects.link(ob); place(ob, e)
SC.collection.objects.link(bpy.data.objects.new('REF_Pad', boxmesh('REF_Pad', (-7000, -6000, -215), (7000, 6000, -165), flat('REF_Pad', (0.20, 0.21, 0.22))))); SC.collection.objects.link(bpy.data.objects.new('REF_Ship', boxmesh('REF_Ship', (-900, -362, -165), (905, 362, 284), flat('REF_Ship', (0.75, 0.74, 0.70)))))
SUN = Vector(EXP0['render']['sunFromUe']); d = bpy.data.lights.new('SUN', 'SUN'); d.energy = 3.4; d.angle = math.radians(2.0); so = bpy.data.objects.new('SUN', d); SC.collection.objects.link(so); so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = (PS @ SUN).normalized().to_track_quat('Z', 'Y')
w = bpy.data.worlds.new('W'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.035, 0.04, 0.05, 1); SC.world = w
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = EXP0['render']['samples']; SC.cycles.use_denoising = True; SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.max_bounces = 4
SC.render.resolution_x, SC.render.resolution_y, SC.render.resolution_percentage = 1280, 720, 100; SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGB'; SC.view_settings.view_transform = 'AgX'
C = CON['instance']['locationUeCm']; VIEWS = [('approach', (-26000, -2600, 2400), (0, 11500, 10500), 62, 'from the approach corridor 260 m out (the eye of the frozen arrival frames), raised to the three array panels'),
                                              ('berth', (0, 0, 300), tuple(C), 62, 'from the docked ship at the pad origin, looking up at panel 1; panel 2 beside it stays torn')]
frames = []
for vk, eye, tgt, fov, what in VIEWS:
    cd = bpy.data.cameras.new(vk); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(fov); cd.clip_start = 50; cd.clip_end = 2.0e6; co = bpy.data.objects.new('CAM_' + vk, cd); SC.collection.objects.link(co)
    co.location = PS @ Vector(eye); co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = (PS @ (Vector(tgt) - Vector(eye))).normalized().to_track_quat('-Z', 'Y'); SC.camera = co; row = {'view': vk, 'eyeUeCm': list(eye), 'targetUeCm': list(tgt), 'fovH': fov, 'what': what}
    for tag in ('before', 'after'):
        OLD.hide_render = tag != 'before'; NEW.hide_render = tag != 'after'; fn = 'W06P0_%s_%s.png' % (vk, tag); SC.render.filepath = os.path.join(WORK, 'frames', fn); t = time.time(); bpy.ops.render.render(write_still=True); row[tag] = 'frames/' + fn; print('W10_BLEND frame', fn, round(time.time() - t, 1), flush=True)
    frames.append(row)
json.dump({'exported': {NAME: {'triangles': len(new.polygons), 'materials': [m.name for m in new.materials]}}, 'frames': frames, 'render': {'engine': 'Cycles CPU', 'samples': EXP0['render']['samples'], 'size': [1280, 720], 'colour': 'AgX, exposure 0', 'sunFromUe': EXP0['render']['sunFromUe'],
           'note': 'author CPU preview, not an Unreal capture. Same camera, sun, world and colour transform in both passes; only the mesh at silent_relay/004 differs. The sun is the author sun of the frozen ART-WORLD-04 frames, not the MAIN431 system sun. Own pieces carry the ART-WORLD-04 material candidate (not installed); reused WORLD-02 units are flat grey.'},
           'blender': bpy.app.version_string, 'seconds': round(time.time() - T0, 1)}, open(os.path.join(WORK, 'data', 'export.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('W10_BLEND_OK', round(time.time() - T0, 1), flush=True)
