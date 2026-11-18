# MAIN624 berth same-camera CPU pair (Claude), adapted from the MAIN622 frame script (candidate-north-mouth-surface-p0/source/c3_frames_bl.py).
# Before = the MAIN622 wall (34854e92 package), after = the carved wall; both with their slots and UV0; the mother rock = the installed MAIN619 rim
# candidate. DESIGN LIGHT, the same for both: the engineering scene's sun plus an even world fill (ambient), because the clay-study light alone leaves
# the berth end at about 15 / 255 and nothing reads. (Original header follows.)
# MAIN622 same-camera CPU frames (Claude). Opens the engineering's Transfer622/clear/MineMouth.blend read-only (never saved), keeps its facilities,
# neutral clay, world and raking sun, and swaps two objects:
#   mother rock  -> the installed SM_W14_MotherRock FBX (5184fc03) with its own two slots and UV0
#   north wall   -> before: the same 1044 triangles in one flat grey (what the client shows now, M_BlockoutGrey)
#                   after : the candidate FBX with its two slots and UV0
# Slot proxies (NOT the game materials, which live in uassets): natural = UV0-driven noise at the photo scales of MI_CavernNaturalPhoto (3 m and
# 7.5 m, i.e. 420 / 168 per UV unit of 1260 m) times a 190 m rock-bed tone; cut = UV0-driven noise at 3 m / 7.5 m of the 16 m cut UV
# (5.333 / 2.133 per unit), cooler grey. Mother rock and wall use the same proxies, so a seam in UV shows as a seam in the pattern.
# Usage: run_bl.ps1 -Blend <MineMouth.blend> -Script c3_frames_bl.py -ScriptArgs "<candidate fbx>|<mother rock fbx>|<comparison.json>|<out dir>|<cams comma>|<variants comma>"
import bpy, sys, os, json, math
import numpy as np
from mathutils import Vector, Matrix
# A[8] = workface-study geometry.json (backup)
A = sys.argv[sys.argv.index('--') + 1:]; CAND, MOTHER, CAMJ, OUT = A[:4]; CAMS = A[4].split(','); VARS = A[5].split(','); BEFORE = A[6]; FILL = float(A[7]); os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-14-belt-environment-v1\source-material-rebuild-p0'); import k6_fbxio as K
ar = lambda nd: K.value(nd.props[0]); B = lambda v: (float(v[0]), -float(v[1]), float(v[2]))          # site (left-handed, UE) -> Blender, as in the engineering blend
def load(path):
    d = K.read(path); g = [n for n in [n for n in d['top'] if n.name == 'Objects'][0].kids if n.name == 'Geometry'][0]; VR = ar(g.one('Vertices')).reshape(-1, 3); P = ar(g.one('PolygonVertexIndex')).copy(); P[2::3] = -P[2::3] - 1
    ln = g.one('LayerElementNormal'); lu = g.one('LayerElementUV')
    return VR[:, [1, 0, 2]] / 100.0, P.reshape(-1, 3), ar(ln.one('Normals')).reshape(-1, 3)[:, [1, 0, 2]][ar(ln.one('NormalsIndex')).reshape(-1, 3)], ar(lu.one('UV')).reshape(-1, 2)[ar(lu.one('UVIndex')).reshape(-1, 3)], np.asarray(ar(g.one('LayerElementMaterial').one('Materials')))
def mk_mat(name, kind):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']; bs.inputs['Roughness'].default_value = 0.95
    if kind == 'flat': bs.inputs['Base Color'].default_value = (0.42, 0.42, 0.42, 1); return m
    uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UV0'
    def noise(scale, det=5.0):
        mul = nt.nodes.new('ShaderNodeVectorMath'); mul.operation = 'SCALE'; mul.inputs[3].default_value = scale; nt.links.new(uv.outputs[0], mul.inputs[0])
        nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.0; nz.inputs['Detail'].default_value = det; nt.links.new(mul.outputs[0], nz.inputs['Vector']); return nz.outputs['Fac']
    fine, mid = (noise(420.0), noise(168.0)) if kind == 'natural' else (noise(5.3333), noise(2.1333))
    mix = nt.nodes.new('ShaderNodeMath'); mix.operation = 'ADD'; nt.links.new(fine, mix.inputs[0]); nt.links.new(mid, mix.inputs[1])
    half = nt.nodes.new('ShaderNodeMath'); half.operation = 'MULTIPLY'; half.inputs[1].default_value = 0.5; nt.links.new(mix.outputs[0], half.inputs[0]); src = half.outputs[0]
    if kind == 'natural':
        bed = noise(1260.0 / 190.0, 2.0); t = nt.nodes.new('ShaderNodeMath'); t.operation = 'MULTIPLY_ADD'; t.inputs[1].default_value = 0.35; t.inputs[2].default_value = 0.82; nt.links.new(bed, t.inputs[0])
        mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; nt.links.new(src, mm.inputs[0]); nt.links.new(t.outputs[0], mm.inputs[1]); src = mm.outputs[0]
    ramp = nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(src, ramp.inputs[0]); e = ramp.color_ramp.elements
    if kind == 'natural': e[0].position, e[1].position = 0.25, 0.75; e[0].color, e[1].color = (0.30, 0.285, 0.26, 1), (0.66, 0.635, 0.59, 1)
    else: e[0].position, e[1].position = 0.25, 0.75; e[0].color, e[1].color = (0.25, 0.27, 0.29, 1), (0.47, 0.49, 0.51, 1)
    nt.links.new(ramp.outputs[0], bs.inputs['Base Color']); return m
MAT = {'flat': mk_mat('wall_flat_grey', 'flat'), 0: mk_mat('slot0_natural_proxy', 'natural'), 1: mk_mat('slot1_cut_proxy', 'cut')}
def build(name, path, single=None):
    S, T, CN, UV, SL = load(path); me = bpy.data.meshes.new(name); me.from_pydata([B(v) for v in S], [], [tuple(map(int, t)) for t in T]); me.update()
    me.normals_split_custom_set([B(n) for t in range(len(T)) for n in CN[t]]); lay = me.uv_layers.new(name='UV0')
    for p in me.polygons:
        for k, li in enumerate(p.loop_indices): lay.data[li].uv = tuple(UV[p.index, k])
    if single: me.materials.append(MAT[single])
    else:
        me.materials.append(MAT[0]); me.materials.append(MAT[1])
        for p in me.polygons: p.material_index = int(SL[p.index])
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob); return ob
SC = bpy.context.scene
for nm in ('foundation574/rock00', 'North wall - quarry to mouth'): o = bpy.data.objects[nm]; o.hide_render = True; o.hide_viewport = True
rock = build('MotherRock_installed', MOTHER)
cams = json.load(open(CAMJ, encoding='utf-8-sig'))['cameras']
def camera(key):
    if key in bpy.data.objects: return bpy.data.objects[key]
    c = cams[key]; fw, rt, up = [Vector(B(x)).normalized() for x in c['basis']]; cam = bpy.data.objects.new(key, bpy.data.cameras.new(key)); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.angle = math.radians(c['fov']); cam.data.clip_start = 0.5; cam.data.clip_end = 30000
    assert (fw.cross(up) - rt).length < 1e-6; Mx = Matrix((rt, up, -fw)).transposed().to_4x4(); Mx.translation = Vector(B(c['eye'])); cam.matrix_world = Mx; SC.collection.objects.link(cam); return cam
wd = SC.world; wd.use_nodes = True; bg = wd.node_tree.nodes.get('Background'); rec_fill = None
if bg is not None: bg.inputs[0].default_value = (0.62, 0.64, 0.68, 1); bg.inputs[1].default_value = FILL; rec_fill = FILL
SC.view_settings.view_transform = 'Standard'; SC.view_settings.exposure = 0.0
AMB = 0.12                                                                  # even ambient term: emission = base colour x AMB on every material (the cavern blocks the world light)
for m in bpy.data.materials:
    if not m.use_nodes: continue
    bs = m.node_tree.nodes.get('Principled BSDF')
    if bs is None: continue
    src = bs.inputs['Base Color']
    if src.is_linked: m.node_tree.links.new(src.links[0].from_socket, bs.inputs['Emission Color'])
    else: bs.inputs['Emission Color'].default_value = src.default_value
    bs.inputs['Emission Strength'].default_value = AMB
KEY = (0.45, -0.65, 0.60)                                                   # design sun towards site (south-east, up); the mother rock does not block it
kd = bpy.data.lights.new('design_sun', 'SUN'); kd.energy = 1.2; kd.angle = math.radians(2.0); ko = bpy.data.objects.new('design_sun', kd); SC.collection.objects.link(ko); ko.rotation_mode = 'QUATERNION'; ko.rotation_quaternion = Vector(B(KEY)).normalized().to_track_quat('Z', 'Y')
rock.visible_shadow = False
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.render.threads_mode = 'FIXED'; SC.render.threads = 4; SC.cycles.samples = 48; SC.cycles.use_denoising = True; SC.render.resolution_x, SC.render.resolution_y = 1280, 720; SC.render.resolution_percentage = 100; SC.render.image_settings.file_format = 'PNG'
# ---------------------------------------------------------------- backup: the berth view turned 15 deg left / right about the vertical through the eye
import math as _m
wallo = build('NorthWall_after', CAND); dg = bpy.context.evaluated_depsgraph_get()
c0 = cams['berth-wide']; eye = np.array(c0['eye']); fw0, rt0, up0 = [np.array(x, float) for x in c0['basis']]
GJ = json.load(open(A[8], encoding='utf-8-sig')); d2 = GJ['surfaceDistance']['002']; P0 = np.array(d2['wallSiteMetres']); P1 = np.array(d2['equipmentSiteMetres']); L = float(np.linalg.norm(P1 - P0))
def rotz(v, deg): c, s_ = _m.cos(_m.radians(deg)), _m.sin(_m.radians(deg)); return np.array([c * v[0] - s_ * v[1], s_ * v[0] + c * v[1], v[2]])
names = {}; res = {}
for deg in (0.0, 15.0, -15.0):
    fw, rt, up = rotz(fw0, deg), rotz(rt0, deg), rotz(up0, deg); f = 640 / _m.tan(_m.radians(26)); rows = []
    for k in range(0, 61):
        p = P0 + (P1 - P0) * k / 60.0 + np.array([0, 0, 1.0]); d = p - eye; z = d @ fw; u = 640 + f * (d @ rt) / z; v = 360 - f * (d @ up) / z
        inframe = bool(z > 0 and 0 <= u < 1280 and 0 <= v < 720); dist = float(np.linalg.norm(d)); dirB = Vector(B(d / dist))
        hit, loc, nrm, idx, ob, mx = SC.ray_cast(dg, Vector(B(eye)), dirB, distance=dist - 0.3)
        rows.append({'alongM': round(L * k / 60.0, 1), 'pixel': [round(float(u), 1), round(float(v), 1)], 'inFrame': inframe, 'visible': bool(inframe and not hit), 'blockedBy': (ob.name if hit else None)})
    firstVis = next((r for r in rows if r['visible']), None)
    blockers = sorted({r['blockedBy'] for r in rows if r['inFrame'] and r['blockedBy']})
    res['%+.0f' % deg] = {'firstVisibleFromTheBenchEnd': firstVis, 'visibleSamples': sum(r['visible'] for r in rows), 'inFrameSamples': sum(r['inFrame'] for r in rows), 'blockers': blockers, 'samples': rows}
    cam = bpy.data.objects.new('turn%+d' % deg, bpy.data.cameras.new('turn')); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.angle = _m.radians(52); cam.data.clip_start = 0.5; cam.data.clip_end = 30000
    fb, ub = Vector(B(fw)).normalized(), Vector(B(up)).normalized(); Mx = Matrix((fb.cross(ub).normalized(), ub, -fb)).transposed().to_4x4(); Mx.translation = Vector(B(eye)); cam.matrix_world = Mx; SC.collection.objects.link(cam); SC.camera = cam
    SC.render.filepath = os.path.join(OUT, 'turn_%+03d_720.png' % deg); bpy.ops.render.render(write_still=True); print('TURN', deg, 'first visible', firstVis and firstVis['alongM'], 'blockers', blockers, flush=True)
json.dump({'segment': {'from': P0.tolist(), 'to': P1.tolist(), 'lengthM': round(L, 1), 'raisedM': 1.0, 'source': 'Mouth624/workface-study/geometry.json surfaceDistance 002 (bench wall point -> nearest crusher surface)'}, 'yaw': res}, open(os.path.join(OUT, 'turn15.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('M1_TURN done'); raise SystemExit(0)
rec = {'designLight': 'engineering sun kept; world background grey (0.62, 0.64, 0.68) at strength %s; even ambient term on every material (emission = base colour x %s); a design sun towards site %s, strength 1.2, with the mother rock not casting shadows so it reaches the cavern (the wall and the equipment do cast); Standard view, exposure 0; the same for before and after' % (rec_fill, AMB, KEY), 'blend': 'opened read-only, not saved', 'view': SC.view_settings.view_transform, 'exposure': SC.view_settings.exposure, 'samples': 48, 'threads': 4, 'frames': {}}
for var in VARS:
    wall = build('NorthWall_' + var, BEFORE if var == 'before' else CAND)
    for key in CAMS:
        SC.camera = camera(key); SC.render.filepath = os.path.join(OUT, 'workface_%s_%s_720.png' % (key, var)); bpy.ops.render.render(write_still=True); rec['frames'][os.path.basename(SC.render.filepath)] = {'camera': key, 'wall': var}
        print('FRAME', key, var, flush=True)
    bpy.data.objects.remove(wall, do_unlink=True)
json.dump(rec, open(os.path.join(OUT, 'render-record-%s.json' % '-'.join(CAMS)), 'w', encoding='utf-8', newline='\n'), indent=1); print('C3_FRAMES done')
