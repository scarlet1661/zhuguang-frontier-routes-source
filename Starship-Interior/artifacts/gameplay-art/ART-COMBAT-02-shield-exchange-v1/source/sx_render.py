# ART-COMBAT-02 (Claude): Cycles CPU greybox frames of the shield exchange (design images, not Unreal / GPU evidence). For each frame X1-X3
# and each motion mode (std = normal, red = reduced motion: no muzzle flash or spark burst, static shield / armour marks instead) it renders
# the 1920x1080 beauty frame through CAM_SX, then an ID frame (1 sample, flat emission per category, effect cards alpha-tested at 0.3,
# canopy glass transparent) for the checks. Materials are swapped back; the .blend is not saved.
# Usage: blender -b SX_shield_exchange.blend --python sx_render.py -- <work dir> [frame ids comma separated]
import bpy, sys, os, json
argv = sys.argv[sys.argv.index('--') + 1:]; WORK = argv[0]; ONLY = set(argv[1].split(',')) if len(argv) > 1 and argv[1] else None
OUT = os.path.join(WORK, 'renders'); os.makedirs(OUT, exist_ok=True)
SC = bpy.context.scene; R = SC.render
R.engine = 'CYCLES'; SC.cycles.device = 'CPU'; R.threads_mode = 'FIXED'; R.threads = max(2, (os.cpu_count() or 4) // 2)
R.resolution_x, R.resolution_y, R.resolution_percentage = 1920, 1080, 100
R.image_settings.file_format = 'PNG'; R.image_settings.color_mode = 'RGB'; R.film_transparent = False
SC.camera = bpy.data.objects['CAM_SX']
ID = {'ship': (1, 0, 0), 'turret': (0, 1, 0), 'gp007': (0, 0, 1), 'shield': (0, 1, 1), 'shieldfield': (0, .5, .5), 'armor': (1, .5, 0), 'scorch': (.5, 0, 0),
      'enemyfire': (1, 0, 1), 'ownfire': (1, 1, 0), 'thrust': (1, 1, 1)}


def category(ob):
    if ob.name == 'K01_current_import':
        return 'ship'
    if ob.name == 'K01_canopy_glass':
        return 'glass'
    return ob.get('sx_cat')


def id_material(cat, src):
    name = 'SXID_%s_%s' % (cat, src.name if src else '')
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o_ = nt.nodes.new('ShaderNodeOutputMaterial')
    if cat == 'glass':
        tr = nt.nodes.new('ShaderNodeBsdfTransparent'); nt.links.new(tr.outputs[0], o_.inputs['Surface']); return m
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*ID[cat], 1); em.inputs['Strength'].default_value = 1.0
    tx0 = next((n for n in src.node_tree.nodes if n.type == 'TEX_IMAGE'), None) if src and src.node_tree else None
    if tx0 is None or cat in ('ship', 'turret', 'gp007'):
        nt.links.new(em.outputs[0], o_.inputs['Surface']); return m
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = tx0.image; tx.extension = 'CLIP'; tx.interpolation = 'Closest'
    uvn = next((n for n in src.node_tree.nodes if n.type == 'UVMAP'), None)
    gt = nt.nodes.new('ShaderNodeMath'); gt.operation = 'GREATER_THAN'; gt.inputs[1].default_value = 0.3
    mix = nt.nodes.new('ShaderNodeMixShader'); tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    nt.links.new(tx.outputs['Alpha'], gt.inputs[0]); nt.links.new(gt.outputs[0], mix.inputs['Fac'])
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2]); nt.links.new(mix.outputs[0], o_.inputs['Surface'])
    return m


def render(path, beauty):
    if beauty:
        SC.cycles.samples = 48; SC.cycles.use_denoising = True; SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.denoising_use_gpu = False
        SC.cycles.max_bounces = 4; SC.cycles.transparent_max_bounces = 16; R.filter_size = 1.5
        SC.view_settings.view_transform = 'AgX'; SC.view_settings.look = 'AgX - Base Contrast'
    else:
        SC.cycles.samples = 1; SC.cycles.use_denoising = False; SC.cycles.max_bounces = 0; SC.cycles.transparent_max_bounces = 16; R.filter_size = 0.01
        SC.view_settings.view_transform = 'Standard'; SC.view_settings.look = 'None'
    R.filepath = path; bpy.ops.render.render(write_still=True)


LOG = {}
for bid in ('X1', 'X2', 'X3'):
    for mode in ('std', 'red'):
        key = '%s-%s' % (bid, mode)
        if ONLY and bid not in ONLY:
            continue
        for c in bpy.data.collections:
            n = c.name
            if n.startswith(('Beat_', 'FX_', 'Templates')):
                c.hide_render = True
            elif n.startswith('SX_X'):
                c.hide_render = not n.startswith('SX_%s ' % bid)
            elif n.startswith('SXFX_'):
                b, m = n[5:].split('_'); c.hide_render = not (b == bid and m in ('both', mode))
            elif n.startswith('Lights_cockpit'):
                c.hide_render = True
        bpy.context.view_layer.update()
        render(os.path.join(OUT, key + '.png'), True)
        vis = [o for o in bpy.data.objects if o.type == 'MESH' and category(o) and not any(c.hide_render for c in o.users_collection)]
        saved = {}
        for o in vis:
            me = o.data
            if me.name in saved:
                continue
            saved[me.name] = list(me.materials); cat = category(o)
            for i, m in enumerate(me.materials):
                me.materials[i] = id_material(cat, m)
        bg = SC.world.node_tree.nodes['Background']; bgs = bg.inputs['Strength'].default_value; bg.inputs['Strength'].default_value = 0.0
        render(os.path.join(OUT, key + '_id.png'), False)
        bg.inputs['Strength'].default_value = bgs
        for o in vis:
            me = o.data
            if me.name in saved:
                for i, m in enumerate(saved.pop(me.name)):
                    me.materials[i] = m
        LOG[key] = {'objects': len(vis), 'categories': sorted({category(o) for o in vis})}
        print('SX_FRAME', key, flush=True)
json.dump(LOG, open(os.path.join(OUT, 'render-log.json'), 'w', encoding='utf-8'), indent=1)
print('SX_RENDER_OK', len(LOG), flush=True)
