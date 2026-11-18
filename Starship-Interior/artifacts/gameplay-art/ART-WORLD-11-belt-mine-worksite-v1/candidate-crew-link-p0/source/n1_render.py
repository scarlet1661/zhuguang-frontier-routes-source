# ART-WORLD-11 candidate-crew-link-p0 (Claude, MAIN617): same-camera CPU full frames of the berth, 1280 x 720, before / after.
# Camera: the berth-wide pose of the engineering captures (site eye (109.82, -109.82, 39.44) m, pitch -13.9, yaw 135, horizontal FOV 52).
# before = row belt_mine/reuse03 with the shared hangar link LOD2 (what the mine shows); after = the same row with the visual mesh.
# Everything else is identical in both frames: the other belt_mine rows of the current assembly.json that have an FBX source in the frozen art
# packages (reuse rows at LOD2, as forced in the assembly; the crew module is the installed shared LOD2), the mother rock of desktop MAIN615
# (launch-channel FBX), the pad box.
# Light: DESIGN LIGHTING, not the game. The place stands in the shade of the cavern and shows almost no direction of light in the MAIN615
# capture, so the frames use one even bluish ambient light tuned so that the hull of the crew module comes out near its level in the
# capture; the rock bodies (mother rock, rows 005 - 007, 019) neither shade nor bounce that light, the other objects do. No sun, no second
# light, no photo rock material, no ship, no HUD, no MAIN571 environment rocks; rows 006 / 007 are shown uncut.
# Flat colours: the DiffuseColor of each FBX material. Cycles CPU, 4 threads, Standard view transform.
# Usage: run_bl.ps1 -Script n1_render.py -ScriptArgs "<visual mesh fbx>|<out dir>|<tag>[|<samples>]"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]; CAND, OUT, TAG = A[:3]; SAMPLES = int(A[3]) if len(A) > 3 else 48; sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from n1_common import *
ROCK = os.path.join(EV, 'RockStation613', 'author-p0', 'launch-channel', 'SM_W14_MotherRock.fbx'); AMBIENT = (0.045, 0.075, 0.090)
W11M = os.path.join(W11, 'candidate-main-p0', 'fbx'); DIRS = {'SM_W04_Mine_LoaderGantry': W11M, 'SM_W04_Mine_Conveyor': W11M, 'SM_W04_Mine_Crusher': W11M, 'SM_W04_Mine_Derrick': W11M, 'SM_W04_Mine_OreBin': os.path.join(W11, 'candidate-ore-bin-roof-p0', 'fbx'),
        'SM_W04_Mine_CutFace': os.path.join(W11, 'candidate-cutface-p0', 'fbx'), 'SM_W04_Mine_DeckSouth': os.path.join(W13, 'candidate-decks-p0', 'fbx'), 'SM_W04_Mine_DeckNorth': os.path.join(W13, 'candidate-decks-p0', 'fbx'), 'SM_W04_Mine_RockC': os.path.join(W13, 'candidate-rockc-p1', 'fbx'),
        'SM_W04_Mine_RockMain': os.path.join(W13, 'candidate-rockmain-p1', 'fbx'), 'SM_W04_Mine_RockB': os.path.join(W13, 'candidate-rocks-p0', 'fbx'), 'SM_W04_Mine_Boulder': os.path.join(W13, 'candidate-rocks-p0', 'fbx'), 'SM_W04_ApproachBuoy': os.path.join(W04, 'fbx'),
        'SM_W14_PadBaseN': os.path.join(W14, 'candidate-pad-supports-p0-r1', 'fbx'), 'SM_W14_PadBaseS': os.path.join(W14, 'candidate-pad-supports-p0-r1', 'fbx')}
def find(name):
    c = [os.path.join(DIRS[name], name + '.fbx')] if name in DIRS else [os.path.join(W02, 'fbx', name + '_LOD2.fbx')]; c = [p for p in c if os.path.exists(p)]; return c[0] if c else None
bpy.ops.wm.read_factory_settings(use_empty=True); SC = bpy.context.scene; os.makedirs(OUT, exist_ok=True); MATS = {}; B3 = lambda p: Vector((p[0], -p[1], p[2])); BD = lambda d: Vector((d[0], -d[1], d[2]))
def mat(name, col):
    k = (name, tuple(round(c, 4) for c in col))
    if k not in MATS: m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = 0.8; MATS[k] = m
    return MATS[k]
def add(name, T, M, mats):
    """T in site metres; the site -> Blender mirror flips the winding, which is irrelevant here (flat shading, two-sided)"""
    me = bpy.data.meshes.new(name); me.from_pydata([B3(p) for t in T for p in t], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T))]); me.update(); ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob)
    for nm, col in mats: ob.data.materials.append(mat(nm, col))
    me.polygons.foreach_set('material_index', [int(min(m, len(mats) - 1)) for m in M]); return ob
def open_to_ambient(ob): ob.visible_shadow = False; ob.visible_diffuse = False; ob.visible_glossy = False          # rock bodies are seen by the camera only
loaded, skipped = [], {}; cache = {}
for row in [r for r in ASM['pieces'] if r['site'] == 'belt_mine']:
    name = row['asset'].rsplit('/', 1)[1]
    if row['id'] == CON['row'] or name == 'SM_W14_MotherRock': continue
    path = find(name)
    if not path: skipped[row['id']] = name; continue
    if path not in cache: cache[path] = read_tris(path)
    T, M, mats = cache[path]; ob = add(row['id'], place(row, T), M, mats); loaded.append(row['id'])
    if 'Rock' in name or 'Boulder' in name: open_to_ambient(ob)
T, M, mats = read_tris(ROCK); open_to_ambient(add('ROCK', T, M, [('ROCK_NATURAL', (0.33, 0.31, 0.28)), ('ROCK_CUT', (0.46, 0.44, 0.40))]))
me = bpy.data.meshes.new('pad'); Vp = [B3((x, y, z)) for x in (-70, 70) for y in (-60, 60) for z in (-2.15, -1.65)]; me.from_pydata(Vp, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); me.update(); ob = bpy.data.objects.new('REF_Pad', me); SC.collection.objects.link(ob); ob.data.materials.append(mat('PAD', (0.20, 0.21, 0.22)))
STATE = {}
for st, path in (('before', gp(S_['truss']['path'])), ('after', CAND)): T, M, mats = read_tris(path); STATE[st] = add('LINK_' + st, place(ROW, T), M, mats)
wd = bpy.data.worlds.new('w'); wd.use_nodes = True; wd.node_tree.nodes['Background'].inputs[0].default_value = (*AMBIENT, 1); wd.node_tree.nodes['Background'].inputs[1].default_value = 1.0; SC.world = wd
cm = berth_camera(); cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_start = 0.5; cam.data.clip_end = 30000; cam.data.angle = math.radians(cm['fov']); SC.collection.objects.link(cam); SC.camera = cam
fb, ub = BD(cm['fw']).normalized(), BD(cm['up']).normalized(); Mx = Matrix((fb.cross(ub).normalized(), ub, -fb)).transposed().to_4x4(); Mx.translation = B3(cm['eye']); cam.matrix_world = Mx
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.samples = SAMPLES; SC.cycles.use_denoising = True; SC.cycles.max_bounces = 4
SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.render.resolution_percentage = 100; SC.view_settings.view_transform = 'Standard'; SC.view_settings.look = 'None'; SC.view_settings.exposure = 0.0; SC.render.image_settings.file_format = 'PNG'; files = {}
for st in ('before', 'after'):
    for k, o in STATE.items(): o.hide_render = k != st
    fn = '%s_berth-wide_%s_720.png' % (TAG, st); SC.render.filepath = os.path.join(OUT, fn); bpy.ops.render.render(write_still=True); files[st] = fn; print('N1_RENDER', fn, flush=True)
ASMP = gp(S_['assembly']['path'])
json.dump({'view': 'berth-wide (pose of the engineering captures; equal to OreBin611/scope.json camera)', 'eyeSiteM': cm['eye'].tolist(), 'forward': cm['fw'].tolist(), 'up': cm['up'].tolist(), 'fovH': cm['fov'], 'size': [1280, 720], 'samples': SAMPLES, 'denoise': True, 'threads': 4, 'cpuOnly': True,
           'viewTransform': 'Standard, exposure 0 (both frames)', 'light': 'design lighting: one even ambient light %s, not shaded by the rock bodies; no sun, no second light' % (AMBIENT,), 'before': {'fbx': S_['truss']['path'], 'sha256': S_['truss']['sha256'], 'level': 'LOD2 of the shared link'}, 'after': {'fbx': 'fbx/' + os.path.basename(CAND), 'sha256': sha(CAND)},
           'assembly': {'path': S_['assembly']['path'], 'sha256': sha(ASMP)}, 'motherRock': {'path': rel(ROCK), 'sha256': sha(ROCK)}, 'rowsLoaded': loaded, 'rowsWithoutASource': skipped, 'look': 'flat colours from the DiffuseColor of each FBX material',
           'notLoaded': 'ship, HUD, the 61 MAIN571 environment rocks, the photo rock material, the lights of the game; rows 006 / 007 are shown uncut; ore bins from the MAIN611 package; the crew module is the shared LOD2', 'files': files}, open(os.path.join(OUT, TAG + '-render-report.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('N1_RENDER_DONE', 'loaded', len(loaded), 'skipped', skipped)
