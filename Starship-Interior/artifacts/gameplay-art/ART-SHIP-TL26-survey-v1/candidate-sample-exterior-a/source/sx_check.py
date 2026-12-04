# TL26 sample-module exterior study (Claude): checks of the two grey versions A / B against the current ship.
#  joins      every crossing between a new triangle and an existing piece, grouped; only the intended joins are allowed
#  cover      port cover swept 0 -> -150 deg in 2.5 deg steps against the new pieces (crossings, distance)
#  probe      turret, links, head and sample cartridge through the whole P0 sequence (31 poses per leg) against the new pieces
#  platform   new pieces against the platform rail / deck; R4 route capsule margins
#  sight      pilot's 81 sampling-zone points (current count kept point by point); first hits from the two fixed eyes
#  mesh       UE degenerate limit, coplanar overlap > 1 mm2 between a new triangle and any triangle of the ship
# Usage: python sx_check.py <staging-p0 dir> <work dir> [tags, default A,B]
import sys, os, json, math, collections, time
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
import sx_geo as G

P0, WORK = sys.argv[1:3]
jl = B.jl
MECH = {m['id']: m for m in jl(os.path.join(P0, 'data', 'mechanisms.json'))['mechanisms']}
LAY = jl(os.path.join(P0, 'data', 'layout.json'))
LO = jl(os.path.join(WORK, 'data', 'layout.json'))
HS, PLT = 'SM_TL26_Hull_Sample', 'SM_TL26_ServicePlatform'
grp = lambda S, o: S.part[o] + '/' + S.piece[o]
NOW = B.Pieces(os.path.join(WORK, 'data', 'pieces_now.npz'))


def box_sel(T, lo, hi, pad):
    return ((T.max(1) >= lo - pad) & (T.min(1) <= hi + pad)).all(1)


def dist_local(A, Bt, pad=40.0):
    """tri_dist with a bounding-box prefilter on both sides (the kit builds full pair arrays)"""
    if not len(A) or not len(Bt):
        return None
    m = box_sel(Bt, A.reshape(-1, 3).min(0), A.reshape(-1, 3).max(0), pad)
    if not m.any():
        return 1e9
    B2 = Bt[m]; m2 = box_sel(A, B2.reshape(-1, 3).min(0), B2.reshape(-1, 3).max(0), pad); A2 = A[m2]
    best = 1e9
    for s0 in range(0, len(A2), 1500):
        ch = A2[s0:s0 + 1500]; mm = box_sel(B2, ch.reshape(-1, 3).min(0), ch.reshape(-1, 3).max(0), min(best, pad))
        if mm.any():
            d = B.tri_dist(ch, B2[mm]); best = min(best, d)
            if best == 0.0:
                return 0.0
    return best


def cross_local(A, Bt):
    n = 0
    for s0 in range(0, len(A), 1500):
        ch = A[s0:s0 + 1500]; mm = box_sel(Bt, ch.reshape(-1, 3).min(0), ch.reshape(-1, 3).max(0), 1e-6)
        if mm.any():
            n += B.crossings(ch, Bt[mm])
    return n


def nearest(S, A, Bt, Ob, d):
    m = box_sel(Bt, A.reshape(-1, 3).min(0), A.reshape(-1, 3).max(0), d + 1.0); best = (1e9, None)
    for g in sorted({grp(S, o) for o in Ob[m]}):
        mm = m & np.array([grp(S, o) == g for o in Ob]); dd = dist_local(A, Bt[mm], d + 1.0)
        if dd is not None and dd < best[0]:
            best = (dd, g)
    return best[1]


# probe frames (as g3_check)
PR = MECH['probe']; POS = {k: np.array(v['angles']) for k, v in PR['poses'].items()}; SEQ = PR['sequence']
SLEW = np.array(PR['slewAxisUECm']); J1Z = PR['shoulderZ']; L1, L2, L3 = PR['linksCm']
ARM = ['SM_TL26_Probe_Turret', 'SM_TL26_Probe_Upper', 'SM_TL26_Probe_Fore', 'SM_TL26_Probe_Head']


def frames(psi, a1, a2, a3):
    e = np.array([math.cos(math.radians(psi)), math.sin(math.radians(psi)), 0.0]); z = np.array([0, 0, 1.0]); n = np.cross(e, z)
    d = lambda a: e * math.cos(math.radians(a)) + z * math.sin(math.radians(a))
    def FR(o, x):
        M = np.eye(4); M[:3, 0] = x; M[:3, 1] = n; M[:3, 2] = np.cross(x, n); M[:3, 3] = o; return M
    J1 = np.array([SLEW[0], SLEW[1], J1Z]); J2 = J1 + L1 * d(a1); J3 = J2 + L2 * d(a2)
    return dict(zip(ARM, (FR(np.array([SLEW[0], SLEW[1], 100.0]), e), FR(J1, d(a1)), FR(J2, d(a2)), FR(J3, d(a3)))))


INV0 = {k: np.linalg.inv(v) for k, v in frames(*POS['stowed']).items()}
CART = [p for p in sorted(set(NOW.part)) if 'Cartridge' in p]
SH = np.concatenate([NOW.pts[NOW.off[i]:NOW.off[i + 1]] for i in np.flatnonzero((NOW.part == HS) & (NOW.piece == 'shell'))])
H = G.Hull(SH)
EYES = {'whole': ((2600.0, 2700.0, 1300.0), {'boarding_ramp': 't1'}), 'platform': ((838.0, 224.0, 156.0), {})}

REP = {'note': 'grey preview checks; flags installed / unrealVerified / gpuVerified false', 'stagingP0': os.path.basename(P0), 'versions': {}}
v_now, b_now, tip_now = B.pilot_zone_sight(NOW, MECH, LAY)
REP['pilotSightNow'] = {'visible': int(v_now.sum()), 'of': len(v_now), 'blockers': b_now, 'probeTipSeen': tip_now}
print('now sight', int(v_now.sum()), b_now, tip_now, flush=True)

TAGS = sys.argv[3].split(',') if len(sys.argv) > 3 else ['A', 'B']      # optional: only these versions (the formal A check runs 'A' on its own work dir)
for tag in TAGS:
    t0 = time.time()
    C = B.Pieces(os.path.join(WORK, 'data', 'pieces_%s.npz' % tag))
    TN, ON = C.tris(C.new)
    TE, OE = C.tris(~C.new)
    out = collections.OrderedDict(); out['newTriangles'] = int(len(TN)); out['pieces'] = dict(collections.Counter(C.piece[ON]))
    # ------------------------------------------------ joins: crossings with existing pieces, grouped
    near = box_sel(TE, TN.reshape(-1, 3).min(0), TN.reshape(-1, 3).max(0), 1.0)
    groups = collections.Counter()
    for g in sorted({grp(C, o) for o in OE[near]}):
        m = near & np.array([grp(C, o) == g for o in OE])
        c = cross_local(TN, TE[m])
        if c:
            groups[g] = {pcn: cross_local(TN[C.piece[ON] == pcn], TE[m]) for pcn in sorted(set(C.piece[ON]))}
            groups[g] = {k: v for k, v in groups[g].items() if v}
    out['crossingsWithExisting'] = dict(groups)
    print(tag, 'joins', dict(groups), round(time.time() - t0, 1), flush=True)
    # ------------------------------------------------ cover sweep
    pc = MECH['port_cover']; cover = C.part_tris('SM_TL26_PortCover'); sw = []
    for a in np.arange(0.0, pc['angleDeg'] - 1e-6, -2.5):
        Tm = B.xform(cover, B.rot_about(pc['pivotUECm'], pc['axisUE'], a)); d = dist_local(Tm, TN, 30.0); sw.append((float(a), d))
    worst = min(sw, key=lambda v: v[1])
    out['coverSweep'] = {'method': 'PortCover rotated about its P0 pivot from 0 to -150 deg every 2.5 deg (61 poses), exact triangle distance to the new pieces', 'minDistanceCm': round(worst[1], 2), 'atDeg': worst[0], 'openPoseDistanceCm': round(sw[-1][1], 2)}
    print(tag, 'cover', out['coverSweep'], round(time.time() - t0, 1), flush=True)
    # ------------------------------------------------ probe sweep (arm + cartridge on the head frame)
    arm = {p: C.part_tris(p) for p in ARM}; cart = {p: C.part_tris(p) for p in CART}; legs = []
    for a, b in zip(SEQ, SEQ[1:]):
        lw = (1e9, None, None)
        for s in np.linspace(0, 1, 31):
            fr = frames(*(POS[a] + (POS[b] - POS[a]) * s))
            T = np.concatenate([B.xform(arm[p], fr[p] @ INV0[p]) for p in ARM] + [B.xform(cart[p], fr[ARM[3]] @ INV0[ARM[3]]) for p in CART])
            d = dist_local(T, TN, 30.0)
            if d < lw[0]:
                lw = (d, T, round(float(s), 2))
        legs.append({'from': a, 'to': b, 'minDistanceCm': round(lw[0], 2), 'against': nearest(C, lw[1], TN, ON, lw[0]) if lw[0] < 30 else None, 'at': lw[2]})
    out['probeSweep'] = {'method': 'turret, upper link, forearm, head and %s (on the head frame) against the new pieces, exact triangle distance at 31 joint-interpolated poses per leg of the P0 sequence' % ', '.join(CART), 'legs': legs, 'worstCm': min(l['minDistanceCm'] for l in legs)}
    print(tag, 'probe', out['probeSweep']['worstCm'], round(time.time() - t0, 1), flush=True)
    # ------------------------------------------------ platform: rail / deck distance, R4 route
    TP, OP = C.tris(C.part == PLT); dp = dist_local(TN, TP, 40.0)
    out['platformDistanceCm'] = {'min': round(dp, 2), 'nearest': nearest(C, TN, TP, OP, dp) if dp < 40 else None}
    out['routes'] = B.route_margins(C, LAY, ['R4_probe_service'], [HS])
    print(tag, 'platform', out['platformDistanceCm'], out['routes'], round(time.time() - t0, 1), flush=True)
    # ------------------------------------------------ sight
    v1, b1, tip1 = B.pilot_zone_sight(C, MECH, LAY)
    out['pilotSight'] = {'visible': int(v1.sum()), 'lostAgainstNow': int((v_now & ~v1).sum()), 'blockers': b1, 'probeTipSeen': tip1}
    tg = []
    if tag == 'A':
        FX = H.st[-1][0] + 5.2
        # frame points on the ring centre line r 45 (top arch beside the spine landing, sides), away from the bolts
        tg += [('whole', H.S(110.0, 108.0) + 14.6 * H.N(110.0, 108.0), 'xa_spine'), ('whole', np.array([FX, 319.8, 199.0]), 'xa_frame'), ('whole', np.array([FX, 342.3, 135.0]), 'xa_frame'),
               ('platform', np.array([FX, 329.1, 93.2]), 'xa_frame'), ('platform', np.array([FX, 342.3, 135.0]), 'xa_frame'), ('platform', np.array([FX, 319.8, 199.0]), 'xa_frame')]
    else:
        r1 = LO['B']['R1']; r2 = LO['B']['R2']
        mid = lambda r, f: (r['back'][0] + f * (r['rim'][0] - r['back'][0]), r['back'][1] + f * (r['rim'][1] - r['back'][1]))
        for r in (r1, r2):
            m, p = mid(r, 0.7); tg.append(('whole', H.S(m, p) + 13.6 * H.N(m, p), 'xb_rib'))
        tg += [('platform', np.array([H.st[-1][0] + 9.6, r1['faceEndYZ'][0], r1['faceEndYZ'][1]]) + 0.0, 'xb_'), ('whole', H.S(75.0, 0.5 * (mid(r1, 0.47)[1] + mid(r2, 0.47)[1])) + 1.0 * H.N(75.0, 0.5 * (mid(r1, 0.47)[1] + mid(r2, 0.47)[1])), 'xb_cover')]
    SG = []
    for eye_name, tgt, want in tg:
        eye, st = EYES[eye_name]; p, off_ = B.hit_piece(C, MECH, st, eye, tgt)
        SG.append({'eye': eye_name, 'targetUECm': [round(float(v), 1) for v in tgt], 'want': want, 'firstHit': p, 'offCm': off_, 'seen': bool(p is not None and p.startswith(want) and off_ < 4.0)})
    out['firstHits'] = SG
    print(tag, 'sight', out['pilotSight'], [(s['want'], s['firstHit'], s['seen']) for s in SG], round(time.time() - t0, 1), flush=True)
    # ------------------------------------------------ mesh (only the existing triangles near the new set take part)
    keep = C.new | np.isin(np.arange(len(C.n)), OE[box_sel(TE, TN.reshape(-1, 3).min(0), TN.reshape(-1, 3).max(0), 1.0)])
    class Sub:
        pass
    S2 = Sub(); idx = np.flatnonzero(keep); S2.n = C.n[idx]; S2.off = np.r_[0, np.cumsum(S2.n)]
    S2.pts = np.concatenate([C.pts[C.off[f]:C.off[f + 1]] for f in idx]); S2.part = C.part[idx]; S2.piece = C.piece[idx]; S2.new = C.new[idx]
    S2.tris = lambda mask, xf=None, S2=S2: B.Pieces.tris(S2, mask, xf)
    mc, cop = B.mesh_checks(S2)
    out['minCross2Cm4New'] = mc; out['coplanar'] = cop
    print(tag, 'mesh', mc, cop, round(time.time() - t0, 1), flush=True)
    REP['versions'][tag] = out

ALLOW = {'A': {HS + '/shell', HS + '/bow_face', 'SM_TL26_Neck/tube', 'SM_TL26_ProbeMount/beam'}, 'B': {HS + '/shell', HS + '/bow_face'}}
WHY = {HS + '/shell': 'let 0.25-0.5 cm into the cylinder and dome skin', HS + '/bow_face': 'let into the bow face', 'SM_TL26_Neck/tube': 'A knee lands in the neck sample-side end ring',
       'SM_TL26_ProbeMount/beam': 'the probe mount beam plugs through the bottom of the A frame'}
res = collections.OrderedDict()
for tag, o in REP['versions'].items():
    res[tag + ' joins: new pieces cross only the intended pieces (%s)' % '; '.join(WHY[g] for g in sorted(ALLOW[tag]))] = set(o['crossingsWithExisting']) <= ALLOW[tag]
    res[tag + ' port cover: 0 to -150 deg sweep keeps >= 2 cm from the new pieces'] = o['coverSweep']['minDistanceCm'] >= 2.0
    res[tag + ' probe: arm and sample cartridge keep >= 10 cm from the new pieces through the whole sequence'] = o['probeSweep']['worstCm'] >= 10.0
    res[tag + ' platform: >= 3 cm to rail and deck; R4 capsule margin >= 3 cm'] = o['platformDistanceCm']['min'] >= 3.0 and all(v['marginToCapsuleCm'] >= 3 for v in o['routes'].values())
    res[tag + ' pilot sight: same %d / 81 zone points as now, none lost, probe tip seen' % REP['pilotSightNow']['visible']] = o['pilotSight']['visible'] == REP['pilotSightNow']['visible'] and o['pilotSight']['lostAgainstNow'] == 0 and o['pilotSight']['probeTipSeen']
    res[tag + ' first hits: the new parts are the first thing seen at their targets from the two fixed eyes'] = all(s['seen'] for s in o['firstHits'])
    res[tag + ' mesh: no new triangle below the UE degenerate limit; no coplanar overlap > 1 mm2'] = o['minCross2Cm4New'] >= 1e-8 and o['coplanar']['maxOverlapMm2'] <= 1.0
REP['checks'] = {k: bool(v) for k, v in res.items()}; REP['passed'] = int(sum(res.values())); REP['total'] = len(res)
for k, v in res.items():
    print('PASS' if v else 'FAIL', k)
json.dump(REP, open(os.path.join(WORK, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1,
          default=lambda o: bool(o) if isinstance(o, np.bool_) else float(o))
print('done')
