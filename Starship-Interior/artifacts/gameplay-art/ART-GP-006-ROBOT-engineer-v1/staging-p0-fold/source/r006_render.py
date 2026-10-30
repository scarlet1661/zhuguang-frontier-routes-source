# ART-GP-006-ROBOT P0-fold (Claude): CPU Cycles previews of the standby fold (nothing is saved back to the source .blend).
# Ready vs parked_folded (front / right side orthographic at one scale, three-quarter from above to show the head pocket), the deploy
# sequence of A_fold_cycle and the stop / reverse sequence of A_fold_interrupt (right side, orthographic, one scale), and a bone-group view.
# Usage: blender -b Robot_fold_source.blend --python r006_render.py -- <out dir>
import bpy, sys, os, math
from mathutils import Vector, Euler

argv = sys.argv[sys.argv.index('--') + 1:]
OUT = argv[0]; os.makedirs(OUT, exist_ok=True)
SC = bpy.context.scene; A = bpy.data.objects['SK_RobotA_Greybox']; ARM = bpy.data.objects['Armature']
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 48; SC.cycles.use_denoising = True
SC.render.threads_mode = 'FIXED'; SC.render.threads = max(2, (os.cpu_count() or 4) // 2)
SC.render.film_transparent = False; SC.view_settings.view_transform = 'Standard'; SC.view_settings.look = 'None'
SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGB'
SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.denoising_use_gpu = False; SC.cycles.max_bounces = 4


def pose(act_name, frame=0):
    act = bpy.data.actions[act_name]; ARM.animation_data_create(); ARM.animation_data.action = act
    if hasattr(ARM.animation_data, 'action_slot') and act.slots:
        ARM.animation_data.action_slot = act.slots[0]
    SC.frame_set(frame)


def mat_attr(name, attr, rough=0.6):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = attr
    sh = nt.nodes.new('ShaderNodeBsdfPrincipled'); sh.inputs['Roughness'].default_value = rough
    nt.links.new(at.outputs['Color'], sh.inputs['Base Color']); nt.links.new(sh.outputs[0], out.inputs['Surface']); return m


def mat_flat(name, rgb):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); sh = nt.nodes.new('ShaderNodeBsdfPrincipled')
    sh.inputs['Base Color'].default_value = (*rgb, 1); sh.inputs['Roughness'].default_value = 0.7; nt.links.new(sh.outputs[0], out.inputs['Surface']); return m


def set_mat(ob, m):
    ob.data.materials.clear(); ob.data.materials.append(m)
    for p in ob.data.polygons:
        p.material_index = 0


ZONE = mat_attr('R006_Zone', 'zone_rgb'); set_mat(A, ZONE)
GROUP = {'root': (0.5, 0.5, 0.5), 'chassis': (0.45, 0.5, 0.55), 'steer': (0.95, 0.6, 0.2), 'wheel': (0.25, 0.25, 0.28), 'trunk': (0.35, 0.6, 0.85),
         'drawer': (0.55, 0.85, 0.45), 'mast': (0.75, 0.45, 0.85), 'sensor': (0.95, 0.95, 0.95), 'arm': (0.9, 0.35, 0.35)}
me = A.data; col = me.color_attributes.new('bone_rgb', 'FLOAT_COLOR', 'POINT')
for v in me.vertices:
    bn = A.vertex_groups[max(v.groups, key=lambda g: g.weight).group].name
    rgb = GROUP['arm' if bn.startswith('arm') else bn.split('_')[0]]
    rgb = {'mast_2': (0.6, 0.35, 0.75), 'sensor_tilt': (0.75, 0.9, 0.95), 'arm_fore': (0.95, 0.6, 0.5), 'arm_tool': (0.98, 0.82, 0.55)}.get(bn, rgb)
    col.data[v.index].color = (*rgb, 1)
BONEMAT = mat_attr('R006_Bone', 'bone_rgb', rough=0.8)
world = SC.world or bpy.data.worlds.new('W'); SC.world = world; world.use_nodes = True
bg = world.node_tree.nodes.get('Background'); bg.inputs['Color'].default_value = (0.045, 0.055, 0.06, 1); bg.inputs['Strength'].default_value = 1.0
for name, rot, energy, ang in (('Key', (50, 0, 125), 3.2, 6), ('Fill', (65, 0, 35), 0.9, 20), ('Rim', (60, 0, -95), 1.6, 6)):
    d = bpy.data.lights.new(name, 'SUN'); d.energy = energy; d.angle = math.radians(ang)
    o = bpy.data.objects.new(name, d); o.rotation_euler = Euler([math.radians(a) for a in rot]); SC.collection.objects.link(o)
fm = bpy.data.meshes.new('Floor'); fm.from_pydata([(-400, -400, 0), (400, -400, 0), (400, 400, 0), (-400, 400, 0)], [], [(0, 1, 2, 3)])
FLOOR = bpy.data.objects.new('Floor', fm); SC.collection.objects.link(FLOOR); set_mat(FLOOR, mat_flat('R006_Floor', (0.12, 0.14, 0.15)))
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); SC.collection.objects.link(cam); SC.camera = cam


def shoot(name, loc, look, ortho=None, lens=50, res=(800, 1200), samples=48):
    cam.location = loc; d = Vector(look) - Vector(loc); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam.data.type = 'ORTHO' if ortho else 'PERSP'
    if ortho:
        cam.data.ortho_scale = ortho
    cam.data.lens = lens; cam.data.clip_end = 5000
    SC.render.resolution_x, SC.render.resolution_y = res; SC.render.resolution_percentage = 100; SC.cycles.samples = samples
    SC.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)
    print('R006F_SHOT', name, flush=True)


for state, act in (('ready', 'A_ready'), ('folded', 'A_folded')):
    pose(act)
    shoot(state + '_front', (600, 0, 85), (0, 0, 85), ortho=200)
    shoot(state + '_side', (0, -600, 85), (0, 0, 85), ortho=200)
    shoot(state + '_34', (300, -240, 240), (0, 0, 70), lens=55, res=(1000, 1200), samples=64)
pose('A_ready'); set_mat(A, BONEMAT); shoot('ready_bones', (300, -240, 240), (0, 0, 70), lens=55, res=(1000, 1200), samples=24); set_mat(A, ZONE)
for f in (0, 15, 30, 45, 60):
    pose('A_fold_cycle', f); shoot('deploy_%03d' % f, (0, -600, 85), (0, 0, 85), ortho=200, res=(400, 1200), samples=20)
for f in (0, 33, 48, 75, 150, 194, 209, 235):
    pose('A_fold_interrupt', f); shoot('interrupt_%03d' % f, (0, -600, 85), (0, 0, 85), ortho=200, res=(400, 1200), samples=20)
print('R006F_RENDER_OK', flush=True)
