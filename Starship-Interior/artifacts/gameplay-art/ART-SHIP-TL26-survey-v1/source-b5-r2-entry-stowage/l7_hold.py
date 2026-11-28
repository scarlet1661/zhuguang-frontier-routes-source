# TL26-BATCH-05 revision 2 (Claude): does the keeper still hold the neck ring when it is turned to the side-front? Plan-view model from the layout numbers:
# neck ring = circle r 11.3 on the seat; rear stop = wall r 11.7 over 210..330 degrees (angle from +X); keeper body = flat face 11.5 from the axis, 5 cm wide;
# keeper nose = edge 10.7 from the axis, 4 cm wide, 0.25 cm above the ring. The ring is slid in every direction until it meets stop or keeper body;
# reported: the largest slide and the smallest overlap of the nose over the ring anywhere in that play. Usage: python l7_hold.py <keeper azimuth,...>   (0 = front, 50 = revision 2)
import sys, math
import numpy as np
R, RS, DB, WB, DN, WN = 11.3, 11.7, 11.5, 2.5, 10.7, 2.0
stop = np.array([[RS * math.cos(math.radians(a)), RS * math.sin(math.radians(a))] for a in np.arange(210.0, 330.01, 0.25)])
def seg(az, dist, half, n=81):
    a = math.radians(90.0 + az); nrm = np.array([math.cos(a), math.sin(a)]); tan = np.array([-nrm[1], nrm[0]]); return np.array([nrm * dist + tan * t for t in np.linspace(-half, half, n)])
ARC = len(sys.argv) > 2 and sys.argv[2] == 'arc'                         # arc: body and nose follow the ring as built in revision 2 (both +-11.5 degrees; body face at r 11.55, nose edge at r 10.7) instead of flat faces
def arcp(az, r, half): return np.array([[r * math.cos(math.radians(90.0 + az + t)), r * math.sin(math.radians(90.0 + az + t))] for t in np.linspace(-half, half, 81)])
for az in [float(v) for v in sys.argv[1].split(',')]:
    body, nose = (arcp(az, 11.55, 11.5), arcp(az, DN, 11.5)) if ARC else (seg(az, DB, WB), seg(az, DN, WN)); free = lambda d: np.linalg.norm(stop - d, axis=1).min() >= R - 1e-9 and np.linalg.norm(body - d, axis=1).min() >= R - 1e-9
    ov = lambda d: R - np.linalg.norm(nose - d, axis=1).min(); best = (0.0, None); worst = (ov(np.zeros(2)), 0.0, None); unbounded = []
    for phi in np.arange(0.0, 360.0, 1.0):
        u = np.array([math.cos(math.radians(phi)), math.sin(math.radians(phi))]); s = 0.0
        while s < 6.0 and free(u * (s + 0.01)): s += 0.01
        if s >= 6.0: unbounded.append(phi); continue
        if s > best[0]: best = (s, phi)
        for t in np.arange(0.0, s + 1e-9, 0.01):
            o = ov(u * t)
            if o < worst[0]: worst = (o, t, phi)
    print('keeper at %5.1f deg from the front: nose over the ring at rest %.2f cm (centre) / %.2f (ends); largest slide %.2f cm (direction %s deg from +X); smallest nose overlap in the play %.2f cm (slide %.2f towards %s); directions with no stop: %s'
          % (az, R - DN, (R - DN) if ARC else R * math.cos(math.asin(WN / R)) - DN, best[0], best[1], worst[0], worst[1], worst[2], unbounded or 'none'))
