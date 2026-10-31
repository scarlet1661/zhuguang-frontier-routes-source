# ART-COMBAT-01-P0 (Claude): Cycles CPU keyframes of the integration preview (design images, not Unreal / GPU evidence). For each shot it
# shows Beat_<beat> + FX_<shot>, renders the 1920x1080 beauty frame through CAM_<shot>, then an ID frame (1 sample, box filter, flat
# emission: ship red, turret green, interceptor blue, enemy cues magenta, own cues yellow, own-hull hit cyan, interceptor thrust white;
# effect cards alpha-tested at 0.5; canopy glass transparent) for the occlusion / size metrics. Materials are swapped back; the .blend
# is not saved. 720p frames are made from these by c01_hud.py (same camera).
# Usage: blender -b C01_encounter_preview.blend --python c01_render.py -- <work dir> [shot ids comma separated]
import bpy, sys, os, json, math
argv = sys.argv[sys.argv.index('--') + 1:]; WORK = argv[0]; ONLY = set(argv[1].split(',')) if len(argv) > 1 and argv[1] else None
OUT = os.path.join(WORK, 'renders'); os.makedirs(OUT, exist_ok=True)
SC = bpy.context.scene; R = SC.render
R.engine = 'CYCLES'; SC.cycles.device = 'CPU'; R.threads_mode = 'FIXED'; R.threads = max(2, (os.cpu_count() or 4) // 2)
R.resolution_x, R.resolution_y, R.resolution_percentage = 1920, 1080, 100
R.image_settings.file_format = 'PNG'; R.image_settings.color_mode = 'RGB'; R.film_transparent = False
CAMS = sorted((o for o in bpy.data.objects if o.type == 'CAMERA' and o.get('k_shot')), key=lambda o: o['k_shot'])
BEATC = {c.name.split(' ')[0][5:]: c for c in bpy.data.collections if c.name.startswith('Beat_')}
FXC = {c.name.split(' ')[0][3:]: c for c in bpy.data.collections if c.name.startswith('FX_')}
ID = {'ship': (1, 0, 0), 'turret': (0, 1, 0), 'gp007': (0, 0, 1), 'enemy': (1, 0, 1), 'own': (1, 1, 0), 'hit': (0, 1, 1), 'thrust': (1, 1, 1)}


def category(ob):
    n = ob.name
    if n == 'K01_current_import':
        return 'ship'
    if n == 'K01_canopy_glass':
        return 'glass'
    if n.startswith('K01Def_T2_'):
        return 'turret'
    if n.startswith('GP007_'):
        return 'gp007'
    if n.startswith('fx_'):
        return ob['k_side']
    return None


def id_material(cat, src=None):
    name = 'ID_%s%s' % (cat, ('_' + src.name) if src is not None else '')
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear(); o_ = nt.nodes.new('ShaderNodeOutputMaterial')
    if cat == 'glass':
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); nt.links.new(tr.outputs[0], o_.inputs['Surface']); return m
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*ID[cat], 1); em.inputs['Strength'].default_value = 1.0
    if src is None:
        nt.links.new(em.outputs[0], o_.inputs['Surface']); return m
    tx0 = next(n for n in src.node_tree.nodes if n.type == 'TEX_IMAGE')        # effect card: same texture / UV, alpha tested at 0.5
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = tx0.image; tx.extension = 'CLIP'; tx.interpolation = 'Closest'
    gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.5
    mix = nt.nodes.new('ShaderNodeMixShader'); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    nt.links.new(tx.outputs['Alpha'], gt.inputs[0]); nt.links.new(gt.outputs[0], mix.inputs['Fac'])
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], o_.inputs['Surface'])
    return m


def render(path, beauty):
    if beauty:
        SC.cycles.samples = 48; SC.cycles.use_denoising = True; SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.denoising_use_gpu = False
        SC.cycles.max_bounces = 4; R.filter_size = 1.5
        SC.view_settings.view_transform = 'AgX'; SC.view_settings.look = 'AgX - Base Contrast'
    else:
        SC.cycles.samples = 1; SC.cycles.use_denoising = False; SC.cycles.max_bounces = 0; SC.cycles.transparent_max_bounces = 16; R.filter_size = 0.01
        SC.view_settings.view_transform = 'Standard'; SC.view_settings.look = 'None'
    R.filepath = path; bpy.ops.render.render(write_still=True)


LOG = {}
for cam in CAMS:
    sid = cam['k_shot']
    if ONLY and sid not in ONLY:
        continue
    for k, c in BEATC.items():
        c.hide_render = k != cam['k_beat']
    for k, c in FXC.items():
        c.hide_render = k != sid
    for c in bpy.data.collections:
        if c.name.startswith('Lights_cockpit'):
            c.hide_render = cam['k_view'] != 'seated'
    SC.camera = cam; bpy.context.view_layer.update()
    render(os.path.join(OUT, sid + '.png'), True)
    vis = [o for o in bpy.data.objects if o.type == 'MESH' and o.visible_get() is not None and category(o) is not None and
           not any(c.hide_render for c in o.users_collection)]
    saved = {}
    for o in vis:                                                        # swap on the mesh data (instances of a template share one category)
        me = o.data
        if me.name in saved:
            continue
        saved[me.name] = list(me.materials); cat = category(o)
        for i, m in enumerate(me.materials):
            me.materials[i] = id_material(cat, m if cat in ('enemy', 'own', 'hit', 'thrust') else None)
    bg = SC.world.node_tree.nodes['Background']; bgs = bg.inputs['Strength'].default_value; bg.inputs['Strength'].default_value = 0.0
    render(os.path.join(OUT, sid + '_id.png'), False)
    bg.inputs['Strength'].default_value = bgs
    for o in vis:
        me = o.data
        if me.name in saved:
            for i, m in enumerate(saved.pop(me.name)):
                me.materials[i] = m
    mw = cam.matrix_world
    LOG[sid] = {'beat': cam['k_beat'], 'view': cam['k_view'], 'location': list(cam.location), 'lensMm': cam.data.lens, 'sensorWidthMm': cam.data.sensor_width,
                'fovHDeg': math.degrees(2 * math.atan(cam.data.sensor_width / 2 / cam.data.lens)), 'right': list(mw.col[0][:3]), 'up': list(mw.col[1][:3]),
                'back': list(mw.col[2][:3]), 'objectsShown': len(vis)}
    print('C01_SHOT', sid, flush=True)
prev = {}
if os.path.isfile(os.path.join(OUT, 'cameras-actual.json')):
    prev = json.load(open(os.path.join(OUT, 'cameras-actual.json'), encoding='utf-8'))
prev.update(LOG)
json.dump(prev, open(os.path.join(OUT, 'cameras-actual.json'), 'w', encoding='utf-8'), indent=1)
print('C01_RENDER_OK', len(LOG), flush=True)
