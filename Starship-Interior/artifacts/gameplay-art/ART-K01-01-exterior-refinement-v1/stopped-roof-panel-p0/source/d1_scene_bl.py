# MAIN663 whole-ship CPU pair (Claude), the frozen K-01 comparison scene of candidate-stern-surface-p4/source/h1_scene.py (all manifest parts at their
# manifest origins, per-corner normals, UV0 / UV1, per-polygon slots, M_Industrial rebuild for source slots, the same two sun lamps / surround / AgX).
# Only part_02484 is swapped: before = the stern p4 FBX (a0426309, what the scope starts from), after = the MAIN663 candidate; its private slots use the
# installed private textures (K01Port, K01StarboardHullFore, K01Stern); mat_0237 / 0239 / 0241 stay the source material (the roof keeps its paint).
# Camera = Roof663/scope.json 720 camera (ship frame UE cm: eye 4213.564 / -523.784 / 779.359, P -9.090279, Y 172.913969, fov 52), 1280 x 720.
# Usage: run_bl.ps1 -Script d1_scene_bl.py -ScriptArgs "<candidate fbx>|<out dir>|<samples>"
import bpy, sys, os, json, math, time
import numpy as np
from mathutils import Vector
A = sys.argv[sys.argv.index('--') + 1:]; CANDF, OUT, SAMPLES = A[0], A[1], int(A[2]); os.makedirs(OUT, exist_ok=True)
G = r'C:\Users\A\Documents\ChatGPT\游戏'; K01 = os.path.join(G, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-K01-01-exterior-refinement-v1'); SRC = os.path.join(K01, 'candidate-stern-surface-p4', 'source')
sys.path.insert(0, SRC); sys.dont_write_bytecode = True; import k1_fbx, k1_mat
SD = os.path.join(G, 'Starship-Unreal-Lab', 'SourceData'); MAN = json.load(open(os.path.join(SD, 'import-manifest.json'), encoding='utf-8')); MATS = {m['id']: m for m in MAN['materials']}
VIEW = json.load(open(os.path.join(SRC, 'k6_views.json'), encoding='utf-8')); SCOPE = json.load(open(os.path.join(G, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Roof663', 'scope.json'), encoding='utf-8'))
P4F = SCOPE['source']['path']
SC = bpy.context.scene; bpy.context.preferences.addons['cycles'].preferences.compute_device_type = 'NONE'
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.use_denoising = True; SC.cycles.denoiser = 'OPENIMAGEDENOISE'; SC.cycles.denoising_use_gpu = False; SC.cycles.max_bounces = 6; SC.cycles.transparent_max_bounces = 8
cv = VIEW['colour']; SC.view_settings.view_transform = cv['viewTransform']; SC.view_settings.look = cv['look']; SC.view_settings.exposure = cv['exposure']; SC.view_settings.gamma = cv['gamma']
SC.render.resolution_x, SC.render.resolution_y, SC.render.resolution_percentage = 1280, 720, 100; SC.cycles.samples = SAMPLES; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4
SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_depth = '8'; SC.render.image_settings.color_mode = 'RGB'
for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
DET = bpy.data.images.load(os.path.join(SD, 'Textures', 'tex_011.png')); DET.colorspace_settings.name = 'Non-Color'
MC = {}
def mat_for(mid):
    if mid not in MC: MC[mid] = k1_mat.from_manifest(mid, MATS[mid], DET)
    return MC[mid]
def B(ue): return Vector((ue[0] / 100.0, -ue[1] / 100.0, ue[2] / 100.0))
def build(name, mm, origin, mats):
    me = bpy.data.meshes.new(name); V = mm['V']; me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel())
    me.loops.add(len(mm['corners'])); me.loops.foreach_set('vertex_index', mm['corners'].astype(np.int32)); me.polygons.add(len(mm['starts'])); me.polygons.foreach_set('loop_start', mm['starts'].astype(np.int32)); me.update(calc_edges=True)
    for nm, key in (('UV0', 'UVMap'), ('UV1', 'SourceProjection')):
        if key in mm['UV']: L = me.uv_layers.new(name=nm); L.data.foreach_set('uv', mm['UV'][key].astype(np.float32).ravel())
    for m in mats: me.materials.append(m)
    me.polygons.foreach_set('material_index', mm['mat'].astype(np.int32))
    if mm['N'] is not None and len(mm['N']) == len(me.loops): me.normals_split_custom_set(mm['N'].astype(np.float32).reshape(-1, 3).tolist())
    me.validate(verbose=False); o = bpy.data.objects.new(name, me); SC.collection.objects.link(o); o.location = B(origin); return o
PARTS = {p['id']: p for p in MAN['parts']}; byfbx = {}
for p in MAN['parts']:
    if p.get('fbx') and p.get('slots') and p['id'] != 'part_02484': byfbx.setdefault(p['fbx'], []).append(p)
n = 0
for fb, plist in sorted(byfbx.items()):
    models = k1_fbx.batch_models(os.path.join(SD, 'FBX', fb), wanted={p['id'] for p in plist})
    for p in plist:
        mm = models.get(p['id'])
        if mm is not None: build(p['id'], mm, p['origin'], [mat_for(s) for s in p['slots']]); n += 1
def tex(key, bc, orm):
    imgs = {'bc': bpy.data.images.load(bc), 'orm': bpy.data.images.load(orm)}; return k1_mat.candidate('CAND_' + key, imgs)
PRIV = {'mat_k01port': tex('K01Port', os.path.join(K01, 'candidate-port-section-p0', 'textures', 'T_K01Port_BC.png'), os.path.join(K01, 'candidate-port-section-p0', 'textures', 'T_K01Port_ORM.png')),
        'mat_k01starboardhull': tex('K01StarboardHullFore', os.path.join(K01, 'candidate-starboard-hull-p0', 'textures', 'T_K01StarboardHullFore_BC.png'), os.path.join(K01, 'candidate-starboard-hull-p0', 'textures', 'T_K01StarboardHullFore_ORM.png')),
        'mat_k01stern': tex('K01Stern', os.path.join(K01, 'candidate-stern-surface-p4', 'textures', 'T_K01Stern_BC.png'), os.path.join(K01, 'candidate-stern-surface-p4', 'textures', 'T_K01Stern_ORM.png'))}
def hull(path, name):
    mm = k1_fbx.batch_models(path, wanted={'part_02484'})['part_02484']; return build(name, mm, PARTS['part_02484']['origin'], [PRIV[s] if s in PRIV else mat_for(s) for s in mm['slots']])
H0 = hull(P4F, 'part_02484_before'); H1 = hull(CANDF, 'part_02484_after')
L = VIEW['lights']; w0 = SC.world or bpy.data.worlds.new('World'); SC.world = w0; w0.use_nodes = True
bg = next(nd for nd in w0.node_tree.nodes if nd.type == 'BACKGROUND'); bg.inputs[0].default_value = tuple(L['world']) + (1,); bg.inputs[1].default_value = 1.0
for key in ('sun', 'fill'):
    s = L[key]; ld = bpy.data.lights.new(key, 'SUN'); ld.energy = s['strength']; ld.angle = math.radians(s['angleDeg']); ld.color = s['color']
    o = bpy.data.objects.new(key, ld); SC.collection.objects.link(o); d = B([v * 100 for v in s['from']]).normalized(); o.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
c = SCOPE['views']['720']['camera']; eye = [float(x.split('=')[1]) for x in c['eye'].split()]; Pd, Yd = [float(x.split('=')[1]) for x in c['rot'].split()[:2]]
fw = [math.cos(math.radians(Pd)) * math.cos(math.radians(Yd)), math.cos(math.radians(Pd)) * math.sin(math.radians(Yd)), math.sin(math.radians(Pd))]; tgt = [eye[i] + fw[i] * 1000 for i in range(3)]
cd = bpy.data.cameras.new('approach'); cd.sensor_fit = 'HORIZONTAL'; cd.angle = math.radians(c['fov']); cd.clip_start = 0.05; cd.clip_end = 400
cam = bpy.data.objects.new('approach', cd); SC.collection.objects.link(cam); cam.location = B(eye); cam.rotation_euler = (B(tgt) - cam.location).to_track_quat('-Z', 'Y').to_euler(); SC.camera = cam
log = {'parts': n + 1, 'camera': {'eye': eye, 'P': Pd, 'Y': Yd, 'fov': c['fov']}, 'samples': SAMPLES, 'lights': L, 'colour': cv, 'frames': {}}
for st, show, hide in (('before', H0, H1), ('after', H1, H0)):
    show.hide_render = False; hide.hide_render = True; t = time.time(); SC.render.filepath = os.path.join(OUT, 'roof_approach_%s_720.png' % st); bpy.ops.render.render(write_still=True)
    log['frames'][st] = {'file': os.path.basename(SC.render.filepath), 'seconds': round(time.time() - t, 1)}; print('FRAME', st, flush=True)
json.dump(log, open(os.path.join(OUT, 'render-record.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print('SCENE_OK')
