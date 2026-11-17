# ART-WORLD-14 candidate-approach-scarp-p0 (Claude, MAIN610): the scarp design as a depth field over the chart of the scoped region.
# Chart coordinates of the design: s = metres along the flank (0 at the screen-right end of the scope, 148 at its screen-left end),
# h = metres above the lower perimeter (0 .. 86). Depth d >= 0 is measured INTO the rock along the source surface normal.
# One stepped break, read from the lip downward. The approach sun stands behind and 17 degrees above the camera, so only faces that
# look down go dark; faces parallel to the old surface stay lit. The two break faces therefore lean into the rock under their lips:
#   lip        irregular line from s 142 to s 56 with a jog round the corner of the cut terrace at s 112; the rock above it is untouched
#   face A     break face under the lip, leaning 35 degrees into the rock (the lip overhangs it), up to 11.5 m deep
#   bench      a rock bench parallel to the old surface, a wedge 1 .. 13 m wide: it exists only from s 136 to s 84, so its ends are
#              offset from the ends of the lip and face B is not parallel to face A
#   face B     second, shorter break face (40 degrees), up to 6 m deeper
#   rear face  the next rock face behind, parallel to the old surface
#   ramp       up-facing return from the foot of the rear face to the old surface
# Every depth tapers to nothing along the lip toward both ends. The field is piecewise linear on a curvilinear grid (irregular columns,
# eight rows that follow the break lines); outside the grid the depth is 0. The lip has a small seeded jitter; the depths follow one
# smooth profile (no per-column depth noise, so the faces do not break into facets).
# Compositions tried before this one inside the same single version, all rendered at the approach pose and dropped (see README):
# 61 degree walls (seen as two thin dark lines), a tight stair of steep walls (two parallel stripes), two near-level tiers (a slab).
import numpy as np
SEED = 610
LIP = [(142.0, 79.0), (140.0, 78.8), (134.0, 75.0), (128.0, 69.0), (122.0, 62.0), (116.0, 55.0), (113.5, 49.0), (112.2, 41.5), (108.0, 41.0), (100.0, 42.5), (92.0, 44.0), (84.0, 39.5), (74.0, 35.5), (64.0, 31.0), (56.0, 28.5), (52.0, 28.0)]
DA = [(142.0, 0.0), (140.0, 1.5), (134.0, 6.0), (128.0, 10.0), (122.0, 11.5), (116.0, 10.5), (113.5, 8.0), (112.2, 6.0), (108.0, 5.5), (100.0, 5.0), (92.0, 4.5), (84.0, 3.5), (74.0, 2.5), (64.0, 1.2), (56.0, 0.0), (52.0, 0.0)]
DB = [(142.0, 0.0), (136.0, 0.0), (132.0, 2.5), (126.0, 5.0), (120.0, 6.0), (114.0, 5.0), (112.2, 3.5), (106.0, 3.0), (98.0, 2.0), (90.0, 1.0), (84.0, 0.0), (52.0, 0.0)]
BENCH = [(142.0, 1.0), (136.0, 1.0), (132.0, 4.0), (126.0, 9.0), (120.0, 13.0), (114.0, 11.0), (112.2, 6.0), (106.0, 6.0), (98.0, 5.0), (90.0, 3.5), (84.0, 1.0), (52.0, 1.0)]
WALL = 1.43                    # run of face A in the chart per metre of depth: it leans 35 degrees into the rock under its lip
WALL_B = 1.19                  # face B: 40 degrees
RAMP = 0.8                     # run of the return ramp per metre of depth (51 degrees, up-facing: about as bright as the outer rock)
REAR = 9.0                     # height of the rear face where there is room
GAP = 0.9                      # rows stay this far apart where a feature has tapered out
APRON = 3.0                    # undisturbed strip of grid above the lip
CLEAR = 5.0                    # the grid stays this far inside the locked lower perimeter
ZONES = ['apron', 'wallA', 'bench', 'wallB', 'rear', 'rear', 'ramp']
def pl(points, x):
    xs = np.array([p[0] for p in points]); ys = np.array([p[1] for p in points]); o = np.argsort(xs); return float(np.interp(x, xs[o], ys[o]))
def columns():
    rng = np.random.default_rng(SEED); keys = sorted(set(p[0] for tab in (LIP, DA, DB, BENCH) for p in tab), reverse=True); out = []
    for a, b in zip(keys[:-1], keys[1:]):
        out.append(a); n = int(np.ceil((a - b) / 3.4))
        if n > 1: out += (a - (a - b) * (np.arange(1, n) + rng.uniform(-0.22, 0.22, n - 1)) / n).tolist()
    out.append(keys[-1]); return np.array(out)
def build(lower_perimeter_h):
    """lower_perimeter_h(s) -> h of the locked lower edge at s.  Returns S (K,), H (K, 8) row heights, D (K, 8) depths, zone of each of the 7 row strips"""
    rng = np.random.default_rng(SEED + 1); S = columns(); K = len(S); H = np.zeros((K, 8)); D = np.zeros((K, 8)); fit = []
    for k, s in enumerate(S):
        end = k in (0, K - 1); lip = pl(LIP, s) + (0.0 if end else rng.uniform(-0.35, 0.35)); floor = lower_perimeter_h(s) + CLEAR; room = lip - floor; q = 1.0
        while True:                                             # one profile for every column, scaled down only where the perimeter leaves less room
            da = pl(DA, s) * q; db = pl(DB, s) * q; bw = pl(BENCH, s); a = max(WALL * da, GAP); b = max(bw, GAP); c = max(WALL_B * db, GAP); d0 = da + db; lr = max(REAR * min(1.0, d0 / 6.0), 2 * GAP); run = max(RAMP * d0, GAP)
            if a + b + c + lr + run <= room: break
            lr2 = max(room - (a + b + c + run), 2 * GAP)
            if a + b + c + lr2 + run <= room + 1e-9: lr = lr2; break
            q *= 0.94; assert q > 0.05, ('no room under the lip', s, room)
        footA = lip - a; edgeB = footA - b; footB = edgeB - c; foot = footB - lr; bottom = foot - run; rows = [lip + APRON, lip, footA, edgeB, footB, footB - 0.5 * lr, foot, bottom]
        assert all(x - y > 0.5 for x, y in zip(rows[:-1], rows[1:])) and bottom >= floor - 1e-6, (s, rows, floor)
        H[k] = rows; D[k] = [0.0, 0.0, da, da, d0, d0, d0, 0.0]; fit.append(q)
    build.scale = fit; return S, H, D, ZONES
