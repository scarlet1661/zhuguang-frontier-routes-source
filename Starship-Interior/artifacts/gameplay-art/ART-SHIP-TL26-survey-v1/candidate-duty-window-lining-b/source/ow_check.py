# TL26 duty observation-window lining study (Claude): checks of the A / B linings against the current ship (now = candidate-duty-seat-b pieces).
#   static     new faces against the rest of the ship: crossings per pair (none intended)
#   internal   crossings between new pieces: only screw / fastener heads let 0.1 into what they hold (INTENDED)
#   console    nearest distance from the new faces to every console / screen-mount piece (duty_*), and to the seat; must be > 0.3 (no new contact with the console or the screen bracket)
#   opening    clear glass opening: pane samples every 0.25 cm (x 440..600, glass s 36.55..190.06) looked at back along the opening depth: covered area by the new faces, rays cast on the real meshes
#   sight      seated eye (520, -206, 118) -> samples over the pane and the kept screen face (ws_kit.sight): blocked rays must not exceed now
#   routes     every route of the layout (capsule r 32): margin to Interior_Crew no worse than now (or >= 3)
#   mesh       degenerate limit (UE drops |cross|^2 < 1e-8) and coplanar overlaps (> 1 mm^2 blocks)
# Usage: python -B ow_check.py <work dir> <now pieces.npz> <staging-p0 dir>
import sys, os, json
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
import ws_kit as DK
W_, NOW, P0 = sys.argv[1:4]; L0 = K.jl(os.path.join(P0, 'data', 'layout.json'))
ROUTES = sorted(L0['routes']); L0r = dict(L0, routes={k: dict(v, points=[list(p)[:2] for p in v['points']]) for k, v in L0['routes'].items()})
IC = 'SM_TL26_Interior_Crew'
INTENDED = {('ow_a_screw_rnd', 'ow_a_strut_pad'), ('ow_b_bar_rnd', 'ow_b_screw_rnd'), ('ow_b_corner', 'ow_b_screw_rnd'), ('ow_b_panel', 'ow_b_qturn_rnd')}
LV = np.array([[-93.39, 0.0], [-80.68, 34.27], [-74.0, 85.0], [-80.68, 135.73], [-100.26, 183.0], [-115.03, 205.0]])
GV = np.array([[-73.92, 32.46], [-67.0, 85.0], [-73.92, 137.54], [-94.2, 186.5]])
SK = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(LV, axis=0), axis=1))]; DV = GV - LV[1:5]; KINK = SK[1:5]
def Wv(x, s, h):
    y, z = np.interp(s, SK, LV[:, 0]), np.interp(s, SK, LV[:, 1]); dy, dz = np.interp(s, KINK, DV[:, 0]) / 7.0, np.interp(s, KINK, DV[:, 1]) / 7.0
    return np.stack([x, y + h * dy, z + h * dz], -1)
r2 = lambda v: None if v is None else round(float(v), 2)
def near(T, lo, hi, pad): return np.all(T.max(1) >= lo - pad, 1) & np.all(T.min(1) <= hi + pad, 1)
def opening(S, mask):
    """pane points every STEP cm in (x, s) on the glass (h = 6.999), each looked at from h = -3 (in front of the liner) along the opening depth: covered if a masked face is hit"""
    STEP = 0.25; xs = np.arange(440.0 + STEP / 2, 600.0, STEP); ss = np.arange(SK[1] + STEP / 2, SK[4], STEP)
    # only a band 9 cm wide round the edge can be touched by a lining that stays outside the reveal: test that band, count the rest as clear
    X, Sg = np.meshgrid(xs, ss); band = (X < 449) | (X > 591) | (Sg < SK[1] + 9) | (Sg > SK[4] - 9); X, Sg = X[band], Sg[band]
    T, _ = S.tris(mask); T = T[near(T, np.array([430.0, -125.0, 20.0]), np.array([610.0, -55.0, 200.0]), 1.0)]
    O = Wv(X, Sg, -3.0); E = Wv(X, Sg, 6.999); covered = np.zeros(len(X), bool)
    # rays differ per sample (origin and direction): cast them one origin at a time in vectorised chunks of triangles
    v0, e1, e2 = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    for i in range(len(X)):
        d = E[i] - O[i]; p = np.cross(d, e2); det = np.einsum('tk,tk->t', p, e1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
        tv = O[i] - v0; u = np.einsum('tk,tk->t', tv, p) * inv; q = np.cross(tv, e1); v = (q @ d) * inv; t = np.einsum('tk,tk->t', q, e2) * inv
        covered[i] = np.any(ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 0) & (t < 1))
    a = STEP * STEP; tot = len(xs) * len(ss) * a
    xc, sc = X[covered], Sg[covered]
    side = {'sill': float(((sc < SK[1] + 9) & (xc > 449) & (xc < 591)).sum() * a / 142.0), 'head': float(((sc > SK[4] - 9) & (xc > 449) & (xc < 591)).sum() * a / 142.0),
            'jamb_aft': float(((xc < 449) & (sc > SK[1] + 9) & (sc < SK[4] - 9)).sum() * a / (SK[4] - SK[1] - 18)), 'jamb_fore': float(((xc > 591) & (sc > SK[1] + 9) & (sc < SK[4] - 9)).sum() * a / (SK[4] - SK[1] - 18))}
    corners = float(covered.sum() * a - (side['sill'] + side['head']) * 142.0 - (side['jamb_aft'] + side['jamb_fore']) * (SK[4] - SK[1] - 18))
    return {'paneAreaCm2': round(tot, 1), 'coveredCm2': round(float(covered.sum() * a), 1), 'coveredPct': round(float(covered.sum() * a / tot * 100), 3),
            'meanEdgeCoverCm': {k: round(v, 3) for k, v in side.items()}, 'coveredInCornersCm2': round(corners, 1), 'stepCm': STEP}
R = {}
S0 = K.Pieces(NOW); S0.new = np.zeros(len(S0.n), bool)                  # now has no lining faces: route margins of 'now' are 'no new piece'
R['now'] = {'routes': {k: r2(v['marginToCapsuleCm']) for k, v in K.route_margins(S0, L0r, ROUTES, [IC]).items()}, 'sight': DK.sight(S0)}
print('now', R['now']['sight'], flush=True)
for tag in ('OWA', 'OWB'):
    S = K.Pieces(os.path.join(W_, tag, 'data', 'pieces.npz')); pc = S.piece.astype(str); new = S.new; TN, ON = S.tris(new); TO, OO = S.tris(~new); r = {}
    names = sorted(set(pc[new].tolist())); grp = {nm: TN[pc[ON] == nm] for nm in names}
    lo, hi = TN.reshape(-1, 3).min(0), TN.reshape(-1, 3).max(0); mN = near(TO, lo, hi, 2.0); TOn = TO[mN]; OOn = OO[mN]; st = {}
    for nm in names:
        gg = grp[nm]; m = near(TOn, gg.reshape(-1, 3).min(0), gg.reshape(-1, 3).max(0), 1.0)
        for op in sorted(set(pc[OOn[m]].tolist())):
            c = K.crossings(gg, TOn[m][pc[OOn[m]] == op])
            if c: st['%s x %s' % (nm, op)] = c
    r['static'] = {'pairs': st, 'ok': not st}
    it = {}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            c = K.crossings(grp[a], grp[b])
            if c: it['%s x %s' % (a, b)] = {'crossings': c, 'intended': tuple(sorted((a, b))) in INTENDED}
    r['internal'] = {'pairs': it, 'ok': all(v['intended'] for v in it.values())}
    cons = {}
    for op in sorted(set(pc[OOn].tolist())):
        if not (op.startswith('duty_')): continue
        Tb = TOn[pc[OOn] == op]; dmin = min(float(K.tri_dist(grp[nm], Tb)) for nm in names); cons[op] = round(dmin, 2)
    r['console'] = {'minDistCm': dict(sorted(cons.items(), key=lambda kv: kv[1])[:12]), 'ok': all(v > 0.3 for v in cons.values())}
    r['opening'] = opening(S, new)
    sg = DK.sight(S); r['sight'] = sg; r['sightOk'] = all(sg[k]['blocked'] <= R['now']['sight'][k]['blocked'] for k in sg) and all(sg[k]['rays'] == R['now']['sight'][k]['rays'] for k in sg)
    rm = {k: r2(v['marginToCapsuleCm']) for k, v in K.route_margins(S, L0r, ROUTES, [IC]).items()}
    r['routes'] = rm; r['routesOk'] = all(rm[k] >= min(R['now']['routes'][k], 3.0) - 1e-6 for k in rm)
    mc, cop = K.mesh_checks(S); r['mesh'] = {'minCross2': mc, 'coplanar': cop, 'ok': mc >= 1e-8 and not cop.get('pairsAbove1mm2')}
    r['ok'] = r['static']['ok'] and r['internal']['ok'] and r['console']['ok'] and r['sightOk'] and r['routesOk'] and r['mesh']['ok']
    R[tag] = r
    print(tag, 'ok', r['ok'], '\n static', st, '\n internal', it, '\n console', r['console'], '\n opening', r['opening'], '\n sight', sg, '\n routes', {k: v for k, v in rm.items() if v < 120}, '\n mesh', r['mesh'], flush=True)
R['allPassed'] = all(R[t]['ok'] for t in ('OWA', 'OWB'))
json.dump(R, open(os.path.join(W_, 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('ALL', R['allPassed'])
