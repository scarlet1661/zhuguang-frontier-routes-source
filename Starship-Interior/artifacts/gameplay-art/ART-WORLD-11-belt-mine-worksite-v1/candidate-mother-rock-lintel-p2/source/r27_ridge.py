# 砾环 whole mother rock 721W -> top straight ridge fix (engineering Shipping review 42f13385: the oblique-above view reads a ~440 m straight
# "plank" edge = the north shoulder mass's y >= 20 clamp side meeting ONE shoulder plane). Only the four north-shoulder blocks are replaced;
# every other block is copied verbatim from the frozen q10 params, so buttress, belly, rear lip, corner facet, N1-N3, roof overhang and
# pad inlay are bit-identical inputs.
# New shoulder = four staggered segments, each one buried mass trimmed by its own fracture panel; neighbours differ in south-edge line
# (y 8 / 30 / 45 / 15) and in panel height and dip, and overlap by 15-20 m in x, so the crest breaks into stepped, offset blocks instead
# of one straight arris. Each mass's south edge is drawn as a slanted line (y varies along x) to avoid edges parallel to X.
# Usage: python r27_ridge.py <q10 json> <base721 npz> <out json>
import sys, json
import numpy as np
Q = json.load(open(sys.argv[1])); BV = np.load(sys.argv[2]); BT = BV['V'][BV['F']]; rng = np.random.default_rng(7227)
def plane(n, p, keep):
    n = np.array(n, float); n /= np.linalg.norm(n); d = float(n @ np.array(p, float))
    if n @ np.array(keep, float) > d: n, d = -n, -d
    return [*n.tolist(), d]
box = lambda x0, x1, y0, y1, z0, z1: [[-1, 0, 0, -x0], [1, 0, 0, x1], [0, -1, 0, -y0], [0, 1, 0, y1], [0, 0, -1, -z0], [0, 0, 1, z1]]
def topz(x, y):
    a, b, c = BT[:, 0], BT[:, 1], BT[:, 2]; d = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1]); ok = np.abs(d) > 1e-9; d = np.where(ok, d, 1)
    l1 = ((b[:, 1] - c[:, 1]) * (x - c[:, 0]) + (c[:, 0] - b[:, 0]) * (y - c[:, 1])) / d; l2 = ((c[:, 1] - a[:, 1]) * (x - c[:, 0]) + (a[:, 0] - c[:, 0]) * (y - c[:, 1])) / d
    l3 = 1 - l1 - l2; m = ok & (l1 >= 0) & (l2 >= 0) & (l3 >= 0); z = l1 * a[:, 2] + l2 * b[:, 2] + l3 * c[:, 2]
    return float(z[m].max()) if m.any() else None
# segments: x range, south edge y at x0 and at x1 (slanted), panel normal, panel point (fold heights differ by 6-14 m between neighbours)
SEG = [dict(name='north shoulder seg rear', x=(-290, -140), ys=(30, 18), n=(-0.08, 0.36, 0.93), p=(-150, 25, 222)),
       dict(name='north shoulder seg mid-rear', x=(-160, 20), ys=(45, 22), n=(0.02, 0.34, 0.94), p=(-70, 40, 222)),
       dict(name='north shoulder seg mid-front', x=(0, 175), ys=(8, 26), n=(0.06, 0.36, 0.93), p=(100, 25, 223)),   # 223: keeps the AABB z-max vertex (6.9, -23.3, 246.5)
       dict(name='north shoulder seg front', x=(155, 292), ys=(40, 30), n=(0.12, 0.26, 0.96), p=(220, 35, 226))]
NEW = []
for s in SEG:
    n = np.array(s['n'], float); n /= np.linalg.norm(n); P = []
    # v11b: the panel passes ~3 m UNDER the original crest along the segment's south edge (30th percentile), so no mass wall stands above the
    # crest: the ridge line stays the original irregular crest and the shoulder face grows north from it
    # v11c: the south edge follows the ACTUAL crest of the original ridge (for each x the y of the highest base point, y -80..220), so the
    # mass starts on the crest, not on its south slope
    XS = np.linspace(s['x'][0], s['x'][1], 15); CY, CZ = [], []
    for x in XS:
        yy = np.arange(-80, 221, 5.0); zz = np.array([topz(x, y) or -1e9 for y in yy]); CY.append(yy[zz.argmax()]); CZ.append(zz.max())
    CY = np.array(CY); CY = np.array([np.median(CY[max(0, i - 1):i + 2]) for i in range(len(CY))]); CZ = np.array([topz(x, y) for x, y in zip(XS, CY)])
    s['ys'] = (float(CY[0]), float(CY[-1])); s['crest'] = (XS, CY)
    # v11d: panel heights as before (no extra removal of the north shelf); the mass's south row sits ON the crest (top at crest height + 1 m),
    # the next row 45 m north reaches the panel, so the convex hull forms an irregular sloping bevel from the crest up to the shoulder face
    # instead of a vertical wall standing above the crest (the straight "plank" edge of the Shipping review)
    p0 = s['p']; print(s['name'], 'crest y', CY.round(0).tolist(), 'crest z', CZ.round(0).tolist())
    for x in np.linspace(s['x'][0], s['x'][1], 8):
        ysouth = float(np.interp(x, s['crest'][0], s['crest'][1])); zc = topz(x, ysouth)
        if zc is not None and zc >= 110:
            j = rng.uniform(-4, 4); P.append((x + j, ysouth, zc - 6.0)); P.append((x + j, ysouth, zc + 1.0))
        for y in np.linspace(ysouth + 45, 330, 6):
            zt = topz(x, y)
            if zt is None or zt < 110 or (x > 200 and y > 120): continue            # v10 rule: keep the pocket behind the 721 roof overhang open
            zp = p0[2] - (n[0] * (x - p0[0]) + n[1] * (y - p0[1])) / n[2]
            if zp <= zt - 2: continue
            j = rng.uniform(-5, 5, 2); P.append((x + j[0], y + max(j[1], 0), zt - 6.0)); P.append((x + j[0], y + max(j[1], 0), zp + 8.0))
    P = np.round(np.clip(P, [-404.0, -80.0, 104.0], [292.0, 336.0, 245.0]), 3).tolist()
    NEW.append(dict(name=s['name'] + ' mass', kind='add', points=P))
    ysouth_min = float(s['crest'][1].min())
    # cut region in x: outer ends as the v10 panels (rear to x -500, front to x 400: no new end walls); where this panel is the LOWER one
    # of a seam the bound leans ~50 deg (x shifts by 1.2 m per m of height above the seam's low panel) so the step between neighbouring
    # panels is a sloping facet, not a vertical box wall
    K = 1.2; bx = box(s['x'][0], s['x'][1], ysouth_min - 3, 400, 150, 400)
    def lean_min(x0, zl): v = np.array([-1.0, 0, -K]); return [*(v / np.linalg.norm(v)).tolist(), float(-(x0 + K * zl) / np.linalg.norm(v))]
    def lean_max(x1, zl): v = np.array([1.0, 0, -K]); return [*(v / np.linalg.norm(v)).tolist(), float((x1 - K * zl) / np.linalg.norm(v))]
    LB = {'north shoulder seg rear': (box(-500, 0, 0, 0, 0, 0)[0], lean_max(-140, 194)), 'north shoulder seg mid-rear': (bx[0], bx[1]),
          'north shoulder seg mid-front': (lean_min(0, 197), lean_max(175, 186)), 'north shoulder seg front': (bx[0], box(0, 400, 0, 0, 0, 0)[1])}[s['name']]
    NEW.append(dict(name=s['name'] + ' face', kind='cut', planes=[plane(n, p0, (p0[0], 100, 400)), LB[0], LB[1]] + bx[2:]))
    print(s['name'], 'mass points', len(P) // 2, 'south edge y', s['ys'])
OLD = {'north shoulder mass front', 'north shoulder mass rear', 'north shoulder face front', 'north shoulder face rear'}
B = [b for b in Q['blocks'] if b['name'] not in OLD]; assert len(B) == len(Q['blocks']) - 4
k = next(i for i, b in enumerate(B) if b['kind'] == 'cut' and b['name'].startswith('rear ridge break'))
out = B[:k] + NEW + B[k:]
json.dump(dict(note='721W ridge fix: q10 blocks verbatim except the north shoulder (4 staggered segments); adds unioned then cuts subtracted', blocks=out), open(sys.argv[3], 'w'), indent=1)
print('blocks', len(out))
