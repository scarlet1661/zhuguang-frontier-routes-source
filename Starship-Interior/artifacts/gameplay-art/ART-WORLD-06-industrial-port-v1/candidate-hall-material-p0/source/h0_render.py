# ART-WORLD-06 candidate-hall-material-p0 (Claude, MAIN498): two same-camera before / after CPU pairs (hall entry, counter standing distance).
# Scene = the frozen MAIN495 interior-proposal-p0 assembly. In BOTH frames the counters / backboard are the MAIN497 candidates (c71490e1) on the
# frozen industrial atlas, so the only difference between before and after is interior/001 + /006. Lights = only the four installed Station434 point
# lights (same in both, no extra light, same view transform = exposure unchanged). Before: installed grey Station434 slot colours (WORLD-05 preview
# colours, staging-p0 floor UV). After: floor / walls on T_W06I_Hall with the instance Tint / RoughnessScale, flat normal; frame on the atlas.
# A third, analysis-only frame per camera (flat class IDs, 1 sample) gives the masks for the metrics in h0_check.py; it is not a view image.
# Usage: run_bl.ps1 -Script h0_render.py -ScriptArgs "<work>|<source dir>|<tag>"
import bpy, sys, os, math
from mathutils import Matrix, Vector
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, SRCDIR, TAG = ARGS[:3]; sys.dont_write_bytecode = True; sys.path.insert(0, SRCDIR); import h0_common as C
W5 = os.path.join(C.W5, 'staging-p0'); PR = os.path.join(C.W6, 'props-p0'); W4 = os.path.join(C.GA, 'ART-WORLD-04-outer-belt-v1', 'staging-p0')
PROP = C.jl(os.path.join(C.IP, 'data', 'proposal.json')); GREY5 = C.jl(os.path.join(W5, 'data', 'assembly.json'))['greyPreviewColours']; GREY4 = C.jl(os.path.join(W4, 'data', 'assembly.json'))['sites']['outer_hub']['greyPreviewColours']
INST = C.jl(os.path.join(WORK, 'instances.json'))
CTRV = {'SM_W05_Counter': os.path.join(C.CTR, 'fbx', 'SM_W06I_Counter.fbx'), 'SM_W05_CounterBackboard': os.path.join(C.CTR, 'fbx', 'SM_W06I_CounterBackboard.fbx')}
CTRMI = {'MI_W05_GreyWall': 'MI_W06_Industrial_Hull', 'MI_W05_GreyAccent': 'MI_W06_Industrial_Hull', 'MI_W05_GreyDark': 'MI_W06_Industrial_Frame'}
HALLMI = {'MI_W05_GreyFloor': 'MI_W06I_HallFloor', 'MI_W05_GreyWall': 'MI_W06I_HallWall', 'MI_W05_GreyDark': 'MI_W06_Industrial_Frame'}
IDCOL = {'MI_W05_GreyFloor': (1, 0, 0), 'MI_W05_GreyWall': (0, 1, 0), 'MI_W05_GreyDark': (0, 0, 1)}
PS = Matrix(((0, 1, 0), (1, 0, 0), (0, 0, 1)))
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
def emit(name, col):
    m = bpy.data.materials.get(name)
    if not m:
        m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); e = nt.nodes.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (*col, 1); e.inputs['Strength'].default_value = 1.0
        o = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(e.outputs['Emission'], o.inputs['Surface'])
    return m
IMG = {}
def img(path, cs):
    if path not in IMG: IMG[path] = bpy.data.images.load(path); IMG[path].colorspace_settings.name = cs
    return IMG[path]
def textured(name):
    """UE M_C03_Exterior mirrored: BaseColor = BC * Tint, Roughness = ORM.G * RoughnessScale, Metallic = ORM.B * MetallicScale, normal = N (flat for the hall)."""
    m = bpy.data.materials.get(name)
    if m: return m
    spec = INST[name]; m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uv = nt.nodes.new('ShaderNodeUVMap')
    def tex(path, cs): n = nt.nodes.new('ShaderNodeTexImage'); n.image = img(path, cs); n.extension = 'REPEAT'; nt.links.new(uv.outputs['UV'], n.inputs['Vector']); return n
    tint = nt.nodes.new('ShaderNodeMix'); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'; tint.inputs['Factor'].default_value = 1.0
    nt.links.new(tex(spec['BC'], 'sRGB').outputs['Color'], tint.inputs[6]); tint.inputs[7].default_value = (*spec['Tint'], 1); nt.links.new(tint.outputs[2], b.inputs['Base Color'])
    sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tex(spec['ORM'], 'Non-Color').outputs['Color'], sep.inputs['Color'])
    rs = nt.nodes.new('ShaderNodeMath'); rs.operation = 'MULTIPLY'; rs.inputs[1].default_value = spec['RoughnessScale']; nt.links.new(sep.outputs['Green'], rs.inputs[0]); nt.links.new(rs.outputs['Value'], b.inputs['Roughness'])
    ms = nt.nodes.new('ShaderNodeMath'); ms.operation = 'MULTIPLY'; ms.inputs[1].default_value = spec['MetallicScale']; nt.links.new(sep.outputs['Blue'], ms.inputs[0]); nt.links.new(ms.outputs['Value'], b.inputs['Metallic'])
    if spec['N']:
        nm = tex(spec['N'], 'Non-Color'); sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(nm.outputs['Color'], sp.inputs['Color']); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(sp.outputs['Green'], inv.inputs[1])
        cm = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sp.outputs['Red'], cm.inputs['Red']); nt.links.new(inv.outputs['Value'], cm.inputs['Green']); nt.links.new(sp.outputs['Blue'], cm.inputs['Blue'])
        nn = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(cm.outputs['Color'], nn.inputs['Color']); nt.links.new(nn.outputs['Normal'], b.inputs['Normal'])
    return m
def place(ob, e):
    R = PS @ Matrix((e['xAxisUe'], e['yAxisUe'], e['zAxisUe'])).transposed() @ PS; M = R.to_4x4(); M.translation = PS @ Vector(e['locationUeCm']); ob.matrix_world = M
CAMS = {'entry': (Vector((0, 9990, -5)), Vector((-120, 11100, -75))), 'counter': (Vector((-316, 10780, -5)), Vector((1000, 10480, -40)))}
CACHE = {}
def build(mode, cam_id):
    sc = bpy.data.scenes.new('%s_%s' % (mode, cam_id)); sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 0.01
    for r in PROP['pieces']:
        nm = r['asset'].rsplit('/', 1)[1]; hall = nm in C.VARIANT; ctr = nm in CTRV
        if hall: path = os.path.join(WORK, 'fbx', C.VARIANT[nm] + '.fbx') if mode == 'after' else C.INSTALLED_SRC[nm][0]
        elif ctr: path = CTRV[nm]
        else: path = os.path.join(W5, 'fbx', nm + '.fbx') if r['status'] == 'reuse' else (os.path.join(PR, 'fbx', nm + '_LOD0.fbx') if r['status'] == 'proposal-prop' else os.path.join(C.IP, 'fbx', nm + '.fbx'))
        if path not in CACHE: CACHE[path] = imp(path)
        me = CACHE[path].copy()
        for i, m in enumerate(list(me.materials)):
            base = m.name.split('.')[0]
            if mode == 'ids': me.materials[i] = emit('ID_' + base, IDCOL[base]) if hall else emit('ID_other', (0, 0, 0))
            elif hall and mode == 'after': me.materials[i] = textured(HALLMI[base])
            elif ctr: me.materials[i] = textured(CTRMI[base])
            else: me.materials[i] = flat('PANE', (0.10, 0.16, 0.20), 0.15) if nm == 'SM_W05_Pane_View' else flat('G_' + base, GREY5.get(base, GREY4.get(base, (0.45, 0.46, 0.47))))
        ob = bpy.data.objects.new(r['id'].replace('/', '_'), me); sc.collection.objects.link(ob); place(ob, r)
    if mode != 'ids':
        for k, L in enumerate(([0, 8750, 105], [0, 9450, 105], [-500, 10520, 245], [500, 10520, 245])):
            ld = bpy.data.lights.new('LAMP%d' % k, 'POINT'); ld.energy = 2.0e6; ld.shadow_soft_size = 30; lo_ = bpy.data.objects.new('LAMP%d' % k, ld); lo_.location = PS @ Vector(L); sc.collection.objects.link(lo_)
    w = bpy.data.worlds.new('W'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.02, 0.022, 0.025, 1) if mode != 'ids' else (0, 0, 0, 1); sc.world = w
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.render.resolution_x, sc.render.resolution_y = 960, 540; sc.render.image_settings.file_format = 'PNG'
    if mode == 'ids': sc.cycles.samples = 1; sc.cycles.use_denoising = False; sc.cycles.max_bounces = 0; sc.render.filter_size = 0.01; sc.view_settings.view_transform = 'Standard'
    else: sc.cycles.samples = 40; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4; sc.view_settings.view_transform = 'AgX'
    cam = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.angle = math.radians(70); cam.data.clip_start = 2; cam.data.clip_end = 1.0e5; sc.collection.objects.link(cam); sc.camera = cam
    eye, tgt = CAMS[cam_id]; cam.location = PS @ eye; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = (PS @ (tgt - eye)).normalized().to_track_quat('-Z', 'Y')
    sub = 'views' if mode != 'ids' else 'analysis'; os.makedirs(os.path.join(WORK, sub), exist_ok=True); fn = 'W06H_%s_%s_%s_CPU.png' % (cam_id, mode, TAG); sc.render.filepath = os.path.join(WORK, sub, fn); bpy.ops.render.render(write_still=True, scene=sc.name); print('H0_RENDER', fn, flush=True)
    return {'file': sub + '/' + fn, 'camera': cam_id, 'mode': mode, 'eyeUeCm': list(eye), 'targetUeCm': list(tgt), 'fovH': 70, 'size': [960, 540]}
V = [build(mo, c) for c in CAMS for mo in ('ids', 'before', 'after')]
C.jd({'tag': TAG, 'views': V, 'lights': 'the four installed Station434 point lights only, same preview power in both frames; AgX view transform in both (exposure unchanged)',
      'counters': 'MAIN497 candidates SM_W06I_Counter / SM_W06I_CounterBackboard in both frames', 'note': 'CPU preview, not an engine capture; UE ambient occlusion (ORM.R) affects only indirect light and is not applied here'}, os.path.join(WORK, 'render.json'))
