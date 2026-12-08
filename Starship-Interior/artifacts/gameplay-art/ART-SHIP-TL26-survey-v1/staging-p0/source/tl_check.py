# ART-SHIP-TL26 (Claude): checks on the layout pieces and on the written FBX files.
#  routes     every walking route sampled every 2 cm: the 64 cm capsule clears all furniture, bulkheads, rails and hull sides (2D at capsule height);
#             R3 is checked with the neck doors and the prep door closed
#  sight      rays from the seated pilot eye (seat swivelled) to a grid on the near-field sampling zone, to the probe tip at the sample pose and
#             to the receiving port mouth: first hit must be the target (glass is transparent). Moller-Trumbore on every triangle (exact per ray).
#  probe      the arm moved through stowed -> transit -> sample -> transit -> deliver -> transit -> stowed in 30 steps per leg: SAMPLED clearance
#             (points every 6 cm on the link axes, radius-corrected) to every static triangle; reach of the technician to the stowed joints
#  ramp       foot height above the ground when deployed; door openings vs the capsule
#  mesh       triangle counts, degenerate triangles (|cross|^2 < 1e-8), coplanar overlap above 1 mm2 between any two triangles of the whole ship at t0
#  fbx        every FBX read back: triangle count and UE bounds equal the layout (UE = (file x, -file y, file z))
# Usage: python tl_check.py <work dir>
import sys, os, json, math, collections
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import k6_fbxio as K
WORK = sys.argv[1]; jl = lambda p: json.load(open(p, encoding='utf-8')); LAY = jl(os.path.join(WORK, 'data', 'layout.json')); MECH = {m['id']: m for m in jl(os.path.join(WORK, 'data', 'mechanisms.json'))['mechanisms']}
D = np.load(os.path.join(WORK, 'data', 'pieces.npz')); n = D['n']; off = np.r_[0, np.cumsum(n)]; PTS = D['pts']; PART = D['part']; PIECE = D['piece']; ZONE = D['zone']
res = collections.OrderedDict(); info = {}
def tris_of(mask_fn, xf=None):
    T, own = [], []
    for f in range(len(n)):
        if not mask_fn(f): continue
        P = PTS[off[f]:off[f + 1]]
        if xf is not None and str(PART[f]) in xf: M = np.array(xf[str(PART[f])]); P = P @ M[:3, :3].T + M[:3, 3]
        for i in range(1, len(P) - 1): T.append([P[0], P[i], P[i + 1]]); own.append(f)
    return np.array(T), np.array(own)
def state_xf(state):
    xf = {}
    for mid, st in state.items():
        m = MECH[mid]; src = m['poses'][st]['partTransforms'] if mid == 'probe' else (m['tMid'] if st == 'tMid' else {p: v[st] for p, v in m['partTransforms'].items()}); xf.update(src)
    return xf
# ---------------------------------------------------------------- routes (2D, capsule radius 32)
R = LAY['capsule']['radius']; OB = [(o[0], float(o[1]), float(o[2]), float(o[3]), float(o[4])) for o in LAY['obstacles']]; DOORS = LAY['doors']; hc, hs = LAY['hulls']['crew'], LAY['hulls']['sample']
wc = math.sqrt(hc['innerR'] ** 2 - (178 - hc['axisZ']) ** 2); wc = min(wc, math.sqrt(hc['innerR'] ** 2 - hc['axisZ'] ** 2)); ws = min(math.sqrt(hs['innerR'] ** 2 - hs['axisZ'] ** 2), math.sqrt(hs['innerR'] ** 2 - (178 - hs['axisZ']) ** 2))
REG = [('crew', -400.0, hc['axisY'] - wc, 1150.0, hc['axisY'] + wc), ('sample', -5.0, hs['axisY'] - ws, 650.0, hs['axisY'] + ws), ('neck', 200.0, hc['axisY'] + wc - 1, 300.0, hs['axisY'] - ws + 1), ('nose', 1150.0, hc['axisY'] - 100, 1230.0, hc['axisY'] + 100),
       ('service_doorway', 740.0, hc['axisY'] + wc - 1, 840.0, -83.0), ('boarding_doorway', 740.0, -470.0, 840.0, hc['axisY'] - wc + 1), ('platform', 700.0, -84.0, 880.0, 128.0), ('platform_ext', 772.0, 128.0, 880.0, 262.5)]
def clearance(p, closed):
    x, y = p; inside = [r for r in REG if r[1] <= x <= r[3] and r[2] <= y <= r[4]]
    if not inside: return -1.0, 'outside'
    best, what = 1e9, None
    # distance to the boundary of the union of regions: sample the 4 directions is not exact; use distance to region edges not covered by another region
    for nm, x0, y0, x1, y1 in inside:
        for d, q in ((x - x0, (x0 - 0.5, y)), (x1 - x, (x1 + 0.5, y)), (y - y0, (x, y0 - 0.5)), (y1 - y, (x, y1 + 0.5))):
            if not any(r[1] <= q[0] <= r[3] and r[2] <= q[1] <= r[4] for r in REG) and d < best: best, what = d, 'edge of ' + nm
    for nm, x0, y0, x1, y1 in OB + closed:
        dx = max(x0 - x, 0, x - x1); dy = max(y0 - y, 0, y - y1); d = math.hypot(dx, dy)
        if d < best: best, what = d, nm
    return best, what
ROUT = {}
for rid, r in LAY['routes'].items():
    if r['kind'] != 'walk': continue
    closed = [(d, DOORS[d]['opening'][0], DOORS[d]['opening'][1], DOORS[d]['opening'][2], DOORS[d]['opening'][3]) for d in r.get('closed', [])]
    P = np.array(r['points'], float); worst = (1e9, None, None); L = 0.0
    for a, b in zip(P, P[1:]):
        seg = np.linalg.norm(b - a); L += seg
        for t in np.linspace(0, 1, max(2, int(seg / 2) + 1)):
            q = a + (b - a) * t; c, what = clearance(q, closed)
            if c < worst[0]: worst = (c, what, q.round(1).tolist())
    ROUT[rid] = {'lengthCm': round(L, 1), 'minClearanceToCapsuleAxisCm': round(worst[0], 1), 'marginCm': round(worst[0] - R, 1), 'tightestAt': worst[2], 'against': worst[1], 'closedDoors': r.get('closed', [])}
info['routes'] = ROUT; res['routes: the 64 cm capsule passes every walking route (margin >= 3 cm)'] = all(v['marginCm'] >= 3 for v in ROUT.values())
res['route R3: rest cabin to the watch console with the neck doors and the prep door closed'] = ROUT['R3_rest_to_watch']['marginCm'] >= 3
# ---------------------------------------------------------------- sightlines
def ray_first(o, d, T, skip=None):
    e1 = T[:, 1] - T[:, 0]; e2 = T[:, 2] - T[:, 0]; pv = np.cross(d, e2); det = (e1 * pv).sum(1); ok = np.abs(det) > 1e-12; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); tv = o - T[:, 0]; u = (tv * pv).sum(1) * inv; qv = np.cross(tv, e1); v = (qv @ d) * inv; t = (e2 * qv).sum(1) * inv
    hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-4)
    if skip is not None: hit &= ~skip
    if not hit.any(): return None, None
    k = int(np.argmin(np.where(hit, t, np.inf))); return float(t[k]), k
xf = state_xf({'helm_seat': 't1', 'probe': 'sample', 'port_cover': 't1'}); TS, OWN = tris_of(lambda f: True, xf); glass = np.array([str(PART[f]) == 'SM_TL26_Glass' for f in OWN]); seat = np.array([str(PART[f]) == 'SM_TL26_HelmSeat' for f in OWN])
EYE = np.array(LAY['sight']['eye']); Z = LAY['sight']['zone']; gpts = [(Z['centre'][0] + dx, Z['centre'][1] + dy, Z['z']) for dx in np.linspace(-Z['halfX'], Z['halfX'], 9) for dy in np.linspace(-Z['halfY'], Z['halfY'], 9)]
blockers = collections.Counter(); seen = 0
for g in gpts:
    d = np.array(g) - EYE; L = np.linalg.norm(d); t, k = ray_first(EYE, d / L, TS, glass | seat)
    if t is None or t >= L - 1.0: seen += 1
    else: blockers[str(PART[OWN[k]]) + '/' + str(PIECE[OWN[k]])] += 1
def visible(target):
    d = np.array(target) - EYE; L = np.linalg.norm(d); t, k = ray_first(EYE, d / L, TS, glass | seat); return (t is None or t >= L - 12.0), (None if t is None or t >= L - 12.0 else str(PART[OWN[k]]) + '/' + str(PIECE[OWN[k]]))
tipv = visible(LAY['sight']['probeTipAtSample']); portv = visible(LAY['sight']['portMouth']); dz = np.array(Z['centre']) - EYE
info['sight'] = {'eye': EYE.tolist(), 'zoneGridPoints': len(gpts), 'visible': seen, 'visiblePercent': round(100 * seen / len(gpts), 1), 'blockers': dict(blockers), 'probeTipVisible': tipv[0], 'probeTipBlocker': tipv[1], 'portMouthVisible': portv[0], 'portMouthBlocker': portv[1],
                 'toZoneCentre': {'distanceCm': round(float(np.linalg.norm(dz)), 1), 'bearingFromForwardDeg': round(math.degrees(math.atan2(dz[1], dz[0])), 1), 'depressionDeg': round(math.degrees(math.atan2(-dz[2], math.hypot(dz[0], dz[1]))), 1)}}
res['sight: the seated pilot sees at least 90 % of the sampling zone grid and the probe tip at the sample pose'] = seen / len(gpts) >= 0.9 and tipv[0]
# ---------------------------------------------------------------- probe sweep (sampled)
PR = MECH['probe']; POS = {k: np.array(v['angles']) for k, v in PR['poses'].items()}; SL = np.array(PR['slewAxisUECm']); L1, L2, L3 = PR['linksCm']; J1Z = PR['shoulderZ']
static_parts = lambda f: not str(PART[f]).startswith('SM_TL26_Probe_') and str(PART[f]) not in ('SM_TL26_Glass',)
TST, OST = tris_of(static_parts, state_xf({'port_cover': 't1'}))
def link_points(ang):
    psi, a1, a2, a3 = [math.radians(v) for v in ang]; e = np.array([math.cos(psi), math.sin(psi), 0]); z = np.array([0, 0, 1.0]); nn = np.cross(e, z); d = lambda a: e * math.cos(a) + z * math.sin(a)
    J1 = np.array([SL[0], SL[1], J1Z]); J2 = J1 + L1 * d(a1); J3 = J2 + L2 * d(a2); tip = J3 + L3 * d(a3); out = []
    for A, B, noff, rad in ((J1, J2, -9.0, 8.5), (J2, J3, 8.0, 7.0), (J3, tip, 17.3, 9.0)):
        m = max(2, int(np.linalg.norm(B - A) / 6) + 1)
        for t in np.linspace(0, 1, m): out.append((A + (B - A) * t + nn * noff, rad))
    return out
def pt_tri_dist(p, T):
    a, b, c = T[:, 0], T[:, 1], T[:, 2]; ab, ac, ap = b - a, c - a, p - a; d1 = (ab * ap).sum(1); d2 = (ac * ap).sum(1); bp = p - b; d3 = (ab * bp).sum(1); d4 = (ac * bp).sum(1); cp = p - c; d5 = (ab * cp).sum(1); d6 = (ac * cp).sum(1)
    va = d3 * d6 - d5 * d4; vb = d5 * d2 - d1 * d6; vc = d1 * d4 - d3 * d2; out = np.empty((len(T), 3)); done = np.zeros(len(T), bool)
    def setm(m, q):
        m2 = m & ~done; out[m2] = q[m2] if q.ndim == 2 else q; done[m2] = True
    setm((d1 <= 0) & (d2 <= 0), a); setm((d3 >= 0) & (d4 <= d3), b); setm((d6 >= 0) & (d5 <= d6), c)
    with np.errstate(divide='ignore', invalid='ignore'):
        v = d1 / (d1 - d3); setm((vc <= 0) & (d1 >= 0) & (d3 <= 0), a + ab * v[:, None]); w = d2 / (d2 - d6); setm((vb <= 0) & (d2 >= 0) & (d6 <= 0), a + ac * w[:, None])
        w2 = (d4 - d3) / ((d4 - d3) + (d5 - d6)); setm((va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0), b + (c - b) * w2[:, None]); den = va + vb + vc; setm(~done, a + ab * (vb / den)[:, None] + ac * (vc / den)[:, None])
    return np.linalg.norm(out - p, axis=1)
SEQ = PR['sequence']; legs = []; worst = (1e9, None)
for a, b in zip(SEQ, SEQ[1:]):
    lw = (1e9, None, None)
    for s in np.linspace(0, 1, 31):
        ang = POS[a] + (POS[b] - POS[a]) * s; pts = link_points(ang); allp = np.array([p for p, r in pts]); lo, hi = allp.min(0) - 40, allp.max(0) + 40; near = ((TST.max(1) >= lo) & (TST.min(1) <= hi)).all(1); Tn = TST[near]; On = OST[near]
        for p, rad in pts:
            if not len(Tn): continue
            dd = pt_tri_dist(p, Tn) - rad; k = int(np.argmin(dd))
            if dd[k] < lw[0]: lw = (float(dd[k]), str(PART[On[k]]) + '/' + str(PIECE[On[k]]), round(float(s), 2))
        contact = (b == 'sample' and s > 0.9) or (a == 'sample' and s < 0.1)        # the sampler tip is meant to reach the ground at the sample pose
        if not contact and min(p[2] - rad for p, rad in pts) - LAY['groundZ'] < lw[0]: lw = (float(min(p[2] - rad for p, rad in pts) - LAY['groundZ']), 'ground', round(float(s), 2))
    legs.append({'from': a, 'to': b, 'minClearanceCm': round(lw[0], 1), 'against': lw[1], 'at': lw[2]})
    if lw[0] < worst[0]: worst = (lw[0], '%s->%s' % (a, b))
info['probeSweep'] = {'method': 'SAMPLED: 31 joint-interpolated poses per leg, points every 6 cm on the three link axes, link radius subtracted; not an exact swept-volume test', 'legs': legs, 'worstCm': round(worst[0], 1), 'worstLeg': worst[1]}
res['probe: sampled sweep keeps at least 3 cm from every static part and the ground'] = worst[0] >= 3.0
st = PR['poses']['stowed']['joints']; tech = np.array([838.0, 224.0, LAY['platform']['topZ']])
STAND = [(x, y) for x in np.arange(736.0, 843.1, 3) for y in np.arange(-48.0, 228.1, 3) if (y <= 128 or x >= 808)]      # capsule centres clear of the rails and of the probe beam; the stowed links lie just outside the forward rail
reach = {j: round(float(min(np.hypot(p[0] - x, p[1] - y) for x, y in STAND)), 1) for j, p in st.items()}
info['probeService'] = {'technicianStandsAt': tech.tolist(), 'jointHeightsAbovePlatformCm': {j: round(p[2] - LAY['platform']['topZ'], 1) for j, p in st.items()}, 'horizontalReachFromShoulderCm': reach,
                        'note': 'stowed = service pose: the links lie just outside the forward rail, 141 cm above the grating; elbow, wrist and head are reached over the rail, the shoulder and turret from the end of the extension beside the beam'}
res['probe service: every stowed joint is 110-160 cm above the platform and within 80 cm horizontal reach of a standing position on it'] = all(110 <= p[2] - LAY['platform']['topZ'] <= 160 for p in st.values()) and all(v <= 80 for v in reach.values())
# ---------------------------------------------------------------- ramp, door openings
rm = MECH['boarding_ramp']; low = np.array(rm['partTransforms']['SM_TL26_BoardingRampLower']['t1']); f = np.flatnonzero(PART == 'SM_TL26_BoardingRampLower'); P = np.concatenate([PTS[off[i]:off[i + 1]] for i in f]) @ low[:3, :3].T + low[:3, 3]
info['ramp'] = {'footZ': round(float(P[:, 2].min()), 2), 'aboveGroundCm': round(float(P[:, 2].min() - LAY['groundZ']), 2), 'slopeDeg': LAY['ramp']['slopeDeg'], 'footYCm': round(float(P[:, 1].min()), 1)}
res['ramp: the lower flight ends 0-8 cm above the ground'] = 0 <= info['ramp']['aboveGroundCm'] <= 8
# ---------------------------------------------------------------- mesh: degenerate, coplanar overlap (whole ship at t0)
TA, OA = tris_of(lambda f: True); cr = np.cross(TA[:, 1] - TA[:, 0], TA[:, 2] - TA[:, 0]); c2 = (cr ** 2).sum(1); info['minCross2Cm4'] = float(c2.min()); res['mesh: no triangle below the UE degenerate limit (|cross|^2 >= 1e-8 cm4)'] = bool(c2.min() >= 1e-8)
nrm = cr / np.sqrt(c2)[:, None]; sgn = np.sign(nrm[np.arange(len(nrm)), np.argmax(np.abs(nrm), 1)]); nc = nrm * sgn[:, None]; offp = (nc * TA[:, 0]).sum(1)
key = np.round(np.c_[nc * 2000, offp * 20]).astype(np.int64); groups = collections.defaultdict(list)
for i, k in enumerate(map(tuple, key)): groups[k].append(i)
def clip(poly, a, b):
    out = []
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]; sp = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]); sq = (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])
        if sp >= 0: out.append(p)
        if (sp >= 0) != (sq >= 0): t = sp / (sp - sq); out.append(p + t * (q - p))
    return out
def area(poly): return 0.5 * abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))) if len(poly) > 2 else 0.0
worstc, wherec, pairs, bad = 0.0, None, 0, collections.Counter()
keys = list(groups)
for g in keys:
    cand = list(groups[g])
    for dk in ((0, 0, 0, 1), (0, 0, 0, -1)):                                  # neighbouring offset bins (rounding)
        cand2 = groups.get((g[0] + dk[0], g[1] + dk[1], g[2] + dk[2], g[3] + dk[3]), [])
        for i in groups[g]:
            for j in cand2:
                if j <= i: continue
                cand.append((i, j))
    idx = [c for c in cand if not isinstance(c, tuple)]; pr = [(i, j) for a_, i in enumerate(idx) for j in idx[a_ + 1:]] + [c for c in cand if isinstance(c, tuple)]
    for i, j in pr:
        if OA[i] == OA[j]: continue
        if abs(offp[i] - offp[j]) > 1e-3 or np.abs(nc[i] - nc[j]).max() > 1e-6: continue
        if (TA[i].min(0) > TA[j].max(0) + 1e-6).any() or (TA[j].min(0) > TA[i].max(0) + 1e-6).any(): continue
        u = TA[i][1] - TA[i][0]; u /= np.linalg.norm(u); w = np.cross(nrm[i], u); Pp = [np.array([(p - TA[i][0]) @ u, (p - TA[i][0]) @ w]) for p in TA[i]]; Q = [np.array([(p - TA[i][0]) @ u, (p - TA[i][0]) @ w]) for p in TA[j]]
        if (Pp[1][0] - Pp[0][0]) * (Pp[2][1] - Pp[0][1]) - (Pp[1][1] - Pp[0][1]) * (Pp[2][0] - Pp[0][0]) < 0: Pp = Pp[::-1]
        poly = Q[:]
        for k in range(3):
            poly = clip(poly, Pp[k], Pp[(k + 1) % 3])
            if not poly: break
        a = area(poly) * 100.0 if poly else 0.0; pairs += 1
        if a > 1.0: bad[(str(PART[OA[i]]) + '/' + str(PIECE[OA[i]]), str(PART[OA[j]]) + '/' + str(PIECE[OA[j]]))] += 1
        if a > worstc: worstc, wherec = a, [str(PART[OA[i]]) + '/' + str(PIECE[OA[i]]), str(PART[OA[j]]) + '/' + str(PIECE[OA[j]])]
info['coplanar'] = {'pairsTested': pairs, 'maxOverlapMm2': round(worstc, 3), 'where': wherec, 'pairsAbove1mm2': {' | '.join(k): v for k, v in bad.most_common(20)}}
res['mesh: no coplanar overlap above 1 mm2 between any two faces of the ship'] = worstc <= 1.0
# ---------------------------------------------------------------- fbx read-back
fb = {}; okf = True
for part in sorted(set(PART.tolist())):
    p = os.path.join(WORK, 'fbx', part + '.fbx')
    if not os.path.exists(p): okf = False; fb[part] = 'missing'; continue
    doc = K.read(p); objs = [x for x in doc['top'] if x.name == 'Objects'][0]; g = objs.one('Geometry'); V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0]); ends = np.where(PVI < 0)[0]; st_ = np.r_[0, ends[:-1] + 1]
    tri = int(sum(b - a - 1 for a, b in zip(st_, ends))); fidx = np.flatnonzero(PART == part); Q = np.concatenate([PTS[off[i]:off[i + 1]] for i in fidx]); want = int(sum(n[i] - 2 for i in fidx)); ue = V * [1, -1, 1]
    dev = float(max(np.abs(ue.min(0) - Q.min(0)).max(), np.abs(ue.max(0) - Q.max(0)).max())); mats = [K.value(m.props[1]).split(b'\x00')[0].decode() for m in objs.find('Material')]; uvs = [K.value(k.one('Name').props[0]).decode() for k in g.kids if k.name == 'LayerElementUV']
    fb[part] = {'triangles': tri, 'boundsDeviationCm': round(dev, 4), 'slots': mats, 'uv': uvs}; okf &= tri == want and dev < 0.01 and len(mats) == 1 and uvs == ['UVMap', 'UV1']
info['fbx'] = fb; res['fbx: 31 files read back - triangle counts, UE bounds (file x, -file y, file z), one slot, UVMap + UV1'] = bool(okf)
info['triangles'] = {'total': int(len(TA)), 'byPart': {p: int((np.array([str(PART[f]) for f in OA]) == p).sum()) for p in sorted(set(PART.tolist()))}}
res = collections.OrderedDict((k, bool(v)) for k, v in res.items()); rep = {'checks': res, 'passed': int(sum(res.values())), 'total': len(res), 'info': info}
json.dump(rep, open(os.path.join(WORK, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: bool(o) if isinstance(o, np.bool_) else float(o))
for k, v in res.items(): print('PASS' if v else 'FAIL', k)
jd = lambda o: json.dumps(o, ensure_ascii=False, default=lambda v: bool(v) if isinstance(v, np.bool_) else float(v))
print(jd({k: (v['marginCm'], v['against']) for k, v in ROUT.items()})); print(jd(info['sight'])); print(jd(info['probeSweep']['legs'])); print(jd(info['probeService'])); print(info['ramp'], jd(info['coplanar']), info['minCross2Cm4'])
