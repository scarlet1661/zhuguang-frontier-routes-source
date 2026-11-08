# ART-GP-012 (Claude, MAIN398): static previews on CPU Cycles only (device CPU, GPU compute and GPU denoise off, 4 threads under
# run_bl.ps1 / blender_budget). Four groups x four panels; each panel places linked duplicates of the built LOD meshes at the
# assembly.json poses (UE local cm -> Blender build frame (x, -y, z); rotations change sign in the mirrored frame).
#   g1 closed            A front 3/4 LOD0 | B back 3/4 (hinge) LOD0 | C front 3/4 LOD1 | D front 3/4 LOD2
#   g2 open + stored     A lid 100 deg front-high LOD0 | B top orthographic LOD0 | C side orthographic: lid 105 deg + ghosts 0 / 45 deg | D as A, LOD2
#   g3 tools removed     A tools at the removed poses (+12 cm), lid 100 deg | B diagnostic close | C insulated pliers close | D tool LOD0/1/2 rows
#   g4 working distance  90 deg hFOV, 1280 x 720 native: A tools at 0.8 m | B tools at 1.5 m | C case LOD0 beside GP-011 SM_RepairKit at 3 m | D same, case LOD2
# Usage: blender -b ServiceTools.blend --python st_render.py -- <work dir> <GP-011 SM_RepairKit.fbx> [panel ids comma list] [quick]
import bpy, sys, os, json, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]; WORK, KITFBX = argv[:2]
ONLY = [s for s in argv[2].split(',') if s] if len(argv) > 2 else []; QUICK = len(argv) > 3 and argv[3] == 'quick'
A = json.load(open(os.path.join(WORK, 'data', 'assembly.json'), encoding='utf-8'))
SC = bpy.context.scene; OUT = os.path.join(WORK, 'renders'); os.makedirs(OUT, exist_ok=True)
prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'NONE'
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 16 if QUICK else 48; SC.cycles.use_adaptive_sampling = True
SC.cycles.adaptive_threshold = 0.03; SC.cycles.use_denoising = True; SC.cycles.denoiser = 'OPENIMAGEDENOISE'
if hasattr(SC.cycles, 'denoising_use_gpu'): SC.cycles.denoising_use_gpu = False
SC.cycles.max_bounces = 6; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.render.film_transparent = False
SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGB'; SC.render.image_settings.color_depth = '8'
SC.render.resolution_percentage = 50 if QUICK else 100; SC.view_settings.view_transform = 'AgX'
for c in SC.collection.children: c.hide_render = True                     # the build collections LOD0/1/2 stay as source
PRE = bpy.data.collections.new('Preview'); SC.collection.children.link(PRE)
NM = {'case_base': 'SM_ServiceTools_CaseBase', 'case_lid': 'SM_ServiceTools_CaseLid', 'diagnostic': 'SM_ServiceTools_Diagnostic', 'insulated_tool': 'SM_ServiceTools_InsulatedTool'}
TR = {p: A['parts'][p]['packed']['translation'] for p in NM}; REM = {p: A['parts'][p]['removed']['translation'] for p in ('diagnostic', 'insulated_tool')}


def Bv(p): return Vector((p[0], -p[1], p[2]))
def ue_rot(rx=0.0, rz=0.0): return (math.radians(-rx), 0.0, math.radians(-rz))   # UE (numeric) rotation -> mirrored build frame


def mat_simple(name, rgb, rough, metal=0.0, alpha=None, emit=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1.0); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if alpha is not None: b.inputs['Alpha'].default_value = alpha
    if emit is not None: b.inputs['Emission Color'].default_value = (*emit, 1.0); b.inputs['Emission Strength'].default_value = 0.5
    return m
GROUND = mat_simple('PV_Ground', (0.11, 0.115, 0.12), 0.85)
GHOST = mat_simple('PV_Ghost', (0.35, 0.70, 0.80), 0.5, alpha=0.22, emit=(0.30, 0.65, 0.75))


def put(part, L, loc, rx=0.0, rz=0.0, ghost=False):
    me = bpy.data.meshes['%s_LOD%d' % (NM[part], L)]; ob = bpy.data.objects.new('pv_%s_%d' % (part, len(PRE.objects)), me); PRE.objects.link(ob)
    ob.location = Bv(loc); ob.rotation_euler = ue_rot(rx, rz)
    if ghost:
        for s in ob.material_slots: s.link = 'OBJECT'; s.material = GHOST
    return ob


def case(L, lid=0.0, tools='packed', at=(0.0, 0.0, 0.0), ghosts=()):
    o = Vector(at)
    put('case_base', L, o); put('case_lid', L, o + Vector(TR['case_lid']), rx=lid)
    for g in ghosts: put('case_lid', L, o + Vector(TR['case_lid']), rx=g, ghost=True)
    for t in ('diagnostic', 'insulated_tool'):
        if tools == 'packed': put(t, L, o + Vector(TR[t]))
        elif tools == 'removed': put(t, L, o + Vector(REM[t]))


KIT = None
def kit(at, yaw):
    """GP-011 SM_RepairKit (read-only FBX import), materials set to its README values; returns its bounds"""
    global KIT
    if KIT is None:
        before = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=KITFBX)
        new = [o for o in bpy.data.objects if o not in before and o.type == 'MESH']
        for o in new:
            for c in list(o.users_collection): c.objects.unlink(o)
        assert len(new) == 1 and KIT is None and new[0].parent is None, 'expected one unparented kit mesh'
        KIT = new[0]; me = KIT.data; me.transform(KIT.matrix_basis.copy())     # bake the import transform; previews use new objects on this mesh
        xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]; zs = [v.co.z for v in me.vertices]
        c = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min(zs)))
        for v in me.vertices: v.co -= c
        vals = {'M_Kit_Shell': ((0.42, 0.45, 0.44), 0.55, 0.0), 'M_Kit_Bumper': ((0.05, 0.05, 0.055), 0.85, 0.0), 'M_Bare_Metal': ((0.55, 0.56, 0.58), 0.35, 1.0),
                'M_ID_Teal': ((0.112, 0.651, 0.558), 0.5, 0.0)}
        for i, s in enumerate(KIT.material_slots):
            key = next((k for k in vals if s.material and s.material.name.startswith(k)), None)
            if key: s.material = mat_simple('PV_' + key, *vals[key])
        xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]; zs = [v.co.z for v in me.vertices]
        KIT['bounds'] = [min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)]
        KIT['slots'] = [s.material.name if s.material else '' for s in KIT.material_slots]
    ob = bpy.data.objects.new('pv_kit_%d' % len(PRE.objects), KIT.data); PRE.objects.link(ob); ob.location = Bv(at); ob.rotation_euler = ue_rot(0.0, yaw)
    return list(KIT['bounds'])


def ground(z=0.0, size=60000.0):                                           # 600 m: no visible far edge in the 3 m / 25 deg views
    me = bpy.data.meshes.new('pv_ground'); s = size / 2
    me.from_pydata([(-s, -s, z), (s, -s, z), (s, s, z), (-s, s, z)], [], [(0, 1, 2, 3)]); me.materials.append(GROUND)
    ob = bpy.data.objects.new('pv_ground', me); PRE.objects.link(ob)


def lights():
    if 'PV_World' not in bpy.data.worlds:                                 # neutral studio gradient: dark below, light above (metals reflect it)
        w = bpy.data.worlds.new('PV_World'); w.use_nodes = True; nt = w.node_tree; bg = nt.nodes['Background']; bg.inputs['Strength'].default_value = 1.0
        tc = nt.nodes.new('ShaderNodeTexCoord'); sep = nt.nodes.new('ShaderNodeSeparateXYZ'); ma = nt.nodes.new('ShaderNodeMath'); ma.operation = 'MULTIPLY_ADD'
        ma.inputs[1].default_value = 0.5; ma.inputs[2].default_value = 0.5; ramp = nt.nodes.new('ShaderNodeValToRGB'); el = ramp.color_ramp.elements
        el[0].position = 0.40; el[0].color = (0.045, 0.047, 0.05, 1.0); el[1].position = 1.0; el[1].color = (0.50, 0.52, 0.55, 1.0)
        mid = el.new(0.56); mid.color = (0.17, 0.18, 0.19, 1.0)
        nt.links.new(tc.outputs['Generated'], sep.inputs['Vector']); nt.links.new(sep.outputs['Z'], ma.inputs[0]); nt.links.new(ma.outputs['Value'], ramp.inputs['Fac'])
        nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    SC.world = bpy.data.worlds['PV_World']
    for name, az, el, e, ang in (('pv_key', 40.0, 55.0, 2.6, 6.0), ('pv_fill', 215.0, 28.0, 0.7, 20.0)):
        ld = bpy.data.lights.new(name, 'SUN'); ld.energy = e; ld.angle = math.radians(ang); ob = bpy.data.objects.new(name, ld); PRE.objects.link(ob)
        d = Vector((math.cos(math.radians(el)) * math.cos(math.radians(az)), math.cos(math.radians(el)) * math.sin(math.radians(az)), math.sin(math.radians(el))))
        ob.rotation_euler = (-Bv(d)).to_track_quat('-Z', 'Y').to_euler()


def camera(target, dist=None, az=0.0, el=30.0, lens=50.0, hfov=None, ortho=None, loc=None):
    cd = bpy.data.cameras.new('pv_cam'); ob = bpy.data.objects.new('pv_cam', cd); PRE.objects.link(ob); SC.camera = ob
    t = Vector(target)
    if loc is None:
        loc = t + dist * Vector((math.cos(math.radians(el)) * math.cos(math.radians(az)), math.cos(math.radians(el)) * math.sin(math.radians(az)), math.sin(math.radians(el))))
    loc = Vector(loc); ob.location = Bv(loc); d = Bv(t) - Bv(loc)
    ob.rotation_euler = (0.0, 0.0, 0.0) if abs(d.x) + abs(d.y) < 1e-6 else d.to_track_quat('-Z', 'Y').to_euler()   # straight down: build +Y up
    cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36.0; cd.clip_start = 1.0; cd.clip_end = 100000.0
    if ortho: cd.type = 'ORTHO'; cd.ortho_scale = ortho
    elif hfov: cd.angle = math.radians(hfov)
    else: cd.lens = lens
    return {'locUE': [round(c, 2) for c in loc], 'targetUE': [round(c, 2) for c in t], 'distanceCm': round((loc - t).length, 1),
            'projection': 'orthographic %g cm wide' % ortho if ortho else ('perspective hFOV %g deg' % hfov if hfov else 'perspective %g mm lens on 36 mm (hFOV %.1f deg)' % (lens, math.degrees(2 * math.atan(18.0 / lens))))}


def tools_row(L, y, at_x=0.0):
    put('diagnostic', L, (at_x, y + 6.0, 2.1)); put('insulated_tool', L, (at_x - 1.0, y - 6.0, 1.0))


PANELS = []
def panel(pid, res, label, build):
    PANELS.append((pid, res, label, build))
# ------------------------------------------------------------------ g1 closed
FRONT = dict(dist=88.0, az=50.0, el=24.0)
panel('g1a', (960, 540), '闭合 LOD0 前侧', lambda: (case(0), camera((0, 0, 4.5), **FRONT)))
panel('g1b', (960, 540), '闭合 LOD0 背侧（铰链）', lambda: (case(0), camera((0, -2, 5.0), dist=86.0, az=232.0, el=26.0)))
panel('g1c', (960, 540), '闭合 LOD1 前侧', lambda: (case(1), camera((0, 0, 4.5), **FRONT)))
panel('g1d', (960, 540), '闭合 LOD2 前侧', lambda: (case(2), camera((0, 0, 4.5), **FRONT)))
# ------------------------------------------------------------------ g2 open + stored
OPENV = dict(dist=112.0, az=62.0, el=44.0)
panel('g2a', (960, 540), '打开 100° 收纳 LOD0', lambda: (case(0, lid=100.0), camera((0, -3.5, 9.0), **OPENV)))
panel('g2b', (960, 540), '打开 100° 俯视（正交）LOD0', lambda: (case(0, lid=100.0), camera((0, -4.5, 0), loc=(0, -4.5, 200.0), ortho=58.0)))
panel('g2c', (960, 540), '侧视（正交）：105° 实体，0°/45° 虚影', lambda: (case(0, lid=105.0, ghosts=(0.0, 45.0)), camera((0, -6.0, 12.0), loc=(200.0, -6.0, 12.0), ortho=64.0)))
panel('g2d', (960, 540), '打开 100° 收纳 LOD2', lambda: (case(2, lid=100.0), camera((0, -3.5, 9.0), **OPENV)))
# ------------------------------------------------------------------ g3 tools removed
panel('g3a', (960, 540), '取出：盖 100°，工具上提 12 cm LOD0', lambda: (case(0, lid=100.0, tools='removed'), camera((0, -2, 9.0), dist=104.0, az=60.0, el=34.0)))
panel('g3b', (960, 540), '诊断仪 LOD0（显示窗为空白暗玻璃）', lambda: (put('diagnostic', 0, (0, 0, 2.1)), camera((7.0, 0, 2.2), dist=48.0, az=48.0, el=36.0)))
panel('g3c', (960, 540), '绝缘钳 LOD0', lambda: (put('insulated_tool', 0, (0, 0, 1.0)), camera((5.0, 0, 0.6), dist=40.0, az=62.0, el=44.0)))
def lod_rows():                                                             # columns = LOD0 / 1 / 2 (screen left -> right), rows = tools
    for L, y in ((0, 27.0), (1, 0.0), (2, -27.0)):
        put('diagnostic', L, (7.0, y - 4.0, 2.1), rz=90.0); put('insulated_tool', L, (-7.0, y - 4.0, 1.0), rz=90.0)
    return camera((0, 0.0, 2.0), dist=112.0, az=0.0, el=38.0, lens=35.0)
panel('g3d', (960, 540), '工具 LOD0 / LOD1 / LOD2（左→右）', lambda: lod_rows())
# ------------------------------------------------------------------ g4 working distance (native 1280 x 720, 90 deg hFOV)
WD = dict(az=75.0, hfov=90.0)
panel('g4a', (1280, 720), '0.8 m 工作距离（90° 水平视角，1280×720 原尺寸）', lambda: (tools_row(0, 0.0), camera((0, 0, 1.5), dist=80.0, el=40.0, **WD)))
panel('g4b', (1280, 720), '1.5 m（90° 水平视角，1280×720 原尺寸）', lambda: (tools_row(0, 0.0), camera((0, 0, 1.5), dist=150.0, el=35.0, **WD)))
def far(L):
    case(L, at=(24.0, 0.0, 0.0)); b = kit((-30.0, 0.0, 0.0), 90.0)
    return dict(camera((-3.0, 0, 6.0), dist=300.0, el=25.0, **WD), kitBoundsBlender=[round(v, 2) for v in b], kitSlots=list(KIT['slots']))
panel('g4c', (1280, 720), '3 m：本工具盒 LOD0（右）与 GP-011 抢修包（左）', lambda: far(0))
panel('g4d', (1280, 720), '3 m：本工具盒 LOD2（右）与 GP-011 抢修包（左）', lambda: far(2))

META = {'renderer': 'Cycles CPU (compute device NONE, OIDN on CPU), %d samples, adaptive threshold %g, AgX, %d threads' % (SC.cycles.samples, SC.cycles.adaptive_threshold, SC.render.threads),
        'panels': {}}
mp = os.path.join(OUT, 'panels.json')
if ONLY and os.path.exists(mp): META['panels'] = json.load(open(mp, encoding='utf-8')).get('panels', {})
for pid, res, label, build in PANELS:
    if ONLY and pid not in ONLY: continue
    for o in list(PRE.objects): bpy.data.objects.remove(o, do_unlink=True)
    lights(); ground(); info = build()
    if isinstance(info, tuple): info = [i for i in info if isinstance(i, dict)][-1]
    SC.render.resolution_x, SC.render.resolution_y = res; f = os.path.join(OUT, pid + '.png'); SC.render.filepath = f
    bpy.ops.render.render(write_still=True)
    META['panels'][pid] = dict(info, label=label, resolution=list(res), quick=QUICK, file=os.path.basename(f))
    print('ST_RENDER', pid, res, label, flush=True)
json.dump(META, open(mp, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('ST_RENDER done', len(META['panels']), flush=True)
