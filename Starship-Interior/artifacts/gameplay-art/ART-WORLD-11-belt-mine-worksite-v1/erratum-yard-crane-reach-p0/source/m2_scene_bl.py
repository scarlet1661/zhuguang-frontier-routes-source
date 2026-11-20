# MAIN702 (Claude): error-bounded whole-scene clearance of the slewing crane parts (boom outside r = 3 m, rope, hook, assumed 2 m bin) for
# (a) the W1 move -150 .. -115.7 hoisted, (b) the parked pose -43.60 -> pick -150 counter-clockwise at the installed hook height, no load,
# (c) the clockwise alternative. Scene = installed yard minus crane parts + Foreground660 rock + site.npz rows (no reuse02 / rock00).
# Samples: surfaces on an H grid, lines every H; BVH nearest distance. Lower bound per interval = sampled min - H*sqrt(2) - RMAX*dtheta/2.
# Usage: blender -b -P m2_scene_bl.py -- <MAIN701 src> <out json>
import sys, os, json, math
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = A[:2]; sys.dont_write_bytecode = True; sys.path.insert(0, SRC); import c0_common as C
from mathutils import Vector
from mathutils.bvhtree import BVHTree
K = C.K; ar = C.ar; Y = C.Yard()
doc = K.read(os.path.join(C.EV, 'Foreground660', 'SM_MineRock_Foreground.fbx')); g = C.geometry(doc); VR = np.asarray(ar(g.one('Vertices'))).reshape(-1, 3); P = np.asarray(ar(g.one('PolygonVertexIndex'))).copy(); P[2::3] = -P[2::3] - 1
ROCK = (VR[:, [1, 0, 2]] / 100.0)[P.reshape(-1, 3)]
S = np.load(os.path.join(C.EV, 'Mouth620', 'bench', 'site.npz')); YS = np.setdiff1d(np.arange(len(Y.P)), np.arange(444, 504))
names = ['yard:%d' % i for i in YS] + ['rock'] * len(ROCK); tris = [Y.P[YS], ROCK]
for k in S.keys():
    if k in ('reuse02', 'foundation574/rock00'): continue
    tris.append(S[k].astype(float)); names += ['row:' + k] * len(S[k])
SC = np.concatenate(tris); BS = BVHTree.FromPolygons([tuple(p) for p in SC.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(SC))], epsilon=0.0)
C0 = np.array([-32.0, -71.0]); TH0 = math.degrees(math.atan2(-40.0, 42.0)); H = 0.25; RMAX = 60.5
def surf(T, h):
    out = []
    for t in T:
        a, b, c = t; n = max(1, int(math.ceil(max(np.linalg.norm(b - a), np.linalg.norm(c - a)) / h)))
        for i in range(n + 1):
            for j in range(n + 1 - i): out.append(a + (b - a) * i / n + (c - a) * j / n)
    return np.array(out)
def box(lo, hi):
    lo, hi = np.array(lo, float), np.array(hi, float); V = [np.array([x, y, z]) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    F = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]; return np.array([[V[f[0]], V[f[1]], V[f[2]]] for f in F] + [[V[f[0]], V[f[2]], V[f[3]]] for f in F])
BOOM = surf(Y.P[468:480], H); BOOM = BOOM[np.hypot(BOOM[:, 0] - C0[0], BOOM[:, 1] - C0[1]) >= 3.0]
TIPZ = 47.32; HOOKTOP_MAX = 46.82; HOOKH = 1.8; SLING = 1.0; LD = 2.0
def parts(state):
    """crane parts at the installed azimuth: boom (r >= 3), rope, hook, and in the hoisted state the 2 m bin on a 1 m sling (site axes)"""
    rp = np.array([10.0, -111.0])
    if state == 'installed': htop, load = 37.95, None
    else: htop = HOOKTOP_MAX; load = HOOKTOP_MAX - HOOKH - SLING - LD
    rope = np.array([[rp[0], rp[1], z] for z in np.arange(htop, TIPZ + 1e-9, H)]); hook = surf(box([rp[0] - .7, rp[1] - .7, htop - HOOKH], [rp[0] + .7, rp[1] + .7, htop]), H)
    P_ = {'boom': BOOM, 'rope': rope, 'hook': hook}
    if load is not None: P_['bin'] = surf(box([rp[0] - 1, rp[1] - 1, load], [rp[0] + 1, rp[1] + 1, load + LD]), H); P_['sling'] = np.array([[rp[0], rp[1], z] for z in np.arange(load + LD, htop - HOOKH + 1e-9, H)])
    return P_
def rot(P, dth, rotate_bin=True):
    a = math.radians(dth); c, s_ = math.cos(a), math.sin(a); x = P[:, 0] - C0[0]; y = P[:, 1] - C0[1]; return np.stack([C0[0] + c * x - s_ * y, C0[1] + s_ * x + c * y, P[:, 2]], -1)
def rot_bin(P, dth):                                                                             # the bin keeps site axes: translate with the rope point only
    rp = np.array([10.0, -111.0]); a = math.radians(dth); c, s_ = math.cos(a), math.sin(a); x, y = rp - C0; q = C0 + np.array([c * x - s_ * y, s_ * x + c * y])
    Q = P.copy(); Q[:, 0] += q[0] - rp[0]; Q[:, 1] += q[1] - rp[1]; return Q
def scan(a, b, step, state, exclude_beam=False):
    best = {}
    for th in np.arange(a, b + 1e-9, step):
        d = th - TH0
        for k, Pk in parts(state).items():
            Q = rot_bin(Pk, d) if k in ('bin', 'sling') else rot(Pk, d)
            for p in Q[:: (1 if k != 'boom' else 1)]:
                h = BS.find_nearest(Vector(p), 80.0)
                if h[0] is None: continue
                nm = names[h[2]]
                if exclude_beam and k == 'boom' and nm in ['yard:%d' % i for i in range(72, 84)]: continue
                if k not in best or h[3] < best[k][0]: best[k] = (h[3], nm, p.round(3).tolist(), np.array(h[0]).round(3).tolist(), round(float(th), 3))
    bnd = H * math.sqrt(2) + RMAX * math.radians(step) / 2
    return {k: {'sampledMinM': round(v[0], 4), 'certainLowerM': round(v[0] - bnd, 4), 'nearestPart': v[1], 'cranePoint': v[2], 'scenePoint': v[3], 'atDeg': v[4]} for k, v in best.items()}, round(bnd, 4)
out = {'method': {'gridM': H, 'stepDeg': 0.1, 'note': 'boom vs the x -32 beam (faces 72-83) is excluded here and given exactly by m1_heel.py; all other pairs here'}}
r1, b1 = scan(-150.0, -115.7, 0.1, 'hoisted', exclude_beam=True); out['W1move_hoisted'] = {'parts': r1, 'boundM': b1}
r2, b2 = scan(-180.0, -150.0, 0.1, 'installed', exclude_beam=True); r3, _ = scan(TH0, 180.0, 0.1, 'installed', exclude_beam=True)
mrg = {}
for k in set(r2) | set(r3):
    c_ = [x for x in (r2.get(k), r3.get(k)) if x]; mrg[k] = min(c_, key=lambda z: z['sampledMinM'])
out['parkedToPick_ccw_installedHook'] = {'parts': mrg, 'boundM': b2, 'path': '-43.60 -> 180 -> -150 counter-clockwise, hook at the installed height (bottom 36.15), no load'}
json.dump(out, open(OUT, 'w'), indent=1); print('SCENE_OK', json.dumps(out)[:3000])
