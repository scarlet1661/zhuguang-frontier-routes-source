# ART-WORLD-06 candidate-counter-material-p0 (Claude, MAIN497): one before / after CPU pair at normal trade-counter distance.
# Scene = the frozen MAIN495 interior-proposal-p0 assembly with the counters and backboard taken from WORLD-05 candidate-service-p1 (both frames);
# lights = only the four installed Station434 point lights (same in both frames, no extra light). Before: the installed grey Station434 slot
# colours (WORLD-05 preview colours); after: the two variants on the frozen industrial atlas (structure-family slots -> MI_W06_Industrial_Hull,
# dark-family -> MI_W06_Industrial_Frame), everything else unchanged. Usage: run_bl.ps1 -Script c9_render.py -ScriptArgs "<work>|<source dir>|<tag>"
import bpy, sys, os, json, math
from mathutils import Matrix, Vector
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, SRCDIR, TAG = ARGS[:3]; sys.dont_write_bytecode = True; sys.path.insert(0, SRCDIR); import c9_common as C
W5 = os.path.join(C.GA, 'ART-WORLD-05-station-interior-v1', 'staging-p0'); IP = os.path.join(C.W6, 'interior-proposal-p0'); PR = os.path.join(C.W6, 'props-p0'); W4 = os.path.join(C.GA, 'ART-WORLD-04-outer-belt-v1', 'staging-p0')
PROP = C.jl(os.path.join(IP, 'data', 'proposal.json')); GREY5 = C.jl(os.path.join(W5, 'data', 'assembly.json'))['greyPreviewColours']; GREY4 = C.jl(os.path.join(W4, 'data', 'assembly.json'))['sites']['outer_hub']['greyPreviewColours']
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
IMG = {}
def img(k, cs):
    if k not in IMG: IMG[k] = bpy.data.images.load(C.TEX[k]); IMG[k].colorspace_settings.name = cs
    return IMG[k]
def textured(name):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uv = nt.nodes.new('ShaderNodeUVMap')
    def tex(k, cs): n = nt.nodes.new('ShaderNodeTexImage'); n.image = img(k, cs); nt.links.new(uv.outputs['UV'], n.inputs['Vector']); return n
    nt.links.new(tex('BC', 'sRGB').outputs['Color'], b.inputs['Base Color']); sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tex('ORM', 'Non-Color').outputs['Color'], sep.inputs['Color']); nt.links.new(sep.outputs['Green'], b.inputs['Roughness'])
    nm = tex('N', 'Non-Color'); sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(nm.outputs['Color'], sp.inputs['Color']); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(sp.outputs['Green'], inv.inputs[1])
    cm = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sp.outputs['Red'], cm.inputs['Red']); nt.links.new(inv.outputs['Value'], cm.inputs['Green']); nt.links.new(sp.outputs['Blue'], cm.inputs['Blue'])
    nn = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(cm.outputs['Color'], nn.inputs['Color']); nt.links.new(nn.outputs['Normal'], b.inputs['Normal']); return m
def place(ob, e):
    R = PS @ Matrix((e['xAxisUe'], e['yAxisUe'], e['zAxisUe'])).transposed() @ PS; M = R.to_4x4(); M.translation = PS @ Vector(e['locationUeCm']); ob.matrix_world = M
MI = {'MI_W05_GreyWall': 'MI_W06_Industrial_Hull', 'MI_W05_GreyAccent': 'MI_W06_Industrial_Hull', 'MI_W05_GreyDark': 'MI_W06_Industrial_Frame'}
CACHE = {}
def build(after):
    sc = bpy.data.scenes.new('after' if after else 'before'); sc.unit_settings.system = 'METRIC'; sc.unit_settings.scale_length = 0.01
    for r in PROP['pieces']:
        nm = r['asset'].rsplit('/', 1)[1]; tgt = nm in C.VARIANT
        path = (os.path.join(WORK, 'fbx', C.VARIANT[nm] + '.fbx') if after else C.SRC[nm][0]) if tgt else (os.path.join(W5, 'fbx', nm + '.fbx') if r['status'] == 'reuse' else (os.path.join(PR, 'fbx', nm + '_LOD0.fbx') if r['status'] == 'proposal-prop' else os.path.join(IP, 'fbx', nm + '.fbx')))
        if path not in CACHE: CACHE[path] = imp(path)
        me = CACHE[path].copy()
        for i, m in enumerate(list(me.materials)):
            base = m.name.split('.')[0]
            me.materials[i] = textured(MI[base]) if (after and tgt) else (flat('PANE', (0.10, 0.16, 0.20), 0.15) if nm == 'SM_W05_Pane_View' else flat('G_' + base, GREY5.get(base, GREY4.get(base, (0.45, 0.46, 0.47)))))
        ob = bpy.data.objects.new(r['id'].replace('/', '_'), me); sc.collection.objects.link(ob); place(ob, r)
    for k, L in enumerate(([0, 8750, 105], [0, 9450, 105], [-500, 10520, 245], [500, 10520, 245])):
        ld = bpy.data.lights.new('LAMP%d' % k, 'POINT'); ld.energy = 2.0e6; ld.shadow_soft_size = 30; lo_ = bpy.data.objects.new('LAMP%d' % k, ld); lo_.location = PS @ Vector(L); sc.collection.objects.link(lo_)
    w = bpy.data.worlds.new('W'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.02, 0.022, 0.025, 1); sc.world = w
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 40; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 4; sc.view_settings.view_transform = 'AgX'
    sc.render.resolution_x, sc.render.resolution_y = 960, 540; sc.render.image_settings.file_format = 'PNG'
    cam = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.angle = math.radians(70); cam.data.clip_start = 2; cam.data.clip_end = 1.0e5; sc.collection.objects.link(cam); sc.camera = cam
    eye, tgt = Vector((-150, 10560, -5)), Vector((-260, 11050, -50)); cam.location = PS @ eye; cam.rotation_mode = 'QUATERNION'; cam.rotation_quaternion = (PS @ (tgt - eye)).normalized().to_track_quat('-Z', 'Y')
    os.makedirs(os.path.join(WORK, 'views'), exist_ok=True); fn = 'W06C_counter_%s_%s_CPU.png' % ('after' if after else 'before', TAG); sc.render.filepath = os.path.join(WORK, 'views', fn); bpy.ops.render.render(write_still=True, scene=sc.name); print('C9_RENDER', fn, flush=True)
    return {'file': fn, 'eyeUeCm': list(eye), 'targetUeCm': list(tgt), 'fovH': 70, 'size': [960, 540]}
V = [build(False), build(True)]
C.jd({'tag': TAG, 'views': V, 'lights': 'the four installed Station434 point lights only, same preview power in both frames', 'note': 'CPU preview, not an engine capture'}, os.path.join(WORK, 'render.json'))
