# ART-COMBAT-03 (Claude): 4B first unshielded self-defence exchange - two branches from ONE start, on the installed pursuit integrator.
# Ported line for line from Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerPursuit.cpp (MAIN318):
#   step 0.02 s; Move(): velocity += thrust * accel * step, clamped to max(|old|, limit), trapezoid position; hauler full load = {2, 120}
#   (Hauler(1, 1)), raider = {3, 125}; raider steering = lead pursuit (Lead = min(12, dist / 125)), correction / (3 step);
#   firing solution = visible, range <= 2150 m, raider velocity within acos(.94) of the line of sight, held 2 s -> Intercepted.
# START: both ships at their top speed (full-load hauler 120 m/s as on the MAIN318 seat capture, GP007 125 m/s on its pursuit line), the
# GP007 2.4 km out (the range of the MAIN318 first-contact capture) on the starboard quarter, 10 deg low.
# 4B PROPOSALS on top (all marked in the output):
#   P1 the raider keeps itself 10 deg below the hauler (the dorsal turret's hull shadow, 舰载武器与防护 §二 "从盲区接近"): its aim point is
#      lowered so the relative elevation stays at -10 deg; everything else in the steering is the installed rule.
#   P2 branch B: at 6 s the player stops thrust and turns with A/D and the arrow keys at the installed manual rate (8 * accel = 16 deg/s
#      for full load): 152 deg right, then the nose 15 deg down, until the chaser sits in the windshield above the bow line. Speed is kept.
#   P3 self-defence is authorised in both branches at 6 s. The fire control fires one burst once the target has been inside the turret
#      envelope with a clear line for 0.5 s: 6 rounds, alternating barrels, 0.1 s apart, 1200 m/s relative to the hauler, aimed at the
#      constant-velocity lead of the observed raider plus a fixed ring dispersion (6 mrad). A blocked line never fires (reason HullOcclusion).
#   P4 a round that passes within 40 m of the raider without touching it suppresses it: its firing solution resets and it breaks off for
#      15 s, thrusting at its full 3 m/s2 half away from the hauler, half sideways (away from where the round passed); its nose turns to the
#      burn at 60 deg/s.
#   P5 branch A: when the installed solution becomes stable (Intercepted) the GP007 fires one burst from its own muzzles: 4 rounds,
#      alternating, 0.25 s apart, 1200 m/s relative to it, aimed at the lead of the hauler centre plus a 3 mrad ring.
# The hull-block test here is an analytic envelope; fb_render.py re-tests every sample against the frozen K-01 hull (BVH) and that result
# is the one that counts. Metres and seconds; world frame = the hauler's start frame (+X its heading, +Y starboard, +Z up, UE senses).
# Usage: python fb_sim.py <out json>
import sys, json, math
import numpy as np
STEP = 0.02
HAUL = (2.0, 120.0); RAID = (3.0, 125.0)
START = {'hauler': {'p': [0.0, 0.0, 0.0], 'v': [120.0, 0.0, 0.0]}, 'raider': {'rangeM': 2400.0, 'azDeg': 150.0, 'elDeg': -10.0, 'speed': 125.0}}
HOLD_EL = -10.0; DECIDE_T = 6.0; TURN = {'yawDeg': 152.0, 'pitchDeg': -15.0, 'rateDegS': 16.0}
BURST = {'rounds': 6, 'spacingS': 0.1, 'muzzleMps': 1200.0, 'settleS': 0.5, 'maxRangeM': 2500.0, 'dispersionMrad': 6.0, 'phase': 0.11}
ENEMY = {'rounds': 4, 'spacingS': 0.25, 'muzzleMps': 1200.0, 'dispersionMrad': 3.0, 'phase': 0.3}
SUPPRESS_M = 40.0; BREAK_S = 15.0; NOSE_RATE = 60.0; TAIL_S = 3.0
LIMIT_EL = (-5.0, 75.0); LIMIT_YAW = 175.0
PIVOT = np.array([-3.0, 0.0, 4.73]); MUZZLES = {'muzzle_l': np.array([-1.2, -0.10, 4.73]), 'muzzle_r': np.array([-1.2, 0.10, 4.73])}   # m, ship frame (T2, el 0)
GP7_MUZZLE = {'muzzle_l': np.array([5.377522, -0.124496, -1.134294]), 'muzzle_r': np.array([5.377522, 0.124496, -1.134294])}            # c01_common, m
HULL = (np.array([-12.43, -6.63, -1.645]), np.array([10.678, 7.26, 4.113]))                                                              # K-01 AABB, m
EYE = np.array([7.25, 0.0, 1.87])                                                                                                        # seat eye, m


def rot(yaw, pitch):
    cy, sy, cp, sp = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    return np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1.0]]) @ np.array([[cp, 0, -sp], [0, 1.0, 0], [sp, 0, cp]])


def angles(v):
    v = np.asarray(v, float); return math.degrees(math.atan2(v[1], v[0])), math.degrees(math.atan2(v[2], math.hypot(v[0], v[1])))


def clamp(v, m):
    n = np.linalg.norm(v); return v * (m / n) if n > m and n > 0 else v


def unit(v):
    n = np.linalg.norm(v); return v / n if n > 1e-12 else v * 0


def move(p, v, thrust, drive):
    old = v.copy(); nxt = old + clamp(thrust, 1.0) * (drive[0] * STEP); nxt = clamp(nxt, max(np.linalg.norm(old), drive[1]))
    return p + (old + nxt) * (0.5 * STEP), nxt


def slerp_dir(a, b, max_deg):
    a, b = unit(a), unit(b); ang = math.degrees(math.acos(np.clip(a @ b, -1, 1)))
    if ang <= max_deg or ang < 1e-9:
        return b
    axis = unit(np.cross(a, b)); th = math.radians(max_deg)
    return unit(a * math.cos(th) + np.cross(axis, a) * math.sin(th) + axis * (axis @ a) * (1 - math.cos(th)))


def aim_with_dispersion(src, src_v, tgt, tgt_v, speed, i, n, mrad, phase):
    tof = np.linalg.norm(tgt - src) / speed
    for _ in range(5):
        lead_pt = tgt + tgt_v * tof; rel = lead_pt - src - src_v * tof; tof = np.linalg.norm(rel) / speed
    d = unit(rel); u1 = unit(np.cross(d, [0, 0, 1.0])); u2 = np.cross(u1, d)
    ang = 2 * math.pi * (i / n + phase); mag = mrad * 1e-3 * (1.0 + 0.5 * (i % 3) / 2)                 # fixed ring pattern
    return unit(d + (u1 * math.cos(ang) + u2 * math.sin(ang)) * mag), lead_pt


def slab(p0, d, lo, hi):
    """ray (p0 + s d, s >= 0) against an AABB: entry s or None"""
    t0, t1 = 0.0, 1e9
    for k in range(3):
        if abs(d[k]) < 1e-12:
            if not lo[k] <= p0[k] <= hi[k]: return None
            continue
        a, b = (lo[k] - p0[k]) / d[k], (hi[k] - p0[k]) / d[k]; t0, t1 = max(t0, min(a, b)), min(t1, max(a, b))
    return t0 if t0 <= t1 else None


def run(branch):
    hp = np.array(START['hauler']['p']); hv = np.array(START['hauler']['v']); S = START['raider']
    a, e = math.radians(S['azDeg']), math.radians(S['elDeg'])
    rp = S['rangeM'] * np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
    lead0 = hp + hv * min(12.0, S['rangeM'] / 125.0); lead0[2] += math.tan(math.radians(HOLD_EL)) * math.hypot(*rp[:2])
    rv = unit(lead0 - rp) * S['speed']; nose = unit(rv)                    # already on its pursuit line at its top speed
    yaw = pitch = 0.0; t = 0.0; infire = 0.0; result = 'pursuing'; stop_t = 60.0
    rounds, erounds, events, samples = [], [], [], []
    clear_since = None; break_until = None; break_dir = None; fired = False; solution_start = None; stable_t = None
    while t < stop_t - 1e-9:
        rng = np.linalg.norm(rp - hp); suppressed = break_until is not None and t < break_until
        # ---- raider steering (installed rule + P1; P4 break overrides)
        if suppressed:
            r_thrust = break_dir
        else:
            aim = hp + hv * min(12.0, rng / 125.0)
            aim = aim + np.array([0, 0, math.tan(math.radians(HOLD_EL)) * math.hypot(*(rp - hp)[:2])])   # P1
            r_thrust = clamp((unit(aim - rp) * 125.0 - rv) / (3.0 * STEP) / RAID[0], 1.0)
        # ---- hauler: forward thrust to its limit; B coasts and turns from DECIDE_T (P2)
        if branch == 'B' and t >= DECIDE_T - 1e-9:
            h_thrust = np.zeros(3); step = TURN['rateDegS'] * STEP
            if yaw < TURN['yawDeg']: yaw = min(TURN['yawDeg'], yaw + step)          # A/D first, then the nose goes down
            else: pitch = max(TURN['pitchDeg'], pitch - step)
        else:
            h_thrust = clamp((np.array([1.0, 0, 0]) * HAUL[1] - hv) / (HAUL[0] * STEP), 1.0)
        prev_r = rp.copy(); prev_h = hp.copy()
        rp, rv = move(rp, rv, r_thrust, RAID); hp, hv = move(hp, hv, h_thrust, HAUL); t = round(t + STEP, 6)
        R = rot(yaw, pitch); los = rp - hp; rng = np.linalg.norm(los)
        d_ship = R.T @ los; tyaw, tel = angles(d_ship - PIVOT); blocked = tel < -6.5
        in_env = (not blocked) and LIMIT_EL[0] + 1 <= tel <= LIMIT_EL[1] and abs(tyaw) <= LIMIT_YAW - 2
        # ---- raider nose: velocity while pursuing (installed presentation), on the hauler once stable (P5), on the burn while breaking (P4)
        if suppressed:
            nose = slerp_dir(nose, break_dir, NOSE_RATE * STEP)
        elif stable_t is not None:
            nose = slerp_dir(nose, unit(hp - rp), NOSE_RATE * STEP)
        else:
            nose = unit(rv)
        # ---- installed firing solution (suppressed during the P4 break)
        aligned = float(unit(rv) @ unit(hp - rp))
        can = rng <= 2150.0 and aligned > 0.94 and not suppressed and stable_t is None
        if can and solution_start is None:
            solution_start = t; events.append({'t': t, 'kind': 'RaiderSolutionStarted', 'rangeM': rng, 'installed': True})
        if not can and stable_t is None:
            solution_start = None
        infire = infire + STEP if can else (infire if stable_t is not None else 0.0)
        if stable_t is None and infire >= 2.0 - 1e-9:
            stable_t = t; result = 'intercepted'; stop_t = t + TAIL_S
            events.append({'t': t, 'kind': 'RaiderSolutionStable', 'heldS': 2.0, 'rangeM': rng, 'installed': 'Result = Intercepted'})
            for i in range(ENEMY['rounds']):
                erounds.append({'i': i, 'muzzle': 'muzzle_l' if i % 2 == 0 else 'muzzle_r', 'tFire': t + i * ENEMY['spacingS']})
        # ---- P3 own fire control
        if t >= DECIDE_T - 1e-9 and not fired and stable_t is None:
            if in_env and rng <= BURST['maxRangeM']:
                clear_since = t if clear_since is None else clear_since
                if t - clear_since >= BURST['settleS'] - 1e-9:
                    fired = True; events.append({'t': t, 'kind': 'TurretBurst', 'rangeM': rng, 'aimShipDeg': [tyaw, tel]})
                    for i in range(BURST['rounds']):
                        rounds.append({'i': i, 'muzzle': 'muzzle_l' if i % 2 == 0 else 'muzzle_r', 'tFire': t + i * BURST['spacingS']})
            else:
                clear_since = None
        # ---- rounds (straight lines from launch)
        for rd in rounds:
            if 'p' not in rd and t >= rd['tFire'] - 1e-9:
                mz = hp + R @ MUZZLES[rd['muzzle']]
                d, lead_pt = aim_with_dispersion(mz, hv, rp, rv, BURST['muzzleMps'], rd['i'], BURST['rounds'], BURST['dispersionMrad'], BURST['phase'])
                rd.update(p=mz.copy(), v=hv + d * BURST['muzzleMps'], p0=mz.copy(), t0=t, closestM=1e9, leadPoint=lead_pt.tolist())
                events.append({'t': t, 'kind': 'TurretRound', 'round': rd['i'], 'muzzle': rd['muzzle']})
            elif 'p' in rd:
                q0 = rd['p']; rd['p'] = q0 + rd['v'] * STEP
                r0, r1 = q0 - prev_r, rd['p'] - rp; dd = r1 - r0; s = 0.0 if dd @ dd < 1e-12 else min(1.0, max(0.0, -(r0 @ dd) / (dd @ dd)))
                c = np.linalg.norm(r0 + dd * s)
                if c < rd['closestM']: rd['closestM'] = float(c); rd['tClosest'] = t; rd['closestRel'] = (r0 + dd * s).tolist()
                if c <= SUPPRESS_M and break_until is None and np.linalg.norm(r1) > np.linalg.norm(r0):   # passing, moving away again
                    away = unit(rp - hp); side = unit(np.cross(away, [0, 0, 1.0]))
                    side = side if side @ np.array(rd['closestRel']) <= 0 else -side
                    break_dir = unit(0.71 * away + 0.71 * side); break_until = t + BREAK_S; infire = 0.0; solution_start = None
                    stop_t = break_until
                    events.append({'t': t, 'kind': 'RaiderSuppressed', 'byRound': rd['i'], 'closestM': rd['closestM'], 'breakS': BREAK_S,
                                   'breakDir': break_dir.tolist(), 'firingSolutionReset': True})
        for rd in erounds:
            if 'p' not in rd and t >= rd['tFire'] - 1e-9:
                Rn = rot(*angles(nose)); mz = rp + Rn @ GP7_MUZZLE[rd['muzzle']]
                d, lead_pt = aim_with_dispersion(mz, rv, hp, hv, ENEMY['muzzleMps'], rd['i'], ENEMY['rounds'], ENEMY['dispersionMrad'], ENEMY['phase'])
                v = rv + d * ENEMY['muzzleMps']; rel_p, rel_v = R.T @ (mz - hp), R.T @ (v - hv)       # straight in the (non-rotating) ship frame
                s_hit = slab(rel_p, rel_v, *HULL)
                rd.update(p=mz.copy(), v=v, p0=mz.copy(), t0=t, aabbHitS=s_hit, aabbHitShip=(rel_p + rel_v * s_hit).tolist() if s_hit is not None else None)
                events.append({'t': t, 'kind': 'RaiderRound', 'round': rd['i'], 'muzzle': rd['muzzle'], 'aabbHit': s_hit is not None})
            elif 'p' in rd:
                rd['p'] = rd['p'] + rd['v'] * STEP
        samples.append({'t': t, 'hp': hp.tolist(), 'hv': hv.tolist(), 'rp': rp.tolist(), 'rv': rv.tolist(), 'nose': nose.tolist(), 'yaw': yaw, 'pitch': pitch,
                        'rangeM': rng, 'openingMps': float((hv - rv) @ unit(hp - rp)), 'shipAzEl': list(angles(d_ship)), 'turretAzEl': [tyaw, tel],
                        'shadowBlocked': blocked, 'inEnvelope': in_env, 'aligned': aligned, 'inFiringSolution': infire, 'suppressed': suppressed,
                        'thrusting': bool(suppressed),
                        'rounds': [{'i': rd['i'], 'p': rd['p'].tolist()} for rd in rounds if 'p' in rd],
                        'enemyRounds': [{'i': rd['i'], 'p': rd['p'].tolist()} for rd in erounds if 'p' in rd]})
    if branch == 'B' and break_until is not None:
        result = 'brokeOff'
    for rd in rounds + erounds:
        for k in ('p', 'v', 'p0'):
            if k in rd: rd[k] = rd[k].tolist()
    return {'result': result, 'endT': t, 'stableT': stable_t, 'events': events, 'samples': samples, 'rounds': rounds, 'enemyRounds': erounds}


def at(r, t):
    return min(r['samples'], key=lambda s: abs(s['t'] - t))


def seat_px(R, hp, p, f=1228.74):
    d = R.T @ (np.asarray(p) - hp) - EYE
    return (960 + f * d[1] / d[0], 540 - f * d[2] / d[0]) if d[0] > 0.5 else None


def pick_keys(A, B):
    """keyframe times: K0 the decision; A1 / B1 just after the own burst; B2 the near miss; A2 / B3 when a missing enemy round streaks past
    the canopy; B4 the end of the break"""
    ev = lambda r, k: next(e for e in r['events'] if e['kind'] == k)
    tb = ev(B, 'TurretBurst')['t']; ts = ev(B, 'RaiderSuppressed')['t']
    best = None
    for s in A['samples']:
        if s['t'] < A['stableT']: continue
        R = rot(s['yaw'], s['pitch']); n = 0
        for rd, q in zip([r for r in A['enemyRounds'] if 'p0' in r], s['enemyRounds']):
            if rd['aabbHitS'] is not None: continue
            ahead = (R.T @ (np.array(q['p']) - s['hp']))[0] - EYE[0]
            p = seat_px(R, np.array(s['hp']), q['p'])
            if p and 30 < ahead < 160 and 0 < p[0] < 1920 and 0 < p[1] < 700: n += 1
        if n and (best is None or n > best[1]): best = (s['t'], n)
    tA2 = best[0] if best else A['stableT'] + 1.8
    return {'K0': DECIDE_T, 'A1': round(tb + 0.3, 2), 'B1': round(tb + 0.3, 2), 'B2': round(ts, 2), 'A2': tA2, 'B3': tA2, 'B4': round(ts + BREAK_S, 2)}


if __name__ == '__main__':
    br = {b: run(b) for b in ('A', 'B')}
    keys = pick_keys(br['A'], br['B'])
    out = {'generator': 'fb_sim.py', 'installed': 'WayfarerPursuit.cpp (MAIN318) Step / Move / Hauler(1,1) / firing solution', 'start': START,
           'proposals': {'P1holdElDeg': HOLD_EL, 'P2': {'decideT': DECIDE_T, **TURN}, 'P3': BURST, 'P4': {'suppressM': SUPPRESS_M, 'breakS': BREAK_S, 'noseRateDegS': NOSE_RATE},
                         'P5': ENEMY}, 'keys': keys, 'branches': br}
    json.dump(out, open(sys.argv[1], 'w', encoding='utf-8'), ensure_ascii=False)
    print('keys', keys)
    for b, r in br.items():
        print(b, r['result'], 'end %.2f' % r['endT'])
        for e in r['events']:
            if e['kind'] not in ('TurretRound',): print('   %6.2f %s' % (e['t'], {k: (round(v, 2) if isinstance(v, float) else v) for k, v in e.items() if k not in ('t', 'breakDir')}))
        for k, tt in keys.items():
            if (k[0] == b or k == 'K0') and tt <= r['endT'] + 1e-6:
                s = at(r, tt); R = rot(s['yaw'], s['pitch'])
                print('   %s t %6.2f rng %7.1f open %6.1f shipAzEl %7.1f %6.1f turret %6.1f %6.1f env %d inF %.2f sup %d seat %s' % (
                    k, s['t'], s['rangeM'], s['openingMps'], *s['shipAzEl'], *s['turretAzEl'], s['inEnvelope'], s['inFiringSolution'], s['suppressed'],
                    seat_px(R, np.array(s['hp']), s['rp'])))
        for rd in r['rounds']:
            print('   own round', rd['i'], rd['muzzle'], 'fire %.2f closest %.1f m' % (rd['tFire'], rd['closestM']))
        for rd in r['enemyRounds']:
            print('   enemy round', rd['i'], rd['muzzle'], 'fire %.2f aabbHit %s' % (rd['tFire'], rd.get('aabbHitShip')))
