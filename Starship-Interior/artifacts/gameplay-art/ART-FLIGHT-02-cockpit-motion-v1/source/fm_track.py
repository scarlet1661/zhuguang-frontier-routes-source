# ART-FLIGHT-02 (Claude, MAIN282): read-only reconstruction of the MAIN275 haven -> relay flight from the runtime formulas, sampled at the
# clip frame rate, plus the per-frame front-window cue channels used to pick the weakest quantum event and the approach segment.
#   route     WayfarerStellar.cpp Locations / Frame / SegmentClear / Plan (bodies, 50 km station gates, hub detour, cruise seconds)
#   transit   WayfarerStellarTransit.cpp Plan (local gate (0, 0, -300) m, escape / approach 20 s at stations)
#   path      WayfarerFlightPath.cpp Build (quintic Bezier pieces, reserve timing, tube clearance, velocity scale) and Sample (charge / exit
#             attitude slerp, velocity-aligned forward, transported up), hull 20 m as WayfarerSessionStellar.cpp passes it
#   pose      WayfarerSmoothFlight.cpp Pose: departure blends from -origin.Back, ARRIVAL BLENDS TO -destination.Back (the ship turns its back
#             to the station during the 20 s orbital approach)
#   UE math   FRotationMatrix::MakeFromXZ, FQuat(FMatrix), Slerp (shortest arc, normalised), FindBetweenNormals, RotateVector - re-implemented
#             and self-checked (axes recovered to 1e-12)
# Cue channels follow the installed presentation: attitude-only star field (MAIN279), world reference bodies (WORLD01 proposed layout),
# FLIGHT-01 quantum curves at the standard level and its one-shots, FLIGHT-01 buoys (6 port references, far card 1.5-6 km), the
# destination station by geometry. Nothing in the runtime is changed or called.
# Usage: python fm_track.py <source dir> <游戏 root> <work dir>
import sys, os, json, math
import numpy as np
SRC, ROOT, WORK = sys.argv[1:4]
PRM = json.load(open(os.path.join(SRC, 'fm_params.json'), encoding='utf-8'))
os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
GA = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art')
LAYOUT = os.path.join(GA, 'ART-WORLD-01-system-foundation-v1', 'staging-p0', 'data', 'system-layout.json')
F01 = os.path.join(GA, 'ART-FLIGHT-01-flight-visuals-v1', 'staging-p1')


def vec(*a):
    return np.array(a, dtype=np.float64)


def unit(v):
    return v / np.linalg.norm(v)


# ---------------------------------------------------------------- WayfarerStellar.cpp
BODIES = {'agri_world': (vec(42000000000., 1200000000., -9000000000.), 6000000.), 'mining_moon': (vec(55000000000., -2800000000., 18000000000.), 1800000.)}
SURFACE = {'agri_surface', 'mine_surface'}


def frame(at, up):
    u = unit(up); seed = vec(0, 0, 1) if abs(u[2]) < .9 else vec(1, 0, 0)
    b = unit(seed - u * (seed @ u)); r = unit(np.cross(u, b))
    return {'origin': at, 'up': u, 'back': b, 'right': r}


def to_system(fr, l):
    return fr['origin'] + fr['right'] * l[0] + fr['up'] * l[1] + fr['back'] * l[2]


LOC = {}


def add(i, body, pos, up, gate):
    f = frame(pos, up)
    if i not in SURFACE:
        gate = pos - f['back'] * 50000.
    LOC[i] = {'frame': f, 'body': body, 'gate': gate}


GREEN, ROCK = BODIES['agri_world'], BODIES['mining_moon']; MINE_UP = unit(vec(.2, .9, .3))
add('haven', 'agri_world', GREEN[0] + vec(0, 1200000., -7500000.), vec(0, 1, 0), None)
add('relay', '', vec(49000000000., 6000000000., 4000000000.), vec(-.2, .97, .1), None)
add('meadow', 'agri_world', GREEN[0] + vec(7800000., 900000., 1000000.), vec(.25, .96, -.1), None)
add('agri_surface', 'agri_world', GREEN[0] + vec(0, GREEN[1] + 1000, 0), vec(0, 1, 0), GREEN[0] + vec(0, GREEN[1] + 400000., 0))
add('mine_surface', 'mining_moon', ROCK[0] + MINE_UP * (ROCK[1] + 1000), MINE_UP, ROCK[0] + MINE_UP * (ROCK[1] + 400000.))


def segment_clear(a, b):
    d = b - a; n = d @ d
    for c, r in BODIES.values():
        t = np.clip((c - a) @ d / n, 0, 1) if n > 0 else 0.
        if np.linalg.norm(a + d * t - c) < r + 300000.:
            return False
    for l in LOC.values():
        o = l['frame']['origin']; t = np.clip((o - a) @ d / n, 0, 1) if n > 0 else 0.
        if np.linalg.norm(a + d * t - o) < 20000.:
            return False
    return True


def hub(body):
    c, r = BODIES[body]; return c + vec(0, r * 2.5 + 1000000., 0)


def plan_route(o, d):
    A, B = LOC[o], LOC[d]; pts = [A['gate']]
    if not segment_clear(A['gate'], B['gate']):
        if A['body']:
            pts.append(hub(A['body']))
        if B['body'] and B['body'] != A['body']:
            pts.append(hub(B['body']))
    pts.append(B['gate']); L = 0.
    for j in range(1, len(pts)):
        if not segment_clear(pts[j - 1], pts[j]):
            raise SystemExit('route blocked')
        L += float(np.linalg.norm(pts[j] - pts[j - 1]))
    return {'points': pts, 'length': L, 'charge': 8., 'cruise': min(90., max(30., 30. + 12. * math.log10(1. + L / 20000000.))), 'exit': 4.}


# ---------------------------------------------------------------- UE quaternion math
def quat_from_matrix(M):                       # rows = axes (FRotationMatrix), FQuat(const FMatrix&)
    tr = M[0][0] + M[1][1] + M[2][2]
    if tr > 0:
        inv = 1 / math.sqrt(tr + 1); w = 0.5 / inv; s = 0.5 * inv
        return np.array([(M[1][2] - M[2][1]) * s, (M[2][0] - M[0][2]) * s, (M[0][1] - M[1][0]) * s, w])
    i = 0
    if M[1][1] > M[0][0]:
        i = 1
    if M[2][2] > M[i][i]:
        i = 2
    j, k = (1, 2, 0)[i], (1, 2, 0)[(1, 2, 0)[i]]
    s = M[i][i] - M[j][j] - M[k][k] + 1; inv = 1 / math.sqrt(s); qt = [0.] * 4
    qt[i] = 0.5 / inv; s = 0.5 * inv; qt[3] = (M[j][k] - M[k][j]) * s; qt[j] = (M[i][j] + M[j][i]) * s; qt[k] = (M[i][k] + M[k][i]) * s
    return np.array(qt)


def make_xz(x, z):
    nx = unit(x); nz = unit(z)
    if abs(abs(nx @ nz) - 1) < 1e-8:
        nz = vec(0, 0, 1) if abs(nx[2]) < 1 - 1e-4 else vec(1, 0, 0)
    ny = unit(np.cross(nz, nx)); nz2 = np.cross(nx, ny)
    return np.array([nx, ny, nz2])


def quat(f, u):
    return quat_from_matrix(make_xz(f, u))


def rotate(q, v):
    Q = q[:3]; T = 2 * np.cross(Q, v); return v + q[3] * T + np.cross(Q, T)


def axis_x(q):
    return rotate(q, vec(1, 0, 0))


def axis_z(q):
    return rotate(q, vec(0, 0, 1))


def slerp(a, b, t):
    raw = float(a @ b); cosom = raw if raw >= 0 else -raw
    if cosom < 0.9999:
        om = math.acos(cosom); inv = 1 / math.sin(om); s0 = math.sin((1 - t) * om) * inv; s1 = math.sin(t * om) * inv
    else:
        s0, s1 = 1 - t, t
    s1 = s1 if raw >= 0 else -s1
    r = s0 * a + s1 * b; return r / np.linalg.norm(r)


def axis_angle(axis, ang):
    s = math.sin(ang / 2); return np.array([axis[0] * s, axis[1] * s, axis[2] * s, math.cos(ang / 2)])


def find_between(a, b):
    w = 1 + float(a @ b)
    if w >= 1e-6:
        r = np.array([a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0], w])
    else:
        x, y, z = abs(a[0]), abs(a[1]), abs(a[2]); basis = vec(0, 1, 0) if (x > y and x > z) else vec(-1, 0, 0); c = np.cross(a, basis)
        r = np.array([c[0], c[1], c[2], 0.])
    return r / np.linalg.norm(r)


for f_, u_ in ((unit(vec(.3, -.8, .5)), vec(0, 1, 0)), (vec(0, 0, -1), vec(0, 1, 0)), (unit(vec(-1, .2, .1)), vec(0, 0, 1))):
    q_ = quat(f_, u_); uu = unit(u_ - f_ * (u_ @ f_))
    assert np.abs(axis_x(q_) - f_).max() < 1e-12 and np.abs(axis_z(q_) - uu).max() < 1e-12, 'UE quaternion convention self-check failed'


def ease(u):
    u = min(1., max(0., u)); return u * u * u * (10 + u * (-15 + 6 * u))


# ---------------------------------------------------------------- WayfarerFlightPath.cpp
def bez(P, u):
    W = [p.copy() for p in P]
    for k in range(len(W) - 1, 0, -1):
        for i in range(k):
            W[i] = W[i] + u * (W[i + 1] - W[i])
    return W[0]


def curve(A, B, v0, v1, begin, dur):
    d = B - A; P = [np.zeros(3), v0 * (dur / 5), v0 * (2 * dur / 5), d - v1 * (2 * dur / 5), d - v1 * (dur / 5), d]
    return {'origin': A, 'P': P, 'begin': begin, 'seconds': dur}


def at(C, u):
    P, T = C['P'], C['seconds']; Vv = [(P[i + 1] - P[i]) * (5 / T) for i in range(5)]; Aa = [(Vv[i + 1] - Vv[i]) * (4 / T) for i in range(4)]
    return {'position': C['origin'] + bez(P, u), 'velocity': bez(Vv, u), 'acceleration': bez(Aa, u)}


def end_dir(C, last):
    P = C['P']
    for i in range(1, 6):
        d = P[5] - P[5 - i] if last else P[i] - P[0]
        if np.abs(d).max() > 1e-6:
            return unit(d)
    return vec(1, 0, 0)


def ortho_up(f, hint):
    u = hint - f * (hint @ f)
    if u @ u < 1e-12:
        ax = vec(0, 1, 0) if abs(f[1]) < .8 else vec(1, 0, 0); u = ax - f * (ax @ f)
    return unit(u)


def transport(fr, to, up):
    q = axis_angle(up, math.pi) if fr @ to < -1 + 1e-10 else find_between(fr, to)
    return ortho_up(to, rotate(q, up))


def seg_dist(a, b, p):
    d = b - a; L = d @ d; t = np.clip((p - a) @ d / L, 0, 1) if L > 0 else 0.; return float(np.linalg.norm(a + d * t - p))


def clear(P, c, radius, depth, leaves):
    err = max(seg_dist(P[0], P[5], P[i]) for i in range(1, 5)); dist = seg_dist(P[0], P[5], c)
    if dist - err >= radius + .01:
        leaves[0] += 1; return True
    leaves[0] += 1
    if np.linalg.norm(P[0] - c) < radius or np.linalg.norm(P[5] - c) < radius or depth >= 18 or leaves[0] > 200000:
        return False
    W = [p.copy() for p in P]; Lf = [None] * 6; Rt = [None] * 6; Lf[0] = P[0]; Rt[5] = P[5]
    for k in range(1, 6):
        for i in range(6 - k):
            W[i] = W[i] + (W[i + 1] - W[i]) * .5
        Lf[k] = W[0]; Rt[5 - k] = W[5 - k]
    return clear(Lf, c, radius, depth + 1, leaves) and clear(Rt, c, radius, depth + 1, leaves)


def safe(C, quantum, hull, leaves):
    for c, r in BODIES.values():
        if not clear(C['P'], c - C['origin'], (r + 300000. if quantum else r + 100.) + hull, 0, leaves):
            return False
    if quantum:
        for l in LOC.values():
            if not clear(C['P'], l['frame']['origin'] - C['origin'], 20000. + hull, 0, leaves):
                return False
    return True


O_, D_ = PRM['route']['origin'], PRM['route']['destination']; HULL = PRM['route']['hullRadiusM']
RT = plan_route(O_, D_); A_, B_ = LOC[O_], LOC[D_]
ESC = 45. if O_ in SURFACE else 20.; APP = 45. if D_ in SURFACE else 20.
ENTRY, EXIT = to_system(A_['frame'], vec(0, 0, -300)), to_system(B_['frame'], vec(0, 0, -300))
DUR_ROUTE = RT['charge'] + RT['cruise'] + RT['exit']; DUR = ESC + DUR_ROUTE + APP
pts = RT['points']; N = len(pts); reserve = min(4., RT['cruise'] / (2. * (N - 1))); remaining = RT['cruise'] - reserve * (N - 1)
durs = [reserve + remaining * float(np.linalg.norm(pts[i] - pts[i - 1])) / RT['length'] for i in range(1, N)]
PIECES, SCALE, LEAVES = None, None, [0]
for scale in (.6, .3, .15, .075):
    vel = [np.zeros(3) for _ in range(N)]
    for i in range(1, N - 1):
        d0, d1 = pts[i] - pts[i - 1], pts[i + 1] - pts[i]; dr = unit(d0) + unit(d1)
        vel[i] = unit(dr) * min(np.linalg.norm(d0) / durs[i - 1], np.linalg.norm(d1) / durs[i]) * scale
    pcs = [curve(ENTRY, A_['gate'], np.zeros(3), np.zeros(3), 0., ESC)]; begin = ESC + RT['charge']
    for i in range(N - 1):
        pcs.append(curve(pts[i], pts[i + 1], vel[i], vel[i + 1], begin, durs[i])); begin += durs[i]
    pcs.append(curve(B_['gate'], EXIT, np.zeros(3), np.zeros(3), ESC + DUR_ROUTE, APP)); LEAVES = [0]
    if all(safe(pcs[i], 0 < i < len(pcs) - 1, HULL, LEAVES) for i in range(len(pcs))):
        PIECES, SCALE = pcs, scale; break
if PIECES is None:
    raise SystemExit('curve clearance not proven')
pf = end_dir(PIECES[0], False); pu = ortho_up(pf, A_['frame']['up'])
for C in PIECES:
    C['sf'] = end_dir(C, False); C['su'] = transport(pf, C['sf'], pu); pf = end_dir(C, True); pu = transport(C['sf'], pf, C['su'])


def read(C, u):
    s = at(C, u); s['forward'] = unit(s['velocity']) if s['velocity'] @ s['velocity'] > 1e-12 else end_dir(C, u > .5)
    s['up'] = transport(C['sf'], s['forward'], C['su']); return s


def blend_att(s, a, b, u):
    q = slerp(quat(a['forward'], a['up']), quat(b['forward'], b['up']), ease(u)); s['forward'] = axis_x(q); s['up'] = axis_z(q)


def sample(T):
    ch, cr = ESC, ESC + RT['charge']; ex, ar = ESC + DUR_ROUTE - RT['exit'], ESC + DUR_ROUTE
    if ch <= T < cr:
        a, b = read(PIECES[0], 1), read(PIECES[1], 0); s = dict(a); blend_att(s, a, b, (T - ch) / RT['charge']); s['phase'] = 'charge'; s['progress'] = (T - ch) / RT['charge']
    elif ex <= T < ar:
        a, b = read(PIECES[-2], 1), read(PIECES[-1], 0); s = dict(a); blend_att(s, a, b, (T - ex) / RT['exit']); s['phase'] = 'exit'; s['progress'] = (T - ex) / RT['exit']
    else:
        C = PIECES[-1]
        for c in PIECES:
            if T < c['begin'] + c['seconds']:
                C = c; break
        s = read(C, min(1., max(0., (T - C['begin']) / C['seconds'])))
        s['phase'] = 'orbital_depart' if T < ch else 'cruise' if T < ex else 'orbital_arrive' if T < DUR else 'local_approach_ready'
        s['progress'] = T / ESC if T < ch else (T - cr) / RT['cruise'] if T < ex else (T - ar) / APP if T < DUR else 1.
    # WayfarerSmoothFlight Pose: departure / arrival attitude blends
    if T < ESC:
        q = slerp(quat(-A_['frame']['back'], A_['frame']['up']), quat(s['forward'], s['up']), ease(T / ESC)); s['forward'] = axis_x(q); s['up'] = axis_z(q)
    if T >= ESC + DUR_ROUTE:
        q = slerp(quat(s['forward'], s['up']), quat(-B_['frame']['back'], B_['frame']['up']), ease((T - ESC - DUR_ROUTE) / APP)); s['forward'] = axis_x(q); s['up'] = axis_z(q)
    return s


# ---------------------------------------------------------------- sampling + cue channels
FPS = PRM['route']['fps']; CAM = PRM['camera']; EYE = np.array(CAM['eyeShipM'])
TX = math.tan(math.radians(CAM['hfovDeg'] / 2)); TY = TX * 9 / 16; DASH_NDC = -0.30         # window above the dash (TRANSIT r2 / FLIGHT-01 mask)
LAY = json.load(open(LAYOUT, encoding='utf-8')); REF_BODIES = {b['id']: (np.array(b['centerMetres']), b['radiusMetres']) for b in LAY['proposed']['bodies']}
REF_BODIES['primary_star'] = (np.array(LAY['proposed']['star']['centerMetres']), LAY['proposed']['star']['radiusMetres'])
MK = json.load(open(os.path.join(F01, 'markers.json'), encoding='utf-8')); FX = json.load(open(os.path.join(F01, 'effects.json'), encoding='utf-8'))
BUOYS = [(i, s, to_system(B_['frame'], vec(s * 40., 0, -300. * i / 3.))) for i in (1, 2, 3) for s in (-1, 1)]


def cam_basis(s):
    f = s['forward']; u = s['up']; r = np.cross(f, u); eye = s['position'] + f * EYE[0] + r * EYE[1] + u * EYE[2]; return eye, f, r, u


def ndc(d, f, r, u):
    z = d @ f
    return (d @ r / z / TX, d @ u / z / TY, z)


def in_window(d, f, r, u):
    x, y, z = ndc(d, f, r, u); return bool(z > 0 and abs(x) <= 1 and DASH_NDC <= y <= 1), (x, y)


def fx_current(phase, p):
    if phase == 'charge':
        return {'ring': p ** 1.5, 'motes': 0 if p <= .1 else 1 if p >= .9 else (lambda t: t * t * (3 - 2 * t))((p - .1) / .8), 'sheath': .35 * p, 'streaks': 0.}
    if phase == 'cruise':
        return {'ring': 0., 'motes': 0., 'sheath': 1., 'streaks': 1.}
    if phase == 'exit':
        return {'ring': 0., 'motes': 0., 'sheath': (1 - p) ** 2, 'streaks': 1 - p}
    return {'ring': 0., 'motes': 0., 'sheath': 0., 'streaks': 0.}


GAIN = FX['levels'][PRM['current']['fxLevel']]['gain']
T_CRUISE, T_ARR = ESC + RT['charge'], ESC + DUR_ROUTE


# ---------------------------------------------------------------- local arrival after the gate (MAIN287): WayfarerFlight.cpp Tick arrive
# leg (turn to the berth at 0.65 rad/s yaw / 0.45 rad/s pitch, throttle min(160, sqrt((L - 125) x 20)) once aligned within 0.97, speed
# slewed 20 m/s2, docking once nearer than 132 m below 1 m/s) and the docking branch (align outside the hangar mouth: slide to the 90 m
# point while the yaw settles to 0 at 1.6 / s, then DockTravel to the berth: 8 m/s2, cap 24 m/s, braking 36 m out). Port-local metres
# relative to the berth: x right, y up, z back (Frame.ToSystem); the berth is the station frame origin. Collision sweeps are assumed clear.
def dock_travel(dist, dt, limit, v):
    A = 8.; cap = min(max(limit, 0.), 24.); v = min(max(v, 0.), cap); time = dt; travel = 0.; peak = min(cap, math.sqrt(A * dist + .5 * v * v))
    if v < peak:
        t = min(time, (peak - v) / A); travel += (v + .5 * A * t) * t; v += A * t; time -= t
    if time > 0. and v > 0.:
        coast = max(0., dist - travel - v * v / (2. * A)); t = min(time, coast / v); travel += v * t; time -= t
        brake = min(time, v / A); travel += (v - .5 * A * brake) * brake; v -= A * brake
    if cap > 0. and dist - travel <= .002:
        return dist, 0.
    return travel, v


def angle_delta(a, b):
    d = (b - a) % (2 * math.pi)
    return d - 2 * math.pi if d > math.pi else d


def local_forward(yaw, pitch):
    return np.array([-math.sin(yaw) * math.cos(pitch), math.sin(pitch), -math.cos(yaw) * math.cos(pitch)])


def local_up(yaw, pitch):
    return np.array([math.sin(yaw) * math.sin(pitch), math.cos(pitch), math.cos(yaw) * math.sin(pitch)])


MANUAL = {}


def dock_reference():
    """the uninterrupted last 90 m (MAIN287 reference): speed at 36 / 20 / 5 m from a rest start 90 m out"""
    d, v, dt, out = 90., 0., PRM['dock']['tickS'], {}
    while d > 0:
        tr_, v = dock_travel(d, dt, 180., v); d -= tr_
        for m in (36., 20., 5.):
            if d <= m and m not in out:
                out[m] = round(v, 2)
    return {'speedAt36mMS': out[36.], 'speedAt20mMS': out[20.], 'speedAt5mMS': out[5.]}


def simulate_local(f_end):
    DK = PRM['dock']; dt = DK['tickS']; Fr = B_['frame']; lf = np.array([f_end @ Fr['right'], f_end @ Fr['up'], f_end @ Fr['back']])
    pos = np.array([0., 0., -300.]); yaw = math.atan2(-lf[0], -lf[2]); pitch = math.asin(max(-1., min(1., lf[1]))); spd = 0.; mode = 'arrive'; ticks = []; done_at = None
    MB = DK['manualBrake']; resumed = False; motion = None; hold_until = None; brake_from = {}; MANUAL.update(brake_from=brake_from)
    while True:
        p0 = pos.copy(); phase = None
        if mode == 'arrive':
            off = -pos; L = float(np.linalg.norm(off)); thr = 0.
            if L > .1:
                aim_y = math.atan2(-off[0], -off[2]); aim_p = math.atan2(off[1], math.hypot(off[0], off[2]))
                g = max(-.8, min(.8, aim_p)); yaw += max(-dt * .65, min(dt * .65, angle_delta(yaw, aim_y))); pitch = min(pitch + dt * .45, g) if pitch < g else max(pitch - dt * .45, g)
                if local_forward(yaw, pitch) @ (off / L) > .97:
                    thr = min(160., math.sqrt(max(0., L - 125.) * 20.))
            phase = 'local_arrive' if (thr > 0 or spd > 0) else 'local_turn'
            if L < 132. and spd < 1.:
                mode = 'docking'; thr = 0.
            thr = min(thr, 180.); spd = min(spd + dt * 20., thr) if spd < thr else max(spd - dt * 20., thr); pos = pos + local_forward(yaw, pitch) * spd * dt
        elif mode == 'docking':
            align = abs(pos[2]) > 55. and (abs(pos[0]) > .001 or abs(pos[1]) > .001 or abs(angle_delta(yaw, 0.)) > .001 or abs(pitch) > .001)
            tgt = np.array([0., 0., -90. if pos[2] < 0 else 90.]) if align else np.zeros(3); off = tgt - pos; L = float(np.linalg.norm(off)); v0 = spd
            trav, spd = dock_travel(L, dt, 180., spd); pos = tgt.copy() if trav >= L else pos + off * (trav / L)
            yaw += angle_delta(yaw, 0.) * min(1., dt * 1.6); pitch = min(pitch + dt, 0.) if pitch < 0 else max(pitch - dt, 0.)
            phase = 'dock_align' if align else 'dock_resume' if resumed else 'dock_final'
            if not align and np.all(pos == 0.):
                mode = 'docked'; yaw = pitch = 0.; spd = 0.; done_at = len(ticks) * dt + dt
            elif MB['enabled'] and not resumed and not align and spd < v0 and spd <= MB['atSpeedMS']:
                mode = 'brake'; motion = off / L; brake_from.update(speedMS=round(spd, 3), distanceM=round(float(np.linalg.norm(pos)), 3), planS=round(DUR + len(ticks) * dt + dt, 3))   # Stop(): X pressed
        elif mode == 'brake':                                        # AdvanceLocalDrive, throttle 0: slows along the motion (backing in), 20 m/s2
            v1 = max(0., spd - 20. * dt); pos = pos + motion * (spd + v1) * .5 * dt; spd = v1; phase = 'manual_brake'
            if spd == 0.:
                mode = 'hold'; hold_until = len(ticks) * dt + dt + MB['holdS']; brake_from['stopDistanceM'] = round(float(np.linalg.norm(pos)), 3)
        elif mode == 'hold':                                         # stopped, undocked, waiting for the pilot's C (navigation takes over again)
            phase = 'stopped'
            if len(ticks) * dt >= hold_until:
                mode = 'docking'; resumed = True
        else:
            phase = 'docked'
        ticks.append({'pos': pos.copy(), 'yaw': yaw, 'pitch': pitch, 'speed': spd, 'vel': (pos - p0) / dt, 'phase': phase, 'mode': mode})
        if done_at is not None and len(ticks) * dt >= done_at + DK['holdS']:
            return ticks, done_at, dt
        if len(ticks) * dt > 120.:
            raise SystemExit('local arrival did not dock within 120 s')


def local_state(tick):
    Fr = B_['frame']; d = lambda v: Fr['right'] * v[0] + Fr['up'] * v[1] + Fr['back'] * v[2]
    return {'position': Fr['origin'] + d(tick['pos']), 'forward': d(local_forward(tick['yaw'], tick['pitch'])), 'up': d(local_up(tick['yaw'], tick['pitch'])),
            'velocity': d(tick['vel']), 'phase': tick['phase']}


frames = []; prev = None; n = int(round(DUR * FPS)) + 1
TICKS, T_DOCKED, DT_LOCAL = simulate_local(sample(DUR)['forward'])
n_local = int(math.floor((len(TICKS) * DT_LOCAL) * FPS))
for k in range(n + n_local):
    if k < n:
        T = min(DUR, k / FPS); s = sample(T)
    else:
        T = k / FPS; i = min(len(TICKS) - 1, max(0, int(round((T - DUR) / DT_LOCAL)) - 1)); s = local_state(TICKS[i])
        s['progress'] = min(1., (T - DUR) / T_DOCKED); s['local'] = {k_: (TICKS[i][k_].round(3).tolist() if k_ == 'pos' else TICKS[i][k_]) for k_ in ('pos', 'yaw', 'pitch', 'mode')}
    eye, f, r, u = cam_basis(s)
    rec = {'t': round(T, 4), 'phase': s['phase'], 'progress': round(float(s['progress']), 5), 'speed': float(np.linalg.norm(s['velocity'])),
           'distanceToDestinationM': float(np.linalg.norm(s['position'] - B_['frame']['origin'])), 'fx': fx_current(s['phase'], float(s['progress']))}
    rec['oneShot'] = 'CruiseStarted' if T_CRUISE <= T < T_CRUISE + 0.8 else 'ExitCompleted' if T_ARR <= T < T_ARR + 1.0 else None
    if prev is not None:
        dq = min(1., abs(float(quat(f, u) @ quat(prev['f'], prev['u'])))); rec['attitudeRateDegS'] = math.degrees(2 * math.acos(dq)) * FPS
    else:
        rec['attitudeRateDegS'] = 0.
    vis = []
    for bid, (c, rad) in REF_BODIES.items():
        d = c - eye; dist = np.linalg.norm(d); w, (x, y) = in_window(d / dist, f, r, u)
        if w:
            vis.append({'kind': 'body', 'id': bid, 'angularDiameterDeg': math.degrees(2 * math.asin(min(1, rad / dist))), 'ndc': [round(x, 4), round(y, 4)]})
    d = B_['frame']['origin'] - eye; dist = np.linalg.norm(d); w, (x, y) = in_window(d / dist, f, r, u)
    rec['station'] = {'inWindow': w, 'ndc': [round(x, 4), round(y, 4)], 'distanceM': float(dist), 'offAxisDeg': math.degrees(math.acos(np.clip((d / dist) @ f, -1, 1))),
                      'angularDiameterDeg': math.degrees(2 * math.atan(PRM['current']['stationRadiusM'] / dist))}
    bl = []
    for i, sd, pos in BUOYS:
        d = pos - eye; dist = np.linalg.norm(d); w, (x, y) = in_window(d / dist, f, r, u)
        if w and dist <= MK['lod']['farCardMaxM']:
            bl.append({'gate': i, 'side': sd, 'ndc': [x, y], 'distanceM': float(dist)})
    rec['buoysInWindow'] = len(bl); rec['buoys'] = bl; rec['bodies'] = vis
    rec['ship'] = {'position': s['position'].tolist(), 'forward': f.tolist(), 'up': u.tolist(), 'velocity': s['velocity'].tolist()}
    rec['eye'] = eye.tolist(); frames.append(rec); prev = {'f': f, 'u': u}
    if 'local' in s:
        rec['local'] = s['local']
# body / station screen rates (deg/s) from consecutive frames
for k in range(1, len(frames)):
    for b in frames[k]['bodies']:
        pb = next((x for x in frames[k - 1]['bodies'] if x['id'] == b['id']), None)
        b['screenRateDegS'] = None if pb is None else math.degrees(math.hypot((b['ndc'][0] - pb['ndc'][0]) * TX, (b['ndc'][1] - pb['ndc'][1]) * TY)) * FPS
    st, ps = frames[k]['station'], frames[k - 1]['station']; st['loomingDegS'] = (st['angularDiameterDeg'] - ps['angularDiameterDeg']) * FPS
    for b in frames[k]['buoys']:
        pb = next((x for x in frames[k - 1]['buoys'] if x['gate'] == b['gate'] and x['side'] == b['side']), None)
        b['screenRateDegS'] = None if pb is None else math.degrees(math.hypot((b['ndc'][0] - pb['ndc'][0]) * TX, (b['ndc'][1] - pb['ndc'][1]) * TY)) * FPS
frames[0]['station']['loomingDegS'] = 0.
WIN = {'quantumEntry': (ESC - 2., ESC + RT['charge'] + 4.), 'quantumExit': (ESC + DUR_ROUTE - RT['exit'] - 2., ESC + DUR_ROUTE + 6.),
       'orbitalApproachEarly': (ESC + DUR_ROUTE, ESC + DUR_ROUTE + 10.), 'orbitalApproachLate': (ESC + DUR_ROUTE + 8., DUR)}


VIS_M = PRM['current']['stationDrawnWithinM']                     # MAIN275 36-11: no station at 47.6 km; nearer is assumed drawn


def cue(rec):
    """speed cues reveal translation (quantum streaks / bursts, a drawn station looming, buoys sliding); heading cues reveal rotation"""
    st = rec['station']
    station = st['inWindow'] and st['distanceM'] < VIS_M and abs(st.get('loomingDegS', 0)) >= 0.2
    buoy = any((b.get('screenRateDegS') or 0) >= 0.5 for b in rec['buoys'])
    fxs = rec['fx']['streaks'] >= 0.1 or rec['oneShot'] is not None
    return {'speedStreaksOrBurst': fxs, 'speedStation': station, 'speedBuoys': buoy, 'headingStars': rec['attitudeRateDegS'] >= 2.0,
            'chargeRingMotes': rec['fx']['ring'] >= 0.1 or rec['fx']['motes'] >= 0.1}


summary = {}
for name, (a, b) in WIN.items():
    sel = [x for x in frames if a <= x['t'] < b]; cues = [cue(x) for x in sel]
    speed_cue = [c['speedStreaksOrBurst'] or c['speedStation'] or c['speedBuoys'] for c in cues]
    translating = [x['speed'] > 1. for x in sel]; blind = [m and not c for m, c in zip(translating, speed_cue)]
    summary[name] = {'window': [round(a, 2), round(b, 2)], 'frames': len(sel), 'phases': sorted({x['phase'] for x in sel}),
                     'speedMS': [round(min(x['speed'] for x in sel), 1), round(max(x['speed'] for x in sel), 1)],
                     'attitudeChangeDeg': round(sum(x['attitudeRateDegS'] for x in sel) / FPS, 1), 'peakAttitudeRateDegS': round(max(x['attitudeRateDegS'] for x in sel), 1),
                     'cueSeconds': {k: round(sum(c[k] for c in cues) / FPS, 2) for k in cues[0]},
                     'translatingSeconds': round(sum(translating) / FPS, 2), 'translatingWithoutSpeedCueSeconds': round(sum(blind) / FPS, 2),
                     'stationInWindowSeconds': round(sum(x['station']['inWindow'] for x in sel) / FPS, 2),
                     'distanceToDestinationKm': [round(min(x['distanceToDestinationM'] for x in sel) / 1e3, 2), round(max(x['distanceToDestinationM'] for x in sel) / 1e3, 2)]}
    print('CUE %-22s' % name, json.dumps(summary[name], ensure_ascii=False), flush=True)
# baseline stills: plan time from the record time and the HUD readings they show
BL = {'35-04': (63.640539683401585, 'orbital_depart', 117, None), '35-07': (84.74213978648186, 'charge', 96, None), '35-09': (96.74552238360047, 'cruise', 84, None),
      '36-08': (65.08221138641238, 'exit', 24, 50.0), '36-11': (72.53993308916688, 'orbital_arrive', 17, 47.6)}
OFF = {'35': PRM['baseline']['planOffsetS']['35'], '36': PRM['baseline']['planOffsetS']['36']}
stills = {}
for sid, (rt, ph, secs, km) in BL.items():
    T = rt - OFF[sid[:2]]; s = sample(T); dist = float(np.linalg.norm(s['position'] - B_['frame']['origin']))
    eye, f, r, u = cam_basis(s)
    stills[sid] = {'recordS': rt, 'planS': round(T, 3), 'phase': s['phase'], 'expectedPhase': ph, 'hudSeconds': secs, 'reconstructedSeconds': math.ceil(DUR - T),
                   'hudKm': km, 'reconstructedKm': round(dist / 1e3, 2), 'progress': float(s['progress']),
                   'camera': {'eye': eye.tolist(), 'forward': f.tolist(), 'up': u.tolist()}}
    print('STILL', sid, json.dumps(stills[sid], ensure_ascii=False), flush=True)
out = {'schema': 'flight02-track/1', 'route': {'origin': O_, 'destination': D_, 'points': [p.tolist() for p in pts], 'lengthM': RT['length'], 'chargeS': RT['charge'],
                                               'cruiseS': RT['cruise'], 'exitS': RT['exit'], 'escapeS': ESC, 'approachS': APP, 'durationS': DUR, 'velocityScale': SCALE,
                                               'pieceSeconds': [c['seconds'] for c in PIECES], 'clearanceLeaves': LEAVES[0]},
       'phaseTimes': {'orbital_depart': 0., 'charge': ESC, 'cruise': T_CRUISE, 'exit': ESC + DUR_ROUTE - RT['exit'], 'orbital_arrive': T_ARR, 'local_approach_ready': DUR,
                      **{ph: DUR + next(i for i, t_ in enumerate(TICKS) if t_['phase'] == ph) * DT_LOCAL for ph in
                         ('local_turn', 'local_arrive', 'dock_align', 'dock_final', 'manual_brake', 'stopped', 'dock_resume') if any(t_['phase'] == ph for t_ in TICKS)},
                      'docked': DUR + T_DOCKED},
       'dock': {'uninterruptedLast90m': dock_reference(), 'manualBrake': MANUAL['brake_from'], 'dockedPlanS': round(DUR + T_DOCKED, 3)},
       'destinationFrame': {k: v.tolist() for k, v in B_['frame'].items()}, 'buoys': [{'gate': i, 'side': 'left' if s_ < 0 else 'right', 'position': p.tolist()} for i, s_, p in BUOYS],
       'cueWindows': summary, 'stills': stills, 'fps': FPS, 'frames': frames}
json.dump(out, open(os.path.join(WORK, 'data', 'track.json'), 'w', encoding='utf-8'), ensure_ascii=False)
print('FM_TRACK route %.0f km, cruise %.1f s, scale %.3f, %d frames' % (RT['length'] / 1e3, RT['cruise'], SCALE, len(frames)), flush=True)
