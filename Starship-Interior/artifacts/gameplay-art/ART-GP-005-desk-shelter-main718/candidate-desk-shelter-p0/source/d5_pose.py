# Qinghe service desk (Claude): camera pose in the DESK frame (UE component space, cm; service face = -X, signs at x -35.2) from the box's
# visible corners in the MAIN718 c03-surface-arrival 720p frame. Known: FOV 52 (WayfarerCharacter.cpp :141, BerthFovExtra 0 after landing),
# no roll (HullView rotation). Unknown: camera yaw / pitch in the desk frame and camera position (5). Corner identity is decided per yaw
# (farthest / nearest / left / right of the top quad), then Gauss-Newton; the best yaw over a 360 deg scan wins.
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
OBS = dict(top_left=(266.0, 369.5), top_far=(281.5, 365.5), top_right=(295.5, 369.5), top_near=(281.0, 374.0),
           bot_left=(272.0, 420.5), bot_near=(284.0, 425.0), bot_right=(298.0, 417.0))
F = 640 / np.tan(np.radians(26))
corners = np.array([[x, y, z] for x in (-35, 35) for y in (-40, 40) for z in (0, 190.5)], float)
def basis(yaw, pitch):
    f = np.array([np.cos(pitch) * np.cos(yaw), np.cos(pitch) * np.sin(yaw), np.sin(pitch)]); r = np.array([-np.sin(yaw), np.cos(yaw), 0.0]); u = np.cross(f, r)
    if u[2] < 0: u = -u
    return f, r, u
def proj(p, X):
    yaw, pitch, cx, cy, cz = p; f, r, u = basis(yaw, pitch); c = X - np.array([cx, cy, cz]); z = c @ f
    return np.stack([640 + F * (c @ r) / z, 360 - F * (c @ u) / z], -1), z
def assign(p):
    xy, z = proj(p, corners); top = [i for i in range(8) if corners[i, 2] > 100]; ztop = {i: z[i] for i in top}
    far = max(top, key=lambda i: ztop[i]); near = min(top, key=lambda i: ztop[i]); side = [i for i in top if i not in (far, near)]
    left, right = sorted(side, key=lambda i: xy[i, 0]); bot = lambda i: [j for j in range(8) if np.allclose(corners[j, :2], corners[i, :2]) and corners[j, 2] < 100][0]
    return dict(top_left=left, top_far=far, top_right=right, top_near=near, bot_left=bot(left), bot_near=bot(near), bot_right=bot(right))
def resid(p, A):
    xy, z = proj(p, corners); return np.concatenate([xy[A[k]] - np.array(v) for k, v in OBS.items()])
best = None
for yd in range(0, 360, 10):
    for pd in (-10, -20, -30):
        # start: camera 30 m away along -forward from the desk centre
        yaw, pitch = np.radians(yd), np.radians(pd); f, _, _ = basis(yaw, pitch); c0 = np.array([0, 0, 95.0]) - f * 3000
        p = np.array([yaw, pitch, *c0])
        for it in range(60):
            A = assign(p); r0 = resid(p, A); J = np.zeros((len(r0), 5))
            for k, h in enumerate((1e-4, 1e-4, 0.5, 0.5, 0.5)):
                q = p.copy(); q[k] += h; J[:, k] = (resid(q, A) - r0) / h
            step = np.linalg.lstsq(J, -r0, rcond=None)[0]; p = p + step
            if np.abs(step).max() < 1e-6: break
        A = assign(p); r = resid(p, A); xy, z = proj(p, corners)
        if (z > 0).all() and (best is None or (r ** 2).sum() < best[0]): best = ((r ** 2).sum(), p.copy(), A)
rss, p, A = best; yaw, pitch = np.degrees(p[:2]); cam = p[2:]
print('rms px %.2f' % np.sqrt(rss / 14), 'yaw %.1f pitch %.1f' % (yaw, pitch), 'camera in desk frame', cam.round(1), 'distance %.1f m' % (np.linalg.norm(cam - np.array([0, 0, 95])) / 100))
print('assignment', {k: corners[v].tolist() for k, v in A.items()})
# where does the service face (-X) point on screen? project the desk centre and a point 150 cm in front of it
xy, _ = proj(p, np.array([[0, 0, 0.0], [-150, 0, 0.0], [-35.2, 0, 157], [-35.2, 0, 185.5]])); print('centre', xy[0].round(1), 'front 1.5 m', xy[1].round(1), 'screen socket', xy[2].round(1), 'nameplate socket', xy[3].round(1))
json.dump(dict(yawDeg=float(yaw), pitchDeg=float(pitch), cameraDeskCm=cam.tolist(), fovDeg=52, rmsPx=float(np.sqrt(rss / 14)), observations=OBS), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pose.json'), 'w'), indent=1)
