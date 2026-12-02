# close-up search by projection: the upper interaction zone (top junction to the wall, fore end panel, all pull slots, the B niche lip and top) must be in frame
# (|x|, |y| <= 0.94); among those keep the frame where the locker front reads largest (span of the front between x 190 and 320 at z 100).
import itertools
import numpy as np
NEED = {'topFrontFore': (320, -401.8, 150.5), 'topBackFore': (320, -453.0, 150.5), 'topFrontAft': (190, -401.8, 150.5), 'nicheTopAft': (192, -402, 148), 'nicheLipFwd': (233, -402, 95),
        'nicheLipAft': (192, -402, 95), 'pull2bot': (277, -402, 82), 'pull0bot': (232, -402, 82), 'endFront82': (320, -402, 82), 'endBack82': (320, -460, 82)}
def proj(e, t, hf, pts):
    e = np.array(e, float); f = np.array(t, float) - e; f /= np.linalg.norm(f); r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r); u = np.cross(r, f); th = np.tan(np.radians(hf) / 2)
    out = {}
    for k, p in pts.items():
        v = np.array(p, float) - e; z = v @ f; out[k] = (float(v @ r / z / th), float(v @ u / z / th / (9 / 16)), z)
    return out
best = []
for ex, ey, ez, tx, tz, hf in itertools.product(range(340, 431, 10), range(-345, -284, 10), (140, 150, 160), (240, 255, 270), (95, 105, 115), (50, 55, 60)):
    e, t = (ex, ey, ez), (tx, -420, tz); pr = proj(e, t, hf, NEED)
    if any(z <= 0 or abs(x) > 0.94 or abs(y) > 0.94 for x, y, z in pr.values()): continue
    sp = proj(e, t, hf, {'a': (190, -402, 100), 'b': (320, -402, 100), 'c': (320, -448, 100)}); span = abs(sp['a'][0] - sp['b'][0]); side = abs(sp['b'][0] - sp['c'][0])
    best.append((round(min(span / 1.2, side / 0.3), 3), round(span, 3), round(side, 3), e, t, hf, {k: (round(pr[k][0], 2), round(pr[k][1], 2)) for k in ('topFrontFore', 'nicheTopAft', 'nicheLipAft', 'endBack82')}))
best.sort(key=lambda b: -b[0])
for b in best[:12]: print(b)
print(len(best))
