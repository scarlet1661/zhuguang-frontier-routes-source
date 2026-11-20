# MAIN710 (Claude): place the cutting end of the composition (构图-01) on the real north-wall front bench (rock00 floor in front of the wall
# face at screen x ~740) in the A-A orientation (perpendicular to the wall face, as 采料端-纵剖), for two size sets: the section's provisional
# set (Ø 3.2 m, A-frame 11.5 m) and a recommended set. Proxy boxes / drum in the local frame (a = out from the face along its horizontal
# normal, b = along the wall, h = up from EL 0 = floor at the station). Reports: site XYZ of bite point, low-end receiving point, main frame
# feet, mid A-frame feet; floor height under every foot (downward ray); projected sizes at the berth-wide camera; per-pixel ID buffer with
# installed-scene occlusion for the overlay. Usage: blender -b -P b1_plan_bl.py -- <site.npz> <params.json> <out dir>
import sys, os, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index('--') + 1:]; NPZ, PJ, OUT = A[:3]; os.makedirs(OUT, exist_ok=True); PRM = json.load(open(PJ))
S = np.load(NPZ); names = list(S.keys()); T = np.concatenate([S[k].astype(float) for k in names]); pid = np.concatenate([[k] * len(S[k]) for k in names])
mk = lambda TT: BVHTree.FromPolygons([tuple(p) for p in TT.reshape(-1, 3)], [(3 * i, 3 * i + 1, 3 * i + 2) for i in range(len(TT))], epsilon=0.0)
BS = mk(T)
E = np.array([109.82372, -109.82372, 39.4383]); P_, Y_ = math.radians(-13.900670), math.radians(135.0)
F_ = np.array([math.cos(P_) * math.cos(Y_), math.cos(P_) * math.sin(Y_), math.sin(P_)]); R_ = np.array([-math.sin(Y_), math.cos(Y_), 0.0]); U_ = np.cross(R_, F_); U_ = -U_ if U_[2] < 0 else U_
f = 640 / math.tan(math.radians(26.0)); ev = Vector(E)
def proj(p): d = np.asarray(p, float) - E; z = d @ F_; return np.array([640 + f * (d @ R_) / z, 360 - f * (d @ U_) / z]), float(z)
def floor_z(x, y, z0=3.0):
    h = BS.ray_cast(Vector((x, y, z0)), Vector((0, 0, -1)), 30.0); return (float(h[0][2]), str(pid[h[2]])) if h[0] is not None else (None, None)
# wall face at the station: fit the plane from rays along screen rows 120..175 at the station column
st = PRM['stationScreenX']; pts = []
for xx in range(st - 15, st + 16, 5):
    for yy in range(110, 176, 5):
        d = F_ + R_ * ((xx + .5 - 640) / f) - U_ * ((yy + .5 - 360) / f); d /= np.linalg.norm(d); h = BS.ray_cast(ev, Vector(d), 3000.0)
        if h[0] is not None: pts.append(np.array(h[0]))
pts = np.array(pts); cc0 = pts.mean(0); _, _, vt0 = np.linalg.svd(pts - cc0); n0 = vt0[2]
pts = pts[np.abs((pts - cc0) @ n0) < 0.3]                                                          # one facet only
c_st = None
d = F_ + R_ * ((st + .5 - 640) / f) - U_ * ((150 + .5 - 360) / f); d /= np.linalg.norm(d); h = BS.ray_cast(ev, Vector(d), 3000.0); c_st = np.array(h[0])
c = pts.mean(0); _, _, vt = np.linalg.svd(pts - c); nrm = vt[2]; nrm = nrm if nrm @ (E - c) > 0 else -nrm; c = c_st
n_h = np.array([nrm[0], nrm[1], 0.0]); n_h /= np.linalg.norm(n_h); t_h = np.cross([0, 0, 1.0], n_h)          # t = along the wall, to screen right?
if proj(c + t_h * 5)[0][0] < proj(c)[0][0]: t_h = -t_h
# station: the wall-foot point on the face plane at the station column, EL 0 = floor just in front of the toe
fz, fpart = floor_z(*(c + n_h * PRM['toeClearM'])[:2]); O = c - n_h * ((c - c) @ n_h); O = np.array([c[0], c[1], fz])
O = O - n_h * ((O - c) @ nrm) / (n_h @ nrm)                                                       # on the face plane at floor height
L = lambda a, b, h: O + n_h * a + t_h * b + np.array([0, 0, h])
def build(cfg):
    TR, G = [], []
    def hexa(V, g):
        V = [np.array(v, float) for v in V]; cc = sum(V) / 8
        for fc in [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [2, 3, 7, 6], [3, 0, 4, 7], [1, 2, 6, 5]]:
            q = [V[i] for i in fc]
            if np.dot(np.cross(q[1] - q[0], q[2] - q[0]), sum(q) / 4 - cc) < 0: q = q[::-1]
            TR.extend([[q[0], q[1], q[2]], [q[0], q[2], q[3]]]); G.extend([g, g])
    def box(a0, a1, b0, b1, h0, h1, g): hexa([L(a0, b0, h0), L(a1, b0, h0), L(a1, b1, h0), L(a0, b1, h0), L(a0, b0, h1), L(a1, b0, h1), L(a1, b1, h1), L(a0, b1, h1)], g)
    def beam(p, q, w, g):                                                                          # square beam between local points p, q (a, b, h)
        P0, P1 = L(*p), L(*q); ax = P1 - P0; ax /= np.linalg.norm(ax); s = np.cross(ax, [0, 0, 1.0]); s = s / np.linalg.norm(s) if np.linalg.norm(s) > 1e-6 else t_h; u = np.cross(s, ax)
        V = [P0 + s * sx * w / 2 + u * sz * w / 2 for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [P1 + s * sx * w / 2 + u * sz * w / 2 for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        hexa([V[0], V[1], V[5], V[4], V[3], V[2], V[6], V[7]], g)
    D = cfg['drum']; ac, hc, R, W = D['centreA'], D['centreH'], D['tipDia'] / 2, D['width']
    n = 24                                                                                         # drum: 24-gon cylinder, axle along b
    for k in range(n):
        a1, a2 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n; rr = R - (0 if k % 2 == 0 else D['toothM'])
        p = [(ac + rr * math.cos(a1), hc + rr * math.sin(a1)), (ac + rr * math.cos(a2), hc + rr * math.sin(a2))]
        for (pa, ph) in p: pass
        q00, q01 = L(p[0][0], -W / 2, p[0][1]), L(p[1][0], -W / 2, p[1][1]); q10, q11 = L(p[0][0], W / 2, p[0][1]), L(p[1][0], W / 2, p[1][1]); cL, cR = L(ac, -W / 2, hc), L(ac, W / 2, hc)
        TR.extend([[q00, q01, q11], [q00, q11, q10], [cL, q01, q00], [cR, q10, q11]]); G.extend(['drum'] * 4)
    beam((ac, 0, hc), tuple(cfg['boomTop']), cfg['boomW'], 'boom')
    MF = cfg['mainFrame']
    for b in (-MF['halfSpan'], MF['halfSpan']): beam((MF['a'], b, 0.0), (MF['a'], b, MF['h']), MF['legW'], 'mainFrame')
    beam((MF['a'], -MF['halfSpan'], MF['h']), (MF['a'], MF['halfSpan'], MF['h']), MF['legW'], 'mainFrame')
    HP = cfg['hopper']; box(HP['a'][0], HP['a'][1], -HP['halfW'], HP['halfW'], HP['h'][0], HP['h'][1], 'hopper')
    CV = cfg['conveyor']; s = math.radians(CV['slopeDeg'])
    ec = n_h if CV['dir'] == 'a' else t_h; pc = np.cross([0, 0, 1.0], ec); base = O + n_h * CV['tailA']
    Lc = lambda u, w, h: base + ec * u + pc * w + np.array([0, 0, h])                               # conveyor frame: u along the belt, w across
    hb = lambda u: CV['tailH'] + u * math.tan(s)
    def cbeam(P0, P1, w, g):
        ax = P1 - P0; ax /= np.linalg.norm(ax); sv = np.cross(ax, [0, 0, 1.0]); sv = sv / np.linalg.norm(sv) if np.linalg.norm(sv) > 1e-6 else pc; uv = np.cross(sv, ax)
        V = [P0 + sv * sx * w / 2 + uv * sz * w / 2 for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))] + [P1 + sv * sx * w / 2 + uv * sz * w / 2 for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        hexa([V[0], V[1], V[5], V[4], V[3], V[2], V[6], V[7]], g)
    Lu = CV['length']; U0 = CV.get('startU', 0.0)
    for w in (-CV['halfW'], CV['halfW']): cbeam(Lc(U0, w, hb(U0)), Lc(Lu, w, hb(Lu)), CV['chordW'], 'conveyor')
    for k in range(int((Lu - U0) // 1.5) + 1):
        u0 = U0 + k * 1.5; u1 = min(u0 + 1.5, Lu)
        if u1 <= u0: break
        hexa([Lc(u0, -CV['halfW'], hb(u0) + CV['chordW'] / 2), Lc(u1, -CV['halfW'], hb(u1) + CV['chordW'] / 2), Lc(u1, CV['halfW'], hb(u1) + CV['chordW'] / 2), Lc(u0, CV['halfW'], hb(u0) + CV['chordW'] / 2),
              Lc(u0, -CV['halfW'], hb(u0) + CV['chordW'] / 2 + 0.15), Lc(u1, -CV['halfW'], hb(u1) + CV['chordW'] / 2 + 0.15), Lc(u1, CV['halfW'], hb(u1) + CV['chordW'] / 2 + 0.15), Lc(u0, CV['halfW'], hb(u0) + CV['chordW'] / 2 + 0.15)], 'belt')
    AF = cfg['aFrame']; hA = hb(AF['u'])
    for w in (-AF['footHalf'], AF['footHalf']): cbeam(Lc(AF['u'], w, 0.0), Lc(AF['u'], 0.0, hA), AF['legW'], 'aFrame')
    for w in (-CV['halfW'], CV['halfW']): cbeam(Lc(U0 + 0.3, w, 0.0), Lc(U0 + 0.3, w, hb(U0 + 0.3)), 0.3, 'hopperLeg')     # tail stand
    for (fa, fb) in [(HP['legA'], -HP['halfW']), (HP['legA'], HP['halfW'])]: beam((fa, fb, 0.0), (fa, fb, HP['h'][0]), 0.3, 'hopperLeg')
    fl = lambda P: (float((P - O) @ n_h), float((P - O) @ t_h))
    feet = {'hopperLegs': [(HP['legA'], -HP['halfW']), (HP['legA'], HP['halfW'])], 'conveyorTail': [fl(Lc(U0 + 0.3, -CV['halfW'], 0)), fl(Lc(U0 + 0.3, CV['halfW'], 0))],
            'mainFrame': [(MF['a'], -MF['halfSpan']), (MF['a'], MF['halfSpan'])], 'midAFrame': [fl(Lc(AF['u'], -AF['footHalf'], 0)), fl(Lc(AF['u'], AF['footHalf'], 0))]}
    keyp = {'bitePoint': L(D['biteA'], 0, hc), 'drumCentre': L(ac, 0, hc), 'lowEndReceiving': Lc(CV['loadOffset'], 0, hb(CV['loadOffset']) + CV['chordW'] / 2 + 0.15),
            'hopperMouthCentre': L((HP['a'][0] + HP['a'][1]) / 2, 0, HP['h'][1]), 'mainFrameTop': L(MF['a'], 0, MF['h']), 'aFrameApex': Lc(AF['u'], 0, hA), 'beltEnd': Lc(Lu, 0, hb(Lu))}
    return np.array(TR), np.array(G), feet, keyp, hA
res = {'station': {'O_siteM': O.round(3).tolist(), 'floorPart': fpart, 'wallNormal': nrm.round(4).tolist(), 'n_h': n_h.round(4).tolist(), 't_h': t_h.round(4).tolist(),
                   'faceFitRmsM': round(float(np.sqrt(np.mean(((pts - pts.mean(0)) @ nrm) ** 2))), 3), 'faceSamples': len(pts)}, 'configs': {}}
for name, cfg in PRM['configs'].items():
    TR, G, feet, keyp, hA = build(cfg)
    fz = {}
    for k, lst in feet.items():
        fz[k] = []
        for (a, b) in lst:
            p = L(a, b, 0.0); z, part = floor_z(p[0], p[1]); fz[k].append({'siteM': [round(float(p[0]), 3), round(float(p[1]), 3), round(float(O[2]), 3)], 'floorZ': round(z, 3) if z is not None else None, 'floorPart': part,
                                                                            'deltaM': round(float(z - O[2]), 3) if z is not None else None})
    pk = {k: {'siteM': v.round(3).tolist(), 'px': proj(v)[0].round(1).tolist(), 'depthM': round(proj(v)[1], 1)} for k, v in keyp.items()}
    D = cfg['drum']; dc = keyp['drumCentre']; ppm = f / proj(dc)[1]
    # drum tooth-tip outline on screen: project the 24 rim points of both faces
    rim = np.array([L(D['centreA'] + D['tipDia'] / 2 * math.cos(2 * math.pi * k / 72), s_ * D['width'] / 2, D['centreH'] + D['tipDia'] / 2 * math.sin(2 * math.pi * k / 72)) for k in range(72) for s_ in (-1, 1)])
    rq = np.array([proj(p)[0] for p in rim]); drum_px = {'height': round(float(np.ptp(rq[:, 1])), 1), 'width': round(float(np.ptp(rq[:, 0])), 1)}
    span = np.linalg.norm(proj(keyp['aFrameApex'])[0] - proj(L(D['biteA'], 0, D['centreH']))[0])
    # occlusion: ID buffer for this config
    TA = np.concatenate([T, TR]); BA = mk(TA); nT = len(T); allq = np.array([proj(p)[0] for p in TR.reshape(-1, 3)]); x0, y0 = np.floor(allq.min(0)).astype(int) - 2; x1, y1 = np.ceil(allq.max(0)).astype(int) + 2
    IDB = -np.ones((720, 1280), int); vis = {}
    for yy in range(max(0, y0), min(720, y1)):
        for xx in range(max(0, x0), min(1280, x1)):
            d = F_ + R_ * ((xx + .5 - 640) / f) - U_ * ((yy + .5 - 360) / f); d /= np.linalg.norm(d); h = BA.ray_cast(ev, Vector(d), 3000.0)
            if h[0] is not None and h[2] >= nT: g = str(G[h[2] - nT]); IDB[yy, xx] = ['drum', 'boom', 'mainFrame', 'hopper', 'hopperLeg', 'conveyor', 'belt', 'aFrame'].index(g); vis[g] = vis.get(g, 0) + 1
    occl = {}
    for yy in range(max(0, y0), min(720, y1)):
        for xx in range(max(0, x0), min(1280, x1)):
            pass
    ovl = {}
    for i, j in mk(TR).overlap(BS):
        k = '%s x %s' % (G[i], pid[j]); ovl[k] = ovl.get(k, 0) + 1
    # nearest rock to each group (vertex-to-scene nearest, rock00 only), to read the gap to the wall
    rockT = mk(S['foundation574/rock00'].astype(float)); gap = {}
    for g in sorted(set(G)):
        V = TR[G == g].reshape(-1, 3); dm = min(rockT.find_nearest(Vector(v))[3] for v in V[::1]); gap[g] = round(float(dm), 3)
    res.setdefault('overlaps', {})[name] = ovl; res.setdefault('nearestRockVertexGap', {})[name] = gap
    np.save(os.path.join(OUT, 'idb_%s.npy' % name), IDB)
    np.savez_compressed(os.path.join(OUT, 'mesh_%s.npz' % name), TR=TR, G=G)
    res['configs'][name] = {'cfg': cfg, 'pxPerMetreAtDrum': round(ppm, 3), 'drumTipOutlinePx': drum_px, 'drumTipDiaPx_perpendicular': round(D['tipDia'] * ppm, 1),
                            'biteToAFrameScreenPx': round(float(span), 1), 'biteToAFrame3dM': round(float(np.linalg.norm(keyp['aFrameApex'] - L(D['biteA'], 0, D['centreH']))), 2),
                            'biteToAFrameHorizM': round(float(np.linalg.norm((keyp['aFrameApex'] - L(D['biteA'], 0, D['centreH']))[:2])), 2), 'aFrameApexH': round(hA, 2),
                            'keyPoints': pk, 'feet': fz, 'visiblePx': vis, 'window': [int(x0), int(y0), int(x1), int(y1)]}
json.dump(res, open(os.path.join(OUT, 'plan.json'), 'w'), indent=1); print('PLAN_OK', json.dumps({k: (v if k != 'configs' else {n: {kk: vv for kk, vv in c.items() if kk in ('pxPerMetreAtDrum', 'drumTipOutlinePx', 'biteToAFrameScreenPx', 'visiblePx', 'feet')} for n, c in v.items()}) for k, v in res.items()}))
