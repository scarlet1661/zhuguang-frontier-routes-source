# ART-WORLD-06 candidate-guidance-p0 (Claude, MAIN500): two same-camera before / after CPU pairs, each at 1280 x 720 and 1920 x 1080.
#   entry_trade   : just inside the hall door, looking at interior/022 (交易)          ~9.4 m
#   counter_berth : standing at the trade counter, turned back toward interior/021 (泊位) ~9.3 m
# Scene = the INSTALLED industrial assembly Content/Industrial495/Data/assembly.json (28 pieces; MAIN497 counters as installed; hall still grey -
# the MAIN498 candidate is not installed and is not used). Only rows 021 / 022 differ between before and after.
# Lights = the four installed Station434 point lights as WayfarerStationInterior.cpp sets them: colour (.89, .94, 1), no shadows, 1000 cm attenuation
# radius (UE inverse-square with the (1 - (d/R)^4)^2 window, done with a light node); same preview power and AgX view as MAIN497 / MAIN498 (exposure
# unchanged). Usage: run_bl.ps1 -Script g0_render.py -ScriptArgs "<work>|<source dir>|<tag>"
import bpy, sys, os, math
from mathutils import Matrix, Vector
from bpy_extras.object_utils import world_to_camera_view
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, SRCDIR, TAG = ARGS[:3]; sys.dont_write_bytecode = True; sys.path.insert(0, SRCDIR); import g0_common as C
W5 = os.path.join(C.W5, 'staging-p0'); W4 = os.path.join(C.GA, 'ART-WORLD-04-outer-belt-v1', 'staging-p0')
ASM = C.jl(C.ASM); GREY5 = C.jl(os.path.join(W5, 'data', 'assembly.json'))['greyPreviewColours']; GREY4 = C.jl(os.path.join(W4, 'data', 'assembly.json'))['sites']['outer_hub']['greyPreviewColours']
PS = Matrix(((0, 1, 0), (1, 0, 0), (0, 0, 1)))
ATL = {'BC': C.ATLAS['BC'], 'ORM': C.ATLAS['ORM'], 'N': C.ATLAS['N']}
def src_fbx(asset):
    nm = asset.rsplit('/', 1)[1]
    if asset.startswith('/Game/Station434/Meshes/'): return os.path.join(W5, 'fbx', nm + '.fbx')
    if asset.startswith('/Game/Industrial495/Interior/SM_W06I_Counter'): return os.path.join(C.CTR, 'fbx', nm + '.fbx')
    if asset.startswith('/Game/Industrial495/Interior/'): return os.path.join(C.IP, 'fbx', nm + '.fbx')
    if asset.startswith('/Game/Industrial495/Props/'): return os.path.join(C.PR, 'fbx', nm + '_LOD0.fbx')
    raise ValueError(asset)
def imp(path):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path); new = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']; assert len(new) == 1, path; me = new[0].data
    for o in [o for o in bpy.data.objects if o not in before]: bpy.data.objects.remove(o)
    return me
def flat(name, col, alpha=1.0):
    m = bpy.data.materials.get(name)
    if not m:
        m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.72
        if alpha < 1: b.inputs['Alpha'].default_value = alpha
    return m
IMG = {}
def img(path, cs):
    if path not in IMG: IMG[path] = bpy.data.images.load(path); IMG[path].colorspace_settings.name = cs
    return IMG[path]
def textured(name, bc, orm, nmap, rough_scale=1.0, const_rough=None):
    """M_C03_Exterior mirrored: BaseColor = BC * Tint(1), Roughness = ORM.G * RoughnessScale (white ORM -> constant), Metallic 0, normal from N or flat"""
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uv = nt.nodes.new('ShaderNodeUVMap')
    def tex(path, cs): n = nt.nodes.new('ShaderNodeTexImage'); n.image = img(path, cs); n.interpolation = 'Linear'; nt.links.new(uv.outputs['UV'], n.inputs['Vector']); return n
    nt.links.new(tex(bc, 'sRGB').outputs['Color'], b.inputs['Base Color']); b.inputs['Metallic'].default_value = 0.0
    if const_rough is not None: b.inputs['Roughness'].default_value = const_rough
    else:
        sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tex(orm, 'Non-Color').outputs['Color'], sep.inputs['Color']); rs = nt.nodes.new('ShaderNodeMath'); rs.operation = 'MULTIPLY'; rs.inputs[1].default_value = rough_scale
        nt.links.new(sep.outputs['Green'], rs.inputs[0]); nt.links.new(rs.outputs['Value'], b.inputs['Roughness'])
    if nmap:
        nm = tex(nmap, 'Non-Color'); sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(nm.outputs['Color'], sp.inputs['Color']); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(sp.outputs['Green'], inv.inputs[1])
        cm = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sp.outputs['Red'], cm.inputs['Red']); nt.links.new(inv.outputs['Value'], cm.inputs['Green']); nt.links.new(sp.outputs['Blue'], cm.inputs['Blue'])
        nn = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(cm.outputs['Color'], nn.inputs['Color']); nt.links.new(nn.outputs['Normal'], b.inputs['Normal'])
    return m
ATLAS_MAT = lambda: textured('MI_W06_Industrial_Atlas', ATL['BC'], ATL['ORM'], ATL['N'])
SIGN_MAT = lambda: textured('MI_W06I_Sign', os.path.join(WORK, 'textures', 'T_W06I_Signs_BC.png'), None, None, const_rough=C.SIGN_MI['RoughnessScale'])
def place(ob, e):
    R = PS @ Matrix((e['xAxisUe'], e['yAxisUe'], e['zAxisUe'])).transposed() @ PS; M = R.to_4x4(); M.translation = PS @ Vector(e['locationUeCm']); ob.matrix_world = M
def ue_world(e, local): return Vector(e['locationUeCm']) + Matrix((e['xAxisUe'], e['yAxisUe'], e['zAxisUe'])).transposed() @ Vector(local)
ROWS = {r['id']: r for r in ASM['pieces']}
PANEL = {sid: [ue_world(ROWS[sid], (x, -5.0, z)) for x, z in ((-58, -18), (58, -18), (58, 18), (-58, 18))] for sid in C.SIGNS}
CAMS = {'entry_trade': ('industrial_exchange/interior/022', Vector((0, 9960, -5))), 'counter_berth': ('industrial_exchange/interior/021', Vector((-316, 10760, -5)))}
CACHE = {}
def window_light(sc, k, L):
    ld = bpy.data.lights.new('LAMP%d' % k, 'POINT'); ld.energy = 2.0e6; ld.shadow_soft_size = 30; ld.color = (0.89, 0.94, 1.0); ld.use_shadow = False
    ld.use_nodes = True; nt = ld.node_tree; em = nt.nodes['Emission']; lp = nt.nodes.new('ShaderNodeLightPath')
    d = nt.nodes.new('ShaderNodeMath'); d.operation = 'DIVIDE'; d.inputs[1].default_value = 1000.0; nt.links.new(lp.outputs['Ray Length'], d.inputs[0])
    p4 = nt.nodes.new('ShaderNodeMath'); p4.operation = 'POWER'; p4.inputs[1].default_value = 4.0; nt.links.new(d.outputs[0], p4.inputs[0])
    om = nt.nodes.new('ShaderNodeMath'); om.operation = 'SUBTRACT'; om.inputs[0].default_value = 1.0; om.use_clamp = True; nt.links.new(p4.outputs[0], om.inputs[1])
    sq = nt.nodes.new('ShaderNodeMath'); sq.operation = 'POWER'; sq.inputs[1].default_value = 2.0; nt.links.new(om.outputs[0], sq.inputs[0]); nt.links.new(sq.outputs[0], em.inputs['Strength'])
    lo_ = bpy.data.objects.new('LAMP%d' % k, ld); lo_.location = PS @ Vector(L); sc.collection.objects.link(lo_)
def build(mode, cam_id, res):
    sc = bpy.data.scenes.new('%s_%s_%d' % (mode, cam_id, res[1])); sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 0.01
    for r in ASM['pieces']:
        sign = r['id'] in C.SIGNS and mode == 'after'
        path = os.path.join(WORK, 'fbx', C.SIGNS[r['id']]['variant'] + '.fbx') if sign else src_fbx(r['asset'])
        if path not in CACHE: CACHE[path] = imp(path)
        me = CACHE[path].copy()
        for i, m in enumerate(list(me.materials)):
            base = m.name.split('.')[0]
            if sign: me.materials[i] = SIGN_MAT() if base == 'MI_W05_GreyAccent' else ATLAS_MAT()
            elif r['asset'].startswith('/Game/Industrial495/Interior/SM_W06I_Counter'): me.materials[i] = ATLAS_MAT()
            else: me.materials[i] = flat('PANE', (0.10, 0.16, 0.20), 0.15) if r['asset'].endswith('SM_W05_Pane_View') else flat('G_' + base, GREY5.get(base, GREY4.get(base, (0.45, 0.46, 0.47))))
        ob = bpy.data.objects.new(r['id'].replace('/', '_'), me); sc.collection.objects.link(ob); place(ob, r)
    for k, L in enumerate(([0, 8750, 105], [0, 9450, 105], [-500, 10520, 245], [500, 10520, 245])): window_light(sc, k, L)
    w = bpy.data.worlds.new('W'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.02, 0.022, 0.025, 1); sc.world = w
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 40; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4; sc.view_settings.view_transform = 'AgX'
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100; sc.render.image_settings.file_format = 'PNG'
    cam = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.angle = math.radians(70); cam.data.clip_start = 2; cam.data.clip_end = 1.0e5; sc.collection.objects.link(cam); sc.camera = cam
    sid, eye = CAMS[cam_id]; tgt = sum(PANEL[sid], Vector()) / 4 + Vector((0, 0, -40)); q = (PS @ (tgt - eye)).normalized().to_track_quat('-Z', 'Y')
    cam.matrix_world = Matrix.Translation(PS @ eye) @ q.to_matrix().to_4x4()                    # set directly so the projection below needs no depsgraph update
    quad = [[round(c.x * res[0], 1), round((1 - c.y) * res[1], 1)] for c in (world_to_camera_view(sc, cam, PS @ v) for v in PANEL[sid])]
    os.makedirs(os.path.join(WORK, 'views', str(res[1])), exist_ok=True); fn = 'W06G_%s_%s_%s_CPU.png' % (cam_id, mode, TAG); sc.render.filepath = os.path.join(WORK, 'views', str(res[1]), fn)
    bpy.ops.render.render(write_still=True, scene=sc.name); print('G0_RENDER', res[1], fn, flush=True)
    return {'file': 'views/%d/%s' % (res[1], fn), 'camera': cam_id, 'sign': sid, 'text': C.SIGNS[sid]['text'], 'mode': mode, 'size': list(res), 'eyeUeCm': list(eye), 'targetUeCm': [round(x, 1) for x in tgt],
            'distanceCm': round((sum(PANEL[sid], Vector()) / 4 - eye).length, 1), 'fovH': 70, 'panelQuadPx': quad}
V = [build(mo, c, res) for res in ((1280, 720), (1920, 1080)) for c in CAMS for mo in ('before', 'after')]
C.jd({'tag': TAG, 'views': V, 'scene': 'installed Content/Industrial495/Data/assembly.json (28 pieces); only rows 021 / 022 differ',
      'lights': 'the four installed Station434 point lights: colour (.89,.94,1), no shadows, 1000 cm attenuation window, same preview power and AgX view in every frame (exposure unchanged)',
      'note': 'CPU preview, not an engine capture; CPU legibility is not an in-game pass'}, os.path.join(WORK, 'render.json'))
