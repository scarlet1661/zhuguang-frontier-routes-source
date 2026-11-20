# MAIN700 (Claude): one oblique, terminating bed fault inside the 107 scoped faces of the installed foreground mother rock (Foreground660).
# The scoped faces are subdivided (perimeter edges stay on their lines, perimeter vertices fixed); points below an oblique fault line move into the
# rock along D = the view ray at the patch tilted UP by ALPHA, so the step face leans away from the camera and the upper layer's lip covers part of
# the lower layer. Retreat tapers to 0 along the fault (terminating end), away from the fault and at the patch perimeter.
# Renders single-grey full frames (flat normals, star shadow by ray cast) before / after at the MAIN698 approach-near pose, a 4x4 same-exposure
# ratio composite on the real frame for the patch window, the approach-far (2.04 km) silhouette masks, and section data.
# Usage: blender -b -P b1_fault_bl.py -- <work dir> <out dir>
import sys, os, json, math
import numpy as np
A = sys.argv[sys.argv.index('--') + 1:]; WK, OUT = A[:2]; os.makedirs(OUT, exist_ok=True)
sys.dont_write_bytecode = True; sys.path.insert(0, WK); import c0_common as C
from mathutils import Vector
from mathutils.bvhtree import BVHTree
R = C.Rock(); cam = C.near_camera(); E = np.array(C.SCOPE['editableFaces']); keep = np.setdiff1d(np.arange(len(R.TRI)), E)
PRM = json.load(open(os.path.join(WK, 'params.json')))
RMAX, ALPHA, SLANT, BAND, EDGE, SUB = PRM['retreatMaxM'], math.radians(PRM['tiltUpDeg']), math.radians(PRM['faultSlantDeg']), PRM['bandM'], PRM['perimeterBlendM'], PRM['subdivEdgeM']
# ---- patch frame
cen = (R.P[E].mean(1) * R.area[E][:, None]).sum(0) / R.area[E].sum(); v = cen - cam['eye']; v /= np.linalg.norm(v)
upv = np.array([0, 0, 1.0]) - v * v[2]; upv /= np.linalg.norm(upv); D = math.cos(ALPHA) * v + math.sin(ALPHA) * upv; D /= np.linalg.norm(D)
eu = np.array([0, 0, 1.0]) - D * D[2]; eu /= np.linalg.norm(eu); eh = np.cross(D, eu)                           # chart axes on the plane square to D
ch = lambda P: np.stack([(P - cen) @ eh, (P - cen) @ eu], -1)
fdir = np.array([math.cos(SLANT), -math.sin(SLANT)]) * PRM['faultSide']; fnorm = np.array([-fdir[1], fdir[0]]); fnorm = fnorm if fnorm[1] > 0 else -fnorm   # fnorm points to the upper layer
# perimeter = edges used once among the scoped faces
from collections import Counter
ed = Counter(tuple(sorted((int(a), int(b)))) for t in R.TRI[E] for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])))
per = [e for e, c in ed.items() if c == 1]; PV = R.V[np.array(per)]                                                 # (n, 2, 3)
PC = ch(PV.reshape(-1, 3)).reshape(-1, 2, 2)
def dperim(q):
    a, b = PC[:, 0], PC[:, 1]; ab = b - a; t = np.clip(((q[:, None, :] - a) * ab).sum(-1) / (ab * ab).sum(-1), 0, 1); return np.min(np.linalg.norm(a + t[..., None] * ab - q[:, None, :], axis=-1), axis=1)
pc = ch(R.P[E].reshape(-1, 3)); s_along = pc @ fdir; s0, s1 = s_along.min() + PRM['faultStartFrac'] * np.ptp(s_along), s_along.min() + PRM['faultEndFrac'] * np.ptp(s_along)
sm = lambda x: np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))
def retreat(P):
    q = ch(P); below = -(q @ fnorm) + PRM['faultOffsetM']                                                          # > 0 below the fault line
    t = (q @ fdir - s0) / (s1 - s0)                                                                                  # 0 at the full end, 1 at the terminating end
    w = (1 - sm(t)) * (t > -0.25) * sm((t + 0.25) / 0.25)
    dp = dperim(q); r = RMAX * w * (below > 0) * (1 - sm(below / BAND)) * sm(dp / EDGE)
    return np.where(dp < 1e-3, 0.0, r)
# ---- subdivide the scoped faces (n per edge from the longest edge), shared vertices by key
pts = {}; NV = []; NT = []
def vid(p):
    k = tuple(np.round(p, 4))
    if k not in pts: pts[k] = len(NV); NV.append(p)
    return pts[k]
for f in E:
    a, b, c = R.P[f]; n = max(1, int(math.ceil(max(np.linalg.norm(b - a), np.linalg.norm(c - b), np.linalg.norm(a - c)) / SUB)))
    grid = {}
    for i in range(n + 1):
        for j in range(n + 1 - i): grid[(i, j)] = vid(a + (b - a) * i / n + (c - a) * j / n)
    for i in range(n):
        for j in range(n - i):
            NT.append((grid[(i, j)], grid[(i + 1, j)], grid[(i, j + 1)]))
            if i + j < n - 1: NT.append((grid[(i + 1, j)], grid[(i + 1, j + 1)], grid[(i, j + 1)]))
NV = np.array(NV); NT = np.array(NT); r = retreat(NV); NV2 = NV + r[:, None] * D[None, :]
onper = dperim(ch(NV)) < 1e-3; assert float(np.abs(r[onper]).max(initial=0)) == 0.0
print('patch subdiv', len(NV), 'verts', len(NT), 'tris; retreat max', r.max().round(3))
# ---- scene BVHs (rock only; other rows do not reach the patch window)
TK = R.P[keep]; Tb = np.concatenate([TK, NV[NT]]); Ta = np.concatenate([TK, NV2[NT]])
mk = lambda T: BVHTree.FromPolygons([tuple(p) for p in T.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(T))], epsilon=0.0)
Bb, Ba = mk(Tb), mk(Ta); npatch0 = len(TK)
def fnorm_(T):
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12; return n
Nb, Na = fnorm_(Tb), fnorm_(Ta); f = 640 / math.tan(math.radians(26)); SUN = C.SUN; ev = Vector(cam['eye'])
def shade(B, N, d):
    h = B.ray_cast(ev, Vector(d), 5000.0)
    if h[0] is None: return None, -1
    n = N[h[2]]; n = n if n @ d < 0 else -n; lit = max(0.0, float(n @ SUN))
    if lit > 0:
        o = np.array(h[0]) + n * 0.05; s = B.ray_cast(Vector(o), Vector(SUN), 5000.0)
        if s[0] is not None: lit = 0.0
    return 0.18 + 0.82 * lit, h[2]
def ray(x, y): d = cam['fw'] + cam['rt'] * ((x - 640) / f) - cam['up'] * ((y - 360) / f); return d / np.linalg.norm(d)
GB = np.zeros((720, 1280)); GA = np.zeros((720, 1280)); HIT = np.zeros((720, 1280), bool)
for y in range(720):
    for x in range(1280):
        d = ray(x + .5, y + .5); sb, ib = shade(Bb, Nb, d)
        if sb is None: continue
        sa, ia = shade(Ba, Na, d); GB[y, x] = sb; GA[y, x] = sa; HIT[y, x] = True
# 4x4 ratio in the patch window
q, _ = C.project(cam, NV); x0, y0 = np.floor(q.min(0)).astype(int) - 3; x1, y1 = np.ceil(q.max(0)).astype(int) + 3
x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, 1280), min(y1, 720); SS = 4; RB = np.ones((720, 1280)); RA = np.ones((720, 1280)); OCC = np.zeros((720, 1280))
for y in range(y0, y1):
    for x in range(x0, x1):
        sb_ = sa_ = 0.0; oc = 0
        for sy in range(SS):
            for sx in range(SS):
                d = ray(x + (sx + .5) / SS, y + (sy + .5) / SS); b_, ib = shade(Bb, Nb, d); a_, ia = shade(Ba, Na, d)
                sb_ += b_ or 0.0; sa_ += a_ or 0.0
        RB[y, x], RA[y, x] = sb_ / SS ** 2, sa_ / SS ** 2
np.savez_compressed(os.path.join(OUT, 'frames.npz'), GB=GB.astype(np.float32), GA=GA.astype(np.float32), HIT=HIT, RB=RB.astype(np.float32), RA=RA.astype(np.float32), win=np.array([x0, y0, x1, y1]))
# occlusion check: lower-layer points hidden by the patch itself after the change (visible before)
lowmask = r > 0.5; hid = 0; vis_b = 0
for p, p2 in zip(NV[lowmask][::7], NV2[lowmask][::7]):
    d = p2 - cam['eye']; L = np.linalg.norm(d); h = Ba.ray_cast(ev, Vector(d / L), L - 0.05); vis_b += 1
    if h[0] is not None: hid += 1
# far (2.04 km) silhouette masks around the patch
P3 = lambda s: np.array([float(z.split('=')[1]) for z in s.split()]); rot = [-198169.953995, -17010.555111, -12802.674386]
A_ = C.axes(3.682923, 4.906141, 0.157832); Rf = C.axes(-9.106030, -177.971963, 0.0); far = {'eye': P3('X=203592.138 Y=-214.581 Z=505.941') / 100, 'fw': A_ @ Rf[0], 'rt': A_ @ Rf[1], 'up': A_ @ Rf[2], 'fov': 52.0}
qf, _ = C.project(far, NV); fx0, fy0 = np.floor(qf.min(0)).astype(int) - 4; fx1, fy1 = np.ceil(qf.max(0)).astype(int) + 4; ff = 640 / math.tan(math.radians(26)); evf = Vector(far['eye'])
mb = ma = 0; diff = 0
for y in range(fy0, fy1):
    for x in range(fx0, fx1):
        for sy in range(4):
            for sx in range(4):
                d = far['fw'] + far['rt'] * ((x + (sx + .5) / 4 - 640) / ff) - far['up'] * ((y + (sy + .5) / 4 - 360) / ff); d /= np.linalg.norm(d)
                hb = Bb.ray_cast(evf, Vector(d), 1e5)[0] is not None; ha = Ba.ray_cast(evf, Vector(d), 1e5)[0] is not None; mb += hb; ma += ha; diff += hb != ha
# section through the lip at the full-retreat end: chart line square to the fault through the point of max retreat
kmax = int(np.argmax(r)); pmax = NV[kmax]; qm = ch(pmax[None])[0]
sec = []
for tt in np.linspace(-14, 14, 281):
    qq = qm + fnorm * tt; p0 = cen + eh * qq[0] + eu * qq[1]
    hb = Bb.ray_cast(Vector(p0 - D * 200), Vector(D), 400.0); ha = Ba.ray_cast(Vector(p0 - D * 200), Vector(D), 400.0)
    sec.append([round(float(tt), 3), (round(float(np.dot(np.array(hb[0]) - p0, D)), 3) if hb[0] is not None else None), (round(float(np.dot(np.array(ha[0]) - p0, D)), 3) if ha[0] is not None else None)])
rep = {'params': PRM, 'D': D.round(5).tolist(), 'viewRay': v.round(5).tolist(), 'patchCentroid': cen.round(3).tolist(), 'subdivVerts': int(len(NV)), 'subdivTris': int(len(NT)),
       'retreatMaxM': round(float(r.max()), 3), 'retreatMaxAtSiteM': pmax.round(3).tolist(), 'perimeterVertsMoved': 0, 'lowerLayerSamples': int(vis_b), 'lowerLayerSamplesHiddenByLip': int(hid),
       'window720': [int(x0), int(y0), int(x1), int(y1)], 'farSilhouette': {'window': [int(fx0), int(fy0), int(fx1), int(fy1)], 'subSamplesBefore': int(mb), 'subSamplesAfter': int(ma), 'changed': int(diff)},
       'section': {'throughSiteM': pmax.round(3).tolist(), 'chartDir': fnorm.round(4).tolist(), 'depthAlongD': sec}, 'sunViewDeg': round(math.degrees(math.acos(float(SUN @ (-cam['fw'])))), 1),
       'sunDvsDeg': round(math.degrees(math.acos(float(-SUN @ D))), 1)}
json.dump(rep, open(os.path.join(OUT, 'fault.json'), 'w'), indent=1)
np.savez_compressed(os.path.join(OUT, 'patch.npz'), V=NV, V2=NV2, T=NT, r=r)
print('FAULT_OK', json.dumps({k: v_ for k, v_ in rep.items() if k not in ('section',)}))
