# ART-WORLD-02 P1 (Claude): camera frames for the CPU comparisons, read from the native runs (no synthetic ship pose).
#   current-default   MAIN262 frozenReference world262-native.json arrivalFrames (50 Hz): the frames where the ship first crosses 180 m
#                     and 95 m out (the shortest-boom frame sits inside the dark hangar mouth and is reported in data, not rendered)
#   proposed-chase    MAIN263 camera263-native.json routes[].frames (candidate, enabledByDefault false): eyeCm is the camera offset in
#                     ship-local axes (equal to camera - ship at yaw 0); ship = camera - R(-yaw) eye (UE cm) reproduces the recorded berth
#                     distance on every frame (checked, 0.5 m); the frame whose ship y is nearest to the default frame's ship y
# Both look at the boom pivot (ship + 1 m, MAIN262 camera.current); FOV 52 (P0 default orbit; the runs record none).
# Usage: python w02m_frames.py <游戏 root> <work dir>
import sys, os, json, hashlib, math
import numpy as np
ROOT, WORK = sys.argv[1:3]
LAB = 'Starship-Unreal-Lab/'
NAT262 = (LAB + 'Automation/Evidence/World262-20261031/runtime-20261031-140854-716984e2/world262-native.json', '07182eb11371a66e125922615d85175201828357df0f0bb146956e7989f1ce7a')
CAM263 = LAB + 'Automation/Evidence/Camera263-20261031/runtime-20261031-143504-c864e81e/camera263-native.json'
CON263 = (LAB + 'Docs/ArtContracts/flight-camera-main263.json',)
sha = lambda p: hashlib.sha256(open(os.path.join(ROOT, p), 'rb').read()).hexdigest()
if sha(NAT262[0]) != NAT262[1]:
    raise SystemExit('MAIN262 native reference changed')
N = json.load(open(os.path.join(ROOT, NAT262[0]), encoding='utf-8')); C = json.load(open(os.path.join(ROOT, CAM263), encoding='utf-8'))
site = lambda u: [float(u[1]) / 100, float(u[0]) / 100, float(u[2]) / 100]


def chase_ship_ue(g):
    """ship = camera - R(-yaw) eye: the inverse yaw rotation is the one that reproduces the recorded berth distance on every frame"""
    c, e, a = np.array(g['cameraSiteUEcm'], float), np.array(g['eyeCm'], float), float(g['yaw'])
    return c - np.array([math.cos(a) * e[0] + math.sin(a) * e[1], -math.sin(a) * e[0] + math.cos(a) * e[1], e[2]])
out = {'sources': {'default': {'path': NAT262[0], 'sha256': NAT262[1]}, 'chase': {'path': CAM263, 'sha256': sha(CAM263)},
                   'chaseContract': {'path': CON263[0], 'sha256': sha(CON263[0])}},
       'fovHDeg': 52.0, 'lookAt': 'ship + (0, 0, 1 m) boom pivot', 'shipYaw': 'UE yaw (rad); Blender rotation z = -yaw (ship nose = +Y at yaw 0)', 'frames': []}
for st in ('meadow', 'relay'):
    fr = next(s for s in N['stations'] if s['id'] == st)['arrivalFrames']; rt = next(r for r in C['routes'] if r['id'] == st)['frames']
    i180 = next(i for i, f in enumerate(fr) if f['positionUEcm'][0] <= 18000.0); i95 = next(i for i, f in enumerate(fr) if f['positionUEcm'][0] <= 9500.0)
    ib = min(range(len(fr)), key=lambda i: fr[i]['boomCm'])
    out.setdefault('minimumBoomFrames', {})[st] = {'index': ib, 'timeS': fr[ib]['time'], 'shipSiteM': site(fr[ib]['positionUEcm']), 'cameraSiteM': site(fr[ib]['cameraSiteUEcm']),
                                                   'boomM': fr[ib]['boomCm'] / 100}
    for tag, i in (('180m', i180), ('95m', i95)):
        f = fr[i]; ship = site(f['positionUEcm']); cam = site(f['cameraSiteUEcm'])
        out['frames'].append({'id': '%s_%s_default' % (st, tag), 'station': st, 'mode': 'current-default', 'index': i, 'timeS': f['time'], 'shipSiteM': ship,
                              'yawRadians': f['yawRadians'], 'cameraSiteM': cam, 'lookAtSiteM': [ship[0], ship[1], ship[2] + 1.0], 'boomM': f['boomCm'] / 100, 'docking': f['docking']})
        j = min(range(len(rt)), key=lambda k: abs(chase_ship_ue(rt[k])[0] / 100 - ship[1])); g = rt[j]
        cs = site(g['cameraSiteUEcm']); sh = site(chase_ship_ue(g).tolist())
        if abs(math.hypot(sh[0], sh[1]) - g['distance']) > 0.5:
            raise SystemExit('chase ship pose does not reproduce the recorded distance: %s' % g)
        out['frames'].append({'id': '%s_%s_chase' % (st, tag), 'station': st, 'mode': 'proposed-chase (MAIN263 candidate, not installed)', 'index': j, 'timeS': g['t'],
                              'distanceM': g['distance'], 'shipSiteM': sh, 'yawRadians': g['yaw'], 'cameraSiteM': cs, 'lookAtSiteM': [sh[0], sh[1], sh[2] + 1.0],
                              'boomM': g['boomCm'] / 100, 'docking': g['docking'], 'pairedWith': '%s_%s_default' % (st, tag)})
os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
json.dump(out, open(os.path.join(WORK, 'data', 'keyframes.json'), 'w', encoding='utf-8'), indent=1)
for f in out['frames']:
    print(f['id'], 'ship', np.round(f['shipSiteM'], 2), 'cam', np.round(f['cameraSiteM'], 2), 'boom', round(f['boomM'], 2))
