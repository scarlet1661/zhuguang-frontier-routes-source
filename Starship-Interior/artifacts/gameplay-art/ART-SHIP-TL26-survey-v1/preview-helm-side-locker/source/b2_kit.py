# ART-SHIP-TL26 TL26-BATCH-02 (Claude): shared numpy kit for the batch checks. Pieces reader, exact triangle-triangle distance / crossing tests,
# first-hit rays, raw FBX polygon signatures. Functions taken from candidate-p1-lab-instruments/source/lab_check.py (same maths).
import os, json, math, collections, hashlib
import numpy as np
import k6_fbxio as K
jl = lambda p: json.load(open(p, encoding='utf-8'))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
class Pieces:
    def __init__(s, path):
        D = np.load(path); s.n = D['n']; s.off = np.r_[0, np.cumsum(s.n)]; s.pts = D['pts']; s.part = D['part'].astype(str); s.piece = D['piece'].astype(str); s.zone = D['zone'].astype(str)
        s.new = D['isNew'].astype(bool) if 'isNew' in D.files else np.zeros(len(s.n), bool)
    def tris(s, mask, xf=None):
        """triangles (fan from the first corner) of the faces in mask; xf = {part: 4x4} poses"""
        T, own = [], []
        for f in np.flatnonzero(mask):
            P = s.pts[s.off[f]:s.off[f + 1]]
            if xf is not None and s.part[f] in xf: M = np.asarray(xf[s.part[f]], float); P = P @ M[:3, :3].T + M[:3, 3]
            for i in range(1, len(P) - 1): T.append([P[0], P[i], P[i + 1]]); own.append(f)
        return np.array(T).reshape(-1, 3, 3), np.array(own, int)
    def part_tris(s, part, M=None): return s.tris(s.part == part, None if M is None else {part: M})[0]
def xform(T, M): M = np.asarray(M, float); return T @ M[:3, :3].T + M[:3, 3]
def pt_tri(P, T):
    """distance from every point (n, 3) to every triangle (m, 3, 3): (n, m)"""
    out = np.empty((len(P), len(T))); a, b, c = T[:, 0], T[:, 1], T[:, 2]; ab, ac = b - a, c - a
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
def seg_hits_tri(P, Q, T, eps=1e-9):
    """(n, m) bool: the open segment passes through the open triangle (touching at an edge or a vertex does not count)"""
    d = (Q - P)[:, None, :]; e1 = (T[:, 1] - T[:, 0])[None]; e2 = (T[:, 2] - T[:, 0])[None]; pv = np.cross(d, e2); det = (e1 * pv).sum(-1); okd = np.abs(det) > 1e-12; inv = np.where(okd, 1 / np.where(okd, det, 1), 0); tv = P[:, None, :] - T[:, 0][None]
    u = (tv * pv).sum(-1) * inv; qv = np.cross(tv, e1); v = (d * qv).sum(-1) * inv; t = (e2 * qv).sum(-1) * inv; return okd & (u > eps) & (v > eps) & (u + v < 1 - eps) & (t > eps) & (t < 1 - eps)
def _segs(T): return np.concatenate([np.stack([T[:, k], T[:, (k + 1) % 3]], 1) for k in range(3)])
def _near(A, B, reach):
    la, ha, lb, hb = A.min(1), A.max(1), B.min(1), B.max(1); gap = np.maximum(np.maximum(la[:, None, :] - hb[None], lb[None] - ha[:, None, :]), 0); return np.linalg.norm(gap, axis=-1) <= reach
def crossings(A, B, chunk=300):
    """number of (edge, triangle) pairs where an edge of one set passes through a triangle of the other: 0 = the two surfaces do not intersect
    (coplanar touching is not counted). Complete: every pair with overlapping bounding boxes is tested."""
    if not len(A) or not len(B): return 0
    near = _near(A, B, 1e-9); ia = np.flatnonzero(near.any(1)); ib = np.flatnonzero(near.any(0))
    if not len(ia): return 0
    A2, B2 = A[ia], B[ib]; sa, sb = _segs(A2), _segs(B2); n = 0
    for s0 in range(0, len(sa), chunk): n += int(seg_hits_tri(sa[s0:s0 + chunk, 0], sa[s0:s0 + chunk, 1], B2).sum())
    for s0 in range(0, len(sb), chunk): n += int(seg_hits_tri(sb[s0:s0 + chunk, 0], sb[s0:s0 + chunk, 1], A2).sum())
    return n
def tri_dist(A, B, chunk=300):
    """exact minimum distance between two triangle sets; 0 when an edge passes through a face. Complete prefilter: a first bound from the vertex-face
    distances, then every pair whose bounding boxes are closer than that bound is tested (edge-edge, edge through face)."""
    if not len(A) or not len(B): return None
    Av = np.unique(A.reshape(-1, 3), axis=0); Bv = np.unique(B.reshape(-1, 3), axis=0)
    # cheap first bound from a subsample, then the full vertex-face pass only against triangles within that bound
    b0 = float(np.linalg.norm(Av[:, None, :] - Bv[None, :, :], axis=-1).min()) if len(Av) * len(Bv) < 4e6 else 1e9
    nb = _near(A, B, b0); ia = np.flatnonzero(nb.any(1)); ib = np.flatnonzero(nb.any(0)); A2, B2 = A[ia], B[ib]
    Av = np.unique(A2.reshape(-1, 3), axis=0); Bv = np.unique(B2.reshape(-1, 3), axis=0); best = min(b0, pt_tri(Av, B2).min(), pt_tri(Bv, A2).min())
    near = _near(A2, B2, best + 1e-9); ja = np.flatnonzero(near.any(1)); jb = np.flatnonzero(near.any(0))
    if len(ja) and len(jb):
        A3, B3 = A2[ja], B2[jb]; sa, sb = _segs(A3), _segs(B3)
        for s0 in range(0, len(sa), chunk):
            ch = sa[s0:s0 + chunk]; best = min(best, float(seg_seg(ch[:, 0], ch[:, 1], sb[:, 0], sb[:, 1]).min()))
            if seg_hits_tri(ch[:, 0], ch[:, 1], B3).any(): return 0.0
        for s0 in range(0, len(sb), chunk):
            ch = sb[s0:s0 + chunk]
            if seg_hits_tri(ch[:, 0], ch[:, 1], A3).any(): return 0.0
    return float(best)
def ray_first(o, d, T):
    e1 = T[:, 1] - T[:, 0]; e2 = T[:, 2] - T[:, 0]; pv = np.cross(d, e2); det = (e1 * pv).sum(1); okd = np.abs(det) > 1e-12; inv = np.where(okd, 1 / np.where(okd, det, 1), 0); tv = o - T[:, 0]; u = (tv * pv).sum(1) * inv; qv = np.cross(tv, e1); v = (qv @ d) * inv; t = (e2 * qv).sum(1) * inv
    hit = okd & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 1e-4)                    # edges included: a ray through a shared edge hits
    if not hit.any(): return None, None
    k = int(np.argmin(np.where(hit, t, np.inf))); return float(t[k]), k
def rot_about(pivot, axis, deg):
    a = np.asarray(axis, float); a = a / np.linalg.norm(a); t = math.radians(deg); c, s = math.cos(t), math.sin(t); x, y, z = a
    R = np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s], [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s], [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])
    M = np.eye(4); M[:3, :3] = R; M[:3, 3] = np.asarray(pivot, float) - R @ np.asarray(pivot, float); return M
# ---------------------------------------------------------------- raw FBX
def read_fbx(path):
    """-> polygons as arrays of corners (position 3, normal 3, UV0 2, UV1 2), meta, vertices"""
    doc = K.read(path); objs = [x for x in doc['top'] if x.name == 'Objects'][0]; g = objs.one('Geometry'); V = K.value(g.one('Vertices').props[0]).reshape(-1, 3); PVI = K.value(g.one('PolygonVertexIndex').props[0]); ends = np.where(PVI < 0)[0]; st = np.r_[0, ends[:-1] + 1]; vi = np.where(PVI < 0, -PVI - 1, PVI)
    ne = g.one('LayerElementNormal'); N = K.value(ne.one('Normals').props[0]).reshape(-1, 3); assert K.value(ne.one('MappingInformationType').props[0]) == b'ByPolygonVertex'
    if ne.find('NormalsIndex'): N = N[K.value(ne.one('NormalsIndex').props[0])]
    uvs = {}
    for le in g.find('LayerElementUV'): uvs[K.value(le.one('Name').props[0]).decode()] = K.value(le.one('UV').props[0]).reshape(-1, 2)[K.value(le.one('UVIndex').props[0])]
    corner = np.c_[V[vi], N, uvs['UVMap'], uvs['UV1']]; polys = [corner[a:b + 1] for a, b in zip(st, ends)]
    model = objs.one('Model'); mat = objs.one('Material'); p70 = lambda nd: sorted(b''.join(p.props) for p in nd.one('Properties70').kids)
    meta = {'modelName': K.value(model.props[1]), 'modelProps': p70(model), 'materialName': K.value(mat.props[1]), 'materialProps': p70(mat), 'uvLayers': list(uvs), 'global': p70([x for x in doc['top'] if x.name == 'GlobalSettings'][0]),
            'materialMapping': K.value(g.one('LayerElementMaterial').one('MappingInformationType').props[0])}
    return polys, meta, V
def sig(poly):
    q = np.round(poly, 5) + 0.0; k = min(range(len(q)), key=lambda i: tuple(q[i])); return tuple(map(tuple, np.roll(q, -k, axis=0)))

# ---------------------------------------------------------------- shared checks (groups 2 and 3; group 1 uses pilot_zone_sight)
def state_xf(MECH, state):
    xf = {}
    for mid, st in state.items(): xf.update(MECH[mid]['poses'][st]['partTransforms'] if mid == 'probe' else {p: v[st] for p, v in MECH[mid]['partTransforms'].items()})
    return xf
def pilot_zone_sight(S, MECH, LAY, skip_parts=('SM_TL26_Glass', 'SM_TL26_HelmSeat')):
    """the P0 sight check: seated pilot eye, seat swivelled, probe at the sample pose, port cover open; 81 grid points on the sampling zone.
    Returns the visible flags, the blocking pieces and whether the probe tip is seen (first hit within 12 cm of it)."""
    T, O = S.tris(~np.isin(S.part, skip_parts), state_xf(MECH, {'helm_seat': 't1', 'probe': 'sample', 'port_cover': 't1'})); eye = np.array(LAY['sight']['eye']); Zn = LAY['sight']['zone']
    pts = [(Zn['centre'][0] + dx, Zn['centre'][1] + dy, Zn['z']) for dx in np.linspace(-Zn['halfX'], Zn['halfX'], 9) for dy in np.linspace(-Zn['halfY'], Zn['halfY'], 9)]; vis = []; blk = collections.Counter()
    for g in pts:
        d = np.array(g) - eye; L = np.linalg.norm(d); t, k = ray_first(eye, d / L, T); ok = t is None or t >= L - 1.0; vis.append(ok)
        if not ok: blk[S.part[O[k]] + '/' + S.piece[O[k]]] += 1
    d = np.array(LAY['sight']['probeTipAtSample']) - eye; L = np.linalg.norm(d); t, k = ray_first(eye, d / L, T)
    return np.array(vis), dict(blk), bool(t is None or t >= L - 12.0)
def hit_piece(S, MECH, state, eye, target, skip_parts=('SM_TL26_Glass',)):
    T, O = S.tris(~np.isin(S.part, skip_parts), state_xf(MECH, state)); eye = np.array(eye, float); d = np.array(target, float) - eye; L = np.linalg.norm(d); t, k = ray_first(eye, d / L, T)
    return (None if t is None else S.piece[O[k]]), (None if t is None else round(float(abs(t - L)), 2))
def route_margins(S, LAY, rids, parts, zmax=178.0, ignore=()):
    R = LAY['capsule']['radius']; foot = collections.defaultdict(list); out = {}
    for f in np.flatnonzero(S.new & np.isin(S.part, parts)):
        P = S.pts[S.off[f]:S.off[f + 1]]
        if P[:, 2].min() < zmax and not S.piece[f].startswith(tuple(ignore) or ('\0',)): foot[S.piece[f]].append(P[:, :2])
    for rid in rids:
        p = np.array(LAY['routes'][rid]['points'], float); Sx = np.concatenate([a + (b - a) * np.linspace(0, 1, max(2, int(np.linalg.norm(b - a)) + 1))[:, None] for a, b in zip(p, p[1:])]); worst = (1e9, None)
        for pc, L in foot.items():
            d = min(float(np.linalg.norm(np.maximum(np.maximum(Q.min(0) - Sx, Sx - Q.max(0)), 0), axis=1).min()) for Q in L)      # per face: one piece name can be several separate bodies
            if d < worst[0]: worst = (float(d), pc)
        out[rid] = {'nearestNewPiece': worst[1], 'axisDistanceCm': round(worst[0], 1), 'marginToCapsuleCm': round(worst[0] - R, 1)}
    return out
def mesh_checks(S):
    """degenerate limit of the new triangles and coplanar overlap (> 1 mm2 blocks) between a new triangle and any triangle of the ship at t0"""
    TALL, OALL = S.tris(np.ones(len(S.n), bool)); isnew = S.new[OALL]; cr = np.cross(TALL[:, 1] - TALL[:, 0], TALL[:, 2] - TALL[:, 0]); c2 = (cr ** 2).sum(1)
    nrm = cr / np.sqrt(c2)[:, None]; sgn = np.sign(nrm[np.arange(len(nrm)), np.argmax(np.abs(nrm), 1)]); nc = nrm * sgn[:, None]; offp = (nc * TALL[:, 0]).sum(1); lo_all, hi_all = TALL.min(1), TALL.max(1); grp = lambda o: S.part[o] + '/' + S.piece[o]
    def clip2(poly, a, b):
        out = []
        for i in range(len(poly)):
            p, q = poly[i], poly[(i + 1) % len(poly)]; sp = (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0]); sq = (b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0])
            if sp >= 0: out.append(p)
            if (sp >= 0) != (sq >= 0): t = sp / (sp - sq); out.append(p + t * (q - p))
        return out
    area2 = lambda poly: 0.5 * abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] - poly[(i + 1) % len(poly)][0] * poly[i][1] for i in range(len(poly)))) if len(poly) > 2 else 0.0
    worst, where, pairs, bad = 0.0, None, 0, collections.Counter()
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
            if a > 1.0: bad[(grp(OALL[i]), grp(OALL[j]))] += 1
            if a > worst: worst, where = a, [grp(OALL[i]), grp(OALL[j])]
    return float(c2[isnew].min()), {'pairsTested': pairs, 'maxOverlapMm2': round(worst, 4), 'where': where, 'pairsAbove1mm2': {' | '.join(k): v for k, v in bad.most_common(20)}}
def fbx_checks(S, reissue, work, base_dir):
    """every reissued FBX against its base file: polygons equal / removed / added by per-corner signature, node / slot / UV meta, triangle count, bounds"""
    FB = {}; ok = True
    for part, rv in reissue.items():
        fb = os.path.join(base_dir(part), 'fbx', part + '.fbx'); fc = os.path.join(work, 'fbx', part + '.fbx'); pa, ma, Va = read_fbx(fb); pb, mb, Vb = read_fbx(fc); ka = collections.Counter(sig(p) for p in pa); kb = collections.Counter(sig(p) for p in pb)
        rem = sum((ka - kb).values()); add = sum((kb - ka).values()); idx = np.flatnonzero(S.part == part); Q = np.concatenate([S.pts[S.off[i]:S.off[i + 1]] for i in idx]); ue = Vb * [1, -1, 1]; dev = float(max(np.abs(ue.min(0) - Q.min(0)).max(), np.abs(ue.max(0) - Q.max(0)).max()))
        tri = int(sum(len(p) - 2 for p in pb)); meta = {k: ma[k] == mb[k] for k in ma}; whole = rv['droppedPieces'] == 'whole part'
        FB[part] = {'base': {'file': os.path.basename(base_dir(part)) + '/fbx/%s.fbx' % part, 'sha256': sha(fb), 'polygons': len(pa), 'triangles': int(sum(len(p) - 2 for p in pa))}, 'candidate': {'sha256': sha(fc), 'polygons': len(pb), 'triangles': tri},
                    'polygonsEqualToBase': int(sum((ka & kb).values())), 'polygonsRemoved': int(rem), 'polygonsAdded': int(add), 'layout': {'droppedFaces': rv['droppedFaces'], 'newFaces': rv['newFaces'], 'triangles': rv['triangles']}, 'metaEqual': meta, 'boundsDeviationCm': round(dev, 5),
                    'slot': mb['materialName'].split(b'\x00')[0].decode(), 'uvLayers': mb['uvLayers']}
        same = rv['droppedFaces'] - rem; FB[part]['rebuiltIdentical'] = int(same)                      # dropped faces that were rebuilt exactly as they were (for example cabinet walls)
        ok &= all(meta.values()) and tri == rv['triangles'] and dev < 0.01 and (whole or (same >= 0 and same == rv['newFaces'] - add))
    return FB, bool(ok)