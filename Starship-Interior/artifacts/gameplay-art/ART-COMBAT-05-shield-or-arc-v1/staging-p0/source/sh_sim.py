# ART-COMBAT-05 (Claude): the same GP007 round met two ways - the tail shield held on it, or the MAIN319 defend slip that opens the T2
# arc and takes the round on the side-aft armour. One start, one round, on the installed MAIN319 pursuit integrator
# (Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerPursuit.cpp, ported line for line):
#   0.02 s steps; FPractice start (hauler at the origin, GP007 2400 m dead astern, both 80 m/s); full load {2, 120}, raider {3, 125}; lead
#   pursuit; firing solution = 2150 m, cos .94, held 2 s. Navigation thrusts toward +X; with the fire permit ON the heading slews to 22 deg
#   at 16 deg/s ("Slip to expose the rear mount while maintaining the outbound inertial course"), OFF back to 0.
#   T2 FireControl: trunnion (-3, 0, 4.73) m, ShotSpeed 920, yaw +-175 (cable stops), pitch -7.2..75, slew 70 / 45 deg/s, on aim within
#   .08 deg, cooldown .32 s, heat +.32 (decay .28/s, max .82), 18 rounds, muzzles 1.8 m forward +-9.5 cm; DetectIncoming: the GP007
#   breaks sideways (125 m/s, 12 s) when a visible round will pass within 8 m in the next 2.8 s; its hit volume is the 6 x 3.32 x 1.285
#   m ellipsoid in its velocity frame.
# Branches from the shared aim cue: S (尾盾) the permit stays OFF - the stern stays on the GP007; T (背炮) the permit goes ON 0.1 s after
# the cue - the installed slip and fire control run.
# PROPOSALS (marked): P1 the GP007 fires one burst when its solution becomes stable (as ART-COMBAT-04: 4 rounds, 0.12 s, 920 m/s, lead from
#   the 2 s mean velocity, 0.8 mrad ring) - the slip changes only the heading, so the rounds are the same in both branches; SH the tail
#   shield candidate: emitter at the stern centre (-12.13, 0, 0.78) m, cap radius 8 m, half-angle 40 deg about the ship's -X; a round is
#   stopped where its ship-relative path first enters the sphere if that point lies inside the cone. 40 deg is the engineering candidate:
#   with the 舰载武器与防护 greybox 60 deg the 22 deg slip would still cover the first round (entry 47 deg off-axis) - both options at once,
#   which that review asks to re-check; 45 deg would leave it outside by under 2 deg.
# Metres and seconds; world = the hauler's start frame (+X heading, +Y starboard, +Z up, UE senses).
# Usage: python sh_sim.py <out json>
import sys, json, math
import numpy as np
STEP = 0.02
HAUL = (2.0, 120.0); RAID = (3.0, 125.0)
START = {'hauler': {'p': [0.0, 0.0, 0.0], 'v': [80.0, 0.0, 0.0]}, 'raider': {'p': [-2400.0, 0.0, 0.0], 'v': [80.0, 0.0, 0.0]}}
FIRE = {'rounds': 4, 'spacingS': 0.12, 'muzzleMps': 920.0, 'dispersionMrad': 0.8, 'phase': 0.125, 'lifeS': 3.1, 'aimWindowS': 2.0, 'noseRateDegS': 60.0}
SLIP = {'yawDeg': 22.0, 'rateDegS': 16.0, 'permitDelayS': 0.1}
T2 = {'trunnion': [-3.0, 0.0, 4.73], 'shotMps': 920.0, 'yawLim': 175.0, 'pitch': (-7.2, 75.0), 'slew': (70.0, 45.0), 'onAim': 0.08, 'cool': 0.32,
      'heatAdd': 0.32, 'heatDecay': 0.28, 'heatMax': 0.82, 'ammo': 18, 'life': 3.1, 'muzzle': 1.8, 'muzzleY': 0.095}
SHIELD = {'emitter': [-12.13, 0.0, 0.78], 'radius': 8.0, 'halfAngleDeg': 40.0, 'docHalfAngleDeg': 60.0}
GP7_MUZZLE = {'muzzle_l': np.array([5.377522, -0.124496, -1.134294]), 'muzzle_r': np.array([5.377522, 0.124496, -1.134294])}
GP7_HALF = np.array([6.0, 3.32, 1.285])
HULL = (np.array([-12.43, -6.63, -1.645]), np.array([10.678, 7.26, 4.113]))
EYE = np.array([7.25, 0.0, 1.87])
TAIL_S = 3.0


def rot(yaw, pitch=0.0):
    cy, sy, cp, sp = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    return np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1.0]]) @ np.array([[cp, 0, -sp], [0, 1.0, 0], [sp, 0, cp]])


def angles(v):
    v = np.asarray(v, float); return math.degrees(math.atan2(v[1], v[0])), math.degrees(math.atan2(v[2], math.hypot(v[0], v[1])))


def clamp(v, m):
    n = np.linalg.norm(v); return v * (m / n) if n > m and n > 0 else v


def unit(v):
    n = np.linalg.norm(v); return v / n if n > 1e-12 else v * 0


def norm_axis(a):
    return (a + 180.0) % 360.0 - 180.0


def move(p, v, thrust, drive):
    old = v.copy(); nxt = old + clamp(thrust, 1.0) * (drive[0] * STEP); nxt = clamp(nxt, max(np.linalg.norm(old), drive[1]))
    return p + (old + nxt) * (0.5 * STEP), nxt


def slerp_dir(a, b, max_deg):
    a, b = unit(a), unit(b); ang = math.degrees(math.acos(np.clip(a @ b, -1, 1)))
    if ang <= max_deg or ang < 1e-9: return b
    axis = unit(np.cross(a, b)); th = math.radians(max_deg)
    return unit(a * math.cos(th) + np.cross(axis, a) * math.sin(th) + axis * (axis @ a) * (1 - math.cos(th)))


def lead_dir(src, src_v, tgt, tgt_v, speed):
    r = tgt - src; d = tgt_v - src_v; A = speed * speed - d @ d; B = r @ d; t = (B + math.sqrt(B * B + A * (r @ r))) / A
    return unit(r + d * t), t


def shield_entry(p0, p1):
    """first entry of the ship-relative segment p0 -> p1 into the shield sphere: (point, off-axis deg from -X, fraction) or None"""
    E = np.array(SHIELD['emitter']); d = p1 - p0; L = np.linalg.norm(d)
    if L < 1e-9: return None
    u = d / L; oc = p0 - E; b = oc @ u; c = oc @ oc - SHIELD['radius'] ** 2; disc = b * b - c
    if disc < 0 or c < 0: return None                                         # misses the sphere, or already inside
    s = -b - math.sqrt(disc)
    if not 0.0 <= s <= L: return None
    x = p0 + u * s; off = math.degrees(math.acos(np.clip(((x - E) / SHIELD['radius']) @ np.array([-1.0, 0, 0]), -1, 1)))
    return x, off, s / L


def run(branch):
    hp, hv = np.array(START['hauler']['p']), np.array(START['hauler']['v']); rp, rv = np.array(START['raider']['p']), np.array(START['raider']['v'])
    nose = unit(rv); yaw = 0.0; t = 0.0; infire = 0.0; sol_t = None; fire_t = None; stop_t = 80.0; permit = False
    G = {'yaw': 0.0, 'pitch': 0.0, 'cool': 0.0, 'heat': 0.0, 'ammo': T2['ammo'], 'fired': 0, 'breakRem': 0.0, 'breakV': np.zeros(3), 'breaks': 0, 'hits': 0}
    own, enemy, events, samples, hv_hist = [], [], [], [], []
    while t < stop_t - 1e-9:
        rng = np.linalg.norm(rp - hp)
        aim = hp + hv * min(12.0, rng / 125.0)
        # ---- installed T2 fire control (runs once authorised or once it has fired)
        R = rot(yaw); arc = on_aim = False; tgt_yaw = tgt_pitch = None
        if permit or G['fired'] > 0:
            piv = hp + R @ np.array(T2['trunnion']); rel = rp - piv; drift = rv - hv
            A = T2['shotMps'] ** 2 - drift @ drift; B = rel @ drift; T = (B + math.sqrt(B * B + A * (rel @ rel))) / A if A > 0 else 0.0
            tgt_yaw, tgt_pitch = angles(R.T @ (rel + drift * T))
            arc = abs(tgt_yaw) <= T2['yawLim'] and T2['pitch'][0] <= tgt_pitch <= T2['pitch'][1] and 0 < T < T2['life']
            G['cool'] = max(0.0, G['cool'] - STEP); G['heat'] = max(0.0, G['heat'] - T2['heatDecay'] * STEP)
            G['yaw'] += float(np.clip(np.clip(tgt_yaw, -T2['yawLim'], T2['yawLim']) - G['yaw'], -T2['slew'][0] * STEP, T2['slew'][0] * STEP))
            G['pitch'] += float(np.clip(np.clip(tgt_pitch, *T2['pitch']) - G['pitch'], -T2['slew'][1] * STEP, T2['slew'][1] * STEP))
            on_aim = arc and abs(G['yaw'] - tgt_yaw) < T2['onAim'] and abs(G['pitch'] - tgt_pitch) < T2['onAim']
            if permit and on_aim and G['ammo'] > 0 and G['cool'] <= 0 and G['heat'] <= T2['heatMax']:
                mount = R @ rot(G['yaw'], G['pitch']); mz = piv + mount @ np.array([T2['muzzle'], T2['muzzleY'] if G['fired'] % 2 else -T2['muzzleY'], 0.0])
                own.append({'i': G['fired'], 't0': t, 'p': mz.copy(), 'p0': mz.copy(), 'v': hv + mount[:, 0] * T2['shotMps'], 'rem': T2['life']})
                events.append({'t': t, 'kind': 'TurretRoundFired', 'round': G['fired'], 'aimShipDeg': [tgt_yaw, tgt_pitch], 'installed': True})
                G['ammo'] -= 1; G['fired'] += 1; G['heat'] += T2['heatAdd']; G['cool'] = T2['cool']
        # ---- installed DetectIncoming (the GP007 side-steps a round that will pass within 8 m)
        if G['fired'] > 0:
            G['breakRem'] = max(0.0, G['breakRem'] - STEP)
            if G['breakRem'] <= 0:
                for sh in own:
                    fr, V = sh['p'] - rp, sh['v'] - rv; T = -(fr @ V) / max(1.0, V @ V)
                    if T <= 0 or T > min(sh['rem'], 2.8) or np.linalg.norm(fr + V * T) > 8.0: continue
                    side = unit(np.cross(unit(V), [0, 0, 1.0])); G['breakV'] = side * 125.0; G['breakRem'] = 12.0; G['breaks'] += 1
                    events.append({'t': t, 'kind': 'RaiderBreak', 'byRound': sh['i'], 'installed': True}); break
        desired = G['breakV'] if G['breakRem'] > 0 else unit(aim - rp) * 125.0
        r_thrust = clamp((desired - rv) / (3.0 * STEP) / RAID[0], 1.0)
        h_thrust = clamp((np.array([1.0, 0, 0]) * HAUL[1] - hv) / (HAUL[0] * STEP), 1.0)
        target = SLIP['yawDeg'] if permit else 0.0; yaw += float(np.clip(norm_axis(target - yaw), -SLIP['rateDegS'] * STEP, SLIP['rateDegS'] * STEP))
        prev_h, prev_r = hp.copy(), rp.copy(); R_prev = rot(yaw)
        rp, rv = move(rp, rv, r_thrust, RAID); hp, hv = move(hp, hv, h_thrust, HAUL); t = round(t + STEP, 6); hv_hist.append((t, hv.copy()))
        R = rot(yaw)
        for sh in list(own):                                                    # own rounds: GP007 ellipsoid hit test, life
            end = sh['p'] + sh['v'] * STEP; Rt = rot(*angles(rv)); a = (Rt.T @ (sh['p'] - prev_r)) / GP7_HALF; b = (Rt.T @ (end - rp)) / GP7_HALF
            d = b - a; s_ = 0.0 if d @ d < 1e-12 else min(1.0, max(0.0, -(a @ d) / (d @ d))); hit = np.linalg.norm(a + d * s_) <= 1.0
            sh['rem'] -= STEP
            if hit: G['hits'] += 1; events.append({'t': t, 'kind': 'TurretRoundHit', 'round': sh['i']})
            if hit or sh['rem'] <= 0: sh['done'] = True; own.remove(sh); sh['tEnd'] = t; continue
            sh['p'] = end
        # ---- the GP007 solution (installed) and its burst (P1)
        rng = np.linalg.norm(rp - hp); aligned = float(unit(rv) @ unit(hp - rp)); can = rng <= 2150.0 and aligned > 0.94 and fire_t is None
        if can and sol_t is None: sol_t = t; events.append({'t': t, 'kind': 'RaiderSolutionStarted', 'rangeM': rng, 'installed': True})
        infire = infire + STEP if can else (infire if fire_t is not None else 0.0)
        if branch == 'T' and sol_t is not None and not permit and t >= sol_t + 0.4 + SLIP['permitDelayS'] - 1e-9:
            permit = True; events.append({'t': t, 'kind': 'FirePermitOn', 'installed': 'drill 切换开火许可'})
        if sol_t is not None and fire_t is None:
            win = [v for tt, v in hv_hist if tt >= t - FIRE['aimWindowS'] - 1e-9]; v_obs = np.mean(win, axis=0)
            d_, _ = lead_dir(rp + rot(*angles(nose)) @ GP7_MUZZLE['muzzle_l'], rv, hp, v_obs, FIRE['muzzleMps']); nose = slerp_dir(nose, d_, FIRE['noseRateDegS'] * STEP)
        elif fire_t is None:
            nose = unit(rv)
        if fire_t is None and infire >= 2.0 - 1e-9:
            fire_t = t; stop_t = t + TAIL_S; events.append({'t': t, 'kind': 'RaiderSolutionStable', 'rangeM': rng, 'installed': 'Intercepted (P1: fires instead)'})
            for i in range(FIRE['rounds']): enemy.append({'i': i, 'muzzle': 'muzzle_l' if i % 2 == 0 else 'muzzle_r', 'tFire': round(t + i * FIRE['spacingS'], 6)})
        for rd in enemy:
            if 'p' not in rd and t >= rd['tFire'] - 1e-9:
                Rn = rot(*angles(nose)); mz = rp + Rn @ GP7_MUZZLE[rd['muzzle']]
                win = [v for tt, v in hv_hist if tt >= t - FIRE['aimWindowS'] - 1e-9]; v_obs = np.mean(win, axis=0)
                d_, tof = lead_dir(mz, rv, hp, v_obs, FIRE['muzzleMps'])
                u1 = unit(np.cross(d_, [0, 0, 1.0])); u2 = np.cross(u1, d_); ang = 2 * math.pi * (rd['i'] / FIRE['rounds'] + FIRE['phase'])
                d_ = unit(d_ + (u1 * math.cos(ang) + u2 * math.sin(ang)) * FIRE['dispersionMrad'] * 1e-3)
                rd.update(p=mz.copy(), v=rv + d_ * FIRE['muzzleMps'], p0=mz.copy(), t0=t); events.append({'t': t, 'kind': 'RaiderRoundFired', 'round': rd['i'], 'proposal': 'P1'})
            elif 'p' in rd and not rd.get('stopped'):
                q0 = rd['p']; rd['p'] = q0 + rd['v'] * STEP
                s0, s1 = R_prev.T @ (q0 - prev_h), R.T @ (rd['p'] - hp)            # ship frame (the heading may be slewing)
                ent = shield_entry(s0, s1)
                if ent and rd.get('shieldTest') is None:
                    rd['shieldTest'] = {'t': t, 'pointShipM': ent[0].tolist(), 'offAxisDeg': ent[1], 'inCone': ent[1] <= SHIELD['halfAngleDeg'],
                                        'inDocCone': ent[1] <= SHIELD['docHalfAngleDeg']}
                    if branch == 'S' and ent[1] <= SHIELD['halfAngleDeg']:
                        rd['stopped'] = True; rd['p'] = q0 + rd['v'] * STEP * ent[2]; events.append({'t': t, 'kind': 'ShieldIntercept', 'round': rd['i'], 'offAxisDeg': ent[1], 'proposal': 'SH'})
                if rd.get('aabbT') is None:
                    lo, hi = HULL; dd = s1 - s0; t0_, t1_ = 0.0, 1.0
                    for k in range(3):
                        if abs(dd[k]) < 1e-12:
                            if not lo[k] <= s0[k] <= hi[k]: t0_, t1_ = 1, 0
                            continue
                        a_, b_ = (lo[k] - s0[k]) / dd[k], (hi[k] - s0[k]) / dd[k]; t0_, t1_ = max(t0_, min(a_, b_)), min(t1_, max(a_, b_))
                    if t0_ <= t1_ and not rd.get('stopped'): rd['aabbT'] = t
        samples.append({'t': t, 'hp': hp.tolist(), 'hv': hv.tolist(), 'rp': rp.tolist(), 'rv': rv.tolist(), 'nose': nose.tolist(), 'yaw': yaw, 'permit': permit,
                        'rangeM': rng, 'openingMps': float((hv - rv) @ unit(hp - rp)), 'inFiringSolution': infire,
                        'turret': {'yaw': G['yaw'], 'pitch': G['pitch'], 'arc': arc, 'onAim': on_aim, 'targetYaw': tgt_yaw, 'targetPitch': tgt_pitch, 'ammo': G['ammo'], 'heat': G['heat']},
                        'raiderBreak': G['breakRem'] > 0,
                        'own': [{'i': sh['i'], 'p': sh['p'].tolist()} for sh in own],
                        'enemy': [{'i': rd['i'], 'p': rd['p'].tolist(), 'stopped': bool(rd.get('stopped'))} for rd in enemy if 'p' in rd]})
    for rd in enemy:
        for k in ('p', 'v', 'p0'):
            if k in rd: rd[k] = rd[k].tolist()
    ownlog = [e for e in events if e['kind'] == 'TurretRoundFired']
    return {'events': events, 'samples': samples, 'enemy': enemy, 'ownFired': ownlog, 'solutionT': sol_t, 'fireT': fire_t, 'turretHits': G['hits'], 'breaks': G['breaks']}


def at(r, t):
    return min(r['samples'], key=lambda s: abs(s['t'] - t))


if __name__ == '__main__':
    br = {b: run(b) for b in ('S', 'T')}; S, T = br['S'], br['T']
    assert S['solutionT'] == T['solutionT'] and S['fireT'] == T['fireT'], 'one start, one aim, one muzzle moment'
    r0S = next(rd for rd in S['enemy'] if rd['i'] == 0); r0T = next(rd for rd in T['enemy'] if rd['i'] == 0)
    assert np.allclose(r0S['p0'], r0T['p0']) and np.allclose(r0S['v'], r0T['v']), 'the same round in both branches'
    intercept = next(e for e in S['events'] if e['kind'] == 'ShieldIntercept' and e['round'] == 0)
    # results at one moment: the first T2 round leaving after the first GP007 round has reached the K-01 (+0.02 s) - T shows the armour
    # sparks and the own muzzle flash together, S the shield patch(es) at the same time
    t3 = round(next(e['t'] for e in T['ownFired'] if e['t'] >= r0T['aabbT']) + 0.02, 2); assert intercept['t'] < t3
    keys = {'K1': round(S['solutionT'] + 0.4, 2), 'S2': round(S['fireT'] + 0.06, 2), 'T2': round(T['fireT'] + 0.06, 2), 'S3': t3, 'T3': t3}
    out = {'generator': 'sh_sim.py', 'installed': 'WayfarerPursuit.cpp (MAIN319): Step, Move, FireControl, DetectIncoming, defend slip, FPractice',
           'start': START, 'slip': SLIP, 't2': T2, 'proposals': {'P1': FIRE, 'SH': SHIELD}, 'keys': keys, 'branches': br}
    json.dump(out, open(sys.argv[1], 'w', encoding='utf-8'), ensure_ascii=False, default=float)
    print('keys', keys)
    for b, r in br.items():
        print(b, 'solution %.2f fire %.2f turret hits %d breaks %d own fired %d' % (r['solutionT'], r['fireT'], r['turretHits'], r['breaks'], len(r['ownFired'])))
        for e in r['events'][:14]: print('   %6.2f %s' % (e['t'], {k: (round(v, 2) if isinstance(v, float) else v) for k, v in e.items() if k not in ('t', 'aimShipDeg')}))
        for rd in r['enemy']:
            st = rd.get('shieldTest'); print('   enemy', rd['i'], 'shield', st and (round(st['offAxisDeg'], 1), st['inCone'], st['inDocCone'], [round(v, 2) for v in st['pointShipM']]), 'aabbT', rd.get('aabbT'), 'stopped', rd.get('stopped'))
        for k, tt in keys.items():
            if k[0] in (b, 'K'):
                s = at(r, tt); print('   %s t %.2f yaw %.1f permit %s turret %.1f/%.1f arc %s onAim %s' % (k, s['t'], s['yaw'], s['permit'], s['turret']['yaw'], s['turret']['pitch'], s['turret']['arc'], s['turret']['onAim']))
