# ART-GP-006-ROBOT P0 (Claude): CPU Cycles previews for the boards (nothing is saved back to the source .blend).
# The human engineer r3 LOD0 is appended from a copy of its frozen source only as a scale ghost. Cabin references are the measured /
# collision values listed in the README (interior openings 180 cm wide with a 250 cm header; pump block face 52.5 cm and status screen
# 72.6 cm in front of the engineering stand point, screen centre 186.9 cm; pipe clamps 229.3 cm over the stand points) - drawn as
# references, not as a clearance certificate.
# Usage: blender -b Robot_source.blend --python r006_render.py -- <engineer_r3_reference.blend> <out dir>
import bpy, bmesh, sys, os, math
from mathutils import Vector, Euler, Matrix

argv = sys.argv[sys.argv.index('--') + 1:]
REF, OUT = argv[0], argv[1]; os.makedirs(OUT, exist_ok=True)
SC = bpy.context.scene
OBS = {k: bpy.data.objects['SK_Robot%s_Greybox' % k] for k in 'ABC'}
RIGS = {'A': bpy.data.objects['Armature'], 'B': bpy.data.objects['Rig_B'], 'C': bpy.data.objects['Rig_C']}
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 48; SC.cycles.use_denoising = True
SC.render.threads_mode = 'FIXED'; SC.render.threads = max(2, (os.cpu_count() or 4) // 2)
SC.render.film_transparent = False; SC.view_settings.view_transform = 'Standard'; SC.view_settings.look = 'None'
SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGB'
SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.denoising_use_gpu = False; SC.cycles.max_bounces = 4


def pose(arm, act_name, frame=0):
    act = bpy.data.actions[act_name]; arm.animation_data_create(); arm.animation_data.action = act
    if hasattr(arm.animation_data, 'action_slot') and act.slots:
        arm.animation_data.action_slot = act.slots[0]
    SC.frame_set(frame)


with bpy.data.libraries.load(REF, link=False) as (src, dst):
    dst.objects = ['SK_Engineer_LOD0', 'Armature']; dst.actions = ['engineer_idle']
HUM, HARM = dst.objects[0], dst.objects[1]
for o in (HUM, HARM):
    SC.collection.objects.link(o)
pose(HARM, 'engineer_idle', int(round(bpy.data.actions['engineer_idle'].frame_range[0])))


def mat_attr(name, attr, rough=0.6):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = attr
    sh = nt.nodes.new('ShaderNodeBsdfPrincipled'); sh.inputs['Roughness'].default_value = rough
    nt.links.new(at.outputs['Color'], sh.inputs['Base Color']); nt.links.new(sh.outputs[0], out.inputs['Surface']); return m


def mat_flat(name, rgb, emit=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    if emit:
        sh = nt.nodes.new('ShaderNodeEmission'); sh.inputs['Color'].default_value = (*rgb, 1)
    else:
        sh = nt.nodes.new('ShaderNodeBsdfPrincipled'); sh.inputs['Base Color'].default_value = (*rgb, 1); sh.inputs['Roughness'].default_value = 0.7
    nt.links.new(sh.outputs[0], out.inputs['Surface']); return m


def set_mat(ob, m):
    ob.data.materials.clear(); ob.data.materials.append(m)
    for p in ob.data.polygons:
        p.material_index = 0


ZONE = mat_attr('R006_Zone', 'zone_rgb')
for ob in OBS.values():
    set_mat(ob, ZONE)
set_mat(HUM, mat_flat('R006_Ghost', (0.55, 0.58, 0.60)))
# bone colours of A for the part / joint diagram (one colour per mechanism group)
GROUP = {'root': (0.5, 0.5, 0.5), 'chassis': (0.45, 0.5, 0.55), 'steer': (0.95, 0.6, 0.2), 'wheel': (0.25, 0.25, 0.28), 'trunk': (0.35, 0.6, 0.85),
         'drawer': (0.55, 0.85, 0.45), 'mast': (0.75, 0.45, 0.85), 'sensor': (0.95, 0.95, 0.95), 'arm': (0.9, 0.35, 0.35)}
A = OBS['A']; me = A.data; col = me.color_attributes.new('bone_rgb', 'FLOAT_COLOR', 'POINT')
for v in me.vertices:
    bn = A.vertex_groups[max(v.groups, key=lambda g: g.weight).group].name
    key = 'arm' if bn.startswith('arm') else bn.split('_')[0]
    rgb = GROUP[key]
    if bn == 'arm_fore':
        rgb = (0.95, 0.6, 0.5)
    elif bn == 'arm_tool':
        rgb = (0.98, 0.82, 0.55)
    elif bn == 'mast_2':
        rgb = (0.6, 0.35, 0.75)
    elif bn == 'sensor_tilt':
        rgb = (0.75, 0.9, 0.95)
    col.data[v.index].color = (*rgb, 1)
BONEMAT = mat_attr('R006_Bone', 'bone_rgb', rough=0.8)

world = SC.world or bpy.data.worlds.new('W'); SC.world = world; world.use_nodes = True
bg = world.node_tree.nodes.get('Background'); bg.inputs['Color'].default_value = (0.045, 0.055, 0.06, 1); bg.inputs['Strength'].default_value = 1.0


def light(name, rot, energy, angle=6):
    d = bpy.data.lights.new(name, 'SUN'); d.energy = energy; d.angle = math.radians(angle)
    o = bpy.data.objects.new(name, d); o.rotation_euler = Euler(rot); SC.collection.objects.link(o); return o


LIGHTS = [light('Key', (math.radians(50), 0, math.radians(125)), 3.2), light('Fill', (math.radians(65), 0, math.radians(35)), 0.9, 20),
          light('Rim', (math.radians(60), 0, math.radians(-95)), 1.6)]


def boxmesh(name, x0, x1, y0, y1, z0, z1, m):
    me_ = bpy.data.meshes.new(name)
    vs = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    me_.from_pydata(vs, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    o = bpy.data.objects.new(name, me_); SC.collection.objects.link(o); set_mat(o, m); return o


FLOOR = boxmesh('Floor', -400, 400, -400, 400, -1, 0, mat_flat('R006_Floor', (0.12, 0.14, 0.15)))
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); SC.collection.objects.link(cam); SC.camera = cam
SCENERY = []


def shoot(name, show, loc, look, ortho=None, lens=50, res=(800, 1200), samples=48):
    for o in list(OBS.values()) + [HUM] + SCENERY:
        o.hide_render = o not in show
    cam.location = loc; d = Vector(look) - Vector(loc); cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    cam.data.type = 'ORTHO' if ortho else 'PERSP'
    if ortho:
        cam.data.ortho_scale = ortho
    cam.data.lens = lens; cam.data.clip_end = 5000
    SC.render.resolution_x, SC.render.resolution_y = res; SC.render.resolution_percentage = 100; SC.cycles.samples = samples
    SC.render.filepath = os.path.join(OUT, name + '.png'); bpy.ops.render.render(write_still=True)
    print('R006_SHOT', name, flush=True)


# recommended A: stowed orthographic views + three-quarter views (stowed / working)
pose(RIGS['A'], 'A_stow')
shoot('A_front', [A], (600, 0, 85), (0, 0, 85), ortho=200, res=(800, 1200))
shoot('A_back', [A], (-600, 0, 85), (0, 0, 85), ortho=200, res=(800, 1200))
shoot('A_side', [A], (0, -600, 85), (0, 0, 85), ortho=200, res=(800, 1200))
shoot('A_34', [A], (330, -260, 190), (0, 0, 80), lens=55, res=(1000, 1200), samples=64)
set_mat(A, BONEMAT); shoot('A_bones', [A], (330, -260, 190), (0, 0, 80), lens=55, res=(1000, 1200), samples=24); set_mat(A, ZONE)
pose(RIGS['A'], 'A_work', 110)
shoot('A_34_work', [A], (330, -260, 190), (0, 0, 95), lens=55, res=(1000, 1200), samples=64)
# proposals B and C (stowed and working, same camera and scale as A)
for k, acts in (('B', ('B_stow', 'B_work')), ('C', ('C_gait', 'C_work'))):
    for a in acts:
        pose(RIGS[k], a, 6 if a == 'C_gait' else 0)
        shoot('%s_34_%s' % (k, a.split('_')[1]), [OBS[k]], (330, -260, 190), (0, 0, 80), lens=55, res=(1000, 1200), samples=64)
pose(RIGS['A'], 'A_stow')
pose(RIGS['A'], 'A_move', 0); shoot('A_34_move', [A], (330, -260, 190), (0, 0, 80), lens=55, res=(1000, 1200), samples=64)
# work deploy sequence (side, ortho)
for f in (0, 20, 40, 60, 110, 180):
    pose(RIGS['A'], 'A_work', f)
    shoot('A_work_%03d' % f, [A], (0, -600, 95), (25, 0, 95), ortho=210, res=(460, 760), samples=20)
# cabin scale: interior opening 180 cm wide, header 250 cm; human ghost left, A stowed right (front view)
frame_m = mat_flat('R006_Frame', (0.30, 0.34, 0.36))
SCENERY += [boxmesh('post_l', -9, 9, 90, 99, 0, 250, frame_m), boxmesh('post_r', -9, 9, -99, -90, 0, 250, frame_m), boxmesh('header', -9, 9, -99, 99, 250, 268, frame_m)]
pose(RIGS['A'], 'A_stow')
RIGS['A'].location = (0, 48, 0); HARM.location = (0, -48, 0); SC.frame_set(0)
shoot('cabin_front', [A, HUM] + SCENERY, (900, 0, 140), (0, 0, 140), ortho=300, res=(1300, 1300), samples=48)
RIGS['A'].location = (0, 0, 0); HARM.location = (0, 0, 0)
for o in SCENERY:
    o.hide_render = True
# engineering / pump station, side view: block face 52.5, status screen 72.6 (centre 186.9), pipe 229.3 over the stand point
st_m = mat_flat('R006_Station', (0.26, 0.30, 0.32)); scr_m = mat_flat('R006_Screen', (0.08, 0.16, 0.18))
SCENERY[:] = [boxmesh('block', 52.5, 110, -35, 35, 0, 100, st_m), boxmesh('motor', 52.5, 75, -16, 16, 100, 148, st_m),
              boxmesh('screen', 72.6, 74.0, -15.5, 15.5, 178.9, 194.9, scr_m), boxmesh('screen_post', 74.0, 80.0, -4, 4, 148, 200, st_m)]
pm = bpy.data.meshes.new('pipe'); pipe = bpy.data.objects.new('pipe', pm); SC.collection.objects.link(pipe)
bm_ = bmesh.new()
bmesh.ops.create_cone(bm_, cap_ends=True, segments=16, radius1=4.7, radius2=4.7, depth=160, matrix=Matrix.Translation((15, 0, 234.0)) @ Matrix.Rotation(math.radians(90), 4, 'X'))
bm_.to_mesh(pm); bm_.free(); set_mat(pipe, st_m); SCENERY.append(pipe)
HARM.location = (-95, 0, 0)                                               # human ghost behind the robot for scale
pose(RIGS['A'], 'A_work', 110)
shoot('station_side', [A, HUM] + SCENERY, (20, -900, 130), (20, 0, 130), ortho=300, res=(1300, 1300), samples=48)
HARM.location = (0, 0, 0)
print('R006_RENDER_OK', flush=True)
