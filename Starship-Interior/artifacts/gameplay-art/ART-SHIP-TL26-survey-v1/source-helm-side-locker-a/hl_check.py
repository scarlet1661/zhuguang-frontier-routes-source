# TL26 helm side locker study (Claude): checks for A and B (CPU, exact triangle maths from b2_kit).
#   static     edge-through-face crossing pairs of the new faces (closed pose) against everything near the locker, by piece pair (let-in contacts are listed, not hidden)
#   seat       jump-seat contacts kept: crossing counts mount plate / hood against the locker faces, now vs A vs B; distances moving parts (full open) to the seat at t0 (mesh) and t1 (state box)
#   sweeps     A door 0..180 deg about its hinge axis (1 deg, 0.1 deg round the first hit), with and without the stop tab; A sled 0..30 (mid rail half), door held at 95;
#              B tool box 0..52 (mid rail half). First pose with a crossing = first interference, reported with the pieces
#   clearance  moving parts at full open to the cabin (pieces outside the locker), to the helm console, sled to door
#   routes     plan distance of new faces (z < 178) closed and full-open to every route of staging-p0, minus capsule 32; the old locker as reference
#   mesh       degenerate limit + coplanar overlap (> 1 mm2 blocks) for A, A_open, B, B_open
#   reach      shoulder points (standing beside the jump seat, kneeling in front of A, crouching beside B) to the finger points
# Usage: python -B hl_check.py <work> <staging-p0 layout.json> <base collision-proposal.json> <out json>
import sys, os, json, math, collections
import numpy as np
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import b2_kit as K
W, L0P, COLP, OUT = sys.argv[1:5]; j = os.path.join
L0 = K.jl(L0P); COL = K.jl(COLP); LAY = K.jl(j(W, 'layout.json'))
LO, HI = np.array([860.0, -490.0, -5.0]), np.array([1160.0, -300.0, 160.0])
DP, SP, AMP = 'SM_TL26_HelmLockerDoor', 'SM_TL26_HelmLockerSled', 'SM_TL26_HelmLockerRailMid'
BP, BMP = 'SM_TL26_HelmToolBox', 'SM_TL26_HelmToolBoxRailMid'
AX, AY = LAY['A']['door']['hingeAxis']
def near_mask(S):
    m = np.zeros(len(S.n), bool)
    for f in range(len(S.n)):
        P = S.pts[S.off[f]:S.off[f + 1]]; m[f] = (P.max(0) >= LO).all() and (P.min(0) <= HI).all() and S.part[f] != 'SM_TL26_Glass'
    return m
def rz(deg): return K.rot_about((AX, AY, 0.0), (0, 0, 1), -deg)
def tr(dx, dy): M = np.eye(4); M[0, 3], M[1, 3] = dx, dy; return M
def cross_pairs(TA, OA, TB, OB, S, chunk=200):
    """Counter of (piece A, piece B) for every edge of one set passing through a triangle of the other"""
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
def fmt(c): return {' | '.join(k): v for k, v in sorted(c.items())}
def sweep(S, mov, obst, poses, label, oxf=None):
    """poses: list of (value, {part: M}); returns first value with crossings and the pairs"""
    TB, OB = S.tris(obst, oxf); res = None; base = None
    for v, xf in poses:
        TA, OA = S.tris(np.isin(S.part, mov) & S.near, xf); c = cross_pairs(TA, OA, TB, OB, S)
        if base is None: base = c
        if sum(c.values()): res = (v, c); break
    return {'label': label, 'atStart': fmt(base or {}), 'firstValue': None if res is None else round(float(res[0]), 2), 'firstPairs': None if res is None else fmt(res[1]),
            'clearToEnd': res is None, 'end': round(float(poses[-1][0]), 2)}
def refine(S, mov, obst, f, coarse, back, step, label, oxf=None):
    """0.1-step pass over the last clear interval of a coarse sweep (kept as is when it is blocked already at the start)"""
    if coarse['firstValue'] is None or coarse['atStart']: return coarse
    hi = coarse['firstValue']; vals = np.arange(hi - back, hi + step / 2, step); r = sweep(S, mov, obst, [(v, f(v)) for v in vals], label, oxf); r['coarse'] = {k: coarse[k] for k in ('label', 'firstValue', 'end')}; return r
def nearest(S, ma, xa, mb, k=4, reach=40.0):
    """closest pieces of mb to the posed set ma: [(part/piece, cm)] for pieces whose box is within reach"""
    TA, _ = S.tris(ma, xa); lo, hi = TA.reshape(-1, 3).min(0) - reach, TA.reshape(-1, 3).max(0) + reach; out = []
    for key in sorted(set(zip(S.part[mb], S.piece[mb]))):
        m = mb & (S.part == key[0]) & (S.piece == key[1]); TB, _ = S.tris(m); B = TB.reshape(-1, 3)
        if not ((B.max(0) >= lo).all() and (B.min(0) <= hi).all()): continue
        out.append(('/'.join(key), round(K.tri_dist(TA, TB), 2)))
    return sorted(out, key=lambda x: x[1])[:k]
def tdist(S, ma, xa, mb, xb=None):
    TA, _ = S.tris(ma, xa); TB, _ = S.tris(mb, xb); d = K.tri_dist(TA, TB); return None if d is None else round(d, 2)
def foot_margin(S, xf, mask, routes):
    R = L0['capsule']['radius']; boxes = []
    for f in np.flatnonzero(mask):
        P = S.pts[S.off[f]:S.off[f + 1]]
        if xf and S.part[f] in xf: M = np.asarray(xf[S.part[f]]); P = P @ M[:3, :3].T + M[:3, 3]
        if P[:, 2].min() < 178.0: boxes.append((P[:, :2].min(0), P[:, :2].max(0), S.piece[f]))
    out = {}
    for rid in routes:
        p = np.array(L0['routes'][rid]['points'], float)[:, :2]; Sx = np.concatenate([a + (b - a) * np.linspace(0, 1, max(2, int(np.linalg.norm(b - a)) + 1))[:, None] for a, b in zip(p, p[1:])]); best = (1e9, None)
        for lo, hi, pc in boxes:
            d = float(np.linalg.norm(np.maximum(np.maximum(lo - Sx, Sx - hi), 0), axis=1).min())
            if d < best[0]: best = (d, pc)
        out[rid] = {'nearest': best[1], 'axisCm': round(best[0], 1), 'marginCm': round(best[0] - R, 1)}
    return out
def box_gap(lo1, hi1, lo2, hi2): return round(float(np.linalg.norm(np.maximum(np.maximum(np.asarray(lo1) - hi2, np.asarray(lo2) - hi1), 0))), 2)
def bbox(S, mask, xf):
    T, _ = S.tris(mask, xf); return T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0)
R = {'note': 'CPU author checks on the layout pieces (cm, UE left-handed). Crossings = an edge passing through a face; coplanar touching is not counted.'}
SN = K.Pieces(j(W, 'now', 'data', 'pieces.npz')); SN.near = near_mask(SN)
seat_pieces = ('helm_jump_mount_plate', 'helm_jump_mount_hood')
def seat_contacts(S):
    T1, O1 = S.tris(S.near & np.isin(S.piece, seat_pieces)); T2, O2 = S.tris(S.near & ((S.piece == 'helm_side_locker') | np.char.startswith(S.piece, 'hl_'))); return fmt(cross_pairs(T1, O1, T2, O2, S))
R['seatContacts'] = {'now': seat_contacts(SN)}
routes = list(L0['routes'].keys())
R['routes'] = {'now_locker': foot_margin(SN, None, SN.piece == 'helm_side_locker', routes)}
seat_boxes = [b for b in COL['moving'] if b['mechanism'] == 'helm_jump_seat']
for V in ('A', 'B'):
    S = K.Pieces(j(W, V, 'data', 'pieces.npz')); S.near = near_mask(S); new = S.new; rv = {}
    mov = [DP, SP, AMP] if V == 'A' else [BP, BMP]; movm = np.isin(S.part, mov)
    TA, OA = S.tris(new & ~movm); TB, OB = S.tris(S.near & ~(new & ~movm) & ~movm)
    rv['staticNewVsCabin'] = fmt(cross_pairs(TA, OA, TB, OB, S))
    rv['staticNewVsNew'] = fmt(cross_pairs(*S.tris(new & ~movm), *S.tris(new & ~movm), S))
    TA, OA = S.tris(movm); TB, OB = S.tris(S.near & ~movm); rv['movingClosedVsRest'] = fmt(cross_pairs(TA, OA, TB, OB, S))
    rv['seatContacts'] = seat_contacts(S)
    obst_static = S.near & ~movm
    if V == 'A':
        tab = S.piece == 'hl_a_door_stop_tab'
        f = lambda d: {DP: rz(d)}
        coarse = sweep(S, [DP], obst_static, [(d, f(d)) for d in np.arange(0, 181, 1.0)], 'door 0..180 deg, stop tab fitted')
        coarse = refine(S, [DP], obst_static, f, coarse, 1.0, 0.1, 'door, 0.1 deg over the last clear degree')
        rv['doorSweep'] = coarse
        S2 = S; keep = S.near.copy(); S.near = keep & ~tab
        nt = sweep(S, [DP], obst_static, [(d, f(d)) for d in np.arange(0, 181, 1.0)], 'door 0..180 deg with the stop tab removed (what the door meets without its stop)'); S.near = keep
        rv['doorSweepNoStop'] = nt
        sl = lambda t: {DP: rz(95.0), SP: tr(0, t), AMP: tr(0, t / 2)}
        obst_sled = S.near & ~np.isin(S.part, [SP, AMP])
        ss = sweep(S, [SP, AMP], obst_sled, [(t, sl(t)) for t in np.arange(0, 30.01, 0.5)], 'sled 0..30 cm (+y), mid rail half, door at 95 deg', {DP: rz(95.0)})
        ss = refine(S, [SP, AMP], obst_sled, sl, ss, 0.5, 0.05, 'sled, 0.05 cm over the last clear step', {DP: rz(95.0)})
        rv['sledSweep'] = ss
        FULL = {DP: rz(95.0), SP: tr(0, 25.0), AMP: tr(0, 12.5)}
        outside = S.near & ~S.new & (S.piece != 'helm_side_locker') & (S.piece != 'deck')
        rv['clearanceFullOpen'] = {'doorNearestCabin': nearest(S, S.part == DP, FULL, outside), 'doorToHelmConsole': tdist(S, S.part == DP, FULL, np.char.startswith(S.piece, 'helm_console')),
                                   'sledToDoor': tdist(S, S.part == SP, FULL, S.part == DP, FULL), 'sledNearestCabin': nearest(S, np.isin(S.part, [SP, AMP]), FULL, outside),
                                   'doorToJumpSeatT0': tdist(S, S.part == DP, FULL, np.char.startswith(S.piece, 'helm_jump')), 'sledToJumpSeatT0': tdist(S, S.part == SP, FULL, np.char.startswith(S.piece, 'helm_jump'))}
        lo, hi = bbox(S, movm, FULL)
    else:
        bx = lambda t: {BP: tr(t, 0), BMP: tr(t / 2, 0)}
        bs = sweep(S, [BP, BMP], obst_static, [(t, bx(t)) for t in np.arange(0, 52.01, 0.5)], 'tool box 0..52 cm (+x), mid rail half')
        bs = refine(S, [BP, BMP], obst_static, bx, bs, 0.5, 0.05, 'tool box, 0.05 cm over the last clear step')
        rv['boxSweep'] = bs
        FULL = bx(46.0); outside = S.near & ~S.new & (S.piece != 'helm_side_locker') & (S.piece != 'deck')
        rv['clearanceFullOpen'] = {'boxNearestCabin': nearest(S, np.isin(S.part, [BP, BMP]), FULL, outside), 'boxToHelmConsole': tdist(S, S.part == BP, FULL, np.char.startswith(S.piece, 'helm_console')),
                                   'boxToJumpSeatT0': tdist(S, S.part == BP, FULL, np.char.startswith(S.piece, 'helm_jump'))}
        lo, hi = bbox(S, movm, FULL)
    rv['movingBoxFullOpen'] = [lo.round(2).tolist(), hi.round(2).tolist()]
    rv['jumpSeatStateBoxGap'] = {b['name']: {st: box_gap(lo, hi, b['states'][st]['min'], b['states'][st]['max']) for st in ('t0', 't1')} for b in seat_boxes}
    rv['routesClosed'] = foot_margin(S, None, S.new, routes); rv['routesFullOpen'] = foot_margin(S, FULL, S.new, routes)
    for tag in (V, V + '_open'):
        S3 = K.Pieces(j(W, tag, 'data', 'pieces.npz')); c2, cop = K.mesh_checks(S3); rv.setdefault('mesh', {})[tag] = {'minCross2': c2, 'coplanar': cop}
    R[V] = rv
# reach: shoulder points; finger points from layout.json
A_, B_ = LAY['A'], LAY['B']
FP = {'A_door_pocket': [(A_['pull']['x'][0] + A_['pull']['x'][1]) / 2, -412.0, (A_['pull']['z'][0] + A_['pull']['z'][1]) / 2],
      'A_sled_bar_closed': [1019.0, -414.7, 29.5], 'A_sled_bar_open': [1019.0, -389.7, 29.5],
      'B_end_pocket_closed': [1060.0, (B_['pull']['y'][0] + B_['pull']['y'][1]) / 2, (B_['pull']['z'][0] + B_['pull']['z'][1]) / 2]}
FP['B_end_pocket_open'] = [FP['B_end_pocket_closed'][0] + 46.0] + FP['B_end_pocket_closed'][1:]
SH = {'standing_beside_seat (1100,-370) shoulder 140': [1100.0, -370.0, 140.0], 'kneeling_in_front_of_A shoulder (1005,-380,90)': [1005.0, -380.0, 90.0],
      'crouching_fore_of_B shoulder (1088,-395,85)': [1088.0, -395.0, 85.0]}
R['reach'] = {'note': 'straight-line shoulder to finger point, cm; about 65..72 is a comfortable arm reach', 'fingerPoints': FP,
              'distances': {s: {k: round(float(np.linalg.norm(np.subtract(p, q))), 1) for k, p in FP.items()} for s, q in SH.items()}}
json.dump(R, open(OUT, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('HL_CHECK', json.dumps({V: {k: R[V][k] for k in ('doorSweep', 'doorSweepNoStop', 'sledSweep', 'boxSweep', 'clearanceFullOpen') if k in R[V]} for V in ('A', 'B')}, ensure_ascii=False)[:6000])
