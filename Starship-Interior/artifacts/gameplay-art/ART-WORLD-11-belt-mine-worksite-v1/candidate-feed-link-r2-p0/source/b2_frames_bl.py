# MAIN659 same-camera CPU frames (Claude), the MAIN631 / MAIN624 frame recipe: engineering Transfer622/clear/MineMouth.blend opened read only (never saved),
# mother rock = installed Rim619 (candidate-rim-p0), north wall = installed MAIN622 wall; DESIGN LIGHT identical before / after (engineering sun kept, even
# ambient 0.12, design sun 1.2 with the mother rock not casting). After = before + the R2 feed-link greybox (slot 0 light 0.70, slot 1 dark 0.16 as the
# crusher frames). Also a mask pass (everything else holdout, the greybox white) for the composite onto the original photo.
# Usage: run_bl.ps1 -Blend <MineMouth.blend> -Script b2_frames_bl.py -ScriptArgs "<build dir>|<rock fbx>|<wall fbx>|<comparison.json>|<out dir>"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
A = sys.argv[sys.argv.index('--') + 1:]; BD, MOTHER, WALL, CAMJ, OUT = A[:5]; os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as K
ar = lambda nd: K.value(nd.props[0]); B = lambda v: (float(v[0]), -float(v[1]), float(v[2]))
def load(path):
    d = K.read(path); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; VR = ar(g.one('Vertices')).reshape(-1, 3); P = ar(g.one('PolygonVertexIndex')).copy(); P[2::3] = -P[2::3] - 1
    ln = g.one('LayerElementNormal'); lu = g.one('LayerElementUV')
    return VR[:, [1, 0, 2]] / 100.0, P.reshape(-1, 3), ar(ln.one('Normals')).reshape(-1, 3)[:, [1, 0, 2]][ar(ln.one('NormalsIndex')).reshape(-1, 3)], ar(lu.one('UV')).reshape(-1, 2)[ar(lu.one('UVIndex')).reshape(-1, 3)], np.asarray(ar(g.one('LayerElementMaterial').one('Materials')))
def mk_mat(name, kind):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']; bs.inputs['Roughness'].default_value = 0.95; uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UV0'
    def noise(scale, det=5.0):
        mul = nt.nodes.new('ShaderNodeVectorMath'); mul.operation = 'SCALE'; mul.inputs[3].default_value = scale; nt.links.new(uv.outputs[0], mul.inputs[0])
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.0; nz.inputs['Detail'].default_value = det; nt.links.new(mul.outputs[0], nz.inputs['Vector']); return nz.outputs['Fac']
    fine, mid = (noise(420.0), noise(168.0)) if kind == 'natural' else (noise(5.3333), noise(2.1333))
    mix = nt.nodes.new('ShaderNodeMath'); mix.operation = 'ADD'; nt.links.new(fine, mix.inputs[0]); nt.links.new(mid, mix.inputs[1]); half = nt.nodes.new('ShaderNodeMath'); half.operation = 'MULTIPLY'; half.inputs[1].default_value = 0.5; nt.links.new(mix.outputs[0], half.inputs[0]); src = half.outputs[0]
    if kind == 'natural':
        bed = noise(1260.0 / 190.0, 2.0); t = nt.nodes.new('ShaderNodeMath'); t.operation = 'MULTIPLY_ADD'; t.inputs[1].default_value = 0.35; t.inputs[2].default_value = 0.82; nt.links.new(bed, t.inputs[0])
        mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; nt.links.new(src, mm.inputs[0]); nt.links.new(t.outputs[0], mm.inputs[1]); src = mm.outputs[0]
    ramp = nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(src, ramp.inputs[0]); e = ramp.color_ramp.elements; e[0].position, e[1].position = 0.25, 0.75
    e[0].color, e[1].color = ((0.30, 0.285, 0.26, 1), (0.66, 0.635, 0.59, 1)) if kind == 'natural' else ((0.25, 0.27, 0.29, 1), (0.47, 0.49, 0.51, 1)); nt.links.new(ramp.outputs[0], bs.inputs['Base Color']); return m
MAT = {0: mk_mat('slot0_natural_proxy', 'natural'), 1: mk_mat('slot1_cut_proxy', 'cut')}
def flat(name, c):
    m = bpy.data.materials.new(name); m.use_nodes = True; bs = m.node_tree.nodes['Principled BSDF']; bs.inputs['Roughness'].default_value = 0.8; bs.inputs['Base Color'].default_value = (c, c, c, 1); return m
def build(name, path):
    S, T, CN, UV, SL = load(path); me = bpy.data.meshes.new(name); me.from_pydata([B(v) for v in S], [], [tuple(map(int, t)) for t in T]); me.update(); me.normals_split_custom_set([B(n) for t in range(len(T)) for n in CN[t]]); lay = me.uv_layers.new(name='UV0')
    for p in me.polygons:
        for k, li in enumerate(p.loop_indices): lay.data[li].uv = tuple(UV[p.index, k])
    me.materials.append(MAT[0]); me.materials.append(MAT[1])
    for p in me.polygons: p.material_index = int(SL[p.index])
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); return ob
SC = bpy.context.scene
for nm in ('foundation574/rock00', 'North wall - quarry to mouth'): o = bpy.data.objects[nm]; o.hide_render = True; o.hide_viewport = True
rock = build('MotherRock_installed', MOTHER); build('NorthWall_MAIN622', WALL)
TT = np.load(os.path.join(BD, 'tris_m.npy')); TS = np.load(os.path.join(BD, 'tri_slot.npy'))
me = bpy.data.meshes.new('FeedLink_R2'); me.from_pydata([B(p) for t in TT for p in t], [], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(TT))]); me.update()
me.materials.append(flat('feed_shell_light', 0.70)); me.materials.append(flat('feed_frame_dark', 0.16)); me.polygons.foreach_set('material_index', TS.astype(np.int32))
FLO = bpy.data.objects.new('FeedLink_R2', me); SC.collection.objects.link(FLO)
cams = json.load(open(CAMJ, encoding='utf-8-sig'))['cameras']
def camera(key):
    c = cams[key]; fw, rt, up = [Vector(B(x)).normalized() for x in c['basis']]; cam = bpy.data.objects.new(key + '_cam', bpy.data.cameras.new(key)); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.angle = math.radians(c['fov']); cam.data.clip_start = 0.5; cam.data.clip_end = 30000
    Mx = Matrix((rt, up, -fw)).transposed().to_4x4(); Mx.translation = Vector(B(c['eye'])); cam.matrix_world = Mx; SC.collection.objects.link(cam); return cam
wd = SC.world; wd.use_nodes = True; bg = wd.node_tree.nodes.get('Background')
if bg is not None: bg.inputs[0].default_value = (0.62, 0.64, 0.68, 1); bg.inputs[1].default_value = 0.0
SC.view_settings.view_transform = 'Standard'; SC.view_settings.exposure = 0.0; AMB = 0.12
for m in bpy.data.materials:
    if not m.use_nodes: continue
    bs = m.node_tree.nodes.get('Principled BSDF')
    if bs is None: continue
    src = bs.inputs['Base Color']
    if src.is_linked: m.node_tree.links.new(src.links[0].from_socket, bs.inputs['Emission Color'])
    else: bs.inputs['Emission Color'].default_value = src.default_value
    bs.inputs['Emission Strength'].default_value = AMB
KEY = (0.45, -0.65, 0.60); kd = bpy.data.lights.new('design_sun', 'SUN'); kd.energy = 1.2; kd.angle = math.radians(2.0); ko = bpy.data.objects.new('design_sun', kd); SC.collection.objects.link(ko); ko.rotation_mode = 'QUATERNION'; ko.rotation_quaternion = Vector(B(KEY)).normalized().to_track_quat('Z', 'Y')
rock.visible_shadow = False
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.samples = 48; SC.cycles.use_denoising = True; SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.render.resolution_percentage = 100; SC.render.image_settings.file_format = 'PNG'
rec = {'designLight': 'engineering sun kept; world background strength 0; even ambient term on every material (emission = base colour x 0.12); design sun towards site (0.45, -0.65, 0.6), strength 1.2, mother rock not casting; Standard view, exposure 0; identical before / after',
       'blend': 'Starship-Unreal-Lab/Automation/Evidence/Transfer622/clear/MineMouth.blend opened read only, not saved', 'samples': 48, 'threads': 4, 'frames': {}}
for key in ('berth-wide', 'approach-near'):
    SC.camera = camera(key)
    for var in ('before', 'after'):
        FLO.hide_render = var == 'before'; SC.render.filepath = os.path.join(OUT, 'feed_%s_%s_720.png' % (key, var)); bpy.ops.render.render(write_still=True); rec['frames'][os.path.basename(SC.render.filepath)] = {'camera': key, 'state': var}; print('FRAME', key, var, flush=True)
# mask pass: everything else is a holdout, the greybox emits white
wm = bpy.data.materials.new('mask_white'); wm.use_nodes = True; nt = wm.node_tree; [nt.nodes.remove(n) for n in list(nt.nodes)]; em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.0; oo = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], oo.inputs[0])
FLO.hide_render = False; FLO.data.materials.clear(); FLO.data.materials.append(wm)
for o in SC.objects:
    if o.type == 'MESH' and o is not FLO: o.is_holdout = True
SC.render.film_transparent = True; SC.cycles.samples = 4; SC.cycles.use_denoising = False; SC.render.image_settings.color_mode = 'RGBA'
for key in ('berth-wide', 'approach-near'):
    SC.camera = bpy.data.objects[key + '_cam']; SC.render.filepath = os.path.join(OUT, 'mask_%s.png' % key); bpy.ops.render.render(write_still=True); print('MASK', key, flush=True)
json.dump(rec, open(os.path.join(OUT, 'render-record.json'), 'w', encoding='utf-8', newline='\n'), indent=1); print('FRAMES done')
