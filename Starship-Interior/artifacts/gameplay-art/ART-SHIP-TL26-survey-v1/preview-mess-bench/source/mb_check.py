# TL26 mess bench study (Claude): checks of versions A and B.
#   static    new faces against the rest of the ship: only the intended mounts (A shell / cheeks into the deck, back pad and B wall plates 0.1 into the liner)
#   internal  crossings between new pieces: only the intended seats and joints (INTENDED)
#   routes    every route of the layout (capsule r 32, h 178): margin to the new pieces, no worse than min(now, 3)
#   measured  seat top / front from the cushion mesh, back pad face, pan / shell tops; ergonomics against the table (top 74, edge y -405, edge bottom 69.5)
#   thighs    x 445..555, y -412..-380, z 45.5..68.5 (over the seat top, under the table edge) holds no new piece
#   feet      the toe space in front of / under the seat holds no new piece: A x 445..555, y -418.5..-384, z 0.5..11.5; B the same x, y -445..-384, z 0.5..5.5
#   clear     new max z under the window sill (85); new max x short of the galley cup basket (588.8); nothing new aft of x 429
#   mesh      degenerate limit (UE drops |cross|^2 < 1e-8) and coplanar overlaps (> 1 mm^2 blocks)
# Usage: python mb_check.py <work dir (layout.json, A/, B/)> <base pieces.npz> <staging-p0 layout.json>
import sys, os, json
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W, BASE, P0L = sys.argv[1:4]; LAY = K.jl(os.path.join(W, 'layout.json')); L0 = K.jl(P0L)
PT = 'SM_TL26_Interior_Crew'
INTENDED = {'A': [('mess_bench_shell_rnd', 'mess_bench_shell_end'), ('mess_bench_cushion_rnd', 'mess_bench_shell_rnd'), ('mess_bench_back_rnd', 'mess_bench_cushion_rnd')],
            'B': [('mess_bench_cushion_rnd', 'mess_bench_pan_rnd'), ('mess_bench_back_rnd', 'mess_bench_cushion_rnd'), ('mess_bench_bracket', 'mess_bench_pan_rnd'),
                  ('mess_bench_bracket', 'mess_bench_wall_plate'), ('mess_bench_bolt_rnd', 'mess_bench_wall_plate')]}
INTENDED_OLD = {('mess_bench_shell_rnd', 'deck'), ('mess_bench_shell_end', 'deck'), ('mess_bench_back_rnd', 'liner'), ('mess_bench_wall_plate', 'liner')}
ROUTES = sorted(L0['routes']); L0 = dict(L0, routes={k: dict(v, points=[list(p)[:2] for p in v['points']]) for k, v in L0['routes'].items()})
def inbox(T, lo, hi):
    """pieces of triangles with a sample point inside the box"""
    lo, hi = np.array(lo, float), np.array(hi, float); m = np.all((T.max(1) >= lo) & (T.min(1) <= hi), 1); hit = np.zeros(len(T), bool)
    for u, v in ((0.2, 0.2), (0.6, 0.2), (0.2, 0.6), (0.33, 0.33), (0, 0), (1, 0), (0, 1), (0.5, 0), (0, 0.5), (0.5, 0.5)):
        P = T[:, 0] + u * (T[:, 1] - T[:, 0]) + v * (T[:, 2] - T[:, 0]); hit |= m & np.all((P >= lo) & (P <= hi), 1)
    return hit
R = {}
S0 = K.Pieces(BASE); S0.new = (S0.part == PT) & (S0.piece == 'mess_bench')
R['now'] = {'routes': K.route_margins(S0, L0, ROUTES, [PT])}
for ver in ('A', 'B'):
    S = K.Pieces(os.path.join(W, ver, 'data', 'pieces.npz')); new = S.new; TN, ON = S.tris(new); TO, OO = S.tris(~new); r = {}
    names = sorted(set(S.piece[new].tolist())); grp = {nm: TN[S.piece[ON] == nm] for nm in names}
    lo, hi = TN.reshape(-1, 3).min(0), TN.reshape(-1, 3).max(0); mN = np.all(TO.max(1) >= lo - 2, 1) & np.all(TO.min(1) <= hi + 2, 1); TOn = TO[mN]; OOn = OO[mN]
    st = {}
    for nm in names:
        g = grp[nm]; l2, h2 = g.reshape(-1, 3).min(0), g.reshape(-1, 3).max(0); m = np.all(TOn.max(1) >= l2 - 1, 1) & np.all(TOn.min(1) <= h2 + 1, 1)
        for op in sorted(set(S.piece[OOn[m]].tolist())):
            c = K.crossings(g, TOn[m][S.piece[OOn[m]] == op])
            if c: st['%s x %s' % (nm, op)] = {'crossings': c, 'intended': (nm, op) in INTENDED_OLD}
    r['static'] = {'pairs': st, 'ok': all(v['intended'] for v in st.values())}
    it = {}; IS = {tuple(sorted(p)) for p in INTENDED[ver]}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            c = K.crossings(grp[a], grp[b])
            if c: it['%s x %s' % (a, b)] = {'crossings': c, 'intended': tuple(sorted((a, b))) in IS}
    r['internal'] = {'pairs': it, 'ok': all(v['intended'] for v in it.values())}
    rm = K.route_margins(S, L0, ROUTES, [PT]); r['routes'] = rm
    V = TN.reshape(-1, 3); cu = grp['mess_bench_cushion_rnd'].reshape(-1, 3); mid = cu[(cu[:, 0] > 432.4) & (cu[:, 0] < 567.6)]          # full sections (end rounding excluded)
    bk = grp['mess_bench_back_rnd'].reshape(-1, 3); bkm = bk[(bk[:, 0] > 433.0) & (bk[:, 0] < 567.0)]
    sec = bk[np.abs(bk[:, 0] - 433.1) < 0.01]; sec = np.unique(sec.round(6), axis=0); wy = np.interp(sec[:, 2], LAY['wall']['z'], LAY['wall']['y']); fr = sec[sec[:, 1] - wy > 2.5]; fr = fr[np.argsort(fr[:, 2])]
    def face_at(z): return float(np.interp(z, fr[:, 2], fr[:, 1]))                   # front of the full section of the pad
    meas = {'cushionTopMax': round(float(mid[:, 2].max()), 2), 'cushionFrontY': round(float(mid[:, 1].max()), 2), 'cushionTopAtRearZ': round(float(mid[mid[:, 1] < -450][:, 2].max()), 2),
            'backPadFaceY': {'z50': round(face_at(50.0), 2), 'z75': round(face_at(75.0), 2)}, 'backPadTop': round(float(bk[:, 2].max()), 2), 'newMaxZ': round(float(V[:, 2].max()), 2)}
    meas['seatDepthAtZ50Cm'] = round(meas['cushionFrontY'] - meas['backPadFaceY']['z50'], 1); meas['tableTopAboveSeatCm'] = round(74.0 - meas['cushionTopMax'], 2)
    meas['thighClearanceCm'] = round(69.5 - meas['cushionTopMax'], 2); meas['seatFrontBehindTableEdgeCm'] = round(-405.0 - meas['cushionFrontY'], 2)
    meas['backPadToTableEdgeCm'] = {k: round(-405.0 - v, 1) for k, v in meas['backPadFaceY'].items()}
    r['measured'] = meas
    th = inbox(TN, [445, -412, 45.5], [555, -380, 68.5]); r['thighs'] = {'box': [[445, -412, 45.5], [555, -380, 68.5]], 'piecesInside': sorted(set(S.piece[ON[th]].tolist()))}
    fb = ([445, -418.5, 0.5], [555, -384, 11.5]) if ver == 'A' else ([445, -445, 0.5], [555, -384, 5.5])
    ft = inbox(TN, *fb); r['feet'] = {'box': [fb[0], fb[1]], 'piecesInside': sorted(set(S.piece[ON[ft]].tolist())), 'oldPiecesInside': sorted(set(S.piece[OO[inbox(TO, *fb)]].tolist()))}
    r['clear'] = {'newMaxZ': round(float(V[:, 2].max()), 2), 'sill': 85.0, 'newMaxX': round(float(V[:, 0].max()), 2), 'cupBasketMinX': 588.8, 'newMinX': round(float(V[:, 0].min()), 2)}
    mc, cop = K.mesh_checks(S); r['mesh'] = {'minCross2': mc, 'coplanar': cop, 'ok': mc >= 1e-8 and not cop.get('pairsAbove1mm2')}
    worst = min(v['marginToCapsuleCm'] for v in rm.values()); worst0 = min(v['marginToCapsuleCm'] for v in R['now']['routes'].values())
    r['ok'] = (r['static']['ok'] and r['internal']['ok'] and r['mesh']['ok'] and worst >= min(worst0, 3.0) - 1e-6 and not r['thighs']['piecesInside'] and not r['feet']['piecesInside']
               and r['clear']['newMaxZ'] < 85.0 and r['clear']['newMaxX'] < 588.8 and r['clear']['newMinX'] > 429.0)
    R[ver] = r
    print(ver, 'ok', r['ok'], 'routes', {k: v['marginToCapsuleCm'] for k, v in rm.items()}, 'thighs', r['thighs']['piecesInside'], 'feet', r['feet'], 'clear', r['clear'])
    print(' measured', meas); print(' static', st); print(' internal', {k: (v['crossings'], v['intended']) for k, v in it.items()}); print(' mesh', r['mesh'])
R['allPassed'] = R['A']['ok'] and R['B']['ok']
json.dump(R, open(os.path.join(W, 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('ALL', R['allPassed'], 'now', {k: v['marginToCapsuleCm'] for k, v in R['now']['routes'].items()})
