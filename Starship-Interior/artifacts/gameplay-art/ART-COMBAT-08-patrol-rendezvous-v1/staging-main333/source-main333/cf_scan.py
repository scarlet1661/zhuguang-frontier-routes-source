# ART-COMBAT-08 MAIN333 (Claude): where lane lights, the GP007 and the rendezvous lamps share a frame on the installed drill. Every 0.1 s of
# the six rv_sim.py branches (A trim + dispatch, D dispatch only, N nothing, T trim only, M / P captain at the console), seat and candidate
# chase cameras of staging-p0, 1080p:
#   rendezvous  proposal C: Patrol + R (0, -1, 0), (0, 1, 0), (0, 0, 1)
#   lane        the installed slots 0..3 (WayfarerInterceptor317.inl): gates Nearest-1 and Nearest, Nearest = floor(X / 300), at (g x 300, +/-52, -12) m
#   enemy       the GP007 centre (sim raider); its installed red corner marker is drawn whenever the drill runs
#   seat        ART-COMBAT-01 seated eye (7.25, 0, 1.87) m along the ship axes, f 1228.74 px, visible = in the seat capture's sky mask (window
#               pillars and dashboard from ART-COMBAT-06 SIZES) and outside the drill card box
#   chase       candidate: eye (-40, 0, 11) m in ship axes, 9 deg down, 64 deg
# Writes <work>/data/scan.json: per branch the visible sets over time and the intervals where lanes and the enemy are in view together.
# Usage: python cf_scan.py <staging-p0 work dir> <out work dir>
import sys, os, json, math
import numpy as np
P0W, W = sys.argv[1:3]
SIM = json.load(open(os.path.join(P0W, 'data', 'sim.json'), encoding='utf-8')); G = np.array(SIM['gate']['centre']); R_ = SIM['gate']['radius']
L1080 = ((0.7895863916694212, -196.49562488158034), (0.7448949043779399, -125.66709153961227)); R1080 = ((-0.7244665147055425, 2012.0148357680014), (-0.7684669359603447, 2082.229845239859))
SKY_BOTTOM, CARD = 704, (790, 570, 1130, 708)
SEAT_EYE, F_SEAT = np.array([7.25, 0.0, 1.87]), 1228.74441
CH_EYE, CH_PITCH, F_CH = np.array([-40.0, 0.0, 11.0]), math.radians(-9.0), 960.0 / math.tan(math.radians(32.0))


def rotm(yaw, pitch=0.0):
    cy, sy, cp, sp = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    return np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1.0]]) @ np.array([[cp, 0, -sp], [0, 1.0, 0], [sp, 0, cp]])


def in_sky(x, y):
    if not (0 <= x < 1920 and 0 <= y < SKY_BOTTOM): return False
    for (a1, b1), (a2, b2) in (L1080, R1080):
        lo, hi = sorted((a1 * y + b1, a2 * y + b2))
        if lo - 1.5 <= x <= hi + 1.5: return False
    return not (22 <= x < 508 and 14 <= y < 82)


def seat_px(R, hp, P):
    q = R.T @ (P - hp) - SEAT_EYE
    if q[0] <= 0.5: return None
    return 960 + F_SEAT * q[1] / q[0], 540 - F_SEAT * q[2] / q[0], float(np.linalg.norm(q))


def chase_px(R, hp, P):
    q = R.T @ (P - hp) - CH_EYE; c, s = math.cos(CH_PITCH), math.sin(CH_PITCH)
    f = np.array([c, 0, s]); u = np.array([-s, 0, c]); z = q @ f
    if z <= 0.5: return None
    return 960 + F_CH * q[1] / z, 540 - F_CH * (q @ u) / z, float(np.linalg.norm(q))


def objects(s):
    hp = np.array(s['hp']); n = math.floor(hp[0] / 300.0); obj = []
    for side, off in (('left', (0, -1, 0)), ('right', (0, 1, 0)), ('top', (0, 0, 1))): obj.append(('zone', side, G + np.array(off) * R_))
    for g in (n - 1, n):
        for side, y in (('left', -52.0), ('right', 52.0)): obj.append(('lane', '%d/%s' % (g, side), np.array([g * 300.0, y, -12.0])))
    obj.append(('enemy', 'gp007', np.array(s['rp'])))
    return obj


HULL = [(np.array([-2.425, 0, 1.505]), np.array([9.025, 3.62, 2.245])), (np.array([7.0, 0, 1.05]), np.array([4.8, 3.0, 2.0])),
        (np.array([-6.8, -4.7, 1.25]), np.array([5.5, 1.7, 1.7])), (np.array([-6.8, 4.7, 1.25]), np.array([5.5, 1.7, 1.7]))]   # rv_sim.py drill hull ellipsoids


def hull_blocks(a, b):
    """segment a -> b (ship-local metres) through any drill hull ellipsoid"""
    for c, h in HULL:
        s, e = (a - c) / h, (b - c) / h; d = e - s; A = d @ d; B = s @ d; Cc = s @ s - 1.0; disc = B * B - A * Cc
        if disc >= 0 and A > 1e-12:
            u = (-B - math.sqrt(disc)) / A
            if 0.0 <= u <= 1.0: return True
    return False


def seat_state(R, hp, P):
    q = R.T @ (P - hp) - SEAT_EYE
    if q[0] <= 0.5: return 'behind'
    x, y = 960 + F_SEAT * q[1] / q[0], 540 - F_SEAT * q[2] / q[0]
    if not (0 <= x < 1920 and 0 <= y < 1080): return 'outside'
    if y >= SKY_BOTTOM: return 'dashboard'
    if not in_sky(x, y): return 'pillar' if not (22 <= x < 508 and 14 <= y < 82) else 'tabs'
    return 'card' if CARD[0] <= x <= CARD[2] and CARD[1] <= y <= CARD[3] else 'visible'


def chase_state(R, hp, P):
    p = chase_px(R, hp, P)
    if p is None: return 'behind'
    if not (0 <= p[0] < 1920 and 0 <= p[1] < 1080): return 'outside'
    return 'hull' if hull_blocks(CH_EYE, R.T @ (P - hp)) else 'visible'


OUT = {'generator': 'cf_scan.py', 'camera': {'seat': 'seat eye (7.25, 0, 1.87) m, f 1228.74, sky mask + card box', 'chase': 'eye (-40, 0, 11) m, 9 deg down, 64 deg'}, 'branches': {}}
# the GP007's frozen aim after its one round (the drill keeps Incoming.Aim; PresentInterceptor turns the hull to it) - from the ported drill
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import rv_sim
_d = rv_sim.run(lambda d: None); OUT['enemyAim'] = {'pitchDeg': _d.w['aim'][0], 'yawDeg': _d.w['aim'][1], 'fireT': _d.w['fireT'], 'note': 'Incoming.Aim after the shot, same in every branch'}
# occlusion conditions of the three lamps of proposal C over every branch (each 0.02 s step), and the closest lane-to-zone lamp spacing on screen
OCC = {}
for b, sm in SIM['samples'].items():
    st = {'seat': {}, 'chase': {}}; closest = {'seat': None, 'chase': None}; first_all = {'seat': None, 'chase': None}; last_all = {'seat': None, 'chase': None}
    for s in sm:
        R = rotm(s['yaw'], s['pitch']); hp = np.array(s['hp']); obj = objects(s)
        for cam, fs, fp in (('seat', seat_state, seat_px), ('chase', chase_state, chase_px)):
            zs = [fs(R, hp, P) for kind, _, P in obj if kind == 'zone']
            for z in zs: st[cam][z] = st[cam].get(z, 0) + 1
            if all(z == 'visible' for z in zs):
                first_all[cam] = first_all[cam] if first_all[cam] is not None else s['t']; last_all[cam] = s['t']
            zp = [fp(R, hp, P) for kind, _, P in obj if kind == 'zone']; lp = [fp(R, hp, P) for kind, _, P in obj if kind == 'lane']
            zv = [p for p, z in zip(zp, zs) if z == 'visible']; lv = [p for p, (kind, _, P) in zip(lp, [o for o in obj if o[0] == 'lane']) if p is not None and fs(R, hp, P) == 'visible']
            for a in zv:
                for c in lv:
                    dd = math.hypot(a[0] - c[0], a[1] - c[1])
                    if closest[cam] is None or dd < closest[cam][0]: closest[cam] = (round(dd, 1), s['t'])
    n = len(sm) * 3
    OCC[b] = {cam: {'lampStepsByState': {k: round(v / n, 4) for k, v in st[cam].items()}, 'allThreeVisibleFrom': first_all[cam], 'allThreeVisibleUntil': last_all[cam],
                    'closestLaneToZonePx1080': closest[cam]} for cam in st}
    OCC[b]['end'] = sm[-1]['t']; OCC[b]['result'] = SIM['summary'][b]['result']
OUT['occlusion'] = OCC
# where the GP007 really is: bearing from the ship's nose (0 ahead, +/-180 astern, + = starboard), elevation, range - every 0.02 s
EB = {}
for b, sm in SIM['samples'].items():
    rows = []
    for s in sm:
        q = rotm(s['yaw'], s['pitch']).T @ (np.array(s['rp']) - np.array(s['hp']))
        rows.append((s['t'], math.degrees(math.atan2(q[1], q[0])), math.degrees(math.atan2(q[2], math.hypot(q[0], q[1]))), float(np.linalg.norm(q))))
    ab = [abs(r[1]) for r in rows]; i = int(np.argmin(ab))
    EB[b] = {'minAbsBearingDeg': ab[i], 'atT': rows[i][0], 'elevationDeg': [min(r[2] for r in rows), max(r[2] for r in rows)], 'rangeM': [min(r[3] for r in rows), max(r[3] for r in rows)],
             'astern150Share': float(np.mean([a >= 150 for a in ab])), 'end': {'t': rows[-1][0], 'bearingDeg': rows[-1][1], 'rangeM': rows[-1][3]}}
OUT['enemyBearing'] = EB
# MAIN334: first instant the installed drill camera frames the staging-p0 right lamp, at the full 0.02 s step (the staging-p0 note sampled 0.5 s)
INST_EYE, INST_FOCUS, F_INST = np.array([-35.0, -32.0, 15.5]), np.array([1.8, 0.0, 1.2]), 960.0 / math.tan(math.radians(32.0))
first = None
for s in SIM['samples']['A']:
    R = rotm(s['yaw'], s['pitch']); hp = np.array(s['hp']); eye, foc = R.T @ INST_EYE, R.T @ INST_FOCUS        # inertial offsets in ship axes
    f = (foc - eye) / np.linalg.norm(foc - eye); r_ = np.cross([0, 0, 1.0], f); r_ /= np.linalg.norm(r_); r_ = -r_ if r_ @ np.cross(f, [0, 0, 1.0]) > 0 else r_; u = np.cross(f, r_)
    P = R.T @ (G + np.array([0.0, R_, 2.76]) - hp) - eye; z = P @ f
    if z > 0:
        x, y = 960 + (P @ r_) / z * F_INST, 540 - (P @ u) / z * F_INST
        if 0 <= x < 1920 and 0 <= y < 1080: first = {'t': s['t'], 'zoneM': float(np.linalg.norm(G - hp)), 'px': [x, y]}; break
OUT['installedFirstInFrame002'] = {**(first or {}), 'stagingP0Note': '45.02 s was the first hit of a 0.5 s sampled track (rv_compose.py installedTrack, every 25th step)'}
print('installed camera, right lamp first in frame at 0.02 s:', first)
for b in ('A', 'D'): print('enemy bearing', b, EB[b])
for b, sm in SIM['samples'].items():
    rows = []
    for s in sm[4::5]:
        R = rotm(s['yaw'], s['pitch']); hp = np.array(s['hp']); row = {'t': s['t'], 'yaw': s['yaw'], 'stage': s['stage'], 'result': s['result'], 'zoneM': float(np.linalg.norm(G - hp))}
        for cam, fn in (('seat', seat_px), ('chase', chase_px)):
            vis = {'zone': [], 'lane': [], 'enemy': []}
            for kind, key, P in objects(s):
                p = fn(R, hp, P)
                if p is None: continue
                x, y, d = p
                ok = in_sky(x, y) and not (CARD[0] <= x <= CARD[2] and CARD[1] <= y <= CARD[3]) if cam == 'seat' else (0 <= x < 1920 and 0 <= y < 1080)
                if ok: vis[kind].append({'key': key, 'xy': [round(x, 1), round(y, 1)], 'distM': round(d, 1)})
            row[cam] = vis
        rows.append(row)
    ivs = {}
    for cam in ('seat', 'chase'):
        for want in ('lane+enemy', 'lane+enemy+zone', 'zone+lane', 'zone+enemy'):
            need = want.split('+'); spans = []; cur = None
            for r in rows:
                on = all(r[cam][k] for k in need)
                if on and cur is None: cur = [r['t'], r['t']]
                elif on: cur[1] = r['t']
                elif cur: spans.append(cur); cur = None
            if cur: spans.append(cur)
            ivs['%s %s' % (cam, want)] = spans
    OUT['branches'][b] = {'result': SIM['summary'][b]['result'], 'end': SIM['summary'][b]['end'], 'intervals': ivs, 'rows': rows}
    print(b, SIM['summary'][b]['result'], {k: [(round(a, 1), round(c, 1)) for a, c in v][:4] for k, v in ivs.items() if v})
for b, o in OCC.items(): print('occlusion', b, o['result'], {c: (o[c]['lampStepsByState'], o[c]['allThreeVisibleFrom'], o[c]['allThreeVisibleUntil'], o[c]['closestLaneToZonePx1080']) for c in ('seat', 'chase')})
print('enemy aim', OUT['enemyAim'])
json.dump(OUT, open(os.path.join(W, 'data', 'scan.json'), 'w', encoding='utf-8'), ensure_ascii=False, default=float)
