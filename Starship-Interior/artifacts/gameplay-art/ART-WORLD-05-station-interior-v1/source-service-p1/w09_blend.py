# ART-WORLD-05 candidate-service-p1 (Claude, MAIN432): Blender side. No geometry is created here: the four pieces come from the build step's npz.
#   1 four FBX with the frozen exporter settings of staging-p0 (native centimetres, author frame, slot names and order of the frozen pieces, tangents written)
#   2 before / after frames at 1280 x 720, Cycles CPU: same cameras, lamps, world and colour transform as candidate-material-p1. Both passes use the
#     candidate-material-p1 instances; "before" shows the staging-p0 meshes of the four pieces, "after" the new ones. The pane and the WORLD-04 shell are grey.
#     The view-corner "before" is not rendered again: it is candidate-material-p1/frames/W05P1_view_after.png (same camera, lamps and settings).
# Usage: blender -b --factory-startup --python w09_blend.py -- <游戏 root> <source dir> <work dir> [fbx-only]
import bpy, sys, os, json, math, time
import numpy as np
from mathutils import Matrix, Vector
argv = sys.argv[sys.argv.index('--') + 1:]; G, SRC, WORK = argv[:3]; FBX_ONLY = 'fbx-only' in argv[3:]; sys.dont_write_bytecode = True
gp = lambda rel: os.path.join(G, rel.replace('/', os.sep)); R = 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-05-station-interior-v1/'; MAT = R + 'candidate-material-p1'; sys.path.insert(0, gp(MAT + '/source'))
import w08_plan as PL
T0 = time.time(); A5 = json.load(open(gp(PL.W05 + '/data/assembly.json'), encoding='utf-8')); A4 = json.load(open(gp(PL.W04 + '/data/assembly.json'), encoding='utf-8'))['sites']['outer_hub']
NEW = ['SM_W05_Counter', 'SM_W05_CounterBackboard', 'SM_W05_SupplyBooth', 'SM_W05_Bench']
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
SLOTS = {p['piece']: p['slots'] for p in A5['pieces']}; OLD = {}
for k, slots in SLOTS.items():
    OLD[k] = imp(gp((MAT if k in PL.UV_CHANGED else PL.W05) + '/fbx/' + k + '.fbx')); assert [m.name for m in OLD[k].materials] == slots, (k, [m.name for m in OLD[k].materials])
NME = {}; exported = {}
for k in NEW:
    z = np.load(os.path.join(WORK, 'npz', k + '.npz')); me = bpy.data.meshes.new(k + '_S1'); me.from_pydata(z['V'].tolist(), [], z['F'].tolist()); me.update()
    for s in SLOTS[k]: me.materials.append(bpy.data.materials[s])
    me.polygons.foreach_set('material_index', z['S'].astype(np.int32)); me.uv_layers.new(name='UV0').data.foreach_set('uv', z['UV'].astype(np.float32).reshape(-1)); me.polygons.foreach_set('use_smooth', np.ones(len(z['F']), bool)); me.set_sharp_from_angle(angle=math.radians(35.0)); me.update(); NME[k] = me
    ob = bpy.data.objects.new(k, me); SC.collection.objects.link(ob); bpy.context.view_layer.update()
    for o in SC.objects: o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob; bpy.ops.export_scene.fbx(filepath=os.path.join(WORK, 'fbx', k + '.fbx'), **KW); SC.collection.objects.unlink(ob); bpy.data.objects.remove(ob); exported[k] = {'triangles': len(me.polygons), 'materials': [m.name for m in me.materials]}
print('W09_BLEND fbx', sorted(exported), flush=True)
frames = []; RENDER = {'engine': 'Cycles CPU', 'samples': 48, 'size': [1280, 720], 'colour': 'AgX, exposure 0'}
if not FBX_ONLY:
    IMG = {}
    def img(path, cs):
        if path not in IMG: IMG[path] = bpy.data.images.load(path); IMG[path].colorspace_settings.name = cs
        return IMG[path]
    def lin(c): return [((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c]
    def tpath(rel): return gp(MAT + '/' + rel) if rel.startswith('textures/') else gp(rel)
    def surface(name):
        m = bpy.data.materials.get(name)
        if m: return m
        p = PL.INSTANCES[name]; t = PL.FLOOR_SET if p['set'] == 'floor' else PL.IND_SET; m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uv = nt.nodes.new('ShaderNodeUVMap')
        def tex(rel, cs): n = nt.nodes.new('ShaderNodeTexImage'); n.image = img(tpath(rel), cs); nt.links.new(uv.outputs['UV'], n.inputs['Vector']); return n
        bc = tex(t['bc'], 'sRGB'); mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs['Factor'].default_value = 1.0; nt.links.new(bc.outputs['Color'], mul.inputs['A']); mul.inputs['B'].default_value = (*lin(p['tintSrgb']), 1)
        nt.links.new(mul.outputs['Result'], b.inputs['Base Color']); orm = tex(t['orm'], 'Non-Color'); sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(orm.outputs['Color'], sep.inputs['Color'])
        rm = nt.nodes.new('ShaderNodeMath'); rm.operation = 'MULTIPLY'; rm.use_clamp = True; rm.inputs[1].default_value = p['roughnessScale']; nt.links.new(sep.outputs['Green'], rm.inputs[0]); nt.links.new(rm.outputs['Value'], b.inputs['Roughness']); b.inputs['Metallic'].default_value = p['metallic']
        nm = tex(t['n'], 'Non-Color'); sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(nm.outputs['Color'], sp.inputs['Color']); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(sp.outputs['Green'], inv.inputs[1])
        cm = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sp.outputs['Red'], cm.inputs['Red']); nt.links.new(inv.outputs['Value'], cm.inputs['Green']); nt.links.new(sp.outputs['Blue'], cm.inputs['Blue'])
        nn = nt.nodes.new('ShaderNodeNormalMap'); nn.inputs['Strength'].default_value = p['normalStrength']; nt.links.new(cm.outputs['Color'], nn.inputs['Color']); nt.links.new(nn.outputs['Normal'], b.inputs['Normal']); return m
    def sign(row):
        name = 'MI_W05P1_Sign@' + row; m = bpy.data.materials.get(name)
        if m: return m
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uv = nt.nodes.new('ShaderNodeUVMap'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Location'].default_value = (0, -PL.SIGN_INSTANCE['MI_W05P1_Sign']['perInstance'][row]['vOffset'], 0)
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(tpath(PL.SIGN_ATLAS['png']), 'sRGB'); nt.links.new(uv.outputs['UV'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], t.inputs['Vector']); nt.links.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.6; return m
    def flat(name, col):
        m = bpy.data.materials.get(name)
        if not m: m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.7
        return m
    def place(ob, e):
        Rm = PS @ Matrix((e['xAxisUe'], e['yAxisUe'], e['zAxisUe'])).transposed() @ PS; M = Rm.to_4x4() @ Matrix.Diagonal((e.get('scale', 1.0),) * 3).to_4x4(); M.translation = PS @ Vector(e['locationUeCm']); ob.matrix_world = M
    G5, G4 = A5['greyPreviewColours'], A4['greyPreviewColours']; GD = json.load(open(gp(PL.W05 + '/data/markers.json'), encoding='utf-8'))['guidance']; ROW = {g['instanceWhat']: g['id'] for g in GD}; BEF, AFT = [], []
    for e in A5['instances']:
        slots = SLOTS[e['piece']]; mats = [flat('GREY_' + s, G5[s]) for s in slots] if e['piece'] == PL.FROZEN_PIECE else [sign(ROW[e['what']]) if PL.bind(e['piece'], s) == 'MI_W05P1_Sign' else surface(PL.bind(e['piece'], s)) for s in slots]
        for tag, src in (('p0', OLD), ('s1', NME)):
            if tag == 's1' and e['piece'] not in NME: continue
            me = src[e['piece']].copy()
            for i, m in enumerate(mats): me.materials[i] = m
            ob = bpy.data.objects.new(e['id'].replace('/', '_') + '_' + tag, me); SC.collection.objects.link(ob); place(ob, e)
            if e['piece'] in NME: (BEF if tag == 'p0' else AFT).append(ob)
    M4 = {}
    for e in A4['instances']:
        if e['piece'] not in M4: M4[e['piece']] = imp(gp((PL.WIN if e['piece'] == 'SM_W04_Hub_Terminal' else PL.W04) + '/fbx/' + e['piece'] + '.fbx'))
        me = M4[e['piece']].copy()
        for i, m in enumerate(list(me.materials)): me.materials[i] = flat('GREY_' + m.name, G4.get(m.name, (0.42, 0.44, 0.46)))
        ob = bpy.data.objects.new('W04_' + e['id'].replace('/', '_'), me); SC.collection.objects.link(ob); place(ob, e)
    def boxmesh(name, lo, hi, mat):
        lo, hi = PS @ Vector(lo), PS @ Vector(hi); lo, hi = Vector(map(min, lo, hi)), Vector(map(max, lo, hi)); V = [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
        F = [t for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)) for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))]; me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.materials.append(mat); return me
    SC.collection.objects.link(bpy.data.objects.new('REF_Pad', boxmesh('REF_Pad', (-7000, -6000, -215), (7000, 6000, -165), flat('REF_Pad', (0.20, 0.21, 0.22))))); SC.collection.objects.link(bpy.data.objects.new('REF_Ship', boxmesh('REF_Ship', (-900, -362, -165), (905, 362, 284), flat('REF_Ship', (0.75, 0.74, 0.70)))))
    d = bpy.data.lights.new('SUN', 'SUN'); d.energy = 3.4; d.angle = math.radians(2.0); so = bpy.data.objects.new('SUN', d); SC.collection.objects.link(so); so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = (PS @ Vector((-0.42, -0.58, 0.70))).normalized().to_track_quat('Z', 'Y')
    LAMPS = (((0, 6800, 150), 4e5), ((0, 7800, 150), 4e5), ((0, 8750, 110), 3e5), ((0, 9450, 110), 4e5), ((-520, 10250, 250), 9e5), ((520, 10250, 250), 9e5), ((-520, 10850, 250), 9e5), ((520, 10850, 250), 9e5), ((1100, 10500, 90), 1.5e5))
    for k, (at, w) in enumerate(LAMPS): ld = bpy.data.lights.new('LAMP_%d' % k, 'POINT'); ld.energy = w; ld.shadow_soft_size = 30; lo = bpy.data.objects.new('LAMP_%d' % k, ld); SC.collection.objects.link(lo); lo.location = PS @ Vector(at)
    w = bpy.data.worlds.new('W'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.035, 0.04, 0.05, 1); SC.world = w
    SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 48; SC.cycles.use_denoising = True; SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.max_bounces = 5
    SC.render.resolution_x, SC.render.resolution_y, SC.render.resolution_percentage = 1280, 720, 100; SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGB'; SC.view_settings.view_transform = 'AgX'
    VIEWS = [('service', (-160, 10400, -5), (-60, 10950, -75), 85, ('before', 'after'), 'service area from 5 m in front of the counters: both counter modules and the board behind them'),
             ('supply', (740, 10470, -5), (1100, 10510, -25), 84, ('before', 'after'), 'supply window from the standing place, 2.6 m from the wall'),
             ('view', (-150, 10560, -5), (600, 9895, -25), 80, ('after',), 'view corner: bench and window on the berth side; the camera of candidate-material-p1, whose "after" frame is the "before" of this pair')]
    for vk, eye, tgt, fov, tags, what in VIEWS:
        cd = bpy.data.cameras.new(vk); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(fov); cd.clip_start = 5; cd.clip_end = 2.0e6; co = bpy.data.objects.new('CAM_' + vk, cd); SC.collection.objects.link(co)
        co.location = PS @ Vector(eye); co.rotation_mode = 'QUATERNION'; co.rotation_quaternion = (PS @ (Vector(tgt) - Vector(eye))).normalized().to_track_quat('-Z', 'Y'); SC.camera = co; row = {'view': vk, 'eyeUeCm': list(eye), 'targetUeCm': list(tgt), 'fovH': fov, 'what': what}
        for tag in tags:
            for o in BEF: o.hide_render = tag != 'before'
            for o in AFT: o.hide_render = tag != 'after'
            fn = 'W05S1_%s_%s.png' % (vk, tag); SC.render.filepath = os.path.join(WORK, 'frames', fn); t = time.time(); bpy.ops.render.render(write_still=True); row[tag] = 'frames/' + fn; print('W09_BLEND frame', fn, round(time.time() - t, 1), flush=True)
        frames.append(row)
    RENDER['lamps'] = [{'atUeCm': list(a), 'powerW': p} for a, p in LAMPS]
RENDER['note'] = 'author CPU preview, not an Unreal capture. Same cameras, author lamps, world and colour transform in both passes; nothing is hidden. Both passes use the candidate-material-p1 instances; only the four meshes differ. The pane and the WORLD-04 shell are flat grey in both passes.'
json.dump({'exported': exported, 'frames': frames, 'render': RENDER, 'blender': bpy.app.version_string, 'seconds': round(time.time() - T0, 1)}, open(os.path.join(WORK, 'data', 'export.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('W09_BLEND_OK', round(time.time() - T0, 1), flush=True)
