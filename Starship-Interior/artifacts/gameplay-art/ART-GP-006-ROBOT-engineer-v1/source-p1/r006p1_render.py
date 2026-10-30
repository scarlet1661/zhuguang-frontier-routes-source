# ART-GP-006-ROBOT P1 (Claude): Cycles CPU previews of the textured P1 robot for the boards (nothing is saved back to the source .blend).
# The material reads the delivered texture set: BaseColor (sRGB), ORM (G roughness, B metallic; AO is left to the engine's ambient term),
# Normal (DirectX: green inverted here because Blender's Normal Map node expects OpenGL). One light rig and fixed cameras for every board.
# Usage: blender -b Robot_P1_source.blend --python r006p1_render.py -- <textures dir> <out dir>
import bpy, sys, os, math
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]; TEX, OUT = argv[0], argv[1]; os.makedirs(OUT, exist_ok=True)
SC = bpy.context.scene; ARM = bpy.data.objects['Armature']
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.use_denoising = True; SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.denoising_use_gpu = False
SC.render.threads_mode = 'FIXED'; SC.render.threads = max(2, (os.cpu_count() or 4) // 2); SC.cycles.max_bounces = 6
SC.view_settings.view_transform = 'AgX'; SC.view_settings.look = 'AgX - Base Contrast'; SC.render.film_transparent = False
SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGB'
LODS = [bpy.data.objects['SK_RobotA_LOD%d' % l] for l in range(3)]


def img(name, srgb):
    im = bpy.data.images.load(os.path.join(TEX, name)); im.colorspace_settings.name = 'sRGB' if srgb else 'Non-Color'; return im


m = bpy.data.materials.new('R006P1_PBR'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
out = nt.nodes.new('ShaderNodeOutputMaterial'); bs = nt.nodes.new('ShaderNodeBsdfPrincipled'); L(bs.outputs[0], out.inputs['Surface'])
uvn = nt.nodes.new('ShaderNodeUVMap'); uvn.uv_map = 'UVMap'
tb, to, tn = [nt.nodes.new('ShaderNodeTexImage') for _ in range(3)]
tb.image = img('T_RobotA_BaseColor.png', True); to.image = img('T_RobotA_ORM.png', False); tn.image = img('T_RobotA_Normal.png', False)
for t in (tb, to, tn):
    L(uvn.outputs['UV'], t.inputs['Vector']); t.interpolation = 'Cubic'
sep = nt.nodes.new('ShaderNodeSeparateColor'); L(to.outputs['Color'], sep.inputs['Color'])
L(tb.outputs['Color'], bs.inputs['Base Color']); L(sep.outputs['Green'], bs.inputs['Roughness']); L(sep.outputs['Blue'], bs.inputs['Metallic'])
sn = nt.nodes.new('ShaderNodeSeparateColor'); L(tn.outputs['Color'], sn.inputs['Color'])
inv = nt.nodes.new('ShaderNodeMath'); inv.operation = 'SUBTRACT'; inv.inputs[0].default_value = 1.0; L(sn.outputs['Green'], inv.inputs[1])
cn = nt.nodes.new('ShaderNodeCombineColor'); L(sn.outputs['Red'], cn.inputs['Red']); L(inv.outputs[0], cn.inputs['Green']); L(sn.outputs['Blue'], cn.inputs['Blue'])
nm = nt.nodes.new('ShaderNodeNormalMap'); nm.space = 'TANGENT'; nm.uv_map = 'UVMap'; L(cn.outputs['Color'], nm.inputs['Color']); L(nm.outputs['Normal'], bs.inputs['Normal'])
w = bpy.data.materials.new('R006P1_Wire'); w.use_nodes = True; wt = w.node_tree; wt.nodes.clear()
wo = wt.nodes.new('ShaderNodeOutputMaterial'); wb = wt.nodes.new('ShaderNodeBsdfPrincipled'); wb.inputs['Roughness'].default_value = 0.7
wf = wt.nodes.new('ShaderNodeWireframe'); wf.use_pixel_size = True; wf.inputs['Size'].default_value = 0.9
mx = wt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.inputs['A'].default_value = (0.62, 0.64, 0.66, 1); mx.inputs['B'].default_value = (0.05, 0.12, 0.22, 1)
wt.links.new(wf.outputs[0], mx.inputs['Factor']); wt.links.new(mx.outputs['Result'], wb.inputs['Base Color']); wt.links.new(wb.outputs[0], wo.inputs['Surface'])


def use(matl):
    for ob in LODS:
        ob.data.materials.clear(); ob.data.materials.append(matl); ob.data.materials.append(matl)


use(m)
world = SC.world or bpy.data.worlds.new('W'); SC.world = world; world.use_nodes = True
bg = world.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.05, 0.058, 0.066, 1); bg.inputs['Strength'].default_value = 1.0
for name, rot, energy, ang in (('Key', (52, 0, 128), 3.4, 5), ('Fill', (68, 0, 32), 0.9, 25), ('Rim', (58, 0, -100), 2.0, 6)):
    d = bpy.data.lights.new(name, 'SUN'); d.energy = energy; d.angle = math.radians(ang)
    o = bpy.data.objects.new(name, d); o.rotation_euler = [math.radians(a) for a in rot]; SC.collection.objects.link(o)
fm = bpy.data.meshes.new('Floor'); fm.from_pydata([(-600, -600, 0), (600, -600, 0), (600, 600, 0), (-600, 600, 0)], [], [(0, 1, 2, 3)])
FLOOR = bpy.data.objects.new('Floor', fm); SC.collection.objects.link(FLOOR)
fmat = bpy.data.materials.new('Floor'); fmat.use_nodes = True; fb = fmat.node_tree.nodes['Principled BSDF']
fb.inputs['Base Color'].default_value = (0.09, 0.1, 0.11, 1); fb.inputs['Roughness'].default_value = 0.6; fm.materials.append(fmat)
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); SC.collection.objects.link(cam); SC.camera = cam


def show(l):
    for i, ob in enumerate(LODS):
        ob.hide_render = i != l
    bpy.data.objects['SK_RobotA_GreyRef'].hide_render = True


def pose(act, f=0):
    a = bpy.data.actions[act]; ARM.animation_data_create(); ARM.animation_data.action = a
    if hasattr(ARM.animation_data, 'action_slot') and a.slots:
        ARM.animation_data.action_slot = a.slots[0]
    SC.frame_set(f)


def shoot(name, loc, look, ortho=None, lens=50, res=(1000, 1250), samples=64):
    cam.location = loc; cam.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.type = 'ORTHO' if ortho else 'PERSP'
    if ortho:
        cam.data.ortho_scale = ortho
    cam.data.lens = lens; cam.data.clip_end = 6000
    SC.render.resolution_x, SC.render.resolution_y = res; SC.render.resolution_percentage = 100; SC.cycles.samples = samples
    SC.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)
    print('R006P1_SHOT', name, flush=True)


V34, VB34, VSIDE, VFRONT = ((235, -205, 205), (0, 0, 78)), ((-235, 205, 205), (0, 0, 78)), ((0, -600, 85), (0, 0, 85)), ((600, 0, 85), (0, 0, 85))
show(0)
pose('A_ready'); shoot('hero_ready_34', *V34, lens=48); shoot('hero_ready_back34', *VB34, lens=48)
shoot('ortho_ready_side', *VSIDE, ortho=200, res=(700, 1100), samples=48); shoot('ortho_ready_front', *VFRONT, ortho=200, res=(700, 1100), samples=48)
pose('A_folded'); shoot('hero_folded_34', *V34, lens=48)
shoot('ortho_folded_side', *VSIDE, ortho=200, res=(700, 1100), samples=48); shoot('ortho_folded_front', *VFRONT, ortho=200, res=(700, 1100), samples=48)
for l in range(3):
    show(l); pose('A_ready'); use(m); shoot('lod%d' % l, (190, -165, 150), (0, 0, 80), lens=42, res=(800, 1100), samples=48)
    use(w); shoot('lod%d_wire' % l, (190, -165, 150), (0, 0, 80), lens=42, res=(800, 1100), samples=24)
use(m); show(0)
for f in (0, 15, 30, 45, 60):
    pose('A_fold_cycle', f); shoot('deploy_%03d' % f, *VSIDE, ortho=200, res=(400, 1100), samples=24)
for f in (0, 33, 48, 81, 96, 156, 200, 215, 239):
    pose('A_fold_interrupt', f); shoot('interrupt_%03d' % f, *VSIDE, ortho=200, res=(400, 1100), samples=24)
for f in (10, 60, 105, 180, 280, 368, 385, 505, 560):
    pose('A_P1_sequence', f); shoot('seq_%03d' % f, (260, -230, 190), (0, 0, 75), lens=45, res=(560, 760), samples=32)
for f in (121, 140, 160, 180):
    pose('A_P1_sequence', f); shoot('wheel_%03d' % f, (13, -150, 12.2), (13, 0, 12.2), ortho=34, res=(420, 420), samples=32)
pose('A_ready')
shoot('close_sensor', (95, -70, 168), (-1, 2, 147), lens=55, res=(900, 700), samples=64)
shoot('close_drawers', (95, -45, 70), (8, 1, 62), lens=50, res=(700, 900), samples=64)
shoot('close_wheel', (75, -70, 18), (13, -13, 16), lens=50, res=(900, 700), samples=64)
shoot('close_back', (-95, 55, 85), (-12, 2, 72), lens=45, res=(700, 900), samples=64)
pose('A_work', 110); shoot('work_candidate', (240, -260, 175), (12, 0, 92), lens=42, res=(900, 1000), samples=48)
print('R006P1_RENDER_OK', flush=True)
