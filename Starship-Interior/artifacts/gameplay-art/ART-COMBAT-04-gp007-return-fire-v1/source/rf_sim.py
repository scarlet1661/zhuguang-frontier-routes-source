# ART-COMBAT-04 (Claude): GP007's first round of return fire on the full-load K-01 - two branches from ONE start, on the installed MAIN319
# pursuit integrator (Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerPursuit.cpp, ported line for line):
#   step 0.02 s; Move(): velocity += thrust * accel * step, clamped to max(|old|, limit), trapezoid position; FPractice start: hauler at
#   the origin, GP007 2400 m dead astern, both 80 m/s; full load {2, 120} (Hauler(1, 1)), raider {3, 125}; raider steering = lead pursuit
#   (Lead = min(12, dist / 125)), correction / (3 step); firing solution = visible, range <= 2150 m, raider velocity within acos(.94) of
#   the line of sight, held 2 s (installed result: Intercepted at 39.50 s on the desktop, MAIN319 defense-review.json).
#   Straight escape ("满载直逃"): navigation thrust toward +X, no own fire (the T2 FireControl only runs when authorised).
# PROPOSALS for the next stage (MAIN319 leaves GP007 return fire to it), all marked in the output:
#   P1 when the installed solution becomes stable the GP007 fires one burst instead of ending the run: 4 rounds from its two forward muzzles
#      (GP007-P1 markers), alternating, 0.12 s apart, 920 m/s relative to it (the T2 ShotSpeed), aimed at the lead of the K-01 centre that
#      its sensors give - the K-01 velocity averaged over the 2 s aim - plus a fixed 0.8 mrad ring. From the moment the solution starts its
#      nose turns to that lead at 60 deg/s (attitude only; the installed velocity steering is unchanged). Rounds fly straight, 3.1 s life.
#   P2 branch D ("规避"): 0.5 s after the solution starts (the aim cue) navigation side-thrusts to starboard at the full 2 m/s2 - a world
#      thrust command like the installed defend slip - until the last round has passed; heading unchanged. Branch H holds the course.
# Hits are first estimated against the K-01 AABB here; fb-style BVH tests on the frozen hull in rf_render.py are the ones that count.
# Metres and seconds; world = the hauler's start frame (+X its heading, +Y starboard, +Z up, UE senses).
# Usage: python rf_sim.py <out json>
import sys, json, math
import numpy as np
STEP = 0.02
HAUL = (2.0, 120.0); RAID = (3.0, 125.0)
START = {'hauler': {'p': [0.0, 0.0, 0.0], 'v': [80.0, 0.0, 0.0]}, 'raider': {'p': [-2400.0, 0.0, 0.0], 'v': [80.0, 0.0, 0.0]}}
FIRE = {'rounds': 4, 'spacingS': 0.12, 'muzzleMps': 920.0, 'dispersionMrad': 0.8, 'phase': 0.125, 'lifeS': 3.1, 'aimWindowS': 2.0, 'noseRateDegS': 60.0}
EVADE = {'reactionS': 0.5, 'thrust': [0.0, 1.0, 0.0]}
TAIL_S = 3.2
GP7_MUZZLE = {'muzzle_l': np.array([5.377522, -0.124496, -1.134294]), 'muzzle_r': np.array([5.377522, 0.124496, -1.134294])}   # c01_common, m
HULL = (np.array([-12.43, -6.63, -1.645]), np.array([10.678, 7.26, 4.113]))                                                    # K-01 AABB, m
EYE = np.array([7.25, 0.0, 1.87])                                                                                              # seat eye, m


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
    if ang <= max_deg or ang < 1e-9: return b
    axis = unit(np.cross(a, b)); th = math.radians(max_deg)
    return unit(a * math.cos(th) + np.cross(axis, a) * math.sin(th) + axis * (axis @ a) * (1 - math.cos(th)))


def lead_dir(src, src_v, tgt, tgt_v, speed):
    """the T2 FireControl solve |r + d t| = speed t, d = target drift relative to the shooter"""
    r = tgt - src; d = tgt_v - src_v; A = speed * speed - d @ d; B = r @ d; t = (B + math.sqrt(B * B + A * (r @ r))) / A
    return unit(r + d * t), t


def slab(p0, d, lo, hi):
    t0, t1 = 0.0, 1e9
    for k in range(3):
        if abs(d[k]) < 1e-12:
            if not lo[k] <= p0[k] <= hi[k]: return None
            continue
        a, b = (lo[k] - p0[k]) / d[k], (hi[k] - p0[k]) / d[k]; t0, t1 = max(t0, min(a, b)), min(t1, max(a, b))
    return t0 if t0 <= t1 else None


def run(branch):
    hp, hv = np.array(START['hauler']['p']), np.array(START['hauler']['v']); rp, rv = np.array(START['raider']['p']), np.array(START['raider']['v'])
    nose = unit(rv); t = 0.0; infire = 0.0; sol_t = None; fire_t = None; stop_t = 80.0; evade_done = False
    rounds, events, samples, hv_hist = [], [], [], []
    while t < stop_t - 1e-9:
        rng = np.linalg.norm(rp - hp)
        aim = hp + hv * min(12.0, rng / 125.0)                                                   # installed: visible -> observed = hauler
        r_thrust = clamp((unit(aim - rp) * 125.0 - rv) / (3.0 * STEP) / RAID[0], 1.0)
        h_thrust = clamp((np.array([1.0, 0, 0]) * HAUL[1] - hv) / (HAUL[0] * STEP), 1.0)    # navigation toward +X
        evading = branch == 'D' and sol_t is not None and t >= sol_t + EVADE['reactionS'] - 1e-9 and not evade_done
        if evading:                                                                               # replaces the navigation command, which
            h_thrust = np.array(EVADE['thrust'])                                                  # would cancel any lateral drift
        prev_h, prev_hv = hp.copy(), hv.copy()
        rp, rv = move(rp, rv, r_thrust, RAID); hp, hv = move(hp, hv, h_thrust, HAUL); t = round(t + STEP, 6)
        hv_hist.append((t, hv.copy()))
        rng = np.linalg.norm(rp - hp)
        aligned = float(unit(rv) @ unit(hp - rp)); can = rng <= 2150.0 and aligned > 0.94 and fire_t is None
        if can and sol_t is None:
            sol_t = t; events.append({'t': t, 'kind': 'RaiderSolutionStarted', 'rangeM': rng, 'installed': True})
            if branch == 'D': events.append({'t': round(t + EVADE['reactionS'], 6), 'kind': 'EvadeStarted', 'thrust': EVADE['thrust'], 'proposal': 'P2'})
        if not can and fire_t is None and infire > 0:
            events.append({'t': t, 'kind': 'RaiderSolutionReset', 'installed': True})
        infire = infire + STEP if can else (infire if fire_t is not None else 0.0)        # installed: any break resets the 2 s hold
        # P1: the nose follows the gun lead from the start of the solution
        if sol_t is not None:
            win = [v for tt, v in hv_hist if tt >= t - FIRE['aimWindowS'] - 1e-9]; v_obs = np.mean(win, axis=0)
            d, tof = lead_dir(rp + rot(*angles(nose)) @ GP7_MUZZLE['muzzle_l'], rv, hp, v_obs, FIRE['muzzleMps']); nose = slerp_dir(nose, d, FIRE['noseRateDegS'] * STEP)
        else:
            nose = unit(rv)
        if fire_t is None and infire >= 2.0 - 1e-9:
            fire_t = t; stop_t = t + TAIL_S
            events.append({'t': t, 'kind': 'RaiderSolutionStable', 'heldS': 2.0, 'rangeM': rng, 'installed': 'Result = Intercepted (P1: fires instead)'})
            for i in range(FIRE['rounds']):
                rounds.append({'i': i, 'muzzle': 'muzzle_l' if i % 2 == 0 else 'muzzle_r', 'tFire': round(t + i * FIRE['spacingS'], 6)})
        for rd in rounds:
            if 'p' not in rd and t >= rd['tFire'] - 1e-9:
                Rn = rot(*angles(nose)); mz = rp + Rn @ GP7_MUZZLE[rd['muzzle']]
                win = [v for tt, v in hv_hist if tt >= t - FIRE['aimWindowS'] - 1e-9]; v_obs = np.mean(win, axis=0)
                d, tof = lead_dir(mz, rv, hp, v_obs, FIRE['muzzleMps'])
                u1 = unit(np.cross(d, [0, 0, 1.0])); u2 = np.cross(u1, d); ang = 2 * math.pi * (rd['i'] / FIRE['rounds'] + FIRE['phase'])
                d = unit(d + (u1 * math.cos(ang) + u2 * math.sin(ang)) * FIRE['dispersionMrad'] * 1e-3)
                rd.update(p=mz.copy(), v=rv + d * FIRE['muzzleMps'], p0=mz.copy(), t0=t, tofPredicted=tof, vObserved=v_obs.tolist(), noseErrDeg=math.degrees(math.acos(np.clip(unit(Rn[:, 0]) @ d, -1, 1))))
                events.append({'t': t, 'kind': 'RaiderRoundFired', 'round': rd['i'], 'muzzle': rd['muzzle'], 'proposal': 'P1'})
            elif 'p' in rd and not rd.get('done'):
                q0 = rd['p']; rd['p'] = q0 + rd['v'] * STEP
                rel0, rel1 = q0 - prev_h, rd['p'] - hp                                            # ship frame = world here (heading 0)
                if rd.get('aabb') is None:
                    s = slab(rel0, rel1 - rel0, *HULL)
                    if s is not None and s <= 1.0:
                        rd['aabb'] = (rel0 + (rel1 - rel0) * s).tolist(); rd['tAabb'] = t
                if t - rd['t0'] >= FIRE['lifeS'] - 1e-9: rd['done'] = True
        if evading and rounds and all('p' in rd and (rd['p'] - hp)[0] > 30.0 for rd in rounds):
            evade_done = True; events.append({'t': t, 'kind': 'EvadeEnded', 'proposal': 'P2'})
        samples.append({'t': t, 'hp': hp.tolist(), 'hv': hv.tolist(), 'rp': rp.tolist(), 'rv': rv.tolist(), 'nose': nose.tolist(), 'rangeM': rng,
                        'openingMps': float((hv - rv) @ unit(hp - rp)), 'inFiringSolution': infire, 'aligned': aligned, 'evading': bool(evading),
                        'hThrust': h_thrust.tolist(), 'rounds': [{'i': rd['i'], 'p': rd['p'].tolist()} for rd in rounds if 'p' in rd]})
    for rd in rounds:
        for k in ('p', 'v', 'p0'):
            if k in rd: rd[k] = rd[k].tolist()
    return {'events': events, 'samples': samples, 'rounds': rounds, 'solutionT': next(e['t'] for e in events if e['kind'] == 'RaiderSolutionStarted'), 'fireT': fire_t}


def at(r, t):
    return min(r['samples'], key=lambda s: abs(s['t'] - t))


if __name__ == '__main__':
    br = {b: run(b) for b in ('D', 'H')}
    D, H = br['D'], br['H']
    assert abs(D['solutionT'] - H['solutionT']) < 1e-9, 'the branches must share the aim moment'
    # K1 shared (aimed, before the evasion), D2 / H2 just after the first round leaves; results while the second round is fresh:
    # D3 when its head is 30 m ahead of the seat eye (the closest pass that still reads in the windshield, the first one beyond it),
    # H3 0.04 s after it reaches the hull (the first hit 0.12 s older, rounds 3 / 4 still incoming)
    keys = {'K1': round(H['solutionT'] + 0.4, 2), 'D2': round(D['fireT'] + 0.06, 2), 'H2': round(H['fireT'] + 0.06, 2)}
    keys['D3'] = next(s['t'] for s in D['samples'] if len(s['rounds']) >= 2 and (np.array(s['rounds'][1]['p']) - s['hp'])[0] > EYE[0] + 30.0)
    r1 = next(rd for rd in H['rounds'] if rd['i'] == 1); assert r1.get('tAabb'), 'round 2 of the held branch must reach the hull'
    keys['H3'] = round(r1['tAabb'] + 0.04, 2)
    out = {'generator': 'rf_sim.py', 'installed': 'WayfarerPursuit.cpp (MAIN319) Step / Move / Hauler(1,1) / FPractice start / firing solution',
           'start': START, 'proposals': {'P1': FIRE, 'P2': EVADE}, 'keys': keys, 'branches': br}
    json.dump(out, open(sys.argv[1], 'w', encoding='utf-8'), ensure_ascii=False)
    print('keys', keys)
    for b, r in br.items():
        print(b, 'solution %.2f fire %.2f' % (r['solutionT'], r['fireT']))
        for e in r['events']: print('   %6.2f %s' % (e['t'], {k: (round(v, 2) if isinstance(v, float) else v) for k, v in e.items() if k != 't'}))
        for k, tt in keys.items():
            if k[0] in (b, 'K'):
                s = at(r, tt); print('   %s t %.2f rng %.1f open %.1f haulerY %.2f vy %.2f' % (k, s['t'], s['rangeM'], s['openingMps'], s['hp'][1], s['hv'][1]))
        for rd in r['rounds']:
            print('   round', rd['i'], rd['muzzle'], 'fire %.2f tof %.2f aabb %s noseErr %.2f' % (rd['tFire'], rd['tofPredicted'], rd.get('aabb') and [round(v, 2) for v in rd['aabb']], rd['noseErrDeg']))
