# ART-WORLD-14 candidate-forecourt-ledges-p0 (Claude, MAIN614): same-camera, same-light CPU full frames, 1280 x 720, before / after.
# Camera: the approach pose of the contract capture approach-near-sun-aligned.png (site eye 734.2 m out; equal to Scarp610/scope.json cameras[0]).
# Light: one sun from the direction of that capture (its sun rotator in the site frame), strength 3.4, + sky 0.035; AgX, exposure 0.
# before = the base FBX of the contract (MAIN613 candidate with the engineering launch-channel correction); after = the candidate FBX.
# Everything else identical: the belt_mine rows of assembly.json that have an FBX source in the frozen packages, the pad box.
# Look: grey model (rock natural / cut two flat greys; machines and bins with the MAIN563 page). NOT loaded: the ship, the HUD, the 61 MAIN571
# environment rocks, the game's second light and photo materials; rows 006 / 007 are shown uncut. Cycles CPU, 4 threads.
# Usage: run_bl.ps1 -Script h1_render.py -ScriptArgs "<candidate fbx>|<out dir>|<tag>[|<samples>]"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]; CAND, OUT, TAG = A[:3]; SAMPLES = int(A[3]) if len(A) > 3 else 32; sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from h1_rows import *
GREY = {'ROCK_NATURAL': (0.33, 0.31, 0.28), 'ROCK_CUT': (0.46, 0.44, 0.40), 'DECK': (0.20, 0.21, 0.22), 'PAD': (0.20, 0.21, 0.22), 'BASE': (0.13, 0.14, 0.16), 'OTHER': (0.42, 0.44, 0.46), 'BUOY': (0.80, 0.45, 0.15)}
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; os.makedirs(OUT, exist_ok=True); mats = {}; B = lambda p: Vector((p[0], -p[1], p[2])); BD = lambda d: Vector((d[0], -d[1], d[2]))
def flat(name):
    if name not in mats: m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*GREY[name], 1); b.inputs['Roughness'].default_value = 0.85; mats[name] = m
    return mats[name]
def page():
    if 'PAGE' in mats: return mats['PAGE']
    m = bpy.data.materials.new('MI_W11'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'
    def img(f, cs): t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, f)); t.image.colorspace_settings.name = cs; nt.links.new(uv.outputs['UV'], t.inputs['Vector']); return t
    tb, to = img('T_W11_MineWorksite_BC.png', 'sRGB'), img('T_W11_MineWorksite_ORM.png', 'Non-Color'); sp = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(to.outputs['Color'], sp.inputs['Color'])
    nt.links.new(tb.outputs['Color'], b.inputs['Base Color']); nt.links.new(sp.outputs['Green'], b.inputs['Roughness']); nt.links.new(sp.outputs['Blue'], b.inputs['Metallic']); mats['PAGE'] = m; return m
def add_mesh(name, tris, mat, uv=None, nrm=None):
    me = bpy.data.meshes.new(name); me.from_pydata([B(p) for t in tris for p in t], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(tris))]); me.update()
    if uv is not None: L = me.uv_layers.new(name='UVMap'); L.data.foreach_set('uv', np.asarray(uv, np.float32).reshape(-1))
    if nrm is not None:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        if hasattr(me, 'use_auto_smooth'): me.use_auto_smooth = True
        me.normals_split_custom_set([tuple(BD(n).normalized()) for n in np.asarray(nrm).reshape(-1, 3)]); me.update()
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); ob.data.materials.append(mat); return ob
ROWS, skipped = rows(); loaded = list(ROWS)
for rid, (Wd, UV, name) in ROWS.items():
    if name in PAGE_PIECES and UV is not None: add_mesh(rid, Wd, page(), UV)
    else: add_mesh(rid, Wd, flat('ROCK_NATURAL' if 'Rock' in name or 'Boulder' in name else 'ROCK_CUT' if 'CutFace' in name else 'DECK' if 'Deck' in name else 'BASE' if 'PadBase' in name else 'BUOY' if 'Buoy' in name else 'OTHER'))
me = bpy.data.meshes.new('pad'); Vp = [B((x, y, z)) for x in (-70, 70) for y in (-60, 60) for z in (-2.15, -1.65)]; me.from_pydata(Vp, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); me.update(); ob = bpy.data.objects.new('REF_Pad', me); SC.collection.objects.link(ob); ob.data.materials.append(flat('PAD'))
STATE = {}
for st, path in (('before', SRC), ('after', CAND)):
    R = Rock(path); T = R.V[R.TRI]; Nn = sdir(R.NT[R.NI]); STATE[st] = [add_mesh('ROCK_%s_%d' % (st, s_), T[R.MAT == s_], flat('ROCK_NATURAL' if s_ == 0 else 'ROCK_CUT'), None, Nn[R.MAT == s_]) for s_ in (0, 1)]
wd = bpy.data.worlds.new('w'); wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (0.035, 0.04, 0.05, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 1.0; SC.world = wd
SUN = sun_site(); sd = bpy.data.lights.new('SUN', 'SUN'); sd.energy = 3.4; sd.angle = math.radians(2.0); so = bpy.data.objects.new('SUN', sd); SC.collection.objects.link(so); so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = BD(SUN).normalized().to_track_quat('Z', 'Y')
cm = camera(); cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = 0.5; cam.data.clip_end = 30000; cam.data.angle = math.radians(cm['fov']); SC.collection.objects.link(cam); SC.camera = cam
fb, ub = BD(cm['fw']).normalized(), BD(cm['up']).normalized(); M = Matrix((fb.cross(ub).normalized(), ub, -fb)).transposed().to_4x4(); M.translation = B(cm['eye']); cam.matrix_world = M
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.samples = SAMPLES; SC.cycles.use_denoising = True; SC.cycles.max_bounces = 4
SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.render.resolution_percentage = 100; SC.view_settings.view_transform = 'AgX'; SC.view_settings.exposure = 0.0; SC.render.image_settings.file_format = 'PNG'; files = {}
for st in ('before', 'after'):
    for k, obs in STATE.items():
        for o in obs: o.hide_render = k != st
    fn = '%s_approach-near_%s_720.png' % (TAG, st); SC.render.filepath = os.path.join(OUT, fn); bpy.ops.render.render(write_still=True); files[st] = fn; print('H1_RENDER', fn, flush=True)
json.dump({'view': 'approach-near (pose of approach-near-sun-aligned.png of the contract; equal to Scarp610/scope.json cameras[0])', 'eyeSiteM': cm['eye'].tolist(), 'forward': cm['fw'].tolist(), 'up': cm['up'].tolist(), 'fovH': cm['fov'], 'size': [1280, 720], 'samples': SAMPLES, 'denoise': True, 'threads': 4,
           'viewTransform': 'AgX, exposure 0 (both states)', 'sunTowardsSite': SUN.tolist(), 'sun': 'one sun, strength 3.4, angle 2 deg, direction of the sun-aligned capture (the game has two lights turned to this direction there)', 'sky': [0.035, 0.04, 0.05],
           'before': {'fbx': os.path.relpath(SRC, GAME).replace(os.sep, '/'), 'sha256': sha(SRC)}, 'after': {'fbx': 'fbx/SM_W14_MotherRock.fbx', 'sha256': sha(CAND)}, 'assembly': {'path': os.path.relpath(ASMP, GAME).replace(os.sep, '/'), 'sha256': sha(ASMP)}, 'rowsLoaded': loaded, 'rowsWithoutASource': skipped, 'look': 'grey model: flat greys on rock, old rocks, decks, pad, bases; machines and bins with the MAIN563 page',
           'notLoaded': 'the ship, the HUD, the 61 MAIN571 environment rocks, the photo rock material and the second light of the game; rows 006 / 007 are shown uncut', 'files': files, 'cpuOnly': True}, open(os.path.join(OUT, TAG + '-render-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('H1_RENDER_DONE')
