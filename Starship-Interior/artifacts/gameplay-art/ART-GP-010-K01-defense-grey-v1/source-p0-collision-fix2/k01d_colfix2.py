# ART-GP-010-P0 collision fix 2 (Claude, MAIN248 E248-01 receipt + P1 contract G4): rebuilds only the collision proposal; the render meshes,
# pivots, joints and stow path stay the frozen staging-p0 ones. Supersedes staging-p0-collision-fix, which was frozen before the MAIN248 receipt
# was read (its plinth pieces and the kept P0 boxes / 16-gon drum stood up to several cm outside the visible shapes).
# Rules applied (receipt E248-01 + P1 G4):
#   * every shape belongs to one owner part and follows it; T1 / T2 checked separately;
#   * coverage: every render vertex, edge point and barycentric lattice point (8 segments per edge) inside a shape of its part, tolerance 0.10 cm;
#   * outward excess of every shape over its part's visible solid <= 0.50 cm; interior cavities a shape fills are listed separately;
#   * <= 64 convex vertices per shape; the shape count per site is reported against G4's 24 (the plinth underside decides it).
# Shapes: one convex hull per convex render shell (drum, brackets, rest, arms, cradle, trunnions: exact, 0 excess); the race ring as its hull
# (fills the closed bearing cavity, listed); each barrel in three hulls (collar / tube / muzzle, bore fill listed); the conformal plinth as
# greedily merged groups of its own grid triangles whose hull stays within 0.45 cm of the plinth bottom (exact piecewise-linear evaluation).
# Usage: python k01d_colfix2.py <source dir> <游戏 root> <p0 package dir> <work dir>
import sys, os, json, math
import numpy as np
SRC, ROOT, P0D, WORK = sys.argv[1:5]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k01d_design as D, k01d_geom as G, k01d_hull as H, k01_ref as K
os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); os.makedirs(os.path.join(WORK, 'reports'), exist_ok=True)
UE = np.array([1.0, -1.0, 1.0])
SITES = json.load(open(os.path.join(P0D, 'data', 'sites.json'), encoding='utf-8'))
COL0 = json.load(open(os.path.join(P0D, 'data', 'collision-proposal.json'), encoding='utf-8'))
EXCESS_MAX, MERGE_LIMIT, VERT_MAX, COV_TOL, CAP = 0.50, 0.45, 64, 0.10, 24
G4 = {'default': 'QueryOnly', 'objectType': 'WorldDynamic', 'response': {'Visibility': 'Block', 'Pawn': 'Ignore', 'Camera': 'Ignore', 'otherChannels': 'Ignore'},
      'physicsSimulation': False, 'generateOverlapEvents': False, 'newProjectChannels': False, 'export': 'data only: no UCX, no PhysicsAsset, no complex-as-simple'}


def r4(v):
    return [round(float(x), 4) + 0.0 for x in v]


def extreme(P):
    """hull vertices that are true corners: a used vertex inside the hull of the others (within 1e-6 x scale) is dropped"""
    P = np.asarray(P, float); scale = max(1.0, float(np.abs(P).max()))
    keep = list(H.hull(P)[0]); changed = True
    while changed:
        changed = False
        for v in list(keep):
            rest = [k for k in keep if k != v]
            if len(rest) < 4:
                break
            try:
                _, F, N, Dd = H.hull(P[rest])
            except AssertionError:
                continue
            if (P[v] @ N.T - Dd).max() <= 1e-6 * scale:
                keep = rest; changed = True
    return P[sorted(keep)]


def shape(pid, sid, V, note, site=None, cavity=None):
    E_ = extreme(V); _, F, N, Dd = H.hull(E_)
    sh = {'id': sid, 'owner': pid, 'shape': 'convex', 'verticesCm': [r4(v) for v in E_ * UE], 'vertexCount': int(len(E_)), 'note': note}
    if site:
        sh['site'] = site
    if cavity:
        sh['fillsCavity'] = cavity
    return sh, (E_, F, N, Dd)


# ---------------------------------------------------------------- plinth: exact excess of a group of grid triangles
XY, TG, PER = D.plinth_grid()
EDGES = sorted({tuple(sorted((int(a), int(b)))) for t in TG for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0]))})


def b_at(Q, bottom):
    out = np.full(len(Q), np.nan)
    for t in TG:
        (ax, ay), (bx, by), (cx, cy) = XY[t]; den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        l1 = ((by - cy) * (Q[:, 0] - cx) + (cx - bx) * (Q[:, 1] - cy)) / den; l2 = ((cy - ay) * (Q[:, 0] - cx) + (ax - cx) * (Q[:, 1] - cy)) / den; l3 = 1 - l1 - l2
        m = (l1 >= -1e-9) & (l2 >= -1e-9) & (l3 >= -1e-9) & np.isnan(out)
        out[m] = (l1 * bottom[t[0]] + l2 * bottom[t[1]] + l3 * bottom[t[2]])[m]
    return out


def seg_x(P1, P2, Q1, Q2):
    """2D segment intersections (all pairs) -> points"""
    d1 = P2 - P1; d2 = Q2 - Q1
    den = d1[:, None, 0] * d2[None, :, 1] - d1[:, None, 1] * d2[None, :, 0]
    w = Q1[None] - P1[:, None]
    with np.errstate(divide='ignore', invalid='ignore'):
        t = (w[..., 0] * d2[None, :, 1] - w[..., 1] * d2[None, :, 0]) / den; u = (w[..., 0] * d1[:, None, 1] - w[..., 1] * d1[:, None, 0]) / den
    m = (np.abs(den) > 1e-12) & (t >= 0) & (t <= 1) & (u >= 0) & (u <= 1)
    i, j = np.nonzero(m)
    return P1[i] + t[i, j][:, None] * d1[i]


def piece_points(cell, bottom):
    vid = np.unique(TG[cell])
    return np.vstack([np.column_stack([XY[vid], bottom[vid]]), np.column_stack([XY[vid], np.zeros(len(vid))])])


def piece_excess(cell, bottom):
    """max over the piece's XY shadow of (plinth bottom - hull bottom): exact, at the vertices of the overlay of the grid and the projected
    lower hull (grid vertices, hull vertices, edge intersections)"""
    pts = piece_points(cell, bottom); E_ = extreme(pts); used, F, N, Dd = H.hull(E_)
    low = [(n, d) for n, d in zip(N, Dd) if n[2] < -0.05]
    sides = [(n, d) for n, d in zip(N, Dd) if abs(n[2]) <= 0.05]
    lf = [f for f, n in zip(F, N) if n[2] < -0.05]
    le = sorted({tuple(sorted((int(a), int(b)))) for f in lf for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0]))})
    A = np.array([E_[a, :2] for a, b in le]); B_ = np.array([E_[b, :2] for a, b in le])
    GA_ = np.array([XY[a] for a, b in EDGES]); GB = np.array([XY[b] for a, b in EDGES])
    cand = np.vstack([XY, E_[:, :2], seg_x(GA_, GB, A, B_)])
    inside = np.ones(len(cand), bool)
    for n, d in sides:
        inside &= cand @ n[:2] <= d + 1e-7
    for n, d in low:                                                     # inside the shadow of the lower faces as well
        pass
    Q = cand[inside]
    if not len(Q):
        return 0.0, len(E_)
    lowz = np.max(np.stack([(d - Q[:, 0] * n[0] - Q[:, 1] * n[1]) / n[2] for n, d in low]), 0)
    bb = b_at(Q, bottom)
    return float(np.nanmax(bb - lowz)), len(E_)


def plinth_groups(bottom, log, limit=None):
    limit = MERGE_LIMIT if limit is None else limit
    adj = {}
    E = {}
    for i, t in enumerate(TG):
        for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])):
            E.setdefault(tuple(sorted((int(a), int(b)))), []).append(i)
    for e, ts in E.items():
        if len(ts) == 2:
            adj.setdefault(ts[0], set()).add(ts[1]); adj.setdefault(ts[1], set()).add(ts[0])
    region = {i: {i} for i in range(len(TG))}; owner = {i: i for i in range(len(TG))}; changed = True; tries = 0
    while changed:
        changed = False
        for r in sorted(region, key=lambda r: -len(region[r])):
            if r not in region:
                continue
            nbr = {owner[j] for i in region[r] for j in adj.get(i, ()) if owner[j] != r}
            for q in sorted(nbr, key=lambda q: -len(region[q])):
                cell = sorted(region[r] | region[q]); tries += 1
                ex, nv = piece_excess(cell, bottom)
                if ex <= limit and nv <= VERT_MAX:
                    for i in region[q]:
                        owner[i] = r
                    region[r] |= region.pop(q); changed = True
    log.append({'mergeTries': tries, 'pieces': len(region)})
    return [sorted(v) for v in region.values()]


def coverage_report(col):
    """builder-side coverage (lattice, 8 segments per edge) at 0.10 and 0.001 cm, shape counts and the plinth exact excess"""
    def lattice(Tr, n=8):
        W = np.array([(i / n, j / n, 1 - (i + j) / n) for i in range(n + 1) for j in range(n + 1 - i)])
        return np.einsum('kw,twc->tkc', W, Tr).reshape(-1, 3)
    out = {}
    for key in SITES:
        P_ = D.parts(SITES[key]['plinth']['bottomVertexZSiteCm']); cs = {pid: [] for pid in D.ORDER}
        for s in col['shapes']:
            if s.get('site') in (None, key):
                V = np.array(s['verticesCm']) * UE; _, F, N, Dd = H.hull(V); cs[s['owner']].append((N, Dd))
        for pid in D.ORDER:
            Q = lattice(np.vstack([s.V[D.tris_of(s.F)] for s in P_[pid]]))
            res = {}
            for tol in (0.10, 1e-3):
                m = np.zeros(len(Q), bool)
                for N, Dd in cs[pid]:
                    m |= H.inside(Q, N, Dd, tol)
                res['uncoveredTol%g' % tol] = int((~m).sum())
            out['%s/%s' % (key, pid)] = dict(samples=int(len(Q)), **res)
    return out


if __name__ == '__main__' and '--capped' in sys.argv:                   # the G4-capped alternative: loosest-necessary plinth limit for <= CAP shapes
    col = json.load(open(os.path.join(WORK, 'data', 'collision-proposal.json'), encoding='utf-8'))
    fixed = [s for s in col['shapes'] if not s['id'].startswith('plinth_')]
    capd = dict(col, schema='k01def-collision-proposal/3-capped', status=col['status'] + '; ALTERNATIVE that keeps the G4 cap: its plinth underside exceeds 0.50 cm',
                shapes=list(fixed)); budget = CAP - len(fixed); worst = {}
    for key in SITES:
        bottom = np.array(SITES[key]['plinth']['bottomVertexZSiteCm'])
        for limit in (0.75, 1.0, 1.25, 1.5, 2.0, 2.5, 3.0, 4.0, 6.0):
            groups = plinth_groups(bottom, [], limit)
            if len(groups) <= budget:
                break
        exs = []
        for k, cell in enumerate(sorted(groups, key=lambda c: min(c))):
            ex, nv = piece_excess(cell, bottom); exs.append(ex)
            s_, c = shape('base', 'plinth_%s_%02d' % (key, k), piece_points(cell, bottom), 'convex hull of plinth grid triangles %s and their top' % cell, site=key)
            s_['gridTriangles'] = [int(i) for i in cell]; s_['exactUndersideExcessCm'] = round(ex, 4); capd['shapes'].append(s_)
        worst[key] = {'mergeLimitCm': limit, 'pieces': len(groups), 'maxUndersideExcessCm': round(max(exs), 4)}
        print(key, worst[key], flush=True)
    capd['shapeCount'] = {k: sum(1 for s in capd['shapes'] if s.get('site') in (None, k)) for k in SITES}
    capd['maxUndersideExcessCm'] = max(v['maxUndersideExcessCm'] for v in worst.values()); capd['perSite'] = worst
    capd.pop('g4Conflict', None)
    col['g4Conflict'] = {'shapeCount': col['shapeCount'], 'cap': CAP,
                         'why': 'the held P0 plinth underside is a conservative grid surface with concave folds up to several cm; covering it within 0.50 cm needs '
                                'more convex pieces than the 8 left under the 24-shape cap after the 16 shapes of the moving parts and the race',
                         'alternative': 'data/collision-proposal-capped.json', 'alternativeMaxUndersideExcessCm': capd['maxUndersideExcessCm'],
                         'decisionOwner': 'Codex: accept more base pieces, or the capped alternative, or unlock a faceted plinth underside with D7'}
    json.dump(capd, open(os.path.join(WORK, 'data', 'collision-proposal-capped.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(col, open(os.path.join(WORK, 'data', 'collision-proposal.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    rep = {'strict': coverage_report(col), 'capped': coverage_report(capd), 'shapeCount': {'strict': col['shapeCount'], 'capped': capd['shapeCount']},
           'plinthExactExcessCm': {'strict': {s['id']: s['exactUndersideExcessCm'] for s in col['shapes'] if 'exactUndersideExcessCm' in s},
                                   'capped': {s['id']: s['exactUndersideExcessCm'] for s in capd['shapes'] if 'exactUndersideExcessCm' in s}},
           'cavityProxies': col['cavityProxies'], 'method': 'lattice 8 segments per edge (45 points per triangle incl. vertices and edge points); exact plinth excess at '
                                                            'the vertices of the grid / lower-hull overlay; outward excess of all shapes re-measured by k01d_colcheck2.py'}
    json.dump(rep, open(os.path.join(WORK, 'reports', 'collision-coverage.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('K01D_COLFIX2_CAPPED_OK', capd['shapeCount'], capd['maxUndersideExcessCm'], flush=True)
elif __name__ == '__main__':
    ship = K.Ship(ROOT); P0 = D.parts()
    shapes, convs = [], {pid: [] for pid in D.ORDER}
    sh = {s.name: s for pid in D.ORDER for s in P0[pid]}
    for pid, names in (('yaw', ('drum', 'bracket_port', 'bracket_stbd', 'barrel_rest')), ('arm', ('arm_port', 'arm_stbd')), ('carrier', ('cradle', 'trunnion_port', 'trunnion_stbd'))):
        for n in names:
            s_, c = shape(pid, n, sh[n].V, 'convex hull of the %s render shell (exact)' % n); shapes.append(s_); convs[pid].append(c)
    race = sh['race']; cav = {'what': 'closed slewing-ring bearing cavity r < 60, z -1..9 (plinth top below, drum above)', 'radiusCm': D.P['raceRin'],
                              'zCm': [D.P['raceZ0'], D.P['raceZ1']], 'volumeCm3': round(math.pi * D.P['raceRin'] ** 2 * (D.P['raceZ1'] - D.P['raceZ0']), 1)}
    s_, c = shape('base', 'race', race.V, 'convex hull of the race ring; fills the closed bearing cavity (listed)', cavity=cav); shapes.append(s_); convs['base'].append(c)
    for s in P0['barrels']:
        side = 'l' if s.V[:, 1].mean() > 0 else 'r'
        for name, lo, hi in (('collar', 33.99, 54.01), ('tube', 53.99, 166.01), ('muzzle', 165.99, 180.01)):
            m = (s.V[:, 0] >= lo) & (s.V[:, 0] <= hi)
            bore = {'what': 'bore recess r %.1f, x %.0f..%.0f' % (D.P['boreR'], D.P['muzzleX'] - D.P['boreDepth'], D.P['muzzleX']),
                    'volumeCm3': round(math.pi * D.P['boreR'] ** 2 * D.P['boreDepth'], 2)} if name == 'muzzle' else None
            s_, c = shape('barrels', 'barrel_%s_%s' % (side, name), s.V[m], 'convex hull of the barrel vertices in x %.0f..%.0f' % (lo, hi), cavity=bore)
            shapes.append(s_); convs['barrels'].append(c)
    site_convs, logs = {}, {}
    for key in SITES:
        bottom = np.array(SITES[key]['plinth']['bottomVertexZSiteCm']); log = []
        groups = plinth_groups(bottom, log); site_convs[key] = []; logs[key] = log
        for k, cell in enumerate(sorted(groups, key=lambda c: min(c))):
            ex, nv = piece_excess(cell, bottom)
            s_, c = shape('base', 'plinth_%s_%02d' % (key, k), piece_points(cell, bottom), 'convex hull of plinth grid triangles %s and their top at the mounting plane' % cell,
                          site=key)
            s_['gridTriangles'] = [int(i) for i in cell]; s_['exactUndersideExcessCm'] = round(ex, 4)
            shapes.append(s_); site_convs[key].append(c)
        print(key, 'plinth pieces', len(groups), log, flush=True)
    col = {'schema': 'k01def-collision-proposal/3', 'supersedes': ['staging-p0/data/collision-proposal.json', 'staging-p0-collision-fix/data/collision-proposal.json'],
           'status': 'simplified following-collision proposal for Codex; NOT engine collision, no UCX, no physics asset, nothing certified',
           'coordinates': 'part-local cm, UE axes, relative to the owner pivot; convex = verticesCm (build the convex hull of them); shapes follow their owner part',
           'g4Profile': G4, 'rules': {'coverageToleranceCm': COV_TOL, 'outwardExcessMaxCm': EXCESS_MAX, 'convexVerticesMax': VERT_MAX, 'shapesPerSelectedSiteMax': CAP},
           'shapes': shapes, 'closedVsMotion': COL0['closedVsMotion'],
           'cavityProxies': [{'shape': s['id'], **s['fillsCavity']} for s in shapes if 'fillsCavity' in s],
           'shapeCount': {k: sum(1 for s in shapes if s.get('site') in (None, k)) for k in SITES}}
    json.dump(col, open(os.path.join(WORK, 'data', 'collision-proposal.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump({'mergeLog': logs}, open(os.path.join(WORK, 'reports', 'plinth-merge.json'), 'w', encoding='utf-8'), indent=1)
    print('K01D_COLFIX2_SHAPES', col['shapeCount'], 'max vertices', max(s['vertexCount'] for s in shapes), flush=True)
