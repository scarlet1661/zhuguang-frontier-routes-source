# TL26 lobby lockers study (Claude): checks of versions A and B.
#   static    new faces against the rest of the ship: only the intended seats (end panels / top 0.1 into the liner, end panels / kick 0.5 into the deck)
#   internal  crossings between new pieces: only the intended joints (INTENDED)
#   routes    every route of the layout (capsule r 32, h 178): margin to the new pieces, no worse than min(now, 3)
#   footprint below z 148 the new pieces stay inside the old box in plan (x 190..320, y >= wall, y <= -402); the top lip (z >= 148) may stand 0.2 proud
#   aisle     nothing new aft of x 190 (the 17.5 cm gap to partition_rest and the rest door stay as they are); new max y
#   wall      top panel back and end panel backs reach the liner (gap <= 0); old box gaps for comparison
#   measured  toe recess, pull slots, niche and bag numbers from the meshes
#   mesh      degenerate limit (UE drops |cross|^2 < 1e-8) and coplanar overlaps (> 1 mm^2 blocks)
# Usage: python ll_check.py <work dir (layout.json, A/, B/)> <base pieces.npz> <staging-p0 layout.json>
import sys, os, json
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W, BASE, P0L = sys.argv[1:4]; LAY = K.jl(os.path.join(W, 'layout.json')); L0 = K.jl(P0L)
PT = 'SM_TL26_Interior_Crew'
J = [('lobby_lockers_end', 'lobby_lockers_top_rnd'), ('lobby_lockers_end', 'lobby_lockers_bottom'), ('lobby_lockers_end', 'lobby_lockers_kick'), ('lobby_lockers_bottom', 'lobby_lockers_kick'),
     ('lobby_lockers_door', 'lobby_lockers_pull_fold'), ('lobby_lockers_pull_backer', 'lobby_lockers_pull_fold')]
INTENDED = {'A': J, 'B': J + [('lobby_lockers_end', 'lobby_lockers_niche_floor'), ('lobby_lockers_divider', 'lobby_lockers_niche_floor'), ('lobby_lockers_niche_floor', 'lobby_lockers_niche_lip_rnd'),
                              ('lobby_duty_bag_rnd', 'lobby_lockers_niche_floor'), ('lobby_duty_bag_loop', 'lobby_duty_bag_rnd')]}
INTENDED_OLD = {('lobby_lockers_end', 'liner'), ('lobby_lockers_end', 'deck'), ('lobby_lockers_top_rnd', 'liner'), ('lobby_lockers_kick', 'deck')}
ROUTES = sorted(L0['routes']); L0 = dict(L0, routes={k: dict(v, points=[list(p)[:2] for p in v['points']]) for k, v in L0['routes'].items()})
wall = lambda z: float(np.interp(z, LAY['wall']['z'], LAY['wall']['y']))
R = {}
S0 = K.Pieces(BASE); S0.new = (S0.part == PT) & (S0.piece == 'lobby_lockers')
R['now'] = {'routes': K.route_margins(S0, L0, ROUTES, [PT]), 'backGapToWallMaxCm': LAY['now']['backGapToWallMaxCm'], 'topGapToWallCm': LAY['now']['topGapToWallCm']}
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
    V = TN.reshape(-1, 3); low = V[V[:, 2] < 148.0 - 1e-6]; up = V[V[:, 2] >= 148.0 - 1e-6]
    wl = np.array([wall(z) for z in low[:, 2]])
    r['footprint'] = {'belowTop': {'x': [round(float(low[:, 0].min()), 3), round(float(low[:, 0].max()), 3)], 'maxY': round(float(low[:, 1].max()), 3), 'minBehindWallCm': round(float((wl - low[:, 1]).max()), 3)},
                      'top': {'x': [round(float(up[:, 0].min()), 3), round(float(up[:, 0].max()), 3)], 'maxY': round(float(up[:, 1].max()), 3), 'maxZ': round(float(up[:, 2].max()), 3)},
                      'deckPlan': {'x': [round(float(V[V[:, 2] < 1][:, 0].min()), 3), round(float(V[V[:, 2] < 1][:, 0].max()), 3)], 'maxY': round(float(V[V[:, 2] < 1][:, 1].max()), 3)}}
    fp = r['footprint']; r['footprint']['ok'] = (fp['belowTop']['x'][0] >= 190.0 - 1e-6 and fp['belowTop']['x'][1] <= 320.0 + 1e-6 and fp['belowTop']['maxY'] <= -402.0 + 1e-6 and fp['belowTop']['minBehindWallCm'] <= 0.11
                                                 and fp['top']['x'][0] >= 189.8 - 1e-6 and fp['top']['x'][1] <= 320.2 + 1e-6 and fp['top']['maxY'] <= -401.8 + 1e-6)
    tp = grp['lobby_lockers_top_rnd'].reshape(-1, 3); tb = tp[tp[:, 1] < -430]; ed = grp['lobby_lockers_end'].reshape(-1, 3); eb = ed[ed[:, 1] < -430]
    r['wall'] = {'topBackGapCm': round(max(float(p[1] - wall(p[2])) for p in tb if 148 - 1e-6 <= p[2] <= 150.5 + 1e-6), 3), 'endBackGapMaxCm': round(max(float(p[1] - wall(p[2])) for p in eb), 3),
                 'nowTopGapCm': LAY['now']['topGapToWallCm'], 'nowBackGapMaxCm': LAY['now']['backGapToWallMaxCm']}
    kk = grp['lobby_lockers_kick'].reshape(-1, 3); bt = grp['lobby_lockers_bottom'].reshape(-1, 3)
    meas = {'toeRecessDepthCm': round(-402.0 - float(kk[:, 1].max()), 2), 'toeRecessHeightCm': round(float(bt[:, 2].min()), 2), 'topZ': round(float(tp[:, 2].max()), 2)}
    dr = grp['lobby_lockers_door'].reshape(-1, 3); meas['doorFrontY'] = round(float(dr[:, 1].max()), 3); meas['doors'] = LAY[ver]['doors']
    pf = grp['lobby_lockers_pull_fold'].reshape(-1, 3); pb = grp['lobby_lockers_pull_backer'].reshape(-1, 3)
    meas['pullFoldFrontY'] = round(float(pf[:, 1].max()), 3); meas['pullSlotDepthToBackerCm'] = round(-402.0 - float(pb[:, 1].max()), 2)
    if ver == 'B':
        bg = grp['lobby_duty_bag_rnd'].reshape(-1, 3); lp = grp['lobby_duty_bag_loop'].reshape(-1, 3); lip = grp['lobby_lockers_niche_lip_rnd'].reshape(-1, 3)
        dv = grp['lobby_lockers_divider'].reshape(-1, 3); dv0 = dv[dv[:, 0] < 240]
        meas['niche'] = {'clearWidthCm': round(float(dv0[:, 0].min()) - 192.0, 2), 'clearHeightCm': round(148.0 - float(lip[:, 2].max()), 2), 'floorZ': 95.0, 'lipTop': round(float(lip[:, 2].max()), 2),
                         'bag': {'x': [round(float(bg[:, 0].min()), 2), round(float(bg[:, 0].max()), 2)], 'y': [round(float(bg[:, 1].min()), 2), round(float(bg[:, 1].max()), 2)], 'z': [round(float(bg[:, 2].min()), 2), round(float(bg[:, 2].max()), 2)]},
                         'loopFrontY': round(float(lp[:, 1].max()), 2), 'loopZ': [round(float(lp[:, 2].min()), 2), round(float(lp[:, 2].max()), 2)]}
        n = meas['niche']; n['liftOverLipCm'] = round(n['lipTop'] - n['bag']['z'][0], 2); n['headroomCm'] = round(148.0 - n['bag']['z'][1], 2); n['sideClearCm'] = [round(n['bag']['x'][0] - 192.0, 2), round(float(dv0[:, 0].min()) - n['bag']['x'][1], 2)]
        n['bagOutOk'] = n['headroomCm'] > n['liftOverLipCm'] + 2.0 and min(n['sideClearCm']) > 2.0 and n['loopFrontY'] <= -402.0
    r['measured'] = meas
    r['aisle'] = {'newMinX': round(float(V[:, 0].min()), 3), 'partitionFaceX': 172.5, 'newMaxY': round(float(V[:, 1].max()), 3)}
    mc, cop = K.mesh_checks(S); r['mesh'] = {'minCross2': mc, 'coplanar': cop, 'ok': mc >= 1e-8 and not cop.get('pairsAbove1mm2')}
    worst = min(v['marginToCapsuleCm'] for v in rm.values()); worst0 = min(v['marginToCapsuleCm'] for v in R['now']['routes'].values())
    r['ok'] = (r['static']['ok'] and r['internal']['ok'] and r['mesh']['ok'] and worst >= min(worst0, 3.0) - 1e-6 and fp['ok'] and r['aisle']['newMinX'] >= 189.8 - 1e-6
               and r['wall']['topBackGapCm'] <= 0.0 and r['wall']['endBackGapMaxCm'] <= 0.0 and (ver == 'A' or meas['niche']['bagOutOk']))
    R[ver] = r
    print(ver, 'ok', r['ok'], 'routes', {k: v['marginToCapsuleCm'] for k, v in rm.items()}, 'footprint', fp, 'wall', r['wall'], 'aisle', r['aisle'])
    print(' measured', {k: v for k, v in meas.items() if k != 'doors'}); print(' static', st); print(' internal', {k: (v['crossings'], v['intended']) for k, v in it.items()}); print(' mesh', r['mesh'])
R['allPassed'] = R['A']['ok'] and R['B']['ok']
json.dump(R, open(os.path.join(W, 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('ALL', R['allPassed'], 'now', {k: v['marginToCapsuleCm'] for k, v in R['now']['routes'].items()})
