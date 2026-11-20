# MAIN701 (Claude): lower chord + a few large diagonals under the 砾环 yard crane boom (existing straight beam = top chord), one version.
# Lower chord springs from the mast corner below the slewing turret and converges into the top chord's underside near the jib head; four
# diagonals zig-zag between them. Members are closed boxes in the truss plane (vertical plane of the boom axis), slot HazardAmber like the boom.
# Checks clearances (rope, hook, turret, containers, crossbeams), renders the Beacon666 mouth 720p view by ray casting (4x4 in the boom window)
# and composites the new members onto the real frame with the boom's own per-position colour.  Usage: blender -b -P b1_truss_bl.py -- <work dir> <out>
import sys, os, json, math
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; WK, OUT = A[:2]; os.makedirs(OUT, exist_ok=True)
sys.dont_write_bytecode = True; sys.path.insert(0, WK); import c0_common as C
from mathutils import Vector
from mathutils.bvhtree import BVHTree
Y = C.Yard(); cam = C.mouth_camera(); BOOM = C.BOOM
H = np.array([-32.0, -71.0, 38.45]); T = np.array([10.0, -111.0, 48.85]); ax = (T - H) / np.linalg.norm(T - H); Lb = np.linalg.norm(T - H)
hz = np.array([ax[0], ax[1], 0.0]); hz /= np.linalg.norm(hz); side = np.cross(hz, [0, 0, 1.0]); side /= np.linalg.norm(side); nup = np.cross(side, ax); nup = nup if nup[2] > 0 else -nup   # truss plane = span(ax, nup)
BV = Y.P[BOOM].reshape(-1, 3); halfdepth = float(np.max(np.abs((BV - H) @ nup))); halfwidth = float(np.max(np.abs((BV - H) @ side)))
U = lambda s, off=0.0: H + ax * (s * Lb) - nup * (halfdepth + off)                                              # point on the top chord underside
PRM = json.load(open(os.path.join(WK, 'params.json')))
L0 = np.array(PRM['lowerHeel']); L1 = U(PRM['lowerEndS'], PRM['lowerEndDepthM'])                                 # lower chord heel at the mast corner, end node below the top chord
LC = U(PRM['closeS'], -0.05)                                                                                       # closing member from the end node up into the top chord underside
lower = lambda s: L0 + (L1 - L0) * (s / PRM['lowerEndS'])
TRI = []; GRP = []
def box(p0, p1, w, d, g, e0=0.0, e1=0.0):                                                                       # box beam p0->p1, width w across 'side', depth d in the truss plane
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float); a = p1 - p0; L = np.linalg.norm(a); a /= L; p0 = p0 - a * e0; p1 = p1 + a * e1
    s_ = side - a * (side @ a); s_ /= np.linalg.norm(s_); u = np.cross(a, s_); c = (p0 + p1) / 2; ha = np.linalg.norm(p1 - p0) / 2
    V = [c + sx * a * ha + sy * s_ * w / 2 + sz * u * d / 2 for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    for f in [[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]]:
        q = [V[i] for i in f]
        if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), sum(q) / 4 - c) < 0: q = q[::-1]
        TRI.extend([[q[0], q[1], q[2]], [q[0], q[2], q[3]]]); GRP.extend([g, g])
box(L0, L1, PRM['lowerWidthM'], PRM['lowerDepthM'], 'lower', PRM['lowerHeelEmbedM'], PRM['lowerDepthM'] / 2)  # heel end runs back into the mast corner
box(L1, LC, PRM['lowerWidthM'], PRM['lowerDepthM'], 'lower', PRM['lowerDepthM'] / 2, 0.0)                      # closing member to the jib head
nodes = PRM['diagNodes']                                                                                          # alternating [top s, lower s, top s, ...]
pts = []
for k, (kind, s) in enumerate(nodes): pts.append(U(s, 0.05) if kind == 'U' else lower(s))
for a_, b_ in zip(pts[:-1], pts[1:]): box(a_, b_, PRM['diagWidthM'], PRM['diagDepthM'], 'diag', 0.3, 0.3)
TRI = np.array(TRI); GRP = np.array(GRP)
# ---- checks against the yard parts (rope 480-491, hook 492-503, turret 444-467, mast 48-59) and everything else
mk = lambda T_: BVHTree.FromPolygons([tuple(p) for p in T_.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T_))], epsilon=0.0)
bn = mk(TRI); groups = {'rope': range(480, 492), 'hook': range(492, 504), 'turret': range(444, 468), 'mast': range(48, 60), 'boom': BOOM}
over = {}
for k, ids in groups.items():
    hit = bn.overlap(mk(Y.P[np.array(list(ids))])); over[k] = len(hit)
others = np.setdiff1d(np.arange(len(Y.P)), np.concatenate([np.array(list(v)) for v in groups.values()])); over['otherYard'] = len(bn.overlap(mk(Y.P[others])))
def mind(A_, B_):                                                                                                 # min vertex-to-triangle-vertex distance (coarse) and closest pair
    a = A_.reshape(-1, 3); b = B_.reshape(-1, 3); d = np.linalg.norm(a[:, None] - b[None], axis=-1); i = np.unravel_index(np.argmin(d), d.shape); return float(d[i]), a[i[0]].round(2).tolist(), b[i[1]].round(2).tolist()
rope = Y.P[480:492]; hook = Y.P[492:504]
lowerT = TRI[GRP == 'lower']
# containers / crossbeams: yard parts whose top is below the lower chord and within 8 m in plan of the truss
c = Y.P.mean(1); ab = (T - H)[:2]; s = np.clip(((c[:, :2] - H[:2]) @ ab) / (ab @ ab), 0, 1); dpl = np.linalg.norm(H[:2] + s[:, None] * ab - c[:, :2], axis=1)
cand = [i for i in others if dpl[i] < 8.0]
clr = {'ropeMinM': mind(lowerT, rope)[0], 'hookMinM': mind(TRI, hook)[0], 'yardWithin8mPlan': len(cand)}
if cand: dmin = mind(TRI, Y.P[np.array(cand)]); clr['nearestYardPartM'] = dmin
# ---- render: rays in the boom window, 4x4; scene = site.npz (reuse02 replaced by the FBX geometry) + truss
S = np.load(os.path.join(C.EV, 'Mouth620', 'bench', 'site.npz')); scene = [S[k].astype(float) for k in S.keys() if k != 'reuse02'] + [Y.P]
base = np.concatenate(scene); nb = len(base); B0 = mk(base); B1 = mk(np.concatenate([base, TRI]))
q, _ = C.project(cam, TRI.reshape(-1, 3)); qb, _ = C.project(cam, Y.P[BOOM].reshape(-1, 3)); allq = np.concatenate([q, qb])
x0, y0 = np.floor(allq.min(0)).astype(int) - 3; x1, y1 = np.ceil(allq.max(0)).astype(int) + 3; x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, 1280), min(y1, 720)
f = 640 / math.tan(math.radians(cam['fov'] / 2)); ev = Vector(cam['eye']); SS = 4
COV = np.zeros((720, 1280)); SPAR = np.full((720, 1280), np.nan); BOOMM = np.zeros((720, 1280)); BOOMS = np.full((720, 1280), np.nan)
boomset = set(int(i) for i in (len(base) - len(Y.P) + BOOM))
for y in range(y0, y1):
    for x in range(x0, x1):
        cn = 0; sv = []; bm = 0; bs = []
        for sy in range(SS):
            for sx in range(SS):
                d = cam['fw'] + cam['rt'] * ((x + (sx + .5) / SS - 640) / f) - cam['up'] * ((y + (sy + .5) / SS - 360) / f); d /= np.linalg.norm(d)
                h1 = B1.ray_cast(ev, Vector(d), 3000.0)
                if h1[0] is not None and h1[2] >= nb:
                    cn += 1; p = np.array(h1[0]); sv.append(float((p - H) @ ax / Lb))
                h0 = B0.ray_cast(ev, Vector(d), 3000.0)
                if h0[0] is not None and h0[2] in boomset: bm += 1; bs.append(float((np.array(h0[0]) - H) @ ax / Lb))
        COV[y, x] = cn / SS ** 2; BOOMM[y, x] = bm / SS ** 2
        if sv: SPAR[y, x] = float(np.mean(sv))
        if bs: BOOMS[y, x] = float(np.mean(bs))
np.savez_compressed(os.path.join(OUT, 'cover.npz'), COV=COV.astype(np.float32), SPAR=SPAR.astype(np.float32), BOOMM=BOOMM.astype(np.float32), BOOMS=BOOMS.astype(np.float32), win=np.array([x0, y0, x1, y1]))
np.savez_compressed(os.path.join(OUT, 'truss.npz'), TRI=TRI, GRP=GRP)
rep = {'params': PRM, 'boomAxis': ax.round(5).tolist(), 'boomLengthM': round(float(Lb), 2), 'boomHalfDepthM': round(halfdepth, 3), 'boomHalfWidthM': round(halfwidth, 3), 'trussPlaneUp': nup.round(5).tolist(),
       'lowerHeelSiteM': L0.round(3).tolist(), 'lowerEndSiteM': L1.round(3).tolist(), 'depthAtHeelM': round(float((U(0.0) - L0) @ nup + 0.0), 2), 'triangles': int(len(TRI)), 'byGroup': {g: int((GRP == g).sum()) for g in ('lower', 'diag')},
       'overlaps': over, 'clearance': clr, 'window720': [int(x0), int(y0), int(x1), int(y1)], 'trussCoveredPx': round(float(COV.sum()), 1), 'boomCoveredPx': round(float(BOOMM.sum()), 1),
       'pxPerMetre': {'heel': round(f / float((L0 - cam['eye']) @ cam['fw']), 2), 'end': round(f / float((L1 - cam['eye']) @ cam['fw']), 2)}}
json.dump(rep, open(os.path.join(OUT, 'truss.json'), 'w'), indent=1); print('TRUSS_OK', json.dumps(rep))
