# TL26 drive radiator study (Claude): checks of versions A / B against the current ship (candidate-probe-latch-b assembly).
#  joins     every crossing between a new triangle and an existing piece, grouped; only the hull skin let-ins are allowed
#  outline   bounds of the new port radiator against the current panel outline (x -940..-330, z 23..147, outboard face y) and the 14 cm hull offset
#  near      distance of the new pieces to the thrusters, roof units, nozzles and the landing gear (anything within 60 cm named)
#  sight     pilot's sampling-zone points (count kept point by point)
#  mesh      UE degenerate limit, coplanar overlap > 1 mm2 between a new triangle and any triangle of the ship
# Usage: python rd_check.py <staging-p0 dir> <work dir> [tags, default A,B]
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
HC = 'SM_TL26_Hull_Crew'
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
# current panel outline (port): the slab radiator_port of the base assembly
TR, OR_ = NOW.tris((NOW.part == HC) & (NOW.piece == 'radiator_port')); PR = TR.reshape(-1, 3)
OUT_NOW = {'x': [float(PR[:, 0].min()), float(PR[:, 0].max())], 'z': [float(PR[:, 2].min()), float(PR[:, 2].max())], 'yOuterAtX940': float(PR[np.abs(PR[:, 0] + 940) < 0.5][:, 1].min()), 'yOuterAtX330': float(PR[np.abs(PR[:, 0] + 330) < 0.5][:, 1].min())}
REP = {'note': 'CPU preview checks (Blender Cycles frames); flags installed / unrealVerified / gpuVerified false', 'stagingP0': os.path.basename(P0), 'base': LO['base'], 'outlineNow': OUT_NOW, 'versions': {}}
v_now, b_now, tip_now = B.pilot_zone_sight(NOW, MECH, LAY)
REP['pilotSightNow'] = {'visible': int(v_now.sum()), 'of': len(v_now), 'blockers': b_now, 'probeTipSeen': tip_now}
print('now sight', int(v_now.sum()), b_now, tip_now, 'outline', OUT_NOW, flush=True)
NEAR_PARTS = ['SM_TL26_LandingGear', 'SM_TL26_Gear', 'SM_TL26_Hull_Sample', 'SM_TL26_ServicePlatform', 'SM_TL26_Neck']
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
    # ---- outline: the port panel pieces (sheet / fins / folds / channels / header / spine / collars) against the current slab
    panel_names = [p for p in set(C.piece[ON]) if p.endswith('_port') and any(s in p for s in ('sheet', 'fold', 'channel', 'header', 'fin', 'spine', 'collar'))]
    TPn = TN[np.isin(C.piece[ON], panel_names)].reshape(-1, 3)
    along = lambda P: np.array([np.interp(P[:, 0], [-940.0, -330.0], [OUT_NOW['yOuterAtX940'], OUT_NOW['yOuterAtX330']])])[0]
    proud = along(TPn) - TPn[:, 1]                         # + = outboard of the current outer face
    out['outlinePort'] = {'x': [round(float(TPn[:, 0].min()), 2), round(float(TPn[:, 0].max()), 2)], 'z': [round(float(TPn[:, 2].min()), 2), round(float(TPn[:, 2].max()), 2)],
                          'maxProudOfCurrentOuterFaceCm': round(float(proud.max()), 2), 'maxInboardOfCurrentOuterFaceCm': round(float(-proud.min()), 2), 'pieces': sorted(panel_names)}
    # hull offset of the panel inner plane: distance from the hull skin triangles to the sheet / fin inner face at the three stations
    hull = TE[np.array([grp(C, o) == HC + '/shell' for o in OE])]
    yin = LO['outline']['portInnerFaceY']; off_ = []
    for xs in LO['stations']['x']:                                                      # a point of the panel inner plane (y interpolated from the current slab) at each station, z 85
        p = np.array([xs, np.interp(xs, [-940.0, -330.0], yin), 85.0]); off_.append(round(float(dist_local(np.array([[p, p + [0.01, 0, 0], p + [0, 0, 0.01]]]), hull, 40.0)), 2))
    out['outlinePort']['innerPlaneToHullCm'] = off_
    print(tag, 'outline', out['outlinePort'], round(time.time() - t0, 1), flush=True)
    # ---- distances to the neighbours
    nb = {}
    for g in sorted({grp(C, o) for o in OE[box_sel(TE, TN.reshape(-1, 3).min(0), TN.reshape(-1, 3).max(0), 60.0)]}):
        if g == HC + '/shell': continue
        m = np.array([grp(C, o) == g for o in OE]); d = dist_local(TN, TE[m], 60.0)
        if d is not None and d < 60: nb[g] = round(float(d), 2)
    out['neighboursWithin60Cm'] = nb; print(tag, 'near', nb, round(time.time() - t0, 1), flush=True)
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
WHY = {HC + '/shell': 'feet let 1.2 cm into the facetted drive-section skin; struts / legs / feed pipes let 1.0 cm in; bellows collars sit on the skin (facets deviate up to 0.65 cm) - intended joins'}
verdict = {}
for tag in TAGS:
    o = REP['versions'][tag]; bad = [g for g in o['crossingsWithExisting'] if g not in ALLOW]
    ok = (not bad) and not o['coplanar']['pairsAbove1mm2'] and o['pilotSight']['lostAgainstNow'] == 0 and o['outlinePort']['maxProudOfCurrentOuterFaceCm'] <= 3.0 and o['minCross2Cm4New'] > 1e-8
    verdict[tag] = {'pass': bool(ok), 'unexpectedJoins': bad, 'allowedJoins': {g: WHY[g] for g in o['crossingsWithExisting'] if g in ALLOW}}
REP['verdict'] = verdict
json.dump(REP, open(os.path.join(WORK, 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float)
print('VERDICT', json.dumps(verdict))
