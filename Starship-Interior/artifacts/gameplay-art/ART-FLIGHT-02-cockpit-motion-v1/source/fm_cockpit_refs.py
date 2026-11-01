# ART-FLIGHT-02 (Claude, MAIN290): which motion references the cockpit window can show, frame by frame, from geometry only (track.json,
# the MAIN275 window mask, the installed buoys, the station door frame of WayfarerFlight::Safe, the drawn-station rule, and the proposal
# lane / beacon). No render layer needed. A reference counts while it is inside the window and sweeps at >= 0.5 deg/s; the station also
# counts while its drawn disc grows by >= 0.05 deg/s. Writes per-state coverage and the moving-without-reference intervals.
# Usage: python fm_cockpit_refs.py <source dir> <work dir> <out json>
import sys, os, json, math
import numpy as np
SRC, WORK, OUTJ = sys.argv[1:4]; sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import fm_lane
P = json.load(open(os.path.join(SRC, 'fm_params.json'), encoding='utf-8')); TR = json.load(open(os.path.join(WORK, 'data', 'track.json'), encoding='utf-8'))
FR = TR['frames']; FPS = TR['fps']; DF = {k: np.array(v) for k, v in TR['destinationFrame'].items()}; C = P['clips']['C_exit_to_arrival']
MASK = np.load(os.path.join(WORK, 'overlay', 'window_mask.npy')); H, W = MASK.shape; TX = math.tan(math.radians(P['camera']['hfovDeg'] / 2)); FPX = (W / 2) / TX
pt = lambda x, y, z: DF['origin'] + DF['right'] * x + DF['up'] * y + DF['back'] * z
INSTALLED = [np.array(b['position']) for b in TR['buoys']]
DOOR = [pt(x, y, -55.) for x in (-17., 17.) for y in (-.3, 15.)]
LANE = [p['pos'] for p in fm_lane.lane_points(P['proposal']['approachLane'], DF)]
BEACON = [DF['origin'] + DF['right'] * m[0] - DF['back'] * m[1] + DF['up'] * m[2] for m in P['proposal']['destinationBeacon']['mountsStationM']]
DRAWN = P['current']['stationDrawnWithinM']; RAD = P['current']['stationRadiusM']


def proj(eye, f, r, u, p):
    d = p - eye; z = d @ f
    if z <= 0.3:
        return None
    x, y = W / 2 + FPX * (d @ r) / z, H / 2 - FPX * (d @ u) / z
    return (x, y) if 0 <= x < W and 0 <= y < H and MASK[int(y), int(x)] >= 0.5 else None


k0, k1 = int(round(C['t0'] * FPS)), int(round(C['t1'] * FPS)); rows = []; prev = None
for k in range(k0, k1):
    fr = FR[k]; f, u = np.array(fr['ship']['forward']), np.array(fr['ship']['up']); r = np.cross(f, u); eye = np.array(fr['eye'])
    dist = np.linalg.norm(DF['origin'] - eye); drawn = dist <= DRAWN
    cur = {}
    for i, p in enumerate(INSTALLED):
        if np.linalg.norm(p - eye) <= 6000:
            q = proj(eye, f, r, u, p)
            if q:
                cur[('buoy', i)] = q
    if drawn:
        for i, p in enumerate(DOOR):
            q = proj(eye, f, r, u, p)
            if q:
                cur[('door', i)] = q
    prop = dict(cur)
    if fr['phase'] not in ('cruise', 'exit') or fr['t'] >= TR['phaseTimes']['exit']:
        for i, p in enumerate(LANE):
            if np.linalg.norm(p - eye) <= P['proposal']['approachLane']['visibleWithinM']:
                q = proj(eye, f, r, u, p)
                if q:
                    prop[('lane', i)] = q
        for i, p in enumerate(BEACON):
            if np.linalg.norm(p - eye) <= P['proposal']['destinationBeacon']['maxDistanceM']:
                q = proj(eye, f, r, u, p)
                if q:
                    prop[('beacon', i)] = q
    st = proj(eye, f, r, u, DF['origin']) if drawn else None; ang = math.degrees(math.asin(min(1., RAD / dist))) if drawn else 0.
    row = {'k': k, 't': fr['t'], 'phase': fr['phase'], 'speed': fr['speed'], 'off': False, 'on': False, 'offKinds': [], 'onKinds': []}
    if prev is not None:
        for panel, refs, pref in (('off', cur, prev[0]), ('on', prop, prev[1])):
            mv = sorted({key[0] for key, q in refs.items() if key in pref and math.degrees(math.hypot(q[0] - pref[key][0], q[1] - pref[key][1]) / FPX) * FPS >= 0.5})
            loom = st is not None and prev[2] is not None and (ang - prev[2]) * FPS >= 0.05
            row[panel] = bool(mv) or loom; row[panel + 'Kinds'] = mv + (['station'] if loom else [])
    rows.append(row); prev = (cur, prop, ang if st is not None else None)


def intervals(panel):
    out, s = [], None
    for x in rows + [{'t': rows[-1]['t'] + 1, 'speed': 0, panel: True}]:
        b = x['speed'] > 0.5 and not x[panel]
        if b and s is None:
            s = x
        if not b and s is not None:
            if x['t'] - s['t'] >= 0.25:
                out.append({'planS': [round(s['t'], 2), round(x['t'], 2)], 'clipS': [round(s['t'] - C['t0'], 2), round(x['t'] - C['t0'], 2)], 'phase': s['phase']})
            s = None
    return out


states = {}
for x in rows:
    s = states.setdefault(x['phase'], {'frames': 0, 'moving': 0, 'offRef': 0, 'onRef': 0, 'kindsOff': set(), 'kindsOn': set(), 'planS': [x['t'], x['t']]})
    s['frames'] += 1; s['planS'][1] = x['t']; m = x['speed'] > 0.5; s['moving'] += m; s['offRef'] += m and x['off']; s['onRef'] += m and x['on']
    s['kindsOff'] |= set(x['offKinds']); s['kindsOn'] |= set(x['onKinds'])
summary = {ph: {'planS': [round(v['planS'][0], 2), round(v['planS'][1], 2)], 'movingFrames': v['moving'], 'offReferencePct': round(100 * v['offRef'] / max(1, v['moving'])),
                'onReferencePct': round(100 * v['onRef'] / max(1, v['moving'])), 'offKinds': sorted(v['kindsOff']), 'onKinds': sorted(v['kindsOn'])} for ph, v in states.items()}
json.dump({'view': 'cockpit', 'clip': 'C_exit_to_arrival', 'states': summary, 'noReferenceOff': intervals('off'), 'noReferenceOn': intervals('on')}, open(OUTJ, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for ph, v in summary.items():
    print(ph, v)
print('no reference (off):', intervals('off')); print('no reference (on):', intervals('on'))
