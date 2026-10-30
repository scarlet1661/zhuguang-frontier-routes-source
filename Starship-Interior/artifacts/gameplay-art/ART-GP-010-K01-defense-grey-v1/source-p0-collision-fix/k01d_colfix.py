# ART-GP-010-P0 collision fix (Claude, Codex MAIN248 retest): rebuilds only the collision proposal. Render meshes, pivots, joints and the stow path
# are the frozen staging-p0 ones (read by SHA); nothing of them changes.
#   barrels: each barrel = three convex hulls of its own vertices (collar + taper / tube / taper + brake + bore), so the shapes contain every
#            visible surface exactly and add no volume beyond the filled bore (the P0 capsules missed the collar edge and the muzzle end).
#   base   : the P0 slab box only covered the plinth above its highest bottom vertex. The plinth is now split into convex pieces (hull of a cell of
#            its own grid triangles + the cell's top at the mounting plane); a piece that comes closer than 0.5 cm to the current-import ship is
#            split until it does not. The hull's FixedSkin mesh collider follows the roof below the plinth, so it cannot stand in for this.
#   yaw / arm / carrier: unchanged P0 shapes (Codex: 0 uncovered samples).
# Evidence: Codex's sampling (45 barycentric points per render triangle) on every part, plus exact single-piece containment of whole triangles;
# shape-to-ship exact distances for the base; shape volumes against mesh volumes. Clearance of the moving shapes over the P0 motion samples is
# run by k01d_colmotion.py.
# Usage: python k01d_colfix.py <source dir> <游戏 root> <p0 package dir> <work dir>
import sys, os, json, math, hashlib
import numpy as np
SRC, ROOT, P0D, WORK = sys.argv[1:5]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k01d_design as D, k01d_geom as G, k01d_hull as H, k01_ref as K
os.makedirs(os.path.join(WORK, 'data'), exist_ok=True); os.makedirs(os.path.join(WORK, 'reports'), exist_ok=True)
UE = np.array([1.0, -1.0, 1.0])
SITES = json.load(open(os.path.join(P0D, 'data', 'sites.json'), encoding='utf-8'))
COL0 = json.load(open(os.path.join(P0D, 'data', 'collision-proposal.json'), encoding='utf-8'))
MIN_SHIP_CM = 0.5


def r4(v):
    return [round(float(x), 4) + 0.0 for x in v]


# ---------------------------------------------------------------- shapes as convex vertex sets in the part frame (B axes, cm)
def box_pts(s):
    c, h = np.array(s['centreCm']) * UE, np.array(s['halfExtentCm'])
    return np.array([c + h * [i, j, k] for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)])


def convex(pid, sid, V, note, site=None):
    used, F, N, Dd = H.hull(V)
    sh = {'id': sid, 'owner': pid, 'shape': 'convex', 'verticesCm': [r4(v) for v in V[used] * UE], 'note': note}
    if site:
        sh['site'] = site
    return sh, (V, F, N, Dd)


def barrel_pieces():
    out = []
    for s in D.parts()['barrels']:
        V = s.V
        for name, lo, hi, note in (('collar', 33.99, 54.01, 'collar + taper'), ('tube', 53.99, 166.01, 'tube'), ('muzzle', 165.99, 180.01, 'taper + brake + bore (filled)')):
            m = (V[:, 0] >= lo) & (V[:, 0] <= hi)
            side = 'l' if V[:, 1].mean() > 0 else 'r'                    # B +Y = port = UE left
            out.append(convex('barrels', 'barrel_%s_%s' % (side, name), V[m], 'convex hull of the barrel vertices in x %.0f..%.0f (%s)' % (lo, hi, note)))
    return out


def plinth_pieces(key, ship):
    """convex cover of the conformal plinth: cells of grid triangles, split until every piece keeps >= MIN_SHIP_CM from the ship"""
    o = np.array(SITES[key]['originUeCm']); bottom = np.array(SITES[key]['plinth']['bottomVertexZSiteCm'])
    xy, T, per = D.plinth_grid(); nr, seg = D.P['plinthRings'], D.SEG
    Vb = np.column_stack([xy, bottom]); Vt = np.column_stack([xy, np.zeros(len(xy))])
    near = ship.cur[np.all(ship.cur.max(1) >= o + [-100, -100, -60], 1) & np.all(ship.cur.min(1) <= o + [100, 100, 5], 1)]
    near_site = (near - o) * UE                                          # site B frame
    def seg_of(t):                                                       # grid triangle -> angular segment k (it uses ring vertices k and k + 1)
        ks = {(int(i) - 1) % seg for i in t if i > 0}
        return next(k for k in ks if (k + 1) % seg in ks or len(ks) == 1)
    ang = np.array([seg_of(t) for t in T])
    ring = np.array([max((int(i) - 1) // seg + 1 for i in t if i > 0) for t in T])   # 1 (centre fan) .. nr (outer band)
    pieces, log = [], []

    def piece_pts(tri_idx):
        vid = np.unique(T[tri_idx]); pts = [Vb[vid], Vt[vid]]
        return np.vstack(pts)

    def ok(pts):
        used, F, N, Dd = H.hull(pts); M = pts[F]
        r = G.soup(M, near_site, 5.0)
        return (r['min'] is None or (r['min'] >= MIN_SHIP_CM and r['overlaps'] == 0)), (None if r['min'] is None else r['min'])

    def solve(cell, a0, a1, r0, r1, depth=0):
        good, dmin = ok(piece_pts(cell))
        if good:
            pieces.append((cell, dmin, (a0, a1, r0, r1))); return
        log.append({'split': [a0, a1, r0, r1], 'minDistanceCm': dmin})
        if a1 - a0 > 1:
            am = (a0 + a1) // 2
            for lo, hi in ((a0, am), (am, a1)):
                sub = [i for i in cell if lo <= ang[i] < hi]
                if sub:
                    solve(sub, lo, hi, r0, r1, depth + 1)
        elif r1 > r0:
            rm = (r0 + r1) // 2
            for lo, hi in ((r0, rm), (rm + 1, r1)):
                sub = [i for i in cell if lo <= ring[i] <= hi]
                if sub:
                    solve(sub, a0, a1, lo, hi, depth + 1)
        else:
            for i in cell:                                               # single grid triangles: planar bottom >= roof + 1 cm (P0 site build)
                g2, d2 = ok(piece_pts([i]))
                assert g2, ('single grid triangle piece too close to the ship', key, i, d2)
                pieces.append(([i], d2, (a0, a1, r0, r1)))
    for a0 in range(0, seg, 4):                                         # start: 8 sectors of 4 segments, rings 1..nr
        cell = [i for i in range(len(T)) if a0 <= ang[i] < a0 + 4]
        solve(cell, a0, a0 + 4, 1, nr)
    shapes, meshes = [], []
    for k, (cell, dmin, box) in enumerate(pieces):
        pts = piece_pts(cell)
        sh, mesh = convex('base', 'plinth_%s_%02d' % (key, k), pts, 'convex hull of plinth grid cell %s (angular segments %d-%d, rings %d-%d) and its top '
                          'at the mounting plane' % (key, box[0], box[1] - 1, box[2], box[3]), site=key)
        sh['minDistanceToShipCm'] = None if dmin is None else round(dmin, 4); sh['gridTriangles'] = [int(i) for i in cell]
        shapes.append(sh); meshes.append(mesh)
    return shapes, meshes, log, near_site


def lattice(Tr, n=8):
    """Codex-style samples: barycentric lattice with n subdivisions per edge ((n+1)(n+2)/2 = 45 points per triangle for n = 8)"""
    W = np.array([(i / n, j / n, 1 - (i + j) / n) for i in range(n + 1) for j in range(n + 1 - i)])
    return np.einsum('kw,twc->tkc', W, Tr)                              # (tri, 45, 3)


def inside_any(Q, convs, tol=1e-3):
    m = np.zeros(len(Q), bool)
    for (V, F, N, Dd) in convs:
        m |= H.inside(Q, N, Dd, tol)
    return m


if __name__ == '__main__':
    ship = K.Ship(ROOT)
    parts_site = {k: D.parts(SITES[k]['plinth']['bottomVertexZSiteCm']) for k in SITES}
    kept = [s for s in COL0['shapes'] if s['owner'] in ('yaw', 'arm', 'carrier')]
    convs = {pid: [] for pid in D.ORDER}                                 # part -> convex sets (B frame) for coverage
    for s in kept:
        P_ = box_pts(s) if s['shape'] == 'box' else np.array(s['verticesCm']) * UE
        _, F_, N_, D_ = H.hull(P_); convs[s['owner']].append((P_, F_, N_, D_))
    race_V = next(s for s in parts_site['T1']['base'] if s.name == 'race').V   # same race at both sites
    race_sh, race_c = convex('base', 'race', race_V, 'convex hull of the slewing-ring race vertices (32-gon prism r 80, z -1..9); replaces the P0 '
                             '160 x 160 box whose corners stood 27 cm beyond the plinth edge')
    kept.append(race_sh); convs['base'].append(race_c)
    bar = barrel_pieces()
    shapes = list(kept) + [b[0] for b in bar]; convs['barrels'] = [b[1] for b in bar]
    site_convs, splits, base_dist = {}, {}, {}
    for key in SITES:
        sh, meshes, log, near_site = plinth_pieces(key, ship)
        shapes += sh; site_convs[key] = meshes; splits[key] = log
        allbase = [m for m in meshes] + [c for c in convs['base']]
        tris = np.vstack([m[0][m[1]] for m in allbase]); r = G.soup(tris, near_site, 30.0)
        base_dist[key] = {'pieces': len(sh), 'splits': len(log), 'minDistanceToShipCm': None if r['min'] is None else round(r['min'], 4), 'overlaps': r['overlaps']}
    # ---------------------------------------------------------------- coverage (Codex sampling + exact whole-triangle containment)
    cov = {}
    for key in SITES:
        for pid in D.ORDER:
            cs = convs[pid] + (site_convs[key] if pid == 'base' else [])
            shells = parts_site[key][pid] if pid == 'base' else D.parts()[pid]
            Tr = np.vstack([s.V[D.tris_of(s.F)] for s in shells]); S_ = lattice(Tr).reshape(-1, 3)
            unc = ~inside_any(S_, cs)
            whole = np.zeros(len(Tr), bool)
            for (V, F, N, Dd) in cs:
                whole |= H.inside(Tr.reshape(-1, 3), N, Dd, 1e-3).reshape(-1, 3).all(1)
            topcap = None
            if pid == 'base':                                            # plinth top n-gon fan: covered by the tiling of the cells at z = 0
                topcap = int((~whole & (np.abs(Tr[:, :, 2]).max(1) < 1e-9)).sum())
            vol_mesh = sum(D.signed_volume(s.V, s.F) for s in shells); vol_shape = sum(H.volume(V, F) for (V, F, N, Dd) in cs)
            cov['%s/%s' % (key, pid)] = {'samples': int(len(S_)), 'uncovered': int(unc.sum()),
                                         'uncoveredBoundsCm': None if not unc.any() else [r4(S_[unc].min(0) * UE), r4(S_[unc].max(0) * UE)],
                                         'trianglesInsideOneShape': int(whole.sum()), 'triangles': int(len(Tr)), 'topCapTrianglesCoveredByTiling': topcap,
                                         'meshVolumeCm3': round(vol_mesh, 1), 'shapeVolumeSumCm3': round(vol_shape, 1), 'shapeToMeshVolume': round(vol_shape / vol_mesh, 3)}
    # ---------------------------------------------------------------- write
    col = {'schema': 'k01def-collision-proposal/2', 'supersedes': {'path': 'staging-p0/data/collision-proposal.json', 'schema': COL0['schema']},
           'status': 'simplified following-collision proposal for Codex; NOT engine collision, no UCX, no physics asset, nothing certified',
           'coordinates': COL0['coordinates'] + '; convex = verticesCm (build the convex hull of them)',
           'changes': {'barrel_l, barrel_r (capsules)': 'replaced by barrel_{l,r}_{collar,tube,muzzle}: convex hulls of the barrel vertices per section',
                       'plinth_T1, plinth_T2 (slab boxes)': 'replaced by plinth_T1_nn / plinth_T2_nn convex pieces covering the whole conformal plinth',
                       'race (box)': 'replaced by the convex hull of the race vertices (the box corners overhung the plinth by 27 cm)',
                       'unchanged': 'drum, bracket_l/r, barrel_rest, arm_l/r, cradle'},
           'shapes': shapes, 'closedVsMotion': COL0['closedVsMotion'], 'baseVsShip': base_dist,
           'hullCollisionNote': 'K-01 FixedSkin (contact_0209) is a mesh collider that follows the roof; the plinth sits >= 1 cm above the current-import roof, '
                                'so it is covered by its own pieces instead of being left to the hull'}
    json.dump(col, open(os.path.join(WORK, 'data', 'collision-proposal.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump({'method': {'sampling': '45 barycentric lattice points per render triangle (as Codex MAIN248), tolerance 0.001 cm',
                          'exact': 'a triangle whose three vertices lie inside one convex shape is inside it; the plinth top fan is covered because the cells tile the disk at z = 0',
                          'volume': 'sum of shape volumes (overlaps counted twice) against the render mesh volume'},
               'coverage': cov, 'baseVsShip': base_dist, 'baseSplits': splits},
              open(os.path.join(WORK, 'reports', 'collision-coverage.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('K01D_COLFIX_OK', {k: (v['samples'], v['uncovered'], v['shapeToMeshVolume']) for k, v in cov.items()}, base_dist, flush=True)
