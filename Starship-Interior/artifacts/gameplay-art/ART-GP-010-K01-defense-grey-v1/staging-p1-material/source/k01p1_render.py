# ART-GP-010-P1-A (Claude): Cycles CPU material samples (design images, not Unreal / GPU evidence). Opens K01Def_P1A.blend, adds the whole
# current-import K-01 (ship-current-B.npz, neutral grey: the import has no per-face K-01 material here) as a render-only mesh, poses the T2
# (primary) and T1 (comparison) assemblies with k01d_design.stow_joints and shoots fixed cameras: Codex default orbit zoom deployed / stowed,
# close 3/4 views with the design-only decal quads, and the barrel_rest LOD0 chamfer against the LOD1 box. Nothing is saved to the .blend.
# Usage: blender -b K01Def_P1A.blend --python k01p1_render.py -- <source dir> <work dir> <p0 package dir>
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:]; SRC, WORK, P0D = argv[:3]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k01d_design as D
OUT = os.path.join(WORK, 'renders'); os.makedirs(OUT, exist_ok=True)
SC = bpy.context.scene
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.use_denoising = True; SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.denoising_use_gpu = False
SC.render.threads_mode = 'FIXED'; SC.render.threads = max(2, (os.cpu_count() or 4) // 2); SC.cycles.max_bounces = 4
SC.view_settings.view_transform = 'AgX'; SC.view_settings.look = 'AgX - Base Contrast'; SC.render.film_transparent = False
SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGB'
SITES = json.load(open(os.path.join(P0D, 'data', 'sites.json'), encoding='utf-8'))
for c in bpy.data.collections:
    if c.name.startswith('K01_Reference_local') or c.name.startswith('K01Def_P1A_Parts'):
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
sm = bpy.data.materials.new('ship'); sm.use_nodes = True; sb = sm.node_tree.nodes['Principled BSDF']          # as P0
sb.inputs['Base Color'].default_value = (0.30, 0.33, 0.37, 1); sb.inputs['Roughness'].default_value = 0.6; me.materials.append(sm)
world = SC.world or bpy.data.worlds.new('W'); SC.world = world; world.use_nodes = True
bg = world.node_tree.nodes['Background']; bg.inputs['Color'].default_value = (0.045, 0.05, 0.058, 1); bg.inputs['Strength'].default_value = 1.0
for name, rot, energy, ang in (('Key', (50, 0, 140), 3.2, 4), ('Fill', (70, 0, 30), 0.8, 25), ('Rim', (60, 0, -95), 1.6, 6)):   # P0 lighting
    d = bpy.data.lights.new(name, 'SUN'); d.energy = energy; d.angle = math.radians(ang)
    o = bpy.data.objects.new(name, d); o.rotation_euler = [math.radians(a) for a in rot]; SC.collection.objects.link(o)
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); SC.collection.objects.link(cam); SC.camera = cam
ASM = {k: {pid: bpy.data.objects['K01Def_%s_%s' % (k, pid)] for pid in D.ORDER} for k in ('T1', 'T2')}
DEC = {k: [o for o in bpy.data.objects if o.name.startswith('DECAL_%s_' % k)] for k in ('T1', 'T2')}
CAMS = {}


def pose(key, j):
    o = ASM[key]
    o['yaw'].rotation_euler = (0, 0, math.radians(-j['yaw'])); o['arm'].rotation_euler = (0, math.radians(-j['arm']), 0)
    o['carrier'].rotation_euler = (0, math.radians(-j['pitch']), 0)


def show(sites, ship=True, decals=True):
    for k, o in ASM.items():
        for ob in o.values():
            ob.hide_render = k not in sites
        for ob in DEC[k]:
            ob.hide_render = not (decals and k in sites)
    SHIP.hide_render = not ship


def shoot(name, loc, look, ortho=None, fov=None, res=(960, 720), samples=64):
    cam.location = loc; cam.rotation_euler = (Vector(look) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.type = 'ORTHO' if ortho else 'PERSP'; cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36.0
    if ortho:
        cam.data.ortho_scale = ortho
    else:
        cam.data.lens = 18.0 / math.tan(math.radians(fov) / 2)
    cam.data.clip_start = 2.0; cam.data.clip_end = 20000
    SC.render.resolution_x, SC.render.resolution_y = res; SC.render.resolution_percentage = 100; SC.cycles.samples = samples
    SC.render.filepath = os.path.join(OUT, name + '.png'); bpy.context.view_layer.update(); bpy.ops.render.render(write_still=True)
    mw = cam.matrix_world
    CAMS[name] = {'location': list(loc), 'look': list(look), 'ortho': ortho, 'fovH': fov, 'res': list(res), 'right': list(mw.col[0][:3]), 'up': list(mw.col[1][:3]),
                  'back': list(mw.col[2][:3]), 'frame': 'Blender build frame B (cm, +X forward, +Y port, +Z up)'}
    print('K01P1_SHOT', name, flush=True)


def site_b(key):
    o = SITES[key]['originUeCm']; return Vector((o[0], -o[1], o[2]))


EYE = Vector((2255.956, 1824.305, 1192.050))                            # Codex default orbit eye (UE y negated), as P0
AIM = (30.0, 15.0)
for key in ('T2', 'T1'):                                                 # 1 normal play distance: default orbit eye zoomed onto the site
    show([key])
    for tag, S in (('deployed', 0.0), ('stowed', 1.0)):
        pose(key, D.stow_joints(S, AIM)); shoot('orbit_zoom_%s_%s' % (key, tag), EYE, site_b(key) + Vector((0, 0, 60)), fov=9.0)
show(['T2'])                                                             # 2 close 3/4 from starboard-front, T2 primary, decal candidates on
for tag, S in (('deployed', 0.0), ('stowed', 1.0)):
    pose('T2', D.stow_joints(S, AIM))
    shoot('close_T2_%s' % tag, site_b('T2') + Vector((330, -300, 230)), site_b('T2') + Vector((30, 0, 60 if S else 80)), fov=40.0, res=(1100, 800), samples=96)
show(['T2'], ship=False, decals=False)                                   # 3 barrel_rest: LOD0 chamfer vs LOD1 box (P0), turret only
pose('T2', D.stow_joints(0.0, (0.0, 40.0)))
yaw = ASM['T2']['yaw']; lod0 = yaw.data
for tag, mesh in (('LOD0', lod0), ('LOD1', bpy.data.meshes['SM_K01Def_yaw_LOD1'])):
    yaw.data = mesh
    shoot('rest_%s' % tag, site_b('T2') + Vector((66 + 70, -17 - 60, 9.5 + 15.3 + 45)), site_b('T2') + Vector((66, 0, 9.5 + 11)), fov=30.0, res=(640, 480), samples=96)
yaw.data = lod0
json.dump(CAMS, open(os.path.join(OUT, 'cameras.json'), 'w', encoding='utf-8'), indent=1)
print('K01P1_RENDER_OK', len(CAMS), flush=True)
