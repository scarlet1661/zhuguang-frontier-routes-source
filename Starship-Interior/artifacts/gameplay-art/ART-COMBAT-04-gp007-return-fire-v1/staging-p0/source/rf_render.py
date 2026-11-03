# ART-COMBAT-04 (Claude): hull tests and the chase frames of GP007's first return fire, from rf_sim.py's sim.json, in the frozen C01 scene.
#   1 hull: every round of both branches is marched along its simulated K-01-relative path (0.02 s segments; the K-01 side-thrusts in
#     branch D, so the path is not straight) and cast against the frozen K-01 hull (BVH): first hit point and normal, or the closest pass.
#   2 cameras (UE ship frame, cm):
#       drill  the installed pursuit-drill camera of AWayfarerGameRuntime::UpdatePursuitPractice: Look = unit(contact), Side = Look x Up,
#              eye = -3400 Look - 1100 Side + (0, 0, 720), aimed at Look * 10000, FOV 64. It shows the hull and the GP007 (K1, D2, H2).
#       tail   the installed external orbit (centre (0, 0, 100), FOV 52, distance 2200..16000, elevation +-1.25 rad, yaw free) dragged
#              behind the stern: searched here so the hits on the aft face, the passes along the port side and the port RCS all read
#              (hull occlusion by BVH, inside the frame). The GP007 is behind this camera. Used for the result frames D3 / H3.
#   3 objects: frozen K-01 (current import) with the GP010 T2 stowed, the GP007-P2 LOD0 parts with the C01 hinge pose (weapons deployed)
#     at the simulated pose and nose, GP008 cards - the side-thrust RCS on the port flank while evading and metal_hit at each actual BVH
#     hit (aged by its hit time). Film transparent (the C01 world is a grey studio). The GP007 muzzle flash points at the drill camera, so
#     its GP008 card is edge-on; its projected position is written for rf_compose.py, which draws it with the tracers as light.
# Frozen sources are opened read-only; nothing is saved over them. Writes work/data/hull.json, work/data/views.json, work/renders/*.png.
# Usage: blender -b <frozen C01_encounter_preview.blend> --python rf_render.py -- <C01 source dir> <GP010 source dir> <游戏 root> <work dir> [nolight]
import bpy, sys, os, json, math, itertools
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; C01SRC, GP10SRC, ROOT, WORK = argv[:4]; TESTS_ONLY = 'tests' in argv[4:]
sys.path.insert(0, C01SRC); sys.path.insert(1, GP10SRC); sys.path.insert(2, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import c01_common as C
import k01d_design as D
import rf_sim as RS
SIM = json.load(open(os.path.join(WORK, 'data', 'sim.json'), encoding='utf-8')); KEYS = SIM['keys']
SC = bpy.context.scene; M_ = np.diag([1.0, -1.0, 1.0]); B = lambda p: Vector(np.asarray(p, float) * [1, -1, 1]); U = lambda v: np.array(v, float) * [1, -1, 1]
ASM7 = json.load(open(os.path.join(ROOT, C.PKG['GP007-P1'], 'assembly.json'), encoding='utf-8')); HINGE = ASM7['hinges']
EF = json.load(open(os.path.join(ROOT, C.PKG['GP008-P1'], 'effects.json'), encoding='utf-8'))['effects']
for c in bpy.data.collections:
    if c.name.startswith(('Beat_', 'FX_')): c.hide_render = True
ship = bpy.data.objects['K01_current_import']; BVH = BVHTree.FromObject(ship, bpy.context.evaluated_depsgraph_get())
REP = {'generator': 'rf_render.py', 'keys': KEYS}
BR = SIM['branches']; samp = lambda b, t: RS.at(BR[b], t)
rel = lambda s, p: (np.asarray(p, float) - s['hp']) * 100.0                 # world m -> K-01 frame cm (heading stays 0 in both branches)


def cast(a, d, maxd=1e7):
    d = np.asarray(d, float); n = np.linalg.norm(d)
    if n < 1e-9: return None
    h = BVH.ray_cast(B(a), B(d / n), maxd)
    return None if h[0] is None else {'pUe': U(h[0]), 'nUe': U(h[1]) / np.linalg.norm(U(h[1])), 'dist': h[3]}


# ================================================================= 1 hull tests: march every round along its K-01-relative path
HULLT = {}
for b in ('D', 'H'):
    out = []
    for rd in BR[b]['rounds']:
        prev = None; hit = None; closest = (1e18, None)
        for s in BR[b]['samples']:
            q = next((x for x in s['rounds'] if x['i'] == rd['i']), None)
            if q is None or s['t'] < rd['t0'] - 1e-9 or s['t'] > rd['t0'] + RS.FIRE['lifeS']: continue
            p = rel(s, q['p'])
            if prev is not None and np.abs(p).max() < 6000:                 # within 60 m of the hull only
                h = cast(prev[1], p - prev[1], np.linalg.norm(p - prev[1]))
                if h: hit = {'t': s['t'], 'pointUe': h['pUe'].tolist(), 'normalUe': h['nUe'].tolist(), 'dirUe': ((p - prev[1]) / np.linalg.norm(p - prev[1])).tolist()}; break
                n = BVH.find_nearest(B(p))
                if n[0] is not None and n[3] < closest[0]: closest = (n[3], s['t'])
            prev = (s['t'], p)
        out.append({'i': rd['i'], 'muzzle': rd['muzzle'], 'tFire': rd['tFire'], 'hit': hit, 'closestPassCm': None if hit else closest[0], 'tClosest': None if hit else closest[1]})
    HULLT[b] = out
REP['hull'] = HULLT


# ================================================================= 2 cameras
def drill_cam(key, b):
    s = samp(b, KEYS[key]); look = (np.array(s['rp']) - s['hp']); look /= np.linalg.norm(look)
    side = np.cross(look, [0, 0, 1.0]); side /= np.linalg.norm(side)                       # FVector::CrossProduct(Look, UpVector)
    eye = -3400.0 * look - 1100.0 * side + np.array([0, 0, 720.0])
    return {'view': 'drill', 'eyeUe': eye.tolist(), 'lookUe': (look * 10000.0).tolist(), 'fovHDeg': 64.0, 'roll': 0.0}


def orbit(yaw, el, dist):
    c = np.array(C.ORBIT['centre']); d = np.array([math.cos(yaw) * math.cos(el), math.sin(yaw) * math.cos(el), math.sin(el)])
    return {'view': 'tail', 'eyeUe': (c + d * dist).tolist(), 'lookUe': c.tolist(), 'fovHDeg': C.ORBIT['fovHDeg'], 'roll': 0.0, 'yawRad': yaw, 'elRad': el, 'distCm': dist}


def seen(cam, P, margin=0.05):
    xy, z = C.project(cam, np.atleast_2d(P)); x, y = xy[0]
    if z[0] <= 0 or not (margin * 1920 < x < (1 - margin) * 1920 and margin * 1080 < y < (1 - margin) * 1080): return False
    e = np.array(cam['eyeUe']); d = np.asarray(P) - e; L = np.linalg.norm(d); h = cast(e, d, L)
    return h is None or h['dist'] > L - 3.0


def streaks(b, t, trail=0.05, burn=2.5):
    """per round in flight at t: K-01-relative points (cm) from the head back over the afterglow, never before the muzzle"""
    s = samp(b, t); out = []
    for rd in BR[b]['rounds']:
        if 't0' not in rd or not -1e-6 <= t - rd['t0'] <= burn: continue
        hit = next(h['hit'] for h in HULLT[b] if h['i'] == rd['i'])
        if hit and hit['t'] <= t + 1e-9: continue                              # a round that hit is gone
        q = next(x for x in s['rounds'] if x['i'] == rd['i']); head = rel(s, q['p']); vrel = (np.array(rd['v']) - np.array(s['hv'])) * 100.0
        age = t - rd['t0']; pts = [head - vrel * min(age, trail) * k / 30 for k in range(31)]
        out.append({'i': rd['i'], 'points': [p.tolist() for p in pts]})
    return out


PORT_RCS = {}
for k, (x, z) in {'fwd': (520.0, 170.0), 'aft': (-760.0, 150.0)}.items():          # side-thrust to starboard: port nozzles fire outward (-Y)
    PORT_RCS[k] = cast(np.array([x, -1500.0, z]), np.array([0, 1.0, 0]))['pUe'] + np.array([0, -25.0, 0])
hitsH = [np.array(h['hit']['pointUe']) for h in HULLT['H'] if h['hit']]
tracerD = [np.array(p) for st in streaks('D', KEYS['D3']) for p in st['points'][::6]]
MUST = {'rcs aft': PORT_RCS['aft'], **{'hit %d' % i: p + np.array([-30.0, 0, 0]) for i, p in enumerate(hitsH)}}
best, near = None, []
for yaw, el, dist in itertools.product(np.radians(np.arange(150, 231, 4.0)), np.arange(0.10, 0.80, 0.05), (2600.0, 3100.0, 3600.0, 4200.0, 5000.0)):
    cam = orbit(yaw, el, dist); miss = [k for k, p in MUST.items() if not seen(cam, p)]
    vis = sum(bool(seen(cam, p, 0.02)) for p in tracerD); near.append((len(miss), -vis, round(math.degrees(yaw)), round(el, 2), dist))
    if miss or vis < 0.5 * len(tracerD): continue
    xy, _ = C.project(cam, np.array(list(MUST.values())))
    score = vis / len(tracerD) + (xy[:, 0].max() - xy[:, 0].min()) / 1920 - 0.4 * abs(dist / 4500.0 - 1) - 0.15 * abs(el - 0.35)   # whole stern in frame
    if best is None or score > best[0]: best = (score, yaw, el, dist)
if not best:
    near.sort(); json.dump(near[:30], open(os.path.join(WORK, 'data', 'tail-near.json'), 'w'), indent=0)
assert best, 'no dragged orbit sees the hits, the passes and the RCS together (closest in data/tail-near.json)'
TAIL = orbit(*best[1:]); REP['tailCamera'] = {**TAIL, 'why': 'installed external orbit dragged behind the stern; default yaw -.68 faces the bow and cannot see the aft face'}
CAMS = {'K1': drill_cam('K1', 'H'), 'D2': drill_cam('D2', 'D'), 'H2': drill_cam('H2', 'H'), 'D3': TAIL, 'H3': TAIL}
REP['cameras'] = CAMS
# tracer points for every key in its chase camera and in the seat (projection + BVH visibility; the seat uses the window mask instead)
SEAT = C.cam_seated(); VIEWS = {}
for key, b in (('K1', 'H'), ('D2', 'D'), ('H2', 'H'), ('D3', 'D'), ('H3', 'H')):
    cam = CAMS[key]; s = samp(b, KEYS[key]); gp = rel(s, s['rp']); rec = {'t': s['t'], 'branch': b, 'streaks': []}
    for st in streaks(b, KEYS[key]):
        P = np.array(st['points']); xy, z = C.project(cam, P); xs, zs = C.project(SEAT, P)
        vis = [bool(zz > 0 and seen(cam, p, -1.0)) for p, zz in zip(P, z)]
        rec['streaks'].append({'i': st['i'], 'chase': {'xy': xy.tolist(), 'depthCm': z.tolist(), 'visible': vis}, 'seat': {'xy': xs.tolist(), 'depthCm': zs.tolist()}})
    xy, z = C.project(cam, gp); xs, zs = C.project(SEAT, gp)
    rec['gp007'] = {'shipUe': gp.tolist(), 'chase': {'xy': xy[0].tolist(), 'depthCm': float(z[0]), 'visible': bool(z[0] > 0 and seen(cam, gp, 0.0))},
                    'seat': {'xy': xs[0].tolist(), 'depthCm': float(zs[0])}, 'rangeM': s['rangeM'], 'openingMps': s['openingMps']}
    VIEWS[key] = rec
json.dump({'generator': 'rf_render.py', 'keys': KEYS, 'cameras': CAMS, 'views': VIEWS}, open(os.path.join(WORK, 'data', 'views.json'), 'w', encoding='utf-8'), indent=1, default=float)
json.dump(REP, open(os.path.join(WORK, 'data', 'hull.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
print('RF_TESTS', {b: [(h['i'], bool(h['hit']), h['hit'] and [round(v) for v in h['hit']['pointUe']], h['closestPassCm'] and round(h['closestPassCm'])) for h in v] for b, v in HULLT.items()},
      'tail yaw %.0f el %.2f dist %.0f' % (math.degrees(TAIL['yawRad']), TAIL['elRad'], TAIL['distCm']), flush=True)
if TESTS_ONLY:
    sys.exit(0)


# ================================================================= 3 objects and renders
def coll(name):
    c = bpy.data.collections.new(name); SC.collection.children.link(c); return c


def mat_B(R_ue, t_ue):
    R = M_ @ np.asarray(R_ue) @ M_; t = M_ @ np.asarray(t_ue, float); m = Matrix.Identity(4)
    for i in range(3):
        for j in range(3): m[i][j] = R[i, j]
        m[i][3] = t[i]
    return m


TPL = {pid: next(o for o in bpy.data.objects if o.name.startswith('SM_K01Def_%s' % pid) and o.type == 'MESH') for pid in D.ORDER}
GP7 = {comp: bpy.data.objects['SM_GP007_%s_LOD0' % comp] for comp in ASM7['components']}
FXM = {k: bpy.data.materials[k] for k in ('FX_metal_hit_hit', 'FX_muzzle_enemy', 'FX_thrust_thrust')}


def inst(tpl, name, c, world):
    ob = bpy.data.objects.new(name, tpl.data); c.objects.link(ob); ob.matrix_world = world @ tpl.matrix_world; return ob


def turret_stowed(c):
    J = D.stow_joints(1.0, (0.0, 0.0)); W = D.world(J); O2b = B(C.T2_ORIGIN_UE)
    for pid in D.ORDER:
        Rb, tb = W[pid]; m = Matrix.Identity(4)
        for i in range(3):
            for j in range(3): m[i][j] = Rb[i, j]
            m[i][3] = tb[i] + O2b[i]
        inst(TPL[pid], 'RF_T2_%s' % pid, c, m)


def gp007(c, P, Rn):
    root = mat_B(Rn, P)
    for comp, tpl in GP7.items():
        pose = Matrix.Identity(4)
        if comp in HINGE:
            h = HINGE[comp]; hb = Vector(np.array(h['pointCm']) * [1, -1, 1])
            if h['type'] == 'revolute':
                sign = 1.0 if comp.endswith('_l') else -1.0; pose = Matrix.Translation(hb) @ Matrix.Rotation(math.radians(90.0 * sign), 4, 'X') @ Matrix.Translation(-hb)
            else:
                pose = Matrix.Translation(Vector((h['rangeCm'][1], 0.0, 0.0)))
        inst(tpl, 'RF_GP007_%s' % comp, c, root @ pose)


def card(name, effect, mat, p, xdir, eye, c, scale, frame):
    e = EF[effect]; L = e['nominalLengthCm'] * scale; Wd = e['nominalWidthCm'] * scale; pu, pv = e['pivotNormalized']
    x = np.asarray(xdir, float); x /= np.linalg.norm(x); v = np.asarray(eye) - p; n = v - x * (v @ x); n /= np.linalg.norm(n); y = np.cross(n, x)
    V = [p + x * ((u - pu) * L) + y * ((w - pv) * Wd) for u, w in ((0, 0), (1, 0), (1, 1), (0, 1))]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(B(q)) for q in V], [], [(0, 1, 2, 3)]); me.update()
    uv = me.uv_layers.new(name='UVMap'); cols, rows = e.get('columns') or 1, e.get('rows') or 1; cx, ry = frame % cols, frame // cols
    for i, lp in enumerate(me.loops):
        u, w = ((0, 0), (1, 0), (1, 1), (0, 1))[lp.vertex_index]; uv.data[i].uv = ((cx + u) / cols, 1.0 - (ry + 1 - w) / rows)
    me.materials.append(mat); ob = bpy.data.objects.new(name, me); c.objects.link(ob); return ob


FXS = {'rcs': 0.8, 'metal_hit': 2.6}
REP['presentationScale'] = FXS
cam = bpy.data.objects.new('CAM_RF', bpy.data.cameras.new('CAM_RF')); SC.collection.objects.link(cam); SC.camera = cam
cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36.0; cam.data.clip_start = 10.0; cam.data.clip_end = 1.0e7
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 48
SC.render.resolution_x, SC.render.resolution_y, SC.render.resolution_percentage = 1920, 1080, 100
SC.render.film_transparent = True                                           # the C01 world is a grey studio; space goes behind in rf_compose.py
SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGBA'; SC.render.image_settings.color_depth = '8'
os.makedirs(os.path.join(WORK, 'renders'), exist_ok=True)
base = coll('RF_base'); turret_stowed(base)
REP['renders'] = {}
for key, b in (('K1', 'H'), ('D2', 'D'), ('H2', 'H'), ('D3', 'D'), ('H3', 'H')):
    cd = CAMS[key]; eye = np.array(cd['eyeUe']); s = samp(b, KEYS[key]); c = coll('RF_' + key)
    cam.location = B(eye); cam.rotation_euler = (B(cd['lookUe']) - B(eye)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.lens = 18.0 / math.tan(math.radians(cd['fovHDeg']) / 2)
    P = rel(s, s['rp']); nose = np.array(s['nose']); yaw, pitch = RS.angles(nose); Rn = C.rot_yaw_pitch(yaw, pitch); gp007(c, P, Rn)
    drawn = []
    for rd in BR[b]['rounds']:                                                  # GP007 muzzle flash while a round is leaving (0.08 s): the GP008
        if 't0' in rd and 0 <= s['t'] - rd['t0'] <= 0.08:                       # card lies along the nose, i.e. edge-on to this camera, so the flash
            mz = P + Rn @ (np.array(C.GP007_MUZZLE[rd['muzzle']]))               # is drawn by rf_compose.py at the projected muzzle
            xy, z = C.project(cd, mz); drawn.append('muzzle %d' % rd['i']); REP.setdefault('muzzles', {})[key] = {'round': rd['i'], 'xy1080': xy[0].tolist(), 'depthCm': float(z[0])}
    if s['evading']:
        for k2, p in PORT_RCS.items():
            card('RF_%s_rcs_%s' % (key, k2), 'thrust', FXM['FX_thrust_thrust'], p, np.array([0, -1.0, 0]), eye, c, FXS['rcs'], 2); drawn.append('rcs ' + k2)
    for h in HULLT[b]:
        if h['hit'] and 0 <= s['t'] - h['hit']['t'] <= 0.45:
            age = s['t'] - h['hit']['t']; n = np.array(h['hit']['normalUe']); d = np.array(h['hit']['dirUe']); refl = d - 2 * (d @ n) * n
            card('RF_%s_hit_%d' % (key, h['i']), 'metal_hit', FXM['FX_metal_hit_hit'], np.array(h['hit']['pointUe']) + n * 4, refl, eye, c, FXS['metal_hit'], min(15, int(age / 0.45 * 16)))
            drawn.append('hit %d age %.2f' % (h['i'], age))
    for c2 in bpy.data.collections:
        if c2.name.startswith('RF_') and c2.name not in ('RF_base', 'RF_' + key): c2.hide_render = True
    c.hide_render = False
    SC.render.filepath = os.path.join(WORK, 'renders', key + '-chase.png'); bpy.ops.render.render(write_still=True)
    REP['renders'][key] = {'camera': cd['view'], 'drawn': drawn, 'evading': s['evading']}; print('RF_RENDER', key, drawn, flush=True)
json.dump(REP, open(os.path.join(WORK, 'data', 'hull.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
print('RF_RENDER_OK', flush=True)
