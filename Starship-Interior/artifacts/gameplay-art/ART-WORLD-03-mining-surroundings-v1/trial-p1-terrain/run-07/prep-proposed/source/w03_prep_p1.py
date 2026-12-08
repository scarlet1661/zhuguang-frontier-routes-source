# ART-WORLD-03 P1 preparation (Claude): chunk borders, the hard bench / tier / crest edges P1 must keep, and the material reuse table,
# all read from the frozen staging-p0 FBX (raw, float64) and its manifest. Writes prep-p1/data/*.json only; never touches the package.
# Usage: python w03_prep_p1.py <staging-p0 dir> <游戏 root> <prep-p1 dir>
import sys, os, json, math, hashlib
import numpy as np
PKG, ROOT, OUT = [os.path.abspath(a) for a in sys.argv[1:4]]
sys.path.insert(0, os.path.join(PKG, 'source')); sys.dont_write_bytecode = True
import w03_kit as K
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
M = json.load(open(os.path.join(PKG, 'manifest.json'), encoding='utf-8')); os.makedirs(os.path.join(OUT, 'data'), exist_ok=True)
CFG = json.load(open(os.path.join(OUT, 'config', 'p1_params.json'), encoding='utf-8'))
PK = {'path': os.path.relpath(PKG, ROOT).replace(os.sep, '/'), 'SHA256SUMS': sha(os.path.join(PKG, 'SHA256SUMS'))}
U = {}
for pc in M['pieces']:
    r = K.raw_mesh(os.path.join(PKG, pc['fbx'])); U[pc['unit']] = {'pc': pc, 'V': r['B'], 'F': np.array(r['polys']), 'S': r['slot'], 'slots': r['slots']}
TER = [n for n in U if U[n]['pc']['group'] in ('nearTerrain', 'farTerrain')]
key = {}; gid = {}
for n in TER:
    gid[n] = np.array([key.setdefault(tuple(v), len(key)) for v in U[n]['V'].tolist()])
P = np.array(list(key.keys()))

# ---------------------------------------------------------------- 1 chunk borders (shared nodes / edges between terrain units)
edges, uses = {}, {}
for n in TER:
    F = gid[n][U[n]['F']]
    for a, b in np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]).tolist():
        k = (min(a, b), max(a, b)); edges.setdefault(k, set()).add(n); uses[k] = uses.get(k, 0) + 1
pairs = {}
for (a, b), owners in edges.items():
    if len(owners) == 2:
        pairs.setdefault(tuple(sorted(owners)), []).append((a, b))


def chain(es):
    adj = {}
    for a, b in es:
        adj.setdefault(a, []).append(b); adj.setdefault(b, []).append(a)
    seen, out = set(), []
    starts = [v for v, nb in adj.items() if len(nb) != 2] or [next(iter(adj))]
    for s in starts + list(adj):
        for nb in adj[s]:
            if (min(s, nb), max(s, nb)) in seen:
                continue
            line = [s, nb]; seen.add((min(s, nb), max(s, nb)))
            while len(adj[line[-1]]) == 2:
                nxt = [x for x in adj[line[-1]] if (min(line[-1], x), max(line[-1], x)) not in seen]
                if not nxt:
                    break
                seen.add((min(line[-1], nxt[0]), max(line[-1], nxt[0]))); line.append(nxt[0])
            out.append(line)
    return out


borders = []
for (a, b), es in sorted(pairs.items()):
    lines = chain(es); nodes = sorted({v for e in es for v in e})
    borders.append({'units': [a, b], 'sharedEdges': len(es), 'sharedNodes': len(nodes), 'polylines': len(lines),
                    'kind': 'near-far seam' if {U[a]['pc']['group'], U[b]['pc']['group']} == {'nearTerrain', 'farTerrain'} else ('near quadrant line' if U[a]['pc']['group'] == 'nearTerrain' else 'far sector line'),
                    'nodesB': [[[round(float(c), 4) for c in P[v]] for v in line] for line in lines]})
open_ = [k for k, c in uses.items() if c == 1]
outer = [(a, b) for a, b in open_ if all(abs(abs(P[v][0]) - K.FAR) < 1e-3 or abs(abs(P[v][1]) - K.FAR) < 1e-3 for v in (a, b))]
assert len(open_) == len(outer) and all(c <= 2 for c in uses.values()), 'terrain has open or non-manifold edges inside the far border'
chunks = []
for n in TER:
    pc = U[n]['pc']; nb = sorted({x for p in pairs for x in p if n in p} - {n})
    chunks.append({'unit': n, 'group': pc['group'], 'triangles': pc['triangles'], 'boundsB': pc['boundsB'], 'neighbours': nb,
                   'borderNodes': int(len({v for p, es in pairs.items() if n in p for e in es for v in e})), 'contains': pc.get('contains', [])})
# features that cross a border: sample the scheme on each border polyline
G = K.Ground(ROOT); cross = []
for b in borders:
    pts = np.array([p for line in b['nodesB'] for p in line]); xy = pts[:, :2]
    tags = []
    if (G.shiji(xy) > 20).any():
        tags.append('石脊 ridge (crest crosses this line; keep the crest node heights identical on both sides)')
    fl = np.zeros(len(xy))
    for (ax, ay), (bx, by), H, Wd in K.FLANKS:
        d, t = K.seg_dist(xy, (ax, ay), (bx, by)); fl = np.maximum(fl, (d < Wd) & (t > 0.02) & (t < 0.98))
    if fl.any():
        tags.append('approach-valley flank ridge')
    rd = np.minimum(K.polyline_dist(xy, G.ore), K.polyline_dist(xy, K.WASTE_ROAD['nodes']))
    if (rd < 8).any():
        tags.append('haul road corridor (flat at GG on both sides)')
    if (G.mountains(xy) > 40).any():
        tags.append('far range (4.3 - 8 km)')
    if tags:
        cross.append({'units': b['units'], 'kind': b['kind'], 'features': tags})
json.dump({'source': PK, 'frame': M['frame']['name'], 'rule': 'P1 keeps every shared node bit-identical in all LODs of both units; LOD reduction only moves interior nodes; '
           'the 640 near / far seam nodes are the near grid border (8.125 m) and stay so', 'chunks': chunks, 'borders': borders, 'outerBorderEdges': len(outer),
           'featuresCrossingBorders': cross}, open(os.path.join(OUT, 'data', 'chunk-borders.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)

# ---------------------------------------------------------------- 2 hard edges (dihedral > 32 deg, the P0 normal crease) -> classified polylines
CREASE = CFG['normals']['creaseDeg']; FN = []; TT = []
for n in TER:
    F = gid[n][U[n]['F']]; T3 = P[F]; nn = np.cross(T3[:, 1] - T3[:, 0], T3[:, 2] - T3[:, 0]); nn /= np.linalg.norm(nn, axis=1)[:, None]; FN.append(nn); TT.append(F)
FN = np.vstack(FN); TT = np.vstack(TT); ef = {}
for t, f in enumerate(TT.tolist()):
    for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])):
        ef.setdefault((min(a, b), max(a, b)), []).append(t)
hard = [e for e, ts in ef.items() if len(ts) == 2 and FN[ts[0]] @ FN[ts[1]] < math.cos(math.radians(CREASE))]
# convex edge = 坡肩 (crest: the far triangle drops below the near triangle's plane), concave = 坡脚 (toe)
TC = P[TT].mean(1)
convex = np.array([(TC[ef[e][1]] - P[e[0]]) @ FN[ef[e][0]] < 0 for e in hard])
mid = np.array([(P[a] + P[b]) / 2 for a, b in hard]); xy = mid[:, :2]
rho, _ = K.pit_local(xy); dump_d = K.rrect_sdf(xy, K.DUMP['c'], K.DUMP['half'], K.DUMP['corner'])
R = K.DUMP_RAMP; ra, rb = np.array(R['a']), np.array(R['b']); u = (rb - ra) / np.linalg.norm(rb - ra); ramp_l = np.abs((xy - ra) @ np.array([-u[1], u[0]])); ramp_s = (xy - ra) @ u
dpond = K.poly_dist(xy, G.pond); r = np.hypot(xy[:, 0], xy[:, 1])
cls = np.where(rho <= K.PIT['rho0'] + 2, 'pit', np.where((dump_d < 3) | ((ramp_l < R['hw'] + 25) & (ramp_s > -5) & (ramp_s < np.linalg.norm(rb - ra) + 5)), 'dump',
               np.where((dpond > 5) & (dpond < 45), 'dam', np.where(G.shiji(xy) > 5, 'shiji', np.where(G.mountains(xy) > 5, 'farRange', 'other')))))
RULE = {'pit': 'keep in LOD0 - LOD2: crest / toe of every turn, rim spiral, floor loop; lateral deviation <= 0.25 m (LOD1), <= 1.0 m (LOD2); angular steps may halve per LOD (180 -> 90 -> 45 per turn)',
        'dump': 'keep in LOD0 - LOD1: the three tier crests / toes and both ramp edges; LOD2 may keep only the top plateau rim and ramp edges',
        'dam': 'keep in LOD0 - LOD1: dam crest pair and inner toe (the outer toe is soft)', 'shiji': 'keep the crest line and the scarp ledge lines in LOD0 - LOD1 (far chunk)',
        'farRange': 'silhouette only; free to simplify', 'other': 'craters / flank ridges / blends: free to simplify (no hard edge required)'}
groups = {}
for c in RULE:
    sub = {}
    for kind, sel in (('crest', convex), ('toe', ~convex)):
        es = [hard[i] for i in np.nonzero((cls == c) & sel)[0]]
        if not es:
            continue
        lines = chain(es); L = [sum(np.linalg.norm(P[l[i + 1]] - P[l[i]]) for i in range(len(l) - 1)) for l in lines]; zs = np.array([P[v][2] for l in lines for v in l])
        keep = [l for l, ln in zip(lines, L) if ln >= 4.0]
        sub[kind] = {'cn': '坡肩' if kind == 'crest' else '坡脚', 'hardEdges': len(es), 'polylines': len(lines), 'polylinesOver4m': len(keep), 'totalLengthM': round(float(sum(L)), 1),
                     'zRangeM': [round(float(zs.min()), 3), round(float(zs.max()), 3)],
                     'polylinesB': [[[round(float(x), 3) for x in P[v]] for v in l] for l in keep] if c in ('pit', 'dump', 'dam', 'shiji') else None}
    if sub:
        groups[c] = {'rule': RULE[c], **sub}
pit = {k: (list(v) if isinstance(v, tuple) else v) for k, v in K.PIT.items()}


def rrect_line(c, half, r, step=2.0):
    """closed outline of a rounded rectangle (sharp corners when r = 0), sampled about every `step` metres"""
    hx, hy = half[0] - r, half[1] - r; pts = []
    for cx, cy, a0 in ((hx, hy, 0.0), (-hx, hy, 90.0), (-hx, -hy, 180.0), (hx, -hy, 270.0)):
        n = max(1, int(math.pi / 2 * r / step)) if r > 0 else 1
        for k in range(n + 1):
            a = math.radians(a0 + 90.0 * k / n); pts.append((c[0] + cx + r * math.cos(a), c[1] + cy + r * math.sin(a)))
    pts.append(pts[0]); P2 = np.array(pts); return np.c_[P2, G.height(P2)]


ana = {}
D = K.DUMP; step_ = D['run'] + D['bench']
for k in range(D['tiers']):                                          # tier k: toe at sdf_k = 0, crest at sdf_k = -run (inner offset)
    half = (D['half'][0] - step_ * k, D['half'][1] - step_ * k); r = max(4.0, D['corner'] - step_ * k)
    ana['dumpTier%d_toe' % (k + 1)] = rrect_line(D['c'], half, r)
    ana['dumpTier%d_crest' % (k + 1)] = rrect_line(D['c'], (half[0] - D['run'], half[1] - D['run']), max(r - D['run'], 0.0))
ra_, rb_ = np.array(K.DUMP_RAMP['a']), np.array(K.DUMP_RAMP['b']); uu = (rb_ - ra_) / np.linalg.norm(rb_ - ra_); nn_ = np.array([-uu[1], uu[0]])
s_ = np.linspace(K.DUMP_RAMP['flat'], np.linalg.norm(rb_ - ra_), 60)
for side, sg in (('left', 1), ('right', -1)):
    p2 = ra_ + s_[:, None] * uu + sg * K.DUMP_RAMP['hw'] * nn_; ana['dumpRamp_%s_edge' % side] = np.c_[p2, G.height(p2)]
# ramp cut crest (uphill side) and fill toe (downhill side): where the ramp clamp stops changing the dump layer, per station
R_ = K.DUMP_RAMP; free_ = lambda Q: K.smooth(K.FLAT_IN, K.FLAT_IN + K.FLAT_BLEND, G.zone_distance(Q, skip=('pond',)))
for side, sg in (('left', 1), ('right', -1)):
    crest, toe = [], []
    for s in np.linspace(R_['flat'] + 2.0, np.linalg.norm(rb_ - ra_) - 2.0, 48):
        l = np.arange(R_['hw'], R_['hw'] + 60.0, 0.25); Q = ra_ + s * uu + sg * l[:, None] * nn_
        a = G.dump(Q) * free_(Q); b = G.ramp_clamp(Q, a); act = np.abs(a - b) > 1e-3
        if act.any():
            k = int(np.nonzero(act)[0].max()); p = Q[k]; (crest if b[k] < a[k] else toe).append(p)
    for nm_, pts_ in (('dumpRamp_%s_cutCrest' % side, crest), ('dumpRamp_%s_fillToe' % side, toe)):
        if len(pts_) >= 2:
            p2 = np.array(pts_); ana[nm_] = np.c_[p2, G.height(p2)]
from w03_kit import poly_dist
gx = np.linspace(-400, -120, 561); gy = np.linspace(120, 360, 481); GXY = np.array(np.meshgrid(gx, gy)).reshape(2, -1).T
dd = poly_dist(GXY, G.pond)
for nm_, lvl in (('dam_innerToe', K.DAM['flat']), ('dam_crestInner', K.DAM['flat'] + K.DAM['rise']), ('dam_crestOuter', K.DAM['flat'] + K.DAM['rise'] + K.DAM['crest'])):
    band = GXY[np.abs(dd - lvl) < 0.25]; ang_ = np.arctan2(band[:, 1] - G.pond[:, 1].mean(), band[:, 0] - G.pond[:, 0].mean()); o = np.argsort(ang_)
    p2 = band[o][::4]; ana[nm_] = np.c_[p2, G.height(p2)]
analytic = {k: {'points': len(v), 'pointsB': [[round(float(x), 3) for x in p] for p in v]} for k, v in ana.items()}
json.dump({'source': PK, 'creaseDeg': CREASE, 'classes': groups,
           'pitAnalytic': {'parameters': pit, 'wobble': 'w(theta) = 1 - 0.055 (0.5 + 0.5 sin(2 theta + 0.8)) - 0.03 (0.5 + 0.5 sin(3 theta - 0.4))',
                           'point': 'p = c + rho w(theta) (sx cos theta, sy sin theta)', 'bench': 'road outer edge rho0 - P phi / 2pi, inner edge - B, height GG - h phi / 2pi (phi unwrapped from the entrance, clockwise)',
                           'note': 'P1 should regenerate crest / toe lines from these formulas (exact), not re-trace the P0 triangles'},
           'dumpAnalytic': {'tiers': K.DUMP, 'ramp': K.DUMP_RAMP},
           'analyticLines': analytic, 'analyticNote': 'dump tiers / ramp / dam sampled from the P0 height function (exact definitions); the 8 m grid only '
                                                      'carries part of them as hard edges, so P1 should insert these lines as constrained edges'},
          open(os.path.join(OUT, 'data', 'bench-edges.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)

# ---------------------------------------------------------------- 3 material reuse table
plan = json.load(open(os.path.join(ROOT, K.PINS['importPlan'][0]), encoding='utf-8')); MATS = next(p for p in plan['ports'] if p['id'] == 'mine_surface')['materials']
moon = 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-01-system-foundation-v1/staging-p0/textures/T_W01_mining_moon_albedo.png'
use = {}
for n, d in U.items():
    for k, s in enumerate(d['slots']):
        use.setdefault(s, {})[n] = int((d['S'] == k).sum())
P1 = {'MI_W01_MoonRegolith': ('new (N-mine-terrain candidate name)', 'P1: one tiling PBR set (BaseColor / Normal DirectX / ORM, 2048 px, 4 m tile, world-aligned UV); near chunks keep the installed VGround hue for continuity with the yard, far chunks blend to the mining_moon orbit albedo mean'),
      'MI_W01_MinePitRock': ('new (N-mine-terrain candidate name)', 'P1: second tiling PBR set for faces > 28 deg (pit faces, dump faces, 石脊 scarp); triplanar / box projection (P0 UV0 is box 4 m); darker, rougher; shares the regolith ORM channel layout'),
      'MI_AGP005B_VHaulRoad': ('reuse installed flat MI', 'keep: pit benches, ramp, ore / waste roads, installed haul roads (same MI, no new texture)'),
      'MI_AGP005B_VGravel': ('reuse installed flat MI', 'keep: dam, dump plateaus, berms, installed gravel apron'),
      'MI_AGP005B_VPond': ('reuse installed flat MI', 'keep: installed tailings pond polygon (verbatim)'),
      'MI_AGP005B_VRock': ('reuse installed flat MI', 'keep: boulders'), 'MI_AGP005B_VRockDark': ('reuse installed flat MI', 'keep: boulders'),
      'MI_AGP005B_VTyre': ('reuse installed flat MI', 'keep: tyre delineators'), 'MI_AGP005B_HazardYellow': ('reuse installed flat MI', 'keep: scale-pole bands'),
      'MI_AGP005B_HazardBlack': ('reuse installed flat MI', 'keep: scale-pole bands')}
rows = []
for s, uses in sorted(use.items()):
    d = MATS.get(s, {}); st, p1 = P1[s]
    rows.append({'slot': s, 'status': st, 'installedDefinition': {k: d[k] for k in ('type', 'baseColorLinear', 'roughness', 'metallic') if k in d} or None,
                 'trianglesByUnit': uses, 'trianglesTotal': sum(uses.values()), 'p1Plan': p1})
from PIL import Image
im = np.asarray(Image.open(os.path.join(ROOT, moon)).convert('RGB')).astype(float) / 255.0; lin = np.where(im > 0.04045, ((im + 0.055) / 1.055) ** 2.4, im / 12.92).reshape(-1, 3).mean(0)
json.dump({'source': PK, 'slots': rows, 'newTexturesForP1': ['T_W03_Regolith_BC / _N / _ORM (2048, 4 m)', 'T_W03_PitRock_BC / _N / _ORM (2048, 4 m)'],
           'colourReferences': {'installedVGroundLinear': MATS['MI_AGP005B_VGround']['baseColorLinear'], 'miningMoonOrbitAlbedoMeanLinear': [round(float(x), 4) for x in lin],
                                'miningMoonAlbedo': {'path': moon, 'sha256': sha(os.path.join(ROOT, moon))},
                                'note': 'the orbit view is a cooler, darker grey than the installed yard ground; P1 blends near (installed hue) to far (orbit mean) instead of recolouring the installed yard'},
           'vertexColourProposal': 'Col (linear) on terrain: R = rock weight (slope), G = haul dust (benches / roads), B = ore fines (yard / stockpiles) - the AGP005B floor uses B = ore dust; candidate, needs Codex material support',
           'notInP1': 'no new factory, dock, ship or mining-gameplay materials; installed AGP005B MIs stay unchanged'},
          open(os.path.join(OUT, 'data', 'material-reuse.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
# ---------------------------------------------------------------- 4 locked border nodes per terrain block + LOD budget candidates
outer_nodes = {v for e in outer for v in e}; locked = {}
for n in TER:
    vs = {v for p, es in pairs.items() if n in p for e in es for v in e} | (outer_nodes & set(gid[n].tolist()))
    locked[n] = sorted(vs, key=lambda v: (P[v][1], P[v][0]))
LODF ={'nearTerrain': (0.5, 0.25), 'farTerrain': (0.5, 0.25)}
lod = []
for n in TER:
    pc = U[n]['pc']; t0 = pc['triangles']; f1, f2 = LODF[pc['group']]
    lod.append({'unit': n, 'LOD0_P0': t0, 'LOD1Max': int(t0 * f1), 'LOD2Max': int(t0 * f2), 'lockedBorderNodes': len(locked[n]),
                'keep': {'SM_W03_Near_NW': 'pit crest / toe lines (steps per turn 180 -> 90 -> 45), rim spiral, floor loop, dam crest',
                         'SM_W03_Near_NE': 'dump tier crests / toes (LOD0 - LOD1), ramp edges (all LODs)', 'SM_W03_Far_N': '石脊 crest and scarp ledges (LOD0 - LOD1)'}.get(n, 'border nodes only')})
json.dump({'source': PK, 'rule': 'every node below is shared with another block or lies on the +-8 km outer border: identical position in every LOD of every block',
           'lockedNodesB': {n: [[float(c) for c in P[v]] for v in vs] for n, vs in locked.items()},
           'lockedNodesPrecision': 'full float64 of the float32 FBX values (compare exactly)',
           'lodCaps': lod, 'lodCapsNote': 'upper caps only (LOD1 <= 50 %, LOD2 <= 25 % of LOD0); the per-unit / per-region budgets are in lod-plan.json', 'totals': {'nearLOD0': sum(x['LOD0_P0'] for x in lod if 'Near' in x['unit']), 'farLOD0': sum(x['LOD0_P0'] for x in lod if 'Far' in x['unit']),
                                         'nearLOD1Max': sum(x['LOD1Max'] for x in lod if 'Near' in x['unit']), 'farLOD1Max': sum(x['LOD1Max'] for x in lod if 'Far' in x['unit']),
                                         'nearLOD2Max': sum(x['LOD2Max'] for x in lod if 'Near' in x['unit']), 'farLOD2Max': sum(x['LOD2Max'] for x in lod if 'Far' in x['unit'])},
           'switchDistances': '待 Codex（取决于真实进近机位与流送）', 'paintAndRefs': 'GroundPaint single LOD (26 triangles); NearRefs single LOD, cull candidate ~1.5 km'},
          open(os.path.join(OUT, 'data', 'locked-borders-lod.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
print('W03_PREP borders', len(borders), 'crossing', len(cross), 'hard edges', {c: {k: (g[k]['hardEdges'], g[k]['polylinesOver4m'], g[k]['totalLengthM']) for k in ('crest', 'toe') if k in g} for c, g in groups.items()},
      'locked', {n: len(v) for n, v in locked.items()}, 'slots', len(rows), 'moon mean', lin.round(4), flush=True)
