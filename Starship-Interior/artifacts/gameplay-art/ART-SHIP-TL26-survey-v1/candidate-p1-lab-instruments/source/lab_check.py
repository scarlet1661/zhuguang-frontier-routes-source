# ART-SHIP-TL26 TL26-LAB-01 (Claude): checks on the two rebuilt instruments and on the reissued SM_TL26_Interior_Sample.fbx.
#  envelope   every new vertex inside the P0 envelope (= the P0 collision box) of its instrument; feet, lugs and angles stand on the bench top Z 90
#  mesh       degenerate triangles (UE limit |cross|^2 < 1e-8), coplanar overlap above 1 mm2 between a new triangle and any triangle of the ship
#  clearance  EXACT triangle-triangle distance (vertex-face, edge-edge and edge-through-face tests on every pair kept by a complete bounding-box
#             prefilter) from the new triangles to: the tray's swept box over its 66 cm travel (exact: a box moved along X), the two hatch lids at
#             every 1 degree of their swing (exact per pose, SAMPLED in angle; the Y separation is also given as an angle-independent bound), the
#             tray rails, the bulkhead, the stool, the lining, and between the two instruments
#  sight      first-hit rays (Moller-Trumbore on every triangle, exact per ray): tray / lids from the second camera and from the bench panorama
#             camera, P0 against candidate; stage, sample seat and eyepieces from standing and seated operator eyes
#  census     the bench panorama at 1280 x 720: one ray per pixel over the instruments, pixels counted by the piece hit first
#  fbx        the reissued FBX read raw: every polygon outside the two envelopes equals a P0 polygon (position, normal, UV0, UV1 per corner);
#             node transform, material, UV layer names as P0; triangle count and bounds equal the layout
# Usage: python lab_check.py <staging-p0 dir> <work dir>
import sys, os, json, math, collections
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import k6_fbxio as K
import tl_geo as G
P0, WORK = sys.argv[1], sys.argv[2]; jl = lambda p: json.load(open(p, encoding='utf-8')); LAB = jl(os.path.join(WORK, 'data', 'lab.json')); MECH = {m['id']: m for m in jl(os.path.join(P0, 'data', 'mechanisms.json'))['mechanisms']}
PARTX = 'SM_TL26_Interior_Sample'; res = collections.OrderedDict(); info = {}
class Pieces:
    def __init__(s, path):
        D = np.load(path); s.n = D['n']; s.off = np.r_[0, np.cumsum(s.n)]; s.pts = D['pts']; s.part = D['part'].astype(str); s.piece = D['piece'].astype(str); s.zone = D['zone'].astype(str); s.newFrom = int(D['newFrom']) if 'newFrom' in D.files else len(s.n)
    def tris(s, mask, xf=None):
        T, own = [], []
        for f in np.flatnonzero(mask):
            P = s.pts[s.off[f]:s.off[f + 1]]
            if xf is not None and s.part[f] in xf: M = np.array(xf[s.part[f]]); P = P @ M[:3, :3].T + M[:3, 3]
            for i in range(1, len(P) - 1): T.append([P[0], P[i], P[i + 1]]); own.append(f)
        return np.array(T).reshape(-1, 3, 3), np.array(own, int)
C = Pieces(os.path.join(WORK, 'data', 'pieces.npz')); B0 = Pieces(os.path.join(P0, 'data', 'pieces.npz')); NEW = np.arange(len(C.n)) >= C.newFrom
inst = lambda S, k: np.array([p.startswith(k) for p in S.piece]) & (S.part == PARTX)
TN, ON = C.tris(NEW); TM, _ = C.tris(NEW & inst(C, 'microscope')); TA, _ = C.tris(NEW & inst(C, 'analyser'))
# ---------------------------------------------------------------- envelope, standing on the bench
ext = LAB['extents']; ok = True
for k, e in ext.items(): ok &= all(a >= b - 1e-6 for a, b in zip(e['min'], e['p0Envelope']['min'])) and all(a <= b + 1e-6 for a, b in zip(e['max'], e['p0Envelope']['max']))
info['envelope'] = {k: {'min': e['min'], 'max': e['max'], 'p0Envelope': e['p0Envelope'], 'marginCm': {'x': [round(e['min'][0] - e['p0Envelope']['min'][0], 3), round(e['p0Envelope']['max'][0] - e['max'][0], 3)], 'y': [round(e['min'][1] - e['p0Envelope']['min'][1], 3), round(e['p0Envelope']['max'][1] - e['max'][1], 3)], 'top': round(e['p0Envelope']['max'][2] - e['max'][2], 3)}} for k, e in ext.items()}
res['envelope: every new vertex inside the P0 footprint and height of its instrument (the P0 collision boxes stay valid)'] = bool(ok)
bench = B0.tris((B0.piece == 'analysis_bench') & (B0.part == PARTX))[0]; bz = bench[:, :, 2].max(); stand = {}
for k in ('microscope_foot', 'microscope_lug', 'analyser_foot_rnd', 'analyser_bracket'):
    T = C.tris(NEW & (C.piece == k))[0]; lowv = T.reshape(-1, 3); lowv = lowv[np.abs(lowv[:, 2] - bz) < 1e-6]; stand[k] = {'verticesOnBenchTop': int(len(np.unique(lowv.round(4), axis=0))), 'minZ': float(T[:, :, 2].min())}
inb = bool((TN.reshape(-1, 3)[:, 2].min() >= bz - 1e-9) and TN[:, :, 0].min() >= bench[:, :, 0].min() and TN[:, :, 0].max() <= bench[:, :, 0].max() and TN[:, :, 1].min() >= bench[:, :, 1].min() and TN[:, :, 1].max() <= bench[:, :, 1].max())
info['standing'] = {'benchTopZ': float(bz), 'contact': stand, 'note': 'feet, lugs and hold-down angles are open underneath and end exactly on the bench top; nothing goes below it and everything is over the bench top rectangle'}
res['standing: feet, lugs and hold-down angles end on the bench top Z 90, nothing below it'] = inb and all(v['verticesOnBenchTop'] > 0 and abs(v['minZ'] - bz) < 1e-6 for v in stand.values())
# ---------------------------------------------------------------- mesh: degenerate, coplanar overlap (new against everything at t0)
cr = np.cross(TN[:, 1] - TN[:, 0], TN[:, 2] - TN[:, 0]); c2 = (cr ** 2).sum(1); info['minCross2Cm4'] = float(c2.min()); res['mesh: no new triangle below the UE degenerate limit (|cross|^2 >= 1e-8 cm4)'] = bool(c2.min() >= 1e-8)
TALL, OALL = C.tris(np.ones(len(C.n), bool)); isnew = OALL >= C.newFrom
def plane_key(T):
    cr = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); nrm = cr / np.linalg.norm(cr, axis=1)[:, None]; sgn = np.sign(nrm[np.arange(len(nrm)), np.argmax(np.abs(nrm), 1)]); nc = nrm * sgn[:, None]; return nrm, nc, (nc * T[:, 0]).sum(1)
nrm, nc, offp = plane_key(TALL)
def clip2(poly, a, b):
    out = []
    for i in range(len(poly)):
        p, q = poly[i], poly[(i + 1) % len(poly)]; sp = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]); sq = (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])
        if sp >= 0: out.append(p)
        if (sp >= 0) != (sq >= 0): t = sp / (sp - sq); out.append(p + t * (q - p))
    return out
area2 = lambda poly: 0.5 * abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))) if len(poly) > 2 else 0.0
worstc, wherec, pairs, bad = 0.0, None, 0, collections.Counter(); lo_all, hi_all = TALL.min(1), TALL.max(1)
for i in np.flatnonzero(isnew):
    cand = np.flatnonzero((np.abs(nc - nc[i]).max(1) < 1e-6) & (np.abs(offp - offp[i]) < 1e-3) & (lo_all <= hi_all[i] + 1e-6).all(1) & (hi_all >= lo_all[i] - 1e-6).all(1))
    for j in cand:
        if OALL[j] == OALL[i] or (isnew[j] and j < i): continue
        u = TALL[i][1] - TALL[i][0]; u /= np.linalg.norm(u); w = np.cross(nrm[i], u); Pp = [np.array([(p - TALL[i][0]) @ u, (p - TALL[i][0]) @ w]) for p in TALL[i]]; Q = [np.array([(p - TALL[i][0]) @ u, (p - TALL[i][0]) @ w]) for p in TALL[j]]
        if (Pp[1][0] - Pp[0][0]) * (Pp[2][1] - Pp[0][1]) - (Pp[1][1] - Pp[0][1]) * (Pp[2][0] - Pp[0][0]) < 0: Pp = Pp[::-1]
        poly = Q[:]
        for k in range(3):
            poly = clip2(poly, Pp[k], Pp[(k + 1) % 3])
            if not poly: break
        a = area2(poly) * 100.0 if poly else 0.0; pairs += 1
        if a > 1.0: bad[(C.piece[OALL[i]], C.part[OALL[j]] + '/' + C.piece[OALL[j]])] += 1
        if a > worstc: worstc, wherec = a, [C.piece[OALL[i]], C.part[OALL[j]] + '/' + C.piece[OALL[j]]]
info['coplanar'] = {'pairsTested': pairs, 'maxOverlapMm2': round(worstc, 4), 'where': wherec, 'pairsAbove1mm2': {' | '.join(k): v for k, v in bad.most_common(20)}}
res['mesh: no coplanar overlap above 1 mm2 between a new triangle and any triangle of the ship'] = worstc <= 1.0
# ---------------------------------------------------------------- exact triangle-triangle distance
def pt_tri(P, T):
    """distance from every point (n, 3) to every triangle (m, 3, 3): (n, m)"""
    out = np.empty((len(P), len(T)))
    a, b, c = T[:, 0], T[:, 1], T[:, 2]; ab, ac = b - a, c - a
    for i, p in enumerate(P):
        ap = p - a; d1 = (ab * ap).sum(1); d2 = (ac * ap).sum(1); bp = p - b; d3 = (ab * bp).sum(1); d4 = (ac * bp).sum(1); cp = p - c; d5 = (ab * cp).sum(1); d6 = (ac * cp).sum(1)
        va = d3 * d6 - d5 * d4; vb = d5 * d2 - d1 * d6; vc = d1 * d4 - d3 * d2; q = np.empty((len(T), 3)); done = np.zeros(len(T), bool)
        def setm(m, v):
            m2 = m & ~done; q[m2] = v[m2]; done[m2] = True
        setm((d1 <= 0) & (d2 <= 0), a); setm((d3 >= 0) & (d4 <= d3), b); setm((d6 >= 0) & (d5 <= d6), c)
        with np.errstate(divide='ignore', invalid='ignore'):
            setm((vc <= 0) & (d1 >= 0) & (d3 <= 0), a + ab * (d1 / (d1 - d3))[:, None]); setm((vb <= 0) & (d2 >= 0) & (d6 <= 0), a + ac * (d2 / (d2 - d6))[:, None])
            setm((va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0), b + (c - b) * ((d4 - d3) / ((d4 - d3) + (d5 - d6)))[:, None]); den = va + vb + vc; setm(~done, a + ab * (vb / den)[:, None] + ac * (vc / den)[:, None])
        out[i] = np.linalg.norm(q - p, axis=1)
    return out
def seg_seg(P1, Q1, P2, Q2):
    d1 = (Q1 - P1)[:, None, :]; d2 = (Q2 - P2)[None, :, :]; r = P1[:, None, :] - P2[None, :, :]; a = (d1 * d1).sum(-1); e = (d2 * d2).sum(-1); f = (d2 * r).sum(-1); c = (d1 * r).sum(-1); b = (d1 * d2).sum(-1); den = a * e - b * b
    with np.errstate(divide='ignore', invalid='ignore'):
        s = np.where(den > 1e-12, np.clip((b * f - c * e) / np.where(den > 1e-12, den, 1), 0, 1), 0.0); t = (b * s + f) / e
        s = np.where(t < 0, np.clip(-c / a, 0, 1), np.where(t > 1, np.clip((b - c) / a, 0, 1), s)); t = np.clip(t, 0, 1)
    return np.linalg.norm(r + d1 * s[..., None] - d2 * t[..., None], axis=-1)
def seg_hits_tri(P, Q, T):
    d = (Q - P)[:, None, :]; e1 = (T[:, 1] - T[:, 0])[None]; e2 = (T[:, 2] - T[:, 0])[None]; pv = np.cross(d, e2); det = (e1 * pv).sum(-1); okd = np.abs(det) > 1e-12; inv = np.where(okd, 1 / np.where(okd, det, 1), 0); tv = P[:, None, :] - T[:, 0][None]
    u = (tv * pv).sum(-1) * inv; qv = np.cross(tv, e1); v = (d * qv).sum(-1) * inv; t = (e2 * qv).sum(-1) * inv; return okd & (u > 1e-9) & (v > 1e-9) & (u + v < 1 - 1e-9) & (t > 1e-9) & (t < 1 - 1e-9)
def tri_dist(A, B):
    """exact minimum distance between two triangle sets; 0 when an edge passes through a face. Complete prefilter: a first bound from the vertex-face
    distances, then only the pairs whose bounding boxes are closer than that bound are tested."""
    if not len(A) or not len(B): return None
    Av = np.unique(A.reshape(-1, 3), axis=0); Bv = np.unique(B.reshape(-1, 3), axis=0); best = min(pt_tri(Av, B).min(), pt_tri(Bv, A).min())
    la, ha, lb, hb = A.min(1), A.max(1), B.min(1), B.max(1); gap = np.maximum(np.maximum(la[:, None, :] - hb[None], lb[None] - ha[:, None, :]), 0); near = np.linalg.norm(gap, axis=-1) <= best + 1e-9
    ia = np.flatnonzero(near.any(1)); ib = np.flatnonzero(near.any(0))
    if len(ia) and len(ib):
        A2, B2 = A[ia], B[ib]; sa = np.concatenate([np.stack([A2[:, k], A2[:, (k + 1) % 3]], 1) for k in range(3)]); sb = np.concatenate([np.stack([B2[:, k], B2[:, (k + 1) % 3]], 1) for k in range(3)])
        for s0 in range(0, len(sa), 400):
            ch = sa[s0:s0 + 400]; best = min(best, float(seg_seg(ch[:, 0], ch[:, 1], sb[:, 0], sb[:, 1]).min()))
            if seg_hits_tri(ch[:, 0], ch[:, 1], B2).any(): return 0.0
        for s0 in range(0, len(sb), 400):
            ch = sb[s0:s0 + 400]
            if seg_hits_tri(ch[:, 0], ch[:, 1], A2).any(): return 0.0
    return float(best)
part_tris = lambda S, part, M=None: S.tris(S.part == part, None if M is None else {part: M})[0]
tray = part_tris(C, 'SM_TL26_PassTray'); sl = np.array(MECH['pass_tray']['slideUECm']); lo, hi = tray.reshape(-1, 3).min(0), tray.reshape(-1, 3).max(0); lo2 = np.minimum(lo, lo + sl); hi2 = np.maximum(hi, hi + sl)
G.FACES.clear(); G.box('swept', 'swept', 'x', lo2, hi2); SWEPT = np.array([[f['pts'][0], f['pts'][i], f['pts'][i + 1]] for f in G.FACES for i in (1, 2)])
CL = collections.OrderedDict(); CL['trayTravel'] = {'travelCm': float(np.linalg.norm(sl)), 'sweptBoxUECm': {'min': lo2.round(2).tolist(), 'max': hi2.round(2).tolist()}, 'method': 'exact (the tray is a box translated along X: its swept volume is a box)',
                                                    'microscopeCm': round(tri_dist(TM, SWEPT), 3), 'analyserCm': round(tri_dist(TA, SWEPT), 3)}
for mid, part in (('pass_lid_lab', 'SM_TL26_PassLid_Lab'), ('pass_lid_prep', 'SM_TL26_PassLid_Prep')):
    m = MECH[mid]; base = part_tris(C, part); t1 = np.array(m['partTransforms'][part]['t1']); assert np.abs(G.rot_about(m['pivotUECm'], m['axisUE'], m['angleDeg']) - t1).max() < 1e-6
    worst = (1e9, None); steps = int(round(abs(m['angleDeg']))); allp = []
    for k in range(steps + 1):
        M = G.rot_about(m['pivotUECm'], m['axisUE'], m['angleDeg'] * k / steps); T = base @ M[:3, :3].T + M[:3, 3]; allp.append(T.reshape(-1, 3)); d = tri_dist(TM, T)
        if d < worst[0]: worst = (d, round(m['angleDeg'] * k / steps, 1))
    allp = np.concatenate(allp); ysep = float(TN[:, :, 1].min() - allp[:, 1].max()); xsep = float(allp[:, 0].min() - TN[:, :, 0].max())
    CL[mid] = {'swingDeg': m['angleDeg'], 'posesTested': steps + 1, 'method': 'exact triangle distance at every 1 degree (sampled in angle)', 'microscopeMinCm': round(worst[0], 3), 'atDeg': worst[1], 'analyserAtOpenCm': round(tri_dist(TA, base @ t1[:3, :3].T + t1[:3, 3]), 3),
               'angleIndependentBound': {'lidYMax': round(float(allp[:, 1].max()), 2), 'newGeometryYMin': round(float(TN[:, :, 1].min()), 2), 'separationAlongYCm': round(ysep, 2), 'lidXMin': round(float(allp[:, 0].min()), 2), 'newGeometryXMax': round(float(TN[:, :, 0].max()), 2), 'separationAlongXCm': round(xsep, 2),
                                         'note': 'the lid turns about a Y axis, so its Y extent is the same at every angle: the Y separation holds for the whole swing'}}
stat = collections.OrderedDict()
for pc in ('tray_rail_lab', 'bulkhead_prep', 'lab_stool', 'liner'):
    T = C.tris((C.piece == pc) & (C.part == PARTX))[0]; stat[pc] = {'microscopeCm': round(tri_dist(TM, T), 3), 'analyserCm': round(tri_dist(TA, T), 3)}
CL['static'] = stat; CL['betweenInstrumentsCm'] = round(tri_dist(TM, TA), 3)
CL['traySideAccess'] = {'trayAtBenchUECm': {'min': (lo + sl).round(2).tolist(), 'max': (hi + sl).round(2).tolist()}, 'freeWidthFromTrayToMicroscopeCm': round(float(TM[:, :, 1].min() - (hi + sl)[1]), 2), 'freeWidthFromRailToMicroscopeCm': round(float(TM[:, :, 1].min() - 179.0), 2),
                        'note': 'the operator side of the tray (-X) and the space above it are as P0: nothing new stands between the hatch and the bench edge'}
info['clearance'] = CL
res['clearance: tray over its full 66 cm travel keeps at least 10 cm from both instruments (exact)'] = CL['trayTravel']['microscopeCm'] >= 10 and CL['trayTravel']['analyserCm'] >= 10
res['clearance: both hatch lids over their whole swing keep at least 10 cm from both instruments'] = all(CL[k]['microscopeMinCm'] >= 10 and CL[k]['analyserAtOpenCm'] >= 10 and max(CL[k]['angleIndependentBound']['separationAlongYCm'], CL[k]['angleIndependentBound']['separationAlongXCm']) >= 10 for k in ('pass_lid_lab', 'pass_lid_prep'))
res['clearance: new geometry at least 3 cm from the rails, bulkhead, stool and lining, instruments at least 3 cm apart'] = all(v['microscopeCm'] >= 3 and v['analyserCm'] >= 3 for v in stat.values()) and CL['betweenInstrumentsCm'] >= 3
# ---------------------------------------------------------------- sight
def ray_first(o, d, T):
    e1 = T[:, 1] - T[:, 0]; e2 = T[:, 2] - T[:, 0]; pv = np.cross(d, e2); det = (e1 * pv).sum(1); okd = np.abs(det) > 1e-12; inv = np.where(okd, 1 / np.where(okd, det, 1), 0); tv = o - T[:, 0]; u = (tv * pv).sum(1) * inv; qv = np.cross(tv, e1); v = (qv @ d) * inv; t = (e2 * qv).sum(1) * inv
    hit = okd & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-4)
    if not hit.any(): return None, None
    k = int(np.argmin(np.where(hit, t, np.inf))); return float(t[k]), k
ROOM = ('SM_TL26_Interior_Sample', 'SM_TL26_PassTray', 'SM_TL26_PassLid_Lab', 'SM_TL26_PassLid_Prep', 'SM_TL26_DoorPrep')
def scene(S, state):
    xf = {}
    for mid, st in state.items(): xf.update({p: v[st] for p, v in MECH[mid]['partTransforms'].items()})
    return S.tris(np.isin(S.part, ROOM), xf), xf
def seen(S, state, eye, targets):
    (T, own), xf = scene(S, state); eye = np.array(eye, float); n = 0
    for p in targets:
        d = np.array(p) - eye; L = np.linalg.norm(d); t, k = ray_first(eye, d / L, T); n += (t is None or t >= L - 0.35)
    return int(n)
HAND = {'pass_lid_prep': 't1', 'pass_lid_lab': 't1', 'pass_tray': 't1'}
def face_grid(part, state, axis, side, m=9, off=0.3):
    """grid on one face of a box part (closed pose), pushed off the face, then posed"""
    T = part_tris(C, part).reshape(-1, 3); lo, hi = T.min(0), T.max(0); a2 = [a for a in range(3) if a != axis]; out = []
    for u in np.linspace(lo[a2[0]] + 1, hi[a2[0]] - 1, m):
        for v in np.linspace(lo[a2[1]] + 1, hi[a2[1]] - 1, m): p = np.zeros(3); p[a2[0]] = u; p[a2[1]] = v; p[axis] = (hi[axis] + off) if side > 0 else (lo[axis] - off); out.append(p)
    out = np.array(out); mid = {'SM_TL26_PassTray': 'pass_tray', 'SM_TL26_PassLid_Lab': 'pass_lid_lab', 'SM_TL26_PassLid_Prep': 'pass_lid_prep'}[part]
    if mid in state: M = np.array(MECH[mid]['partTransforms'][part][state[mid]]); out = out @ M[:3, :3].T + M[:3, 3]
    return out
rails = []
for f in np.flatnonzero((C.piece == 'tray_rail_lab') & (C.part == PARTX)):
    P = C.pts[C.off[f]:C.off[f + 1]]
    if np.ptp(P[:, 2]) < 1e-6: rails += [P.mean(0) + [dx, 0, 0.3] for dx in np.linspace(-24, 24, 13)]
CAM2 = (296.0, 215.0, 162.0); CAM1 = (69.0, 459.0, 161.0); SG = collections.OrderedDict()
for label, eye, state, targets in (('second camera, tray at the bench: tray top', CAM2, HAND, face_grid('SM_TL26_PassTray', HAND, 2, 1)), ('second camera: lab lid open, face towards the bench', CAM2, HAND, face_grid('SM_TL26_PassLid_Lab', HAND, 0, -1)),
                                    ('second camera: prep lid open, seen through the hatch', CAM2, HAND, face_grid('SM_TL26_PassLid_Prep', HAND, 0, -1)), ('second camera: lab tray rails', CAM2, HAND, rails),
                                    ('bench panorama: lab lid closed', CAM1, {}, face_grid('SM_TL26_PassLid_Lab', {}, 0, -1)), ('bench panorama: lab tray rails', CAM1, {}, rails), ('bench panorama, tray at the bench: tray top', CAM1, HAND, face_grid('SM_TL26_PassTray', HAND, 2, 1))):
    SG[label] = {'points': len(targets), 'visibleP0': seen(B0, state, eye, targets), 'visibleCandidate': seen(C, state, eye, targets)}
info['sightTrayLids'] = SG; res['sight: tray, lids and rails are seen from both cameras at least as well as in P0'] = all(v['visibleCandidate'] >= v['visibleP0'] for v in SG.values())
mi, an = LAB['microscope'], LAB['analyser']; circ = lambda c, z, r: [np.array([c[0], c[1], z])] + [np.array([c[0] + r * math.cos(a), c[1] + r * math.sin(a), z]) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)]
TG = {'microscope stage': circ(mi['opticalAxisUECm'], mi['stageTopZ'] + 0.3, 4.5), 'microscope eyepiece lenses': [np.array(p) + 0.3 * np.array(mi['eyepieceAxisUE']) for p in mi['eyepieceEndsUECm']],
      'analyser sample seat': circ(an['sampleSeat']['centreUECm'], an['sampleSeat']['topZ'] + 0.3, 3.2)}
EYES = {'standing at the microscope (300, 217.5, 162)': (300.0, 217.5, 162.0), 'standing at the analyser (300, 272, 162)': (300.0, 272.0, 162.0), 'seated between them (300, 245, 124)': (300.0, 245.0, 124.0), 'bench panorama camera (69, 459, 161)': CAM1}
OPV = {en: {tn: '%d / %d' % (seen(C, {}, ev, tp), len(tp)) for tn, tp in TG.items()} for en, ev in EYES.items()}; info['sightOperator'] = OPV
full = lambda en, tn: OPV[en][tn].split(' / ')[0] == OPV[en][tn].split(' / ')[1]
res['sight: stage and eyepieces fully seen standing at the microscope, sample seat fully seen standing at the analyser, all three seen from the seat'] = full('standing at the microscope (300, 217.5, 162)', 'microscope stage') and full('standing at the microscope (300, 217.5, 162)', 'microscope eyepiece lenses') and \
    full('standing at the analyser (300, 272, 162)', 'analyser sample seat') and all(int(OPV['seated between them (300, 245, 124)'][t].split(' / ')[0]) > 0 for t in TG)
# ---------------------------------------------------------------- pixel census of the bench panorama (1280 x 720, hfov 83)
W, H, HF = 1280, 720, 83.0; eye = np.array(CAM1); tgt = np.array([360.0, 216.0, 108.0]); f = (tgt - eye) / np.linalg.norm(tgt - eye); r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r); u = np.cross(r, f); fl = (W / 2) / math.tan(math.radians(HF / 2))
def project(P): d = np.asarray(P) - eye; z = d @ f; return np.c_[W / 2 - fl * (d @ r) / z, H / 2 - fl * (d @ u) / z]
def census(S, groups):
    (T, own), _ = scene(S, {}); ins = np.array([S.piece[o].startswith(('microscope', 'analyser')) and S.part[o] == PARTX for o in own]); px = project(T[ins].reshape(-1, 3)); x0, y0 = np.floor(px.min(0)).astype(int) - 3; x1, y1 = np.ceil(px.max(0)).astype(int) + 3
    cnt = collections.Counter(); boxes = {}
    for y in range(max(y0, 0), min(y1, H)):
        for x in range(max(x0, 0), min(x1, W)):
            d = f + ((W / 2 - (x + 0.5)) / fl) * r + ((H / 2 - (y + 0.5)) / fl) * u; t, k = ray_first(eye, d / np.linalg.norm(d), T)
            if t is None or not ins[k]: continue
            pc = S.piece[own[k]]; cnt[pc] += 1; g = pc.split('_')[0]; b = boxes.setdefault(g, [x, y, x, y]); b[0] = min(b[0], x); b[1] = min(b[1], y); b[2] = max(b[2], x); b[3] = max(b[3], y)
    out = {g: int(sum(v for k, v in cnt.items() if any(k.startswith(p) for p in pre))) for g, pre in groups.items()}; return out, {g: {'x': [b[0], b[2]], 'y': [b[1], b[3]], 'widthPx': b[2] - b[0] + 1, 'heightPx': b[3] - b[1] + 1} for g, b in boxes.items()}, dict(sorted(cnt.items()))
GR = {'microscope (all)': ['microscope'], 'analyser (all)': ['analyser'], 'microscope stage plate': ['microscope_stage_rnd'], 'microscope head + eyepieces': ['microscope_head', 'microscope_eyep', 'microscope_eyec'], 'microscope pillar + carriage + arm': ['microscope_pillar', 'microscope_carriage', 'microscope_arm'],
      'microscope focus wheels': ['microscope_focus_rnd'], 'analyser mouth (lining + seat + frame)': ['analyser_chamber', 'analyser_seat', 'analyser_mouth_frame'], 'analyser sample seat': ['analyser_seat_rnd'], 'analyser hatch leaf + seal': ['analyser_lid', 'analyser_lid_seal'],
      'analyser pull bar': ['analyser_lid_grip'], 'analyser hold-down angles + bolts': ['analyser_bracket'], 'analyser display': ['analyser_display']}
cc, cb, craw = census(C, GR); pc0, pb0, _ = census(B0, {'microscope (all)': ['microscope'], 'analyser (all)': ['analyser']})
info['benchPanoramaCensus'] = {'camera': {'eyeUECm': list(CAM1), 'targetUECm': tgt.tolist(), 'hfov': HF, 'size': [W, H], 'pxPerCmAtInstruments': round(fl / float(np.linalg.norm(np.array([366.0, 265.0, 108.0]) - eye)), 2)}, 'method': 'one ray through every pixel centre over the instruments, first hit; lids closed, tray on the prep side',
                               'candidatePixels': cc, 'candidateScreenBoxes': cb, 'p0Pixels': pc0, 'p0ScreenBoxes': pb0, 'candidatePixelsByPiece': craw}
res['census: in the 720p bench panorama the stage plate, the head with eyepieces, the loading mouth and the pull bar each cover at least 40 pixels'] = all(cc[k] >= 40 for k in ('microscope stage plate', 'microscope head + eyepieces', 'analyser mouth (lining + seat + frame)', 'analyser pull bar'))
# ---------------------------------------------------------------- fbx: raw comparison with P0
def read_fbx(path):
    doc = K.read(path); objs = [x for x in doc['top'] if x.name == 'Objects'][0]; g = objs.one('Geometry'); V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0]); ends = np.where(PVI < 0)[0]; st = np.r_[0, ends[:-1] + 1]; vi = np.where(PVI < 0, -PVI - 1, PVI)
    ne = g.one('LayerElementNormal'); N = K.value(ne.one('Normals').props[0]).reshape(-1, 3); assert K.value(ne.one('MappingInformationType').props[0]) == b'ByPolygonVertex'
    if ne.find('NormalsIndex'): N = N[K.value(ne.one('NormalsIndex').props[0])]
    assert len(N) == len(PVI); uvs = {}
    for le in g.find('LayerElementUV'): uvs[K.value(le.one('Name').props[0]).decode()] = K.value(le.one('UV').props[0]).reshape(-1, 2)[K.value(le.one('UVIndex').props[0])]
    corner = np.c_[V[vi], N, uvs['UVMap'], uvs['UV1']]; polys = [corner[a:b + 1] for a, b in zip(st, ends)]
    model = objs.one('Model'); mat = objs.one('Material'); p70 = lambda nd: sorted(b''.join(p.props) for p in nd.one('Properties70').kids)
    meta = {'modelName': K.value(model.props[1]), 'modelProps': p70(model), 'materialName': K.value(mat.props[1]), 'materialProps': p70(mat), 'uvLayers': list(uvs), 'global': p70([x for x in doc['top'] if x.name == 'GlobalSettings'][0]),
            'materialMapping': K.value(g.one('LayerElementMaterial').one('MappingInformationType').props[0])}
    return polys, meta, V
def sig(poly):
    q = np.round(poly, 5) + 0.0; k = min(range(len(q)), key=lambda i: tuple(q[i])); return tuple(map(tuple, np.roll(q, -k, axis=0)))
fp0 = os.path.join(P0, 'fbx', PARTX + '.fbx'); fpc = os.path.join(WORK, 'fbx', PARTX + '.fbx'); pa, ma, Va = read_fbx(fp0); pb, mb, Vb = read_fbx(fpc)
def in_env(poly):
    ue = poly[:, :3] * [1, -1, 1]
    return any((ue >= np.array(e['p0Envelope']['min']) - 1e-4).all() and (ue <= np.array(e['p0Envelope']['max']) + 1e-4).all() and ue[:, 2].max() > 90.0 + 1e-4 for e in ext.values())
ka = collections.Counter(sig(p) for p in pa if not in_env(p)); kb = collections.Counter(sig(p) for p in pb if not in_env(p)); tri = lambda ps: int(sum(len(p) - 2 for p in ps))
want = int(sum(C.n[i] - 2 for i in np.flatnonzero(C.part == PARTX))); ueb = Vb * [1, -1, 1]; Q = np.concatenate([C.pts[C.off[i]:C.off[i + 1]] for i in np.flatnonzero(C.part == PARTX)]); dev = float(max(np.abs(ueb.min(0) - Q.min(0)).max(), np.abs(ueb.max(0) - Q.max(0)).max()))
import hashlib
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
info['fbx'] = {'p0': {'sha256': sha(fp0), 'polygons': len(pa), 'triangles': tri(pa), 'polygonsInEnvelopes': len(pa) - sum(ka.values())}, 'candidate': {'sha256': sha(fpc), 'polygons': len(pb), 'triangles': tri(pb), 'polygonsInEnvelopes': len(pb) - sum(kb.values())},
               'keptPolygons': int(sum(ka.values())), 'keptPolygonsEqual': ka == kb, 'comparedPerCorner': 'position, normal, UV0 (UVMap), UV1, rounded to 1e-5', 'metaEqual': {k: ma[k] == mb[k] for k in ma}, 'layoutTriangles': want, 'boundsDeviationCm': round(dev, 5),
               'slot': mb['materialName'].split(b'\x00')[0].decode(), 'uvLayers': mb['uvLayers']}
res['fbx: every polygon outside the two envelopes equals P0 (position, normal, UV0, UV1); P0 loses exactly its 10 box faces'] = ka == kb and info['fbx']['p0']['polygonsInEnvelopes'] == 10 and info['fbx']['candidate']['polygonsInEnvelopes'] == int(NEW.sum())
res['fbx: node transform, material, UV layer names and global settings as P0; triangle count and bounds equal the layout'] = all(info['fbx']['metaEqual'].values()) and tri(pb) == want and dev < 0.01
res = collections.OrderedDict((k, bool(v)) for k, v in res.items()); rep = {'checks': res, 'passed': int(sum(res.values())), 'total': len(res), 'info': info}
json.dump(rep, open(os.path.join(WORK, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: bool(o) if isinstance(o, np.bool_) else (o.decode('latin-1') if isinstance(o, bytes) else float(o)))
for k, v in res.items(): print('PASS' if v else 'FAIL', k)
jd = lambda o: json.dumps(o, ensure_ascii=False, default=lambda v: bool(v) if isinstance(v, np.bool_) else float(v))
print(jd(info['envelope'])); print(jd(info['coplanar']), info['minCross2Cm4']); print(jd(CL)); print(jd(SG)); print(jd(OPV)); print(jd({k: info['benchPanoramaCensus'][k] for k in ('candidatePixels', 'candidateScreenBoxes', 'p0Pixels', 'p0ScreenBoxes')})); print(jd({k: v for k, v in info['fbx'].items()}))
