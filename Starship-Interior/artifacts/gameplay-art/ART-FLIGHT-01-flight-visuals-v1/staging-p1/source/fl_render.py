# ART-FLIGHT-01 (Claude): CPU Cycles previews of the navigation buoy (nothing is saved back to the source .blend).
# Close views of LOD0 / LOD1 (amber = left side, teal = right side band and beacon), and an approach view on the MAIN235 candidate
# geometry: three gate pairs at +-40 m lateral, 100 / 200 / 300 m ahead of the dock, seen from the approach line 450 m out, eye 2 m above it.
# Usage: blender -b FlightVisuals_source.blend --python fl_render.py -- <fl_params.json> <out dir>
import bpy, sys, os, math, json
from mathutils import Vector, Euler

argv = sys.argv[sys.argv.index('--') + 1:]
P = json.load(open(argv[0], encoding='utf-8')); OUT = argv[1]; os.makedirs(OUT, exist_ok=True)
SC = bpy.context.scene; MK = P['markers']; IDN = MK['identification']
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 64; SC.cycles.use_denoising = True
SC.render.threads_mode = 'FIXED'; SC.render.threads = max(2, (os.cpu_count() or 4) // 2)
SC.view_settings.view_transform = 'Standard'; SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGB'
SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.denoising_use_gpu = False


def mat(name, rgb, emit=0.0, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); sh = nt.nodes.new('ShaderNodeBsdfPrincipled')
    sh.inputs['Base Color'].default_value = (*rgb, 1); sh.inputs['Roughness'].default_value = rough; sh.inputs['Metallic'].default_value = metal
    if emit > 0:
        sh.inputs['Emission Color'].default_value = (*rgb, 1); sh.inputs['Emission Strength'].default_value = emit
    nt.links.new(sh.outputs[0], out.inputs['Surface']); return m


SIDE = {'left': IDN['portSideLinear'], 'right': IDN['starboardSideLinear']}
MATS = {s: {'M_MK_Body': mat('Body_' + s, (0.16, 0.17, 0.18), rough=0.6, metal=0.3), 'M_MK_Band': mat('Band_' + s, tuple(SIDE[s]), rough=0.5),
            'M_MK_Reflector': mat('Refl_' + s, (0.75, 0.76, 0.74), rough=0.25, metal=0.6), 'M_MK_Emissive': mat('Beacon_' + s, tuple(SIDE[s]), emit=1.5)}
        for s in SIDE}                                                     # preview emission 1.5 keeps the side colour readable (UE value in markers.json)
for o in list(bpy.data.objects):
    if o.name.startswith('SM_FX'):
        o.hide_render = True
SRC = {lod: [o for o in bpy.data.objects if o.name.startswith('SM_MK_NavBuoy_%s_' % lod)] for lod in ('LOD0', 'LOD1')}
ROOTS = {lod: bpy.data.objects['SM_MK_NavBuoy_' + lod] for lod in ('LOD0', 'LOD1')}
far = bpy.data.objects['SM_MK_BuoyFarCard']; far.hide_render = True


SLOT = {m.name: k for s in MATS for k, m in MATS[s].items()}                 # painted material -> original slot name


def paint(objs, side):
    for o in objs:
        if o.type == 'MESH':
            base = o.data.materials[0].name.split('.')[0] if o.data.materials else 'M_MK_Body'
            o.data.materials.clear(); o.data.materials.append(MATS[side][SLOT.get(base, base)])


world = SC.world or bpy.data.worlds.new('W'); SC.world = world; world.use_nodes = True
bg = world.node_tree.nodes.get('Background'); bg.inputs['Color'].default_value = (0.012, 0.014, 0.02, 1); bg.inputs['Strength'].default_value = 1.0
for name, rot, energy in (('Key', (55, 0, 140), 3.0), ('Fill', (70, 0, 20), 0.6)):
    d = bpy.data.lights.new(name, 'SUN'); d.energy = energy; o = bpy.data.objects.new(name, d); o.rotation_euler = Euler([math.radians(a) for a in rot]); SC.collection.objects.link(o)
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); SC.collection.objects.link(cam); SC.camera = cam


def shoot(name, loc, look, lens=50, res=(900, 900), samples=64, clip=200000):
    cam.location = loc; d = Vector(look) - Vector(loc); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = lens; cam.data.clip_end = clip; cam.data.clip_start = 5
    SC.render.resolution_x, SC.render.resolution_y = res; SC.render.resolution_percentage = 100; SC.cycles.samples = samples
    SC.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True); print('FL_SHOT', name, flush=True)


# close views: LOD0 left (amber) and LOD1 right (teal), side by side
ROOTS['LOD0'].location = (0, 260, 0); ROOTS['LOD1'].location = (0, -260, 0); paint(SRC['LOD0'], 'left'); paint(SRC['LOD1'], 'right')
shoot('buoy_close', (1500, 0, 380), (0, 0, 0), lens=45, res=(1200, 800))
ROOTS['LOD0'].location = (0, 0, 0); ROOTS['LOD1'].hide_render = True
for o in SRC['LOD1']:
    o.hide_render = True
shoot('buoy_lod0', (700, -500, 300), (0, 0, 0), lens=50, res=(800, 900))
# approach view: three gate pairs on the MAIN235 candidate geometry (cm), duplicated from LOD0 / LOD1 by distance, beacons on
for o in SRC['LOD1']:
    o.hide_render = False
ROOTS['LOD1'].hide_render = False
pairs = []
for gi, dist in enumerate((10000, 20000, 30000), 1):
    for side, y in (('left', -4000), ('right', 4000)):                    # left / right as seen by a ship flying the approach toward the dock (-X)
        lod = 'LOD0' if dist <= MK['lod']['lod0MaxM'] * 100 else 'LOD1'
        root = bpy.data.objects.new('gate%d_%s' % (gi, side), None); SC.collection.objects.link(root); root.location = (dist, y, 0)
        for o in SRC[lod]:
            c = o.copy(); c.data = o.data.copy(); SC.collection.objects.link(c); c.parent = root; c.matrix_parent_inverse.identity(); c.location = o.location
            paint([c], side); c.hide_render = False
        pairs.append(root)
for o in SRC['LOD0'] + SRC['LOD1']:
    o.hide_render = True
for root in pairs:                                                         # far view: brighter beacons so the gates read as lights
    for c in root.children:
        if c.type == 'MESH' and c.data.materials and c.data.materials[0].name.startswith('Beacon_'):
            m2 = c.data.materials[0].copy(); m2.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 12.0
            c.data.materials.clear(); c.data.materials.append(m2)
shoot('approach_gates', (45000, 0, 200), (0, 0, 0), lens=35, res=(1600, 900), samples=48)
print('FL_RENDER_OK', flush=True)
