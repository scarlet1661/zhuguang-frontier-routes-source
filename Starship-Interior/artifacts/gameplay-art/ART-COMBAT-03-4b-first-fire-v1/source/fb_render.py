# ART-COMBAT-03 (Claude): hull tests and the GP007 layer of the 4B seat keyframes, from fb_sim.py's sim.json, in the frozen C01 scene.
#   1 hull: every 0.1 s of both branches, the line from the K-01 T2 pivot to the GP007 is cast against the frozen K-01 hull (BVH); with the
#     mechanical limits this gives the fire-control reason (HullOcclusion / OutOfArc / clear). Both muzzles of the socket-fixed T2, posed at
#     the clamped aim (k01d_design), are cast too. The enemy rounds of branch A and the own rounds of branch B are cast along their
#     ship-relative paths: hull hit point or miss.
#   2 GP007 layer: the approved GP007-P2 LOD0 parts (weapons deployed, C01 hinge data) at the simulated pose in the K-01 frame, seen from
#     the installed seat camera (eye (725, 0, 187) cm, FOV 76, looking +X), film transparent; the K-01 and every C01 shot hidden; a
#     viewer-side sun so the 3-7 px contact reads as the grey dash of the MAIN318 capture. While the GP007 burns away (P4) the screen line of
#     its main-drive plume (GP008 thrust card length x presentation scale 12; the card itself is ~2 px at 2.2 km) is written for
#     fb_compose.py, which draws every emissive cue in 2D (straight-alpha PNG cannot carry additive light).
# Frozen sources are opened read-only; nothing is saved over them. Writes work/data/hull.json and work/renders/<key>.png.
# Usage: blender -b <frozen C01_encounter_preview.blend> --python fb_render.py -- <C01 source dir> <GP010 source dir> <游戏 root> <work dir>
import bpy, sys, os, json, math
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; C01SRC, GP10SRC, ROOT, WORK = argv[:4]
sys.path.insert(0, C01SRC); sys.path.insert(1, GP10SRC); sys.path.insert(2, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import c01_common as C
import k01d_design as D
import fb_sim as FS
SIM = json.load(open(os.path.join(WORK, 'data', 'sim.json'), encoding='utf-8')); KEYS = SIM['keys']
SC = bpy.context.scene; M_ = np.diag([1.0, -1.0, 1.0]); B = lambda p: Vector(np.asarray(p, float) * [1, -1, 1]); U = lambda v: np.array(v, float) * [1, -1, 1]
ASM7 = json.load(open(os.path.join(ROOT, C.PKG['GP007-P1'], 'assembly.json'), encoding='utf-8')); HINGE = ASM7['hinges']
EFF = json.load(open(os.path.join(ROOT, C.PKG['GP008-P1'], 'effects.json'), encoding='utf-8')); EF = EFF['effects']
ship = bpy.data.objects['K01_current_import']; BVH = BVHTree.FromObject(ship, bpy.context.evaluated_depsgraph_get())
O2 = np.array(C.T2_ORIGIN_UE); PIV = O2 + np.array(C.CARRIER_PIVOT_LOCAL)
REP = {'generator': 'fb_render.py', 'keys': KEYS}


def cast(a_cm, d, maxd=1e7):
    d = np.asarray(d, float); d = d / np.linalg.norm(d); h = BVH.ray_cast(B(a_cm), B(d), maxd)
    return None if h[0] is None else {'pUe': U(h[0]).tolist(), 'nUe': U(h[1]).tolist(), 'distCm': h[3]}


def muzzles(yaw, el):
    J = D.stow_joints(0.0, (yaw, el)); W = D.world(J); Rb, tb = W['barrels']
    return {n: O2 + (Rb @ p + tb) * C.UE for n, p in D.muzzles().items()}


# ================================================================= 1 hull tests
fire = {}
for b, br in SIM['branches'].items():
    rows = []
    for s in br['samples'][4::5]:
        R = FS.rot(s['yaw'], s['pitch']); tgt = (R.T @ (np.array(s['rp']) - s['hp'])) * 100.0
        d = tgt - PIV; dist = np.linalg.norm(d); h = cast(PIV, d, dist)
        yaw, el = FS.angles(d); within = C.LIMITS['yaw'][0] <= yaw <= C.LIMITS['yaw'][1] and C.LIMITS['elevation'][0] <= el <= C.LIMITS['elevation'][1]
        cy, ce = min(max(yaw, C.LIMITS['yaw'][0]), C.LIMITS['yaw'][1]), min(max(el, C.LIMITS['elevation'][0]), C.LIMITS['elevation'][1])
        mz = {n: cast(p, tgt - p, np.linalg.norm(tgt - p)) is not None for n, p in muzzles(cy, ce).items()}
        reason = 'HullOcclusion' if h is not None else ('OutOfArc' if not within else ('MuzzleBlocked' if any(mz.values()) else None))
        rows.append({'t': s['t'], 'aimDeg': [yaw, el], 'pivotRayHitsHull': h is not None, 'hullHitUe': h['pUe'] if h else None, 'withinLimits': within,
                     'muzzleRaysBlocked': mz, 'reason': reason, 'simEnvelope': s['inEnvelope']})
    fire[b] = rows
REP['fireControl'] = fire
REP['ownRounds'] = []
sB = SIM['branches']['B']
for rd in sB['rounds']:
    s = FS.at(sB, rd['t0']); R = FS.rot(s['yaw'], s['pitch'])
    rel_p = (R.T @ (np.array(rd['p0']) - s['hp'])) * 100.0; rel_v = R.T @ (np.array(rd['v']) - s['hv'])
    REP['ownRounds'].append({'i': rd['i'], 'muzzle': rd['muzzle'], 'launchShipUe': rel_p.tolist(), 'hitsOwnHull': cast(rel_p, rel_v) is not None, 'closestToGp007M': rd['closestM']})
REP['enemyRounds'] = []
sA = SIM['branches']['A']
for rd in sA['enemyRounds']:
    s = FS.at(sA, rd['t0']); R = FS.rot(s['yaw'], s['pitch'])
    rel_p = (R.T @ (np.array(rd['p0']) - s['hp'])) * 100.0; rel_v = R.T @ (np.array(rd['v']) - s['hv']); h = cast(rel_p, rel_v)
    u = rel_v / np.linalg.norm(rel_v); w = -rel_p; closest = float(np.linalg.norm(w - u * (w @ u))) / 100.0       # to the ship origin, m
    REP['enemyRounds'].append({'i': rd['i'], 'muzzle': rd['muzzle'], 'tFire': rd['tFire'], 'hull': h, 'closestToShipOriginM': closest,
                               'aabbHitShipM': rd.get('aabbHitShip')})
# ================================================================= 2 GP007 layer
for c in bpy.data.collections:
    c.hide_render = True
for o in bpy.data.objects:
    if o.type != 'LIGHT':
        o.hide_render = True
col = bpy.data.collections.new('FB_layer'); SC.collection.children.link(col)
GP7 = {comp: bpy.data.objects['SM_GP007_%s_LOD0' % comp] for comp in ASM7['components']}


def mat_B(R_ue, t_ue):
    R = M_ @ np.asarray(R_ue) @ M_; t = M_ @ np.asarray(t_ue, float); m = Matrix.Identity(4)
    for i in range(3):
        for j in range(3):
            m[i][j] = R[i, j]
        m[i][3] = t[i]
    return m


def gp007(key, P, Rn):
    root = mat_B(Rn, P); obs = []
    for comp, tpl in GP7.items():
        pose = Matrix.Identity(4)
        if comp in HINGE:
            h = HINGE[comp]; hb = Vector(np.array(h['pointCm']) * [1, -1, 1])
            if h['type'] == 'revolute':
                sign = 1.0 if comp.endswith('_l') else -1.0; pose = Matrix.Translation(hb) @ Matrix.Rotation(math.radians(90.0 * sign), 4, 'X') @ Matrix.Translation(-hb)
            else:
                pose = Matrix.Translation(Vector((h['rangeCm'][1], 0.0, 0.0)))
        ob = bpy.data.objects.new('FB_GP007_%s_%s' % (comp, key), tpl.data); col.objects.link(ob); ob.matrix_world = root @ pose @ tpl.matrix_world
        ob.hide_render = False; obs.append(ob)
    return obs


EYE = np.array(C.SEAT['actorUe']) + [0, 0, C.SEAT['eyeOffsetCm']]
THRUST_SCALE = 12.0; REP['presentation'] = {'thrustCardScale': THRUST_SCALE, 'thrustCardLengthCm': EF['thrust']['nominalLengthCm'], 'viewerSideSun': 4.0}


sun = bpy.data.objects.new('FB_sun', bpy.data.lights.new('FB_sun', 'SUN')); col.objects.link(sun)   # viewer-side key light: the contact reads as
sun.data.energy = 4.0; sun.rotation_euler = Vector((1.0, 0.25, -0.35)).to_track_quat('-Z', 'Y').to_euler()   # the grey dash of the MAIN318 capture
cam = bpy.data.objects.new('CAM_FB_seat', bpy.data.cameras.new('CAM_FB_seat')); col.objects.link(cam)
cam.location = B(EYE); cam.rotation_euler = Vector((1.0, 0.0, 0.0)).to_track_quat('-Z', 'Y').to_euler()
cam.data.sensor_fit = 'HORIZONTAL'; cam.data.sensor_width = 36.0; cam.data.lens = 18.0 / math.tan(math.radians(C.SEAT['fovHDeg']) / 2)
cam.data.clip_start = 10.0; cam.data.clip_end = 1.0e7; SC.camera = cam
SC.render.engine = 'CYCLES'; SC.cycles.device = 'CPU'; SC.cycles.samples = 64; SC.cycles.use_denoising = False
SC.render.film_transparent = True; SC.render.resolution_x, SC.render.resolution_y, SC.render.resolution_percentage = 1920, 1080, 100
SC.render.image_settings.file_format = 'PNG'; SC.render.image_settings.color_mode = 'RGBA'; SC.render.image_settings.color_depth = '16'
os.makedirs(os.path.join(WORK, 'renders'), exist_ok=True)
REP['gp007'] = {}
for key in ('B1', 'B2', 'B3', 'B4'):
    s = FS.at(sB, KEYS[key]); R = FS.rot(s['yaw'], s['pitch'])
    P = (R.T @ (np.array(s['rp']) - s['hp'])) * 100.0; nose = R.T @ np.array(s['nose']); yaw, pitch = FS.angles(nose); Rn = C.rot_yaw_pitch(yaw, pitch)
    obs = gp007(key, P, Rn)
    tm = P + Rn @ np.array(C.GP007_THRUST['thrust_main']); xy, z = C.project(C.cam_seated(), np.array([P, tm, tm - nose * EF['thrust']['nominalLengthCm'] * THRUST_SCALE]))
    REP['gp007'][key] = {'t': s['t'], 'positionShipUe': P.tolist(), 'noseShip': nose.tolist(), 'rangeM': s['rangeM'], 'openingMps': s['openingMps'],
                         'burning': bool(s['thrusting']), 'screen1080': xy[0].tolist(), 'depthCm': float(z[0]),
                         'plume1080': {'from': xy[1].tolist(), 'to': xy[2].tolist(), 'lengthCm': EF['thrust']['nominalLengthCm'] * THRUST_SCALE} if s['thrusting'] else None}
    SC.render.filepath = os.path.join(WORK, 'renders', key + '.png'); bpy.ops.render.render(write_still=True)
    for ob in obs:
        ob.hide_render = True
    print('FB_RENDER', key, REP['gp007'][key]['screen1080'], flush=True)
json.dump(REP, open(os.path.join(WORK, 'data', 'hull.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
print('FB_RENDER_OK', {b: sorted({r['reason'] or 'clear' for r in rows}) for b, rows in fire.items()}, [r['hitsOwnHull'] for r in REP['ownRounds']],
      [(r['i'], r['hull'] is not None) for r in REP['enemyRounds']], flush=True)
