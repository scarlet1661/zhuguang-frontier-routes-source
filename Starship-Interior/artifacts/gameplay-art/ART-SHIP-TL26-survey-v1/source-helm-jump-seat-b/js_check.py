# TL26 helm jump seat study (Claude): checks of A, B down (Bd) and B up (Bu) against the current ship (now).
#   static    new faces against the rest of the ship: only the intended seats (mount plate 0.1 into the locker face, hood into the locker top and the port liner)
#   internal  crossings between new pieces: only the intended joints
#   routes    every route of the layout (capsule r 32, h 178): margin to the new pieces, no worse than now (or >= 3)
#   footprint x 925..980, front edge (max y) behind the old front y -356, nothing above z 140, nothing deeper than 0.25 into the liner
#   passage   the helm seat (SM_TL26_HelmSeat) swivelled 0..80 deg in 1 deg steps: crossings with the new pieces (must be 0) and nearest distance; the clear plan width between
#             the jump seat's front edge and the swept helm seat (min y of all poses), against the capsule diameter 64; the same for now
#   sight     the P0 sampling-zone sight from the seated pilot eye at t1 (81 points; helm seat skipped as in P0, and drawn): the same count as now
#   fold      B only: tray, cushion, arms and arm bolts turned 0..90 deg about the hinge tube in 3 deg steps: crossings with everything fixed (arm hubs around the tube excepted)
#   seated    (information) a seated person's lower legs, box x 936..969, from the seat front 30 cm into the room, z 0..45: R2 margin
#   camera    (information) visible share of the new groups from the full camera
#   mesh      degenerate limit (UE drops |cross|^2 < 1e-8) and coplanar overlaps (> 1 mm^2 blocks)
# Usage: python -B js_check.py <work dir (layout.json, A/, Bd/, Bu/, js_shots.json, data/pieces_now.npz)> <staging-p0 dir>
import sys, os, json, collections
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W, P0 = sys.argv[1:3]; LAY = K.jl(os.path.join(W, 'layout.json')); L0 = K.jl(os.path.join(P0, 'data', 'layout.json')); MECH = {m['id']: m for m in K.jl(os.path.join(P0, 'data', 'mechanisms.json'))['mechanisms']}
SH = {s['name']: s for s in K.jl(os.path.join(W, 'js_shots.json'))['shots']}
PT = 'SM_TL26_Interior_Crew'; HS = 'SM_TL26_HelmSeat'; PIV = np.array([1010.0, -230.0, 0.0])
COMMON = [('helm_jump_mount_hood', 'helm_jump_mount_plate'), ('helm_jump_bolt_rnd', 'helm_jump_mount_plate')]
INTENDED = {'A': COMMON + [('helm_jump_fold', 'helm_jump_shell'), ('helm_jump_fold', 'helm_jump_tab'), ('helm_jump_bolt_rnd', 'helm_jump_tab')],
            'B': COMMON + [('helm_jump_hinge_seat', 'helm_jump_mount_plate'), ('helm_jump_hinge_seat', 'helm_jump_hinge_tube_rnd'), ('helm_jump_arm', 'helm_jump_hinge_tube_rnd'),
                           ('helm_jump_catch', 'helm_jump_mount_plate'), ('helm_jump_arm', 'helm_jump_bolt_rnd'), ('helm_jump_arm', 'helm_jump_arm_stud_rnd')]}
SEATS = {'liner', 'helm_side_locker'}
ROUTES = sorted(L0['routes']); L0r = dict(L0, routes={k: dict(v, points=[list(p)[:2] for p in v['points']]) for k, v in L0['routes'].items()})
wall = lambda z: float(np.interp(z, LAY['wall']['z'], LAY['wall']['y']))
r2 = lambda v: None if v is None else round(float(v), 2)
rot = lambda deg: K.rot_about(PIV, [0, 0, 1], deg)
def near(T, lo, hi, pad): return np.all(T.max(1) >= lo - pad, 1) & np.all(T.min(1) <= hi + pad, 1)
def passage(S):
    TN, ON = S.tris(S.new); TH = S.tris(S.part == HS)[0]; lo, hi = TN.reshape(-1, 3).min(0), TN.reshape(-1, 3).max(0); cr = 0; dmin = (1e9, None); ymin = 1e9
    for deg in np.arange(0.0, 80.0001, 1.0):
        Tq = K.xform(TH, rot(deg)); ymin = min(ymin, float(Tq[:, :, 1].min()))
        m = near(Tq, lo, hi, 60.0)
        if m.any():
            cr += K.crossings(Tq[m], TN)
            if deg % 5 == 0:
                d = K.tri_dist(Tq[m], TN)
                if d is not None and d < dmin[0]: dmin = (float(d), float(deg))
    V = TN.reshape(-1, 3); front = float(V[V[:, 2] < 178.0][:, 1].max())
    return {'swivelPoses': 81, 'crossings': int(cr), 'nearestHelmSeatCm': r2(dmin[0]) if dmin[1] is not None else '> 60', 'atDeg': dmin[1], 'jumpSeatFrontY': r2(front),
            'helmSeatSweptMinY': r2(ymin), 'clearPlanWidthCm': r2(ymin - front), 'capsuleDiameterCm': 2 * L0['capsule']['radius']}
def sight_cam(S, sh, groups, step=2.0):
    T, own = S.tris(~np.isin(S.part, ['SM_TL26_Glass', 'SM_TL26_DoorHelm'])); m = near(T, np.array([840, -480, -15.0]), np.array([1160, -60, 300.0]), 0.0); T, own = T[m], own[m]; pc = S.piece[own]
    e = np.array(sh['eye'], float); f = np.array(sh['target'], float) - e; f /= np.linalg.norm(f); r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r); u = np.cross(r, f); th = np.tan(np.radians(sh['hfov']) / 2); tv = th * 9 / 16
    e1 = T[:, 1] - T[:, 0]; e2 = T[:, 2] - T[:, 0]; tvv = e - T[:, 0]; qv = np.cross(tvv, e1); out = {}
    for g, names in groups.items():
        Q = []; N = []
        for t in T[np.isin(pc, names)]:
            n = np.cross(t[1] - t[0], t[2] - t[0]); L = np.linalg.norm(n)
            if L < 1e-9: continue
            n = n / L; mm = max(2, int(max(np.linalg.norm(t[1] - t[0]), np.linalg.norm(t[2] - t[0])) / step) + 1)
            for a in range(mm + 1):
                for b in range(mm + 1 - a):
                    uu, vv = (a + 1 / 3) / (mm + 1), (b + 1 / 3) / (mm + 1)
                    if uu + vv < 1: Q.append(t[0] + uu * (t[1] - t[0]) + vv * (t[2] - t[0]) + 0.03 * n); N.append(n)
        if not Q: continue
        Q, N = np.array(Q), np.array(N); V = Q - e; zc = V @ f; Ln = np.linalg.norm(V, axis=1); face = -(V * N).sum(1) / Ln >= 0.1
        with np.errstate(divide='ignore', invalid='ignore'): xc = (V @ r) / zc / th; yc = (V @ u) / zc / tv
        idx = np.flatnonzero((zc > 0) & face & (np.abs(xc) <= 1) & (np.abs(yc) <= 1)); vis = 0; D = V[idx] / Ln[idx, None]
        for c in range(0, len(idx), 64):
            d = D[c:c + 64]; pv = np.cross(d[:, None, :], e2[None]); det = (e1[None] * pv).sum(2); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
            uu = (tvv[None] * pv).sum(2) * inv; vv = (d @ qv.T) * inv; t = (e2 * qv).sum(1)[None] * inv
            hit = ok & (uu >= -1e-9) & (vv >= -1e-9) & (uu + vv <= 1 + 1e-9) & (t > 1e-4); tt = np.where(hit, t, np.inf); k = tt.argmin(1); tm = tt[np.arange(len(d)), k]
            vis += int(sum(1 for j in range(len(d)) if not np.isfinite(tm[j]) or tm[j] >= Ln[idx[c + j]] - 0.06 or pc[k[j]] in names))
        out[g] = {'samples': len(Q), 'facingInFrame': int(len(idx)), 'visible': vis, 'share': round(vis / len(Q), 3)}
    return out
def seated(front):
    p = np.array(L0r['routes']['R2_pilot']['points'], float); Sx = np.concatenate([a + (b - a) * np.linspace(0, 1, max(2, int(np.linalg.norm(b - a)) + 1))[:, None] for a, b in zip(p, p[1:])])
    lo, hi = np.array([936.0, front]), np.array([969.0, front + 30.0]); d = float(np.linalg.norm(np.maximum(np.maximum(lo - Sx, Sx - hi), 0), axis=1).min())
    return {'legsBox': {'x': [936.0, 969.0], 'y': [r2(front), r2(front + 30.0)], 'z': [0.0, 45.0]}, 'R2axisDistanceCm': r2(d), 'R2marginToCapsuleCm': r2(d - L0['capsule']['radius'])}
R = {}
S0 = K.Pieces(os.path.join(W, 'data', 'pieces_now.npz')); S0.new = (S0.part == PT) & np.isin(S0.piece, ['helm_jump_seat', 'helm_jump_back'])
v0, b0, tip0 = K.pilot_zone_sight(S0, MECH, L0); v0d, b0d, _ = K.pilot_zone_sight(S0, MECH, L0, skip_parts=('SM_TL26_Glass',))
p0 = passage(S0)
R['now'] = {'routes': K.route_margins(S0, L0r, ROUTES, [PT]), 'passage': p0, 'sight': {'seatSkipped': int(v0.sum()), 'seatDrawn': int(v0d.sum()), 'of': len(v0)}, 'seated': seated(p0['jumpSeatFrontY']),
            'camera': sight_cam(S0, SH['full'], {'seat': ['helm_jump_seat', 'helm_jump_back']})}
print('now', json.dumps(R['now'], default=str)[:900], flush=True)
SB = {}
for tag in ('A', 'Bd', 'Bu'):
    S = K.Pieces(os.path.join(W, tag, 'data', 'pieces.npz')); SB[tag] = S; new = S.new; TN, ON = S.tris(new); TO, OO = S.tris(~new); r = {}; ver = tag[0]
    names = sorted(set(S.piece[new].tolist())); grp = {nm: TN[S.piece[ON] == nm] for nm in names}
    lo, hi = TN.reshape(-1, 3).min(0), TN.reshape(-1, 3).max(0); mN = near(TO, lo, hi, 2.0); TOn = TO[mN]; OOn = OO[mN]; st = {}
    for nm in names:
        g = grp[nm]; m = near(TOn, g.reshape(-1, 3).min(0), g.reshape(-1, 3).max(0), 1.0)
        for op in sorted(set(S.piece[OOn[m]].tolist())):
            c = K.crossings(g, TOn[m][S.piece[OOn[m]] == op])
            if c: st['%s x %s' % (nm, op)] = {'crossings': c, 'intended': op in SEATS and nm.startswith('helm_jump_mount')}
    r['static'] = {'pairs': st, 'ok': all(v['intended'] for v in st.values())}
    it = {}; IS = {tuple(sorted(p)) for p in INTENDED[ver]}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            c = K.crossings(grp[a], grp[b])
            if c: it['%s x %s' % (a, b)] = {'crossings': c, 'intended': tuple(sorted((a, b))) in IS}
    r['internal'] = {'pairs': it, 'ok': all(v['intended'] for v in it.values())}
    rm = K.route_margins(S, L0r, ROUTES, [PT]); r['routes'] = rm
    rok = all(rm[k]['marginToCapsuleCm'] >= min(R['now']['routes'][k]['marginToCapsuleCm'], 3.0) - 1e-6 for k in rm)
    V = TN.reshape(-1, 3); hood = np.isin(S.piece[ON], ['helm_jump_mount_hood']); VH = TN[~hood].reshape(-1, 3); wl = np.array([wall(z) for z in V[:, 2]])
    fp = {'x': [r2(V[:, 0].min()), r2(V[:, 0].max())], 'frontY': r2(V[:, 1].max()), 'maxZ': r2(V[:, 2].max()), 'maxZoutsideHood': r2(VH[:, 2].max()), 'maxIntoLinerCm': r2((wl - V[:, 1]).max())}
    fp['ok'] = fp['x'][0] >= 925.0 and fp['x'][1] <= 980.0 and fp['frontY'] <= -356.0 and fp['maxZ'] <= 140.0 + 1e-6 and fp['maxIntoLinerCm'] <= 0.25
    r['footprint'] = fp
    ps = passage(S); ps['ok'] = ps['crossings'] == 0 and ps['clearPlanWidthCm'] >= p0['clearPlanWidthCm'] - 1e-6; r['passage'] = ps
    v1, b1, tip1 = K.pilot_zone_sight(S, MECH, L0); v1d, b1d, _ = K.pilot_zone_sight(S, MECH, L0, skip_parts=('SM_TL26_Glass',))
    r['sight'] = {'seatSkipped': int(v1.sum()), 'seatDrawn': int(v1d.sum()), 'of': len(v1), 'blocking': b1d, 'probeTipSeen': tip1, 'ok': int(v1.sum()) == R['now']['sight']['seatSkipped'] and int(v1d.sum()) == R['now']['sight']['seatDrawn']}
    r['seated'] = seated(fp['frontY'])
    cg = {'mount': ['helm_jump_mount_plate', 'helm_jump_mount_hood'], 'cushion': ['helm_jump_cushion'], 'backPad': ['helm_jump_back_pad']}
    cg.update({'shell': ['helm_jump_shell'], 'foldsTabs': ['helm_jump_fold', 'helm_jump_tab']} if ver == 'A' else {'tray': ['helm_jump_tray'], 'arms': ['helm_jump_arm'], 'hingeSeats': ['helm_jump_hinge_seat', 'helm_jump_hinge_tube_rnd'], 'catches': ['helm_jump_catch']})
    r['camera'] = sight_cam(S, SH['full'], cg)
    mc, cop = K.mesh_checks(S); r['mesh'] = {'minCross2': mc, 'coplanar': cop, 'ok': mc >= 1e-8 and not cop.get('pairsAbove1mm2')}
    r['ok'] = r['static']['ok'] and r['internal']['ok'] and rok and fp['ok'] and ps['ok'] and r['sight']['ok'] and r['mesh']['ok']; r['routesOk'] = rok
    R[tag] = r
    print(tag, 'ok', r['ok'], 'routesOk', rok, {k: v['marginToCapsuleCm'] for k, v in rm.items() if v['nearestNewPiece']}, '\n footprint', fp, '\n passage', ps, '\n sight', r['sight'], '\n seated', r['seated'],
          '\n camera', {k: v['share'] for k, v in r['camera'].items()}, '\n static', {k: (v['crossings'], v['intended']) for k, v in st.items()},
          '\n internal (not intended)', {k: v['crossings'] for k, v in it.items() if not v['intended']}, '\n mesh', r['mesh'], flush=True)
# fold sweep of B: moving faces = new faces that differ between Bd and Bu
Sd, Su = SB['Bd'], SB['Bu']; nd = np.flatnonzero(Sd.new); nu = np.flatnonzero(Su.new); assert len(nd) == len(nu)
mov = np.zeros(len(Sd.n), bool)
for i, j in zip(nd, nu):
    if not np.allclose(Sd.pts[Sd.off[i]:Sd.off[i + 1]], Su.pts[Su.off[j]:Su.off[j + 1]]): mov[i] = True
TMv, OMv = Sd.tris(mov); TF, OF = Sd.tris(~mov & ~np.isin(Sd.part, ['SM_TL26_Glass'])); TF, OF = TF[near(TF, np.array([900, -420, 20.0]), np.array([1000, -340, 100.0]), 0.0)], OF[near(TF, np.array([900, -420, 20.0]), np.array([1000, -340, 100.0]), 0.0)]
y0, z0 = -403.5, 43.5; fold = collections.Counter(); unexpected = collections.Counter()
for deg in np.arange(0.0, 90.0001, 3.0):
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg)); Tm = TMv.copy(); yy = Tm[:, :, 1] - y0; zz = Tm[:, :, 2] - z0; Tm[:, :, 1] = y0 + c * yy - s * zz; Tm[:, :, 2] = z0 + s * yy + c * zz
    for mp in sorted(set(Sd.piece[OMv].tolist())):
        A = Tm[Sd.piece[OMv] == mp]
        for fp_ in sorted(set(Sd.piece[OF].tolist())):
            k = K.crossings(A, TF[Sd.piece[OF] == fp_])
            if k:
                fold['%s x %s' % (mp, fp_)] += k
                if not (mp == 'helm_jump_arm' and fp_ == 'helm_jump_hinge_tube_rnd'): unexpected['%s x %s @%d' % (mp, fp_, deg)] += k
R['foldB'] = {'stepsDeg': 3.0, 'poses': 31, 'movingFaces': int(mov.sum()), 'crossings': dict(fold), 'unexpected': dict(unexpected), 'ok': not unexpected}
print('fold', R['foldB'])
R['allPassed'] = R['A']['ok'] and R['Bd']['ok'] and R['Bu']['ok'] and R['foldB']['ok']
json.dump(R, open(os.path.join(W, 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('ALL', R['allPassed'])
