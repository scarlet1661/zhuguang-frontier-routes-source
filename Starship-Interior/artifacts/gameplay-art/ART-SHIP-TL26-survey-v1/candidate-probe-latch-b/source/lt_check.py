# TL26 probe strap latch study (Claude): checks of A (pin through the ear) / B (pressure hook) over candidate-probe-service-b.
#  joins     crossings new x ship by piece pair (allowed: lugs / bracket plates let into the saddle block, the ear let into the hoop top); crossings between new pieces of
#            DIFFERENT parts must be 0: the pin / axle sits in its holes, the nose and bridge sit 0.1 off the ear, the handle 0.1 off the stop
#  fit       pin-hole fit vs solid interpenetration: the pin (A) / axle (B) against the holed ear + lug (0 crossings, radial clearance) and, for contrast, against a solid box
#            of the same ear / lug extents (crossings > 0 = what interpenetration would look like)
#  bearing   locked: the distances across the bearing faces (A: pin to ear hole wall and lug hole wall; B: nose to ear face, bridge to ear top, handle to stop tab)
#  release   the latch in its released state: distance latch <-> ear (must be clear), pin still in the lug (A: y overlap), distance to everything that stays (canister end,
#            wrist, grip, block), 0 crossings
#  swing     straps with their ears rotated 0 -> -90 deg every 3 deg: (a) latch released: crossings vs the head (block + lugs + stop), the released latch, the cartridge; the
#            min distance to the lugs / latch (the ear passes between the plates); (b) latch locked: crossings vs the latch at small angles > 0 = the strap cannot swing while locked
#  takeoff   the cartridge path (16 cm -X, then 10 cm up) with the straps closed: crossings > 0 = blocked; straps open + latch released: 0 crossings, min distance to what
#            stays (block lip, lugs, hook / pin)
#  reach     handles from the shoulder point (838, 224, 134) <= 75 cm
#  sight     pilot's 81 sampling-zone points vs the base scene
#  mesh      UE degenerate limit, coplanar overlap > 1 mm2
# Usage: python -B lt_check.py <staging-p0 dir> <work dir> [tags, default A,B]   (the formal B run: tag B on wLTB, hook parts named by layout.json hookParts)
import sys, os, json, math, collections, time
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
P0, WORK = sys.argv[1:3]
MECH = {m['id']: m for m in B.jl(os.path.join(P0, 'data', 'mechanisms.json'))['mechanisms']}; LAY = B.jl(os.path.join(P0, 'data', 'layout.json')); LO = B.jl(os.path.join(WORK, 'data', 'layout.json'))
PL = B.jl(os.path.join(WORK, 'data', 'placements.json'))['states']
HEAD, STRAP, CART, CARR, FORE = 'SM_TL26_Probe_Head', 'SM_TL26_ProbeStrap', 'SM_TL26_SampleCartridge', 'SM_TL26_CoreCarrier', 'SM_TL26_Probe_Fore'
LATCH = {'A': ['SM_TL26_PV_LatchPinF', 'SM_TL26_PV_LatchPinR'], 'B': LO.get('hookParts', ['SM_TL26_PV_HookF', 'SM_TL26_PV_HookR'])}      # the formal run names the hook parts in layout.json
TAGS = tuple(sys.argv[3].split(',')) if len(sys.argv) > 3 else ('A', 'B')
EAR = {'A': 'lt_a_ear', 'B': 'lt_b_ear'}; LUGS = {'A': ['lt_a_lug'], 'B': ['lt_b_lug', 'lt_b_stop']}; SHANK = {'A': 'lt_a_pin', 'B': 'lt_b_axle'}
HX, HZ = LO['hinge']['axis']; SHOULDER = np.array([838.0, 224.0, 134.0]); REACH_OK = 75.0
grp = lambda S, o: S.part[o] + '/' + S.piece[o]
def box_sel(T, lo, hi, pad): return ((T.max(1) >= lo - pad) & (T.min(1) <= hi + pad)).all(1)
def dist_local(A, Bt, pad=40.0):
    if not len(A) or not len(Bt): return None
    m = box_sel(Bt, A.reshape(-1, 3).min(0), A.reshape(-1, 3).max(0), pad)
    if not m.any(): return 1e9
    B2 = Bt[m]; m2 = box_sel(A, B2.reshape(-1, 3).min(0), B2.reshape(-1, 3).max(0), pad); A2 = A[m2]; best = 1e9
    for s0 in range(0, len(A2), 1500):
        ch = A2[s0:s0 + 1500]; mm = box_sel(B2, ch.reshape(-1, 3).min(0), ch.reshape(-1, 3).max(0), min(best, pad))
        if mm.any():
            best = min(best, B.tri_dist(ch, B2[mm]))
            if best == 0.0: return 0.0
    return best
def nearest(S, A, Bt, Ob, d):
    m = box_sel(Bt, A.reshape(-1, 3).min(0), A.reshape(-1, 3).max(0), d + 1.0); best = (1e9, None)
    for g in sorted({grp(S, o) for o in Ob[m]}):
        mm = m & np.array([grp(S, o) == g for o in Ob]); dd = dist_local(A, Bt[mm], d + 1.0)
        if dd is not None and dd < best[0]: best = (dd, g)
    return best[1]
def cross_by(S, A, OA, T, OT):
    out = collections.Counter()
    for pc in sorted(set(grp(S, o) for o in OA)):
        a = A[np.array([grp(S, o) == pc for o in OA])]; m = box_sel(T, a.reshape(-1, 3).min(0), a.reshape(-1, 3).max(0), 1e-6)
        for g in sorted({grp(S, o) for o in OT[m]}):
            mm = m & np.array([grp(S, o) == g for o in OT]); n = 0
            for s0 in range(0, len(a), 600):
                ch = a[s0:s0 + 600]; k = box_sel(T[mm], ch.reshape(-1, 3).min(0), ch.reshape(-1, 3).max(0), 1e-6)
                if k.any(): n += B.crossings(ch, T[mm][k])
            if n: out[(pc, g)] += n
    return out
def dist_by(S, A, T, OT, pad=12.0, top=8):
    best = {}; m = box_sel(T, A.reshape(-1, 3).min(0), A.reshape(-1, 3).max(0), pad)
    for g in sorted({grp(S, o) for o in OT[m]}):
        mm = m & np.array([grp(S, o) == g for o in OT]); d = dist_local(A, T[mm], pad); best[g] = round(float(d), 2)
    return dict(sorted(best.items(), key=lambda kv: kv[1])[:top])
def cross_count(A, Bt):
    n = 0
    for s0 in range(0, len(A), 600):
        ch = A[s0:s0 + 600]; k = box_sel(Bt, ch.reshape(-1, 3).min(0), ch.reshape(-1, 3).max(0), 1e-6)
        if k.any(): n += B.crossings(ch, Bt[k])
    return int(n)
def solid_box_tris(T):
    lo, hi = T.reshape(-1, 3).min(0), T.reshape(-1, 3).max(0); F = []
    for ax in range(3):
        o = [k for k in range(3) if k != ax]
        for v in (lo[ax], hi[ax]):
            V = []
            for a, b in ((lo[o[0]], lo[o[1]]), (hi[o[0]], lo[o[1]]), (hi[o[0]], hi[o[1]]), (lo[o[0]], hi[o[1]])):
                p = np.zeros(3); p[ax] = v; p[o[0]] = a; p[o[1]] = b; V.append(p)
            F.append([V[0], V[1], V[2]]); F.append([V[0], V[2], V[3]])
    return np.array(F, float)
def tris_of(S, mask, xf=None): return S.tris(mask, xf)[0]
NOW = B.Pieces(os.path.join(WORK, 'data', 'pieces_now.npz'))
class Sub: pass
def riding(S, parts):
    """the strap / latch parts renamed to the head so the sight check moves them with the probe (as in the formal B check)"""
    S2 = Sub(); S2.n, S2.off, S2.pts, S2.piece, S2.new, S2.zone = S.n, S.off, S.pts, S.piece, S.new, S.zone; S2.part = np.where(np.isin(S.part, parts), HEAD, S.part); S2.tris = lambda mask, xf=None, S2=S2: B.Pieces.tris(S2, mask, xf); return S2
v_now, b_now, tip_now = B.pilot_zone_sight(riding(NOW, [STRAP, 'SM_TL26_ProbeLeverF', 'SM_TL26_ProbeLeverR']), MECH, LAY)
REP = {'note': 'CPU preview checks over candidate-probe-service-b (read only); flags installed / unrealVerified / gpuVerified false; nothing exported', 'base': LO['base'],
       'sightNow': {'visible': int(v_now.sum()), 'of': len(v_now), 'blockers': b_now, 'probeTipSeen': tip_now}, 'versions': {}}
print('now sight', int(v_now.sum()), b_now, flush=True)
TT = np.array([-16.0, 0.0, 10.0]); PATH = [(TT[0] * s, 0.0, 0.0) for s in np.linspace(0, 1, 9)] + [(TT[0], 0.0, TT[2] * s) for s in np.linspace(0, 1, 6)[1:]]
for tag in TAGS:
    t0 = time.time(); S = B.Pieces(os.path.join(WORK, 'data', 'pieces_%s.npz' % tag)); R = collections.OrderedDict(); LP = LATCH[tag]; rel = 'rel_' + tag; opn = 'open_' + tag
    A, OA = S.tris(S.new); T, OT = S.tris(~S.new); R['newFaces'] = int(S.new.sum()); R['newTris'] = int(len(A)); R['pieces'] = {k: int(v) for k, v in collections.Counter(S.part[S.new] + '/' + S.piece[S.new]).items()}
    R['dropped'] = LO['dropped']
    # ------------------------------------------------ joins
    cr = cross_by(S, A, OA, T, OT); allowed = lambda a, b: (a.startswith(HEAD + '/') and b == HEAD + '/carrier_saddle') or (a == STRAP + '/' + EAR[tag] and b.startswith(STRAP + '/'))
    R['joinsWithShip'] = {'%s x %s' % k: v for k, v in sorted(cr.items())}; R['unintendedJoins'] = {'%s x %s' % k: v for k, v in sorted(cr.items()) if not allowed(*k)}
    inner = collections.Counter(); pcs = sorted(set(grp(S, o) for o in OA))
    for i, p1 in enumerate(pcs):
        a = A[np.array([grp(S, o) == p1 for o in OA])]
        for p2 in pcs[i + 1:]:
            b = A[np.array([grp(S, o) == p2 for o in OA])]; m = box_sel(b, a.reshape(-1, 3).min(0), a.reshape(-1, 3).max(0), 1e-6)
            if m.any():
                n = B.crossings(a, b[m])
                if n: inner[(p1, p2)] += n
    R['joinsInsideSamePart'] = {'%s x %s' % k: v for k, v in sorted(inner.items()) if k[0].split('/')[0] == k[1].split('/')[0]}
    R['crossingsBetweenParts'] = {'%s x %s' % k: v for k, v in sorted(inner.items()) if k[0].split('/')[0] != k[1].split('/')[0]}
    print(tag, 'joins', R['joinsWithShip'], '| between parts', R['crossingsBetweenParts'], round(time.time() - t0, 1), flush=True)
    # ------------------------------------------------ fit vs interpenetration (locked)
    ear = A[np.array([S.piece[o] == EAR[tag] for o in OA])]; lugs = A[np.array([S.piece[o] in LUGS[tag] for o in OA])]; lug_main = A[np.array([S.piece[o] == LUGS[tag][0] for o in OA])]
    shank = A[np.array([S.piece[o] == SHANK[tag] for o in OA])]; latch = {p: S.part_tris(p) for p in LP}
    holed = np.concatenate([ear, lug_main]) if tag == 'A' else lug_main
    fit = {'shankPiece': SHANK[tag], 'holedPieces': ([EAR[tag]] if tag == 'A' else []) + [LUGS[tag][0]], 'crossingsHoled': cross_count(shank, holed), 'radialClearanceCm': round(dist_local(shank, holed, 2.0), 3),
           'nominal': 'hole r %.1f, shank r %.1f (12-gons)' % ((LO[tag]['earHole']['r'] if tag == 'A' else LO[tag]['plateHole']['r']), (LO[tag]['pin']['r'] if tag == 'A' else LO[tag]['axleR']))}
    # contrast: the same shank through SOLID boxes of the holed pieces' extents (what interpenetration would count)
    solid = []
    for pc in fit['holedPieces']:
        sel = np.array([S.piece[o] == pc for o in OA]); P = A[sel]
        # split the piece into its separate boxes by y (front / rear, out / in) via clustering on y-centres
        yc = P[:, :, 1].mean(1); ys = np.sort(np.unique(np.round(yc, 1))); groups = []
        for y in ys:
            if groups and y - groups[-1][-1] <= 2.5: groups[-1].append(y)
            else: groups.append([y])
        for g in groups: solid.append(solid_box_tris(P[(yc >= g[0] - 0.05) & (yc <= g[-1] + 0.05)]))
    solid = np.concatenate(solid); fit['crossingsIfSolid'] = cross_count(shank, solid); fit['verdict'] = 'pin-hole fit' if fit['crossingsHoled'] == 0 and fit['crossingsIfSolid'] > 0 else 'CHECK'
    R['fit'] = fit; print(tag, 'fit', fit, flush=True)
    # ------------------------------------------------ bearing (locked)
    if tag == 'A':
        R['bearingLocked'] = {'pinToEarHoleCm': round(dist_local(shank, ear, 2.0), 3), 'pinToLugHoleCm': round(dist_local(shank, lug_main, 2.0), 3), 'earToBlockFaceCm': round(dist_local(ear, T[np.array([grp(S, o) == HEAD + '/carrier_saddle' for o in OT])], 2.0), 3),
                              'loadPath': LO['A']['loadPath'], 'shear': 'single (one lug, outboard)'}
    else:
        nose = A[np.array([S.piece[o] == 'lt_b_nose' for o in OA])]; bridge = A[np.array([S.piece[o] == 'lt_b_bridge' for o in OA])]; handle = A[np.array([S.piece[o] == 'lt_b_handle' for o in OA])]; stop = A[np.array([S.piece[o] == 'lt_b_stop' for o in OA])]
        R['bearingLocked'] = {'noseToEarFaceCm': round(dist_local(nose, ear, 2.0), 3), 'bridgeToEarTopCm': round(dist_local(bridge, ear, 2.0), 3), 'handleToStopCm': round(dist_local(handle, stop, 2.0), 3), 'axleToPlateHoleCm': fit['radialClearanceCm'],
                              'noseBearingCentreZ': 144.5, 'pivotZ': LO['B']['plateHole']['axisXZ'][1], 'loadPath': LO['B']['loadPath'], 'selfHolding': 'bearing centre 0.1 above the pivot: the strap pull turns the handle onto the stop tab (the release is the other way)'}
    print(tag, 'bearing', R['bearingLocked'], flush=True)
    # ------------------------------------------------ release
    XR = {p: np.array(PL[rel][p]) for p in LP}; latch_rel = np.concatenate([B.xform(latch[p], XR[p]) for p in LP]); stays_m = ~np.isin(S.part, LP); TS, OS = S.tris(stays_m)
    own = np.array([S.piece[o] == LUGS[tag][0] for o in OS]); TSx, OSx = TS[~own], OS[~own]                       # the shank keeps its 0.1 radial fit in its own lug hole: measured in 'fit', left out here
    d_ear = dist_local(latch_rel, ear, 5.0); d_stay = dist_local(latch_rel, TSx, 15.0)
    R['released'] = {'state': rel, 'latchToEarCm': round(d_ear, 3), 'crossingsWithStays': cross_count(latch_rel, TS), 'minToStaysCm': round(d_stay, 3), 'nearestStay': nearest(S, latch_rel, TSx, OSx, d_stay), 'staysExclude': LUGS[tag][0] + ' (shank in its hole: see fit)',
                     'byPiece': dist_by(S, latch_rel, TS, OS, 6.0, 8)}
    if tag == 'A':
        sh = np.concatenate([B.xform(A[np.array([S.piece[o] == SHANK[tag] and S.part[o] == p for o in OA])], XR[p]) for p in LP]); R['released']['shankStillInLug'] = {}
        for p in LP:
            s_ = B.xform(A[np.array([S.piece[o] == SHANK[tag] and S.part[o] == p for o in OA])], XR[p]); ly = [S.pts[S.off[o]:S.off[o + 1]][:, 1] for o in OA if S.piece[o] == LUGS[tag][0]]
            yl = np.concatenate(ly); near = yl[np.abs(yl - s_[:, :, 1].mean()) < 6]; ov = min(s_[:, :, 1].max(), near.max()) - max(s_[:, :, 1].min(), near.min())
            R['released']['shankStillInLug'][p] = {'overlapCm': round(float(ov), 2), 'crossingsWithLug': cross_count(s_, lug_main)}
        R['released']['pullCm'] = LO['A']['withdrawCm']
    else:
        nose_r = B.xform(A[np.array([S.piece[o] == 'lt_b_nose' and S.part[o] == LP[0] for o in OA])], XR[LP[0]]); R['released']['noseBottomZ'] = round(float(nose_r[:, :, 2].min()), 2); R['released']['earTopZ'] = round(float(ear[:, :, 2].max()), 2)
        R['released']['noseLiftCm'] = round(R['released']['noseBottomZ'] - R['released']['earTopZ'], 2); R['released']['throwDeg'] = LO['B']['throwDeg']
    print(tag, 'released', R['released'], round(time.time() - t0, 1), flush=True)
    # ------------------------------------------------ strap swing with the ear
    isbar = (S.part == STRAP) & np.char.endswith(S.piece.astype('U'), '_barrel'); strap = tris_of(S, (S.part == STRAP) & ~isbar); cart = np.concatenate([S.part_tris(CART), S.part_tris(CARR)])
    head_all, OH = S.tris(S.part == HEAD); sad = head_all[np.array([S.piece[o] == 'carrier_saddle' for o in OH])]; lugT = head_all[np.array([S.piece[o] in LUGS[tag] for o in OH])]; latch_lock = np.concatenate([latch[p] for p in LP])
    sw = []
    for a in np.arange(0.0, -90.0 - 1e-6, -3.0):
        M = B.rot_about((HX, 0.0, HZ), (0, 1, 0), a); Tm = B.xform(strap, M); earm = B.xform(ear, M)
        sw.append({'deg': float(a), 'xHead': cross_count(Tm, head_all), 'xLatchRel': cross_count(Tm, latch_rel), 'xCart': cross_count(Tm, cart), 'xLatchLock': cross_count(earm, latch_lock),
                   'earToLugsCm': dist_local(earm, lugT, 6.0), 'earToLatchRelCm': dist_local(earm, latch_rel, 6.0), 'earToBlockCm': dist_local(earm, sad, 6.0), 'strapToCartCm': dist_local(Tm, cart, 6.0)})
    body = [v for v in sw if v['deg'] <= -3.0]
    R['strapSwing'] = {'method': 'straps with their ears rotated about the hinge 0 to -90 deg every 3 deg (hinge barrels excluded: coaxial); the released latch and the head stay',
                       'releasedLatch': {'headCrossings': int(sum(v['xHead'] for v in sw)), 'latchCrossings': int(sum(v['xLatchRel'] for v in sw)), 'cartridgeCrossingsFrom3Deg': int(sum(v['xCart'] for v in body)),
                                         'minEarToLugsCm': round(min(v['earToLugsCm'] for v in sw), 2), 'minEarToLatchCm': round(min(v['earToLatchRelCm'] for v in sw), 2), 'minEarToBlockFrom3DegCm': round(min(v['earToBlockCm'] for v in body), 2),
                                         'earToBlockByDeg': {str(int(v['deg'])): round(v['earToBlockCm'], 2) for v in sw if int(v['deg']) in (0, -3, -6, -12, -24, -45, -90)},
                                         'strapToCartridgeOpenCm': round(sw[-1]['strapToCartCm'], 2)},
                       'lockedLatch': {'earCrossingsWithLatchByDeg': {str(int(v['deg'])): v['xLatchLock'] for v in sw if v['xLatchLock']}, 'firstBlockedDeg': next((v['deg'] for v in sw if v['xLatchLock']), None),
                                       'note': 'the ear swung against the latch left in its locked state: crossings = the strap is held' if tag == 'B' else 'the ear swung with the pin left in: crossings = the pin holds the ear (the ear hole leaves the pin only by translation along Y, so any rotation crosses)'}}
    print(tag, 'swing', R['strapSwing']['releasedLatch'], R['strapSwing']['lockedLatch']['firstBlockedDeg'], round(time.time() - t0, 1), flush=True)
    # ------------------------------------------------ take-off
    RH = np.array(PL[opn][STRAP]); strap_all = S.part_tris(STRAP); openT = B.xform(strap_all, RH); stays_fixed = tris_of(S, ~np.isin(S.part, [STRAP, CART, CARR] + LP))
    stay_open = np.concatenate([stays_fixed, openT, latch_rel]); stay_lock = np.concatenate([stays_fixed, strap_all, latch_lock]); lp_o, lp_l = [], []
    for dx, dy, dz in PATH:
        M = np.eye(4); M[:3, 3] = [dx, dy, dz]; Tm = B.xform(cart, M)
        lp_o.append(((dx, dy, dz), dist_local(Tm, stay_open, 20.0), Tm, cross_count(Tm, stay_open))); lp_l.append(((dx, dy, dz), cross_count(Tm, stay_lock)))
    w = min(lp_o[1:], key=lambda v: v[1]); OSF = S.tris(~np.isin(S.part, [STRAP, CART, CARR] + LP))[1]
    CP = S.part_tris(CART).reshape(-1, 3); rod_top = float(CP[(np.abs(CP[:, 1] - 250) < 13) & (CP[:, 2] < 142.5), 2].max())
    R['takeOff'] = {'method': 'cartridge with core carrier drawn 16 cm -X (9 steps) then lifted 10 cm (5 steps)', 'strapsOpenLatchReleased': {'crossingsAlongPath': int(sum(v[3] for v in lp_o[1:])), 'minAlongPathCm': round(w[1], 2), 'atCm': [float(x) for x in w[0]],
                    'nearestFixed': nearest(S, w[2], stays_fixed, OSF, w[1]) if w[1] < 20 else None, 'lugsBottomZ': round(float(lugT[:, :, 2].min()), 2), 'rodTopZ': round(rod_top, 2), 'lugsToRodTopCm': round(float(lugT[:, :, 2].min()) - rod_top, 2)},
                    'strapsClosedLocked': {'crossingsAlongPath': int(sum(v[1] for v in lp_l[1:])), 'firstBlockedStepCm': next(([float(x) for x in v[0]] for v in lp_l[1:] if v[1]), None), 'note': 'crossings = the closed straps hold the cartridge: it cannot be drawn while locked'}}
    print(tag, 'takeoff', R['takeOff'], round(time.time() - t0, 1), flush=True)
    # ------------------------------------------------ reach
    tg = {}
    for p in LP:
        P = latch[p].reshape(-1, 3); hp = P[P[:, 2] > (147.0 if tag == 'A' else 152.0)]; tg[p] = hp.mean(0) if len(hp) else P.mean(0)
    R['reach'] = {'from': SHOULDER.tolist(), 'limitCm': REACH_OK, 'handlesCm': {p: round(float(np.linalg.norm(tg[p] - SHOULDER)), 1) for p in LP}, 'handleCentres': {p: [round(float(v), 1) for v in tg[p]] for p in LP}}
    R['reach']['allWithin'] = all(v <= REACH_OK for v in R['reach']['handlesCm'].values())
    # ------------------------------------------------ sight + mesh
    v, b, tip = B.pilot_zone_sight(riding(S, [STRAP] + LP), MECH, LAY); R['sight'] = {'visible': int(v.sum()), 'of': len(v), 'blockers': b, 'probeTipSeen': tip, 'samePointsAsNow': bool((v == v_now).all()), 'newlyBlocked': int((v_now & ~v).sum())}
    deg, ov = B.mesh_checks(S); R['minCross2'] = deg; R['ueDegenerateOk'] = deg >= 1e-8; R['coplanar'] = ov
    R['criteria'] = {'no unintended join with the ship': not R['unintendedJoins'], 'no crossing between the latch and the ear / lugs (fit, not interpenetration)': not R['crossingsBetweenParts'] and fit['crossingsHoled'] == 0 and fit['crossingsIfSolid'] > 0,
                     'released latch clear of the ear and of what stays (>= 0.1, 0 crossings)': d_ear >= 0.1 and R['released']['crossingsWithStays'] == 0 and d_stay >= 0.1,
                     'strap swing with the latch released: no crossing with the head, the latch or the cartridge (from -3 deg)': R['strapSwing']['releasedLatch']['headCrossings'] == 0 and R['strapSwing']['releasedLatch']['latchCrossings'] == 0 and R['strapSwing']['releasedLatch']['cartridgeCrossingsFrom3Deg'] == 0,
                     'strap held while locked (ear crosses the latch when swung)': R['strapSwing']['lockedLatch']['firstBlockedDeg'] is not None,
                     'take-off: blocked while locked, free (0 crossings, >= 0.1) when open': R['takeOff']['strapsClosedLocked']['crossingsAlongPath'] > 0 and R['takeOff']['strapsOpenLatchReleased']['crossingsAlongPath'] == 0 and R['takeOff']['strapsOpenLatchReleased']['minAlongPathCm'] >= 0.1,
                     'handles within 75 cm of the shoulder': R['reach']['allWithin'], 'pilot sight: no newly blocked point': R['sight']['newlyBlocked'] == 0, 'mesh: UE degenerate limit, no coplanar overlap > 1 mm2': R['ueDegenerateOk'] and not ov['pairsAbove1mm2']}
    if tag == 'A': R['criteria']['released pin still in the lug'] = all(v['overlapCm'] >= 1.0 and v['crossingsWithLug'] == 0 for v in R['released']['shankStillInLug'].values())
    else: R['criteria']['released nose above the ear top'] = R['released']['noseLiftCm'] >= 0.5
    R['passed'] = all(bool(v) for v in R['criteria'].values()); R['seconds'] = round(time.time() - t0, 1); REP['versions'][tag] = R
    print(tag, json.dumps({k: R[k] for k in ('newTris', 'unintendedJoins', 'reach', 'sight', 'minCross2', 'passed')}, default=float), '| coplanar', ov, '| FAILED', [k for k, v in R['criteria'].items() if not v], flush=True)
REP['allPassed'] = all(v['passed'] for v in REP['versions'].values())
json.dump(REP, open(os.path.join(WORK, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: bool(o) if isinstance(o, np.bool_) else float(o))
print('LT_CHECK allPassed', REP['allPassed'])
