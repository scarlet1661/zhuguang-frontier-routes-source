# ART-FLIGHT-02 (Claude, MAIN282 / MAIN284): the MAIN275 chase camera, re-implemented read-only from WayfarerOrbit.cpp (FCamera::Advance:
# travel = actual displacement, target = -travel x 0.88 + side x 0.32 + up x 0.35 with side = up x travel in system space, eased by
# min(1 - exp(-3 dt), 60 deg x dt / angle), zero-speed frames keep the last travel, a rebase re-seeds the space direction from the current
# ship-relative one) and WayfarerCharacter.cpp UpdateOrbit (centre (0, 0, 100) cm ship-local, arm 3100 cm, looks at the centre, roll 0,
# FOV 52). Runs on the track.json poses at the clip frame rate, continuously from the settled cruise state.
# Check: the continuous MAIN275 phase-36 external run (record 66.41 - 71.85 s, quantum exit into the orbital approach) is replayed from a
# rebase at its first sample; the ship-local camera of every later sample is compared with the record.
# Usage: python fm_chase.py <source dir> <游戏 root> <work dir>
import sys, os, json, math
import numpy as np
SRC, ROOT, WORK = sys.argv[1:4]
P = json.load(open(os.path.join(SRC, 'fm_params.json'), encoding='utf-8')); TR = json.load(open(os.path.join(WORK, 'data', 'track.json'), encoding='utf-8'))
FR = TR['frames']; FPS = TR['fps']; CH = P['chase']; CEN = np.array(CH['centreShipCm']) / 100.0; ARM = CH['armCm'] / 100.0


def unit(v):
    n = np.linalg.norm(v); return v / n if n > 0 else v


def basis(fr):
    f, u = np.array(fr['ship']['forward']), np.array(fr['ship']['up']); return f, np.cross(f, u), u


def ease(a, b, dt):
    c = float(np.clip(a @ b, -1, 1)); ang = math.acos(c)
    if ang < 1e-8:
        return b
    frac = min(1 - math.exp(-3 * dt), math.radians(60) * dt / ang)
    ax = np.cross(a, b); ax = unit(ax) if np.linalg.norm(ax) > 1e-12 else unit(np.cross(a, [1., 0, 0]))
    th = ang * frac; return unit(a * math.cos(th) + np.cross(ax, a) * math.sin(th) + ax * (ax @ a) * (1 - math.cos(th)))


LOCAL = ('local_turn', 'local_arrive', 'dock_align', 'dock_final', 'manual_brake', 'stopped', 'dock_resume', 'docked')


def run(k_start, direction_ship, settled=False):
    """simulate from frame k_start; direction_ship = ship-relative unit offset (UE x fwd, y right, z up); returns per-frame records.
    In the local port scene (MAIN287 arrival) the side term is mirrored: FCamera::Advance then works in UE world space, where up x travel is
    the ship's right, while in the stellar presentation it works in system space, where it is the left (MAIN275 samples: settled y -992
    in quantum cruise, +992 on the local arrive leg)"""
    f, r, u = basis(FR[k_start]); sd = unit(f * direction_ship[0] + r * direction_ship[1] + u * direction_ship[2])
    travel = unit(np.array(FR[k_start]['ship']['velocity'])) if settled and FR[k_start]['speed'] > 1e-6 else np.zeros(3)
    pos = np.array(FR[k_start]['ship']['position']); out = {}
    for k in range(k_start, len(FR)):
        fr = FR[k]; f, r, u = basis(fr); p = np.array(fr['ship']['position'])
        if k > k_start:
            dt = 1.0 / FPS; mv = p - pos; pos = p
            if mv @ mv > (0.05 * dt) ** 2:
                travel = unit(mv)
            tgt = sd
            if np.linalg.norm(travel) > 0:
                side = unit(np.cross(u, travel)) if np.linalg.norm(np.cross(u, travel)) > 1e-9 else r
                if fr['phase'] in LOCAL:
                    side = -side
                tgt = unit(-travel * 0.88 + side * 0.32 + u * 0.35)
            sd = ease(sd, tgt, dt)
        d_ship = unit(np.array([sd @ f, sd @ r, sd @ u])); eye_ship = CEN + d_ship * ARM
        eye = p + f * eye_ship[0] + r * eye_ship[1] + u * eye_ship[2]; cen = p + f * CEN[0] + r * CEN[1] + u * CEN[2]
        cf = unit(cen - eye); cr = unit(np.cross(cf, u)); cu = np.cross(cr, cf)
        out[k] = {'t': fr['t'], 'eyeShipCm': (eye_ship * 100).round(2).tolist(), 'eye': eye.tolist(), 'forward': cf.tolist(), 'up': cu.tolist(), 'travel': travel.tolist()}
    return out


# ---- validation against MAIN275 phase-36 external samples (one continuous external run)
BD = os.path.join(ROOT, *P['baseline']['dir'].split('/')); S = json.load(open(os.path.join(BD, 'phase-36.json'), encoding='utf-8'))['presentationMetrics']['samples']
off = P['baseline']['planOffsetS']['36']; errs = []
for win in (CH['validateRecordS'], CH['validateLocalRecordS']):                 # quantum exit -> arrival run; local arrive-leg run (before docking)
    run_s = [s for s in S if s['view'] == 'external' and win[0] <= s['time'] <= win[1]]
    k0 = int(round((run_s[0]['time'] - off) * FPS)); d0 = unit((np.array(run_s[0]['camera']) / 100.0) - CEN); sim = run(k0, d0)
    for s in run_s[1:]:
        k = int(round((s['time'] - off) * FPS)); e = np.linalg.norm(np.array(sim[k]['eyeShipCm']) - np.array(s['camera']))
        errs.append({'recordS': round(s['time'], 2), 'planS': round(s['time'] - off, 2), 'phase': s['phase'], 'trackPhase': FR[k]['phase'], 'recordCm': [round(x) for x in s['camera']],
                     'simCm': [round(x) for x in sim[k]['eyeShipCm']], 'errorCm': round(float(e), 1)})
for e in errs:
    print('  rec %.2f plan %.2f %-14s %-12s record %s sim %s err %.0f' % (e['recordS'], e['planS'], e['phase'], e['trackPhase'], e['recordCm'], e['simCm'], e['errorCm']), flush=True)
print('FM_CHASE validation', len(errs), 'samples, max error %.0f cm, median %.0f cm' % (max(e['errorCm'] for e in errs), float(np.median([e['errorCm'] for e in errs]))), flush=True)
# ---- the clip camera: continuous from the settled cruise state
ks = int(round(CH['simulateFromS'] * FPS)); settled = unit(np.array(CH['settledShipCm']) / 100.0 - CEN)
cam = run(ks, settled, settled=True)
json.dump({'schema': 'flight02-chase/1', 'source': 'WayfarerOrbit.cpp FCamera::Advance + WayfarerCharacter.cpp UpdateOrbit (read only)', 'fovDeg': CH['fovDeg'],
           'validation': {'recordWindowS': CH['validateRecordS'], 'samples': len(errs), 'maxErrorCm': max(e['errorCm'] for e in errs), 'medianErrorCm': float(np.median([e['errorCm'] for e in errs])),
                          'rows': errs}, 'frames': {str(k): v for k, v in cam.items()}}, open(os.path.join(WORK, 'data', 'chase.json'), 'w', encoding='utf-8'), ensure_ascii=False)
for t in (90.7, 94.7, 98.0, 102.7, 104.7, 108.0, 112.0, 116.6):
    v = cam[int(round(t * FPS))]; print('  t %.1f camera ship-local cm' % t, [round(x) for x in v['eyeShipCm']], flush=True)
