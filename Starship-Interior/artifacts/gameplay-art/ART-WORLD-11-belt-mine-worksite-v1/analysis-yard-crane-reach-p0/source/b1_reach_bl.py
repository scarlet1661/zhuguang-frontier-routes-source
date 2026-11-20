# Yard crane reach (Claude): slew the INSTALLED boom of belt_mine/reuse02 about the turret's vertical axis (no luffing, no trolley), hoist the hook
# vertically only. Per 0.5 deg: what the boom / rope / hook (as installed, and hoisted with an assumed load) would hit, and what lies under the hook.
# Then the swept clearances of one pick / place move. Scene = installed rows (site.npz without reuse02 / rock00) + the installed yard (StorageYard LOD2)
# + the installed foreground mother rock (Foreground660). Usage: blender -b -P b1_reach_bl.py -- <MAIN701 src> <params.json> <out dir>
import sys, os, json, math
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; SRC, PJ, OUT = A[:3]; os.makedirs(OUT, exist_ok=True)
sys.dont_write_bytecode = True; sys.path.insert(0, SRC); import c0_common as C
from mathutils import Vector
from mathutils.bvhtree import BVHTree
PRM = json.load(open(PJ)); K = C.K; ar = C.ar
Y = C.Yard()
# installed foreground rock (raw (y, x, z) cm)
doc = K.read(os.path.join(C.EV, 'Foreground660', 'SM_MineRock_Foreground.fbx')); g = C.geometry(doc); VR = np.asarray(ar(g.one('Vertices'))).reshape(-1, 3); P = np.asarray(ar(g.one('PolygonVertexIndex'))).copy(); P[2::3] = -P[2::3] - 1
ROCK = (VR[:, [1, 0, 2]] / 100.0)[P.reshape(-1, 3)]
S = np.load(os.path.join(C.EV, 'Mouth620', 'bench', 'site.npz')); rows = {k: S[k].astype(float) for k in S.keys() if k not in ('reuse02', 'foundation574/rock00')}
MOV = np.arange(444, 504)                                                                                        # turret, boom, rope, hook rotate together
YS = np.setdiff1d(np.arange(len(Y.P)), MOV)
names = ['yard:%d' % i for i in YS] + ['rock'] * len(ROCK); tris = [Y.P[YS], ROCK]
for k, T in rows.items(): tris.append(T); names += ['row:' + k] * len(T)
SC = np.concatenate(tris); mk = lambda T: BVHTree.FromPolygons([tuple(p) for p in T.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T))], epsilon=0.0)
BS = mk(SC)
c0 = np.array([-32.0, -71.0]); th0 = math.degrees(math.atan2(-111.0 + 71.0, 10.0 + 32.0)); R0 = 58.0
def rot(P, dth):
    a = math.radians(dth); c, s = math.cos(a), math.sin(a); Q = np.array(P, float).copy(); x = Q[..., 0] - c0[0]; y = Q[..., 1] - c0[1]; Q[..., 0] = c0[0] + c * x - s * y; Q[..., 1] = c0[1] + s * x + c * y; return Q
def box(lo, hi):
    lo, hi = np.array(lo, float), np.array(hi, float); V = [np.array([x, y, z]) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
    F = [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]; return np.array([[V[f[0]], V[f[1]], V[f[2]]] for f in F] + [[V[f[0]], V[f[2]], V[f[3]]] for f in F])
# boom proxy beyond the heel joint (the installed heel already sits in the column / crossbeam joint): boom triangles clipped to r >= PRM heelSkipM by
# using the boom's own box from 3 m out (sample-based test below), rope / hook as installed
BOOM = Y.P[468:480]; ROPE = Y.P[480:492]; HOOK = Y.P[492:504]
ax_ = np.array([42.0, -40.0]) / np.hypot(42, -40)
def sample_tri(T, step):
    out = []
    for t in T:
        a, b, c = t; n = max(1, int(max(np.linalg.norm(b - a), np.linalg.norm(c - a)) / step))
        for i in range(n + 1):
            for j in range(n + 1 - i): out.append(a + (b - a) * i / n + (c - a) * j / n)
    return np.array(out)
BOOMS = sample_tri(BOOM, 0.5); BOOMS = BOOMS[np.hypot(BOOMS[:, 0] - c0[0], BOOMS[:, 1] - c0[1]) >= PRM['heelSkipM']]
def hit_points(Pts, eps):
    """first scene part within eps of any sample point (nearest distance)"""
    best = (1e9, None, None)
    for p in Pts:
        h = BS.find_nearest(Vector(p), eps)
        if h[0] is not None and h[3] < best[0]: best = (h[3], names[h[2]], np.array(h[0]).round(2).tolist())
    return best
hookTop = PRM['hookTopMaxZ']; hookH = 1.8; sling = PRM['slingM']; L = PRM['load']; tipZ = 47.32
def hoisted(dth):
    """rope from the boom underside to the hook top, hook raised to hookTop, assumed load box under the sling (all rotated)"""
    rp = rot(np.array([[10.0, -111.0, 0.0]]), dth)[0]; hb = hookTop - hookH; lb = hb - sling - L[2]
    rope = np.array([[rp[0], rp[1], z] for z in np.arange(hookTop, tipZ, 0.25)])
    hook = sample_tri(box([rp[0] - .7, rp[1] - .7, hb], [rp[0] + .7, rp[1] + .7, hookTop]), 0.35)
    load = sample_tri(box([rp[0] - L[0] / 2, rp[1] - L[1] / 2, lb], [rp[0] + L[0] / 2, rp[1] + L[1] / 2, lb + L[2]]), 0.4)
    slg = np.array([[rp[0], rp[1], z] for z in np.arange(lb + L[2], hb, 0.25)])
    return rp, np.concatenate([rope, hook, load, slg]), lb
res = []
for th in np.arange(-180, 180, PRM['stepDeg']):
    d = th - th0; rp = rot(np.array([[10.0, -111.0, 0.0]]), d)[0]
    b = hit_points(rot(BOOMS, d), PRM['contactEpsM'])
    ri = hit_points(np.concatenate([sample_tri(rot(ROPE, d), 0.3), sample_tri(rot(HOOK, d), 0.3)]), PRM['contactEpsM'])
    _, Hp, lb = hoisted(d); hz = hit_points(Hp, PRM['contactEpsM'])
    dn = BS.ray_cast(Vector((rp[0], rp[1], 36.0)), Vector((0, 0, -1)), 100.0)
    res.append({'az': round(float(th), 2), 'hookXY': [round(float(rp[0]), 3), round(float(rp[1]), 3)], 'boomHit': b[1], 'installedHookHit': ri[1], 'hoistedLoadHit': hz[1],
                'below': (names[dn[2]] if dn[0] is not None else None), 'belowZ': (round(float(dn[0][2]), 3) if dn[0] is not None else None)})
json.dump({'params': PRM, 'turretCentre': c0.tolist(), 'radiusM': R0, 'installedAzimuthDeg': round(th0, 2), 'rows': res}, open(os.path.join(OUT, 'sweep.json'), 'w'), indent=1)
# ---- chosen move: pick at the installed hook point (az th0) from the deck, hoist, slew to the place azimuth, lower onto the place surface
pa, qa = PRM['pickAz'], PRM['placeAz']; lo_ = min(pa, qa); hi_ = max(pa, qa); mv = {'pickAz': pa, 'placeAz': qa}
best = (1e9, None, None, None)
for th in np.arange(lo_, hi_ + 1e-9, 0.25):
    d = th - th0; _, Hp, lb = hoisted(d)
    for p in Hp[::2]:
        h = BS.find_nearest(Vector(p), 50.0)
        if h[0] is not None and h[3] < best[0]: best = (h[3], names[h[2]], p.round(2).tolist(), round(float(th), 2))
    bb = BS.find_nearest  # boom
    for p in rot(BOOMS, d)[::3]:
        h = BS.find_nearest(Vector(p), 50.0)
        if h[0] is not None and h[3] < best[0]: best = (h[3], names[h[2]] + ' (boom)', p.round(2).tolist(), round(float(th), 2))
mv['slewMinClearM'] = {'m': round(best[0], 3), 'part': best[1], 'atPoint': best[2], 'atAz': best[3]}
# vertical moves: load column between the surface and the hoisted height at pick and place; horizontal clearance from the load's sides
for tag, th in (('pick', pa), ('place', qa)):
    d = th - th0; rp = rot(np.array([[10.0, -111.0, 0.0]]), d)[0]; dn = BS.ray_cast(Vector((rp[0], rp[1], 36.0)), Vector((0, 0, -1)), 100.0); zs = dn[0][2]
    bestv = (1e9, None, None)
    for z0 in np.arange(zs + 0.3, hookTop - hookH - sling - L[2], 0.5):
        Pts = sample_tri(box([rp[0] - L[0] / 2, rp[1] - L[1] / 2, z0], [rp[0] + L[0] / 2, rp[1] + L[1] / 2, z0 + L[2]]), 0.4)
        for p in Pts[::2]:
            h = BS.find_nearest(Vector(p), 30.0)
            if h[0] is not None and h[3] < bestv[0]: bestv = (h[3], names[h[2]], p.round(2).tolist())
    mv[tag] = {'hookXY': [round(float(rp[0]), 3), round(float(rp[1]), 3)], 'surface': names[dn[2]], 'surfaceZ': round(float(zs), 3), 'verticalMinClearM': round(bestv[0], 3), 'nearestPart': bestv[1], 'atPoint': bestv[2]}
hb = hookTop - hookH; mv['hoisted'] = {'hookTopZ': hookTop, 'hookBottomZ': round(hb, 2), 'loadBottomZ': round(hb - sling - L[2], 2), 'load': L, 'slingM': sling}
json.dump(mv, open(os.path.join(OUT, 'move.json'), 'w'), indent=1); print('REACH_OK', json.dumps(mv))
