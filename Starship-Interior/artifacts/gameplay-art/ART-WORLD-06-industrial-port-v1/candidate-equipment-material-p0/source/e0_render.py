# ART-WORLD-06 candidate-equipment-material-p0 (Claude, MAIN503): two same-camera before / after CPU pairs at normal walking distance, 1280 x 720.
#   rack     : from the hall walkway, ~6.5 m to industrial_exchange/interior/p03 (parts rack)
#   cabinet  : from the hall walkway, ~6 m to interior/p04 (power cabinet)
# Scene = the INSTALLED industrial assembly (Content/Industrial495/Data/assembly.json, 4849a67a: hall, counters and the two signs already bound to their
# private candidates). Only p03 / p04 differ between before and after; LOD0 in both. Lights: the four Station434 point lights with the installed rule
# (no shadows, 1000 cm window, colour .89/.94/1) at the same preview power as MAIN500 - engineering is still calibrating the photometric value, so the
# brightness is a preview calibration and the frames are no in-game conclusion. Usage: run_bl.ps1 -Script e0_render.py -ScriptArgs "<work>|<source dir>|<tag>"
import bpy, sys, os, math
from mathutils import Matrix, Vector
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, SRCDIR, TAG = ARGS[:3]; sys.dont_write_bytecode = True; sys.path.insert(0, SRCDIR); import e0_common as C
W5 = os.path.join(C.GA, 'ART-WORLD-05-station-interior-v1', 'staging-p0'); W4 = os.path.join(C.GA, 'ART-WORLD-04-outer-belt-v1', 'staging-p0'); HALL = os.path.join(C.W6, 'candidate-hall-material-p0'); GUI = os.path.join(C.W6, 'candidate-guidance-p0'); IP = os.path.join(C.W6, 'interior-proposal-p0')
ASMP = os.path.join(C.LAB, 'Content', 'Industrial495', 'Data', 'assembly.json'); assert C.sha(ASMP) == C.contract()['assemblySHA256']; ASM = C.jl(ASMP)
GREY5 = C.jl(os.path.join(W5, 'data', 'assembly.json'))['greyPreviewColours']; GREY4 = C.jl(os.path.join(W4, 'data', 'assembly.json'))['sites']['outer_hub']['greyPreviewColours']
HB = C.jl(os.path.join(HALL, 'data', 'bindings.json'))['instances']
PS = Matrix(((0, 1, 0), (1, 0, 0), (0, 0, 1)))
def src_fbx(asset, after):
    nm = asset.rsplit('/', 1)[1]
    if asset.startswith('/Game/Station434/Meshes/'): return os.path.join(W5, 'fbx', nm + '.fbx')
    if nm.startswith('SM_W06I_Counter'): return os.path.join(C.CTR, 'fbx', nm + '.fbx')
    if nm.startswith('SM_W06I_Hall'): return os.path.join(HALL, 'fbx', nm + '.fbx')
    if nm.startswith('SM_W06I_SignBlade'): return os.path.join(GUI, 'fbx', nm + '.fbx')
    if asset.startswith('/Game/Industrial495/Interior/'): return os.path.join(IP, 'fbx', nm + '.fbx')
    if asset.startswith('/Game/Industrial495/Props/'): return os.path.join(WORK, 'fbx', nm.replace('SM_W06_Prop_', 'SM_W06I_Prop_') + '_LOD0.fbx') if after else os.path.join(C.PR, 'fbx', nm + '_LOD0.fbx')
    raise ValueError(asset)
def imp(path):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path); new = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']; assert len(new) == 1, path; me = new[0].data
    for o in [o for o in bpy.data.objects if o not in before]: bpy.data.objects.remove(o)
    if me.uv_layers.get('UV0'): me.uv_layers.active = me.uv_layers['UV0']
    return me
def flat(name, col, rough=0.72, metal=0.0, alpha=1.0):
    m = bpy.data.materials.get(name)
    if not m:
        m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
        if alpha < 1: b.inputs['Alpha'].default_value = alpha
    return m
IMG = {}
def img(path, cs):
    if path not in IMG: IMG[path] = bpy.data.images.load(path); IMG[path].colorspace_settings.name = cs
    return IMG[path]
def textured(name, bc, orm=None, nmap=None, tint=(1, 1, 1), rough_scale=1.0, const_rough=None):
    """M_C03_Exterior mirrored on UV0: BaseColor = BC * Tint, Roughness = ORM.G * RoughnessScale (or constant), Metallic 0, normal from N (else flat)"""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UV0'
    def tex(path, cs): n = nt.nodes.new('ShaderNodeTexImage'); n.image = img(path, cs); n.extension = 'REPEAT'; nt.links.new(uv.outputs['UV'], n.inputs['Vector']); return n
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'; mix.blend_type = 'MULTIPLY'; mix.inputs['Factor'].default_value = 1.0; nt.links.new(tex(bc, 'sRGB').outputs['Color'], mix.inputs[6]); mix.inputs[7].default_value = (*tint, 1); nt.links.new(mix.outputs[2], b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = 0.0
    if const_rough is not None: b.inputs['Roughness'].default_value = const_rough
    else:
        sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tex(orm, 'Non-Color').outputs['Color'], sep.inputs['Color']); rs = nt.nodes.new('ShaderNodeMath'); rs.operation = 'MULTIPLY'; rs.inputs[1].default_value = rough_scale
        nt.links.new(sep.outputs['Green'], rs.inputs[0]); nt.links.new(rs.outputs['Value'], b.inputs['Roughness'])
    if nmap:
        nm = tex(nmap, 'Non-Color'); sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(nm.outputs['Color'], sp.inputs['Color']); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(sp.outputs['Green'], inv.inputs[1])
        cm = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sp.outputs['Red'], cm.inputs['Red']); nt.links.new(inv.outputs['Value'], cm.inputs['Green']); nt.links.new(sp.outputs['Blue'], cm.inputs['Blue'])
        nn = nt.nodes.new('ShaderNodeNormalMap'); nn.uv_map = 'UV0'; nt.links.new(cm.outputs['Color'], nn.inputs['Color']); nt.links.new(nn.outputs['Normal'], b.inputs['Normal'])
    return m
ATLAS = lambda: textured('ATLAS', C.ATLAS['BC'], C.ATLAS['ORM'], C.ATLAS['N'])
def hall_mat(base):
    if base == 'MI_W05_GreyDark': return ATLAS()
    k = {'MI_W05_GreyFloor': 'MI_W06I_HallFloor', 'MI_W05_GreyWall': 'MI_W06I_HallWall'}[base]; s = HB[k]
    return textured(k, os.path.join(HALL, 'textures', 'T_W06I_Hall_BC.png'), os.path.join(HALL, 'textures', 'T_W06I_Hall_ORM.png'), None, tuple(s['Tint']), s['RoughnessScale'])
SIGN = lambda: textured('SIGN', os.path.join(GUI, 'textures', 'T_W06I_Signs_BC.png'), const_rough=0.6)
STAND = {'MI_W04_GreyStructure': ((0.42, 0.44, 0.46), 0.66, 0.0), 'MI_W04_GreyDark': ((0.13, 0.14, 0.16), 0.6, 0.0), 'MI_mat_0003': ((0.53, 0.55, 0.55), 0.45, 1.0)}
def place(ob, e):
    R = PS @ Matrix((e['xAxisUe'], e['yAxisUe'], e['zAxisUe'])).transposed() @ PS; M = R.to_4x4(); M.translation = PS @ Vector(e['locationUeCm']); ob.matrix_world = M
def window_light(sc, k, L):
    ld = bpy.data.lights.new('LAMP%d' % k, 'POINT'); ld.energy = 2.0e6; ld.shadow_soft_size = 30; ld.color = (0.89, 0.94, 1.0); ld.use_shadow = False
    ld.use_nodes = True; nt = ld.node_tree; em = nt.nodes['Emission']; lp = nt.nodes.new('ShaderNodeLightPath')
    d = nt.nodes.new('ShaderNodeMath'); d.operation = 'DIVIDE'; d.inputs[1].default_value = 1000.0; nt.links.new(lp.outputs['Ray Length'], d.inputs[0])
    p4 = nt.nodes.new('ShaderNodeMath'); p4.operation = 'POWER'; p4.inputs[1].default_value = 4.0; nt.links.new(d.outputs[0], p4.inputs[0])
    om = nt.nodes.new('ShaderNodeMath'); om.operation = 'SUBTRACT'; om.inputs[0].default_value = 1.0; om.use_clamp = True; nt.links.new(p4.outputs[0], om.inputs[1])
    sq = nt.nodes.new('ShaderNodeMath'); sq.operation = 'POWER'; sq.inputs[1].default_value = 2.0; nt.links.new(om.outputs[0], sq.inputs[0]); nt.links.new(sq.outputs[0], em.inputs['Strength'])
    lo_ = bpy.data.objects.new('LAMP%d' % k, ld); lo_.location = PS @ Vector(L); sc.collection.objects.link(lo_)
def id_atlas():
    """analysis only: the props emit the atlas BaseColor through their UV0 (closest texel), so each pixel names its patch (41 / 65 / 128)"""
    m = bpy.data.materials.get('ID_ATLAS')
    if m: return m
    m = bpy.data.materials.new('ID_ATLAS'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UV0'; t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(C.ATLAS['BC'], 'sRGB'); t.interpolation = 'Closest'
    e = nt.nodes.new('ShaderNodeEmission'); o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(uv.outputs['UV'], t.inputs['Vector']); nt.links.new(t.outputs['Color'], e.inputs['Color']); nt.links.new(e.outputs['Emission'], o.inputs['Surface']); return m
def id_other():
    m = bpy.data.materials.get('ID_OTHER')
    if m: return m
    m = bpy.data.materials.new('ID_OTHER'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (1, 0, 1, 1); o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs['Emission'], o.inputs['Surface']); return m
CAMS = {'rack': (Vector((300, 10330, -5)), Vector((918, 10500, -75))), 'cabinet': (Vector((380, 10690, -5)), Vector((944, 10880, -85)))}
CACHE = {}
def build(mode, cam_id):
    sc = bpy.data.scenes.new('%s_%s' % (mode, cam_id)); sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 0.01; after = mode in ('after', 'ids')
    for r in ASM['pieces']:
        a = r['asset']; nm = a.rsplit('/', 1)[1]; path = src_fbx(a, after)
        if path not in CACHE: CACHE[path] = imp(path)
        me = CACHE[path].copy()
        for i, m in enumerate(list(me.materials)):
            base = m.name.split('.')[0]
            if mode == 'ids': me.materials[i] = id_atlas() if '/Props/' in a else id_other(); continue
            if '/Props/' in a: me.materials[i] = ATLAS() if after else flat('P_' + base, GREY4.get(base, STAND[base][0]), STAND[base][1], STAND[base][2])
            elif nm.startswith('SM_W06I_Hall'): me.materials[i] = hall_mat(base)
            elif nm.startswith('SM_W06I_SignBlade'): me.materials[i] = SIGN() if base == 'MI_W05_GreyAccent' else ATLAS()
            elif nm.startswith('SM_W06I_Counter'): me.materials[i] = ATLAS()
            else: me.materials[i] = flat('PANE', (0.10, 0.16, 0.20), alpha=0.15) if nm == 'SM_W05_Pane_View' else flat('G_' + base, GREY5.get(base, GREY4.get(base, (0.45, 0.46, 0.47))))
        ob = bpy.data.objects.new(r['id'].replace('/', '_'), me); sc.collection.objects.link(ob); place(ob, r)
    for k, L in enumerate(([0, 8750, 105], [0, 9450, 105], [-500, 10520, 245], [500, 10520, 245])): window_light(sc, k, L)
    w = bpy.data.worlds.new('W'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.02, 0.022, 0.025, 1) if mode != 'ids' else (0, 0, 0, 1); sc.world = w
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 40; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4; sc.view_settings.view_transform = 'AgX'
    if mode == 'ids': sc.cycles.samples = 1; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 0; sc.render.filter_size = 0.01; sc.view_settings.view_transform = 'Standard'
    sc.render.resolution_x, sc.render.resolution_y = 1280, 720; sc.render.image_settings.file_format = 'PNG'
    cam = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.angle = math.radians(70); cam.data.clip_start = 2; cam.data.clip_end = 1.0e5; sc.collection.objects.link(cam); sc.camera = cam
    eye, tgt = CAMS[cam_id]; cam.matrix_world = Matrix.Translation(PS @ eye) @ (PS @ (tgt - eye)).normalized().to_track_quat('-Z', 'Y').to_matrix().to_4x4()
    sub = 'analysis' if mode == 'ids' else 'views'; os.makedirs(os.path.join(WORK, sub), exist_ok=True); fn = 'W06E_%s_%s_%s_CPU.png' % (cam_id, mode, TAG); sc.render.filepath = os.path.join(WORK, sub, fn); bpy.ops.render.render(write_still=True, scene=sc.name); print('E0_RENDER', fn, flush=True)
    return {'file': sub + '/' + fn, 'camera': cam_id, 'mode': mode, 'eyeUeCm': list(eye), 'targetUeCm': list(tgt), 'distanceCm': round((tgt - eye).length, 1), 'fovH': 70, 'size': [1280, 720], 'lod': 0}
MODES = ARGS[3].split(',') if len(ARGS) > 3 and ARGS[3] else ['before', 'after']
V = [build(mo, c) for c in CAMS for mo in MODES]
if MODES == ['ids']: C.jd({'tag': TAG, 'views': V, 'note': 'analysis-only class frames (atlas BaseColor emitted through UV0, everything else magenta); not view images'}, os.path.join(WORK, 'render-ids.json')); sys.exit(0)
C.jd({'tag': TAG, 'views': V, 'scene': 'installed Content/Industrial495/Data/assembly.json 4849a67a; only p03 / p04 differ (LOD0)', 'lights': 'four Station434 point lights, installed rule (no shadows, 1000 cm window), MAIN500 preview power; engineering owns the photometric calibration',
      'before': 'props-p0 LOD0 with the installed grey slot colours (WORLD-04 preview tints; MI_mat_0003 metal stand-in)', 'note': 'CPU preview, not an in-game conclusion'}, os.path.join(WORK, 'render.json'))
