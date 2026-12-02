# TL26 rest cabin bunk study (Claude): checks of versions A and B.
#   static    new faces against the rest of the ship: no crossing except the intended mounts (ladder foot bracket into the base end, frame posts 0.3 into the deck)
#   internal  crossings between new pieces: only the intended joints (listed in INTENDED)
#   route     R3 (rest cabin -> watch console) capsule margin to the new pieces, against the old bunks
#   use       lower bunk sit-up height (rays up from the lower mattress top over its aisle half), upper headroom, the aisle line of the bunks (nothing new past
#             the old y -362 except named details), tread heights / depth / rise, grab heights over the upper mattress, the free space above each tread
#   box       new points against the old collision boxes of the bunks (bunk_lower_base / bunk_lower / bunk_upper); per-element boxes proposed for what lies outside
#   mesh      degenerate limit (UE drops |cross|^2 < 1e-8) and coplanar overlaps (> 1 mm^2 blocks)
# Usage: python r3_check.py <work dir (layout.json, A/, B/)> <base pieces.npz> <staging-p0 layout.json> <collision-proposal.json>
import sys, os, json, collections
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W, BASE, P0L, COLL = sys.argv[1:5]; LAY = K.jl(os.path.join(W, 'layout.json')); L0 = K.jl(P0L); CB = K.jl(COLL)
PT = 'SM_TL26_Interior_Crew'
INTENDED = {'A': [('bunk_upper_deck', 'bunk_upper_fascia'), ('bunk_upper_deck', 'bunk_upper_beam_root'), ('bunk_upper_beam', 'bunk_upper_beam_root'), ('bunk_upper_beam', 'bunk_upper_deck'),
                  ('bunk_upper_beam', 'bunk_upper_fascia'), ('bunk_upper_beam', 'bunk_upper_beam_end'), ('bunk_ladder_stile', 'bunk_ladder_foot_bracket'), ('bunk_ladder_stile', 'bunk_ladder_head_bracket'),
                  ('bunk_ladder_head_bracket', 'bunk_upper_deck'), ('bunk_ladder_stile', 'bunk_ladder_tread'), ('bunk_ladder_grab_rnd', 'bunk_ladder_stile'), ('bunk_ladder_grab_rnd', 'bunk_upper_fascia'), ('bunk_ladder_grab_rnd', 'bunk_ladder_head_bracket'), ('bunk_ladder_head_bracket', 'bunk_upper_fascia'),
                  ('bunk_lower_mattress_rnd', 'bunk_lower_pillow_rnd'), ('bunk_upper_mattress_rnd', 'bunk_upper_pillow_rnd')],
            'B': [('bunk_frame_post', 'bunk_frame_rail'), ('bunk_frame_post', 'bunk_frame_tread'), ('bunk_frame_post', 'bunk_upper_side_beam'), ('bunk_frame_post', 'bunk_upper_deck'),
                  ('bunk_frame_rail', 'bunk_upper_deck'), ('bunk_upper_side_beam', 'bunk_upper_deck'), ('bunk_upper_guard', 'bunk_upper_side_beam'), ('bunk_upper_guard', 'bunk_upper_deck'),
                  ('bunk_upper_guard', 'bunk_frame_post'), ('bunk_upper_guard', 'bunk_upper_guard'), ('bunk_frame_rail', 'bunk_upper_side_beam'),
                  ('bunk_lower_mattress_rnd', 'bunk_lower_pillow_rnd'), ('bunk_upper_mattress_rnd', 'bunk_upper_pillow_rnd')]}
INTENDED_OLD = {('bunk_ladder_foot_bracket', 'bunk_lower_base'), ('bunk_frame_post', 'deck')}
def near(T, lo, hi, pad=2.0): return T[np.all(T.max(1) >= lo - pad, 1) & np.all(T.min(1) <= hi + pad, 1)]
def first_hit(T, o, d):
    t, k = K.ray_first(np.asarray(o, float), np.asarray(d, float), T); return t, k
R = {}
for ver in ('A', 'B'):
    S = K.Pieces(os.path.join(W, ver, 'data', 'pieces.npz')); new = S.new; TN, ON = S.tris(new); TO, OO = S.tris(~new); r = {}
    names = sorted(set(S.piece[new].tolist())); grp = {nm: TN[S.piece[ON] == nm] for nm in names}
    lo, hi = TN.reshape(-1, 3).min(0), TN.reshape(-1, 3).max(0); TOn = near(TO, lo, hi); OOn = OO[np.all(TO.max(1) >= lo - 2, 1) & np.all(TO.min(1) <= hi + 2, 1)]
    # static
    st = {}
    for nm in names:
        g = grp[nm]; l2, h2 = g.reshape(-1, 3).min(0), g.reshape(-1, 3).max(0); m = np.all(TOn.max(1) >= l2 - 1, 1) & np.all(TOn.min(1) <= h2 + 1, 1)
        for op in sorted(set(S.piece[OOn[m]].tolist())):
            c = K.crossings(g, TOn[m][S.piece[OOn[m]] == op])
            if c: st['%s x %s' % (nm, op)] = {'crossings': c, 'intended': (nm, op) in INTENDED_OLD}
    r['static'] = {'pairs': st, 'ok': all(v['intended'] for v in st.values())}
    # internal
    it = {}; IS = {tuple(sorted(p)) for p in INTENDED[ver]}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            c = K.crossings(grp[a], grp[b])
            if c: it['%s x %s' % (a, b)] = {'crossings': c, 'intended': tuple(sorted((a, b))) in IS}
    r['internal'] = {'pairs': it, 'ok': all(v['intended'] for v in it.values())}
    # route
    r['route'] = K.route_margins(S, L0, ['R3_rest_to_watch'], [PT])['R3_rest_to_watch']
    # use: lower sit-up height and upper headroom (rays up), measured to anything of the ship
    BED = ('blanket', 'pillow'); TA, OA = S.tris(~np.isin(S.part, ['SM_TL26_Glass']) & ~np.array([any(b in p for b in BED) for p in S.piece]))      # bedding is soft: not a head stop
    def ups(lay_m, y0, y1):
        z1, ya = lay_m['z'][1], lay_m['aisleY']; out = []
        for x in np.arange(lay_m['x'][0] + 12, lay_m['x'][1] - 11, 4.0):
            for y in np.arange(y0, y1 + 0.01, 3.0):
                o = (x, y, z1 + 2.5); m = np.all(TA.max(1)[:, :2] >= np.array([x, y]) - 0.1, 1) & np.all(TA.min(1)[:, :2] <= np.array([x, y]) + 0.1, 1) & (TA.max(1)[:, 2] > o[2])
                t, k = first_hit(TA[m], o, (0, 0, 1.0)); out.append((x, y, None if t is None else round(t + 2.5, 1), None if t is None else S.piece[OA[m][k]]))
        return out
    lm, um = LAY[ver]['lowerMattress'], LAY[ver]['upperMattress']
    lo_up = ups(lm, -394.0, lm['aisleY'] - 4.0); up_up = ups(um, -400.0, um['aisleY'] - 4.0)
    hv = np.array([v[2] for v in lo_up], float); hu = np.array([v[2] for v in up_up], float)
    r['use'] = {'lowerSitUpCm': {'rays': len(hv), 'min': float(np.nanmin(hv)), 'median': float(np.nanmedian(hv)), 'atLeast85': round(float(np.mean(hv >= 85)), 3),
                                 'lowest': collections.Counter(v[3] for v in lo_up if v[2] is not None and v[2] < 85).most_common(4)},
                'upperHeadroomCm': {'rays': len(hu), 'min': float(np.nanmin(hu)), 'median': float(np.nanmedian(hu)), 'over': collections.Counter(v[3] for v in up_up).most_common(3)}}
    # aisle line: new points past the old bunk front (y -362)
    past = collections.defaultdict(float)
    for f in np.flatnonzero(new):
        Q = S.pts[S.off[f]:S.off[f + 1]]
        if Q[:, 1].max() > -362.0 + 1e-6: past[S.piece[f]] = max(past[S.piece[f]], round(float(Q[:, 1].max() + 362.0), 2))
    r['use']['pastOldFrontCm'] = dict(past)
    # treads: free space above each tread centre (ray up) and the rise sequence deck -> treads -> upper mattress top
    trd = [f for f in np.flatnonzero(new) if 'tread' in S.piece[f]]; tops = list(LAY[ver]['treads']['topZ'])
    free = []
    for zt in tops:
        Q = np.concatenate([S.pts[S.off[f]:S.off[f + 1]] for f in trd if abs(S.pts[S.off[f]:S.off[f + 1]][:, 2].max() - zt) < 1e-6]); c = (Q.min(0) + Q.max(0)) / 2
        for dy in (-8.0, 0.0, 8.0):
            o = (c[0], c[1] + dy, zt + 0.2); m = np.all(TA.max(1)[:, :2] >= np.array(o[:2]) - 0.1, 1) & np.all(TA.min(1)[:, :2] <= np.array(o[:2]) + 0.1, 1) & (TA.max(1)[:, 2] > o[2]); t, k = first_hit(TA[m], o, (0, 0, 1.0))
            free.append({'treadTop': zt, 'at': [round(o[0], 1), round(o[1], 1)], 'freeAboveCm': None if t is None else round(t, 1), 'hit': None if t is None else S.piece[OA[m][k]]})
    seq = [0.0] + tops + [um['z'][1]]
    r['use']['treads'] = {'tops': tops, 'risesCm': [round(b - a, 1) for a, b in zip(seq, seq[1:])], 'freeAbove': free}
    grab = [f for f in np.flatnonzero(new) if S.zone[f] == 'rail' and 'tread' not in S.piece[f]]
    if grab:
        Q = np.concatenate([S.pts[S.off[f]:S.off[f + 1]] for f in grab]); r['use']['handhold'] = {'pieces': sorted(set(S.piece[grab].tolist())), 'zOverUpperTopCm': [round(float(Q[:, 2].min() - um['z'][1]), 1), round(float(Q[:, 2].max() - um['z'][1]), 1)],
                                                                                              'x': [round(float(Q[:, 0].min()), 1), round(float(Q[:, 0].max()), 1)], 'y': [round(float(Q[:, 1].min()), 1), round(float(Q[:, 1].max()), 1)]}
    # box: old bunk collision boxes
    BX = [b for g in ('decks', 'bulkheads', 'furniture', 'hull') for b in CB[g] if b['name'] in ('bunk_lower_base', 'bunk_lower', 'bunk_upper')]; assert len(BX) == 3, BX
    outside = collections.defaultdict(lambda: [np.full(3, 1e9), np.full(3, -1e9), 0.0])
    for f in np.flatnonzero(new):
        for p in S.pts[S.off[f]:S.off[f + 1]]:
            if not any(np.all(p >= np.array(b['min']) - 1e-6) and np.all(p <= np.array(b['max']) + 1e-6) for b in BX):
                o = outside[S.piece[f]]; o[0] = np.minimum(o[0], p); o[1] = np.maximum(o[1], p); o[2] = max(o[2], min(float(np.linalg.norm(np.maximum(np.maximum(np.array(b['min']) - p, p - np.array(b['max'])), 0))) for b in BX))
    r['box'] = {'oldBoxes': [{'name': b['name'], 'min': b['min'], 'max': b['max']} for b in BX], 'outside': {k: {'min': v[0].round(2).tolist(), 'max': v[1].round(2).tolist(), 'farthestOutsideCm': round(v[2], 1)} for k, v in outside.items()}}
    mc, cop = K.mesh_checks(S); r['mesh'] = {'minCross2': mc, 'coplanar': cop, 'ok': mc >= 1e-8 and not cop.get('pairsAbove1mm2')}
    r['ok'] = r['static']['ok'] and r['internal']['ok'] and r['mesh']['ok'] and r['route']['marginToCapsuleCm'] >= 3
    R[ver] = r; print(ver, 'ok', r['ok'], json.dumps({k: r[k] for k in ('route', 'use')}, default=str)[:1800]); print(' static', st); print(' internal bad', {k: v for k, v in it.items() if not v['intended']}); print(' mesh', r['mesh']); print(' box out', {k: v['farthestOutsideCm'] for k, v in r['box']['outside'].items()})
# now: the old bunks on the same measures
S0 = K.Pieces(BASE); S0.new = (S0.part == PT) & np.isin(S0.piece, ['bunk_lower_base', 'bunk_lower', 'bunk_upper']); R['now'] = {'route': K.route_margins(S0, L0, ['R3_rest_to_watch'], [PT])['R3_rest_to_watch'], 'lowerSitUpCm': round(128.0 - 45.0, 1)}
R['allPassed'] = R['A']['ok'] and R['B']['ok']
json.dump(R, open(os.path.join(W, 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o)); print('ALL', R['allPassed'], 'now', R['now'])
