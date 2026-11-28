# TL26-BATCH-05 revision 2 (Claude): the helmet keeper turned about the helmet axis; what the engineering camera r2-entry-locker shows of the neck ring at 720p.
# Usage: python l7_scan.py <pieces.npz of revision 1> <inspection-plan.json> <row> <az,az,...>     az = degrees from +Y (the room) towards +X (the door); negative = towards the bulkhead side
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
import w1_view as V
S = K.Pieces(sys.argv[1]); plan = json.load(open(sys.argv[2], encoding='utf-8')); ROW = int(sys.argv[3]); AZ = [] if sys.argv[4] == 'none' else [float(a) for a in sys.argv[4].split(',')]; sh = {s['name']: s for s in plan['shots']}['r2-entry-locker']
xf = {p: np.vstack([np.array(m, float).reshape(3, 4), [0, 0, 0, 1]]) for p, m in sh['transforms'].items()}; cam = V.Cam(sh['eye'], sh['target'], sh['hfov'], 1280, 720); HC = np.array([719.5, -400.0, 130.0])
lat = np.flatnonzero(np.array([p.startswith('suit_locker_cradle_latch') for p in S.piece])); ring = np.flatnonzero(np.array([p.startswith('suit_helmet_neck_ring') for p in S.piece])); pad = np.flatnonzero(np.array([p.startswith('suit_locker_cradle_latch_paddle') for p in S.piece]))
P0 = S.pts.copy(); mask = ~np.isin(S.part, ['SM_TL26_Glass']); rows = lambda idx: np.concatenate([np.arange(S.off[i], S.off[i + 1]) for i in idx]); LR = rows(lat)
def runs(xs):
    out = []; xs = sorted(xs)
    for x in xs:
        if out and x == out[-1][1] + 1: out[-1][1] = x
        else: out.append([x, x])
    return ['%d-%d' % (a, b) for a, b in out]
def show(tag):
    Tt, Oo = S.tris(mask, xf); ib = V.raster(cam, Tt, Oo)[0]; r = np.isin(ib, ring); l = np.isin(ib, lat); p = np.isin(ib, pad); yy = np.flatnonzero(r.any(1))
    print('%-10s ring px %5d  keeper px %5d (paddle %4d)  row %d: ring %s | keeper %s' % (tag, r.sum(), l.sum(), p.sum(), ROW, runs(np.flatnonzero(r[ROW])), runs(np.flatnonzero(l[ROW]))), flush=True)
    return int(r.sum())
r0 = show('as built')
S.pts[LR] = 1e6; rfree = show('no keeper'); print('ring hidden by the keeper as built:', rfree - r0, 'px')
for a in AZ:                                                            # the keeper as built, turned further about the helmet axis (pass 'none' to skip)
    c, s = math.cos(math.radians(-a)), math.sin(math.radians(-a)); Q = P0[LR] - HC; S.pts[LR] = np.c_[Q[:, 0] * c - Q[:, 1] * s, Q[:, 0] * s + Q[:, 1] * c, Q[:, 2]] + HC      # az is clockwise seen from above
    n = show('az %g' % a); print('            ring hidden by the keeper: %d px' % (rfree - n), flush=True)
