# ART-UI-07-WINDOW-MOTION (Claude, MAIN306): recovers the game's projection from the MAIN306 yaw run (Helm306/r2 approach-frames.json).
# Every client frame lists the screen pixels of the six approach beacons (relay/approach/1..3 left/right) at a pose the readings give
# exactly (BerthOffset, RightDegrees; Yaw from them). A least-squares fit (Levenberg-Marquardt, numeric Jacobian) finds:
# - the beacons' places: pair k at world X = -w_k (left, as the station names it) / +w_k, height Y_k, along the approach at Z_k;
# - the seat camera: forward offset, height, pitch and focal length (1080p pixels), from the seat frames (approach instants and docked);
# - the chase camera: one focal length and pitch, and per instant where it trails the ship (it is not rigid), from the chase frames,
#   with the beacons held where the seat put them.
# World: berth at the origin, +X = pilot-left on the way in, Y up, the ship comes from -Z; Forward = (-sin Yaw, 0, -cos Yaw).
# Usage: python fit_cameras.py <游戏 root> <out json>
import sys, os, json, math
import numpy as np
ROOT, OUT = sys.argv[1:3]
F = json.load(open(os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Helm306', 'r2', 'approach-frames.json'), encoding='utf-8'))['captures']['yaw1080']['frames']


def pose(f):
    if f['dock']:
        return np.array([0., 0., 0.]), 0.0                                                   # docked: at the berth, Yaw eased to 0 (facing out)
    X, Y, Z = f['berthOffsetM']; aim = math.atan2(X, Z)                                       # Yaw that points the nose at the berth
    return np.array([X, Y, Z]), aim + math.radians(f['rightDeg'])                             # RightDegrees = aim - Yaw, measured to the pilot's right


def project(P, yaw, cam, B):
    """cam = (offset along the nose (+ ahead / - behind), height, pitch, focal[, offset to the pilot's right, heading offset]);
    the camera sits on the ship and turns with it; returns screen x, y at 1080p and the depth"""
    off, h, pitch, f = cam[:4]; side, dyaw = (cam[4], cam[5]) if len(cam) > 4 else (0., 0.)
    Fw = np.array([-math.sin(yaw), 0., -math.cos(yaw)]); Rs = np.array([math.cos(yaw), 0., -math.sin(yaw)]); Up = np.array([0., 1., 0.])
    C = P + Fw * off + Rs * side + Up * h; cy = yaw - dyaw                                       # dyaw > 0: the camera looks to the pilot's right
    Fc = np.array([-math.sin(cy), 0., -math.cos(cy)]); Rt = np.array([math.cos(cy), 0., -math.sin(cy)])
    Fp = Fc * math.cos(pitch) + Up * math.sin(pitch); Upp = -Fc * math.sin(pitch) + Up * math.cos(pitch)
    r = B - C; z = r @ Fp
    return 960 + f * (r @ Rt) / z, 540 - f * (r @ Upp) / z, z


def beacon(params, k, side):
    w, y, z = params[3 * k:3 * k + 3]; return np.array([-w if side == 'left' else w, y, z])


def obs(view, limit=4000):
    out = []
    for f in F:
        if f['view'] != view or f['event'] == 'resumed':
            continue
        P, yaw = pose(f)
        for m in f['markers']:
            if m.get('inFront') and m.get('pixel') and abs(m['pixel'][0] - 960) < limit and abs(m['pixel'][1] - 540) < limit:
                k = int(m['id'].split('/')[2]) - 1; out.append((f['event'], P, yaw, k, m['id'].split('/')[3], np.array(m['pixel'])))
    return out


def lm(fun, x0, iters=200):
    x = np.array(x0, float); lam = 1e-2
    for _ in range(iters):
        r = fun(x); J = np.empty((len(r), len(x)))
        for j in range(len(x)):
            d = np.zeros_like(x); d[j] = 1e-6 * max(1, abs(x[j])); J[:, j] = (fun(x + d) - r) / d[j]
        A = J.T @ J; g = J.T @ r
        while True:
            step = np.linalg.solve(A + lam * np.diag(np.diag(A) + 1e-9), -g); r2 = fun(x + step)
            if r2 @ r2 < r @ r:
                x = x + step; lam = max(1e-9, lam / 3); break
            lam *= 4
            if lam > 1e12:
                return x
    return x


seat = obs('seat')
def res_seat(x):
    cam = x[9:13]; out = []
    for ev, P, yaw, k, side, px in seat:
        u, v, z = project(P, yaw, cam, beacon(x, k, side)); out += [u - px[0], v - px[1]]
    return np.array(out)
# start: pair 1 near the mouth, pair 2 farther out, pair 3 behind the ship at 296 m; seat 2 m ahead, 1 m up, level, 90 deg lens
x0 = [12, 0, -60, 25, 0, -150, 30, 0, -320, 2, 1, 0, 960]
xs = lm(res_seat, x0); rs = res_seat(xs)
chase = obs('chase', limit=8000)
# the chase camera follows the ship but not rigidly (its offset and heading differ from instant to instant): one focal length and
# pitch, and per instant its place behind / beside / above the ship and its heading offset; the beacons stay where the seat put them
# pair 3 the seat sees only from the berth (one ray per beacon), so its place is refitted here with the chase frames, which see it
EV = ['auto', 'off_axis', 'corrected']
def res_chase(c):
    out = []; b = np.array(xs[:9], float); b[6:9] = c[14:17]
    for ev, P, yaw, k, side, px in chase:
        i = EV.index(ev); rig = c[2 + 4 * i: 6 + 4 * i]
        u, v, z = project(P, yaw, [rig[0], rig[2], c[1], c[0], rig[1], rig[3]], beacon(b, k, side))
        out += [u - px[0], v - px[1]] if z > 0 else [1e3, 1e3]
    return np.array(out)
best = None
for start in ([1200, -.4, -14, 4, 8, -.3], [1500, -.5, -18, 6, 10, -.4], [1000, -.3, -10, -4, 6, .2], [1800, -.6, -20, 8, 12, -.5]):
    for p3 in (list(xs[6:9]), [56, -5, -302]):
        c = lm(res_chase, start[:2] + start[2:] * 3 + p3, 400); e = float(np.sum(res_chase(c) ** 2))
        if best is None or e < best[0]:
            best = (e, c)
xc = best[1]; rc = res_chase(xc); xs = np.array(xs, float); xs[6:9] = xc[14:17]
beacons = {'%d/%s' % (k + 1, s): beacon(xs, k, s).round(3).tolist() for k in range(3) for s in ('left', 'right')}
report = {'source': 'Starship-Unreal-Lab/Automation/Evidence/Helm306/r2/approach-frames.json (yaw1080)', 'beacons': beacons,
          'seat': dict(zip(('ahead', 'height', 'pitchRad', 'focal1080'), xs[9:13].round(5).tolist())), 'chase': {'focal1080': round(float(xc[0]), 3), 'pitchRad': round(float(xc[1]), 5),
                    'rig': {e: dict(zip(('ahead', 'right', 'height', 'yawOffsetRad'), xc[2 + 4 * i: 6 + 4 * i].round(4).tolist())) for i, e in enumerate(EV)}},
          'seatResidualPx': {'rms': round(float(np.sqrt(np.mean(rs ** 2))), 3), 'max': round(float(np.abs(rs).max()), 3), 'points': len(seat)},
          'chaseResidualPx': {'rms': round(float(np.sqrt(np.mean(rc ** 2))), 3), 'max': round(float(np.abs(rc).max()), 3), 'points': len(chase)},
          'perPoint': [{'view': 'seat', 'event': o[0], 'beacon': '%d/%s' % (o[3] + 1, o[4]), 'native': o[5].round(1).tolist(), 'fit': [round(float(rs[2 * i] + o[5][0]), 1), round(float(rs[2 * i + 1] + o[5][1]), 1)]} for i, o in enumerate(seat)]
          + [{'view': 'chase', 'event': o[0], 'beacon': '%d/%s' % (o[3] + 1, o[4]), 'native': o[5].round(1).tolist(), 'fit': [round(float(rc[2 * i] + o[5][0]), 1), round(float(rc[2 * i + 1] + o[5][1]), 1)]} for i, o in enumerate(chase)]}
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump(report, open(OUT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print(json.dumps({k: report[k] for k in ('beacons', 'seat', 'chase', 'seatResidualPx', 'chaseResidualPx')}, ensure_ascii=False))
