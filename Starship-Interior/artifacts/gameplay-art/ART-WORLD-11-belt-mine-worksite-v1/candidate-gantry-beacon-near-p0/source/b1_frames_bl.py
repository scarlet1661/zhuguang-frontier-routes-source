# MAIN666 same-camera CPU pair at the 180 m Snow Owl cockpit view (Rim621/comparison.json 'mouth': eye (171.42961, -0.11638, 3.185) m, fov 76; the camera
# of RockStation614/snowowl/720/mouth.png). Scene: engineering Transfer622/clear/MineMouth.blend read only + installed rock (Rim619) and north wall (MAIN622).
# Lighting chosen to match the dark original around the lamps (background luminance 3-5 / 255): world 0, the blend's raking light switched off, a faint even
# ambient (emission 0.02 x base colour) and the beacon slot as an emitter tuned to the original orange (sRGB ~ 255 / 110 / 70); identical before / after.
# reuse04 / reuse05 are hidden in the blend and rebuilt from FBX at their rows (site = row + (raw.y, raw.x, raw.z) / 100): before = installed LOD2,
# after = the candidate. Frame slot = dark grey 0.13. Also a mask pass of the head (everything else holdout) for the photo composite.
# Usage: run_bl.ps1 -Blend <MineMouth.blend> -Script b1_frames_bl.py -ScriptArgs "<src fbx>|<cand fbx>|<rock fbx>|<wall fbx>|<comparison.json>|<out dir>"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]; SRCF, CANDF, ROCK, WALL, CAMJ, OUT = A[:6]; os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as K
ar = lambda nd: K.value(nd.props[0]); B = lambda v: (float(v[0]), -float(v[1]), float(v[2])); SC = bpy.context.scene
def raw(path):
    d = K.read(path); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; VR = ar(g.one('Vertices')).reshape(-1, 3); P = ar(g.one('PolygonVertexIndex')).copy(); P[2::3] = -P[2::3] - 1
    M = ar(g.one('LayerElementMaterial').one('Materials')); ln = g.one('LayerElementNormal'); N = ar(ln.one('Normals')).reshape(-1, 3)[ar(ln.one('NormalsIndex'))]; return VR, P.reshape(-1, 3), M, N
def mk(name, c, rough=0.6, emit=None, strength=1.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = rough
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = strength
    return m
FRAME = mk('frame_dark', (0.13, 0.13, 0.14)); BEACON = mk('beacon_emit', (1.0, 0.155, 0.06), 0.4, (1.0, 0.155, 0.06), 1.0)
def place(path, row, name):
    VR, T, M, N = raw(path); S = np.stack([VR[:, 1], VR[:, 0], VR[:, 2]], 1) / 100.0 + np.array(row); me = bpy.data.meshes.new(name); me.from_pydata([B(v) for v in S], [], [tuple(map(int, t)) for t in T]); me.update()
    me.normals_split_custom_set([B(N[3 * f + j][[1, 0, 2]]) for f in range(len(T)) for j in range(3)]); me.materials.append(FRAME); me.materials.append(BEACON); me.polygons.foreach_set('material_index', M.astype(np.int32))
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); return ob
def build(name, path):
    d = K.read(path); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; VR = ar(g.one('Vertices')).reshape(-1, 3); P = ar(g.one('PolygonVertexIndex')).copy(); P[2::3] = -P[2::3] - 1
    S = VR[:, [1, 0, 2]] / 100.0; me = bpy.data.meshes.new(name); me.from_pydata([B(v) for v in S], [], [tuple(map(int, t)) for t in P.reshape(-1, 3)]); me.update(); me.materials.append(mk(name + '_m', (0.30, 0.29, 0.27), 0.95))
    ob = bpy.data.objects.new(name, me); SC.collection.objects.link(ob); return ob
for nm in ('foundation574/rock00', 'North wall - quarry to mouth', 'reuse04', 'reuse05'): o = bpy.data.objects[nm]; o.hide_render = True; o.hide_viewport = True
rock = build('rock', ROCK); build('wall', WALL)
ROWS = {'reuse04': (-43.0, 75.0, 43.0), 'reuse05': (43.0, 75.0, 43.0)}
BEF = [place(SRCF, r, 'B_' + k) for k, r in ROWS.items()]; AFT = [place(CANDF, r, 'A_' + k) for k, r in ROWS.items()]
wd = SC.world; wd.use_nodes = True; bg = wd.node_tree.nodes.get('Background')
if bg is not None: bg.inputs[1].default_value = 0.0
AMB = 0.02
for m in bpy.data.materials:
    if not m.use_nodes or m in (FRAME, BEACON): continue
    bs = m.node_tree.nodes.get('Principled BSDF')
    if bs is None: continue
    src = bs.inputs['Base Color']
    if src.is_linked: m.node_tree.links.new(src.links[0].from_socket, bs.inputs['Emission Color'])
    else: bs.inputs['Emission Color'].default_value = src.default_value
    bs.inputs['Emission Strength'].default_value = AMB
FRAME.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (0.13, 0.13, 0.14, 1); FRAME.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = AMB
rock.visible_shadow = False
for o in SC.objects:
    if o.type == 'LIGHT': o.hide_render = True                                     # the original frame is near black around the lamps: no raking light
cam_ = json.load(open(CAMJ, encoding='utf-8-sig'))['cameras']['mouth']; fw, rt, up = [Vector(B(x)).normalized() for x in cam_['basis']]
cam = bpy.data.objects.new('mouth', bpy.data.cameras.new('mouth')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.angle = math.radians(cam_['fov']); cam.data.clip_start = 0.1; cam.data.clip_end = 30000
Mx = Matrix((rt, up, -fw)).transposed().to_4x4(); Mx.translation = Vector(B(cam_['eye'])); cam.matrix_world = Mx; SC.collection.objects.link(cam); SC.camera = cam
SC.view_settings.view_transform = 'Standard'; SC.view_settings.exposure = 0.0
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.samples = 64; SC.cycles.use_denoising = True; SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.render.image_settings.file_format = 'PNG'
for st, show, hide in (('before', BEF, AFT), ('after', AFT, BEF)):
    for o in show: o.hide_render = False
    for o in hide: o.hide_render = True
    SC.render.filepath = os.path.join(OUT, 'beacon_mouth_%s_720.png' % st); bpy.ops.render.render(write_still=True); print('FRAME', st, flush=True)
# mask pass: the candidate heads visible (white), everything else holdout
wm = bpy.data.materials.new('mask_white'); wm.use_nodes = True; nt = wm.node_tree; [nt.nodes.remove(n_) for n_ in list(nt.nodes)]; em = nt.nodes.new('ShaderNodeEmission'); oo = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], oo.inputs[0])
for o in SC.objects:
    if o.type == 'MESH' and o not in AFT: o.is_holdout = True
for o in AFT: o.data.materials.clear(); o.data.materials.append(wm)
SC.render.film_transparent = True; SC.cycles.samples = 4; SC.cycles.use_denoising = False; SC.render.image_settings.color_mode = 'RGBA'; SC.render.filepath = os.path.join(OUT, 'mask_mouth.png'); bpy.ops.render.render(write_still=True)
json.dump({'camera': cam_, 'light': 'world 0; blend raking light OFF (the original is near black around the lamps); ambient emission 0.02 x base colour on every material; beacon slot emission (1.0, 0.155, 0.06) x 1.0 (sRGB ~255/110/70 as the original); frame slot 0.13 grey; identical before / after',
           'blend': 'Starship-Unreal-Lab/Automation/Evidence/Transfer622/clear/MineMouth.blend opened read only, not saved', 'samples': 64, 'threads': 4}, open(os.path.join(OUT, 'render-record.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print('FRAMES_OK')
