# ART-GP-010-P0 (Claude): Cycles CPU renders for the boards (design images, not Unreal / GPU evidence). Opens the built .blend, adds the
# whole current-import K-01 (ship-current-B.npz) as a render-only mesh, poses the two site assemblies with k01d_design.stow_joints and shoots
# fixed cameras. Nothing is saved back to the .blend. Camera parameters of every shot go to renders/cameras.json for the board overlays.
# Usage: blender -b K01Def_grey_P0.blend --python k01d_render.py -- <source dir> <work dir>
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]; SRC, WORK = argv[0], argv[1]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k01d_design as D
OUT = os.path.join(WORK, 'renders'); os.makedirs(OUT, exist_ok=True)
SC = bpy.context.scene
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.use_denoising = True; SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.denoising_use_gpu = False
SC.render.threads_mode = 'FIXED'; SC.render.threads = max(2, (os.cpu_count() or 4) // 2); SC.cycles.max_bounces = 4
SC.view_settings.view_transform = 'AgX'; SC.view_settings.look = 'AgX - Base Contrast'; SC.render.film_transparent = False
SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGB'
SITES = json.load(open(os.path.join(WORK, 'data', 'sites.json'), encoding='utf-8'))
for c in bpy.data.collections:
    if c.name.startswith('K01_Reference_local') or c.name.startswith('K01Def_Parts'):
        c.hide_render = True
for ob in bpy.data.objects:
    if ob.type == 'EMPTY':
        ob.hide_render = True
    if ob.animation_data:
        ob.animation_data_clear()
Z = np.load(os.path.join(WORK, 'data', 'ship-current-B.npz')); T = Z['tris'].astype(np.float64)
me = bpy.data.meshes.new('K01_current_import'); n = len(T)
me.vertices.add(n * 3); me.vertices.foreach_set('co', T.reshape(-1).astype(np.float32))
me.loops.add(n * 3); me.loops.foreach_set('vertex_index', np.arange(n * 3, dtype=np.int32))
me.polygons.add(n); me.polygons.foreach_set('loop_start', np.arange(0, n * 3, 3, dtype=np.int32))
me.update(calc_edges=True); me.validate(verbose=False)
SHIP = bpy.data.objects.new('K01_current_import', me); SC.collection.objects.link(SHIP)
sm = bpy.data.materials.new('ship'); sm.use_nodes = True; sb = sm.node_tree.nodes['Principled BSDF']
sb.inputs['Base Color'].default_value = (0.30, 0.33, 0.37, 1); sb.inputs['Roughness'].default_value = 0.6; me.materials.append(sm)
world = SC.world or bpy.data.worlds.new('W'); SC.world = world; world.use_nodes = True
bg = world.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.045, 0.05, 0.058, 1); bg.inputs['Strength'].default_value = 1.0
for name, rot, energy, ang in (('Key', (50, 0, 140), 3.2, 4), ('Fill', (70, 0, 30), 0.8, 25), ('Rim', (60, 0, -95), 1.6, 6)):
    d = bpy.data.lights.new(name, 'SUN'); d.energy = energy; d.angle = math.radians(ang)
    o = bpy.data.objects.new(name, d); o.rotation_euler = [math.radians(a) for a in rot]; SC.collection.objects.link(o)
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); SC.collection.objects.link(cam); SC.camera = cam
ASM = {k: {pid: bpy.data.objects['K01Def_%s_%s' % (k, pid)] for pid in D.ORDER} for k in ('T1', 'T2')}
CAMS = {}


def pose(key, j):
    o = ASM[key]
    o['yaw'].rotation_euler = (0, 0, math.radians(-j['yaw'])); o['arm'].rotation_euler = (0, math.radians(-j['arm']), 0)
    o['carrier'].rotation_euler = (0, math.radians(-j['pitch']), 0)


def show(sites, ship=True):
    for k, o in ASM.items():
        for ob in o.values():
            ob.hide_render = k not in sites
    SHIP.hide_render = not ship


def shoot(name, loc, look, ortho=None, fov=None, res=(1280, 720), samples=48):
    cam.location = loc; cam.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.type = 'ORTHO' if ortho else 'PERSP'; cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36.0
    if ortho:
        cam.data.ortho_scale = ortho
    else:
        cam.data.lens = 18.0 / math.tan(math.radians(fov) / 2)
    cam.data.clip_start = 5.0; cam.data.clip_end = 20000
    SC.render.resolution_x, SC.render.resolution_y = res; SC.render.resolution_percentage = 100; SC.cycles.samples = samples
    SC.render.filepath = os.path.join(OUT, name + '.png'); bpy.context.view_layer.update(); bpy.ops.render.render(write_still=True)
    mw = cam.matrix_world
    CAMS[name] = {'location': list(loc), 'look': list(look), 'ortho': ortho, 'fovH': fov, 'res': list(res), 'right': list(mw.col[0][:3]), 'up': list(mw.col[1][:3]),
                  'back': list(mw.col[2][:3]), 'frame': 'Blender build frame B (cm, +X forward, +Y port, +Z up)'}
    print('K01D_SHOT', name, flush=True)


def site_b(key):
    o = SITES[key]['originUeCm']; return Vector((o[0], -o[1], o[2]))


EYE = Vector((2255.956, 1824.305, 1192.050)); CEN = Vector((0, 0, 100))            # Codex default orbit eye / centre (UE y negated)
AIM = {'T1': (30.0, 15.0), 'T2': (30.0, 15.0)}                         # toward starboard: profile from the port-front default eye
# 1 normal play: default orbit view, whole ship, then the same eye zoomed onto each site (ready and stowed)
for key in ('T1', 'T2'):
    show([key]); pose(key, D.stow_joints(0.0, AIM[key]))
    shoot('orbit_full_%s' % key, EYE, CEN, fov=52.0, samples=48)
    for tag, S in (('ready', 0.0), ('stowed', 1.0)):
        pose(key, D.stow_joints(S, AIM[key])); shoot('orbit_zoom_%s_%s' % (key, tag), EYE, site_b(key) + Vector((0, 0, 60)), fov=9.0, res=(960, 720), samples=64)
    pose(key, D.stow_joints(0.0, AIM[key]))
    shoot('rear_high_%s' % key, site_b(key) + Vector((-900, 650, 520)), site_b(key) + Vector((0, 0, 70)), fov=30.0, res=(960, 720), samples=64)
# 2 stow sequence: side ortho from starboard (camera at -Y_B), nose to the right; both sites
SEQ = [0.0, 0.15, 0.3, 0.45, 0.6, 0.75, 0.9, 1.0]
for key in ('T1', 'T2'):
    show([key])
    for S in SEQ:
        pose(key, D.stow_joints(S, (0.0, 30.0))); c = site_b(key) + Vector((20, 0, 90))
        shoot('seq_%s_%03d' % (key, int(S * 100)), c + Vector((0, -2000, 0)), c, ortho=520.0, res=(640, 480), samples=32)
# 3 parts / joints: turret only, ready and stowed, ortho side / front / top + 3/4
show(['T1'], ship=False)
c = site_b('T1') + Vector((40, 0, 70))
for tag, S in (('ready', 0.0), ('stowed', 1.0)):
    pose('T1', D.stow_joints(S))
    shoot('parts_side_%s' % tag, c + Vector((0, -2000, 0)), c, ortho=360.0, res=(900, 600), samples=48)
    shoot('parts_top_%s' % tag, c + Vector((0, 0, 2000)), c, ortho=360.0, res=(900, 600), samples=48)
    shoot('parts_front_%s' % tag, c + Vector((2000, 0, 0)), c, ortho=360.0, res=(900, 600), samples=48)
pose('T1', D.stow_joints(0.0, (-40.0, 20.0)))                          # barrels to port, seen from starboard-front in profile
shoot('parts_34_ready', site_b('T1') + Vector((330, -300, 230)), site_b('T1') + Vector((30, 20, 85)), fov=40.0, res=(900, 700), samples=64)
pose('T1', D.stow_joints(1.0))
shoot('parts_34_stowed', site_b('T1') + Vector((330, -300, 230)), site_b('T1') + Vector((0, 0, 25)), fov=36.0, res=(900, 700), samples=64)
json.dump(CAMS, open(os.path.join(OUT, 'cameras.json'), 'w', encoding='utf-8'), indent=1)
print('K01D_RENDER_OK', len(CAMS), flush=True)
