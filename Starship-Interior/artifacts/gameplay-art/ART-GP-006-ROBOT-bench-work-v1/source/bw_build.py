# ART-GP-006-ROBOT-bench-work (Claude, MAIN325 / MAIN326): the four-wheel engineer at the engineering bench - two interruptible short
# samples on the frozen P1 rig, aligned to Codex's linked ship reference (Automation/Evidence/RobotBench325/K01-maintenance-bench.blend,
# 工程检修台机械臂-main325.md):
#   * the robot's armature origin sits on RobotRoot_work (the reference is already in author cm about that root: +X forward, +Y left, +Z up);
#     the probe meets Contact_control_module (50.2, -21.2, 124.0) on part_01608 along +X and stops 0.2 cm short of the housing.
#   * the arm path is the accepted P1 mechanism candidate A_work (frames f_arm0..70), whose frame-70 pose leaves 0.20 cm to the housing at
#     this root (station-fit.json); it is re-timed by joint-space arc length into one work scalar W in [0, 1] (arm_upper / fore / tool +
#     drawer_2). The mast and sensor (observe) are a second scalar M from A_work frames 0..60. No new joints, no new geometry.
#   * normal: drive in from the MAIN324 wait point -> 停稳 -> observe (M up) -> wait for the work event with the arm stowed -> W 0->1 ->
#     hold at the contact (sensor scan) -> work end -> W 1->0, M 1->0 -> 收妥 -> wheels allowed -> back out.
#     takeover: the captain takes the console mid-extension: W brakes to a stop in 4 frames (constant deceleration from its current speed),
#     then reverses smoothly to 0 from where it stopped (no jump, no clip restart), M follows; wheels only after both are 0.
#     takeover_hold: the same during the hold (measured, not rendered).
#   * wheels: angle from the actual displacement per frame (motion.json): d = (dx_fwd -/+ 13 * dyaw) / 12.1951 cm, left / right.
# Measured per frame on the evaluated LOD0 / LOD1 / LOD2 meshes against the linked reference meshes (BVH): probe-to-housing, arm-to-housing,
# arm-to-other parts, body-to-parts while driving, and triangle overlaps (must be none). Frozen sources are opened read-only; the new
# actions are saved in work/blend/RobotA_bench_work.blend, which links (not appends) the reference.
# Usage: blender -b <Robot_P1_source.blend> --python bw_build.py -- <bench blend> <work dir> [render]
import bpy, sys, os, json, math, hashlib
import numpy as np
from mathutils import Vector, Quaternion, Matrix
from mathutils.bvhtree import BVHTree
argv = sys.argv[sys.argv.index('--') + 1:]; BENCH, WORK = argv[:2]; RENDER = 'render' in argv[2:]
SC = bpy.context.scene; FPS = 30; SC.render.fps = FPS
REP = {'generator': 'bw_build.py', 'robotSource': bpy.data.filepath, 'bench': BENCH, 'benchSha256': hashlib.sha256(open(BENCH, 'rb').read()).hexdigest(), 'fps': FPS}
assert REP['benchSha256'] == 'f931528dd9001a4731cadbc15bc83116c35db6ccbf3d28b8bb6876858b23d55c', 'reference changed since MAIN325'
# ------------------------------------------------------------------ link the reference
COL = bpy.data.collections.new('BENCH325_linked'); SC.collection.children.link(COL)
with bpy.data.libraries.load(BENCH, link=True) as (src, dst):
    dst.objects = list(src.objects)
for o in bpy.data.objects:
    if o.library: COL.objects.link(o)
bpy.context.view_layer.update()
LIB = {o.name: o for o in bpy.data.objects if o.library}
ROOT, CONTACT = LIB['RobotRoot_work'], LIB['Contact_control_module']
assert ROOT.matrix_world.translation.length < 1e-6 and abs(ROOT.matrix_world.to_euler().z) < 1e-9, 'RobotRoot_work must be the author origin'
assert (CONTACT.matrix_world.translation - Vector((50.2, -21.2, 124.0))).length < 1e-4
HOUSING = next(n for n in LIB if n.startswith('part_01608'))
WAIT = LIB['MAIN324_wait_xy'].matrix_world.translation.copy()
REP['reference'] = {'root': list(ROOT.matrix_world.translation), 'contact': list(CONTACT.matrix_world.translation), 'housing': HOUSING, 'wait': list(WAIT),
                    'contactProps': {k: str(CONTACT[k]) for k in CONTACT.keys()}}


def world_tris(objs):
    V, P = [], []
    dg = bpy.context.evaluated_depsgraph_get()
    for o in objs:
        ev = o.evaluated_get(dg); me = ev.to_mesh(); M = ev.matrix_world; base = len(V)
        V += [tuple(M @ v.co) for v in me.vertices]; me.calc_loop_triangles(); P += [tuple(base + i for i in t.vertices) for t in me.loop_triangles]; ev.to_mesh_clear()
    return V, P


meshes = [o for o in LIB.values() if o.type == 'MESH']
FLOOR = sorted(o.name for o in meshes if max((o.matrix_world @ v.co).z for v in o.data.vertices) <= 0.0)
BV_ALL = BVHTree.FromPolygons(*world_tris(meshes)); BV_HOUSING = BVHTree.FromPolygons(*world_tris([LIB[HOUSING]]))
BV_OTHER = BVHTree.FromPolygons(*world_tris([o for o in meshes if o.name not in FLOOR and o.name != HOUSING]))
BV_NONFLOOR = BVHTree.FromPolygons(*world_tris([o for o in meshes if o.name not in FLOOR]))
REP['floorParts'] = FLOOR
# ------------------------------------------------------------------ the P1 rig and A_work
ARM = bpy.data.objects['Armature']; ARM.animation_data_create()
LOD = {k: bpy.data.objects['SK_RobotA_%s' % k] for k in ('LOD0', 'LOD1', 'LOD2')}


def fcurves(a):
    out = []
    for L in a.layers:
        for s in L.strips:
            for cb in s.channelbags: out += list(cb.fcurves)
    return out


AW = {(fc.data_path, fc.array_index): fc for fc in fcurves(bpy.data.actions['A_work'])}
ev = lambda path, n, f: [AW[(path, i)].evaluate(f) for i in range(n)]
PB = lambda b, k: 'pose.bones["%s"].%s' % (b, k)
ARMB = ('arm_upper', 'arm_fore', 'arm_tool')


def zang(q):
    q = Quaternion(q); return math.degrees(q.angle) * (1 if q.axis.z >= 0 else -1)


def armvec(f):
    return np.array([zang(ev(PB(b, 'rotation_quaternion'), 4, f)) for b in ARMB] + [2.0 * ev(PB('drawer_2', 'location'), 3, f)[1]])


FR = np.arange(0.0, 70.0001, 0.25); AV = np.array([armvec(f) for f in FR])
moving = np.abs(AV).max(axis=1) > 1e-3; F_ARM0 = float(FR[np.argmax(moving)] - 0.25)
sel = FR >= F_ARM0; FRW = FR[sel]; seg = np.r_[0.0, np.linalg.norm(np.diff(AV[sel], axis=0), axis=1)]; S = np.cumsum(seg); WOF = S / S[-1]
frame_of_W = lambda w: float(np.interp(min(1.0, max(0.0, w)), WOF, FRW))
F_MAST = 60.0                                                                # A_work reaches mast 16 / 10.6 cm and tilt 40.7 deg at frame 60
REP['armPath'] = {'aWorkFrames': [F_ARM0, 70.0], 'jointArcDeg': float(S[-1]), 'mastFrames': [0.0, F_MAST],
                  'note': 'W in [0, 1] = A_work arm / drawer_2 channels at the frame of equal joint-space arc length; M in [0, 1] = mast / tilt at frame 60 M'}
smooth = lambda x: 0.0 if x <= 0 else 1.0 if x >= 1 else x * x * (3 - 2 * x)


# ------------------------------------------------------------------ the approach path (MAIN324 wait point -> RobotRoot_work)
P0 = np.array([WAIT.x, WAIT.y]); P3 = np.zeros(2); h0 = math.atan2(-P0[1], -P0[0]); D = 15.0
P1 = P0 + D * np.array([math.cos(h0), math.sin(h0)]); P2 = np.array([-D, 0.0])
U = np.linspace(0, 1, 2001); BZ = ((1 - U) ** 3)[:, None] * P0 + (3 * (1 - U) ** 2 * U)[:, None] * P1 + (3 * (1 - U) * U ** 2)[:, None] * P2 + (U ** 3)[:, None] * P3
ARC = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(BZ, axis=0), axis=1))]; LPATH = float(ARC[-1])


def on_path(s):
    """position and yaw (rad, Blender CCW) at arc length s from the wait point"""
    u = float(np.interp(s, ARC, U)); p = ((1 - u) ** 3) * P0 + 3 * (1 - u) ** 2 * u * P1 + 3 * (1 - u) * u ** 2 * P2 + u ** 3 * P3
    d = 3 * (1 - u) ** 2 * (P1 - P0) + 6 * (1 - u) * u * (P2 - P1) + 3 * u ** 2 * (P3 - P2); return p, math.atan2(d[1], d[0])


REP['path'] = {'from': P0.tolist(), 'to': [0.0, 0.0], 'lengthCm': LPATH, 'startYawDeg': math.degrees(h0), 'endYawDeg': 0.0, 'controlCm': D}
# ------------------------------------------------------------------ clips
T_DRIVE = 48; WHEEL_R = 12.1951


def clip(kind):
    """per-frame state: x, y, yaw, W, M, pan, phase, events"""
    t_arr, t_obs0, t_obs1, t_work, t_ext = T_DRIVE, 60, 105, 165, 75
    t_hold_end, t_ret = t_work + t_ext + 90, 66
    t_int = {'normal': None, 'takeover': t_work + 38, 'takeover_hold': t_work + t_ext + 45}[kind]
    rows, W, Wp, M = [], 0.0, 0.0, 0.0
    # W schedule
    def Wn(f):
        if f < t_work: return 0.0
        if f < t_work + t_ext: return smooth((f - t_work) / t_ext)
        if f < t_hold_end: return 1.0
        return 1.0 - smooth((f - t_hold_end) / t_ret)
    t_release = t_hold_end if kind == 'normal' else t_int
    if kind == 'normal': ret = lambda f: Wn(f)
    else:
        # stop, then reverse from where it stopped (the P1 fold rule: hold, then change the sign of dW/dt; no jump, no clip restart):
        # brake in T_B frames at constant deceleration (overrun = v_i T_B / 2), then the same smooth retract as a normal work end
        T_B = 4; w_i = Wn(t_int); v_i = Wn(t_int) - Wn(t_int - 1); w_s = w_i + v_i * T_B / 2.0; T_r = max(12, round(t_ret * w_s))
        def ret(f):
            if f <= t_int: return Wn(f)
            u = f - t_int
            if u <= T_B: return w_i + v_i * u - v_i * u * u / (2.0 * T_B)
            return w_s * (1.0 - smooth((u - T_B) / T_r))
    # first frame with W back to 0 after the release
    f = t_release + 1
    while ret(f) > 1e-9: f += 1
    t_w0 = f
    # the mast goes down once the arm is nearly in (W <= 0.25) and never before the release; 36 frames
    f = t_release
    while ret(f) > 0.25: f += 1
    t_m0 = max(f, t_release + 1); t_mdone = t_m0 + 36
    t_stow = max(t_w0, t_mdone); t_move = t_stow + 1; t_out = t_move + T_DRIVE; n = t_out + 15
    for f in range(n + 1):
        # ---- base
        if f <= t_arr: s = LPATH * smooth(f / t_arr)
        elif f < t_move: s = LPATH
        elif f <= t_out: s = LPATH * (1 - smooth((f - t_move) / T_DRIVE))
        else: s = 0.0
        p, yaw = on_path(s)
        # ---- work scalars
        Wv = ret(f)
        if f < t_obs0: Mv = 0.0
        elif f < t_obs1: Mv = smooth((f - t_obs0) / (t_obs1 - t_obs0))
        elif f < t_m0: Mv = 1.0
        else: Mv = 1.0 - smooth((f - t_m0) / 36.0)
        hold = Wv >= 1.0 - 1e-9 and f >= t_work + t_ext
        pan = 5.0 * math.sin(2 * math.pi * (f - (t_work + t_ext)) / 72.0) * smooth((f - (t_work + t_ext)) / 12.0) * smooth((t_release - f) / 12.0) if hold and f < t_release else 0.0
        if f < t_arr: ph = '驶入'
        elif f < t_obs0: ph = '停稳'
        elif f < t_obs1: ph = '观察'
        elif f < t_work: ph = '等待授权'
        elif kind != 'normal' and f >= t_int and f < t_stow: ph = '接管收臂'
        elif f < t_work + t_ext: ph = '伸臂'
        elif f < t_hold_end: ph = '保持探测'
        elif f < t_stow: ph = '收臂'
        elif f < t_move: ph = '收妥'
        elif f <= t_out: ph = '离岗'
        else: ph = '离岗后'
        rows.append({'f': f, 'x': float(p[0]), 'y': float(p[1]), 'yaw': yaw, 'W': Wv, 'M': Mv, 'pan': pan, 'phase': ph})
    ev_ = {'arrived': t_arr, 'settled': t_arr, 'observeStart': t_obs0, 'observeDone': t_obs1, 'workStart': t_work, 'contact': t_work + t_ext, 'workEnd': t_hold_end if kind == 'normal' else None,
           'interrupt': t_int, 'armIn': t_w0, 'mastDownStart': t_m0, 'stowed': t_stow, 'movable': t_move, 'away': t_out, 'frames': n + 1}
    return rows, ev_


CLIPS = {k: clip(k) for k in ('normal', 'takeover', 'takeover_hold')}
# ------------------------------------------------------------------ bake actions
WHEELS = {'wheel_fl': -1, 'wheel_bl': -1, 'wheel_fr': +1, 'wheel_br': +1}      # -1 left (author +Y), +1 right


def pose_at(r, wheel):
    fa = frame_of_W(r['W']); fm = F_MAST * r['M']; P = ARM.pose.bones
    for b in ARMB + ('drawer_2',):
        P[b].rotation_quaternion = ev(PB(b, 'rotation_quaternion'), 4, fa); P[b].location = ev(PB(b, 'location'), 3, fa)
    for b in ('mast_1', 'mast_2'): P[b].location = ev(PB(b, 'location'), 3, fm)
    P['sensor_tilt'].rotation_quaternion = ev(PB('sensor_tilt', 'rotation_quaternion'), 4, fm)
    P['sensor_pan'].rotation_quaternion = Quaternion((0, 0, 1), math.radians(r['pan']))
    for w, side in WHEELS.items(): P[w].rotation_quaternion = Quaternion((0, -1, 0), math.radians(wheel[w]))
    ARM.location = (r['x'], r['y'], 0.0); ARM.rotation_mode = 'XYZ'; ARM.rotation_euler = (0, 0, r['yaw'])


ACTS = {}
for kind, (rows, evs) in CLIPS.items():
    a = bpy.data.actions.new('A_bench_' + kind); ARM.animation_data.action = a
    if a.slots: ARM.animation_data.action_slot = a.slots[0]
    for pb in ARM.pose.bones: pb.rotation_mode = 'QUATERNION'; pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
    wheel = {w: 0.0 for w in WHEELS}; prev = None
    for r in rows:
        if prev is not None:
            d = np.array([r['x'] - prev['x'], r['y'] - prev['y']]); fwd = np.array([math.cos(prev['yaw']), math.sin(prev['yaw'])]); dx = float(d @ fwd)
            dyaw = math.atan2(math.sin(r['yaw'] - prev['yaw']), math.cos(r['yaw'] - prev['yaw']))
            for w, side in WHEELS.items(): wheel[w] += math.degrees((dx + side * 13.0 * dyaw) / WHEEL_R)
        r['wheel'] = dict(wheel); pose_at(r, wheel)
        for b in ARMB + ('drawer_2', 'mast_1', 'mast_2', 'sensor_tilt', 'sensor_pan') + tuple(WHEELS):
            pb = ARM.pose.bones[b]; pb.keyframe_insert('rotation_quaternion', frame=r['f'], group=b); pb.keyframe_insert('location', frame=r['f'], group=b)
        ARM.keyframe_insert('location', frame=r['f']); ARM.keyframe_insert('rotation_euler', frame=r['f'])
        prev = r
    a.use_fake_user = True; ACTS[kind] = a
    for fc in fcurves(a):
        for k in fc.keyframe_points: k.interpolation = 'LINEAR'
# ------------------------------------------------------------------ measure
def wgroup(obj, names):
    idx = [obj.vertex_groups[n].index for n in names if n in obj.vertex_groups]; sel = []
    for v in obj.data.vertices:
        w = sum(g.weight for g in v.groups if g.group in idx)
        if w > 0.5: sel.append(v.index)
    return np.array(sel, dtype=int)


TOOLV = wgroup(LOD['LOD0'], ['arm_tool']); ARMV = wgroup(LOD['LOD0'], list(ARMB) + ['drawer_2'])
REP['vertexSets'] = {'tool': int(len(TOOLV)), 'armAndDrawer': int(len(ARMV)), 'lod0': len(LOD['LOD0'].data.vertices)}


def evaluated(obj):
    dg = bpy.context.evaluated_depsgraph_get(); e = obj.evaluated_get(dg); me = e.to_mesh(); n = len(me.vertices)
    co = np.empty(n * 3); me.vertices.foreach_get('co', co); co = co.reshape(n, 3); M = np.array(e.matrix_world)
    co = co @ M[:3, :3].T + M[:3, 3]; me.calc_loop_triangles(); tri = np.empty(len(me.loop_triangles) * 3, dtype=np.int32); me.loop_triangles.foreach_get('vertices', tri)
    e.to_mesh_clear(); return co, tri.reshape(-1, 3)


def nearest(bvh, pts, lim):
    best = (1e9, None)
    for p in pts:
        h = bvh.find_nearest(Vector(p), lim)
        if h[0] is not None and h[3] < best[0]: best = (h[3], list(h[0]))
    return best


MEAS = {}
for kind, (rows, evs) in CLIPS.items():
    ARM.animation_data.action = ACTS[kind]
    if ACTS[kind].slots: ARM.animation_data.action_slot = ACTS[kind].slots[0]
    out = []
    for r in rows:
        SC.frame_set(r['f']); co, tri = evaluated(LOD['LOD0'])
        dP = nearest(BV_HOUSING, co[TOOLV], 40.0); dAH = nearest(BV_HOUSING, co[ARMV], 40.0); dAO = nearest(BV_OTHER, co[ARMV], 40.0)
        driving = r['phase'] in ('驶入', '离岗') or r['f'] in (evs['settled'], evs['movable'])
        dB = nearest(BV_NONFLOOR, co[::2], 60.0) if driving or r['f'] % 15 == 0 else (None, None)
        ov = {}
        for k, o in LOD.items():
            c2, t2 = (co, tri) if k == 'LOD0' else evaluated(o)
            ov[k] = len(BVHTree.FromPolygons(c2.tolist(), t2.tolist()).overlap(BV_ALL))
        out.append({'f': r['f'], 'phase': r['phase'], 'W': r['W'], 'M': r['M'], 'probe': dP[0], 'probePt': dP[1], 'armHousing': dAH[0], 'armOther': dAO[0], 'body': dB[0], 'overlaps': ov,
                    'x': r['x'], 'y': r['y'], 'yawDeg': math.degrees(r['yaw']), 'wheel': r['wheel']})
    MEAS[kind] = out
    print('BW_MEASURE', kind, 'frames', len(out), 'min probe %.3f' % min(m['probe'] for m in out), flush=True)


def summary(kind):
    rows, evs = CLIPS[kind]; m = MEAS[kind]; pr = min(m, key=lambda x: x['probe']); ah = min(m, key=lambda x: x['armHousing']); ao = min(m, key=lambda x: x['armOther'])
    bd = min((x for x in m if x['body'] is not None), key=lambda x: x['body'])
    moved_while_out = [x['f'] for i, x in enumerate(m[1:], 1) if (abs(x['x'] - m[i - 1]['x']) + abs(x['y'] - m[i - 1]['y']) + abs(x['yawDeg'] - m[i - 1]['yawDeg']) > 1e-9 or
                       any(abs(x['wheel'][w] - m[i - 1]['wheel'][w]) > 1e-9 for w in WHEELS)) and (rows[i]['W'] > 1e-9 or rows[i]['M'] > 1e-9 or rows[i - 1]['W'] > 1e-9 or rows[i - 1]['M'] > 1e-9)]
    jumps = max(max(abs(rows[i]['W'] - rows[i - 1]['W']), abs(rows[i]['M'] - rows[i - 1]['M'])) for i in range(1, len(rows)))
    acc = max(abs(rows[i + 1]['W'] - 2 * rows[i]['W'] + rows[i - 1]['W']) for i in range(1, len(rows) - 1))
    return {'events': evs, 'minProbeCm': pr['probe'], 'minProbeFrame': pr['f'], 'minProbePoint': pr['probePt'], 'minArmHousingCm': ah['armHousing'], 'minArmHousingFrame': ah['f'],
            'minArmOtherCm': ao['armOther'], 'minArmOtherFrame': ao['f'], 'minBodyCm': bd['body'], 'minBodyFrame': bd['f'],
            'overlaps': {k: sum(x['overlaps'][k] for x in m) for k in LOD}, 'wheelsMovedWhileArmOrMastOut': moved_while_out,
            'maxWorkStepPerFrame': jumps, 'maxWorkAccelPerFrame2': acc, 'maxW': max(r['W'] for r in rows), 'minW': min(r['W'] for r in rows)}


REP['clips'] = {k: summary(k) for k in CLIPS}
# name the reference part behind each minimum (arm to other parts, body while driving)
PARTBV = {o.name: BVHTree.FromPolygons(*world_tris([o])) for o in meshes if o.name not in FLOOR}
for kind, s in REP['clips'].items():
    ARM.animation_data.action = ACTS[kind]
    if ACTS[kind].slots: ARM.animation_data.action_slot = ACTS[kind].slots[0]
    for key, fkey, vs in (('minArmOtherPart', 'minArmOtherFrame', ARMV), ('minBodyPart', 'minBodyFrame', None)):
        SC.frame_set(s[fkey]); co, _ = evaluated(LOD['LOD0']); pts = co[vs] if vs is not None else co[::2]
        best = min(((nearest(b, pts, 60.0)[0], n) for n, b in PARTBV.items() if not (vs is not None and n == HOUSING)), key=lambda t: t[0]); s[key] = {'part': best[1], 'cm': best[0]}
REP['samples'] = MEAS
os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
json.dump(REP, open(os.path.join(WORK, 'data', 'bench-work.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
print('BW_SUMMARY', json.dumps({k: {kk: v[kk] for kk in ('minProbeCm', 'minProbeFrame', 'minArmOtherCm', 'minBodyCm', 'overlaps', 'wheelsMovedWhileArmOrMastOut')} | {'stowed': v['events']['stowed'], 'movable': v['events']['movable']}
                                for k, v in REP['clips'].items()}, ensure_ascii=False, default=float), flush=True)
# ------------------------------------------------------------------ save the author blend (links the reference; never over a frozen file)
ARM.animation_data.action = ACTS['normal']
if ACTS['normal'].slots: ARM.animation_data.action_slot = ACTS['normal'].slots[0]
SC.frame_start, SC.frame_end = 0, CLIPS['normal'][1]['frames'] - 1
os.makedirs(os.path.join(WORK, 'blend'), exist_ok=True)
OUTB = os.path.join(WORK, 'blend', 'RobotA_bench_work.blend'); assert os.path.abspath(OUTB) != os.path.abspath(bpy.data.filepath)
bpy.ops.wm.save_as_mainfile(filepath=OUTB, copy=True, relative_remap=True)
print('BW_SAVED', OUTB, flush=True)
if not RENDER: sys.exit(0)
# ------------------------------------------------------------------ keyframes (side and rear-oblique)
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'bw_render.py'), encoding='utf-8').read())
