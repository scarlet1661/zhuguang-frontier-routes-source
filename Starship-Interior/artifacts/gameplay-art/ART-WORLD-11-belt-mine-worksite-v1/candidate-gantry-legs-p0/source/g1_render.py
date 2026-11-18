# ART-WORLD-11 candidate-gantry-legs-p0 (Claude, MAIN618): same-camera CPU full frames, 1280 x 720, before / after, for the two contract poses.
# Cameras: berth-wide (site eye (109.82, -109.82, 39.44) m, equal to OreBin611/scope.json camera) and approach-near (site eye (734.25, -6.07, 7.17) m,
# equal to Scarp610/scope.json cameras[0]); horizontal FOV 52.
# before = row belt_mine/000 with the installed gantry FBX of MAIN563; after = the same row with the candidate.
# Everything else is identical in both frames: the other belt_mine rows of the current assembly.json that have an FBX source in the frozen art
# packages (reuse rows at the level the assembly forces), the mother rock of desktop MAIN615 (launch-channel FBX), the pad box.
# Look: the machines of the MAIN563 worksite (gantry, conveyor, crusher, derrick, ore bins) carry their installed base colour page through UV0;
# everything else has the flat DiffuseColor of its FBX material; rock in two flat greys.
# Light: DESIGN LIGHTING, not the game: one sun from the direction of the sun-aligned capture of MAIN614 (site (0.888, -0.177, 0.424)), shadows
# from everything including the rock; plus an even ambient term added to every surface (emission = colour x ambient), so shaded faces keep the
# level they have in the MAIN615 capture. No second light, no sky bounce, no photo rock material, no ship, no HUD, no MAIN571 environment rocks;
# rows 006 / 007 are shown uncut. Cycles CPU, 4 threads, Standard view transform.
# Usage: run_bl.ps1 -Script g1_render.py -ScriptArgs "<candidate fbx>|<out dir>|<tag>[|<samples>]"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]; CAND, OUT, TAG = A[:3]; SAMPLES = int(A[3]) if len(A) > 3 else 48; sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from g1_common import *
ROCK = os.path.join(EV, 'RockStation613', 'author-p0', 'launch-channel', 'SM_W14_MotherRock.fbx'); AMBIENT = (0.085, 0.105, 0.125); SUN = np.array([0.8882, -0.1774, 0.4238]); SUN_STRENGTH = 2.6; PAGE = os.path.join(M563, 'textures', 'T_W11_MineWorksite_BC.png')
W11M = os.path.join(M563, 'fbx'); DIRS = {'SM_W04_Mine_LoaderGantry': W11M, 'SM_W04_Mine_Conveyor': W11M, 'SM_W04_Mine_Crusher': W11M, 'SM_W04_Mine_Derrick': W11M, 'SM_W04_Mine_OreBin': os.path.join(W11, 'candidate-ore-bin-roof-p0', 'fbx'),
        'SM_W04_Mine_CutFace': os.path.join(W11, 'candidate-cutface-p0', 'fbx'), 'SM_W04_Mine_DeckSouth': os.path.join(W13, 'candidate-decks-p0', 'fbx'), 'SM_W04_Mine_DeckNorth': os.path.join(W13, 'candidate-decks-p0', 'fbx'), 'SM_W04_Mine_RockC': os.path.join(W13, 'candidate-rockc-p1', 'fbx'),
        'SM_W04_Mine_RockMain': os.path.join(W13, 'candidate-rockmain-p1', 'fbx'), 'SM_W04_Mine_RockB': os.path.join(W13, 'candidate-rocks-p0', 'fbx'), 'SM_W04_Mine_Boulder': os.path.join(W13, 'candidate-rocks-p0', 'fbx'), 'SM_W04_ApproachBuoy': os.path.join(W04, 'fbx'),
        'SM_W14_PadBaseN': os.path.join(W14, 'candidate-pad-supports-p0-r1', 'fbx'), 'SM_W14_PadBaseS': os.path.join(W14, 'candidate-pad-supports-p0-r1', 'fbx')}; PAGED = {'SM_W04_Mine_LoaderGantry', 'SM_W04_Mine_Conveyor', 'SM_W04_Mine_Crusher', 'SM_W04_Mine_Derrick'}
def find(name, lod):
    """worksite pieces have one level; the reuse rows of the WORLD-02 kit are shown at the level the assembly forces (forcedLod 1 = LOD0 ... 3 = LOD2)"""
    c = [os.path.join(DIRS[name], name + '.fbx')] if name in DIRS else [os.path.join(W02, 'fbx', '%s_LOD%d.fbx' % (name, max(0, int(lod or 3) - 1)))]; c = [p for p in c if os.path.exists(p)]; return c[0] if c else None
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; os.makedirs(OUT, exist_ok=True); MATS = {}; B3 = lambda p: Vector((p[0], -p[1], p[2])); BD = lambda d: Vector((d[0], -d[1], d[2]))
def amb(nt, b, colour_socket=None, col=None):
    """the ambient term: emission = colour x AMBIENT"""
    mx = nt.nodes.new('ShaderNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0; mx.inputs[2].default_value = (*AMBIENT, 1)
    if colour_socket is not None: nt.links.new(colour_socket, mx.inputs[1])
    else: mx.inputs[1].default_value = (*col, 1)
    e = b.inputs.get('Emission Color') or b.inputs.get('Emission'); nt.links.new(mx.outputs[0], e); b.inputs['Emission Strength'].default_value = 1.0
def flat(name, col):
    k = (name, tuple(round(c, 4) for c in col))
    if k not in MATS: m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.8; amb(m.node_tree, b, None, col); MATS[k] = m
    return MATS[k]
def paged():
    if 'PAGE' not in MATS:
        m = bpy.data.materials.new('MI_W11_page'); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']; uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap'; t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(PAGE); t.image.colorspace_settings.name = 'sRGB'; t.extension = 'REPEAT'
        nt.links.new(uv.outputs['UV'], t.inputs['Vector']); nt.links.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.7; amb(nt, b, t.outputs['Color']); MATS['PAGE'] = m
    return MATS['PAGE']
def add(name, T, M, mats, UV=None, page=False):
    """T in site metres; the site -> Blender mirror flips the winding, which is irrelevant here (flat shading, two-sided)"""
    me = bpy.data.meshes.new(name); me.from_pydata([B3(p) for t in T for p in t], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T))]); me.update(); ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob)
    if page and UV is not None: L = me.uv_layers.new(name='UVMap'); L.data.foreach_set('uv', np.asarray(UV, np.float32).reshape(-1)); ob.data.materials.append(paged()); return ob
    for nm, col in mats: ob.data.materials.append(flat(nm, col))
    me.polygons.foreach_set('material_index', [int(min(m, len(mats) - 1)) for m in M]); return ob
loaded, skipped = [], {}; cache = {}
for row in [r for r in ASM['pieces'] if r['site'] == 'belt_mine']:
    name = row['asset'].rsplit('/', 1)[1]
    if row['id'] == CON['site'] or name == 'SM_W14_MotherRock': continue
    path = find(name, row.get('forcedLod'))
    if not path: skipped[row['id']] = name; continue
    if path not in cache: cache[path] = read_tris(path)
    T, M, mats, UV = cache[path]; add(row['id'], place(row, T), M, mats, UV, name in PAGED); loaded.append(row['id'])
T, M, mats, UV = read_tris(ROCK); add('ROCK', T, M, [('ROCK_NATURAL', (0.33, 0.31, 0.28)), ('ROCK_CUT', (0.46, 0.44, 0.40))])
me = bpy.data.meshes.new('pad'); Vp = [B3((x, y, z)) for x in (-70, 70) for y in (-60, 60) for z in (-2.15, -1.65)]; me.from_pydata(Vp, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); me.update(); ob = bpy.data.objects.new('REF_Pad', me); SC.collection.objects.link(ob); ob.data.materials.append(flat('PAD', (0.20, 0.21, 0.22)))
STATE = {}
for st, path in (('before', SRC), ('after', CAND)): T, M, mats, UV = read_tris(path); STATE[st] = add('GANTRY_' + st, place(ROW, T), M, mats, UV, True)
wd = bpy.data.worlds.new('w'); wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (0.012, 0.014, 0.018, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 1.0; SC.world = wd; wd.cycles_visibility.diffuse = False; wd.cycles_visibility.glossy = False
sd = bpy.data.lights.new('SUN', 'SUN'); sd.energy = SUN_STRENGTH; sd.angle = math.radians(2.0); so = bpy.data.objects.new('SUN', sd); SC.collection.objects.link(so); so.rotation_mode = 'QUATERNION'; so.rotation_quaternion = BD(SUN).normalized().to_track_quat('Z', 'Y')
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = 0.5; cam.data.clip_end = 30000; SC.collection.objects.link(cam); SC.camera = cam
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.samples = SAMPLES; SC.cycles.use_denoising = True; SC.cycles.max_bounces = 2
SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.render.resolution_percentage = 100; SC.view_settings.view_transform = 'Standard'; SC.view_settings.look = 'None'; SC.view_settings.exposure = 0.0; SC.render.image_settings.file_format = 'PNG'; files = {}; CAMS = cameras()
for view, cm in CAMS.items():
    cam.data.angle = math.radians(cm['fov']); fb, ub = BD(cm['fw']).normalized(), BD(cm['up']).normalized(); Mx = Matrix((fb.cross(ub).normalized(), ub, -fb)).transposed().to_4x4(); Mx.translation = B3(cm['eye']); cam.matrix_world = Mx
    for st in ('before', 'after'):
        for k, o in STATE.items(): o.hide_render = k != st
        fn = '%s_%s_%s_720.png' % (TAG, view, st); SC.render.filepath = os.path.join(OUT, fn); bpy.ops.render.render(write_still=True); files[view + '/' + st] = fn; print('G1_RENDER', fn, flush=True)
json.dump({'views': {k: {'eyeSiteM': c['eye'].tolist(), 'forward': c['fw'].tolist(), 'up': c['up'].tolist(), 'fovH': c['fov']} for k, c in CAMS.items()}, 'size': [1280, 720], 'samples': SAMPLES, 'denoise': True, 'threads': 4, 'cpuOnly': True, 'viewTransform': 'Standard, exposure 0 (all frames)',
           'light': 'design lighting: one sun towards site %s, strength %s, with shadows from everything; ambient term %s added to every surface; no second light' % (SUN.tolist(), SUN_STRENGTH, AMBIENT), 'before': {'fbx': rel(SRC), 'sha256': sha(SRC)}, 'after': {'fbx': 'fbx/' + os.path.basename(CAND), 'sha256': sha(CAND)},
           'assembly': {'path': rel(ASMP), 'sha256': sha(ASMP)}, 'motherRock': {'path': rel(ROCK), 'sha256': sha(ROCK)}, 'page': {'path': rel(PAGE), 'sha256': sha(PAGE)}, 'rowsLoaded': loaded, 'rowsWithoutASource': skipped,
           'look': 'MAIN563 machines with their installed base colour page (no normal map, no roughness / metal map); everything else flat DiffuseColor; rock in two flat greys', 'notLoaded': 'ship, HUD, the 61 MAIN571 environment rocks, the photo rock material, the lights and exposure of the game; rows 006 / 007 are shown uncut', 'files': files},
          open(os.path.join(OUT, TAG + '-render-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('G1_RENDER_DONE', 'loaded', len(loaded), 'skipped', skipped)
