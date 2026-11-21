# Qinghe service desk (Claude): readability of Nameplate and Screen from the service side after the additions. Eye positions in front of the
# service face (desk frame, x -120..-300 cm, y -60..60, eye z 155..180); sight lines to the four corners and centre of each sign (socket
# location, width x height from WayfarerSurfaceArt.cpp :26-27, facing -X) must not cross any added box (slab test), and the sign must face
# the eye. Also: the added parts' closest approach to the service point (483,1200,10) / (-37,0,175.5) and to the floor standing area.
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); PR = json.load(open(os.path.join(HERE, 'params.json')))
boxes = {k: (np.array(v['lo'], float), np.array(v['hi'], float)) for k, v in PR.items() if isinstance(v, dict)}
signs = {'Nameplate': (np.array([-35.2, 0, 185.5]), 62, 4.6), 'Screen': (np.array([-35.2, 0, 157.0]), 54, 36)}
def seg_hits_box(a, b, lo, hi):
    d = b - a; t0, t1 = 0.0, 1.0
    for i in range(3):
        if abs(d[i]) < 1e-12:
            if a[i] < lo[i] or a[i] > hi[i]: return False
        else:
            ta, tb = (lo[i] - a[i]) / d[i], (hi[i] - a[i]) / d[i]
            if ta > tb: ta, tb = tb, ta
            t0, t1 = max(t0, ta), min(t1, tb)
            if t0 > t1: return False
    return t1 > 1e-6 and t0 < 1 - 1e-6
res = {}; blocked = []
eyes = [np.array([x, y, z]) for x in (-120, -160, -200, -250, -300) for y in (-60, -30, 0, 30, 60) for z in (155, 168, 180)]
for name, (c, w, h) in signs.items():
    pts = [c + np.array([0, sy * w / 2, sz * h / 2]) for sy in (-1, 1) for sz in (-1, 1)] + [c]
    n_lines = 0; n_block = 0
    for e in eyes:
        for p in pts:
            n_lines += 1
            for k, (lo, hi) in boxes.items():
                if seg_hits_box(e, p, lo, hi): n_block += 1; blocked.append((name, e.tolist(), p.round(1).tolist(), k)); break
    res[name] = dict(lines=n_lines, blocked=n_block)
print(json.dumps(res)); print('examples', blocked[:6])
sp = np.array([-37.0, 0, 175.5])
near = {k: float(np.linalg.norm(np.clip(sp, lo, hi) - sp)) for k, (lo, hi) in boxes.items()}
stand = np.array([-250.0, 0, 0]); stand_d = {k: float(np.linalg.norm((np.clip(stand, lo, hi) - stand)[:2])) for k, (lo, hi) in boxes.items()}
out = dict(eyes=len(eyes), signs=res, blockedExamples=blocked[:10], gapToServicePointCm={k: round(v, 1) for k, v in near.items()},
           planGapToStandingMarkerCentreCm={k: round(v, 1) for k, v in stand_d.items()}, canopyClearHeightCm=PR['canopy']['lo'][2], counterTopCm=PR['counter']['hi'][2])
json.dump(out, open(os.path.join(HERE, 'out', 'sightline-check.json'), 'w'), indent=1); print(json.dumps(out))
