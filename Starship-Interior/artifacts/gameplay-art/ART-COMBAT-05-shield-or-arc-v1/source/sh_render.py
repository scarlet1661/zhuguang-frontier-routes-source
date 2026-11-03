# ART-COMBAT-05 (Claude): hull / shield tests, the three locatable references and the third-person frames of "tail shield or T2 arc",
# from sh_sim.py's sim.json, in the frozen C01 scene.
#   1 hits: every GP007 round of branch T is marched along its K-01-relative path (the heading slews to 22 deg) and cast against the frozen
#     K-01 hull (BVH): first hit point and normal. Branch S rounds stop at the candidate shield (sh_sim.py); the point is re-checked here
#     to lie off the hull and in front of the stern.
#   2 references (UE ship frame, cm), each with its screen position in every third-person frame: the stern (aft face on the centreline,
#     cast from behind), the shield-zone edge (the 40 deg cone edge on the 8 m cap, on the side the T rounds come from) and the armour hit
#     point of the first round in T.
#   3 cameras: drill = the installed pursuit-drill camera (K1, S2, T2: hull + GP007); orbit = the installed external orbit, one dragged pose
#     searched so the shield point of S, the armour hit of T, the stern and the T2 all read without hull occlusion (S3, T3).
#   4 objects: frozen K-01, the GP010 T2 at the simulated yaw / pitch (deployed, as on the MAIN319 desktop), GP007-P2 LOD0 with the C01
#     hinge pose at the simulated pose and nose; light cards: GP008 metal_hit at the actual hull hit (T3), the ART-COMBAT-02 shield-hit hex
#     patch on the cap at the actual interception point (S3), GP008 own muzzle flash on the T2 while a round leaves. Film transparent.
# Frozen sources are opened read-only; nothing is saved over them. Writes work/data/hull.json, work/data/views.json, work/renders/*.png.
# Usage: blender -b <frozen C01 blend> --python sh_render.py -- <C01 source dir> <GP010 source dir> <游戏 root> <work dir> [tests]
import bpy, sys, os, json, math, itertools
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; C01SRC, GP10SRC, ROOT, WORK = argv[:4]; TESTS_ONLY = 'tests' in argv[4:]
sys.path.insert(0, C01SRC); sys.path.insert(1, GP10SRC); sys.path.insert(2, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import c01_common as C
import k01d_design as D
import sh_sim as SS
SIM = json.load(open(os.path.join(WORK, 'data', 'sim.json'), encoding='utf-8')); KEYS = SIM['keys']; BR = SIM['branches']
SC = bpy.context.scene; M_ = np.diag([1.0, -1.0, 1.0]); B = lambda p: Vector(np.asarray(p, float) * [1, -1, 1]); U = lambda v: np.array(v, float) * [1, -1, 1]
ASM7 = json.load(open(os.path.join(ROOT, C.PKG['GP007-P1'], 'assembly.json'), encoding='utf-8')); HINGE = ASM7['hinges']
EF = json.load(open(os.path.join(ROOT, C.PKG['GP008-P1'], 'effects.json'), encoding='utf-8'))['effects']
TEX = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-COMBAT-02-shield-exchange-v1', 'work', 'textures')
for c in bpy.data.collections:
    if c.name.startswith(('Beat_', 'FX_')): c.hide_render = True
ship = bpy.data.objects['K01_current_import']; BVH = BVHTree.FromObject(ship, bpy.context.evaluated_depsgraph_get())
REP = {'generator': 'sh_render.py', 'keys': KEYS}
samp = lambda b, t: SS.at(BR[b], t)
rel = lambda s, p: (SS.rot(s['yaw']).T @ (np.asarray(p, float) - s['hp'])) * 100.0     # world m -> K-01 frame cm
SHIELD = SIM['proposals']['SH']; E_SH = np.array(SHIELD['emitter']) * 100; R_SH = SHIELD['radius'] * 100; HALF = SHIELD['halfAngleDeg']


def cast(a, d, maxd=1e7):
    d = np.asarray(d, float); n = np.linalg.norm(d)
    if n < 1e-9: return None
    h = BVH.ray_cast(B(a), B(d / n), maxd)
    return None if h[0] is None else {'pUe': U(h[0]), 'nUe': U(h[1]) / np.linalg.norm(U(h[1])), 'dist': h[3]}


# ================================================================= 1 hits
HITS = {}
for b in ('S', 'T'):
    out = []
    for rd in BR[b]['enemy']:
        prev = None; hit = None
        for s in BR[b]['samples']:
            q = next((x for x in s['enemy'] if x['i'] == rd['i']), None)
            if q is None or s['t'] < rd['t0'] - 1e-9: continue
            p = rel(s, q['p'])
            if prev is not None and np.abs(p).max() < 6000 and not q['stopped']:
                h = cast(prev[1], p - prev[1], np.linalg.norm(p - prev[1]))
                if h: hit = {'t': s['t'], 'pointUe': h['pUe'].tolist(), 'normalUe': h['nUe'].tolist(), 'dirUe': ((p - prev[1]) / np.linalg.norm(p - prev[1])).tolist()}; break
            if q['stopped']: break
            prev = (s['t'], p)
        st = rd.get('shieldTest'); sp = np.array(st['pointShipM']) * 100 if st else None
        out.append({'i': rd['i'], 'hit': hit, 'shield': st, 'shieldStops': bool(st and b == 'S' and st['inCone']),
                    'shieldPointClearOfHullCm': (BVH.find_nearest(B(sp))[3] if sp is not None else None)})
    HITS[b] = out
REP['hits'] = HITS
# ================================================================= 2 references
stern = cast(np.array([-3000.0, 0.0, 78.0]), np.array([1.0, 0, 0]))['pUe']
edge_dir = np.array([-math.cos(math.radians(HALF)), math.sin(math.radians(HALF)), 0.0])           # starboard, the side the T rounds come from
edge = E_SH + edge_dir * R_SH
armour = np.array(next(h['hit']['pointUe'] for h in HITS['T'] if h['i'] == 0 and h['hit']))
shieldpt = np.array(next(h['shield']['pointShipM'] for h in HITS['S'] if h['i'] == 0)) * 100
REFS = {'stern': stern, 'shieldEdge': edge, 'armourHit': armour, 'shieldIntercept': shieldpt}
REP['references'] = {k: v.tolist() for k, v in REFS.items()}


# ================================================================= 3 cameras
def drill_cam(key, b):
    s = samp(b, KEYS[key]); look = SS.rot(s['yaw']).T @ (np.array(s['rp']) - s['hp']); look /= np.linalg.norm(look)
    side = np.cross(look, [0, 0, 1.0]); side /= np.linalg.norm(side); eye = -3400.0 * look - 1100.0 * side + np.array([0, 0, 720.0])
    return {'view': 'drill', 'eyeUe': eye.tolist(), 'lookUe': (look * 10000.0).tolist(), 'fovHDeg': 64.0, 'roll': 0.0}


def orbit(yaw, el, dist):
    c = np.array(C.ORBIT['centre']); d = np.array([math.cos(yaw) * math.cos(el), math.sin(yaw) * math.cos(el), math.sin(el)])
    return {'view': 'orbit', 'eyeUe': (c + d * dist).tolist(), 'lookUe': c.tolist(), 'fovHDeg': C.ORBIT['fovHDeg'], 'roll': 0.0, 'yawRad': yaw, 'elRad': el, 'distCm': dist}


def seen(cam, P, margin=0.06):
    xy, z = C.project(cam, np.atleast_2d(P)); x, y = xy[0]
    if z[0] <= 0 or not (margin * 1920 < x < (1 - margin) * 1920 and margin * 1080 < y < (1 - margin) * 1080): return False
    e = np.array(cam['eyeUe']); d = np.asarray(P) - e; L = np.linalg.norm(d); h = cast(e, d, L)
    return h is None or h['dist'] > L - 3.0


MUST = {'shield point': shieldpt, 'armour hit (just off)': armour + np.array(next(h['hit']['normalUe'] for h in HITS['T'] if h['i'] == 0)) * 20,
        'stern (just off)': stern + np.array([-20.0, 0, 0]), 'shield edge': edge, 'T2': np.array(C.T2_ORIGIN_UE) + [0, 0, 130.0]}
best, near = None, []
for yaw, el, dist in itertools.product(np.radians(np.arange(100, 181, 4.0)), np.arange(0.15, 0.9, 0.05), (3100.0, 3600.0, 4200.0, 5000.0, 6000.0)):
    cam = orbit(yaw, el, dist); miss = [k for k, p in MUST.items() if not seen(cam, p)]; near.append((len(miss), round(math.degrees(yaw)), round(el, 2), dist, miss))
    if miss: continue
    xy, _ = C.project(cam, np.array(list(MUST.values())))
    score = (xy[:, 0].max() - xy[:, 0].min()) / 1920 + (xy[:, 1].max() - xy[:, 1].min()) / 1080 - 0.3 * abs(dist / 4500.0 - 1) - 0.1 * abs(el - 0.4)
    if best is None or score > best[0]: best = (score, yaw, el, dist)
if not best:
    near.sort(key=lambda t: t[0]); json.dump(near[:30], open(os.path.join(WORK, 'data', 'orbit-near.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
assert best, 'no dragged orbit sees the shield point, the armour hit, the stern, the edge and the T2 together (closest in data/orbit-near.json)'
ORB = orbit(*best[1:]); REP['orbitCamera'] = {**ORB, 'why': 'installed external orbit dragged to the starboard quarter: the shield point of S and the armour hit of T in one pose'}
CAMS = {'K1': drill_cam('K1', 'S'), 'S2': drill_cam('S2', 'S'), 'T2': drill_cam('T2', 'T'), 'S3': ORB, 'T3': ORB}
REP['cameras'] = CAMS
REP['referenceScreens'] = {k: {n: {'xy1080': C.project(CAMS[k], p)[0][0].tolist(), 'visible': bool(seen(CAMS[k], p if n != 'armourHit' else MUST['armour hit (just off)'], -1.0))}
                               for n, p in REFS.items()} for k in ('S3', 'T3')}


def streaks(b, t, which, trail=0.05, burn=2.5):
    s = samp(b, t); out = []
    rounds = BR[b]['enemy'] if which == 'enemy' else []
    if which == 'enemy':
        for rd in rounds:
            if 't0' not in rd or not -1e-6 <= t - rd['t0'] <= burn: continue
            h = next(x for x in HITS[b] if x['i'] == rd['i'])
            if h['hit'] and h['hit']['t'] <= t + 1e-9: continue
            q = next(x for x in s['enemy'] if x['i'] == rd['i'])
            if q['stopped']: continue                                              # stopped on the shield
            head = rel(s, q['p']); vrel = SS.rot(s['yaw']).T @ (np.array(rd['v']) - np.array(s['hv'])) * 100.0; age = t - rd['t0']
            out.append({'i': rd['i'], 'side': 'enemy', 'points': [(head - vrel * min(age, trail) * k / 30).tolist() for k in range(31)]})
    else:
        for e in BR[b]['ownFired']:
            age = t - e['t']
            if not 0 <= age <= burn: continue
            q = next((x for x in s['own'] if x['i'] == e['round']), None)
            if q is None: continue
            head = rel(s, q['p']); prev = samp(b, t - 0.02); q2 = next((x for x in prev['own'] if x['i'] == e['round']), None)
            if q2 is None: continue
            vrel = (head - rel(prev, q2['p'])) / 0.02
            out.append({'i': e['round'], 'side': 'own', 'points': [(head - vrel * min(age, trail) * k / 30).tolist() for k in range(31)]})
    return out


SEAT = C.cam_seated(); VIEWS = {}
for key, b in (('K1', 'S'), ('S2', 'S'), ('T2', 'T'), ('S3', 'S'), ('T3', 'T')):
    cam = CAMS[key]; s = samp(b, KEYS[key]); gp = rel(s, s['rp']); rec = {'t': s['t'], 'branch': b, 'yaw': s['yaw'], 'streaks': []}
    for st in streaks(b, KEYS[key], 'enemy') + streaks(b, KEYS[key], 'own'):
        P = np.array(st['points']); xy, z = C.project(cam, P); xs, zs = C.project(SEAT, P)
        vis = [bool(zz > 0 and seen(cam, p, -1.0)) for p, zz in zip(P, z)]
        rec['streaks'].append({'i': st['i'], 'side': st['side'], 'chase': {'xy': xy.tolist(), 'depthCm': z.tolist(), 'visible': vis}, 'seat': {'xy': xs.tolist(), 'depthCm': zs.tolist()}})
    xy, z = C.project(cam, gp); xs, zs = C.project(SEAT, gp); bearing = math.degrees(math.atan2(gp[1], gp[0]))
    rec['gp007'] = {'shipUe': gp.tolist(), 'bearingDeg': bearing, 'chase': {'xy': xy[0].tolist(), 'depthCm': float(z[0])}, 'seat': {'xy': xs[0].tolist(), 'depthCm': float(zs[0])},
                    'rangeM': s['rangeM'], 'openingMps': s['openingMps']}
    VIEWS[key] = rec
json.dump({'generator': 'sh_render.py', 'keys': KEYS, 'cameras': CAMS, 'views': VIEWS}, open(os.path.join(WORK, 'data', 'views.json'), 'w', encoding='utf-8'), indent=1, default=float)
json.dump(REP, open(os.path.join(WORK, 'data', 'hull.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
print('SH_TESTS', {b: [(h['i'], bool(h['hit']), h['hit'] and [round(v) for v in h['hit']['pointUe']], h['shieldStops']) for h in v] for b, v in HITS.items()},
      'refs', {k: [round(x) for x in v] for k, v in REFS.items()}, 'orbit yaw %.0f el %.2f dist %.0f' % (math.degrees(ORB['yawRad']), ORB['elRad'], ORB['distCm']), flush=True)
if TESTS_ONLY: sys.exit(0)


# ================================================================= 4 objects and renders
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
FXM = {k: bpy.data.materials[k] for k in ('FX_metal_hit_hit', 'FX_muzzle_own')}


def emissive(name, tex, rgb, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); add = nt.nodes.new('ShaderNodeAddShader'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); em = nt.nodes.new('ShaderNodeEmission')
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(os.path.join(TEX, tex + '.png'), check_existing=True); tx.image.alpha_mode = 'STRAIGHT'; tx.extension = 'CLIP'
    st = nt.nodes.new('ShaderNodeMath'); st.operation = 'MULTIPLY'; st.inputs[1].default_value = strength
    em.inputs['Color'].default_value = (*rgb, 1.0); nt.links.new(tx.outputs['Alpha'], st.inputs[0]); nt.links.new(st.outputs[0], em.inputs['Strength'])
    nt.links.new(tr.outputs[0], add.inputs[0]); nt.links.new(em.outputs[0], add.inputs[1]); nt.links.new(add.outputs[0], o_.inputs['Surface']); return m


SHM = {'hit': emissive('SH_shield_hit', 'T_SX_shield_hit', (0.42, 0.86, 1.0), 9.0), 'field': emissive('SH_shield_field', 'T_SX_shield_field', (0.32, 0.66, 1.0), 1.4)}


def inst(tpl, name, c, world):
    ob = bpy.data.objects.new(name, tpl.data); c.objects.link(ob); ob.matrix_world = world @ tpl.matrix_world; return ob


def turret(c, yaw, pitch):
    J = D.stow_joints(0.0, (yaw, pitch)); W = D.world(J); O2b = B(C.T2_ORIGIN_UE)
    for pid in D.ORDER:
        Rb, tb = W[pid]; m = Matrix.Identity(4)
        for i in range(3):
            for j in range(3): m[i][j] = Rb[i, j]
            m[i][3] = tb[i] + O2b[i]
        inst(TPL[pid], 'SH_T2_%s' % pid, c, m)
    Rb, tb = W['barrels']; O2 = np.array(C.T2_ORIGIN_UE)
    return {n: (O2 + (Rb @ p + tb) * C.UE, (Rb @ np.array([1.0, 0, 0])) * C.UE) for n, p in D.muzzles().items()}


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
        inst(tpl, 'SH_GP007_%s' % comp, c, root @ pose)


def card(name, effect, mat, p, xdir, eye, c, scale, frame):
    e = EF[effect]; L = e['nominalLengthCm'] * scale; Wd = e['nominalWidthCm'] * scale; pu, pv = e['pivotNormalized']
    x = np.asarray(xdir, float); x /= np.linalg.norm(x); v = np.asarray(eye) - p; n = v - x * (v @ x); n /= np.linalg.norm(n); y = np.cross(n, x)
    V = [p + x * ((u - pu) * L) + y * ((w - pv) * Wd) for u, w in ((0, 0), (1, 0), (1, 1), (0, 1))]
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(B(q)) for q in V], [], [(0, 1, 2, 3)]); me.update()
    uv = me.uv_layers.new(name='UVMap'); cols, rows = e.get('columns') or 1, e.get('rows') or 1; cx, ry = frame % cols, frame // cols
    for i, lp in enumerate(me.loops):
        u, w = ((0, 0), (1, 0), (1, 1), (0, 1))[lp.vertex_index]; uv.data[i].uv = ((cx + u) / cols, 1.0 - (ry + 1 - w) / rows)
    me.materials.append(mat); ob = bpy.data.objects.new(name, me); c.objects.link(ob); return ob


def cap(name, n, ang, mat, c, rings=10, segs=36, lift=2.0):
    """a patch of the shield sphere around direction n (from the emitter), angular radius ang deg; radial uv (texture centred)"""
    n = np.asarray(n, float) / np.linalg.norm(n); a0 = np.array([0, 0, 1.0]) if abs(n[2]) < 0.9 else np.array([1.0, 0, 0])
    t1 = np.cross(n, a0); t1 /= np.linalg.norm(t1); t2 = np.cross(n, t1); V, UV, F = [], [], []
    for i in range(rings + 1):
        a = math.radians(ang) * i / rings
        for j in range(segs):
            ph = 2 * math.pi * j / segs; d = n * math.cos(a) + (t1 * math.cos(ph) + t2 * math.sin(ph)) * math.sin(a)
            V.append(E_SH + d * (R_SH + lift)); UV.append((0.5 + 0.5 * (i / rings) * math.cos(ph), 0.5 + 0.5 * (i / rings) * math.sin(ph)))
    for i in range(rings):
        for j in range(segs):
            a0_, a1, b0, b1 = i * segs + j, i * segs + (j + 1) % segs, (i + 1) * segs + j, (i + 1) * segs + (j + 1) % segs; F.append((a0_, b0, b1, a1))
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(B(p)) for p in V], [], F); me.update(); uv = me.uv_layers.new(name='UVMap')
    for i, lp in enumerate(me.loops): uv.data[i].uv = UV[lp.vertex_index]
    me.materials.append(mat); ob = bpy.data.objects.new(name, me); c.objects.link(ob); return ob


cam = bpy.data.objects.new('CAM_SH', bpy.data.cameras.new('CAM_SH')); SC.collection.objects.link(cam); SC.camera = cam
cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36.0; cam.data.clip_start = 10.0; cam.data.clip_end = 1.0e7
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 48
SC.render.resolution_x, SC.render.resolution_y, SC.render.resolution_percentage = 1920, 1080, 100; SC.render.film_transparent = True
SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGBA'; SC.render.image_settings.color_depth = '8'
os.makedirs(os.path.join(WORK, 'renders'), exist_ok=True); REP['renders'] = {}
for key, b in (('K1', 'S'), ('S2', 'S'), ('T2', 'T'), ('S3', 'S'), ('T3', 'T')):
    cd = CAMS[key]; eye = np.array(cd['eyeUe']); s = samp(b, KEYS[key]); c = coll('SH_' + key)
    for c2 in bpy.data.collections:
        if c2.name.startswith('SH_') and c2.name != 'SH_' + key: c2.hide_render = True
    cam.location = B(eye); cam.rotation_euler = (B(cd['lookUe']) - B(eye)).to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 18.0 / math.tan(math.radians(cd['fovHDeg']) / 2)
    tr = s['turret']; mz = turret(c, tr['yaw'], tr['pitch'])
    P = rel(s, s['rp']); nose = SS.rot(s['yaw']).T @ np.array(s['nose']); ya, pi_ = SS.angles(nose); gp007(c, P, C.rot_yaw_pitch(ya, pi_))
    drawn = []
    for e in BR[b]['ownFired']:                                                  # T2 muzzle flash while a round leaves (0.06 s)
        if 0 <= s['t'] - e['t'] <= 0.06:
            p, d = mz['muzzle_l' if e['round'] % 2 == 0 else 'muzzle_r']; card('SH_%s_own_%d' % (key, e['round']), 'muzzle', FXM['FX_muzzle_own'], p, d, eye, c, 2.5, 1); drawn.append('own muzzle %d' % e['round'])
    for h in HITS[b]:
        if h['hit'] and 0 <= s['t'] - h['hit']['t'] <= 0.45:
            age = s['t'] - h['hit']['t']; n = np.array(h['hit']['normalUe']); d = np.array(h['hit']['dirUe']); refl = d - 2 * (d @ n) * n
            card('SH_%s_hit_%d' % (key, h['i']), 'metal_hit', FXM['FX_metal_hit_hit'], np.array(h['hit']['pointUe']) + n * 4, refl, eye, c, 2.6, min(15, int(age / 0.45 * 16))); drawn.append('hit %d' % h['i'])
        if h['shieldStops'] and 0 <= s['t'] - h['shield']['t'] <= 0.45:
            n = np.array(h['shield']['pointShipM']) * 100 - E_SH; cap('SH_%s_shieldhit_%d' % (key, h['i']), n, 7.5, SHM['hit'], c)
            cap('SH_%s_shieldfield_%d' % (key, h['i']), n, 9.0, SHM['field'], c, 12, 48, 0.0)            # small ripple: must not overlap the hull in view
            drawn.append('shield %d' % h['i'])
    c.hide_render = False
    SC.render.filepath = os.path.join(WORK, 'renders', key + '-chase.png'); bpy.ops.render.render(write_still=True)
    REP['renders'][key] = {'camera': cd['view'], 'drawn': drawn, 'turret': tr, 'yaw': s['yaw']}; print('SH_RENDER', key, drawn, flush=True)
REP['muzzles'] = {}
for key, b in (('S2', 'S'), ('T2', 'T')):
    s = samp(b, KEYS[key]); rd = next(r for r in BR[b]['enemy'] if r['i'] == 0)
    if 0 <= s['t'] - rd['t0'] <= 0.08:
        P = rel(s, s['rp']); nose = SS.rot(s['yaw']).T @ np.array(s['nose']); Rn = C.rot_yaw_pitch(*SS.angles(nose)); m_ = P + Rn @ np.array(C.GP007_MUZZLE[rd['muzzle']])
        xy, z = C.project(CAMS[key], m_); REP['muzzles'][key] = {'round': 0, 'xy1080': xy[0].tolist(), 'depthCm': float(z[0])}
json.dump(REP, open(os.path.join(WORK, 'data', 'hull.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
print('SH_RENDER_OK', flush=True)
