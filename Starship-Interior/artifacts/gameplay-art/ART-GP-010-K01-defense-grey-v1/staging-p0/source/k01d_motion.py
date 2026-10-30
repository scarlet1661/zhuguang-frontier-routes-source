# ART-GP-010-P0 (Claude): CPU motion study of the turret at both candidate sites - exact clearances (k01d_geom: SAT overlap + exact triangle
# distance, no point sampling) of every part against the current-import ship by protected class and against the C2 / A2 / A2f boxes, plus
# part-to-part clearances, over
#   * the aim grid at S = 0: yaw -175..175 x elevation -5..75, 5 deg steps (prototype limits, not a firing arc)
#   * stow paths S 0 -> 1 (step 0.01) from 27 held aims (yaw -175..175 x elevation -5 / 35 / 75)
#   * the stop / reverse demo (stow to 0.62, hold, reverse to 0.2, hold, stow to 1) also keyed in the .blend
# Sampled values are exact at the samples. Between samples a conservative bound is used: a part point moves at most
#   delta = rYaw |dyaw| + rArm |darm| + rEl |delevation|     (radians, radii from this geometry: 'motionBounds')
# so clearance >= (c1 + c2 - delta) / 2 along a path segment and >= min(cell corners) - delta(half cell) inside an aim cell. Part pairs use
# the RELATIVE motion (joints between the two parts only). Wherever a bound is not positive the segment / cell is subdivided and the new
# samples are evaluated exactly (adaptive refinement, depth <= 6); the final bounds are reported. Four part pairs are separated for every
# joint value by planes that the joint motion cannot cross (z for the yaw bearing, y for the arm / carrier / barrel slabs, swept x / z for
# arm vs drum / rest); those proofs are computed from the meshes and reported as 'separation'.
# Usage: python k01d_motion.py <source dir> <work dir> --site T1|T2   (one site per process)   then   python k01d_motion.py <source dir> <work dir>
import sys, os, json, math, time, itertools
import numpy as np
SRC, WORK = sys.argv[1:3]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k01d_design as D, k01d_geom as G
SITES = json.load(open(os.path.join(WORK, 'data', 'sites.json'), encoding='utf-8'))
REF = json.load(open(os.path.join(WORK, 'data', 'reference.json'), encoding='utf-8'))
Z = np.load(os.path.join(WORK, 'data', 'ship-current-B.npz'))
SHIP, CAT, OBJ, NAMES = Z['tris'].astype(np.float64), Z['cat'].astype(int), Z['obj'], Z['names']
LABELS = [str(c) for c in Z['cats']] + ['C2', 'A2', 'A2f']; NL = len(LABELS)
DMAX, SELF_DMAX, DEPTH = 30.0, 30.0, 6
MOVING = ('yaw', 'arm', 'carrier', 'barrels')
SELF = [(a, b) for a, b in itertools.combinations(D.ORDER, 2) if (a, b) not in D.RIGID_PAIRS]
YAWS = list(range(-175, 176, 5)); ELS = list(range(-5, 76, 5))
STOW_AIMS = [(y, e) for y in (-175, -135, -90, -45, 0, 45, 90, 135, 175) for e in (-5, 35, 75)]
SR = None


def site_env(key):
    o = SITES[key]['originUeCm']; oB = np.array([o[0], -o[1], o[2]])
    T = SHIP - oB; lo, hi = T.min(1), T.max(1)
    keep = np.all(hi >= [-340, -340, -140], 1) & np.all(lo <= [340, 340, 340], 1)
    env, lab, obj = [T[keep]], [CAT[keep]], [OBJ[keep]]
    for k, tag in enumerate(('C2', 'A2', 'A2f')):
        c = REF['candidates'][tag]; mn, mx = np.array(c['ueMinCm']), np.array(c['ueMaxCm'])
        bl = np.array([mn[0] - o[0], -(mx[1] - o[1]), mn[2] - o[2]]); bh = np.array([mx[0] - o[0], -(mn[1] - o[1]), mx[2] - o[2]])
        bt = G.box_tris(bl, bh); env.append(bt); lab.append(np.full(len(bt), LABELS.index(tag))); obj.append(np.full(len(bt), -1 - k))
    return np.vstack(env), np.concatenate(lab), np.concatenate(obj)


def local_tris(key):
    P_ = D.parts(SITES[key]['plinth']['bottomVertexZSiteCm'])
    return {pid: np.vstack([s.V[D.tris_of(s.F)] for s in P_[pid]]) for pid in D.ORDER}, P_


def posed(L, j):
    W = D.world(j)
    return {pid: L[pid] @ W[pid][0].T + W[pid][1] for pid in D.ORDER}


def radii(L):
    """motion radii (cm): yaw body about the yaw axis; arm about the hinge; carrier / barrels about the trunnion (rho)"""
    rho = max(np.linalg.norm(L['carrier'].reshape(-1, 3), axis=1).max(), np.linalg.norm(L['barrels'].reshape(-1, 3), axis=1).max())
    return {'yawBody': float(np.linalg.norm(L['yaw'].reshape(-1, 3)[:, :2], axis=1).max()), 'arm': float(np.linalg.norm(L['arm'].reshape(-1, 3), axis=1).max()),
            'rho': float(rho), 'armLength': D.P['armL']}


def dj(j1, j2):
    return {k: abs(math.radians(j2[k] - j1[k])) for k in ('yaw', 'arm', 'pitch', 'elevation')}


def delta(R, pid, j1, j2):
    """absolute displacement bound of a part between two joint states (the carrier / barrels stay level-relative: pivot arc + rotation)"""
    d = dj(j1, j2)
    if pid == 'base':
        return 0.0
    if pid == 'yaw':
        return R['yawBody'] * d['yaw']
    if pid == 'arm':
        return R['arm'] * (d['yaw'] + d['arm'])                          # hinge on the yaw axis: horizontal radius <= |p - hinge|
    s = math.sin(math.radians(max(j1['arm'], j2['arm'])))
    return (R['rho'] + R['armLength'] * s) * d['yaw'] + R['armLength'] * d['arm'] + R['rho'] * d['elevation']


def delta_rel(R, a, b, j1, j2):
    """relative displacement bound of part b seen from part a (only the joints between them move b relative to a)"""
    if a == 'base':
        return delta(R, b, j1, j2)
    d = dj(j1, j2)
    if (a, b) == ('yaw', 'arm'):
        return R['arm'] * d['arm']
    if a == 'yaw':
        return R['armLength'] * d['arm'] + R['rho'] * d['elevation']
    if a == 'arm':
        return R['rho'] * d['pitch']
    raise KeyError((a, b))


def separation(P_):
    """plane separations valid for every joint value (computed from the meshes)"""
    sh = {pid: {s.name: s.V for s in P_[pid]} for pid in D.ORDER}
    out = {}
    base_top = max(V[:, 2].max() for V in sh['base'].values()); yaw_bot = D.OFFSET['yaw'][2] + min(V[:, 2].min() for V in sh['yaw'].values())
    out['base|yaw'] = {'plane': 'z (site frame)', 'gapCm': round(yaw_bot - base_top, 4), 'why': 'yaw rotates about Z: z of every point is unchanged'}
    cy = max(np.abs(V[:, 1]).max() for V in sh['carrier'].values()); ay = min(np.abs(V[:, 1]).min() for V in sh['arm'].values())
    by = max(np.abs(V[:, 1]).max() for V in sh['barrels'].values()); ayx = max(np.abs(V[:, 1]).max() for V in sh['arm'].values())
    out['arm|carrier'] = {'plane': 'y = +-(carrier |y| max .. arm |y| min)', 'gapCm': round(ay - cy, 4), 'why': 'pitch and arm rotate about Y: y is unchanged'}
    out['arm|barrels'] = {'plane': 'y', 'gapCm': round(ay - by, 4), 'why': 'as arm|carrier'}
    # yaw | arm: per shell. Arm points in the yaw frame for a in [0, 90] deg, swept at 0.01 deg with a Lipschitz margin r * half step
    A = np.vstack(list(sh['arm'].values())); r = np.linalg.norm(A, axis=1).max(); step = math.radians(0.01); hz = D.OFFSET['arm'][2]
    zmin, xmax = 1e9, -1e9
    for a in np.arange(0.0, 90.0 + 1e-9, 0.01):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        x = A[:, 0] * c - A[:, 2] * s; z = A[:, 0] * s + A[:, 2] * c
        zmin = min(zmin, z.min()); xmax = max(xmax, x.max())
    zmin -= r * step / 2; xmax += r * step / 2
    drum_top = sh['yaw']['drum'][:, 2].max(); rest_x = sh['yaw']['barrel_rest'][:, 0].min()
    brk_y = min(np.abs(sh['yaw'][n][:, 1]).min() for n in sh['yaw'] if n.startswith('bracket'))
    out['yaw|arm'] = {'plane': 'per shell: drum z / brackets y / rest x (yaw frame)', 'gapCm': round(min(zmin + hz - drum_top, brk_y - ayx, rest_x - xmax), 4),
                      'detail': {'drumVsArmZ': round(zmin + hz - drum_top, 4), 'bracketsVsArmY': round(brk_y - ayx, 4), 'restVsArmX': round(rest_x - xmax, 4)},
                      'why': 'arm rotates about Y through the hinge: y unchanged; x / z extremes swept over 0..90 deg at 0.01 deg with margin'}
    return out


def evaluate(L, env, lab, j, cache):
    P_ = posed(L, j); out = {'env': {}, 'pair': {}, 'ov': {}, 'self': {}}
    for pid in D.ORDER:
        r = lambda v: round(float(v), 9)
        ck = {'base': ('base',), 'yaw': ('yaw', r(j['yaw'])), 'arm': ('arm', r(j['yaw']), r(j['arm']))}.get(pid)
        if ck is not None and ck in cache:
            b, p, n = cache[ck]
        else:
            b, p, n = G.soup_labels(P_[pid], env, lab, NL, DMAX)
            if ck is not None:
                cache[ck] = (b, p, n)
        out['env'][pid] = np.minimum(b, DMAX); out['pair'][pid] = p; out['ov'][pid] = n
    for a, b_ in SELF:
        rr = G.soup(P_[a], P_[b_], SELF_DMAX)
        out['self'][a + '|' + b_] = 0.0 if rr['overlaps'] else (min(SELF_DMAX, rr['min']) if rr['min'] is not None else SELF_DMAX)
    return out


def objname(ob):
    return ('C2', 'A2', 'A2f')[-1 - ob] + ' box (TRANSIT r4)' if ob < 0 else str(NAMES[ob])


def run_site(key):
    t0 = time.time(); env, lab, eobj = site_env(key); L, PSH = local_tris(key); R = radii(L); SEP = separation(PSH)
    cache, evc = {}, {}
    best = {(pid, l): (DMAX, None, None) for pid in D.ORDER for l in range(NL)}; ovs = []; selfbest = {a + '|' + b: (SELF_DMAX, None) for a, b in SELF}
    lb = {(pid, l): DMAX for pid in D.ORDER for l in range(NL)}; lbself = {k: SELF_DMAX for k in selfbest}
    cell_lb = dict(lb); cell_self = dict(lbself); stats = {'evaluations': 0, 'segmentSplits': 0, 'cellSplits': 0, 'unresolvedSegments': 0, 'unresolvedCells': 0}
    PROVED = {k for k, v in SEP.items() if v['gapCm'] > 0}

    def ev_at(j, tag):
        k = tuple(round(float(j[x]), 9) for x in ('yaw', 'arm', 'pitch', 'elevation'))
        if k not in evc:
            e = evaluate(L, env, lab, j, cache); evc[k] = e; stats['evaluations'] += 1
            for pid in D.ORDER:
                for l in range(NL):
                    v = float(e['env'][pid][l])
                    if v < best[(pid, l)][0]:
                        pr = e['pair'][pid][l]; best[(pid, l)] = (v, tag, objname(int(eobj[pr[1]])) if pr else None)
                    if e['ov'][pid][l]:
                        ovs.append({'pose': tag, 'part': pid, 'label': LABELS[l], 'overlappingTrianglePairs': int(e['ov'][pid][l]),
                                    'object': objname(int(eobj[e['pair'][pid][l][1]])) if e['pair'][pid][l] else None, 'joints': {x: round(v_, 4) for x, v_ in j.items()}})
            for kk, v in e['self'].items():
                if v < selfbest[kk][0]:
                    selfbest[kk] = (v, tag)
        return evc[k]

    def seg_bounds(j1, e1, j2, e2):
        envb = {(pid, l): (float(e1['env'][pid][l]) + float(e2['env'][pid][l]) - delta(R, pid, j1, j2)) / 2 for pid in D.ORDER for l in range(NL)}
        selb = {}
        for kk in lbself:
            a, b_ = kk.split('|'); selb[kk] = (e1['self'][kk] + e2['self'][kk] - delta_rel(R, a, b_, j1, j2)) / 2
        return envb, selb

    def path(S0, S1, aim, tag, depth=0):
        j1, j2 = D.stow_joints(S0, aim), D.stow_joints(S1, aim)
        e1, e2 = ev_at(j1, '%s S=%.4f' % (tag, S0)), ev_at(j2, '%s S=%.4f' % (tag, S1))
        envb, selb = seg_bounds(j1, e1, j2, e2)
        bad = any(v <= 0 for v in envb.values()) or any(v <= 0 for k, v in selb.items() if k not in PROVED)
        if bad and depth < DEPTH:
            stats['segmentSplits'] += 1; Sm = (S0 + S1) / 2
            path(S0, Sm, aim, tag, depth + 1); path(Sm, S1, aim, tag, depth + 1); return
        if bad:
            stats['unresolvedSegments'] += 1
        for k, v in envb.items():
            lb[k] = min(lb[k], v)
        for k, v in selb.items():
            lbself[k] = min(lbself[k], v)

    def generic_path(js, tags):
        for (j1, t1), (j2, t2) in zip(zip(js, tags), zip(js[1:], tags[1:])):
            e1, e2 = ev_at(j1, t1), ev_at(j2, t2); envb, selb = seg_bounds(j1, e1, j2, e2)
            for k, v in envb.items():
                lb[k] = min(lb[k], v)
            for k, v in selb.items():
                lbself[k] = min(lbself[k], v)

    def cell(y0, y1, e0, e1, depth=0):
        cs = [ev_at(D.stow_joints(0.0, (y, e)), 'aim y%+.3f e%+.3f' % (y, e)) for y in (y0, y1) for e in (e0, e1)]
        h = {'yaw': 0.0, 'arm': 0.0, 'pitch': 0.0, 'elevation': 0.0}; q = {'yaw': (y1 - y0) / 2, 'arm': 0.0, 'pitch': (e1 - e0) / 2, 'elevation': (e1 - e0) / 2}
        envb = {(pid, l): min(float(c['env'][pid][l]) for c in cs) - delta(R, pid, h, q) for pid in D.ORDER for l in range(NL)}
        selb = {}
        for kk in lbself:
            a, b_ = kk.split('|'); selb[kk] = min(c['self'][kk] for c in cs) - delta_rel(R, a, b_, h, q)
        bad = any(v <= 0 for v in envb.values()) or any(v <= 0 for k, v in selb.items() if k not in PROVED)
        if bad and depth < DEPTH:
            stats['cellSplits'] += 1; ym, em = (y0 + y1) / 2, (e0 + e1) / 2
            for a_, b_ in ((y0, ym), (ym, y1)):
                for c_, d_ in ((e0, em), (em, e1)):
                    cell(a_, b_, c_, d_, depth + 1)
            return
        if bad:
            stats['unresolvedCells'] += 1
        for k, v in envb.items():
            cell_lb[k] = min(cell_lb[k], v)
        for k, v in selb.items():
            cell_self[k] = min(cell_self[k], v)

    amap = np.zeros((len(ELS), len(YAWS)))
    for iy, y in enumerate(YAWS):
        for ie, e in enumerate(ELS):
            ev = ev_at(D.stow_joints(0.0, (y, e)), 'aim y%+.3f e%+.3f' % (y, e)); amap[ie, iy] = min(float(ev['env'][pid].min()) for pid in MOVING)
    for iy in range(len(YAWS) - 1):
        for ie in range(len(ELS) - 1):
            cell(YAWS[iy], YAWS[iy + 1], ELS[ie], ELS[ie + 1])
    print(key, 'aim grid', stats, round(time.time() - t0, 1), flush=True)
    curves = {}
    for aim in STOW_AIMS:
        Ss = [round(float(s), 4) for s in np.linspace(0, 1, 101)]; tag = 'stow from aim y%+d e%+d' % aim
        for S0, S1 in zip(Ss, Ss[1:]):
            path(S0, S1, aim, tag)
        curves['y%+d e%+d' % aim] = [round(min(float(ev_at(D.stow_joints(S, aim), '%s S=%.4f' % (tag, S))['env'][pid].min()) for pid in MOVING), 3) for S in Ss]
    print(key, 'stow paths', stats, round(time.time() - t0, 1), flush=True)
    aim = {'T1': (40.0, 25.0), 'T2': (-35.0, 20.0)}[key]
    js = [D.stow_joints(S, aim) for S in SR]; tags = ['stop/reverse frame %d S=%.2f' % (i + 1, S) for i, S in enumerate(SR)]
    generic_path(js, tags)
    series = [{'frame': i + 1, 'S': S, **{k: round(v, 4) for k, v in j.items()}, 'minClearanceCm': round(min(float(ev_at(j, t)['env'][pid].min()) for pid in MOVING), 3)}
              for i, (S, j, t) in enumerate(zip(SR, js, tags))]
    steps = [max(abs(b[k] - a[k]) for k in ('yaw', 'arm', 'pitch', 'elevation')) for a, b in zip(series, series[1:])]
    dS = [abs(b['S'] - a['S']) for a, b in zip(series, series[1:])]
    holds = [s for s, d in zip(steps, dS) if d == 0]
    sg = [math.copysign(1, b - a) for a, b in zip(SR, SR[1:]) if b != a]
    cont = {'maxJointStepDeg': round(max(steps), 4), 'maxJointStepPerDS': round(max(s / d for s, d in zip(steps, dS) if d > 0), 3), 'stepsWhileHeldDeg': round(max(holds) if holds else 0.0, 6),
            'heldFrames': len(holds), 'reversals': sum(1 for a, b in zip(sg, sg[1:]) if a != b), 'startEnd': [SR[0], SR[-1]]}
    o = np.array(SITES[key]['originUeCm'])

    def ue_box(P_, parts):
        V = np.vstack([P_[pid].reshape(-1, 3) for pid in parts]); U = V * [1, -1, 1] + o; return [U.min(0).round(3).tolist(), U.max(0).round(3).tolist()]
    lo, hi, hr, zmax = np.full(3, 1e9), np.full(3, -1e9), 0.0, -1e9
    for jj in [D.stow_joints(0.0, (y, e)) for y in YAWS for e in ELS] + [D.stow_joints(float(S), a) for a in STOW_AIMS for S in np.linspace(0, 1, 101)]:
        P_ = posed(L, jj); V = np.vstack([P_[pid].reshape(-1, 3) for pid in MOVING])
        lo = np.minimum(lo, V.min(0)); hi = np.maximum(hi, V.max(0)); hr = max(hr, float(np.hypot(V[:, 0], V[:, 1]).max())); zmax = max(zmax, float(V[:, 2].max()))
    full = np.array([[lo[0], -hi[1], lo[2]], [hi[0], -lo[1], hi[2]]]) + o
    stowP = posed(L, D.stow_joints(1.0))
    env_rep = {'stowedUeCm': ue_box(stowP, D.ORDER), 'deployedReadyUeCm': ue_box(posed(L, D.stow_joints(0.0)), D.ORDER),
               'fullMotionMovingPartsUeCm': full.round(3).tolist(), 'maxHorizontalRadiusFromAxisCm': round(hr, 3), 'maxHeightAboveMountingPlaneCm': round(zmax, 3),
               'stowedHeightAboveMountingPlaneCm': round(float(np.vstack([stowP[p].reshape(-1, 3) for p in MOVING])[:, 2].max()), 3),
               'note': 'closed (stowed) bounds are not full-motion bounds; full motion = aim grid + 27 stow paths (sample hull, swept radius from the same samples)'}
    res = {'labels': LABELS, 'environmentTriangles': int(len(env)), 'motionBounds': R, 'refinement': stats, 'separation': SEP,
           'byLabel': {}, 'self': {}, 'overlaps': ovs[:200], 'overlapCount': len(ovs), 'envelope': env_rep, 'stowCurves': curves,
           'stopReverse': {'series': series, 'continuity': cont}, 'aimMap': {'yaw': YAWS, 'elevation': ELS, 'minClearanceCm': amap.round(3).tolist()}}
    for l, name in enumerate(LABELS):
        res['byLabel'][name] = {pid: {'sampledMinCm': None if best[(pid, l)][0] >= DMAX else round(best[(pid, l)][0], 4), 'atPose': best[(pid, l)][1], 'nearestObject': best[(pid, l)][2],
                                      'pathLowerBoundCm': round(lb[(pid, l)], 4), 'aimCellLowerBoundCm': round(cell_lb[(pid, l)], 4)} for pid in D.ORDER}
    for k in selfbest:
        res['self'][k] = {'sampledMinCm': round(selfbest[k][0], 4), 'atPose': selfbest[k][1], 'pathLowerBoundCm': round(lbself[k], 4), 'aimCellLowerBoundCm': round(cell_self[k], 4),
                          'separationProof': SEP.get(k)}
    print(key, 'done', round(time.time() - t0, 1), 'overlaps', len(ovs), stats, flush=True)
    return res


if __name__ == '__main__' and '--site' in sys.argv:
    key = sys.argv[sys.argv.index('--site') + 1]
    B = json.load(open(os.path.join(WORK, 'data', 'build-report.json'), encoding='utf-8')); SR = B['demoFrames']['S']
    json.dump(run_site(key), open(os.path.join(WORK, 'data', 'motion-%s.json' % key), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('K01D_MOTION_SITE_OK', key, flush=True)
elif __name__ == '__main__':
    out = {'schema': 'k01def-motion/1', 'method': 'exact triangle overlap (SAT) and triangle-triangle distance at every sample; between samples clearance >= (c1 + c2 - delta) / 2 '
                                                  'per path segment and >= min corner - delta(half cell) per aim cell, delta from motionBounds (part pairs: relative joints only); '
                                                  'non-positive bounds trigger adaptive subdivision with exact evaluation (depth <= %d); values above dmaxCm are clipped' % DEPTH,
           'dmaxCm': DMAX, 'selfDmaxCm': SELF_DMAX, 'aimGrid': {'yaw': [YAWS[0], YAWS[-1], 5], 'elevation': [ELS[0], ELS[-1], 5]},
           'stowAims': STOW_AIMS, 'stowSamples': 101, 'limits': D.LIMITS, 'sites': {}}
    for key in ('T1', 'T2'):
        out['sites'][key] = json.load(open(os.path.join(WORK, 'data', 'motion-%s.json' % key), encoding='utf-8'))
    json.dump(out, open(os.path.join(WORK, 'data', 'motion.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('K01D_MOTION_OK', flush=True)
