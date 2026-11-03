# ART-COMBAT-06 (Claude): third-person frames of the port drive pod for 推进舱抢修, from dp_sim.py's sim.json, in the frozen C01 scene.
#   hit      the drill's only GP007 round (dp_sim.py: straight from astern, ship-local direction ~ +X) is cast against the frozen K-01 hull
#            (BVH) through the drill's ellipsoid contact (-12.30, -4.72, 1.26) m: the first mesh hit is the breach centre. It lies on the
#            port nozzle fan face (the round flew into the nozzle); the breach is a candidate decal on the fan-face plane (hole radius 16 cm,
#            scorch 34 cm - no installed damage size exists), kept in every later frame (MAIN323: 装甲破口仍在).
#   nozzle   the frozen K-01 import carries one neutral material, so the in-game glow (white fan disc, six dark vanes, dark hub - Shipping
#            patch1080 3ef6fab8) is rebuilt as an emissive disc 0.3 cm aft of the fan face (r 12..54 cm about (y -/+470, z 78) cm); the vanes
#            stay geometry. Candidate: emission scales with the drive's actual output (TwinDrive.Port / Starboard, trimmed side = Available()).
#   camera   the installed external orbit (centre (0,0,100), FOV 52, 2200..16000 cm) dragged astern-port so the port nozzle, the breach and
#            the starboard nozzle read together (searched; occlusion by BVH).
#   frames   P1 受击 (branch N 6.40 s: port 38.84 %, starboard 100 %, fresh breach + GP008 metal_hit at its actual point), P2 隔离 (branch A
#            34.00 s: port isolated 0 %, starboard trimmed to 0 %), P3 限功 (branch A 40.00 s: both 69.42 %). Film transparent.
# Frozen sources are opened read-only; nothing is saved over them. Writes work/data/pod.json, work/renders/P*.png.
# Usage: blender -b <frozen C01 blend> --python dp_render.py -- <C01 source dir> <GP010 source dir> <游戏 root> <work dir> [tests]
import bpy, sys, os, json, math, itertools
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; C01SRC, GP10SRC, ROOT, WORK = argv[:4]; TESTS_ONLY = 'tests' in argv[4:]
sys.path.insert(0, C01SRC); sys.path.insert(1, GP10SRC); sys.dont_write_bytecode = True
import c01_common as C
import k01d_design as D
SIM = json.load(open(os.path.join(WORK, 'data', 'sim.json'), encoding='utf-8'))
SC = bpy.context.scene; M_ = np.diag([1.0, -1.0, 1.0]); B = lambda p: Vector(np.asarray(p, float) * [1, -1, 1]); U = lambda v: np.array(v, float) * [1, -1, 1]
EF = json.load(open(os.path.join(ROOT, C.PKG['GP008-P1'], 'effects.json'), encoding='utf-8'))['effects']
for c in bpy.data.collections:
    if c.name.startswith(('Beat_', 'FX_')): c.hide_render = True
ship = bpy.data.objects['K01_current_import']; BVH = BVHTree.FromObject(ship, bpy.context.evaluated_depsgraph_get())
NOZ = {'port': np.array([-1197.2, -470.0, 78.0]), 'stbd': np.array([-1197.2, 470.0, 78.0])}       # fan-face centre (depth probe, UE cm)
GLOW = {'rIn': 12.0, 'rOut': 54.0, 'aft': 0.3, 'rgb': (0.86, 0.94, 1.0), 'strength100': 3.0}
BREACH = {'holeCm': 16.0, 'scorchCm': 34.0, 'aftCm': 0.9}
FRAMES = [('P1', 'N', 6.40, 'hit'), ('P2', 'A', 34.00, 'iso'), ('P3', 'A', 40.00, 'limited')]
REP = {'generator': 'dp_render.py', 'nozzle': {k: v.tolist() for k, v in NOZ.items()}, 'glow': GLOW, 'breach': BREACH}


def cast(a, d, maxd=1e7):
    d = np.asarray(d, float); n = np.linalg.norm(d)
    if n < 1e-9: return None
    h = BVH.ray_cast(B(a), B(d / n), maxd)
    return None if h[0] is None else {'pUe': U(h[0]), 'nUe': U(h[1]) / np.linalg.norm(U(h[1])), 'dist': h[3]}


# ================================================================= hit on the frozen hull
S = SIM['summary']['A']; c0 = np.array(S['contactShip']) * 100.0; d0 = np.array(S['dirShip'])
h = cast(c0 - d0 * 1500.0, d0, 4000.0); assert h, 'the drill round must meet the frozen hull'
HIT = {'pointUe': h['pUe'].tolist(), 'normalUe': h['nUe'].tolist(), 'dirUe': d0.tolist(), 'drillContactUe': c0.tolist(), 'fromNozzleCm': float(np.hypot(*(h['pUe'][1:] - NOZ['port'][1:])))}
assert HIT['fromNozzleCm'] < GLOW['rOut'], 'the breach is drawn on the fan face only if the round met it'
BC = np.array([NOZ['port'][0] - BREACH['aftCm'], h['pUe'][1], h['pUe'][2]])                    # breach centre on the fan-face plane
REP['hit'] = HIT; REP['breachCentreUe'] = BC.tolist()


# ================================================================= camera: the installed orbit, dragged
def orbit(yaw, el, dist):
    c = np.array(C.ORBIT['centre']); d = np.array([math.cos(yaw) * math.cos(el), math.sin(yaw) * math.cos(el), math.sin(el)])
    return {'view': 'orbit', 'eyeUe': (c + d * dist).tolist(), 'lookUe': c.tolist(), 'fovHDeg': C.ORBIT['fovHDeg'], 'roll': 0.0, 'yawRad': yaw, 'elRad': el, 'distCm': dist}


def seen(cam, P, margin=0.06):
    xy, z = C.project(cam, np.atleast_2d(P)); x, y = xy[0]
    if z[0] <= 0 or not (margin * 1920 < x < (1 - margin) * 1920 and margin * 1080 < y < (1 - margin) * 1080): return False
    e = np.array(cam['eyeUe']); d = np.asarray(P) - e; L = np.linalg.norm(d); hh = cast(e, d, L)
    return hh is None or hh['dist'] > L - 3.0


MUST = {'breach': BC + [-6.0, 0, 0], 'port fan top': NOZ['port'] + [-6.0, 0, 36.0], 'port fan bottom': NOZ['port'] + [-6.0, 0, -36.0],
        'stbd fan': NOZ['stbd'] + [-6.0, -30.0, 20.0]}                              # off the hub, which stands ~12 cm proud on the starboard fan
def pod_cam(dx, dy, dz):
    """candidate 推进舱检视 camera: astern-port of the port nozzle, aimed a little inboard so the starboard fan stays in frame; FOV = the
    installed external orbit's 52 deg (the orbit itself always aims at the hull centre and cuts both pods at the frame edge)"""
    e = NOZ['port'] + [dx, dy, dz]; return {'view': 'pod', 'eyeUe': e.tolist(), 'lookUe': (NOZ['port'] + [0.0, 330.0, 20.0]).tolist(), 'fovHDeg': C.ORBIT['fovHDeg'], 'roll': 0.0, 'offsetCm': [dx, dy, dz]}


best = None; near = []
for dx, dy, dz in itertools.product((-800.0, -1000.0, -1200.0, -1400.0, -1700.0), (-150.0, -300.0, -450.0, -600.0, -800.0), (120.0, 240.0, 360.0)):
    cam = pod_cam(dx, dy, dz); miss = [k for k, p in MUST.items() if not seen(cam, p)]; near.append((len(miss), dx, dy, dz, miss))
    if miss: continue
    xy, _ = C.project(cam, np.array([NOZ['port'] + [0, 0, 54.0], NOZ['port'] - [0, 0, 54.0], NOZ['port'], NOZ['stbd']])); size = abs(xy[0][1] - xy[1][1])
    # prefer looking slightly down on the pod, and keep both whole pods (housing r ~160 cm) off the frame edges
    score = size / 1080 - 0.3 * (dz < 200) - max(0.0, 520 - xy[2][0]) / 300 - max(0.0, xy[3][0] - 1500) / 300
    if best is None or score > best[0]: best = (score, dx, dy, dz, size)
if not best:
    near.sort(key=lambda t: t[0]); json.dump(near[:40], open(os.path.join(WORK, 'data', 'orbit-near.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
assert best, 'no dragged orbit sees both fans and the breach (closest in data/orbit-near.json)'
CAM = pod_cam(*best[1:4]); REP['camera'] = {**CAM, 'portFanPx1080': best[4], 'why': 'candidate pod-inspection camera (no installed one): the breach, the port fan and the starboard fan together'}
REP['screens'] = {k: C.project(CAM, p)[0][0].tolist() for k, p in (('breach', BC), ('portFan', NOZ['port']), ('stbdFan', NOZ['stbd']))}
print('DP_TESTS hit', [round(v, 1) for v in HIT['pointUe']], 'normal', [round(v, 2) for v in HIT['normalUe']], 'from fan centre %.1f cm' % HIT['fromNozzleCm'],
      'pod camera offset', CAM['offsetCm'], 'fan %.0f px' % best[4], 'screens', {k: [round(v) for v in p] for k, p in REP['screens'].items()}, flush=True)
json.dump(REP, open(os.path.join(WORK, 'data', 'pod.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
if TESTS_ONLY: sys.exit(0)


# ================================================================= objects
def coll(name):
    c = bpy.data.collections.new(name); SC.collection.children.link(c); return c


def mesh(name, V, F, c, mat, uvs=None):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(B(p)) for p in V], [], F); me.update()
    if uvs is not None:
        uv = me.uv_layers.new(name='UVMap')
        for i, lp in enumerate(me.loops): uv.data[i].uv = uvs[lp.vertex_index]
    me.materials.append(mat); ob = bpy.data.objects.new(name, me); c.objects.link(ob); return ob


def emission_mat(name, rgb, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value = (*rgb, 1.0); em.inputs['Strength'].default_value = strength
    nt.links.new(em.outputs[0], o_.inputs['Surface']); return m


def breach_mat(name, hot):
    """radial uv.x = r / scorch radius: 0..hole black, hole..1 scorch fading out; hot adds an orange rim at the hole edge"""
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); m.blend_method = 'BLEND' if hasattr(m, 'blend_method') else None
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); bs = nt.nodes.new('ShaderNodeBsdfPrincipled'); uv = nt.nodes.new('ShaderNodeUVMap'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    k = BREACH['holeCm'] / BREACH['scorchCm']
    col = nt.nodes.new('ShaderNodeValToRGB'); r = col.color_ramp; r.elements[0].position = 0.0; r.elements[0].color = (0.004, 0.004, 0.004, 1)
    r.elements[1].position = k; r.elements[1].color = (0.010, 0.008, 0.007, 1); e2 = r.elements.new(1.0); e2.color = (0.06, 0.05, 0.045, 1)
    al = nt.nodes.new('ShaderNodeValToRGB'); a = al.color_ramp; a.elements[0].position = k * 1.05; a.elements[0].color = (1, 1, 1, 1); a.elements[1].position = 1.0; a.elements[1].color = (0, 0, 0, 1)
    nt.links.new(uv.outputs['UV'], sep.inputs[0]); nt.links.new(sep.outputs['X'], col.inputs[0]); nt.links.new(sep.outputs['X'], al.inputs[0])
    nt.links.new(col.outputs['Color'], bs.inputs['Base Color']); nt.links.new(al.outputs['Color'], bs.inputs['Alpha']); bs.inputs['Roughness'].default_value = 0.95
    if hot:
        rim = nt.nodes.new('ShaderNodeValToRGB'); q = rim.color_ramp; q.elements[0].position = k * 0.80; q.elements[0].color = (0, 0, 0, 1); q.elements[1].position = k * 1.0; q.elements[1].color = (1, 1, 1, 1)
        e3 = q.elements.new(k * 1.45); e3.color = (0, 0, 0, 1)
        mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 9.0
        nt.links.new(sep.outputs['X'], rim.inputs[0]); nt.links.new(rim.outputs['Color'], mul.inputs[0])
        bs.inputs['Emission Color'].default_value = (1.0, 0.36, 0.08, 1); nt.links.new(mul.outputs[0], bs.inputs['Emission Strength'])
    nt.links.new(bs.outputs[0], o_.inputs['Surface']); return m


def fan_disc(name, centre, strength, c, cut=None):
    """emissive annulus r in [rIn, rOut], 0.3 cm aft of the fan face; faces under the breach hole are left out"""
    segs, rings = 96, 8; V, F = [], []
    for i in range(rings + 1):
        rr = GLOW['rIn'] + (GLOW['rOut'] - GLOW['rIn']) * i / rings
        for j in range(segs):
            ph = 2 * math.pi * j / segs; V.append(centre + np.array([-GLOW['aft'], rr * math.cos(ph), rr * math.sin(ph)]))
    for i in range(rings):
        for j in range(segs):
            q = (i * segs + j, i * segs + (j + 1) % segs, (i + 1) * segs + (j + 1) % segs, (i + 1) * segs + j)
            if cut is not None and np.linalg.norm(np.mean([V[t] for t in q], axis=0)[1:] - cut[1:]) < BREACH['holeCm'] * 0.9: continue
            F.append(q)
    return mesh(name, V, F, c, emission_mat(name + '_m', GLOW['rgb'], strength))


def breach(name, hot, c):
    segs, rings = 72, 12; rng = np.random.default_rng(323); jag = 1 + 0.22 * np.convolve(rng.normal(size=segs + 8), np.ones(5) / 5, 'same')[4:segs + 4]
    V, F, UV = [], [], []
    for i in range(rings + 1):
        f = i / rings
        for j in range(segs):
            ph = 2 * math.pi * j / segs; rr = BREACH['scorchCm'] * f * (jag[j] if f <= BREACH['holeCm'] / BREACH['scorchCm'] + 1e-6 else 1 + (jag[j] - 1) * 0.5)
            V.append(BC + np.array([0.0, rr * math.cos(ph), rr * math.sin(ph)])); UV.append((min(1.0, rr / BREACH['scorchCm']), 0.5))
    for i in range(rings):
        for j in range(segs): F.append((i * segs + j, (i + 1) * segs + j, (i + 1) * segs + (j + 1) % segs, i * segs + (j + 1) % segs))
    return mesh(name, V, F, c, breach_mat(name + '_m', hot), UV)


TPL = {pid: next(o for o in bpy.data.objects if o.name.startswith('SM_K01Def_%s' % pid) and o.type == 'MESH') for pid in D.ORDER}
FXM = bpy.data.materials['FX_metal_hit_hit']


def inst(tpl, name, c, world):
    ob = bpy.data.objects.new(name, tpl.data); c.objects.link(ob); ob.matrix_world = world @ tpl.matrix_world; return ob


def turret(c):
    J = D.stow_joints(0.0, (0.0, 0.0)); W = D.world(J); O2b = B(C.T2_ORIGIN_UE)
    for pid in D.ORDER:
        Rb, tb = W[pid]; m = Matrix.Identity(4)
        for i in range(3):
            for j in range(3): m[i][j] = Rb[i, j]
            m[i][3] = tb[i] + O2b[i]
        inst(TPL[pid], 'DP_T2_%s' % pid, c, m)


def card(name, effect, mat, p, xdir, eye, c, scale, frame):
    e = EF[effect]; L = e['nominalLengthCm'] * scale; Wd = e['nominalWidthCm'] * scale; pu, pv = e['pivotNormalized']
    x = np.asarray(xdir, float); x /= np.linalg.norm(x); v = np.asarray(eye) - p; n = v - x * (v @ x); n /= np.linalg.norm(n); y = np.cross(n, x)
    V = [p + x * ((u - pu) * L) + y * ((w - pv) * Wd) for u, w in ((0, 0), (1, 0), (1, 1), (0, 1))]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(B(q)) for q in V], [], [(0, 1, 2, 3)]); me.update()
    uv = me.uv_layers.new(name='UVMap'); cols, rows = e.get('columns') or 1, e.get('rows') or 1; cx, ry = frame % cols, frame // cols
    for i, lp in enumerate(me.loops):
        u, w = ((0, 0), (1, 0), (1, 1), (0, 1))[lp.vertex_index]; uv.data[i].uv = ((cx + u) / cols, 1.0 - (ry + 1 - w) / rows)
    me.materials.append(mat); ob = bpy.data.objects.new(name, me); c.objects.link(ob); return ob


cam = bpy.data.objects.new('CAM_DP', bpy.data.cameras.new('CAM_DP')); SC.collection.objects.link(cam); SC.camera = cam
cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36.0; cam.data.clip_start = 10.0; cam.data.clip_end = 1.0e7
cam.location = B(CAM['eyeUe']); cam.rotation_euler = (B(CAM['lookUe']) - B(CAM['eyeUe'])).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 18.0 / math.tan(math.radians(CAM['fovHDeg']) / 2)
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 64
SC.render.resolution_x, SC.render.resolution_y, SC.render.resolution_percentage = 1920, 1080, 100; SC.render.film_transparent = True
SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGBA'; SC.render.image_settings.color_depth = '8'
os.makedirs(os.path.join(WORK, 'renders'), exist_ok=True); REP['renders'] = {}
base = coll('DP_base'); turret(base)
samp = lambda b, t: min(SIM['samples'][b], key=lambda s: abs(s['t'] - t))
for key, b, t, kind in FRAMES:
    s = samp(b, t); c = coll('DP_' + key)
    for c2 in bpy.data.collections:
        if c2.name.startswith('DP_P') and c2.name != 'DP_' + key: c2.hide_render = True
    outp = {'port': min(s['port'], s['stbd']) if s['balanced'] else s['port'], 'stbd': min(s['port'], s['stbd']) if s['balanced'] else s['stbd']}
    drawn = []
    for side in ('port', 'stbd'):
        if outp[side] > 1e-6: fan_disc('DP_%s_fan_%s' % (key, side), NOZ[side], GLOW['strength100'] * outp[side], c, BC if side == 'port' else None); drawn.append('fan %s %.0f%%' % (side, 100 * outp[side]))
    hot = kind == 'hit'; breach('DP_%s_breach' % key, hot, c); drawn.append('breach' + (' hot' if hot else ''))
    if hot:
        age = s['t'] - SIM['summary']['A']['hitT']; n = np.array([-1.0, 0, 0]); refl = -np.array(HIT['dirUe']); refl = refl / np.linalg.norm(refl)
        card('DP_%s_spark' % key, 'metal_hit', FXM, BC + n * 3.0, refl + np.array([0, 0, 0.35]), np.array(CAM['eyeUe']), c, 2.2, min(15, int(age / 0.45 * 16))); drawn.append('metal_hit age %.2f' % age)
    c.hide_render = False
    SC.render.filepath = os.path.join(WORK, 'renders', key + '-pod.png'); bpy.ops.render.render(write_still=True)
    REP['renders'][key] = {'branch': b, 't': s['t'], 'kind': kind, 'output': outp, 'balanced': s['balanced'], 'stage': s['stage'], 'drawn': drawn}; print('DP_RENDER', key, drawn, flush=True)
json.dump(REP, open(os.path.join(WORK, 'data', 'pod.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
print('DP_RENDER_OK', flush=True)
