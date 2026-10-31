# ART-WORLD-01-P0 (Claude): data/flight-shots.json - one SYNTHETIC motion timeline on the existing haven -> meadow route (runtime polyline
# haven gate -> agri_world hub -> meadow gate, re-planned read-only in routes.json) and the camera table for the same-route pairs and the
# short departure sequence. Phase lengths reuse the runtime references (station escape Lerp 20 s, charge 8 s, cruise = route cruiseSeconds,
# exit 4 s, approach 20 s, docking ~24 m/s); the curved parts are PROPOSALS for 253-B (rounded hub corner, alignment during charge and exit,
# a gentle climbing departure turn after the 300 m gate). Nothing here is flight physics, a game clock or a route-time change.
# Cameras are the installed ones: seated eye UE (725, 0, 187) cm looking +X, FOV 76; default external orbit centre (0,0,100) cm, yaw -0.68,
# elevation 0.36, 3100 cm, FOV 52 (camera follows the ship attitude; it sits in front-left and looks back at the ship).
# Usage: python w01_shots.py <source dir> <游戏 root> <work dir>
import sys, os, json, math
import numpy as np
SRC, ROOT, WORK = sys.argv[1:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w01_common as C
LAY = json.load(open(os.path.join(WORK, 'data', 'system-layout.json'), encoding='utf-8')); SNAP = LAY['baseline']['snapshot']
LOC = {l['id']: l for l in SNAP['locations']}; BOD = {b['id']: b for b in LAY['proposed']['bodies']}
ROUTE = next(r for r in json.load(open(os.path.join(WORK, 'data', 'routes.json'), encoding='utf-8'))['routes'] if r['origin'] == 'haven' and r['destination'] == 'meadow')
AGRI = np.array(BOD['agri_world']['centerMetres']); RA = BOD['agri_world']['radiusMetres']
SEAT_EYE = np.array([7.25, 0.0, 1.87]); SEAT_FOV = 76.0
ORB_C = np.array([0.0, 0.0, 1.0]); ORB = (-0.68, 0.36, 31.0); ORB_FOV = 52.0
R_TURN = 2.0e6                                                             # proposed hub corner radius (m)
T_UNDOCK, T_ESCAPE, T_CHARGE, T_EXIT, T_APPROACH = 12.0, 20.0, 8.0, 4.0, 20.0
T_CRUISE = ROUTE['cruiseSeconds']


def ss(x):
    x = min(1.0, max(0.0, x)); return x * x * (3 - 2 * x)


def basis(f, u_hint):
    f = C.unit(f); u = C.unit(np.asarray(u_hint) - (np.asarray(u_hint) @ f) * f); r = np.cross(f, u)
    return f, r, u


def ship_pose(pos, f, u_hint, v=None):
    f, r, u = basis(f, u_hint)
    return {'position': [float(x) for x in pos], 'forward': f.tolist(), 'right': r.tolist(), 'up': u.tolist(), 'speedMps': v}


def ship_local(pose, q):
    """ship UE metres (X forward, Y right, Z up) -> system metres"""
    return np.array(pose['position']) + q[0] * np.array(pose['forward']) + q[1] * np.array(pose['right']) + q[2] * np.array(pose['up'])


CHASE_YAWS = (ORB[0] - math.pi, math.pi - ORB[0])                         # player-dragged half turn: behind-left / behind-right, looking along the path


def cameras(pose, chase=False):
    """chase: False = default orbit; True = the player-dragged half-turn side that keeps the most planet in view"""
    if chase is True:
        cands = [cameras(pose, y) for y in CHASE_YAWS]
        return max(cands, key=lambda c: planet_cover(c[1]))
    CHASE_YAW = chase
    f, r, u = (np.array(pose[k]) for k in ('forward', 'right', 'up'))
    eye = ship_local(pose, SEAT_EYE)
    seat = {'view': 'cockpit', 'position': eye.tolist(), 'rotation': [r.tolist(), u.tolist(), f.tolist()], 'fovHDeg': SEAT_FOV,
            'source': 'ToggleSeat eye UE (725, 0, 187) cm, looks +X, FOV 76'}
    y, e, dist = (CHASE_YAW, ORB[1], ORB[2]) if chase else ORB; d = np.array([math.cos(y) * math.cos(e), math.sin(y) * math.cos(e), math.sin(e)])
    ce = ship_local(pose, ORB_C); oe = ship_local(pose, ORB_C + d * dist)
    cf, cr, cu = basis(ce - oe, u)
    ext = {'view': 'external', 'position': oe.tolist(), 'rotation': [cr.tolist(), cu.tolist(), cf.tolist()], 'fovHDeg': ORB_FOV, 'orbitYawRad': y,
           'source': ('player-dragged orbit (ApplyLookDelta): yaw %.2f = default + 180 deg, elevation 0.36, distance 3100 cm, FOV 52 - NOT the default' % y) if chase else
                     'UpdateOrbit default: centre (0,0,100) cm, yaw -0.68, elevation 0.36, distance 3100 cm, FOV 52; sits front-left, looks back at the ship'}
    return seat, ext


def frame_vecs(lid):
    fr = LOC[lid]['frame']; return np.array(fr['origin']), np.array(fr['right']), np.array(fr['up']), np.array(fr['back'])


def rel(p):
    out = {}
    for lid in ('haven', 'meadow'):
        out[lid + 'LocalUEm'] = [round(float(x), 3) for x in C.sys_to_local_ue_m(LOC[lid]['frame'], p)]
    out['agriCentreDistanceKm'] = round(float(np.linalg.norm(p - AGRI)) / 1e3, 3); out['agriAltitudeKm'] = round((float(np.linalg.norm(p - AGRI)) - RA) / 1e3, 3)
    return out


Ho, Hr, Hu, Hb = frame_vecs('haven'); Mo, Mr, Mu, Mb = frame_vecs('meadow')
P = [np.array(p) for p in ROUTE['points']]; G0, HUB, G1 = P
d1, d2 = C.unit(HUB - G0), C.unit(G1 - HUB); turn = math.acos(np.clip(d1 @ d2, -1, 1)); tl = R_TURN * math.tan(turn / 2)
A0, A1 = HUB - d1 * tl, HUB + d2 * tl; nrm = C.unit(np.cross(d1, d2)); cen = A0 + C.unit(np.cross(nrm, d1)) * R_TURN
arc_len = R_TURN * turn; L1, L2 = np.linalg.norm(A0 - G0), np.linalg.norm(G1 - A1); L_total = L1 + arc_len + L2


def cruise_point(s):
    """distance s along the rounded polyline -> position, tangent"""
    if s <= L1:
        return G0 + d1 * s, d1
    if s <= L1 + arc_len:
        a = (s - L1) / R_TURN; v0 = A0 - cen
        p = cen + v0 * math.cos(a) + np.cross(nrm, v0) * math.sin(a); t = C.unit(np.cross(nrm, p - cen))
        return p, t
    return A1 + d2 * (s - L1 - arc_len), d2


def radial_up(p):
    return C.unit(p - AGRI)


def planet_cover(cam, n=48):
    rot = np.array(cam['rotation']); tx = math.tan(math.radians(cam['fovHDeg']) / 2); ty = tx * 9 / 16
    xs, ys = np.meshgrid(np.linspace(-tx, tx, n), np.linspace(-ty, ty, n * 9 // 16)); d = xs[..., None] * rot[0] + ys[..., None] * rot[1] + rot[2]
    d /= np.linalg.norm(d, axis=-1, keepdims=True); o = np.array(cam['position']) - AGRI; b = d @ o; c = o @ o - RA * RA
    return float(((b * b - c >= 0) & (-b > 0)).mean())


# ---------------------------------------------------------------- the timeline (synthetic)
phases = [('undock', T_UNDOCK), ('escape', T_ESCAPE), ('charge', T_CHARGE), ('cruise', T_CRUISE), ('exit', T_EXIT), ('approach', T_APPROACH)]
t0 = {}; acc = 0.0
for n_, d_ in phases:
    t0[n_] = acc; acc += d_


def sample(t):
    """synthetic ship pose at timeline time t (s)"""
    if t < t0['escape']:
        u = t / T_UNDOCK; s = 300.0 * ss(u); v = 300.0 * 6 * u * (1 - u) / T_UNDOCK
        return 'undock', ship_pose(Ho - Hb * s, -Hb, Hu, v)
    if t < t0['charge']:
        u = (t - t0['escape']) / T_ESCAPE; s = 300.0 + (50000.0 - 300.0) * ss(u)
        return 'escape', ship_pose(Ho - Hb * s, -Hb, Hu, (50000.0 - 300.0) * 6 * u * (1 - u) / T_ESCAPE)
    if t < t0['cruise']:
        u = ss((t - t0['charge']) / T_CHARGE); f = C.unit((1 - u) * -Hb + u * d1) if u < 1 else d1
        if np.linalg.norm((1 - u) * -Hb + u * d1) < 1e-3:
            f = C.unit(-Hb + Hu)
        return 'charge', ship_pose(G0, f, Hu, 0.0)
    if t < t0['exit']:
        u = (t - t0['cruise']) / T_CRUISE; p, tan = cruise_point(L_total * ss(u))
        return 'cruise', ship_pose(p, tan, radial_up(p), L_total / T_CRUISE)
    if t < t0['approach']:
        u = ss((t - t0['exit']) / T_EXIT); f = C.unit((1 - u) * d2 + u * Mb)
        return 'exit', ship_pose(G1, f, Mu, 0.0)
    u = min(1.0, (t - t0['approach']) / T_APPROACH); s = 50000.0 - (50000.0 - 300.0) * ss(u)
    return 'approach', ship_pose(Mo - Mb * s, Mb, Mu, (50000.0 - 300.0) * 6 * u * (1 - u) / T_APPROACH)


def flat_turn_up(p, tan):
    """bypass attitude PROPOSAL: roll so the turn axis is the ship's up (a flat turn) with agri_world on the port side, where the canopy
    side panes and the left windshield show it; with the canopy kept away from the planet the dash hides it (tested: 0 window pixels)"""
    for u_ in (nrm, -nrm):
        f_, r_, _ = basis(tan, u_)
        if C.unit(AGRI - p) @ r_ < 0:
            return u_
    return nrm


# bypass sample: on the rounded corner / first half of leg 2, the point where the cockpit sees the most planet
byp = None
for k in range(0, 201):
    s_ = L1 + arc_len * (0.5 + 0.5 * k / 100.0) if k <= 100 else L1 + arc_len + (k - 100) / 100.0 * 0.5 * L2
    p, tan = cruise_point(s_); pose = ship_pose(p, tan, flat_turn_up(p, tan), L_total / T_CRUISE); seat, _ = cameras(pose); cv = planet_cover(seat)
    if byp is None or cv > byp[2] + 1e-9:
        byp = (s_, pose, cv)
# invert the smoothstep cruise mapping for the timeline time of the bypass sample
lo, hi = 0.0, 1.0
for _ in range(60):
    mid = (lo + hi) / 2
    lo, hi = (mid, hi) if L_total * ss(mid) < byp[0] else (lo, mid)
t_byp = t0['cruise'] + T_CRUISE * lo
SH = []


def add_pair(sid, phase_note, t, pose=None, near=None, quantum=None, chase=True):
    ph, ps = sample(t) if pose is None else ('cruise', pose)
    seat, ext = cameras(ps, chase)
    for cam in (seat, ext):
        SH.append({'id': '%s-%s' % (sid, 'cp' if cam['view'] == 'cockpit' else 'ext'), 'pair': sid, 'phase': ph, 'note': phase_note, 'sampleTimeS': round(t, 3),
                   'ship': ps, 'camera': cam, 'sourceRelative': rel(np.array(ps['position'])), 'nearLayer': near, 'quantumLayer': quantum,
                   'motion': 'SYNTHETIC (proposal timeline, not flight physics)'})


add_pair('DEP', 'departure: leaving the haven berth along the outbound corridor, buoys and station near', t0['undock'] + 6.0, near='haven',
         quantum='off', chase=False)
add_pair('BYP', 'body bypass: rounded hub corner over the agri_world north polar region (proposed R %.0f km), descending toward meadow; '
         'ship rolled into a flat turn so the planet is on the port side (attitude proposal)' % (R_TURN / 1e3),
         t_byp, pose=byp[1], near=None, quantum='cruise - FLIGHT-01 sheath / streaks are a separate layer, not drawn in this reference composite')
add_pair('EXI', 'quantum exit: at the meadow gate 50 km out, aligned to the approach corridor', t0['approach'] - 0.01, near=None,
         quantum='exit end - ExitCompleted burst is a separate one-shot layer, not drawn')
add_pair('APP', 'approach: 260 m from the meadow berth between approach buoys', t0['approach'] + T_APPROACH * 0.9, near='meadow', quantum='off')
# exact 260 m approach sample (replace the time-based one with a distance-based pose)
for s_ in SH:
    if s_['pair'] == 'APP':
        pose = ship_pose(Mo - Mb * 260.0, Mb, Mu, 18.0); seat, ext = cameras(pose, True); s_['ship'] = pose
        s_['camera'] = seat if s_['id'].endswith('cp') else ext; s_['sourceRelative'] = rel(np.array(pose['position']))
# ---------------------------------------------------------------- the short departure sequence: translation + climbing turn after the 300 m gate
SEQ_FPS, SEQ_S = 12, 3.0
seq = []
for i in range(int(SEQ_FPS * SEQ_S)):
    t = i / SEQ_FPS; u = t / SEQ_S
    s = 200.0 + 40.0 * t + 4.0 * t * t                                    # 40 -> 64 m/s along the corridor (synthetic)
    pitch = math.radians(22.0) * ss(u)                                     # climbing turn toward the leg-1 heading (up / back), rate < 0.45 rad/s
    f = C.unit(-Hb * math.cos(pitch) + Hu * math.sin(pitch)); up = C.unit(Hu * math.cos(pitch) + Hb * math.sin(pitch))
    pos = Ho - Hb * s + Hu * (6.0 * t * t * u)
    ps = ship_pose(pos, f, up, 40.0 + 8.0 * t); seat, ext = cameras(ps)
    seq.append({'frame': i, 'timeS': round(t, 4), 'ship': ps, 'cockpit': seat, 'external': ext, 'sourceRelative': rel(pos), 'pitchDeg': round(math.degrees(pitch), 3)})
json.dump({'schema': 'world01-flight-shots/1', 'motion': 'SYNTHETIC: proposal timeline on the existing route; dynamics, whole-hull sweep, manual / C takeover, '
           'pause and old-save compatibility are Codex work', 'route': {'origin': 'haven', 'destination': 'meadow', 'points': ROUTE['points'],
           'runtimeLengthMetres': ROUTE['lengthMetres'], 'proposedRoundedLengthMetres': float(L_total + 50000 * 2), 'hubCornerDeg': round(math.degrees(turn), 2),
           'proposedTurnRadiusMetres': R_TURN, 'turnTangentFromHubMetres': tl,
           'proposedCruisePath': [cruise_point(s_)[0].tolist() for s_ in np.linspace(0.0, L_total, 121)]},
           'timeline': {'phases': [{'phase': n_, 'start': t0[n_], 'duration': d_} for n_, d_ in phases], 'source': 'runtime references (WayfarerStellarTransit / Stellar.h); '
                        'curves are proposals'},
           'cameras': {'cockpit': {'eyeShipUEm': SEAT_EYE.tolist(), 'fovHDeg': SEAT_FOV}, 'external': {'centreShipUEm': ORB_C.tolist(), 'yawRad': ORB[0],
                       'elevationRad': ORB[1], 'distanceM': ORB[2], 'fovHDeg': ORB_FOV}},
           'shots': SH, 'sequence': {'id': 'SEQ-DEP', 'fps': SEQ_FPS, 'seconds': SEQ_S, 'note': 'haven departure past the 300 m gate with a 22 deg climbing turn '
                                     '(synthetic); stars respond to attitude only', 'frames': seq}},
          open(os.path.join(WORK, 'data', 'flight-shots.json'), 'w', encoding='utf-8'), indent=1)
for s_ in SH:
    print(s_['id'], s_['phase'], s_['sampleTimeS'], s_['sourceRelative']['agriAltitudeKm'], round(planet_cover(s_['camera']), 3), flush=True)
print('W01_SHOTS turn %.1f deg, bypass cockpit planet cover %.3f at s = %.0f km' % (math.degrees(turn), byp[2], byp[0] / 1e3), flush=True)
