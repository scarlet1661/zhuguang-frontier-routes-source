# TL26 duty watch seat study (Claude): checks of the A / B seats against the current ship (now = candidate-duty-console-b pieces).
#   static    new faces against the rest of the ship: crossings per pair; intended only where a floor part is let into the deck (ANCHOR x 'deck')
#   internal  crossings between new pieces: only the intended joints (INTENDED)
#   envelope  every new vertex inside the old seat + back boxes x 496..544, y -238..-182, z -0.6..104
#   routes    every route of the layout (capsule r 32): margin to the seat pieces, no worse than now (or >= 3); R1_analyst and R3 end behind the seat at (520, -278)
#   sight     seated eye (520, -206, 118) -> samples over the window pane and the kept screen face: blocked rays must not exceed now
#   knee      no new face in the seated knee / thigh box x 498..542, y -182..-140, z 46..64
#   seat      cushion top at the front edge and at the back (seated eye height follows the cushion), back face y at z 60 / 90 along x 520
#   mesh      degenerate limit (UE drops |cross|^2 < 1e-8) and coplanar overlaps (> 1 mm^2 blocks)
# Usage: python -B ws_check.py <work dir> <now pieces.npz> <staging-p0 dir>
import sys, os, json
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
import ws_kit as DK
W, NOW, P0 = sys.argv[1:4]; L0 = K.jl(os.path.join(P0, 'data', 'layout.json'))
ROUTES = sorted(L0['routes']); L0r = dict(L0, routes={k: dict(v, points=[list(p)[:2] for p in v['points']]) for k, v in L0['routes'].items()})
IC = 'SM_TL26_Interior_Crew'; OLD = ['duty_seat', 'duty_seat_back']
ANCHOR = {'duty_seat_base_rnd', 'duty_seat_foot'}; ANCHOR_HOST = {'deck'}
IA = ['shell cushion_rnd', 'shell mount', 'mount collar_rnd', 'collar_rnd column_rnd', 'base_rnd column_rnd', 'base_rnd bolt_rnd',
      'frame_rnd leg_rnd', 'cross_rnd frame_rnd', 'frame_rnd socket_rnd', 'leg_rnd socket_rnd', 'foot socket_rnd', 'bolt_rnd foot', 'clip frame_rnd', 'board clip', 'board cushion_rnd',
      'board frame_rnd', 'back_board frame_rnd', 'back_board back_pad_rnd', 'clamp frame_rnd', 'back_board clamp']
INTENDED = {tuple(sorted(('duty_seat_' + a, 'duty_seat_' + b))) for a, b in (p.split() for p in IA)}
ENV = (np.array([496.0, -238.0, -0.6]), np.array([544.0, -182.0, 104.0]))
r2 = lambda v: None if v is None else round(float(v), 2)
def near(T, lo, hi, pad): return np.all(T.max(1) >= lo - pad, 1) & np.all(T.min(1) <= hi + pad, 1)
def top_at(S, mask, x, y):
    """highest hit of a vertical ray at (x, y) on the masked faces"""
    T, _ = S.tris(mask); t = DK.ray_hits(np.array([x, y, 200.0]), np.array([[0.0, 0.0, -1.0]]), T, tmax=300.0)[0]; return None if not np.isfinite(t) else 200.0 - t
def face_y(S, mask, z):
    T, _ = S.tris(mask); t = DK.ray_hits(np.array([520.0, -150.0, z]), np.array([[0.0, -1.0, 0.0]]), T, tmax=200.0)[0]; return None if not np.isfinite(t) else -150.0 - t
def seat_metrics(S, mask):
    return {'cushionTopFront': r2(top_at(S, mask, 520.0, -188.0)), 'cushionTopRear': r2(top_at(S, mask, 520.0, -214.0)), 'backFaceY_z60': r2(face_y(S, mask, 60.0)), 'backFaceY_z90': r2(face_y(S, mask, 90.0))}
R = {}
S0 = K.Pieces(NOW); PC0 = S0.piece.astype(str); S0.new = (S0.part.astype(str) == IC) & np.isin(PC0, OLD)
R['now'] = {'routes': {k: r2(v['marginToCapsuleCm']) for k, v in K.route_margins(S0, L0r, ROUTES, [IC]).items()}, 'sight': DK.sight(S0), 'seat': seat_metrics(S0, S0.new)}
print('now', R['now'], flush=True)
for tag in ('WSA', 'WSB'):
    S = K.Pieces(os.path.join(W, tag, 'data', 'pieces.npz')); pc = S.piece.astype(str); new = S.new; TN, ON = S.tris(new); TO, OO = S.tris(~new); r = {}
    names = sorted(set(pc[new].tolist())); grp = {nm: TN[pc[ON] == nm] for nm in names}
    lo, hi = TN.reshape(-1, 3).min(0), TN.reshape(-1, 3).max(0); mN = near(TO, lo, hi, 2.0); TOn = TO[mN]; OOn = OO[mN]; st = {}
    for nm in names:
        gg = grp[nm]; m = near(TOn, gg.reshape(-1, 3).min(0), gg.reshape(-1, 3).max(0), 1.0)
        for op in sorted(set(pc[OOn[m]].tolist())):
            c = K.crossings(gg, TOn[m][pc[OOn[m]] == op])
            if c: st['%s x %s' % (nm, op)] = {'crossings': c, 'intended': nm in ANCHOR and op in ANCHOR_HOST}
    r['static'] = {'pairs': st, 'ok': all(v['intended'] for v in st.values())}
    it = {}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            c = K.crossings(grp[a], grp[b])
            if c: it['%s x %s' % (a, b)] = {'crossings': c, 'intended': tuple(sorted((a, b))) in INTENDED}
    r['internal'] = {'pairs': it, 'ok': all(v['intended'] for v in it.values())}
    V = TN.reshape(-1, 3); out = ~np.all((V >= ENV[0] - 1e-6) & (V <= ENV[1] + 1e-6), 1)
    r['envelope'] = {'min': V.min(0).round(2).tolist(), 'max': V.max(0).round(2).tolist(), 'verticesOutside': int(out.sum()), 'ok': not out.any()}
    rm = {k: r2(v['marginToCapsuleCm']) for k, v in K.route_margins(S, L0r, ROUTES, [IC]).items()}
    r['routes'] = rm; r['routesOk'] = all(rm[k] >= min(R['now']['routes'][k], 3.0) - 1e-6 for k in rm)
    sg = DK.sight(S); r['sight'] = sg; r['sightOk'] = all(sg[k]['blocked'] <= R['now']['sight'][k]['blocked'] for k in sg) and all(sg[k]['rays'] == R['now']['sight'][k]['rays'] for k in sg)
    kb = np.any(np.all((TN >= np.array([498.0, -182.0, 46.0])) & (TN <= np.array([542.0, -140.0, 64.0])), 2), 1)
    r['knee'] = {'newTrianglesWithAVertexInKneeBox': int(kb.sum()), 'ok': not kb.any()}
    r['seat'] = seat_metrics(S, new)
    mc, cop = K.mesh_checks(S); r['mesh'] = {'minCross2': mc, 'coplanar': cop, 'ok': mc >= 1e-8 and not cop.get('pairsAbove1mm2')}
    r['ok'] = r['static']['ok'] and r['internal']['ok'] and r['envelope']['ok'] and r['routesOk'] and r['sightOk'] and r['knee']['ok'] and r['mesh']['ok']
    R[tag] = r
    print(tag, 'ok', r['ok'], 'env', r['envelope'], 'routes', {k: v for k, v in rm.items() if v < 120}, 'sight', sg, r['knee'], r['seat'],
          '\n static not intended', {k: v['crossings'] for k, v in st.items() if not v['intended']}, '\n static intended', {k: v['crossings'] for k, v in st.items() if v['intended']},
          '\n internal not intended', {k: v['crossings'] for k, v in it.items() if not v['intended']}, '\n mesh', r['mesh'], flush=True)
R['allPassed'] = all(R[t]['ok'] for t in ('WSA', 'WSB'))
json.dump(R, open(os.path.join(W, 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('ALL', R['allPassed'])
