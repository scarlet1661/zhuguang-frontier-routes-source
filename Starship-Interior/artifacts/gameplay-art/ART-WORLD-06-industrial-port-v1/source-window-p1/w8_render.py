# ART-WORLD-06 candidate-window-p1 (Claude, MAIN496): two 640 x 360 CPU views of the industrial port with the open industrial terminal.
#   exterior - from the pad toward the terminal front and the opening (industrial variants from the frozen candidate-exterior-p0, terminal = the
#              new private FBX, everything else as MAIN495: WORLD-04 assembly, reused units flat grey);
#   interior - from the observation bench through the pane toward the berth, MAIN495 interior assembly, the four installed point lights.
# Materials preview the frozen industrial set read-only (BaseColor x tint, ORM roughness, DirectX normal). Usage: run_bl.ps1 -Script w8_render.py -ScriptArgs "<work>|<source dir>"
import bpy, sys, os, json, math
from mathutils import Matrix, Vector
ARGS = sys.argv[sys.argv.index('--') + 1:]; WORK, SRCDIR = ARGS[0], ARGS[1]; sys.dont_write_bytecode = True; sys.path.insert(0, SRCDIR); import w8_common as C
W4 = os.path.join(C.GA, 'ART-WORLD-04-outer-belt-v1', 'staging-p0'); W5 = os.path.join(C.GA, 'ART-WORLD-05-station-interior-v1', 'staging-p0'); IP = os.path.join(C.W6, 'interior-proposal-p0'); PR = os.path.join(C.W6, 'props-p0')
ASM = C.jl(os.path.join(W4, 'data', 'assembly.json')); SITE = ASM['sites']['outer_hub']; GREY = SITE['greyPreviewColours']; GREY5 = C.jl(os.path.join(W5, 'data', 'assembly.json'))['greyPreviewColours']; PROP = C.jl(os.path.join(IP, 'data', 'proposal.json'))
EXP0 = C.jl(os.path.join(W4, 'data', 'export.json')); PS = Matrix(((0, 1, 0), (1, 0, 0), (0, 0, 1)))
VAR = {p: os.path.join(C.IND, 'fbx', 'SM_W06_Industrial_' + p.split('_')[-1] + '.fbx') for p in ('SM_W04_Hub_Tower', 'SM_W04_Hub_Spine', 'SM_W04_Hub_CargoBay', 'SM_W04_Hub_SolarBoom', 'SM_W04_Hub_SupplyArm')}
VAR['SM_W04_Hub_Terminal'] = os.path.join(WORK, 'fbx', 'SM_W06_Industrial_TerminalWindow.fbx')
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
SC = bpy.context.scene; SC.unit_settings.system = 'METRIC'; SC.unit_settings.scale_length = 0.01
def imp(path):
    before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=path); new = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']; assert len(new) == 1, path; me = new[0].data
    for o in [o for o in bpy.data.objects if o not in before]: bpy.data.objects.remove(o)
    return me
def lin(c): return [((v + 0.055) / 1.055) ** 2.4 if v > 0.04045 else v / 12.92 for v in c]
def flat(name, col, alpha=1.0):
    m = bpy.data.materials.get(name)
    if not m:
        m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.72
        if alpha < 1: b.inputs['Alpha'].default_value = alpha
    return m
IMG = {}
def img(fn, cs):
    if fn not in IMG: IMG[fn] = bpy.data.images.load(os.path.join(C.IND, 'textures', fn)); IMG[fn].colorspace_settings.name = cs
    return IMG[fn]
def textured(name):
    m = bpy.data.materials.get(name)
    if m: return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uv = nt.nodes.new('ShaderNodeUVMap')
    def tex(fn, cs): n = nt.nodes.new('ShaderNodeTexImage'); n.image = img(fn, cs); nt.links.new(uv.outputs['UV'], n.inputs['Vector']); return n
    nt.links.new(tex('T_W06_Industrial_BC.png', 'sRGB').outputs['Color'], b.inputs['Base Color']); sep = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(tex('T_W06_Industrial_ORM.png', 'Non-Color').outputs['Color'], sep.inputs['Color']); nt.links.new(sep.outputs['Green'], b.inputs['Roughness'])
    nm = tex('T_W06_Industrial_N.png', 'Non-Color'); sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(nm.outputs['Color'], sp.inputs['Color']); inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; nt.links.new(sp.outputs['Green'], inv.inputs[1])
    cm = nt.nodes.new('ShaderNodeCombineColor'); nt.links.new(sp.outputs['Red'], cm.inputs['Red']); nt.links.new(inv.outputs['Value'], cm.inputs['Green']); nt.links.new(sp.outputs['Blue'], cm.inputs['Blue'])
    nn = nt.nodes.new('ShaderNodeNormalMap'); nt.links.new(cm.outputs['Color'], nn.inputs['Color']); nt.links.new(nn.outputs['Normal'], b.inputs['Normal']); return m
def place(ob, e):
    R = PS @ Matrix((e['xAxisUe'], e['yAxisUe'], e['zAxisUe'])).transposed() @ PS; M = R.to_4x4(); M.translation = PS @ Vector(e['locationUeCm']); ob.matrix_world = M
MI_OF = {'MI_W04_GreyStructure': 'MI_W06_Industrial_Hull', 'MI_W04_GreyDark': 'MI_W06_Industrial_Frame'}; CACHE = {}
for e in SITE['instances']:
    p = e['piece']; path = VAR.get(p) or os.path.join(W4, 'fbx', p + '.fbx')
    if path not in CACHE: CACHE[path] = imp(path)
    me = CACHE[path].copy(); slots = next(q['slots'] for q in SITE['pieces'] if q['piece'] == p)
    for i, sl in enumerate(slots): me.materials[i] = textured(MI_OF[sl]) if (p in VAR and sl in MI_OF) else flat('KEEP_' + sl, GREY.get(sl, (0.42, 0.44, 0.46)))
    ob = bpy.data.objects.new(e['id'].replace('/', '_'), me); SC.collection.objects.link(ob); place(ob, e)
for e in SITE['reuse']:
    if e['fbx'] not in CACHE: CACHE[e['fbx']] = imp(os.path.join(C.GAME, e['fbx']))
    me = CACHE[e['fbx']].copy()
    for i in range(len(me.materials)): me.materials[i] = flat('KEEP_reuse', GREY[SITE['greySlots'][0]])
    ob = bpy.data.objects.new(e['id'].replace('/', '_'), me); SC.collection.objects.link(ob); place(ob, e)
for r in PROP['pieces']:
    nm = r['asset'].rsplit('/', 1)[1]; path = os.path.join(W5, 'fbx', nm + '.fbx') if r['status'] == 'reuse' else (os.path.join(PR, 'fbx', nm + '_LOD0.fbx') if r['status'] == 'proposal-prop' else os.path.join(IP, 'fbx', nm + '.fbx'))
    if path not in CACHE: CACHE[path] = imp(path)
    me = CACHE[path].copy()
    for i, m in enumerate(list(me.materials)): base = m.name.split('.')[0]; me.materials[i] = flat('PANE', (0.10, 0.16, 0.20), 0.15) if nm == 'SM_W05_Pane_View' else flat('I_' + base, GREY5.get(base, GREY.get(base, (0.45, 0.46, 0.47))))
    ob = bpy.data.objects.new('INT_' + r['id'].replace('/', '_'), me); SC.collection.objects.link(ob); place(ob, r)
def box(name, lo, hi, m):
    lo, hi = PS @ Vector(lo), PS @ Vector(hi); lo, hi = Vector(map(min, lo, hi)), Vector(map(max, lo, hi)); V = [(x, y, z) for z in (lo[2], hi[2]) for y in (lo[1], hi[1]) for x in (lo[0], hi[0])]
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]); me.materials.append(m); ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); return ob
box('REF_Pad', (-7000, -6000, -215), (7000, 6000, -165), flat('REF_Pad', (0.20, 0.21, 0.22))); box('REF_Ship', (-900, -362, -165), (905, 362, 284), flat('REF_Ship', (0.75, 0.74, 0.70)))
sun = bpy.data.lights.new('SUN', 'SUN'); sun.energy = 3.4; sun.angle = math.radians(2.0); so = bpy.data.objects.new('SUN', sun); SC.collection.objects.link(so); so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = (PS @ Vector(EXP0['render']['sunFromUe'])).normalized().to_track_quat('Z', 'Y')
for k, L in enumerate(([0, 8750, 105], [0, 9450, 105], [-500, 10520, 245], [500, 10520, 245])):          # the installed Station434 point lights (local frame = site frame here)
    ld = bpy.data.lights.new('LAMP%d' % k, 'POINT'); ld.energy = 2.0e6; ld.shadow_soft_size = 30; lo_ = bpy.data.objects.new('LAMP%d' % k, ld); lo_.location = PS @ Vector(L); SC.collection.objects.link(lo_)
w = bpy.data.worlds.new('W'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.035, 0.04, 0.05, 1); SC.world = w
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 32; SC.cycles.use_denoising = True; SC.cycles.max_bounces = 4; SC.view_settings.view_transform = 'AgX'
SC.render.resolution_x, SC.render.resolution_y = 640, 360; SC.render.image_settings.file_format = 'PNG'
cam = bpy.data.objects.new('CAM', bpy.data.cameras.new('CAM')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = 5; cam.data.clip_end = 2.0e6; SC.collection.objects.link(cam); SC.camera = cam; cam.rotation_mode = 'QUATERNION'
os.makedirs(os.path.join(WORK, 'views'), exist_ok=True); VIEWS = {}
for vn, eye, tgt, fov in (('W06W_exterior_pad_CPU', (2700, 4300, 350), (650, 8300, 40), 55), ('W06W_interior_bench_CPU', (650, 10245, -10), (520, 4000, 0), 75)):
    cam.data.angle = math.radians(fov); cam.location = PS @ Vector(eye); cam.rotation_quaternion = (PS @ (Vector(tgt) - Vector(eye))).normalized().to_track_quat('-Z', 'Y')
    SC.render.filepath = os.path.join(WORK, 'views', vn + '.png'); bpy.ops.render.render(write_still=True); VIEWS[vn] = {'eyeUeCm': eye, 'targetUeCm': tgt, 'fovH': fov}; print('W8_RENDER', vn, flush=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'W06_window_p1_preview.blend'), compress=True)
C.jd({'views': VIEWS, 'blender': bpy.app.version_string, 'note': 'CPU preview of the frozen industrial set read-only; reused units flat grey; installed point lights at preview power; not an engine capture'}, os.path.join(WORK, 'render.json'))
