# TL26 mess table + galley study (Claude): checks of versions A and B.
#   static    new faces against the rest of the ship: no crossing except the intended mounts (carcass / foot plate into the deck)
#   internal  crossings between new pieces: only the intended joints (INTENDED)
#   routes    every route of the layout (capsule r 32, h 178): margin to the new pieces against the old ones
#   door      the duty door leaf runs in bulkhead_duty (x 686..694): nearest new point in x
#   bunks     nothing new aft of partition_rest (x 172.5): the bunks and their use space untouched
#   knees     the bench knee space under the table (x 445..555, y -412..-380, z 45..68.5) stays empty; thigh clearance under the table edge over the bench top
#   reach     counter / lip / table heights, cup and setting positions against the bench seat
#   box       new points outside the old collision boxes (mess_table / galley / galley_upper and the leg), farthest per piece
#   mesh      degenerate limit (UE drops |cross|^2 < 1e-8) and coplanar overlaps (> 1 mm^2 blocks)
# Usage: python ms_check.py <work dir (layout.json, A/, B/)> <base pieces.npz> <staging-p0 layout.json> <collision-proposal.json>
import sys, os, json
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W, BASE, P0L, COLL = sys.argv[1:5]; LAY = K.jl(os.path.join(W, 'layout.json')); L0 = K.jl(P0L); CB = K.jl(COLL)
PT = 'SM_TL26_Interior_Crew'
COMMON = [('galley_door', 'galley_carcass'), ('galley_pull', 'galley_carcass'), ('galley_top', 'galley_carcass'), ('galley_top', 'galley_top_lip_rnd'), ('galley_upper_door', 'galley_upper_body'),
          ('galley_upper_pull', 'galley_upper_body'), ('mess_foot_plate', 'mess_foot_bolt'), ('mess_foot_plate', 'mess_pedestal_rnd'), ('mess_pedestal_rnd', 'mess_spider'),
          ('mess_spider', 'mess_top_rnd'), ('mess_brace', 'mess_pedestal_rnd'), ('mess_brace', 'mess_spider')]
INTENDED = {'A': COMMON + [('galley_carcass', 'galley_carcass_mid'), ('galley_door', 'galley_carcass_mid'), ('galley_pull', 'galley_carcass_mid'), ('galley_top', 'galley_carcass_mid'),
                           ('galley_top', 'galley_well'), ('galley_well', 'galley_meal_tray_rnd'), ('galley_meal_divider', 'galley_meal_tray_rnd'), ('galley_cup_basket_rnd', 'galley_cup_arm'),
                           ('galley_cup_arm', 'galley_carcass'), ('galley_cup_rnd', 'galley_cup_basket_rnd'), ('galley_cup_rnd', 'galley_cup_lid_rnd'), ('mess_top_rnd', 'mess_place_mat')],
            'B': COMMON + [('galley_dock', 'galley_top'), ('galley_tray_rnd', 'galley_top'), ('galley_tray_bay_wall', 'galley_tray_rnd'), ('mess_dock', 'mess_top_rnd'),
                           ('galley_tray_clip', 'galley_tray_clip_post'), ('galley_tray_clip_post', 'galley_tray_rnd'), ('galley_tray_clip', 'galley_tray_rnd'), ('galley_tray_clip', 'galley_tray_bay_wall'),
                           ('galley_tray_clip_post', 'galley_tray_bay_wall')] +
                          [(a, 'galley_tray_rnd') for a in ('galley_cutlery_knife_handle', 'galley_cutlery_knife_blade', 'galley_cutlery_fork_handle', 'galley_cutlery_fork_neck', 'galley_cutlery_fork_tine',
                                                             'galley_cutlery_spoon_handle', 'galley_cutlery_spoon_bowl')] +
                          [('galley_cutlery_knife_handle', 'galley_cutlery_knife_blade'), ('galley_cutlery_fork_handle', 'galley_cutlery_fork_neck'), ('galley_cutlery_fork_neck', 'galley_cutlery_fork_tine'),
                           ('galley_cutlery_spoon_handle', 'galley_cutlery_spoon_bowl')]}
INTENDED_OLD = {('galley_carcass', 'deck'), ('galley_carcass_mid', 'deck'), ('mess_foot_plate', 'deck')}
OLDBOX = [b for b in CB['furniture'] if b['name'] in ('mess_table', 'galley', 'galley_upper')]
def near(T, lo, hi, pad=2.0): return T[np.all(T.max(1) >= lo - pad, 1) & np.all(T.min(1) <= hi + pad, 1)]
ROUTES = sorted(L0['routes']); L0 = dict(L0, routes={k: dict(v, points=[list(p)[:2] for p in v['points']]) for k, v in L0['routes'].items()})     # some routes carry z: plan only
R = {}
S0 = K.Pieces(BASE); S0.new = (S0.part == PT) & np.isin(S0.piece, ['mess_table', 'mess_table_leg', 'galley', 'galley_upper'])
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
    V = TN.reshape(-1, 3)
    r['door'] = {'newMaxX': round(float(V[:, 0].max()), 2), 'bulkheadDutyX': 686.0, 'clearCm': round(686.0 - float(V[:, 0].max()), 2)}
    r['bunks'] = {'newMinX': round(float(V[:, 0].min()), 2), 'partitionRestX': 172.5}
    kz = np.all((TN.max(1) >= [445, -412, 45]) & (TN.min(1) <= [555, -380, 68.5]), 1)
    KNEE = [S.piece[o] for o, k in zip(ON, kz) if k]
    # finer: a triangle's box can graze the knee box without its points being inside; sample the triangles
    inside = []
    for t, o in zip(TN[kz], ON[kz]):
        for u, v in ((0.2, 0.2), (0.6, 0.2), (0.2, 0.6), (0.33, 0.33), (0, 0), (1, 0), (0, 1)):
            p = t[0] + u * (t[1] - t[0]) + v * (t[2] - t[0])
            if np.all(p >= [445, -412, 45]) and np.all(p <= [555, -380, 68.5]): inside.append(S.piece[o]); break
    r['knees'] = {'box': {'min': [445, -412, 45], 'max': [555, -380, 68.5]}, 'piecesInside': sorted(set(inside)), 'thighClearanceCm': round(LAY['table']['edgeBottom'] - 45.0, 1), 'nowThighClearanceCm': 69.0 - 45.0}
    r['reach'] = {'counterTop': LAY['galley']['top'], 'lipTop': LAY['galley']['lip'], 'tableTop': LAY['table']['top'], 'upperCabinetBottom': LAY['galley']['upper']['z'][0]}
    if ver == 'A':
        c = LAY['A']['cup']['centre']; mat = LAY['A']['placeMat']; seat = (532.0, -429.0)
        r['reach'].update({'cupFromSeatCm': round(float(np.hypot(c[0] - seat[0], c[1] - seat[1])), 1), 'matCentreFromSeatCm': round(float(np.hypot((mat['x'][0] + mat['x'][1]) / 2 - seat[0], (mat['y'][0] + mat['y'][1]) / 2 - seat[1])), 1),
                           'cupGapToTableEndCm': round(c[0] - 5.0 - LAY['table']['x'][1], 1), 'seat': 'bench centre of the setting (532, -429)'})
    else:
        r['reach'].update({'trayRimTop': LAY['B']['tray']['rimTop'], 'trayOverhangOverDockCm': round(LAY['B']['tray']['overhangUnderside'] - LAY['B']['dockGalley']['top'], 2), 'fingerGapCm': LAY['B']['dockGalley']['fingerGapCm']})
    outside = {}
    for nm in names:
        P = grp[nm].reshape(-1, 3); d = np.full(len(P), 1e9)
        for b in OLDBOX: d = np.minimum(d, np.linalg.norm(np.maximum(np.maximum(np.array(b['min']) - P, P - np.array(b['max'])), 0), axis=1))
        if d.max() > 0.05: outside[nm] = round(float(d.max()), 1)
    r['box'] = outside
    mc, cop = K.mesh_checks(S); r['mesh'] = {'minCross2': mc, 'coplanar': cop, 'ok': mc >= 1e-8 and not cop.get('pairsAbove1mm2')}
    worst = min(v['marginToCapsuleCm'] for v in rm.values()); worst0 = min(v['marginToCapsuleCm'] for v in R['now']['routes'].values())
    r['ok'] = r['static']['ok'] and r['internal']['ok'] and r['mesh']['ok'] and worst >= min(worst0, 3.0) - 1e-6 and r['door']['clearCm'] >= 2 and r['bunks']['newMinX'] > 172.5 and not r['knees']['piecesInside']
    R[ver] = r
    print(ver, 'ok', r['ok'], 'routes', {k: v['marginToCapsuleCm'] for k, v in rm.items()}, 'door', r['door'], 'knees', r['knees']['piecesInside'], r['reach'])
    print(' static', {k: v for k, v in st.items()}); print(' internal bad', {k: v for k, v in it.items() if not v['intended']}); print(' mesh', r['mesh']); print(' box', outside)
R['allPassed'] = R['A']['ok'] and R['B']['ok']
json.dump(R, open(os.path.join(W, 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('ALL', R['allPassed'], 'now', {k: v['marginToCapsuleCm'] for k, v in R['now']['routes'].items()})
