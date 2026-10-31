# ART-WORLD-02 P1 (Claude): geometry verification of the built units against MAIN262 - used on the work data (npz) and, by the
# read-only checker, on the delivered site OBJ. Every test is float64 on site-space triangles.
#   budgets / slots / chunks   per-station LOD triangle sums <= MAIN262; <= 4 slots per opaque unit, one slot list for all LODs;
#                              spatial chunks <= 160 m along their long axis
#   degenerate                 UE remove_degenerates reproduction on float32 cm (local to the pivot) + area >= 0.01 mm2
#   coplanar                   any-orientation coplanar overlap > 1 mm2 inside each station and LOD (within and between units)
#   reserves                   no triangle in original-assembly-preserve / outbound corridor / legacy approach / the continuous
#                              candidate clearance, except ApproachCrownSupport_* inside the two prisms and header graphics in the
#                              mouth layer (y 48.70 .. 48.75, inside the mount face rectangles, below the header top)
#   mounts                     sign / beacons at the MAIN262 mounts; support feet 0 .. 5 mm above the 23.10 m roof
#   contacts                   per LOD every piece reaches the hangar link / header / roof through contacts <= 0.10 m; near misses
#   collision                  <= 128 per station, <= 64 hull vertices, exact hulls; proxies outside the reserves (supports inside the
#                              prisms); every solid triangle of every LOD inside the station's proxies (1 mm)
import os, json, math
import numpy as np
import w02m_geom as G

CONTACT, NEARMISS = 0.10, 3.0
MOUTH_Y = (48.70, 48.75)


def load_reserves(ROOT, C262):
    con = json.load(open(os.path.join(ROOT, 'Starship-Unreal-Lab/SourceData/StellarEnvironment168/contract.json'), encoding='utf-8'))
    out = {}
    for st in ('meadow', 'relay'):
        place = next(p for p in con['places'] if p['id'] == st)
        out[st] = {v['kind']: (np.array(v['min'], float), np.array(v['max'], float)) for v in place['newSolidExclusionVolumesBlenderM']}
        env = C262['routes']['continuousCandidateClearance']; out[st]['continuous-candidate-clearance'] = (np.array(env['min'], float), np.array(env['max'], float))
    return out


def box_hull(c, h, A):
    """8 corners (index sx * 4 + sy * 2 + sz) and 12 outward triangles of a box with right-handed axes A (rows)"""
    A = np.asarray(A, float)
    P_ = np.array([c + sx * h[0] * A[0] + sy * h[1] * A[1] + sz * h[2] * A[2] for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)])
    Q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    F_ = [t for a, b, c_, d in Q for t in ((a, b, c_), (a, c_, d))]
    if np.linalg.det(A) < 0:
        F_ = [f[::-1] for f in F_]
    return P_, F_


def tri(U, lod):
    V, F = U['lods'][lod]['V'], U['lods'][lod]['F']
    return V[F]


def run(units, proposals, C262, RES, NAT=None):
    """units: list of dict(unit, station, piece, logical, child, chunk, pivotSiteM, slots, elements, elementNames, lods=[dict(V, F, S, E)]);
    proposals: {station: [rows]}. Returns (results list, details dict)."""
    R, D = [], {}

    def check(name, ok, **kw):
        R.append(dict(check=name, ok=bool(ok), **kw))
    stations = ('meadow', 'relay'); B = C262['loadingAndLod']['lodBudgetsTriangles']
    # ---- budgets / slots / chunks
    tot = {st: [sum(len(u['lods'][l]['F']) for u in units if u['station'] == st) for l in range(3)] for st in stations}
    check('budgets', all(tot[st][l] <= B[st][l] for st in stations for l in range(3)), triangles=tot, budgets=B)
    bad = [u['unit'] for u in units if (u['child'] == '' and len(u['slots']) > 4) or (u['child'] == 'Glass' and u['slots'] != ['MI_AGP006_GreenhouseGlass'])]
    unused = {u['unit']: [l for l in range(3) if sorted(set(u['lods'][l]['S'].tolist())) != list(range(len(u['slots'])))] for u in units}
    check('slots', not bad, overSlots=bad, lodsNotUsingEverySlot={k: v for k, v in unused.items() if v})
    ch = {}
    for u in units:
        if u['chunk'] is not None:
            V = u['lods'][0]['V']; ch[u['unit']] = round(float((V.max(0) - V.min(0)).max()), 3)
    check('chunks', all(v <= 160.0 + 1e-6 for v in ch.values()) and len(ch) >= 12, longAxisM=ch)
    # ---- degenerate
    dg = []
    for u in units:
        for l in range(3):
            T = tri(u, l); loc = ((T - np.array(u['pivotSiteM'])) * 100.0).astype(np.float32)
            a = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2
            dr = G.ue_drops(loc)
            if len(dr) or (a < 1e-8).any():
                dg.append([u['unit'], l, len(dr), int((a < 1e-8).sum())])
    check('degenerate', not dg, problems=dg[:8])
    # ---- coplanar per station and LOD (within + between units)
    cp = {}
    for st in stations:
        for l in range(3):
            Ts, own = [], []
            for u in units:
                if u['station'] == st:
                    T = tri(u, l); Ts.append(T); own += [u['unit']] * len(T)
            hits = G.coplanar_pairs(np.vstack(Ts), owner=own)
            if hits:
                cp['%s LOD%d' % (st, l)] = hits[:12] + [len(hits)]
    check('coplanar', not cp, hits=cp)
    # ---- reserves
    prisms = C262['crown']['limitedReserveException']['prismsSiteM']; mounts = C262['mounts']; rv = []
    for u in units:
        st = u['station']
        for l in range(3):
            T = tri(u, l)
            if u['piece'] == 'ApproachCrownSupport':
                ok = np.zeros(len(T), bool)
                for p in prisms:
                    ok |= np.all((T >= np.array(p['min']) - 1e-9) & (T <= np.array(p['max']) + 1e-9), axis=(1, 2))
                if not ok.all():
                    rv.append([u['unit'], l, 'support outside prisms', int((~ok).sum())])
                hit = G.tri_box_hits(T, *RES[st]['continuous-candidate-clearance'])
                if hit.any():
                    rv.append([u['unit'], l, 'continuous-candidate-clearance', int(hit.sum())])
                continue
            if u['piece'] == 'BerthSigns':
                inside = np.zeros(len(T), bool)
                for m in mounts[st]:
                    if m['normalSite'] != [0, 1, 0]:
                        continue
                    p = np.array(m['positionSiteM']); w, h = m['maxFaceM']
                    inside |= np.all((T[:, :, 0] >= p[0] - w / 2 - 1e-9) & (T[:, :, 0] <= p[0] + w / 2 + 1e-9) & (T[:, :, 2] >= p[2] - h / 2 - 1e-9) &
                                     (T[:, :, 2] <= p[2] + h / 2 + 1e-9) & (T[:, :, 1] >= MOUTH_Y[0]) & (T[:, :, 1] <= MOUTH_Y[1] + 1e-9), axis=1)
                if not inside.all():
                    rv.append([u['unit'], l, 'sign outside mount faces / mouth layer', int((~inside).sum())])
                hit = G.tri_box_hits(T, *RES[st]['continuous-candidate-clearance'])
                if hit.any():
                    rv.append([u['unit'], l, 'continuous-candidate-clearance', int(hit.sum())])
                continue
            for k, (lo, hi) in RES[st].items():
                hit = G.tri_box_hits(T, lo, hi)
                if hit.any():
                    rv.append([u['unit'], l, k, int(hit.sum())])
    check('reserves', not rv, problems=rv[:12])
    # ---- mounts
    mp = []
    for st in stations:
        sg = [u for u in units if u['station'] == st and u['piece'] == 'BerthSigns'][0]; T = tri(sg, 0)
        for m in mounts[st]:
            p = np.array(m['positionSiteM'])
            if m['normalSite'] == [0, 1, 0]:
                w, h = m['maxFaceM']; sel = np.all((np.abs(T[:, :, 0] - p[0]) <= w / 2 + 1e-9) & (np.abs(T[:, :, 2] - p[2]) <= h / 2 + 1e-9), axis=1)
                if not sel.any() or T[sel][:, :, 1].max() > MOUTH_Y[1] + 1e-9 or T[sel][:, :, 1].min() < MOUTH_Y[0] - 1e-9:
                    mp.append([st, m['id'], 'face missing or outside the 5 cm layer'])
        sp = [u for u in units if u['station'] == st and u['piece'] == 'ApproachCrownSupport'][0]; T = tri(sp, 0); zmin = float(T[:, :, 2].min())
        if not (23.1 <= zmin <= 23.105 + 1e-9):
            mp.append([st, 'support feet', zmin])
        for m in mounts[st]:
            if m['id'].startswith('crown.foot'):
                p = np.array(m['positionSiteM']); near = T[np.all(np.abs(T[:, :, :2] - p[:2]) <= 0.5 + 1e-9, axis=(1, 2))]
                if not len(near) or abs(near[:, :, 2].min() - zmin) > 1e-9:
                    mp.append([st, m['id'], 'no foot plate on the mount'])
    check('mounts', not mp, problems=mp)
    # ---- contacts (per LOD, piece level)
    roots = {'HangarLink', 'BerthSigns', 'ApproachCrownSupport'}; ct = {}
    for st in stations:
        pieces = sorted({u['piece'] for u in units if u['station'] == st})
        for l in range(3):
            T = {p: np.vstack([tri(u, l) for u in units if u['station'] == st and u['piece'] == p]) for p in pieces}
            edges, near = [], []
            for i, a in enumerate(pieces):
                for b in pieces[i + 1:]:
                    d = G.piece_dist(T[a], T[b], reach=NEARMISS)
                    if d <= CONTACT:
                        edges.append((a, b))
                    elif d <= NEARMISS:
                        near.append((a, b, round(d, 3)))
            comp = {p: p for p in pieces}

            def root(p):
                while comp[p] != p:
                    p = comp[p]
                return p
            for a, b in edges:
                comp[root(a)] = root(b)
            groups = {}
            for p in pieces:
                groups.setdefault(root(p), []).append(p)
            floating = [g for g in groups.values() if not set(g) & roots]
            ct['%s LOD%d' % (st, l)] = {'groups': list(groups.values()), 'floating': floating, 'nearMiss': near}
    D['contacts'] = ct
    check('contacts', all(not v['floating'] for v in ct.values()), floating={k: v['floating'] for k, v in ct.items() if v['floating']},
          nearMiss={k: v['nearMiss'] for k, v in ct.items() if v['nearMiss']})
    # ---- collision proposals
    pp = []; hulls = {}
    for st in stations:
        rows = proposals[st]
        if len(rows) > C262['collision']['initialBudgetPerStation']:
            pp.append([st, 'count', len(rows)])
        for r in rows:
            if r['shape'] == 'convex':
                if len(r['pointsSiteM']) > C262['collision']['convexVertexBudget'] or not r['hullCheck']['ok']:
                    pp.append([st, r['id'], 'hull', len(r['pointsSiteM'])])
                hulls[(st, r['id'])] = (np.array(r['pointsSiteM']), r['hullFaces'])
                P_, F_ = hulls[(st, r['id'])]
                if r['piece'] == 'ApproachCrownSupport':
                    if not any(np.all((P_ >= np.array(p['min']) - 1e-9) & (P_ <= np.array(p['max']) + 1e-9)) for p in prisms):
                        pp.append([st, r['id'], 'support proxy outside prisms'])
                    continue
                for k, (lo, hi) in RES[st].items():
                    if G.convex_box_hit(P_, F_, lo, hi):
                        pp.append([st, r['id'], k])
            else:
                c, h = np.array(r['centre']), np.array(r['half']); ax = np.array(r['axisX']); az = np.array(r['axisZ']); A = np.array([ax, np.cross(az, ax), az])
                P_, F_ = box_hull(c, h, A)
                hulls[(st, r['id'])] = (P_, F_)
                if r['piece'] == 'ApproachCrownSupport':
                    continue
                for k, (lo, hi) in RES[st].items():
                    if G.convex_box_hit(P_, F_, lo, hi):
                        pp.append([st, r['id'], k])
    check('collisionProposals', not pp, problems=pp[:12], counts={st: len(proposals[st]) for st in stations})
    cov = {}
    for st in stations:
        HP = [hulls[(st, r['id'])] for r in proposals[st]]
        for u in units:
            if u['station'] != st:
                continue
            solid = {e['id'] for e in u['elements'] if e['role'] == 'solid'}
            for l in range(3):
                Lr = u['lods'][l]; T = Lr['V'][Lr['F']]; sel = np.array([u['elementNames'][e] in solid for e in Lr['E']], bool)
                if not sel.any():
                    continue
                T = T[sel]; Vf = T.reshape(-1, 3); covered = np.zeros(len(T), bool)
                for P_, F_ in HP:
                    ins = G.inside_convex(Vf, P_, F_, 1e-3).reshape(-1, 3).all(1); covered |= ins
                left = np.nonzero(~covered)[0]; bad = 0
                for k in left:                                       # sample the triangle (0.25 m) against the union
                    t = T[k]; L = max(np.linalg.norm(t[1] - t[0]), np.linalg.norm(t[2] - t[0]), np.linalg.norm(t[2] - t[1])); n = int(min(60, max(2, math.ceil(L / 0.25))))
                    bw = np.array([(i, j, n - i - j) for i in range(n + 1) for j in range(n + 1 - i)], float) / n; S = bw @ t
                    ok = np.zeros(len(S), bool)
                    for P_, F_ in HP:
                        ok |= G.inside_convex(S, P_, F_, 1e-3)
                    bad += int((~ok).any())
                if bad:
                    cov.setdefault(st, []).append([u['unit'], l, bad])
    check('collisionCoverage', not cov, uncoveredTriangles=cov)
    return R, D
