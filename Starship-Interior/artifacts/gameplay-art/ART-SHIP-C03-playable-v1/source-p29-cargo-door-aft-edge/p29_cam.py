# ART-SHIP-C03 P29: the cargo37 capture camera and the door angle in that capture.
# The game's exterior camera (WayfarerCharacter.cpp UpdateOrbit): eye = C + arm * (cos yaw cos el, sin yaw cos el, sin el), C = ship (0, 0, 100),
# look at C, horizontal FOV 52 (+ BerthFovExtra, 0 here); defaults yaw -0.68, el 0.36, arm 4210 for C-03 (ConfigureVesselSeat). Ship yaw in the world 0
# (the default camera already lands within ~9 px). yaw / el / arm are solved by least squares from 8 corners picked in cargo37-moving.png:
# the closed fore door (outer face, X -250 / -530, Z 200 / -25) and the open aft hatch frame (X -620 / -900). The aft door angle is then fitted from the
# 4 outer-skin corners of the open door in the same image. UE frame, left-handed: screen right = Z x forward.
# Usage: python p29_cam.py <out json>
import sys, json, math
import numpy as np
P3 = np.array([[-250, -463.6, 200], [-530, -463.6, 200], [-250, -487.5, -25], [-530, -487.5, -25],
               [-620, -463.6, 200], [-900, -463.6, 200], [-620, -487.5, -25], [-900, -487.5, -25]], float)
P2 = np.array([[809, 335], [865, 309], [814, 418], [868, 386], [871, 305], [921, 282], [876, 383], [923, 355]], float)
D3 = np.array([[-620, -463.6, 200], [-900, -463.6, 200], [-900, -487.5, -25], [-620, -487.5, -25]], float)     # outer skin corners (closed pose)
D2 = np.array([[878, 308], [921, 287], [976, 317], [936, 339]], float)                                          # same corners in the capture (open door)
PIV = np.array([-760.0, -455.209, 205.0])


def cam(yaw, el, arm, fov=52.0, C=(0, 0, 100)):
    d = np.array([math.cos(yaw) * math.cos(el), math.sin(yaw) * math.cos(el), math.sin(el)]); C = np.array(C, float); E = C + d * arm
    f = (C - E) / np.linalg.norm(C - E); r = np.cross([0, 0, 1], f); r /= np.linalg.norm(r); u = np.cross(f, r); return E, f, r, u, fov


def project(P, E, f, r, u, fov, W=1280, H=720):
    q = P - E; z = q @ f; fx = (W / 2) / math.tan(math.radians(fov) / 2); return np.stack([W / 2 + fx * (q @ r) / z, H / 2 - fx * (q @ u) / z], 1)


def res(p): return (project(P3, *cam(*p)) - P2).ravel()


p = np.array([-0.68, 0.36, 4210.0]); default_rms = float(np.sqrt((res(p) ** 2).mean()))
for it in range(60):
    r0 = res(p); J = np.zeros((len(r0), 3))
    for k in range(3): h = np.zeros(3); h[k] = 1e-4 * max(1, abs(p[k])); J[:, k] = (res(p + h) - r0) / h[k]
    dp = np.linalg.lstsq(J, -r0, rcond=None)[0]; p += dp
    if np.abs(dp).max() < 1e-8: break
E, f, r, u, fov = cam(*p); rr = res(p).reshape(-1, 2)


def rot(P, deg):
    a = math.radians(-deg); c, s = math.cos(a), math.sin(a); R = np.array([[1, 0, 0], [0, c, -s], [0, s, c]]); return (P - PIV) @ R.T + PIV


fits = [(deg, float(np.linalg.norm(project(rot(D3, deg), E, f, r, u, fov) - D2, axis=1).mean())) for deg in np.arange(0, 120.01, 0.5)]
best = min(fits, key=lambda x: x[1])
OUT = {'schema': 'c03-p29-camera-fit/1', 'model': 'WayfarerCharacter.cpp UpdateOrbit, look-at ship (0, 0, 100), FOV 52, ship yaw 0',
       'defaults': {'yaw': -0.68, 'elevation': 0.36, 'arm': 4210.0, 'rmsPx': round(default_rms, 2)},
       'solved': {'yaw': round(float(p[0]), 4), 'elevation': round(float(p[1]), 4), 'arm': round(float(p[2]), 1), 'eye': np.round(E, 1).tolist(), 'target': [0.0, 0.0, 100.0], 'horizontalFov': 52.0,
                  'rmsPx': round(float(np.sqrt((rr ** 2).mean())), 2), 'maxPx': round(float(np.abs(rr).max()), 2), 'residualsPx': np.round(rr, 1).tolist()},
       'correspondences': {'world': P3.tolist(), 'pixel': P2.tolist(), 'what': 'closed fore door outer face (4) and aft hatch frame (4) corners, picked by eye at 5x'},
       'doorAngle': {'bestDeg': float(best[0]), 'meanPx': round(best[1], 2), 'bindingsT1Deg': 93.9713, 'impliedT': round(best[0] / 93.9713, 2), 'corners': {'world(closed)': D3.tolist(), 'pixel': D2.tolist()},
                     'note': 'the game slerps the door from t0 to t1 by t (WayfarerVesselInterior.cpp SetMechanism): the capture is a mid-swing frame'},
       'visibleFaces': 'outer skin (up, cos 0.22 at t1), free edge (closed bottom, cos 0.46 at t1) and the fore end X -620 (cos 0.84); the inner face and the hinge edge face away'}
json.dump(OUT, open(sys.argv[1], 'w', encoding='utf-8', newline='\n'), indent=1)
print('P29_CAM', OUT['solved']['eye'], OUT['solved']['rmsPx'], 'door', best)
