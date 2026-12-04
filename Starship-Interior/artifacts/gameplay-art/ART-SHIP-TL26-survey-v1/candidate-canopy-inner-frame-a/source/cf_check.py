# TL26 canopy inner frame study (Claude): checks of A / B against the current ship (pieces_now = candidate-sample-exterior-a, isNew cleared).
#  joins     crossings between the new triangles and the ship, by piece (allowed: let into the nose cap liner); joins inside the version, by piece pair
#  clear     smallest distance from the new pieces to every other ship piece that is not a host (liner, nose cap liner, canopy reveals, glass)
#  glass     the new pieces never cross a canopy pane; glass hidden in the forward camera (r2-helm-forward, 1280 x 720) per pane
#  sight     pilot's 81 sampling-zone points with the seat swivelled 80 deg (staging-p0 rule; now 78 / 81), point by point
#  mesh      UE degenerate limit, coplanar overlap > 1 mm2 between a new triangle and any triangle of the ship
# Usage: python -B cf_check.py <staging-p0 dir> <work dir>
import sys, os, json, collections, time
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
import cf_ras
P0, WORK = sys.argv[1:3]
MECH = {m['id']: m for m in B.jl(os.path.join(P0, 'data', 'mechanisms.json'))['mechanisms']}; LAY = B.jl(os.path.join(P0, 'data', 'layout.json'))
grp = lambda S, o: S.part[o] + '/' + S.piece[o]
def box_sel(T, lo, hi, pad): return ((T.max(1) >= lo - pad) & (T.min(1) <= hi + pad)).all(1)
def cross_by(S, A, OA, T, OT):
    """crossings of each new piece against each ship piece (bbox-prefiltered)"""
    out = collections.Counter()
    for pc in sorted(set(S.piece[OA])):
        a = A[S.piece[OA] == pc]; m = box_sel(T, a.reshape(-1, 3).min(0), a.reshape(-1, 3).max(0), 1e-6)
        for g in sorted({grp(S, o) for o in OT[m]}):
            mm = m & np.array([grp(S, o) == g for o in OT]); n = 0
            for s0 in range(0, len(a), 600):
                ch = a[s0:s0 + 600]; k = box_sel(T[mm], ch.reshape(-1, 3).min(0), ch.reshape(-1, 3).max(0), 1e-6)
                if k.any(): n += B.crossings(ch, T[mm][k])
            if n: out[(pc, g)] += n
    return out
def dist_by(S, A, T, OT, pad=12.0):
    best = {}
    m = box_sel(T, A.reshape(-1, 3).min(0), A.reshape(-1, 3).max(0), pad)
    for g in sorted({grp(S, o) for o in OT[m]}):
        mm = m & np.array([grp(S, o) == g for o in OT]); d = B.tri_dist(A, T[mm]); best[g] = round(float(d), 2)
    return best
NOW = B.Pieces(os.path.join(WORK, 'data', 'pieces_now.npz'))
HOST = ('SM_TL26_Interior_Crew/liner', 'SM_TL26_Interior_Crew/nose_cap_liner', 'SM_TL26_Hull_Crew/reveal_canopy_port', 'SM_TL26_Hull_Crew/reveal_canopy_top', 'SM_TL26_Hull_Crew/reveal_canopy_starboard')
ALLOWED = {'SM_TL26_Interior_Crew/nose_cap_liner'}
REP = {'note': 'CPU preview checks; flags installed / unrealVerified / gpuVerified false; nothing exported', 'versions': {}}
v_now, b_now, tip_now = B.pilot_zone_sight(NOW, MECH, LAY)
REP['sightNow'] = {'visible': int(v_now.sum()), 'of': len(v_now), 'blockers': b_now, 'probeTipSeen': tip_now, 'eye': LAY['sight']['eye'], 'state': 'helm_seat t1 (80 deg), probe sample, port_cover t1'}
print('now sight', int(v_now.sum()), b_now, flush=True)
FWD = dict(E=[1012.0, -230.0, 120.0], T=[1400.0, -230.0, 130.0], hfov=76.0)
def glass_px(path):
    r = cf_ras.raster(path, FWD['E'], FWD['T'], FWD['hfov'], 1280, 720, keep_glass=True); FB = r['FB']; vis = FB >= 0; pc = np.where(vis, r['piece'][np.maximum(FB, 0)], '')
    return {k: int((pc == k).sum()) for k in ('pane_canopy_port', 'pane_canopy_top', 'pane_canopy_starboard', 'pane_observation')}, pc
g_now, pc_now = glass_px(os.path.join(WORK, 'data', 'pieces_now.npz')); REP['forwardGlassPxNow'] = g_now
for tag in ('A', 'B'):
    t0 = time.time(); S = B.Pieces(os.path.join(WORK, 'data', 'pieces_%s.npz' % tag)); R = {}
    A, OA = S.tris(S.new); T, OT = S.tris(~S.new)
    R['newFaces'] = int(S.new.sum()); R['newTris'] = int(len(A)); R['pieces'] = dict(collections.Counter(S.piece[S.new]))
    cr = cross_by(S, A, OA, T, OT); R['joinsWithShip'] = {'%s x %s' % k: v for k, v in sorted(cr.items())}
    R['unintendedJoins'] = {'%s x %s' % k: v for k, v in sorted(cr.items()) if k[1] not in ALLOWED}
    # joins inside the version (piece pairs)
    inner = collections.Counter(); pcs = sorted(set(S.piece[OA]))
    for i, p1 in enumerate(pcs):
        a = A[S.piece[OA] == p1]
        for p2 in pcs[i:]:
            b = A[S.piece[OA] == p2]
            if p1 == p2:
                continue
            m = box_sel(b, a.reshape(-1, 3).min(0), a.reshape(-1, 3).max(0), 1e-6)
            if m.any():
                n = B.crossings(a, b[m])
                if n: inner[(p1, p2)] += n
    R['joinsInside'] = {'%s x %s' % k: v for k, v in sorted(inner.items())}
    # clearance to non-host pieces
    keep = np.array([grp(S, o) not in HOST and not S.part[o].startswith('SM_TL26_Glass') for o in OT]); d = dist_by(S, A, T[keep], OT[keep], 15.0)
    R['nearestOtherPiecesCm'] = dict(sorted(d.items(), key=lambda kv: kv[1])[:8])
    # glass: no crossing with panes; forward camera glass pixels
    gm = np.array([S.part[o] == 'SM_TL26_Glass' for o in OT]); R['crossingsWithGlass'] = int(sum(B.crossings(A[s0:s0 + 600], T[gm]) for s0 in range(0, len(A), 600)))
    R['minDistToGlassCm'] = round(float(B.tri_dist(A, T[gm & box_sel(T, A.reshape(-1, 3).min(0), A.reshape(-1, 3).max(0), 5.0)])), 3)
    g, pc = glass_px(os.path.join(WORK, 'data', 'pieces_%s.npz' % tag)); R['forwardGlassPx'] = g; R['forwardGlassPxChange'] = {k: g[k] - g_now[k] for k in g}
    # sight
    v, b, tip = B.pilot_zone_sight(S, MECH, LAY); R['sight'] = {'visible': int(v.sum()), 'of': len(v), 'blockers': b, 'probeTipSeen': tip, 'samePointsAsNow': bool((v == v_now).all()), 'newlyBlocked': int((v_now & ~v).sum())}
    deg, ov = B.mesh_checks(S); R['minCross2'] = deg; R['ueDegenerateOk'] = deg >= 1e-8; R['coplanar'] = ov
    R['passed'] = bool(not R['unintendedJoins'] and R['crossingsWithGlass'] == 0 and R['sight']['newlyBlocked'] == 0 and R['ueDegenerateOk'] and not ov['pairsAbove1mm2'])
    R['seconds'] = round(time.time() - t0, 1); REP['versions'][tag] = R
    print(tag, json.dumps({k: R[k] for k in ('newTris', 'unintendedJoins', 'crossingsWithGlass', 'minDistToGlassCm', 'forwardGlassPxChange', 'sight', 'minCross2', 'passed')}), flush=True)
    print('  joins', R['joinsWithShip'], '| inside', R['joinsInside'], '| near', R['nearestOtherPiecesCm'], '| coplanar', ov, flush=True)
REP['allPassed'] = all(v['passed'] for v in REP['versions'].values())
json.dump(REP, open(os.path.join(WORK, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float)
print('CF_CHECK allPassed', REP['allPassed'])
