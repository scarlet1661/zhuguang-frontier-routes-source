# TL26 machinery-room loaded-cart return study (Claude): the route of the loaded cart from the bay dock to the end-wall dock in the existing room, with the operator.
#   body      every connected piece of the cart group, the seated pump module with its dropped hooks, the lowered lift lever and the version's own parts, as boxes in bay coordinates
#             (plan rectangle + height range); the operator = capsule r 32, height 0..178, 2 cm behind the pedal end, at ONE fixed side offset for the whole route (-30..+30 cm tried)
#   room      the fixed collision boxes of the accepted proposal + the end wall + the proud graphics (lip bars round the bay and the niche, dock sockets, keeper bars and lugs), each with its
#             height range: a body box only meets an obstacle it overlaps in height (the module may swing over the sill into the open bay, the cart may not)
#   widest    poses (X, Y of the cart centre, heading 0..90 deg) on a 1 cm / 1 deg grid; the path with the largest smallest clearance from 15 cm off the bay dock to 15 cm off the end-wall
#             dock (the two docking strokes themselves are straight and are the accepted ones); the search uses per-obstacle convex hulls of the body (a lower bound), the report
#             re-measures the chosen path box by box
#   simple    the manoeuvre a person can follow: straight back d, ONE quarter turn about a point that stays put on the floor, straight to 15 cm off the end-wall dock; d and the point scanned
#   castors   the base cart has four fixed wheels (they only roll along the dock axis); the same clearances for two fixed castors (dock end or pedal end) + two swivel ones:
#             back off d, one quarter turn about a point of the fixed axle, roll straight in
# Writes <work>/data/route.json and adds the states a_turn / b_turn (the narrowest pose of the presented manoeuvre) to <work>/data/placements.json.
# Usage: python -B mr_route.py <work dir> <candidate-machinery-handover-b dir> [tags]
import sys, os, json, math, heapq, time
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
W, BASED = sys.argv[1:3]; TAGS = sys.argv[3].split(',') if len(sys.argv) > 3 else ['A', 'B']; j = os.path.join
LO = B.jl(j(W, 'data', 'layout.json')); PL = B.jl(j(W, 'data', 'placements.json')); CB = B.jl(j(BASED, 'data', 'collision-proposal.json'))
PP = np.array(LO['cart']['parkTransform'], float); PI = np.linalg.inv(PP); GROUP = LO['cart']['group']; MOD = LO['module']['part']; HK = LO['module']['hooks']; IC = 'SM_TL26_Interior_Crew'
C0 = np.array([-300.0, -322.0]); CAP_R, CAP_H, BEHIND, USTEP = 32.0, 178.0, 2.0, (-30.0, -20.0, -10.0, 0.0, 10.0, 20.0, 30.0); OFF = 15.0
r2 = lambda v: round(float(v), 2)
def comps(P, faces):
    """connected components of a set of faces (shared vertices, 1e-3) -> list of face index lists"""
    par = {}
    def find(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    key = {}
    for f in faces:
        par[f] = f
        for v in np.round(P.pts[P.off[f]:P.off[f + 1]], 3): key.setdefault(tuple(v.tolist()), []).append(f)
    for L in key.values():
        for f in L[1:]: a, b_ = find(L[0]), find(f); par[a] = b_
    out = {}
    for f in faces: out.setdefault(find(f), []).append(f)
    return list(out.values())
# ------------------------------------------------------------------ obstacles (world AABBs with height range)
OBS = []; cnt = {}
for c in ('bulkheads', 'furniture', 'hull'):
    for x in CB[c]:
        a, b_ = x['min'], x['max']
        if b_[0] > -420 and a[0] < -150 and b_[1] > -460 and a[1] < -80 and b_[2] > 0.5 and a[2] < 229.0:
            k = cnt.get(x['name'], 0); cnt[x['name']] = k + 1; OBS.append((x['name'] if k == 0 else '%s_%d' % (x['name'], k), a, b_))
OBS.append(('end_wall', [-470.0, -470.0, 0.0], [-400.0, -70.0, 230.0]))
CLOSED = len(sys.argv) > 4 and sys.argv[4] == 'closed'                                    # variant: the machinery door shut behind the operator (leaf in the opening); written to route_closed.json only
if CLOSED: OBS.append(('door_leaf_closed', [-201.5, -315.0, 0.0], [-198.5, -225.0, 205.0]))
def bars(name, x0, x1, z0, z1, ox0, ox1, oz0, oz1, y0, y1):                               # frame lip = four bars round an opening
    return [(name + '_bottom', [x0, y0, z0], [x1, y1, oz0]), (name + '_top', [x0, y0, oz1], [x1, y1, z1]), (name + '_aft', [x0, y0, oz0], [ox0, y1, oz1]), (name + '_fore', [ox1, y0, oz0], [x1, y1, oz1])]
OBS += bars('port_bay_lip', -369.8, -230.2, 31.2, 154.8, -366.0, -234.0, 35.0, 151.0, -345.1, -343.5) + bars('starboard_niche_lip', -337.8, -262.2, 85.2, 152.8, -335.0, -265.0, 88.0, 150.0, -196.0, -194.9)
S0 = B.Pieces(j(W, 'data', 'pieces_now.npz'))
for pc in ('mh_b_socket', 'mh_b_keeper_bar', 'mh_b_keeper_lug', 'mh_b_park_socket', 'mh_b_park_keeper_bar', 'mh_b_park_keeper_lug'):
    for k, L in enumerate(comps(S0, list(np.flatnonzero((S0.part == IC) & (S0.piece == pc))))):
        P = np.concatenate([S0.pts[S0.off[f]:S0.off[f + 1]] for f in L]); OBS.append(('%s_%d' % (pc.replace('mh_b_', 'dock_'), k), P.min(0).tolist(), P.max(0).tolist()))
ON = [o[0] for o in OBS]; OA = np.array([o[1] for o in OBS], float); OB_ = np.array([o[2] for o in OBS], float); NO = len(OBS)
# ------------------------------------------------------------------ grid
XS = np.arange(-385.0, -229.5, 1.0); YS = np.arange(-330.0, -214.5, 1.0); TH = np.arange(0.0, 90.5, 1.0); NX, NY, NT = len(XS), len(YS), len(TH)
def hull(P):
    P = sorted(set(map(tuple, np.round(P, 6).tolist())))
    if len(P) < 3: return np.array(P)
    cr = lambda o, a, b_: (a[0] - o[0]) * (b_[1] - o[1]) - (a[1] - o[1]) * (b_[0] - o[0]); lo = []
    for p in P:
        while len(lo) >= 2 and cr(lo[-2], lo[-1], p) <= 1e-12: lo.pop()
        lo.append(p)
    up = []
    for p in reversed(P):
        while len(up) >= 2 and cr(up[-2], up[-1], p) <= 1e-12: up.pop()
        up.append(p)
    return np.array(lo[:-1] + up[:-1])                                                    # counter-clockwise
def rot(th): c, s = math.cos(math.radians(th)), math.sin(math.radians(th)); return np.array([[c, s], [-s, c]])        # heading 90 = the park turn (x, y) -> (y, -x)
def poly_dist_grid(M, PX, PY):
    best = np.full(np.broadcast(PX, PY).shape, 1e18); inside = np.ones(best.shape, bool)
    for i in range(len(M)):
        a = M[i]; e = M[(i + 1) % len(M)] - a; L2 = float(e @ e)
        if L2 < 1e-12: continue
        wx = PX - a[0]; wy = PY - a[1]; inside &= (e[0] * wy - e[1] * wx) >= 0; t = np.clip((wx * e[0] + wy * e[1]) / L2, 0.0, 1.0); dx = wx - t * e[0]; dy = wy - t * e[1]; best = np.minimum(best, dx * dx + dy * dy)
    d = np.sqrt(best); d[inside] = -1.0; return d
def pose(X, Y, th):
    R = rot(th); M = np.eye(4); M[:2, :2] = R; M[:2, 3] = np.array([X, Y]) - R @ C0; return M                          # bay coordinates -> world
def exact(cfgs, BX, zmask, pers):
    """box-by-box clearance of each pose (X, Y, heading, u): rectangle of every body box against every obstacle it overlaps in height (negative = depth of the overlap);
    operator circle against all. -> rows"""
    out = []; oc = np.stack([np.stack([OA[:, 0], OA[:, 1]], 1), np.stack([OB_[:, 0], OA[:, 1]], 1), np.stack([OB_[:, 0], OB_[:, 1]], 1), np.stack([OA[:, 0], OB_[:, 1]], 1)], 1)     # (NO, 4, 2)
    lo, hi = BX[:, 0:2] - C0, BX[:, 2:4] - C0; bc = np.stack([np.stack([lo[:, 0], lo[:, 1]], 1), np.stack([hi[:, 0], lo[:, 1]], 1), np.stack([hi[:, 0], hi[:, 1]], 1), np.stack([lo[:, 0], hi[:, 1]], 1)], 1)   # (NB, 4, 2)
    for X, Y, th, u in cfgs:
        R = rot(th); t = np.array([X, Y]); wc = bc @ R.T + t                                                               # (NB, 4, 2) world corners
        dx = np.maximum(np.maximum(OA[None, None, :, 0] - wc[:, :, None, 0], wc[:, :, None, 0] - OB_[None, None, :, 0]), 0.0); dy = np.maximum(np.maximum(OA[None, None, :, 1] - wc[:, :, None, 1], wc[:, :, None, 1] - OB_[None, None, :, 1]), 0.0)
        d1 = np.hypot(dx, dy).min(1)                                                                                       # (NB, NO)
        lc = (oc - t) @ R                                                                                                  # obstacle corners in the body frame (NO, 4, 2)
        ex = np.maximum(np.maximum(lo[:, None, None, 0] - lc[None, :, :, 0], lc[None, :, :, 0] - hi[:, None, None, 0]), 0.0); ey = np.maximum(np.maximum(lo[:, None, None, 1] - lc[None, :, :, 1], lc[None, :, :, 1] - hi[:, None, None, 1]), 0.0)
        d2 = np.hypot(ex, ey).min(2); d = np.minimum(d1, d2)
        wmin, wmax = wc.min(1), wc.max(1); lmin, lmax = lc.min(1), lc.max(1)
        pen = np.minimum(np.minimum(np.minimum(wmax[:, None, 0], OB_[None, :, 0]) - np.maximum(wmin[:, None, 0], OA[None, :, 0]), np.minimum(wmax[:, None, 1], OB_[None, :, 1]) - np.maximum(wmin[:, None, 1], OA[None, :, 1])),
                         np.minimum(np.minimum(lmax[None, :, 0], hi[:, None, 0]) - np.maximum(lmin[None, :, 0], lo[:, None, 0]), np.minimum(lmax[None, :, 1], hi[:, None, 1]) - np.maximum(lmin[None, :, 1], lo[:, None, 1])))
        d = np.where(pen > 0, -pen, d); d = np.where(zmask, d, 1e9); ib, io = np.unravel_index(int(np.argmin(d)), d.shape)
        pc = R @ (np.array([pers[0] + u, pers[1]]) - C0) + t; pd = np.hypot(np.maximum(np.maximum(OA[:, 0] - pc[0], pc[0] - OB_[:, 0]), 0.0), np.maximum(np.maximum(OA[:, 1] - pc[1], pc[1] - OB_[:, 1]), 0.0)) - CAP_R
        pd = np.where((OA[:, 2] < CAP_H) & (OB_[:, 2] > 0.3), pd, 1e9); ip = int(np.argmin(pd))
        out.append({'cart': float(d[ib, io]), 'ib': int(ib), 'io': int(io), 'person': float(pd[ip]), 'ip': ip, 'personAt': [r2(pc[0]), r2(pc[1])], 'd': d})
    return out
NBR = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
def widest_path(CL, s, g):
    bestb = np.full(CL.shape, -1e9, np.float32); bestb[s] = CL[s]; hp = [(-float(CL[s]), s)]; done = np.zeros(CL.shape, bool)
    while hp:
        nb_, u = heapq.heappop(hp)
        if done[u]: continue
        done[u] = True
        if u == g: break
        for dq in NBR:
            v = (u[0] + dq[0], u[1] + dq[1], u[2] + dq[2])
            if not (0 <= v[0] < NT and 0 <= v[1] < NX and 0 <= v[2] < NY) or done[v]: continue
            w = min(-nb_, float(CL[v]))
            if w > bestb[v]: bestb[v] = w; heapq.heappush(hp, (-w, v))
    return float(bestb[g]), bestb
def short_path(CL, s, g, use):
    dist = np.full(CL.shape, 1e18); dist[s] = 0.0; prev = {}; hp = [(0.0, s)]; done = np.zeros(CL.shape, bool)
    while hp:
        dcur, u = heapq.heappop(hp)
        if done[u]: continue
        done[u] = True
        if u == g: break
        for dq in NBR:
            v = (u[0] + dq[0], u[1] + dq[1], u[2] + dq[2])
            if not (0 <= v[0] < NT and 0 <= v[1] < NX and 0 <= v[2] < NY) or done[v] or CL[v] < use: continue
            nd = dcur + (1.2 if dq[0] else 1.0) * (1.0 + 3.0 * max(0.0, 8.0 - float(CL[v])) / 8.0)
            if nd < dist[v]: dist[v] = nd; prev[v] = u; heapq.heappush(hp, (nd, v))
    path = [g]
    while path[-1] != s: path.append(prev[path[-1]])
    return path[::-1]
def summary(cfg, EX, names, lim=8.0):
    """narrowest pose of a sampled manoeuvre + the pairs that come within lim cm"""
    cart = np.array([e['cart'] for e in EX]); per = np.array([e['person'] for e in EX]); tot = np.minimum(cart, per); kb = int(np.argmin(tot)); kc = int(np.argmin(cart)); kp = int(np.argmin(per)); tight = {}
    for e, c_ in zip(EX, cfg):
        dd = e['d']
        for ib, io in zip(*np.nonzero(dd < lim)):
            key = names[ib] + ' x ' + ON[io]
            if key not in tight or dd[ib, io] < tight[key][0]: tight[key] = (float(dd[ib, io]), c_)
    tight = sorted(tight.items(), key=lambda kv: kv[1][0])[:10]
    return {'pose': [r2(v) for v in cfg[kb]], 'clearanceCm': r2(tot[kb]), 'is': 'operator' if per[kb] < cart[kb] else 'cart', 'operatorWorld': EX[kb]['personAt'],
            'cart': {'cm': r2(cart[kc]), 'pose': [r2(v) for v in cfg[kc]], 'bodyPiece': names[EX[kc]['ib']], 'against': ON[EX[kc]['io']]},
            'operator': {'cm': r2(per[kp]), 'pose': [r2(v) for v in cfg[kp]], 'at': EX[kp]['personAt'], 'against': ON[EX[kp]['ip']]}, 'pairsUnder%dCm' % lim: [{'pair': k, 'cm': r2(v[0]), 'pose': [r2(q) for q in v[1]]} for k, v in tight]}, kb
RES = {'note': 'CPU analysis (numpy); plan clearances in cm between boxes that overlap in height; the operator is a capsule r 32; no mass, friction or floor slope modelled', 'grid': {'x': [float(XS[0]), float(XS[-1])], 'y': [float(YS[0]), float(YS[-1])], 'headingDeg': [0, 90], 'stepCm': 1.0, 'stepDeg': 1.0},
       'cartCentreBay': C0.tolist(), 'operator': {'capsuleR': CAP_R, 'height': CAP_H, 'behindPedalEndCm': BEHIND, 'sideOffsetsTriedCm': list(USTEP)}, 'obstacles': [{'name': n, 'min': [r2(v) for v in a], 'max': [r2(v) for v in b_]} for n, a, b_ in OBS], 'versions': {}}
gx, gy = float(PP[0, 3] + C0[1] + OFF), float(-C0[0] + PP[1, 3])                                                           # cart centre 15 cm off the end-wall dock, heading 90
idx = lambda X, Y, th: (int(round(th - TH[0])), int(round(X - XS[0])), int(round(Y - YS[0])))
s, g = idx(C0[0], C0[1] + OFF, 0.0), idx(gx, gy, 90.0)
def manoeuvre(d, cw, u, step=0.5):
    """sampled poses of: straight back d, quarter turn about the floor point cw, straight to the goal"""
    cfg = [(float(C0[0]), float(C0[1] + dd), 0.0, u) for dd in np.arange(OFF, d + 1e-6, step)]; cs = np.array([C0[0], C0[1] + d]); n0 = len(cfg)
    for ph in np.arange(step, 90.0 + 1e-6, step): cc = cw + rot(ph) @ (cs - cw); cfg.append((float(cc[0]), float(cc[1]), float(ph), u))
    n1 = len(cfg); e = np.array([gx, gy]) - cc; n = int(math.ceil(float(np.hypot(*e)) / step))
    for i in range(1, n + 1): q = cc + e * i / n; cfg.append((float(q[0]), float(q[1]), 90.0, u))
    return cfg, n0, n1, cc
for tag in TAGS:
    t0 = time.time(); C = B.Pieces(j(W, 'data', 'pieces_%s.npz' % tag)); ST = {p: np.array(M, float) for p, M in PL['states'][tag.lower() + '_secured'].items()}; movers = GROUP + [MOD] + HK + LO['ride'][tag]
    names, BXl = [], []
    for p in movers:
        M = ST.get(p)
        for pcn in sorted(set(C.piece[C.part == p])):
            for L in comps(C, list(np.flatnonzero((C.part == p) & (C.piece == pcn)))):
                P = np.concatenate([C.pts[C.off[f]:C.off[f + 1]] for f in L]).astype(float)
                if M is not None: P = P @ M[:3, :3].T + M[:3, 3]
                names.append(p.replace('SM_TL26_', '') + '/' + pcn); BXl.append([P[:, 0].min(), P[:, 1].min(), P[:, 0].max(), P[:, 1].max(), P[:, 2].min(), P[:, 2].max()])
    BX = np.array(BXl); NB = len(BX); zmask = (np.minimum(BX[:, None, 5], OB_[None, :, 2]) - np.maximum(BX[:, None, 4], OA[None, :, 2])) > 0.05
    ext = [r2(BX[:, 0].min()), r2(BX[:, 1].min()), r2(BX[:, 2].max()), r2(BX[:, 3].max())]; pers = (float(C0[0]), ext[3] + BEHIND + CAP_R)
    far = lambda ax: names[int(np.argmax(BX[:, ax]))] if ax > 1 else names[int(np.argmin(BX[:, ax]))]; hk = [i for i, n in enumerate(names) if 'Hook' in n]; wh = [i for i, n in enumerate(names) if n.endswith('mh_b_wheel_rnd')]
    body = {'boxes': NB, 'planBay': {'x': [ext[0], ext[2]], 'y': [ext[1], ext[3]]}, 'lengthCm': r2(ext[2] - ext[0]), 'depthCm': r2(ext[3] - ext[1]), 'withOperatorDepthCm': r2(ext[3] - ext[1] + BEHIND + 2 * CAP_R),
            'extreme': {'-x': far(0), '+x': far(2), 'dockEnd': far(1), 'pedalEnd': far(3)}, 'heightCm': r2(BX[:, 5].max()), 'loweredLever': [r2(v) for v in BX[names.index('CartLiftShaftF/mh_l_grip')]],
            'pumpWidest': {'hooks': [r2(BX[hk, 0].min()), r2(BX[hk, 2].max())], 'tray': [r2(v) for v in BX[names.index('ServiceModule/mq_m_tray')][:4]]}, 'operatorBay': [pers[0], r2(pers[1])],
            'wheelsBay': [[r2(v) for v in BX[i]] for i in wh], 'wheelsNote': 'the base cart has four plain wheels, 2 cm wide along the cart length, no swivel: they only roll along the dock axis'}
    # ---- hull lower bound on the grid: cart, and the operator at each side offset
    sig = {}
    for o in range(NO): sig.setdefault(tuple(np.flatnonzero(zmask[:, o]).tolist()), []).append(o)
    HUL = {k: hull(np.concatenate([[(BX[b_, 0], BX[b_, 1]), (BX[b_, 2], BX[b_, 1]), (BX[b_, 2], BX[b_, 3]), (BX[b_, 0], BX[b_, 3])] for b_ in k]) - C0) for k in sig if k}
    CLc = np.empty((NT, NX, NY), np.float32); PDu = np.empty((len(USTEP), NT, NX, NY), np.float32); PX, PY = XS[:, None], YS[None, :]; pz = (OA[:, 2] < CAP_H) & (OB_[:, 2] > 0.3)
    for it, th in enumerate(TH):
        R = rot(th); best = np.full((NX, NY), 1e9)
        for k, L in sig.items():
            if not k: continue
            hr = HUL[k] @ R.T
            for o in L:
                cs = np.array([[OA[o, 0], OA[o, 1]], [OB_[o, 0], OA[o, 1]], [OB_[o, 0], OB_[o, 1]], [OA[o, 0], OB_[o, 1]]]); best = np.minimum(best, poly_dist_grid(hull((cs[:, None, :] - hr[None, :, :]).reshape(-1, 2)), PX, PY))
        CLc[it] = best
        for iu, u in enumerate(USTEP):
            pc = R @ (np.array([pers[0] + u, pers[1]]) - C0); cx = PX + pc[0]; cy = PY + pc[1]; pd = np.full((NX, NY), 1e9)
            for o in np.flatnonzero(pz): pd = np.minimum(pd, np.hypot(np.maximum(np.maximum(OA[o, 0] - cx, cx - OB_[o, 0]), 0.0), np.maximum(np.maximum(OA[o, 1] - cy, cy - OB_[o, 1]), 0.0)) - CAP_R)
            PDu[iu, it] = pd
    print(tag, 'grid', round(time.time() - t0, 1), 'cart free share', round(float((CLc > 0).mean()), 3), flush=True)
    # ---- widest path per operator offset
    taus = []
    for iu, u in enumerate(USTEP): taus.append(widest_path(np.minimum(CLc, PDu[iu]), s, g)[0])
    iu = max(range(len(USTEP)), key=lambda i: (round(taus[i], 1), -abs(USTEP[i]))); u = USTEP[iu]; CL = np.minimum(CLc, PDu[iu]); tau, bestb = widest_path(CL, s, g)
    print(tag, 'widest bottleneck by operator offset', {USTEP[i]: round(taus[i], 2) for i in range(len(USTEP))}, '-> offset', u, round(time.time() - t0, 1), flush=True)
    ver = {'body': body, 'start': {'pose': [float(XS[s[1]]), float(YS[s[2]]), 0.0], 'note': '%d cm off the bay dock' % OFF}, 'goal': {'pose': [gx, gy, 90.0], 'note': '%d cm off the end-wall dock' % OFF},
           'widestPath': {'bottleneckByOperatorOffsetCm': {str(USTEP[i]): r2(taus[i]) for i in range(len(USTEP))}, 'operatorOffsetCm': u, 'searchBottleneckHullCm': r2(tau)}}
    if tau > 0:
        path = short_path(CL, s, g, tau - 0.26); cfg = [(float(XS[i]), float(YS[k]), float(TH[t_]), u) for t_, i, k in path]; EX = exact(cfg, BX, zmask, pers); nar, kb = summary(cfg, EX, names)
        cen = np.array([[c_[0], c_[1]] for c_ in cfg]); turn = [c_ for c_ in cfg if 0 < c_[2] < 90]
        ver['widestPath'].update({'steps': len(cfg), 'poses': [list(c_[:3]) for c_ in cfg], 'cartCentreTravelCm': r2(np.abs(np.diff(cen, axis=0)).sum()),
                                  'turnHappensAt': {'x': [min(c_[0] for c_ in turn), max(c_[0] for c_ in turn)], 'y': [min(c_[1] for c_ in turn), max(c_[1] for c_ in turn)]}, 'narrowest': nar,
                                  'note': 'needs four swivel castors: the cart turns while it moves sideways'})
        print(tag, 'widest path', len(cfg), 'exact narrowest', nar['clearanceCm'], nar['is'], json.dumps(nar['cart']), json.dumps(nar['operator']), flush=True)
    else:
        reach = bestb > 0; tmax = int(np.flatnonzero(reach.any((1, 2))).max()); blocked = None
        if tmax + 1 < NT:
            best_c = max(((float(CL[tmax + 1, i, k]), i, k) for i, k in np.argwhere(reach[tmax])), key=lambda q: q[0]); cfgb = [(float(XS[best_c[1]]), float(YS[best_c[2]]), float(TH[tmax + 1]), u)]; e = exact(cfgb, BX, zmask, pers)[0]
            blocked = {'reachedHeadingDeg': float(TH[tmax]), 'nextPose': list(cfgb[0]), 'hullOverlapCm': r2(best_c[0]), 'exactCartCm': r2(e['cart']), 'bodyPiece': names[e['ib']], 'against': ON[e['io']], 'operatorCm': r2(e['person']), 'operatorAgainst': ON[e['ip']]}
        ver['widestPath']['blocked'] = blocked; print(tag, 'NO PATH', json.dumps(blocked), flush=True)
    # ---- the simple manoeuvre: back d, one quarter turn about a floor point, straight to the goal (four swivel castors)
    PXg, PYg = np.meshgrid(np.arange(-370.0, -229.0, 2.0), np.arange(-336.0, -213.0, 2.0), indexing='ij'); CS = [(math.cos(math.radians(t_)), math.sin(math.radians(t_))) for t_ in TH]
    def look(CLu, it, X, Y):
        ix = np.rint(X - XS[0]).astype(int); iy = np.rint(Y - YS[0]).astype(int); ok = (ix >= 0) & (ix < NX) & (iy >= 0) & (iy < NY); out = np.full(X.shape, -1e9, np.float32); out[ok] = CLu[it, ix[ok], iy[ok]]; return out
    cand = []; byu = {}
    for ju, uu in enumerate(USTEP):
        CLu = np.minimum(CLc, PDu[ju]); bu = None
        for d in np.arange(OFF, 70.5, 1.0):
            m = np.full(PXg.shape, float(CLu[0, s[1], s[2]:s[2] + int(d - OFF) + 1].min()), np.float32); ax, ay = C0[0] - PXg, C0[1] + d - PYg
            for it in range(NT): X = PXg + CS[it][0] * ax + CS[it][1] * ay; Y = PYg - CS[it][1] * ax + CS[it][0] * ay; m = np.minimum(m, look(CLu, it, X, Y))
            for t_ in np.linspace(0.0, 1.0, 81)[1:]: m = np.minimum(m, look(CLu, NT - 1, X + t_ * (gx - X), Y + t_ * (gy - Y)))
            for k in np.argsort(m, axis=None)[-3:]: k2 = np.unravel_index(int(k), m.shape); cand.append((float(m[k2]), uu, float(d), float(PXg[k2]), float(PYg[k2])))
            k2 = np.unravel_index(int(np.argmax(m)), m.shape)
            if bu is None or m[k2] > bu[0]: bu = (float(m[k2]), float(d), float(PXg[k2]), float(PYg[k2]))
        byu[str(uu)] = {'gridCm': r2(bu[0]), 'd': bu[1], 'pivotWorld': [bu[2], bu[3]]}
    cand.sort(key=lambda q: -q[0]); bestm = None
    for q in cand[:24]:                                                                      # re-measure the best grid candidates box by box
        cfg, n0, n1, cc = manoeuvre(q[2], np.array([q[3], q[4]]), q[1]); EX = exact(cfg, BX, zmask, pers); v = min(min(e['cart'], e['person']) for e in EX)
        if bestm is None or v > bestm[0]: bestm = (v, q, cfg, EX, n0, n1, cc)
    v, q, cfg, EX, n0, n1, cc = bestm; nar, kb = summary(cfg, EX, names); cs = np.array([C0[0], C0[1] + q[2]]); cw = np.array([q[3], q[4]])
    key_i = sorted({0, n0 - 1, n1 - 1, len(cfg) - 1, kb} | {n0 - 1 + int(round(a / 0.5)) for a in (15, 30, 45, 60, 75)})
    ver['simplePivot'] = {'operatorOffsetCm': q[1], 'backOffCm': q[2], 'pivotWorld': [q[3], q[4]], 'pivotFromCartCentreCm': {'alongLengthTowardDoor': r2(cw[0] - cs[0]), 'towardPedalEnd': r2(cw[1] - cs[1])},
                         'pivotFromOperatorCm': r2(np.hypot(cw[0] - (cs[0] + q[1]), cw[1] - (cs[1] + pers[1] - C0[1]))), 'afterTurnCentre': [r2(cc[0]), r2(cc[1])], 'finalStraightCm': r2(np.hypot(gx - cc[0], gy - cc[1])),
                         'finalStraightVector': [r2(gx - cc[0]), r2(gy - cc[1])], 'narrowest': nar, 'bestByOperatorOffset': byu,
                         'keyPoses': [{'i': i, 'pose': [r2(a) for a in cfg[i]], 'cartCm': r2(EX[i]['cart']), 'operatorCm': r2(EX[i]['person']), 'operatorAt': EX[i]['personAt']} for i in key_i], 'poses': [[r2(a) for a in c_[:3]] for c_ in cfg[::4]],
                         'note': 'four swivel castors; back off, one quarter turn about a point that stays put on the floor, straight to 15 cm off the end-wall dock, then the accepted docking stroke'}
    print(tag, 'simple pivot', json.dumps({k: ver['simplePivot'][k] for k in ('operatorOffsetCm', 'backOffCm', 'pivotWorld', 'pivotFromCartCentreCm', 'pivotFromOperatorCm', 'afterTurnCentre', 'finalStraightVector')}), round(time.time() - t0, 1), flush=True)
    print('    narrowest', json.dumps({k: nar[k] for k in ('pose', 'clearanceCm', 'is', 'cart', 'operator')}), flush=True)
    for pr in nar['pairsUnder8Cm']: print('      ', pr['pair'], pr['cm'], pr['pose'])
    present = 'simplePivot' if nar['clearanceCm'] >= 5.0 else 'widestPath'; ver['presented'] = present; pn = ver[present]['narrowest']
    Tn = pose(*pn['pose'][:3]); PL['states'][tag.lower() + '_turn'] = {p: (Tn @ ST.get(p, np.eye(4))).round(9).tolist() for p in movers}; ver['turnState'] = {'name': tag.lower() + '_turn', 'pose': pn['pose'], 'operatorWorld': pn['operatorWorld']}
    Tm = pose(*cfg[n0 - 1 + 90][:3]); PL['states'][tag.lower() + '_mid'] = {p: (Tm @ ST.get(p, np.eye(4))).round(9).tolist() for p in movers}; ver['midState'] = {'name': tag.lower() + '_mid', 'pose': [r2(a) for a in cfg[n0 - 1 + 90]], 'operatorWorld': EX[n0 - 1 + 90]['personAt']}
    # ---- two fixed castors + two swivel: back off d, quarter turn about a point of the fixed axle, roll straight in
    fam = {}
    for nm, ya in (('fixedAtDockEnd', LO['cart']['B']['wheels']['y'][0]), ('fixedAtPedalEnd', LO['cart']['B']['wheels']['y'][1])):
        rows = []
        for d in np.arange(OFF, 90.5, 1.0):
            Cw = np.array([-570.0 - ya - d, ya + d]); c_start = np.array([C0[0], C0[1] + d]); cf = [(C0[0], C0[1] + dd, 0.0) for dd in np.arange(OFF, d + 0.01, 1.0)]
            for ph in np.arange(1.0, 90.01, 1.0): c9 = Cw + rot(ph) @ (c_start - Cw); cf.append((float(c9[0]), float(c9[1]), float(ph)))
            if c9[0] < gx - 0.01: rows.append({'d': float(d), 'cm': None, 'why': 'the turn ends %.1f cm past the 15 cm point at the end wall' % (gx - c9[0])}); continue
            cf += [(float(x), float(c9[1]), 90.0) for x in np.arange(c9[0] - 1.0, gx - 0.01, -1.0)] + [(gx, float(c9[1]), 90.0)]; bu = None
            for uu in USTEP:
                cfu = [(a, b_, c_, uu) for a, b_, c_ in cf]; EXu = exact(cfu, BX, zmask, pers); vv = min(min(e['cart'], e['person']) for e in EXu)
                if bu is None or vv > bu[0]: bu = (vv, uu, cfu, EXu)
            nr, _ = summary(bu[2], bu[3], names); rows.append({'d': float(d), 'cm': r2(bu[0]), 'operatorOffsetCm': bu[1], 'pivotWorld': [r2(Cw[0]), r2(Cw[1])], 'pivotOnAxleFromCartCentreCm': r2(Cw[0] - C0[0]), 'narrowest': {k: nr[k] for k in ('pose', 'clearanceCm', 'is', 'cart', 'operator')}})
        ok = [r for r in rows if r['cm'] is not None]; bst = max(ok, key=lambda r: r['cm']) if ok else None
        fam[nm] = {'axleYBay': ya, 'best': bst, 'feasible': bool(bst and bst['cm'] > 0), 'scan': [{'d': r['d'], 'cm': r['cm']} for r in rows]}; print(tag, nm, json.dumps(bst), flush=True)
    ver['twoFixedCastors'] = fam; ver['seconds'] = round(time.time() - t0, 1); RES['versions'][tag] = ver
RES['door'] = 'closed (leaf in the opening)' if CLOSED else 'open (leaf slid away; the opening y -315..-225 is free floor for the operator)'
json.dump(RES, open(j(W, 'data', 'route_closed.json' if CLOSED else 'route.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float)
if not CLOSED: json.dump(PL, open(j(W, 'data', 'placements.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('MR_ROUTE done')
