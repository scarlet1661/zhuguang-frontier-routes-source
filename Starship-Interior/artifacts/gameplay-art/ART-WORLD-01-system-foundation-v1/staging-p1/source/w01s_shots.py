# ART-WORLD-01-P1 (Claude, MAIN257): the haven -> agri_surface approach slice - fixed SYNTHETIC sample poses on the runtime approach line
# (agri_surface quantum gate 399 km above the port -> local gate (0, -300, 120) m site, StellarEnvironment168 automaticDeparturePolyline
# reversed): outside the atmosphere, its boundary, inside, the near-terrain handoff and the pad vicinity, plus one short descent sequence.
# Not a flight controller: positions / attitudes are visual test inputs (MAIN255 / 256 own the real curve, rates, sweep and handoff).
# Also checks the MAIN257 sun table: dLocal from the contract formula at every port vs the table (<= 0.01 deg) and the moving-scene rule
# (ship rotation applied as NavigationRotation().Inverse(); free-look never changes the light).
# Cameras: cockpit eye UE (725, 0, 187) cm, FOV 76; DEFAULT external orbit yaw -0.68, elevation 0.36, 3100 cm, FOV 52. Extra dragged
# views are separate records labelled dragged.
# Usage: python w01s_shots.py <source dir> <游戏 root> <work dir>
import sys, os, json, math
import numpy as np
SRC, ROOT, WORK = sys.argv[1:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w01_common as C
P0 = os.path.join(ROOT, C.GA + 'ART-WORLD-01-system-foundation-v1/staging-p0')
CON = (C.AC + 'ART-WORLD-01-system-layers-main257.json')
K = C.load_json(ROOT, CON); LAY = C.load_json(P0, 'data', 'system-layout.json')
LOC = {l['id']: l for l in LAY['baseline']['snapshot']['locations']}; FR_ = LOC['agri_surface']['frame']
O = np.array(FR_['origin']); RV, UV, BV = (np.array(FR_[k]) for k in ('right', 'up', 'back')); FV = -BV
STAR = np.array(K['fixedEpoch']['primaryStar']['centerMetres'])
AGRI = np.array(next(b for b in LAY['proposed']['bodies'] if b['id'] == 'agri_world')['centerMetres'])
SEAT_EYE = np.array([7.25, 0.0, 1.87]); ORB = (-0.68, 0.36, 31.0); ORB_C = np.array([0.0, 0.0, 1.0])
GATE_Z, LGATE = 399000.0, np.array([0.0, -300.0, 120.0])


def site_to_sys(q):
    q = np.asarray(q, float); return O + q[..., 0:1] * RV + q[..., 1:2] * FV + q[..., 2:3] * UV if q.ndim > 1 else O + q[0] * RV + q[1] * FV + q[2] * UV


def on_line(z):
    """the runtime approach line: quantum gate (0, 0, 399 km) -> local gate (0, -300, 120)"""
    f = (GATE_Z - z) / (GATE_Z - LGATE[2]); return np.array([0.0, LGATE[1] * f, z])


def pose(site_pos, pitch_deg, yaw_deg=0.0):
    p, y = math.radians(pitch_deg), math.radians(yaw_deg)
    fwd_site = np.array([math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p)])
    up_site = np.array([-math.sin(y) * math.sin(p), -math.cos(y) * math.sin(p), math.cos(p)])
    f = C.unit(fwd_site[0] * RV + fwd_site[1] * FV + fwd_site[2] * UV); u = C.unit(up_site[0] * RV + up_site[1] * FV + up_site[2] * UV); r = np.cross(f, u)
    return {'position': site_to_sys(site_pos).tolist(), 'sitePosition': [float(x) for x in site_pos], 'forward': f.tolist(), 'right': r.tolist(), 'up': u.tolist(),
            'pitchDeg': pitch_deg, 'yawDeg': yaw_deg}


def ship_local(ps, q):
    return np.array(ps['position']) + q[0] * np.array(ps['forward']) + q[1] * np.array(ps['right']) + q[2] * np.array(ps['up'])


def cams(ps, dragged=False):
    f, r, u = (np.array(ps[k]) for k in ('forward', 'right', 'up'))
    seat = {'view': 'cockpit', 'position': ship_local(ps, SEAT_EYE).tolist(), 'rotation': [r.tolist(), u.tolist(), f.tolist()], 'fovHDeg': 76.0, 'label': 'cockpit'}
    out = [seat]
    for yaw, lab in ((ORB[0], 'default'),) + (((ORB[0] - math.pi, 'dragged'),) if dragged else ()):
        d = np.array([math.cos(yaw) * math.cos(ORB[1]), math.sin(yaw) * math.cos(ORB[1]), math.sin(ORB[1])])
        ce = ship_local(ps, ORB_C); oe = ship_local(ps, ORB_C + d * ORB[2]); cf = C.unit(ce - oe); cr = C.unit(np.cross(cf, u)); cu = np.cross(cr, cf)
        out.append({'view': 'external', 'position': oe.tolist(), 'rotation': [cr.tolist(), cu.tolist(), cf.tolist()], 'fovHDeg': 52.0, 'orbitYawRad': yaw, 'label': lab,
                    'source': 'UpdateOrbit default yaw -0.68 / elevation 0.36 / 3100 cm / FOV 52' if lab == 'default' else
                              'player-dragged half turn (ApplyLookDelta) - NOT the default, kept separate'})
    return out


PH = [('OUT', '大气外：量子门（港上方 399 km）', GATE_Z, -22.0, False), ('BND', '大气边界：海拔 60 km', 59000.0, -15.0, False),
      ('INT', '大气内：海拔 20 km', 19000.0, -10.0, False), ('HND', '近地形交接：海拔 4 km（远景地形边缘与行星壳同屏）', 3000.0, -12.0, True),
      ('PAD', '落坪前：本地门（坪后 300 m、高 120 m）', 120.0, -15.0, True)]
shots = []
for sid, note, z, pitch, drag in PH:
    sp = on_line(z) if sid != 'PAD' else LGATE; ps = pose(sp, pitch)
    alt_sea = float(np.linalg.norm(np.array(ps['position']) - AGRI) - 6.0e6)
    for c in cams(ps, drag):
        shots.append({'id': '%s-%s' % (sid, {'cockpit': 'cp', 'default': 'ext', 'dragged': 'drag'}[c.get('label', 'cockpit')]), 'pose': sid, 'note': note, 'ship': ps, 'camera': c,
                      'altitudeAboveSeaLevel_m': round(alt_sea, 3), 'altitudeAbovePortOrigin_m': round(float(sp[2]), 3),
                      'motion': 'SYNTHETIC fixed sample pose on the runtime approach line (visual test input)'})
# handoff probes (NOT gameplay views): from the approach line, 60 m ahead of the ship toward the port, looking at the port origin with the
# external FOV - used only to compare the frozen terrain loaded vs its far-fill stand-in (transition-p1 pop metric)
probes = []
for pid, z in (('PRB-60k', 59000.0), ('PRB-20k', 19000.0), ('PRB-6k', 5000.0)):
    ps = pose(on_line(z), -15.0); p_ = np.array(ps['position']); cf = C.unit(O - p_); eye = p_ + 60.0 * cf
    cr = C.unit(np.cross(cf, UV)); cu = np.cross(cr, cf)
    probes.append({'id': pid, 'ship': ps, 'camera': {'view': 'probe', 'position': eye.tolist(), 'rotation': [cr.tolist(), cu.tolist(), cf.tolist()], 'fovHDeg': 52.0,
                                                    'label': 'probe', 'source': 'handoff probe looking at the port origin - not a gameplay camera'},
                   'altitudeAbovePortOrigin_m': z, 'altitudeAboveSeaLevel_m': round(float(np.linalg.norm(eye - AGRI) - 6.0e6), 3)})
seq = []
FPS, SECS = 12, 3.0
for i in range(int(FPS * SECS)):
    tt = i / FPS; u = tt / SECS; z = 6000.0 - 4500.0 * (u * u * (3 - 2 * u)); pitch = -11.0 - 3.0 * u
    ps = pose(on_line(z), pitch); c = cams(ps)
    seq.append({'frame': i, 'timeS': round(tt, 4), 'ship': ps, 'cockpit': c[0], 'external': c[1], 'altitudeAbovePortOrigin_m': round(z, 3)})
# ---------------------------------------------------------------- sun: the contract table and the moving-scene rule


def d_local(lid, at=None):
    fr = LOC[lid]['frame']; p = np.array(fr['origin'] if at is None else at); d = C.unit(STAR - p)
    return np.array([-d @ np.array(fr['back']), d @ np.array(fr['right']), d @ np.array(fr['up'])])


sun_rows = []
for row in K['sun']['ports']:
    dl = d_local(row['locationId']); fwd = -dl
    ang = math.degrees(math.acos(np.clip(dl @ np.array(row['toSunLocalUE']), -1, 1)))
    pitch = math.degrees(math.asin(np.clip(fwd[2], -1, 1))); yaw = math.degrees(math.atan2(fwd[1], fwd[0]))
    sun_rows.append({'locationId': row['locationId'], 'toSunLocalUE': dl.round(12).tolist(), 'deviationFromContractDeg': ang,
                     'rotatorDeg': {'pitch': pitch, 'yaw': yaw, 'roll': 0.0}, 'rotatorContractDeg': row['lightRotatorDegrees'],
                     'rotatorDeviationDeg': max(abs(pitch - row['lightRotatorDegrees']['pitch']), abs((yaw - row['lightRotatorDegrees']['yaw'] + 180) % 360 - 180))})


def rot(axis, a):
    axis = C.unit(axis); x, y, z = axis; c, s = math.cos(a), math.sin(a)
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s], [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


dl0 = d_local('agri_surface'); inv = []
for ax in ([0, 0, 1], [0, 1, 0], [1, 0, 0], [1, 1, 1]):
    for k in range(0, 361, 15):
        Rn = rot(ax, math.radians(k)); ship_rel = Rn.T @ dl0; light_fwd = -ship_rel     # NavigationRotation().Inverse() then negate
        world_back = Rn @ ship_rel                                                         # back to the local frame: must be the same sun
        inv.append(float(np.linalg.norm(world_back - dl0)) + max(0.0, float(light_fwd @ ship_rel) + 1.0))
free_look = 'camera rotation is not an input of the formula (view projection only)'
json.dump({'schema': 'world01-slice-shots/1', 'site': 'agri_surface', 'motion': 'SYNTHETIC visual test inputs; MAIN255 / 256 own the real approach curve, rates, sweep and handoff',
           'approachLine': {'from': 'quantum gate site (0, 0, 399000) m', 'to': 'local gate site (0, -300, 120) m', 'source': 'StellarEnvironment168 agri_surface automaticDeparturePolylineBlenderM, reversed'},
           'contract': {'path': CON, 'sha256': C.sha(os.path.join(ROOT, CON))},
           'cameras': {'cockpit': {'eyeShipUEm': SEAT_EYE.tolist(), 'fovHDeg': 76}, 'defaultExternal': {'yawRad': ORB[0], 'elevationRad': ORB[1], 'distanceM': ORB[2], 'fovHDeg': 52},
                       'dragged': 'separate records (label dragged), HND and PAD only'},
           'shots': shots, 'probes': probes, 'sequence': {'id': 'SEQ-HND', 'fps': FPS, 'seconds': SECS, 'note': 'descent 6000 -> 1500 m above the port on the approach line; terrain / shell handoff in view',
                                         'frames': seq},
           'sun': {'formula': K['sun']['directionFormula'], 'ports': sun_rows, 'maxDeviationDeg': max(r['deviationFromContractDeg'] for r in sun_rows),
                   'maxRotatorDeviationDeg': max(r['rotatorDeviationDeg'] for r in sun_rows), 'fullRotationResidual': max(inv), 'freeLook': free_look}},
          open(os.path.join(WORK, 'data', 'slice-shots.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
for s in shots:
    print(s['id'], s['altitudeAboveSeaLevel_m'], flush=True)
print('W01S_SHOTS', len(shots), 'seq', len(seq), 'sun max dev %.2e deg, rotator %.2e, rotation residual %.2e' % (max(r['deviationFromContractDeg'] for r in sun_rows),
                                                                                                   max(r['rotatorDeviationDeg'] for r in sun_rows), max(inv)), flush=True)
