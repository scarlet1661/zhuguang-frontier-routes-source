# TL26 helm door study (Claude): checks for A and B (CPU, exact triangle maths from b2_kit).
#   static     edge-through-face crossing pairs of the new faces, closed, against everything near the door (let-in contacts listed, not hidden)
#   slide      the leaf (SM_TL26_DoorHelm + the B pane) moved along -y 0..93 (1 cm), then on past 93 (0.05) to the first contact in the pocket, and from 0 the other way
#              (closing past the stop, 0.01) to the first contact at the receiving side; first pose with a crossing = first interference, with the pieces
#   gaps       exact minimum distance leaf -> each fixed element of the frame, closed and open
#   width      clear width of the opening (fixed faces, z 0..199) and the leading edge at t1
#   routes     plan distance of the faces near the door (z < 178, deck left out) to every route of staging-p0 minus capsule 32, now vs A vs B: closed = the fixed faces only
#              (the route passes the doorway, the closed leaf is the door itself), open = fixed + the leaf at -93
#   sight      R2 standing eye (790, -300, 162) to the seated pilot (head sphere r 11 round the P0 seated eye (1012, -230, 120)) and to the helm seat top:
#              share of points whose first hit (glass passed) is the target, door closed; also 15 cm left / right of the eye
#   mesh       degenerate limit + coplanar overlap (> 1 mm2 blocks) for A, A_half, B, B_half
# Formal B (Claude): an optional 4th argument lists the tags to check (default A,B); the moving pane may also be the part SM_TL26_DoorHelmGlass (formal), which is glass for the sight test.
# Usage: python -B dh_check.py <work> <staging-p0 layout.json> <out json> [tags]
import sys, os, json, math, collections
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import b2_kit as K
W, L0P, OUT = sys.argv[1:4]; j = os.path.join; TAGS = sys.argv[4].split(',') if len(sys.argv) > 4 else ['A', 'B']
L0 = K.jl(L0P); LAY = K.jl(j(W, 'layout.json')); DH, GL, DG = 'SM_TL26_DoorHelm', 'SM_TL26_Glass', 'SM_TL26_DoorHelmGlass'
LO, HI = np.array([850.0, -430.0, -5.0]), np.array([910.0, -190.0, 215.0])
def load(tag):
    S = K.Pieces(j(W, tag, 'data', 'pieces.npz')); S.near = np.zeros(len(S.n), bool)
    for f in range(len(S.n)): P = S.pts[S.off[f]:S.off[f + 1]]; S.near[f] = (P.max(0) >= LO).all() and (P.min(0) <= HI).all()
    S.mov = (S.part == DH) | (S.piece == 'dh_b_pane'); return S
def ty(d): M = np.eye(4); M[1, 3] = d; return M
def cross_pairs(TA, OA, TB, OB, S, chunk=200):
    c = collections.Counter()
    if not len(TA) or not len(TB): return c
    near = K._near(TA, TB, 1e-9); ia = np.flatnonzero(near.any(1)); ib = np.flatnonzero(near.any(0))
    if not len(ia): return c
    A2, B2, oa, ob = TA[ia], TB[ib], OA[ia], OB[ib]
    for X, Y, ox, oy, flip in ((A2, B2, oa, ob, False), (B2, A2, ob, oa, True)):
        segs = K._segs(X); own = np.tile(ox, 3)
        for s0 in range(0, len(segs), chunk):
            H = K.seg_hits_tri(segs[s0:s0 + chunk, 0], segs[s0:s0 + chunk, 1], Y)
            for a, b in zip(*np.nonzero(H)):
                pa, pb = S.part[own[s0 + a]] + '/' + S.piece[own[s0 + a]], S.part[oy[b]] + '/' + S.piece[oy[b]]
                c[(pb, pa) if flip else (pa, pb)] += 1
    return c
fmt = lambda c: {' | '.join(k): v for k, v in sorted(c.items())}
def mov_tris(S, d):
    T, O = S.tris(S.mov & S.near); return T + np.array([0.0, d, 0.0]), O
def sweep(S, vals, label):
    TB, OB = S.tris(~S.mov & S.near); base = None; res = None
    for v in vals:
        TA, OA = mov_tris(S, v); c = cross_pairs(TA, OA, TB, OB, S)
        if base is None: base = c
        if sum(c.values()): res = (v, c); break
    return {'label': label, 'atStart': fmt(base or {}), 'firstValue': None if res is None else round(float(res[0]), 3), 'firstPairs': None if res is None else fmt(res[1]), 'clearToEnd': res is None, 'end': round(float(vals[-1]), 3)}
def gaps(S, d):
    TA, _ = mov_tris(S, d); out = {}
    for pc in sorted(set(S.piece[S.new & ~S.mov])):
        TB, _ = S.tris(S.new & ~S.mov & (S.piece == pc)); out[pc] = round(float(K.tri_dist(TA, TB)), 3)
    return out
def width(S, d):
    """triangles of the fixed faces that reach into x 870..890 and into the open height z 1..199 (head and deck excluded): nearest on each side of the door axis y -270"""
    T, O = S.tris(~S.mov & S.near); lo3, hi3 = T.min(1), T.max(1); m = (hi3[:, 0] > 870) & (lo3[:, 0] < 890) & (hi3[:, 2] > 1.0) & (lo3[:, 2] < 199.0)
    a = hi3[m & (hi3[:, 1] < -270), 1].max(); b = lo3[m & (lo3[:, 1] > -270), 1].min(); TA, _ = mov_tris(S, d)
    return {'pocketSideY': round(float(a), 3), 'receivingSideY': round(float(b), 3), 'clearCm': round(float(b - a), 3), 'leafMaxYAtPose': round(float(TA[..., 1].max()), 3)}
def routes(S, d, sel):
    """b2_kit.route_margins rule on every face near the door (not only new ones): plan box of each face (z min < 178) to the route sampled at 1 cm, minus capsule 32"""
    out = {}; boxes = []
    for f in np.flatnonzero(sel):
        P = S.pts[S.off[f]:S.off[f + 1]] + (np.array([0.0, d, 0.0]) if S.mov[f] else 0.0)
        if P[:, 2].min() < 178.0: boxes.append((P[:, :2].min(0), P[:, :2].max(0), S.piece[f]))
    for rid, rv in L0['routes'].items():
        p = np.array(rv['points'], float)[:, :2]; Sx = np.concatenate([a + (b - a) * np.linspace(0, 1, max(2, int(np.linalg.norm(b - a)) + 1))[:, None] for a, b in zip(p, p[1:])]); best = (1e9, None)
        for lo, hi, pc in boxes:
            dd = float(np.linalg.norm(np.maximum(np.maximum(lo - Sx, Sx - hi), 0), axis=1).min())
            if dd < best[0]: best = (dd, pc)
        out[rid] = {'nearest': best[1], 'marginCm': round(best[0] - L0['capsule']['radius'], 1)}
    return out
def sight(S, eye):
    T, O = S.tris(~np.isin(S.part, (GL, DG))); eye = np.array(eye, float); res = {}
    head = np.array([1012.0, -230.0, 120.0]); pts = [head + 11.0 * np.array([math.cos(a) * math.cos(b), math.sin(a) * math.cos(b), math.sin(b)]) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False) for b in (-0.6, 0.0, 0.6)]
    SEAT = np.flatnonzero(S.part == 'SM_TL26_HelmSeat'); SV = np.concatenate([S.pts[S.off[f]:S.off[f + 1]] for f in SEAT]); top = SV[SV[:, 2] > SV[:, 2].max() - 15.0]
    for name, P, want in (('pilotHead', pts, None), ('helmSeatTop15', top, 'SM_TL26_HelmSeat')):
        vis = 0
        for p in P:
            dv = p - eye; L = np.linalg.norm(dv); t, k = K.ray_first(eye, dv / L, T)
            if want is None: vis += int(t is None or t > L - 1e-3)
            else: vis += int(t is not None and S.part[O[k]] == want and abs(t - L) < 2.0)
        res[name] = '%d / %d' % (vis, len(P))
    return res
R = {'note': 'CPU checks on the layout pieces (cm, UE left-handed). Crossings = an edge passing through a face; coplanar touching is not counted.', 'now': {}}
Sn = load('now'); R['now']['routesClosed'] = routes(Sn, 0.0, Sn.near & ~Sn.mov & (Sn.piece != 'deck')); R['now']['routesOpen'] = routes(Sn, -93.0, Sn.near & (Sn.piece != 'deck')); R['now']['widthClosed'] = width(Sn, 0.0); R['now']['widthOpen'] = width(Sn, -93.0); R['now']['sight'] = {dx: sight(Sn, (790.0, -300.0 + dx, 162.0)) for dx in (0.0, -15.0, 15.0)}
for tag in TAGS:
    S = load(tag); r = {}
    TA, OA = S.tris(S.new & ~S.mov); TB, OB = S.tris(S.near & ~(S.new & ~S.mov)); r['staticFixedNewVsRest'] = fmt(cross_pairs(TA, OA, TB, OB, S))
    TA, OA = S.tris(S.mov); TB, OB = S.tris(S.near & ~S.mov); r['leafClosedVsRest'] = fmt(cross_pairs(TA, OA, TB, OB, S))
    r['slideOpen'] = sweep(S, list(np.arange(0.0, -93.0 - 0.5, -1.0)) + list(np.arange(-93.0, -97.0, -0.05)), 'leaf 0 .. -97 cm along y (1 cm to -93, then 0.05)')
    r['slideClose'] = sweep(S, list(np.arange(0.0, 3.0, 0.01)), 'leaf 0 .. +3 cm along y (closing past the closed pose, 0.01)')
    r['gapsClosed'] = gaps(S, 0.0); r['gapsOpen'] = gaps(S, -93.0); r['widthClosed'] = width(S, 0.0); r['widthOpen'] = width(S, -93.0)
    r['routesClosed'] = routes(S, 0.0, S.near & ~S.mov & (S.piece != 'deck')); r['routesOpen'] = routes(S, -93.0, S.near & (S.piece != 'deck'))
    r['sightClosed'] = {dx: sight(S, (790.0, -300.0 + dx, 162.0)) for dx in (0.0, -15.0, 15.0)}
    mc = lambda X: (lambda m: {'minCross2': m[0], 'coplanar': m[1]})(K.mesh_checks(X))
    r['mesh'] = {tag: mc(S)}; Sh = K.Pieces(j(W, tag + '_half', 'data', 'pieces.npz')); r['mesh'][tag + '_half'] = mc(Sh)
    R[tag] = r; print(tag, json.dumps({k: r[k] for k in ('staticFixedNewVsRest', 'leafClosedVsRest')}), flush=True)
    print(' open', json.dumps(r['slideOpen']), '\n close', json.dumps(r['slideClose']), flush=True)
    print(' gaps', json.dumps(r['gapsClosed']), '\n gapsOpen', json.dumps(r['gapsOpen']), '\n width', r['widthClosed'], r['widthOpen'], flush=True)
    print(' routes R2', r['routesClosed']['R2_pilot'], r['routesOpen']['R2_pilot'], 'sight', r['sightClosed'], flush=True)
    print(' mesh', json.dumps(r['mesh'], default=str), flush=True)
print('now', R['now']['routesClosed']['R2_pilot'], R['now']['routesOpen']['R2_pilot'], R['now']['widthClosed'], R['now']['sight'])
for tag in TAGS: print(tag, 'routes closed', {k: v['marginCm'] for k, v in R[tag]['routesClosed'].items()}, 'open', {k: v['marginCm'] for k, v in R[tag]['routesOpen'].items()})
print('now routes closed', {k: v['marginCm'] for k, v in R['now']['routesClosed'].items()}, 'open', {k: v['marginCm'] for k, v in R['now']['routesOpen'].items()})
json.dump(R, open(OUT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
