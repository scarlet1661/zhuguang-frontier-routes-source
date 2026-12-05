# TL26 roof covers study (Claude): checks of versions A / B against the current ship (candidate-drive-radiators-a assembly).
#  joins     every crossing between a new triangle and an existing piece, grouped; only the Hull_Crew skin let-ins are allowed
#  envelope  bounds of the new pieces against the old roof unit envelopes (drive x -575..-465, aft x -865..-775, both y -314..-226, tops 28 / 26 cm over the crown)
#            and the height of every new piece over the local skin (ray down on to the shell)
#  near      distance of the new pieces to the radiators, nozzles, thrusters and anything else within 60 cm (named)
#  sight     pilot's sampling-zone points (count kept point by point)
#  mesh      UE degenerate limit, coplanar overlap > 1 mm2 between a new triangle and any triangle of the ship
# Usage: python rc_check.py <staging-p0 dir> <work dir> [tags, default A,B]
import sys, os, json, math, collections, time
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
P0, WORK = sys.argv[1:3]
jl = B.jl
MECH = {m['id']: m for m in jl(os.path.join(P0, 'data', 'mechanisms.json'))['mechanisms']}
LAY = jl(os.path.join(P0, 'data', 'layout.json'))
LO = jl(os.path.join(WORK, 'data', 'layout.json'))
HC = 'SM_TL26_Hull_Crew'; YC, ZC = -270.0, 85.0
grp = lambda S, o: S.part[o] + '/' + S.piece[o]
NOW = B.Pieces(os.path.join(WORK, 'data', 'pieces_now.npz'))
def box_sel(T, lo, hi, pad): return ((T.max(1) >= lo - pad) & (T.min(1) <= hi + pad)).all(1)
def dist_local(A, Bt, pad=40.0):
    if not len(A) or not len(Bt): return None
    m = box_sel(Bt, A.reshape(-1, 3).min(0), A.reshape(-1, 3).max(0), pad)
    if not m.any(): return 1e9
    B2 = Bt[m]; m2 = box_sel(A, B2.reshape(-1, 3).min(0), B2.reshape(-1, 3).max(0), pad); A2 = A[m2]; best = 1e9
    for s0 in range(0, len(A2), 1500):
        ch = A2[s0:s0 + 1500]; mm = box_sel(B2, ch.reshape(-1, 3).min(0), ch.reshape(-1, 3).max(0), min(best, pad))
        if mm.any():
            d = B.tri_dist(ch, B2[mm]); best = min(best, d)
            if best == 0.0: return 0.0
    return best
def cross_local(A, Bt):
    n = 0
    for s0 in range(0, len(A), 1500):
        ch = A[s0:s0 + 1500]; mm = box_sel(Bt, ch.reshape(-1, 3).min(0), ch.reshape(-1, 3).max(0), 1e-6)
        if mm.any(): n += B.crossings(ch, Bt[mm])
    return n
# the old roof units of the base, for the envelope compare
OLD = {}
for nm in ('roof_unit_drive', 'roof_unit_aft'):
    T, _ = NOW.tris((NOW.part == HC) & np.isin(NOW.piece, (nm, nm + '_lid'))); P = T.reshape(-1, 3)
    OLD[nm] = {'x': [float(P[:, 0].min()), float(P[:, 0].max())], 'y': [float(P[:, 1].min()), float(P[:, 1].max())], 'zTop': float(P[:, 2].max())}
HULL, _ = NOW.tris((NOW.part == HC) & (NOW.piece == 'shell')); HULLc = HULL[(HULL[:, :, 2].min(1) > ZC + 60) & (HULL[:, :, 0].max(1) > -1100) & (HULL[:, :, 0].min(1) < -380)]
def skin(x, y):
    t, i = B.ray_first(np.array([x, y, 600.0]), np.array([0.0, 0.0, -1.0]), HULLc); return 600.0 - t if t is not None else None
for nm in OLD: OLD[nm]['topOverCrown'] = round(OLD[nm]['zTop'] - skin((OLD[nm]['x'][0] + OLD[nm]['x'][1]) / 2, YC), 2)
REP = {'note': 'CPU preview checks (Blender Cycles frames); flags installed / unrealVerified / gpuVerified false', 'stagingP0': os.path.basename(P0), 'base': LO['base'], 'oldUnits': OLD, 'versions': {}}
v_now, b_now, tip_now = B.pilot_zone_sight(NOW, MECH, LAY)
REP['pilotSightNow'] = {'visible': int(v_now.sum()), 'of': len(v_now), 'blockers': b_now, 'probeTipSeen': tip_now}
print('now sight', int(v_now.sum()), b_now, tip_now, 'old units', OLD, flush=True)
TAGS = sys.argv[3].split(',') if len(sys.argv) > 3 else ['A', 'B']
for tag in TAGS:
    t0 = time.time(); C = B.Pieces(os.path.join(WORK, 'data', 'pieces_%s.npz' % tag)); TN, ON = C.tris(C.new); TE, OE = C.tris(~C.new)
    out = collections.OrderedDict(); out['newTriangles'] = int(len(TN)); out['pieces'] = dict(collections.Counter(C.piece[ON]))
    near = box_sel(TE, TN.reshape(-1, 3).min(0), TN.reshape(-1, 3).max(0), 1.0); groups = collections.Counter()
    for g in sorted({grp(C, o) for o in OE[near]}):
        m = near & np.array([grp(C, o) == g for o in OE]); c = cross_local(TN, TE[m])
        if c:
            groups[g] = {pcn: cross_local(TN[C.piece[ON] == pcn], TE[m]) for pcn in sorted(set(C.piece[ON]))}; groups[g] = {k: v for k, v in groups[g].items() if v}
    out['crossingsWithExisting'] = dict(groups); print(tag, 'joins', dict(groups), round(time.time() - t0, 1), flush=True)
    # ---- envelope: bounds of the new pieces, height over the local skin per piece (max over its vertices), bottoms (min let-in / gap over the skin)
    env = {}; PN = TN.reshape(-1, 3)
    for pcn in sorted(set(C.piece[ON])):
        P = TN[C.piece[ON] == pcn].reshape(-1, 3); h = np.array([p[2] - skin(p[0], p[1]) for p in P[np.lexsort(P.T)][::max(1, len(P) // 400)]])
        env[pcn] = {'x': [round(float(P[:, 0].min()), 1), round(float(P[:, 0].max()), 1)], 'y': [round(float(P[:, 1].min()), 1), round(float(P[:, 1].max()), 1)], 'overSkin': [round(float(h.min()), 2), round(float(h.max()), 2)]}
    allx = [round(float(PN[:, 0].min()), 1), round(float(PN[:, 0].max()), 1)]; ally = [round(float(PN[:, 1].min()), 1), round(float(PN[:, 1].max()), 1)]
    hs = np.array([p[2] - skin(p[0], p[1]) for p in PN[::max(1, len(PN) // 1500)]])
    out['envelope'] = {'x': allx, 'y': ally, 'maxOverSkin': round(float(hs.max()), 2), 'minOverSkin': round(float(hs.min()), 2), 'withinOldY': bool(ally[0] >= OLD['roof_unit_drive']['y'][0] - 3.1 and ally[1] <= OLD['roof_unit_drive']['y'][1] + 3.1),
                       'oldTopsOverCrown': {k: v['topOverCrown'] for k, v in OLD.items()}, 'pieces': env}
    print(tag, 'envelope', allx, ally, 'over skin', out['envelope']['minOverSkin'], out['envelope']['maxOverSkin'], round(time.time() - t0, 1), flush=True)
    # ---- distances to the neighbours
    nb = {}
    for g in sorted({grp(C, o) for o in OE[box_sel(TE, TN.reshape(-1, 3).min(0), TN.reshape(-1, 3).max(0), 60.0)]}):
        if g == HC + '/shell': continue
        m = np.array([grp(C, o) == g for o in OE]); d = dist_local(TN, TE[m], 60.0)
        if d is not None and d < 60: nb[g] = round(float(d), 2)
    out['neighboursWithin60Cm'] = nb; print(tag, 'near', nb, round(time.time() - t0, 1), flush=True)
    # radiators / nozzles untouched: every rad_a_* / nozzle / thruster piece of the base is present corner for corner
    keep_names = [p for p in set(NOW.piece) if p.startswith('rad_a_') or 'nozzle' in p or 'thruster' in p]
    T0, _ = NOW.tris(np.isin(NOW.piece, keep_names)); T1, _ = C.tris(np.isin(C.piece, keep_names) & ~C.new)
    out['radiatorsNozzlesUnchanged'] = bool(len(T0) == len(T1) and np.allclose(np.sort(T0.reshape(-1, 3), axis=0), np.sort(T1.reshape(-1, 3), axis=0)))
    # ---- sight
    v1, b1, tip1 = B.pilot_zone_sight(C, MECH, LAY); out['pilotSight'] = {'visible': int(v1.sum()), 'lostAgainstNow': int((v_now & ~v1).sum()), 'blockers': b1, 'probeTipSeen': tip1}
    # ---- mesh
    keep = C.new | np.isin(np.arange(len(C.n)), OE[box_sel(TE, TN.reshape(-1, 3).min(0), TN.reshape(-1, 3).max(0), 1.0)])
    class Sub: pass
    S2 = Sub(); idx = np.flatnonzero(keep); S2.n = C.n[idx]; S2.off = np.r_[0, np.cumsum(S2.n)]; S2.pts = np.concatenate([C.pts[C.off[f]:C.off[f + 1]] for f in idx]); S2.part = C.part[idx]; S2.piece = C.piece[idx]; S2.new = C.new[idx]
    S2.tris = lambda mask, xf=None, S2=S2: B.Pieces.tris(S2, mask, xf)
    mc, cop = B.mesh_checks(S2); out['minCross2Cm4New'] = mc; out['coplanar'] = cop
    print(tag, 'sight', out['pilotSight'], 'mesh', mc, cop, round(time.time() - t0, 1), flush=True)
    REP['versions'][tag] = out
ALLOW = {HC + '/shell'}
WHY = {HC + '/shell': 'plinths / deck let 0.3 cm into the facetted crown; hinge knuckles and skirts sit over the skin - intended joins'}
verdict = {}
for tag in TAGS:
    o = REP['versions'][tag]; bad = [g for g in o['crossingsWithExisting'] if g not in ALLOW]
    ok = (not bad) and not o['coplanar']['pairsAbove1mm2'] and o['pilotSight']['lostAgainstNow'] == 0 and o['envelope']['maxOverSkin'] <= 12.0 and o['envelope']['withinOldY'] and o['radiatorsNozzlesUnchanged'] and o['minCross2Cm4New'] > 1e-8
    verdict[tag] = {'pass': bool(ok), 'unexpectedJoins': bad, 'allowedJoins': {g: WHY[g] for g in o['crossingsWithExisting'] if g in ALLOW}}
REP['verdict'] = verdict
json.dump(REP, open(os.path.join(WORK, 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float)
print('VERDICT', json.dumps(verdict))
