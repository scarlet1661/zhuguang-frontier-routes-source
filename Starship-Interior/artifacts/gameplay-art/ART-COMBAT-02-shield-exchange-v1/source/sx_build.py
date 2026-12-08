# ART-COMBAT-02 (Claude): greybox build of three consecutive frames on the SAME K-01, the SAME GP007-P2 and the SAME external orbit camera:
#   X1 the tail shield takes the first burst          GP007 aft-starboard, two rounds stopped on the shield cap (local hex patches)
#   X2 GP007 swings to starboard, rounds graze armour  from outside the 60 deg shield cone; sparks and scorch on the starboard flank, the T2
#                                                      dorsal turret cannot bear (the target sits below its -5 deg depression limit)
#   X3 K-01 side-slips to port, T2 gets its arc       RCS on the starboard flank, T2 fires a pair past the interceptor's nose, GP007 breaks away
# The camera is the installed external orbit (WayfarerCharacter: centre (0,0,100), FOV 52, yaw free, elevation +-1.25 rad, distance
# 2200..16000). The default yaw -.68 sits on the port bow and cannot see the starboard flank, so one player-dragged orbit is searched here
# that sees every element of all three frames (hull occlusion by BVH, inside the frame); the three frames share it.
# Frozen models only (K-01 current import, GP010 T2 parts + socket-fixed barrels, GP007-P2 LOD0, GP008 cards) - opened from the frozen
# C01 .blend and saved to a new file; the shield is a design proposal (舰载武器与防护 §三: tail emitter, cone +-60 deg, never a whole bubble).
# Hit points are measured here: the shield cap by ray-sphere intersection plus the cone test, the armour by BVH ray casts on the hull mesh.
# Everything event-like is SYNTHETIC. Writes work/data/scene.json and work/blend/SX_shield_exchange.blend.
# Usage: blender -b <frozen C01_encounter_preview.blend> --python sx_build.py -- <C01 source dir> <GP010 source dir> <游戏 root> <work dir>
import bpy, sys, os, json, math, itertools
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; C01SRC, GP10SRC, ROOT, WORK = argv[:4]
sys.path.insert(0, C01SRC); sys.path.insert(1, GP10SRC); sys.dont_write_bytecode = True
import c01_common as C
import k01d_design as D
bpy.context.preferences.filepaths.save_version = 0
SC = bpy.context.scene; M_ = np.diag([1.0, -1.0, 1.0]); B = lambda p: Vector(np.asarray(p, float) * [1, -1, 1]); U = lambda v: (np.array(v, float) * [1, -1, 1])
ASM7 = json.load(open(os.path.join(ROOT, C.PKG['GP007-P1'], 'assembly.json'), encoding='utf-8')); HINGE = ASM7['hinges']
EFF = json.load(open(os.path.join(ROOT, C.PKG['GP008-P1'], 'effects.json'), encoding='utf-8'))
EF = {e['id']: e for e in EFF['effects']} if isinstance(EFF.get('effects'), list) else EFF['effects']
TEX = os.path.join(WORK, 'textures')
for c in bpy.data.collections:                                           # the C01 shots stay in the file, out of every render here
    if c.name.startswith(('Beat_', 'FX_')):
        c.hide_render = True
ship = bpy.data.objects['K01_current_import']; dg = bpy.context.evaluated_depsgraph_get(); BVH = BVHTree.FromObject(ship, dg)
REP = {'generator': 'sx_build.py', 'beats': {}}


def hull_hit(a, d, maxd=1e6):
    d = np.asarray(d, float) / np.linalg.norm(d); h = BVH.ray_cast(B(a), B(d), maxd)
    if h[0] is None:
        return None
    return {'p': U(h[0]), 'n': U(h[1]) / np.linalg.norm(U(h[1])), 'dist': h[3]}


def rot(yaw, pitch, roll=0.0):
    cr, sr = math.cos(math.radians(roll)), math.sin(math.radians(roll))
    return C.rot_yaw_pitch(yaw, pitch) @ np.array([[1.0, 0, 0], [0, cr, -sr], [0, sr, cr]])


def look(frm, to):
    d = np.asarray(to, float) - frm; return math.degrees(math.atan2(d[1], d[0])), math.degrees(math.atan2(d[2], math.hypot(d[0], d[1])))


# ---------------------------------------------------------------- the shield (proposal): tail emitter, sphere cap +-60 deg about aft
E_SH = np.array([-1213.0, 0.0, 78.0]); R_SH = 800.0; HALF = 60.0; AFT = np.array([-1.0, 0, 0])


def shield_entry(a, d):
    d = np.asarray(d, float) / np.linalg.norm(d); oc = a - E_SH; bq = oc @ d; cq = oc @ oc - R_SH ** 2; disc = bq * bq - cq
    if disc < 0:
        return None
    t = -bq - math.sqrt(disc)
    if t <= 0:
        return None
    x = a + d * t; off = math.degrees(math.acos(np.clip(((x - E_SH) / R_SH) @ AFT, -1, 1)))
    return {'p': x, 'offAxisDeg': off, 't': t, 'inCone': off <= HALF}


O2 = np.array(C.T2_ORIGIN_UE); PIV = O2 + np.array(C.CARRIER_PIVOT_LOCAL)
muz = lambda P, R: {n: P + R @ np.array(v) for n, v in C.GP007_MUZZLE.items()}

# ================================================================= phase 1: geometry of the three frames (no objects yet)
# X1: GP007 aft-starboard, nose on the stern; two rounds meet the shield cap inside the cone
P1 = np.array([-3300.0, 1700.0, 520.0]); AIM1 = [np.array([-1243.0, 140.0, 130.0]), np.array([-1243.0, -60.0, 50.0])]
y1, p1 = look(P1, (AIM1[0] + AIM1[1]) / 2); R1 = rot(y1, p1); MZ1 = muz(P1, R1)
X1 = []
for mn, A in zip(('muzzle_l', 'muzzle_r'), AIM1):
    s = shield_entry(MZ1[mn], A - MZ1[mn]); assert s and s['inCone'], ('X1 round must meet the shield cap', s); X1.append((mn, A, s))
# X2: GP007 low on the starboard beam; grazing candidates on the starboard flank, from outside the shield cone
P2 = np.array([-500.0, 2350.0, -60.0]); GR = []
for x in range(-1150, -150, 40):
    for z in range(-40, 400, 15):
        s0 = hull_hit(np.array([x, 1500.0, z]), np.array([0, -1.0, 0]))
        if s0 is None or s0['p'][1] < 150:
            continue
        a = P2 + rot(*look(P2, s0['p'])) @ np.array(C.GP007_MUZZLE['muzzle_r']); d = s0['p'] - a; h = hull_hit(a, d)
        if h is None or np.linalg.norm(h['p'] - s0['p']) > 6:
            continue
        dd = d / np.linalg.norm(d); graze = math.degrees(math.asin(min(1, abs(dd @ h['n'])))); sh = shield_entry(a, d)
        if 8 <= graze <= 25 and not (sh and sh['inCone'] and sh['t'] < np.linalg.norm(d)):
            GR.append({'graze': graze, 'x': x, 'z': z, 'p': h['p'], 'n': h['n']})
assert len(GR) >= 2, 'no grazing point on the starboard flank'
t2y, t2e = look(PIV, P2)
# X3: the ship slid ~19 m to port, so the chaser sits 19 m further to starboard, turning away; T2 leads it inside its arc
SLIP = 1250.0; P3 = np.array([-900.0, 2350.0 + SLIP, 200.0]); away = np.array([-0.35, 0.94, 0.08]); y3, p3 = look(P3, P3 + away); R3 = rot(y3, p3, -42.0)
F3 = R3 @ np.array([1.0, 0, 0]); LEAD = P3 + F3 * 520.0 + np.array([0, 0, 60.0]); t3y, t3e = look(PIV, LEAD)
assert C.LIMITS['elevation'][0] <= t3e <= C.LIMITS['elevation'][1] and t2e < C.LIMITS['elevation'][0], ('arc', t2e, t3e)
RCS = {}
for k, (x, z) in {'fwd': (520.0, 170.0), 'aft': (-760.0, 150.0)}.items():   # side-slip to port: starboard RCS fire outward (+Y)
    RCS[k] = hull_hit(np.array([x, 1500.0, z]), np.array([0, -1.0, 0]))['p'] + np.array([0, 25.0, 0])


# ================================================================= camera: one reachable external orbit that sees all of it
def orbit(yaw, el, dist):
    c = np.array(C.ORBIT['centre']); d = np.array([math.cos(yaw) * math.cos(el), math.sin(yaw) * math.cos(el), math.sin(el)])
    return {'view': 'external', 'eyeUe': (c + d * dist).tolist(), 'lookUe': c.tolist(), 'fovHDeg': C.ORBIT['fovHDeg'], 'roll': 0.0}


def seen(cam, P, margin=0.05):
    xy, z = C.project(cam, np.atleast_2d(P)); W, H = 1920, 1080; x, y = xy[0]
    if z[0] <= 0 or not (margin * W < x < (1 - margin) * W and margin * H < y < (1 - margin) * H):
        return False
    e = np.array(cam['eyeUe']); d = np.asarray(P) - e; L = np.linalg.norm(d); h = hull_hit(e, d, L)
    return h is None or h['dist'] > L - 3.0


MUST = {'X1 gp007': P1, 'X1 shield hit 1': X1[0][2]['p'], 'X1 shield hit 2': X1[1][2]['p'], 'X2 gp007': P2, 'X3 gp007': P3, 'X3 lead': LEAD,
        'T2 turret': PIV + np.array([0, 0, 30.0]), 'RCS aft': RCS['aft']}          # the forward RCS may sit behind the bow; the aft one must read
best = None; near = []
for yaw, el, dist in itertools.product(np.radians(np.arange(-180, 180, 5.0)), np.arange(0.12, 1.16, 0.07), (3100.0, 3500.0, 3900.0, 4400.0, 5000.0, 5600.0)):
    cam = orbit(yaw, el, dist); miss = [k for k, p in MUST.items() if not seen(cam, p)]
    nvis = int(sum(bool(seen(cam, g['p'], 0.08)) for g in GR[::3]))
    near.append((len(miss) - min(nvis, 2), int(round(math.degrees(yaw))), float(round(el, 2)), float(dist), miss, nvis))
    if miss:
        continue
    vis = [g for g in GR if seen(cam, g['p'], 0.08)]
    pair = next(((a, b) for a, b in itertools.combinations(sorted(vis, key=lambda g: abs(g['graze'] - 14)), 2) if abs(a['x'] - b['x']) >= 160), None)
    if pair is None:
        continue
    xy, _ = C.project(cam, np.array(list(MUST.values()) + [pair[0]['p'], pair[1]['p']]))
    spread = (xy[:, 0].max() - xy[:, 0].min()) / 1920 + (xy[:, 1].max() - xy[:, 1].min()) / 1080   # use the frame
    score = spread - 0.35 * (dist / 3100.0 - 1) - 0.1 * abs(el - 0.36)            # closer reads better: the ship should fill the frame
    if best is None or score > best[0]:
        best = (score, float(yaw), float(el), float(dist), pair)
if not best:
    near.sort(key=lambda t: t[0]); json.dump(near[:40], open(os.path.join(WORK, 'camera-near.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
assert best, 'no reachable orbit sees all three frames (closest in camera-near.json)'
_, YAW, EL, DIST, PAIR = best; CAMD = orbit(YAW, EL, DIST); EYE = B(CAMD['eyeUe'])
REP['camera'] = {'kind': 'installed external orbit, player-dragged (yaw free, elevation clamp +-1.25 rad, distance 2200..16000)', 'yawRad': YAW, 'elevationRad': EL,
                 'distanceCm': DIST, 'centreUe': C.ORBIT['centre'], 'fovHDeg': C.ORBIT['fovHDeg'], 'eyeUe': CAMD['eyeUe'], 'default': C.ORBIT,
                 'whyNotDefault': 'the default yaw -.68 sits on the port bow; the starboard flank faces away from it, so the X2 grazes cannot be seen there',
                 'mustSee': sorted(MUST)}


def visible(p):
    return seen(CAMD, p, 0.0)


# ================================================================= phase 2: objects
def coll(name, hide=False):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in SC.collection.children:
        SC.collection.children.link(c)
    c.hide_render = hide; return c


def mat_B(R_ue, t_ue):
    R = M_ @ np.asarray(R_ue) @ M_; t = M_ @ np.asarray(t_ue, float); m = Matrix.Identity(4)
    for i in range(3):
        for j in range(3):
            m[i][j] = R[i, j]
        m[i][3] = t[i]
    return m


def hexrgb(h):
    h = h.lstrip('#'); return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def emissive(name, tex, rgb, strength):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); add = nt.nodes.new('ShaderNodeAddShader'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); em = nt.nodes.new('ShaderNodeEmission')
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(os.path.join(TEX, tex + '.png'), check_existing=True); tx.image.alpha_mode = 'STRAIGHT'; tx.extension = 'CLIP'
    st = nt.nodes.new('ShaderNodeMath'); st.operation = 'MULTIPLY'; st.inputs[1].default_value = strength
    em.inputs['Color'].default_value = (*rgb, 1.0); nt.links.new(tx.outputs['Alpha'], st.inputs[0]); nt.links.new(st.outputs[0], em.inputs['Strength'])
    nt.links.new(tr.outputs[0], add.inputs[0]); nt.links.new(em.outputs[0], add.inputs[1]); nt.links.new(add.outputs[0], o_.inputs['Surface']); m['sx_tex'] = tex
    return m


def scorch_mat():
    m = bpy.data.materials.get('SX_scorch')
    if m:
        return m
    m = bpy.data.materials.new('SX_scorch'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    o_ = nt.nodes.new('ShaderNodeOutputMaterial'); mix = nt.nodes.new('ShaderNodeMixShader'); tr = nt.nodes.new('ShaderNodeBsdfTransparent'); pb = nt.nodes.new('ShaderNodeBsdfPrincipled')
    pb.inputs['Base Color'].default_value = (0.025, 0.022, 0.02, 1); pb.inputs['Roughness'].default_value = 0.95
    tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(os.path.join(TEX, 'T_SX_scorch.png'), check_existing=True); tx.extension = 'CLIP'
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = 0.9
    nt.links.new(tx.outputs['Alpha'], mul.inputs[0]); nt.links.new(mul.outputs[0], mix.inputs['Fac']); nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(pb.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], o_.inputs['Surface']); m['sx_tex'] = 'T_SX_scorch'; return m


CYAN, AMBER = (0.42, 0.86, 1.0), (1.0, 0.56, 0.16)
MAT = {'shield_hit': emissive('SX_shield_hit', 'T_SX_shield_hit', CYAN, 9.0), 'shield_static': emissive('SX_shield_static', 'T_SX_shield_static', CYAN, 2.2),
       'shield_field': emissive('SX_shield_field', 'T_SX_shield_field', (0.32, 0.66, 1.0), 1.4), 'armor_static': emissive('SX_armor_static', 'T_SX_armor_static', AMBER, 2.6),
       'trail_enemy': emissive('SX_trail_enemy', 'T_SX_trail', hexrgb(C.TINT['enemy']), 2.4), 'trail_own': emissive('SX_trail_own', 'T_SX_trail', hexrgb(C.TINT['own']), 2.4),
       'scorch': scorch_mat()}
FXS = {'muzzle': 2.5, 'tracer': 2.5, 'metal_hit': 2.2, 'trail': 45.0, 'ricochet': 35.0, 'rcs': 0.8}   # presentation scale (C01-I03: GP008 reads small at chase range; runtime decides)
REP['presentationScale'] = FXS
FXM = {k: bpy.data.materials[k] for k in ('FX_metal_hit_hit', 'FX_muzzle_enemy', 'FX_muzzle_own', 'FX_thrust_thrust', 'FX_tracer_enemy', 'FX_tracer_own')}


def obj(name, verts_ue, faces, uvs, mat, c, cat):
    me = bpy.data.meshes.new(name); me.from_pydata([tuple(B(p)) for p in verts_ue], [], faces); me.update()
    uv = me.uv_layers.new(name='UVMap')
    for i, lp in enumerate(me.loops):
        uv.data[i].uv = uvs[lp.vertex_index]
    me.materials.append(mat); ob = bpy.data.objects.new(name, me); c.objects.link(ob); ob['sx_cat'] = cat; return ob


def ortho(n):
    n = np.asarray(n, float) / np.linalg.norm(n); a = np.array([0, 0, 1.0]) if abs(n[2]) < 0.9 else np.array([1.0, 0, 0])
    t1 = np.cross(n, a); t1 /= np.linalg.norm(t1); return n, t1, np.cross(n, t1)


def cap(name, centre, radius, n, ang, mat, c, cat, rings=10, segs=36, lift=0.0):
    """a patch of the sphere (centre, radius) around direction n, angular radius ang (deg); uv radial so the texture is centred"""
    n, t1, t2 = ortho(n); V, UV, F = [], [], []
    for i in range(rings + 1):
        a = math.radians(ang) * i / rings
        for j in range(segs):
            ph = 2 * math.pi * j / segs; d = n * math.cos(a) + (t1 * math.cos(ph) + t2 * math.sin(ph)) * math.sin(a)
            V.append(np.asarray(centre) + d * (radius + lift)); UV.append((0.5 + 0.5 * (i / rings) * math.cos(ph), 0.5 + 0.5 * (i / rings) * math.sin(ph)))
    for i in range(rings):
        for j in range(segs):
            a0, a1, b0, b1 = i * segs + j, i * segs + (j + 1) % segs, (i + 1) * segs + j, (i + 1) * segs + (j + 1) % segs
            F.append((a0, b0, b1, a1))
    return obj(name, V, F, UV, mat, c, cat)


def quad(name, centre, xdir, ydir, L, W, mat, c, cat, pivot=(0.5, 0.5)):
    x = np.asarray(xdir, float); x /= np.linalg.norm(x); y = np.asarray(ydir, float); y /= np.linalg.norm(y); pu, pv = pivot
    us, vs = (0, 1, 1, 0), (0, 0, 1, 1); V = [np.asarray(centre) + x * ((u - pu) * L) + y * ((v - pv) * W) for u, v in zip(us, vs)]
    return obj(name, V, [(0, 1, 2, 3)], list(zip(us, vs)), mat, c, cat)


def facing(p, xdir):
    """the card plane contains xdir and faces the camera (rotation about xdir) - the GP008 card rule of C01"""
    x = np.asarray(xdir, float); x /= np.linalg.norm(x); v = U(EYE) - p; n = v - x * (v @ x); n /= np.linalg.norm(n); return np.cross(n, x)


def gp008(name, effect, mat, p, xdir, c, cat, scale=1.0, frame=None):
    e = EF[effect]; L = e['nominalLengthCm'] * scale; W = e['nominalWidthCm'] * scale; pu, pv = e['pivotNormalized']; y = facing(np.asarray(p, float), xdir)
    ob = quad(name, p, xdir, y, L, W, mat, c, cat, (pu, pv)); cols, rows = e.get('columns') or 1, e.get('rows') or 1
    if frame is not None:
        cx, ry = frame % cols, frame // cols; uv = ob.data.uv_layers[0]
        for i, lp in enumerate(ob.data.loops):
            u, v = (0, 1, 1, 0)[lp.vertex_index], (0, 0, 1, 1)[lp.vertex_index]; uv.data[i].uv = ((cx + u) / cols, 1.0 - (ry + 1 - v) / rows)
    return ob


def trail(name, a, b, width, mat, c, cat):
    a, b = np.asarray(a, float), np.asarray(b, float); x = b - a
    return quad(name, a, x, facing((a + b) / 2, x), np.linalg.norm(x), width, mat, c, cat, (0.0, 0.5))


TPL = {pid: next(o for o in bpy.data.objects if o.name.startswith('SM_K01Def_%s' % pid) and o.type == 'MESH') for pid in D.ORDER}
GP7 = {comp: bpy.data.objects['SM_GP007_%s_LOD0' % comp] for comp in ASM7['components']}


def inst(tpl, name, c, world, cat):
    ob = bpy.data.objects.new(name, tpl.data); c.objects.link(ob); ob.matrix_world = world @ tpl.matrix_world; ob['sx_cat'] = cat; return ob


def turret(bid, c, aim, S=0.0):
    J = D.stow_joints(S, aim); W = D.world(J); O2b = B(O2)
    for pid in D.ORDER:
        Rb, tb = W[pid]; m = Matrix.Identity(4)
        for i in range(3):
            for j in range(3):
                m[i][j] = Rb[i, j]
            m[i][3] = tb[i] + O2b[i]
        inst(TPL[pid], 'K01Def_SX_%s_%s' % (pid, bid), c, m, 'turret')
    Rb, tb = W['barrels']
    return J, {n: {'p': O2 + (Rb @ p + tb) * C.UE, 'dir': (Rb @ np.array([1.0, 0, 0])) * C.UE} for n, p in D.muzzles().items()}


def gp007(bid, c, P, R):
    root = mat_B(R, P)
    for comp, tpl in GP7.items():
        pose = Matrix.Identity(4)
        if comp in HINGE:                                                  # weapons deployed (P1 hinge data, as C01)
            h = HINGE[comp]; hb = Vector(np.array(h['pointCm']) * [1, -1, 1])
            if h['type'] == 'revolute':
                sign = 1.0 if comp.endswith('_l') else -1.0; pose = Matrix.Translation(hb) @ Matrix.Rotation(math.radians(90.0 * sign), 4, 'X') @ Matrix.Translation(-hb)
            else:
                pose = Matrix.Translation(Vector((h['rangeCm'][1], 0.0, 0.0)))
        inst(tpl, 'GP007_SX_%s_%s' % (comp, bid), c, root @ pose, 'gp007')
    return {n: P + R @ np.array(v) for n, v in C.GP007_THRUST.items()}


def bearing(P):
    d = np.asarray(P) - np.array(C.ORBIT['centre']); return {'rangeM': float(np.linalg.norm(d) / 100), 'azDeg': float(math.degrees(math.atan2(d[1], d[0]))),
                                                          'elDeg': float(math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))))}


def fxcolls(bid):
    return coll('SXFX_%s_both' % bid, True), coll('SXFX_%s_std' % bid, True), coll('SXFX_%s_red' % bid, True)


def muzzle_flash(bid, c, mz, fwd, mat, cat):
    for n, p in mz.items():
        gp008('sx_%s_muzzle_%s_%s' % (bid, cat, n), 'muzzle', mat, p, fwd, c, cat, FXS['muzzle'], frame=1)


def thrust(bid, c, pts, xdir, scale, k):
    for n, p in pts.items():
        gp008('sx_%s_thrust_%s_%s' % (bid, k, n), 'thrust', FXM['FX_thrust_thrust'], p, xdir, c, 'thrust', scale, frame=2)


ccam = coll('SX_camera'); cam = bpy.data.objects.new('CAM_SX', bpy.data.cameras.new('CAM_SX')); ccam.objects.link(cam)
look_b = B(CAMD['lookUe']); cam.location = EYE; cam.rotation_euler = (look_b - EYE).to_track_quat('-Z', 'Y').to_euler()
cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36.0; cam.data.lens = 18.0 / math.tan(math.radians(C.ORBIT['fovHDeg']) / 2); cam.data.clip_start = 10.0; cam.data.clip_end = 200000.0
SC.camera = cam

# X1
bid = 'X1'; cb = coll('SX_X1 尾盾挡住第一轮点射', True); cboth, cstd, cred = fxcolls(bid)
TH1 = gp007(bid, cb, P1, R1); J1, _ = turret(bid, cb, (0.0, 0.0), S=1.0); F1 = R1 @ np.array([1.0, 0, 0])
muzzle_flash(bid, cstd, MZ1, F1, FXM['FX_muzzle_enemy'], 'enemyfire'); thrust(bid, cboth, {'main': TH1['thrust_main']}, -F1, 0.8, 'gp007')
shots = []
for i, (mn, A, s) in enumerate(X1):
    a = MZ1[mn]; d = A - a; dd = d / np.linalg.norm(d); n = (s['p'] - E_SH) / R_SH
    cap('sx_X1_shieldhit_%d' % i, E_SH, R_SH, n, 7.5, MAT['shield_hit'], cstd, 'shield', lift=2.0)
    cap('sx_X1_shieldstatic_%d' % i, E_SH, R_SH, n, 5.0, MAT['shield_static'], cred, 'shield', lift=2.0)
    cap('sx_X1_shieldfield_%d' % i, E_SH, R_SH, n, 20.0, MAT['shield_field'], cboth, 'shieldfield', rings=16, segs=48)
    trail('sx_X1_trail_%d' % i, a + dd * 300, s['p'], FXS['trail'], MAT['trail_enemy'], cboth, 'enemyfire')
    gp008('sx_X1_tracer_%d' % i, 'tracer', FXM['FX_tracer_enemy'], s['p'] - dd * 60, dd, cboth, 'enemyfire', FXS['tracer'])
    hh = hull_hit(s['p'], E_SH - s['p'])
    shots.append({'round': i + 1, 'from': mn, 'muzzleUe': a.tolist(), 'aimUe': A.tolist(), 'result': 'shieldDeflected', 'pointUe': s['p'].tolist(), 'offAxisDeg': s['offAxisDeg'],
                  'standoffFromHullCm': float(hh['dist']) if hh else None, 'visibleFromCamera': visible(s['p'])})
REP['beats'][bid] = {'zh': '尾盾挡住第一轮点射', 'gp007': {'positionUe': P1.tolist(), 'yawDeg': y1, 'pitchDeg': p1, 'rollDeg': 0.0, **bearing(P1)},
                     'turret': {'phase': 'stowed', 'joints': J1}, 'shots': shots, 'kestrel': 'holding course, shield axis on the chaser'}
# X2
bid = 'X2'; cb = coll('SX_X2 敌艇绕到右侧擦过舷甲', True); cboth, cstd, cred = fxcolls(bid)
AIMC = (PAIR[0]['p'] + PAIR[1]['p']) / 2; y2, p2 = look(P2, AIMC); R2 = rot(y2, p2); MZ2 = muz(P2, R2); TH2 = gp007(bid, cb, P2, R2); F2 = R2 @ np.array([1.0, 0, 0])
muzzle_flash(bid, cstd, MZ2, F2, FXM['FX_muzzle_enemy'], 'enemyfire'); thrust(bid, cboth, {'main': TH2['thrust_main']}, -F2, 0.8, 'gp007')
J2, _ = turret(bid, cb, (t2y, C.LIMITS['elevation'][0]), S=0.0)
shots = []
for i, (g, mn) in enumerate(zip(PAIR, ('muzzle_r', 'muzzle_l'))):
    a = MZ2[mn]; d = g['p'] - a; h = hull_hit(a, d); dd = d / np.linalg.norm(d); n = h['n']; refl = dd - 2 * (dd @ n) * n
    tang = dd - (dd @ n) * n; tang /= np.linalg.norm(tang); side = np.cross(n, tang); graze = math.degrees(math.asin(min(1, abs(dd @ n))))
    trail('sx_X2_trail_%d' % i, a + dd * 300, h['p'], FXS['trail'], MAT['trail_enemy'], cboth, 'enemyfire')
    gp008('sx_X2_tracer_%d' % i, 'tracer', FXM['FX_tracer_enemy'], h['p'] - dd * 60, dd, cboth, 'enemyfire', FXS['tracer'])
    trail('sx_X2_ricochet_%d' % i, h['p'] + refl * 40, h['p'] + refl * 900, FXS['ricochet'], MAT['trail_enemy'], cboth, 'enemyfire')
    quad('sx_X2_scorch_%d' % i, h['p'] + n * 1.5 - tang * 20, tang, side, 170.0, 60.0, MAT['scorch'], cboth, 'scorch', (0.0, 0.5))
    gp008('sx_X2_sparks_%d' % i, 'metal_hit', FXM['FX_metal_hit_hit'], h['p'] + n * 4, refl, cstd, 'armor', FXS['metal_hit'], frame=1)
    quad('sx_X2_armorstatic_%d' % i, h['p'] + n * 2.5, tang, side, 70.0, 70.0, MAT['armor_static'], cred, 'armor')
    se = shield_entry(a, d)
    shots.append({'round': i + 1, 'from': mn, 'muzzleUe': a.tolist(), 'result': 'armorGraze', 'pointUe': h['p'].tolist(), 'normalUe': n.tolist(), 'grazeDeg': graze,
                  'plate': 'starboard flank (右货舱)', 'shieldOffAxisDeg': se['offAxisDeg'] if se else None, 'visibleFromCamera': visible(h['p'])})
REP['beats'][bid] = {'zh': '敌艇绕到右侧，炮弹擦过舷甲', 'gp007': {'positionUe': P2.tolist(), 'yawDeg': y2, 'pitchDeg': p2, 'rollDeg': 0.0, **bearing(P2)},
                     'turret': {'phase': 'ready', 'joints': J2, 'aimNeededDeg': [t2y, t2e], 'heldAtLimitDeg': C.LIMITS['elevation'][0], 'canBear': False},
                     'shots': shots, 'kestrel': 'holding course; the chaser is outside the shield cone and below the dorsal turret arc'}
# X3
bid = 'X3'; cb = coll('SX_X3 红隼侧滑背炮开火敌艇转开', True); cboth, cstd, cred = fxcolls(bid)
TH3 = gp007(bid, cb, P3, R3); thrust(bid, cboth, {'main': TH3['thrust_main']}, -F3, 1.25, 'gp007')
J3, T3 = turret(bid, cb, (t3y, t3e), S=0.0)
muzzle_flash(bid, cstd, {k: v['p'] for k, v in T3.items()}, T3['muzzle_l']['dir'], FXM['FX_muzzle_own'], 'ownfire')
shots = []
for i, (mn, m) in enumerate(T3.items()):
    a = m['p']; dd = (LEAD - a) / np.linalg.norm(LEAD - a); end = LEAD + dd * 1400
    trail('sx_X3_trail_%d' % i, a + dd * 120, end, FXS['trail'], MAT['trail_own'], cboth, 'ownfire')
    gp008('sx_X3_tracer_%d' % i, 'tracer', FXM['FX_tracer_own'], LEAD + dd * (300 + 260 * i), dd, cboth, 'ownfire', FXS['tracer'])
    shots.append({'round': i + 1, 'from': mn, 'muzzleUe': a.tolist(), 'leadUe': LEAD.tolist(), 'result': 'nearMiss', 'missDistanceCm': float(np.linalg.norm(np.cross(P3 - a, dd)))})
thrust(bid, cboth, RCS, np.array([0, 1.0, 0]), FXS['rcs'], 'rcs')
REP['beats'][bid] = {'zh': '红隼侧滑让出背炮射界，迫使敌艇转开', 'gp007': {'positionUe': P3.tolist(), 'yawDeg': y3, 'pitchDeg': p3, 'rollDeg': -42.0, **bearing(P3)},
                     'turret': {'phase': 'firing', 'joints': J3, 'aimDeg': [t3y, t3e], 'canBear': True}, 'shots': shots,
                     'kestrel': {'sideSlipToPortCm': SLIP, 'rcsUe': {k: v.tolist() for k, v in RCS.items()}}, 'gp007Fire': 'interrupted (no rounds this frame)'}
for b in ('X1', 'X2', 'X3'):
    REP['beats'][b]['gp007']['visibleFromCamera'] = visible(np.array(REP['beats'][b]['gp007']['positionUe']))
REP['shield'] = {'emitterUe': E_SH.tolist(), 'radiusCm': R_SH, 'halfAngleDeg': HALF, 'axis': 'aft (-X)', 'status': 'proposal (舰载武器与防护 §三)'}
REP['grazeCandidates'] = len(GR)
os.makedirs(os.path.join(WORK, 'blend'), exist_ok=True); os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
json.dump(REP, open(os.path.join(WORK, 'data', 'scene.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, 'blend', 'SX_shield_exchange.blend'), compress=True, relative_remap=True)
print('SX_BUILD_OK', 'camera yaw %.1f el %.2f dist %.0f' % (math.degrees(YAW), EL, DIST), {b: [s['result'] for s in v['shots']] for b, v in REP['beats'].items()}, flush=True)
