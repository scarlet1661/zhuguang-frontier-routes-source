# ART-COMBAT-06 (Claude): 推进舱抢修 on the installed MAIN323 drill ("practice:patch"), ported line for line from
# Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerPursuit.cpp (+ Public/WayfarerPursuit.h):
#   0.02 s steps; FPractice("patch"): hauler at the origin, GP007 2400 m dead astern, both 80 m/s, full load; TwinDrive; rendezvous
#   Field.Patrol (4600, 0, 0) m radius 38; Incoming enabled (one GP007 round, 625 m/s, aimed at the port drive shoulder (-6.8, -4.7, 1.25)).
#   AdvanceIncoming: four ship-local ellipsoids (main hull, flight deck, two drive shoulders); a PortDrive hit with Through > 0 that reaches
#   the 0.68 core lowers TwinDrive.Port by 1.75 x Through. Advance (TwinDrive branch): Drive = Hauler(1, Available()); navigation steers at
#   2.5 deg/s while untrimmed (8 x acceleration when trimmed); untrimmed imbalance yaws 15 deg/s x (Port - Starboard).
#   Patch stages: dispatch -> EnRoute; the engineer's arrival (CrewPresent) -> Permission; authorize -> Isolating; 2 s -> Port 0
#   (Bypassing for the crew, Isolated for the captain at the console); bypass -> Bypassing; 4 s -> Port = Lerp(damaged, 1, .5) -> Limited.
#   The 2 s / 4 s are the drill's hard-coded placeholders (not design durations); the engineer's arrival is not modelled here - it is the
#   Shipping measurement (patch1080 3ef6fab8 / patch720 03b4a5f2: Permission at 29.24 s, crew path 1099.55 cm, Engineer216 at 47.89 cm/s).
# Metres and seconds; world = the hauler's start frame (+X heading, +Y starboard, +Z up, UE senses).
# Usage: python dp_sim.py <out json>
import sys, json, math
import numpy as np
STEP = 0.02
GATE = np.array([4600.0, 0.0, 0.0]); GATE_R = 38.0
ARRIVAL_SHIPPING = 29.24          # Elapsed when Stage became Permission in both Shipping runs (station sample 30.04 s = +40 steps)
SHIPPING = {'station': 30.04, 'bypass': 32.04, 'limited': 36.04, 'arrival': 47.52, 'speeds': [95.53564651451177, 95.53564651451177, 95.56341433776902, 107.76782325725588],
            'port': [0.3883911628627943, 0.0, 0.6941955814313971, 0.6941955814313971], 'crewPathCm': 1099.554375423049,
            'runs': ['ShippingAcceptance/20261102-234806-playable273-patch1080-3ef6fab8', 'ShippingAcceptance/20261102-234645-playable273-patch720-03b4a5f2']}
MARKER = np.array([5.377522, -0.124496, -1.134294])
TARGET_LOCAL = np.array([-6.8, -4.7, 1.25])
HULL = [(np.array([-2.425, 0, 1.505]), np.array([9.025, 3.62, 2.245]), 'None'), (np.array([7.0, 0, 1.05]), np.array([4.8, 3.0, 2.0]), 'None'),
        (np.array([-6.8, -4.7, 1.25]), np.array([5.5, 1.7, 1.7]), 'PortDrive'), (np.array([-6.8, 4.7, 1.25]), np.array([5.5, 1.7, 1.7]), 'StarboardDrive')]


def rotm(yaw, pitch=0.0):
    cy, sy, cp, sp = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    return np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1.0]]) @ np.array([[cp, 0, -sp], [0, 1.0, 0], [sp, 0, cp]])


def rotation(v):
    v = np.asarray(v, float); return math.degrees(math.atan2(v[2], math.hypot(v[0], v[1]))), math.degrees(math.atan2(v[1], v[0]))   # (pitch, yaw)


def norm_axis(a):
    a = math.fmod(a, 360.0)
    if a > 180.0: a -= 360.0
    elif a < -180.0: a += 360.0
    return a


def clampv(v, m):
    n = np.linalg.norm(v); return v * (m / n) if n > m and n > 0 else v


def unit(v):
    n = np.linalg.norm(v); return v / n if n > 1e-8 else v * 0


def hauler(load, health):
    load, health = min(max(load, 0), 1), min(max(health, 0), 1)
    return (5.0 + (2.0 - 5.0) * load) * health, (150.0 + (120.0 - 150.0) * load) * (2.0 / 3.0 + (1.0 - 2.0 / 3.0) * health)


def move(p, v, thrust, drive):
    old = v.copy(); nxt = old + clampv(thrust, 1.0) * (drive[0] * STEP); nxt = clampv(nxt, max(np.linalg.norm(old), drive[1]))
    return p + (old + nxt) * (0.5 * STEP), nxt


def hull_entry(s, e):
    c = s @ s - 1.0
    if c <= 0: return 0.0
    d = e - s; a = d @ d; b = s @ d; disc = b * b - a * c
    if a <= 1e-8 or b >= 0 or disc < 0: return 2.0
    u = (-b - math.sqrt(disc)) / a
    return u if u <= 1.0 else 2.0


def seg_dist(p, a, b):
    ab = b - a; L = ab @ ab; s = 0.0 if L < 1e-12 else min(1.0, max(0.0, (p - a) @ ab / L)); return float(np.linalg.norm(a + ab * s - p))


class Drill:
    def __init__(self):
        self.hp, self.hv = np.zeros(3), np.array([80.0, 0, 0]); self.rp, self.rv = np.array([-2400.0, 0, 0]), np.array([80.0, 0, 0])
        self.last_seen, self.obs_v = self.hp.copy(), self.hv.copy(); self.tracking, self.unseen, self.search = True, 0.0, 0.0
        self.port, self.stbd, self.balanced, self.first, self.impact_age = 1.0, 1.0, False, 'Pursuing', 0.0
        self.w = {'fired': False, 'aim': (0.0, 0.0), 'held': 0.0, 'dep': 0.0, 'closest': 1e18, 'pos': None, 'vel': None, 'rem': 0.0, 'launch': None, 'contact': None, 'plate': None,
                  'through': 0.0, 'integrity': 1.0, 'fireT': None, 'hitT': None, 'aimHeld': None}
        self.heading = [0.0, 0.0]; self.elapsed = 0.0; self.result = 'Pursuing'
        self.stage, self.operator, self.crew, self.work, self.damaged = 'Standby', False, False, 0.0, 1.0
        self.log = []; self.samples = []

    def available(self):
        return min(self.port, self.stbd) if self.balanced else (self.port + self.stbd) * 0.5

    # ---- FPractice::PatchCommand
    def command(self, order):
        if self.result != 'Pursuing': return False
        if self.first != 'HullHit' or self.port >= 1.0 or self.stage == 'Limited': return False
        ok = False
        if order == 'dispatch' and self.stage == 'Standby': self.stage = 'EnRoute'; ok = True
        elif order == 'take' and not self.operator:
            self.operator = True
            if self.stage in ('Standby', 'EnRoute'): self.stage = 'Permission'
            ok = True
        elif order == 'authorize' and self.stage == 'Permission' and (self.operator or self.crew): self.damaged = self.port; self.stage = 'Isolating'; ok = True
        elif order == 'bypass' and self.stage == 'Isolated' and self.operator: self.stage = 'Bypassing'; ok = True
        if ok: self.log.append({'t': round(self.elapsed, 2), 'kind': 'patch:' + order, 'stage': self.stage})
        return ok

    def trim(self, on):
        if self.result == 'Pursuing': self.balanced = on; self.log.append({'t': round(self.elapsed, 2), 'kind': 'practice:balance' if on else 'practice:fullthrust'})

    # ---- FPractice::TickPatch
    def tick_patch(self):
        if not self.operator and not self.crew: return
        if self.stage == 'EnRoute': self.stage = 'Permission'; self.log.append({'t': round(self.elapsed + STEP, 2), 'kind': 'Permission'}); return
        if self.stage not in ('Isolating', 'Bypassing'): return
        self.work += STEP
        if self.stage == 'Isolating' and self.work + 1e-8 >= 2.0:
            self.port = 0.0; self.work = 0.0; self.stage = 'Isolated' if self.operator else 'Bypassing'
            self.log.append({'t': round(self.elapsed + STEP, 2), 'kind': 'PortIsolated', 'next': self.stage})
        elif self.stage == 'Bypassing' and self.work + 1e-8 >= 4.0:
            self.port = self.damaged + (1.0 - self.damaged) * 0.5; self.stage = 'Limited'; self.work = 0.0
            self.log.append({'t': round(self.elapsed + STEP, 2), 'kind': 'Limited', 'port': self.port})

    # ---- AimInterceptor
    def aim_interceptor(self, visible):
        W = self.w
        if W['fired']: return
        line = self.hp - self.rp; drift = self.hv - self.rv; S = 625.0
        A = S * S - drift @ drift; B = line @ drift; T = (B + math.sqrt(B * B + A * (line @ line))) / A if A > 0 else 0.0
        in_arc = visible and 0.0 < T < 4.5 and unit(self.rv) @ unit(line) > 0.94
        W['dep'] = min(1.0, max(0.0, W['dep'] + (1.0 if in_arc else -1.0) * STEP))
        if not in_arc: W['held'] = 0.0; return
        pred = line + drift * T + rotm(self.heading[1], self.heading[0]) @ TARGET_LOCAL
        dp, dy = rotation(pred - rotm(W['aim'][1], W['aim'][0]) @ MARKER)
        ap, ay = W['aim']; mv = 18.0 * STEP
        ap += min(max(norm_axis(dp - ap), -mv), mv); ay += min(max(norm_axis(dy - ay), -mv), mv); W['aim'] = (norm_axis(ap), norm_axis(ay))
        Rm = rotm(W['aim'][1], W['aim'][0]); muzzle = self.rp + Rm @ MARKER
        clear = W['dep'] >= 1.0 and Rm[:, 0] @ unit(self.rp + pred - muzzle) > 0.999999
        W['held'] = W['held'] + STEP if clear else 0.0
        if clear and W['aimHeld'] is None: W['aimHeld'] = self.elapsed
        if W['held'] + 1e-8 < 1.5: return
        W['fired'] = True; W['launch'] = muzzle.copy(); W['pos'] = muzzle.copy(); W['vel'] = self.rv + Rm[:, 0] * S; W['rem'] = 4.5; W['fireT'] = self.elapsed + STEP

    # ---- AdvanceIncoming (no cover, no shield)
    def advance_incoming(self, old_target):
        W = self.w
        if not W['fired']: return None
        end = W['pos'] + W['vel'] * STEP; frm = W['pos'] - old_target; to = end - self.hp
        Rf = rotm(self.heading[1], self.heading[0]); lf, lt = Rf.T @ frm, Rf.T @ to
        entry, struck = 2.0, None
        for c, h, plate in HULL:
            u = hull_entry((lf - c) / h, (lt - c) / h)
            if u < entry: entry, struck = u, (c, h, plate)
        stop = min(1.0, entry); W['closest'] = min(W['closest'], seg_dist(np.zeros(3), frm, frm + (to - frm) * stop))
        W['pos'] = W['pos'] + (end - W['pos']) * stop; W['rem'] -= STEP * stop
        if entry <= 1.0:
            contact = Rf.T @ (frm + (to - frm) * entry); W['contact'] = contact
            c, h, plate = struck; normal = unit((contact - c) / (h * h))
            if plate == 'None':
                n = np.abs(normal)
                plate = ('Stern' if normal[0] < 0 else 'Bow') if n[0] >= n[1] and n[0] >= n[2] else (('Port' if normal[1] < 0 else 'Starboard') if n[1] >= n[2] else ('Ventral' if normal[2] < 0 else 'Dorsal'))
            W['plate'] = plate
            inc = max(0.05, -normal @ unit(lt - lf)); budget = 0.65 if struck[2] != 'None' else (0.9 if plate == 'Stern' else 1.2)
            stopped = min(1.0, budget / inc); W['integrity'] = min(1.0, max(0.0, 1.0 - stopped * inc / budget)); W['through'] = 1.0 - stopped
            W['incidence'] = inc; W['coreReached'] = False
            if struck[2] != 'None' and W['through'] > 0:
                d = unit(lt - lf); core = h * 0.68; s0 = (contact - c) / core
                if hull_entry(s0, s0 + d * 25.0 / core) <= 1.0:
                    W['coreReached'] = True
                    if struck[2] == 'PortDrive': self.port = max(0.0, self.port - W['through'] * 1.75)
                    else: self.stbd = max(0.0, self.stbd - W['through'] * 1.75)
            W['hitT'] = self.elapsed + STEP; W['hitWorld'] = (self.hp + Rf @ contact).tolist(); W['dirShip'] = unit(lt - lf).tolist()
            return 'HullHit'
        if to @ (to - frm) > 0 or W['rem'] <= 0: return 'ClearPass'
        return None

    # ---- Step
    def step(self, drive, thrust):
        rng = np.linalg.norm(self.rp - self.hp); visible = rng <= (3200.0 if self.tracking else 2750.0)
        if visible: self.tracking = True; self.last_seen = self.hp.copy(); self.obs_v = self.hv.copy(); self.unseen = self.search = 0.0
        else:
            self.unseen += STEP
            if self.unseen >= 1.0: self.tracking = False
        prev_r, prev_h = self.rp.copy(), self.hp.copy()
        observed = self.last_seen + self.obs_v * min(self.unseen, 5.0)
        lead = min(12.0, np.linalg.norm(observed - prev_r) / 125.0) if self.tracking else 0.0
        aim = observed + self.obs_v * lead
        correction = (unit(aim - prev_r) * 125.0 - self.rv) / (3.0 * STEP)
        self.aim_interceptor(visible)
        self.rp, self.rv = move(self.rp, self.rv, correction, (3.0, 125.0)); self.hp, self.hv = move(self.hp, self.hv, thrust, drive)
        if self.first != 'Pursuing': self.impact_age += STEP
        else:
            r = self.advance_incoming(prev_h)
            if r: self.first = r; self.log.append({'t': round(self.elapsed + STEP, 2), 'kind': 'FirstShot', 'result': r, 'plate': self.w['plate'], 'port': self.port})
        if seg_dist(np.zeros(3), prev_h - prev_r, self.hp - self.rp) <= 22.0: self.result = 'Intercepted'; return
        if seg_dist(GATE, prev_h, self.hp) <= GATE_R: self.result = 'Patrol'; return
        if self.hp[0] > GATE[0] + GATE_R: self.result = 'MissedGate'; return
        if not self.tracking:
            self.search += np.linalg.norm(self.rp - prev_r)
            if self.search >= 950.0 or np.linalg.norm(observed - self.rp) <= 35.0: self.result = 'LostContact'

    # ---- FPractice::Advance (one 0.02 s step, navigation on)
    def advance(self, crew_present=None):
        if self.result != 'Pursuing': return
        if crew_present is not None: self.crew = crew_present
        self.tick_patch()
        acc, lim = hauler(1.0, self.available()); turn = 8.0 * acc
        to_gate = GATE - self.hp; spd = np.linalg.norm(self.hv)
        aim = to_gate - self.hv * min(2.0, 0.35 * np.linalg.norm(to_gate) / max(1.0, spd)); dp, dy = rotation(aim)
        steer = 2.5 if not self.balanced else turn
        ystep = min(max(norm_axis(dy - self.heading[1]), -steer * STEP), steer * STEP)
        pstep = min(max(dp - self.heading[0], -turn * STEP), turn * STEP)
        imb = 0.0 if self.balanced else self.port - self.stbd
        self.heading[1] = norm_axis(self.heading[1] + ystep + 15.0 * imb * 1.0 * STEP); self.heading[0] = min(max(self.heading[0] + pstep, -85.0), 85.0)
        thrust = rotm(self.heading[1], self.heading[0])[:, 0]
        self.step((acc, lim), thrust); self.elapsed = round(self.elapsed + STEP, 6)
        rel = rotm(self.heading[1], self.heading[0]).T @ (GATE - self.hp)
        self.samples.append({'t': self.elapsed, 'hp': self.hp.tolist(), 'hv': self.hv.tolist(), 'rp': self.rp.tolist(), 'rv': self.rv.tolist(), 'yaw': self.heading[1], 'pitch': self.heading[0],
                             'port': self.port, 'stbd': self.stbd, 'balanced': self.balanced, 'available': self.available(), 'stage': self.stage, 'speed': float(np.linalg.norm(self.hv)),
                             'range': float(np.linalg.norm(self.rp - self.hp)), 'gateShip': rel.tolist(), 'gateLateral': float(math.hypot(self.hp[1], self.hp[2])),
                             'round': self.w['pos'].tolist() if self.w['fired'] and self.first == 'Pursuing' else None, 'result': self.result})


def run(plan, arrival=ARRIVAL_SHIPPING, tmax=120.0):
    """plan: callable(drill, phase) issuing commands between steps; arrival: Elapsed at which the dispatched engineer is present"""
    d = Drill(); dispatched_at = None
    while d.result == 'Pursuing' and d.elapsed < tmax - 1e-9:
        plan(d)
        if d.stage == 'EnRoute' and dispatched_at is None: dispatched_at = d.elapsed
        present = None
        if dispatched_at is not None and not d.operator and d.stage != 'Limited':
            present = d.elapsed + STEP >= arrival - 1e-9
        d.advance(present)
    return d


def summary(d):
    W = d.w
    return {'result': d.result, 'end': d.elapsed, 'endPos': d.hp.tolist(), 'endSpeed': float(np.linalg.norm(d.hv)), 'gateMissM': float(math.hypot(d.hp[1], d.hp[2])),
            'rangeEnd': float(np.linalg.norm(d.rp - d.hp)), 'log': d.log, 'aimHeld': W['aimHeld'], 'fireT': W['fireT'], 'hitT': W['hitT'], 'plate': W['plate'], 'through': W['through'],
            'integrity': W['integrity'], 'contactShip': W['contact'].tolist() if W['contact'] is not None else None, 'dirShip': W.get('dirShip'), 'hitWorld': W.get('hitWorld'),
            'launch': W['launch'].tolist() if W['launch'] is not None else None, 'coreReached': W.get('coreReached'), 'incidence': W.get('incidence')}


def on_hit(fn):
    state = {'done': False}
    def plan(d):
        if not state['done'] and d.first == 'HullHit': state['done'] = True; fn(d)
    return plan


def seq(*steps):
    """steps: (condition(d) -> bool, action(d)) executed once each, in order"""
    idx = {'i': 0}
    def plan(d):
        while idx['i'] < len(steps) and steps[idx['i']][0](d): steps[idx['i']][1](d); idx['i'] += 1
    return plan


HIT = lambda d: d.first == 'HullHit'
def at_t(t): return lambda d: d.elapsed >= t - 1e-9
def stage_is(s): return lambda d: d.stage == s


def first_hit(s):
    """the branch's first hull hit as logged by the drill: (time s, struck part, port output right after it)"""
    e = next((e for e in s['log'] if e['kind'] == 'FirstShot'), None)
    return None if e is None else {'t': e['t'], 'result': e['result'], 'plate': e['plate'], 'port': e['port']}


def shared_hit_mismatches(S, ref='A', tol=1e-12):
    """E325-01: every branch must see the same round until the hit - the same first-hit time, the same struck part and the same port
    output after it. Returns [] or one entry per differing field; a missing first hit is a mismatch too."""
    r0 = first_hit(S[ref]); out = []
    if r0 is None or r0['result'] != 'HullHit': return [(ref, 'result', r0, 'HullHit')]
    for k, s in S.items():
        h = first_hit(s)
        if h is None: out.append((k, 'missing', None, r0)); continue
        if h['result'] != r0['result']: out.append((k, 'result', h['result'], r0['result']))
        if abs(h['t'] - r0['t']) > tol: out.append((k, 't', h['t'], r0['t']))
        if h['plate'] != r0['plate']: out.append((k, 'plate', h['plate'], r0['plate']))
        if abs(h['port'] - r0['port']) > tol: out.append((k, 'port', h['port'], r0['port']))
    return out


if __name__ == '__main__':
    B = {}
    # A 配平 + 派轮机员: the Patch323 audit order (balance + dispatch on the hit step, authorize 0.8 s after Permission)
    B['A'] = run(seq((HIT, lambda d: (d.trim(True), d.command('dispatch'))), (stage_is('Permission'), lambda d: None),
                     (at_t(ARRIVAL_SHIPPING + 0.8), lambda d: d.command('authorize'))))
    # M 不配平 + 船长接手: the audit's restart path (take + authorize on the hit step; Isolated + 70 steps; bypass)
    iso = {}
    B['M'] = run(seq((HIT, lambda d: (d.command('take'), d.command('authorize'))), (stage_is('Isolated'), lambda d: iso.setdefault('t', d.elapsed)),
                     (lambda d: 't' in iso and d.elapsed >= iso['t'] + 1.4 - 1e-9, lambda d: d.command('bypass'))))
    # T 只配平, 不抢修
    B['T'] = run(seq((HIT, lambda d: d.trim(True))))
    # N 不配平, 不抢修
    B['N'] = run(lambda d: None)
    # P 配平 + 船长接手 (未招募轮机员): take + authorize on the hit step, bypass on the Isolated step
    B['P'] = run(seq((HIT, lambda d: (d.trim(True), d.command('take'), d.command('authorize'))), (stage_is('Isolated'), lambda d: d.command('bypass'))))
    # D 不配平 + 派轮机员 (arrival as measured)
    B['D'] = run(seq((HIT, lambda d: d.command('dispatch')), (at_t(ARRIVAL_SHIPPING + 0.8), lambda d: d.command('authorize'))))
    S = {k: summary(v) for k, v in B.items()}
    # the shared shot: every branch sees the same round until the hit (E325-01: the old one-line assert ended in "or True")
    bad = shared_hit_mismatches(S); assert not bad, bad
    # catch threshold: with trim + dispatch, the latest authorization (engineer present at the measured time) that still reaches the gate
    lat = None
    for ta in np.arange(ARRIVAL_SHIPPING + 0.8, 60.0, 0.5):
        r = run(seq((HIT, lambda d: (d.trim(True), d.command('dispatch'))), (at_t(float(ta)), lambda d: d.command('authorize'))))
        if r.result == 'Patrol': lat = (round(float(ta), 2), r.elapsed)
        else: break
    # latest engineer arrival (authorize on arrival) that still reaches the gate with trim
    late = None
    for ar in np.arange(ARRIVAL_SHIPPING, 60.0, 0.5):
        r = run(seq((HIT, lambda d: (d.trim(True), d.command('dispatch'))), (stage_is('Permission'), lambda d: d.command('authorize'))), arrival=float(ar))
        if r.result == 'Patrol': late = (round(float(ar), 2), r.elapsed)
        else: break
    check = {'stationSpeed': next(s['speed'] for s in B['A'].samples if abs(s['t'] - SHIPPING['station']) < 1e-6),
             'bypassSpeed': next(s['speed'] for s in B['A'].samples if abs(s['t'] - SHIPPING['bypass']) < 1e-6),
             'limitedSpeed': next(s['speed'] for s in B['A'].samples if abs(s['t'] - SHIPPING['limited']) < 1e-6)}
    out = {'generator': 'dp_sim.py', 'installed': 'WayfarerPursuit.cpp/.h MAIN323 (FPractice patch, PatchCommand, TickPatch, AdvanceIncoming, Advance TwinDrive)',
           'shipping': SHIPPING, 'arrivalShipping': ARRIVAL_SHIPPING, 'gate': {'centre': GATE.tolist(), 'radius': GATE_R}, 'summary': S, 'shippingCheck': check,
           'latestAuthorize': lat, 'latestArrival': late, 'samples': {k: v.samples for k, v in B.items()}}
    json.dump(out, open(sys.argv[1], 'w', encoding='utf-8'), ensure_ascii=False, default=float)
    for k, s in S.items():
        print(k, s['result'], 'end %.2f speed %.2f lateral %.2f range %.0f' % (s['end'], s['endSpeed'], s['gateMissM'], s['rangeEnd']))
        print('   ', [(e['t'], e['kind'], round(e.get('port', -1), 5) if 'port' in e else '') for e in s['log']])
    a = S['A']; print('aim held %.2f fire %.2f hit %.2f plate %s through %.5f integrity %.3f core %s contact %s' % (a['aimHeld'], a['fireT'], a['hitT'], a['plate'], a['through'], a['integrity'], a['coreReached'], np.round(a['contactShip'], 3)))
    print('shipping check', check, 'latest authorize', lat, 'latest arrival', late)
