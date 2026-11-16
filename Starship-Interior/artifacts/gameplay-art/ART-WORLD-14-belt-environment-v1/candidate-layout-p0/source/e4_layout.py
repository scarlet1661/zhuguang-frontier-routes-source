# ART-WORLD-14 candidate-layout-p0 (Claude, MAIN571 main): ONE recommended layout of uneven asteroid groups around belt_mine, reusing only the four installed
# WORLD-13 rock meshes (RockMain / RockB / RockC / Boulder, /Game/World428/Finish568/Meshes, their MI_W13_RockMass / RockLoose). No FBX, texture or material
# is created or copied. Site frame = World428 site-local UE cm (X = the automatic incoming chord from +X, Y north to the mother rock, Z up); an instance is
# location + scale * (lx * xAxis + ly * yAxis + lz * zAxis) over the mesh's piece-local UE vertices (raw.y, raw.x, raw.z) - the installed assembly convention.
# Belt plane: the route (X axis) lies IN a local belt plane tilted 22 degrees about X, rising to the north (+Y): seen from the route it is a band crossing the
# frame diagonally through the station (with a kept gap around the station), from the berth it shows just above the mother-rock skyline. Positions are drawn in
# band coordinates u (along X), v (across the band, in-plane), w (band thickness) - a band, not a shell: nothing is placed by distance from the base alone.
# Groups (metres; seeded core-and-halo draws, then hard-checked):
#   A  north flank      middle, dense core with a large anchor, ahead of the base on the incoming side: the near parallax group along the route
#   B  south trail      middle, sparse, stretched along the route on the other side: a thin streak, not a wall
#   C  behind the base  middle, medium, large anchor: depth behind the station from the incoming side, beside (not over) the station
#   E  north skyline    middle edge, in the band north of the mother rock: rocks above the skyline seen from the berth
#   D  far band         far, 2.3-11 km, larger rocks thinning out along the band on both sides; none within 8 degrees of the station seen from the incoming camera
# Hard checks (any failure aborts): layer distance ranges, uniform scale range, instance / LOD0 triangle budget, the 300 m scenery buffer around the transit
# axis (AABB distance in YZ), the original approach / pad keep-clear boxes and every original assembly AABB (+50 m), no new-new bounding-sphere overlap, and
# clear segments (bounding spheres) from the incoming camera and from eight route points to the station sample points.
# Usage: python e4_layout.py <out dir>
import sys, os, json, hashlib, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-belt-environment-main571.json'); CT = jl(CONP)
for h in CT['sourcePackHashes']: assert sha(h['path']) == h['sha256'], h['path']
PK = lambda n: jl(os.path.join(CT['sourcePack'], n)); ROUTE = PK('route-and-frame.json'); PROT = PK('protection.json'); REFS = PK('references.json'); SKY = PK('sky-reference.json'); SCN = PK('existing-scene.json')
BUD = CT['main']['budget']; RNG_M = CT['main']['rangesMetres']
ASSETS = {}
for a in REFS['assets']:
    assert sha(a['source']['path']) == a['source']['sha256'], a['id']
    d = K.read(a['source']['path']); g = [x for x in [t for t in d['top'] if t.name == 'Objects'][0].kids if x.name == 'Geometry'][0]
    V = K.value(g.one('Vertices').props[0]).reshape(-1, 3)[:, [1, 0, 2]]; P = K.value(g.one('PolygonVertexIndex').props[0]); assert len(P) // 3 == a['triangles']
    ASSETS[a['id']] = {'V': V, 'tris': a['triangles'], 'r': float(np.linalg.norm(V, axis=1).max()), 'asset': a['nativeAsset'], 'sourceSHA': a['source']['sha256'], 'source': rel(a['source']['path'])}
MI = {'RockMain': 'MI_W13_RockMass', 'RockB': 'MI_W13_RockMass', 'RockC': 'MI_W13_RockMass', 'Boulder': 'MI_W13_RockLoose'}
# ------------------------------------------------------------------ groups (metres)
TILT = math.radians(22.0); BU = np.array([1.0, 0, 0]); BV = np.array([0, math.cos(TILT), math.sin(TILT)]); BW = np.cross(BU, BV)      # band axes (site UE)
band = lambda u, v, w: u * BU + v * BV + w * BW
GROUPS = [   # centre / spread in band coordinates (u, v, w) metres
 dict(id='A', layer='middle', seed=571, centre=(650, 820, 0), spread=(360, 240, 230), core=1.7, role='north flank: dense near-route parallax group on the incoming side',
      mix=[('RockMain', (0.95, 1.15), 1), ('RockB', (0.50, 1.00), 2), ('RockC', (0.45, 0.95), 2), ('Boulder', (1.5, 5.0), 11)]),
 dict(id='B', layer='middle', seed=572, centre=(450, -760, 0), spread=(520, 150, 170), core=1.1, role='south trail: sparse streak stretched along the route on the other side',
      mix=[('RockB', (1.40, 1.80), 1), ('RockC', (0.35, 0.70), 2), ('Boulder', (1.5, 4.5), 6)]),
 dict(id='C', layer='middle', seed=573, centre=(-1200, 860, 0), spread=(330, 260, 230), core=1.5, role='behind the base: depth behind the station from the incoming side, beside it',
      mix=[('RockMain', (1.60, 2.00), 1), ('RockB', (0.70, 1.30), 2), ('RockC', (0.60, 1.20), 2), ('Boulder', (2.0, 5.0), 6)]),
 dict(id='E', layer='middle', seed=574, centre=(100, 1720, 0), spread=(430, 170, 150), core=1.3, role='north skyline: band rocks above the mother-rock skyline seen from the berth',
      mix=[('RockC', (0.70, 1.10), 2), ('RockB', (0.60, 1.00), 1), ('Boulder', (3.0, 5.0), 4)]),
]
FAR_N = 18; FAR_MIX = [('RockMain', (2.2, 4.0), 6), ('RockB', (2.5, 5.0), 6), ('RockC', (2.5, 5.0), 6)]
FAR_GAP_DEG = 8.0                                                                                               # no far rock within this angle of the station from the incoming camera
# ------------------------------------------------------------------ helpers
def rot(rng):
    q = rng.normal(size=4); q /= np.linalg.norm(q); w, x, y, z = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
def inst(iid, name, s, loc_m, R, layer, role):
    A = ASSETS[name]; loc = np.array(loc_m, float) * 100.0; W = A['V'] @ R.T * s + loc
    return {'id': iid, 'mesh': name, 'asset': A['asset'], 'sourceSHA': A['sourceSHA'], 'material': '/Game/World428/Finish568/' + MI[name], 'locationUeCm': loc.round(1).tolist(),
            'xAxisUe': R[:, 0].round(9).tolist(), 'yAxisUe': R[:, 1].round(9).tolist(), 'zAxisUe': R[:, 2].round(9).tolist(), 'scale': round(float(s), 4), 'layer': layer,
            'boundsUeCm': [W.min(0).round(1).tolist(), W.max(0).round(1).tolist()], 'role': role, 'proximity': 'approachable' if layer == 'middle' else 'background', '_r': A['r'] * s, '_W': W}
BOXES = [('approach', PROT['originalKeepClearCm']['approach']['min'], PROT['originalKeepClearCm']['approach']['max']), ('pad', PROT['originalKeepClearCm']['pad']['min'], PROT['originalKeepClearCm']['pad']['max'])]
BOXES += [(b['id'], b['boundsUeCm'][0], b['boundsUeCm'][1]) for b in PROT['originalAssemblyBounds']]
BUF = PROT['addedSceneryOnly']['radiusCm']; MARGIN = 5000.0
def ok(it, placed):
    lo, hi = np.array(it['boundsUeCm'][0]), np.array(it['boundsUeCm'][1]); c = np.array(it['locationUeCm']); d = np.linalg.norm(c) / 100.0; L = RNG_M[it['layer']]
    if not (L[0] <= d <= L[1]): return 'range'
    if it['layer'] == 'middle' and np.linalg.norm(np.clip(np.zeros(3), lo, hi)) / 100.0 < L[0] - 50: return 'range-near'
    yz = np.array([np.clip(0, lo[1], hi[1]), np.clip(0, lo[2], hi[2])]);
    if np.linalg.norm(yz) < BUF and hi[0] >= -5000000 and lo[0] <= 5000000: return 'transit-buffer'
    for n, a, b in BOXES:
        if np.all(hi > np.array(a) - MARGIN) and np.all(lo < np.array(b) + MARGIN): return 'box:' + n
    for p in placed:
        if np.linalg.norm(c - np.array(p['locationUeCm'])) < 0.95 * (it['_r'] + p['_r']): return 'overlap'
    return None
placed = []; tries = {}
for G in GROUPS:
    rng = np.random.default_rng(G['seed']); n = 0
    for name, (s0, s1), cnt in G['mix']:
        for _ in range(cnt):
            for t in range(4000):
                v = rng.normal(size=3); v /= np.linalg.norm(v); r = rng.random() ** G['core']; b = np.array(G['centre']) + np.array(G['spread']) * v * r; pos = band(*b)
                s = math.exp(rng.uniform(math.log(s0), math.log(s1))); it = inst('%s%02d' % (G['id'], n), name, s, pos, rot(rng), G['layer'], G['role']); why = ok(it, placed)
                tries[why] = tries.get(why, 0) + 1
                if why is None: placed.append(it); n += 1; break
            else: raise RuntimeError('could not place %s %s' % (G['id'], name))
EYE_IN = np.array([v for v in CT['main']['views'] if v['id'] == 'incoming-positive-x'][0]['eyeUeCm'], float) / 100.0
def gap_ok(pos, r):
    d = pos - EYE_IN; c = -EYE_IN; ang = math.degrees(math.acos(np.clip(d @ c / np.linalg.norm(d) / np.linalg.norm(c), -1, 1))) - math.degrees(math.asin(min(1.0, r / np.linalg.norm(d))))
    return ang >= FAR_GAP_DEG
rng = np.random.default_rng(578); n = 0
for name, (s0, s1), cnt in FAR_MIX:
    for _ in range(cnt):
        for t in range(4000):
            u = rng.uniform(-9000, 10500); side = 1 if rng.random() < 0.55 else -1; v = side * (2300 + 6500 * rng.random() ** 1.6); w = rng.normal() * 700
            s = math.exp(rng.uniform(math.log(s0), math.log(s1))); pos = band(u, v, w); it = inst('D%02d' % n, name, s, pos, rot(rng), 'far', 'far band: large rock thinning out along the belt plane')
            why = ok(it, placed) or (None if gap_ok(pos, it['_r'] / 100.0) else 'station-gap'); tries[why] = tries.get(why, 0) + 1
            if why is None: placed.append(it); n += 1; break
        else: raise RuntimeError('could not place far %s' % name)
# ------------------------------------------------------------------ budgets + sightlines
tris = sum(ASSETS[p['mesh']]['tris'] for p in placed); assert len(placed) <= BUD['newInstancesMax'] and tris <= BUD['visibleLOD0TrianglesMax'], (len(placed), tris)
assert all(BUD['uniformScaleRange'][0] <= p['scale'] <= BUD['uniformScaleRange'][1] for p in placed)
targets = [np.array(b['boundsUeCm']).mean(0) for b in PROT['originalAssemblyBounds']] + [np.array(c) for b in PROT['originalAssemblyBounds'] if b['id'] in ('belt_mine/000', 'belt_mine/002', 'belt_mine/004', 'belt_mine/007') for c in (b['boundsUeCm'][0], b['boundsUeCm'][1])]
VIEWS = {v['id']: v for v in CT['main']['views']}; eyes = {'incoming-positive-x': np.array(VIEWS['incoming-positive-x']['eyeUeCm'], float)}
for xm in (400, 600, 900, 1300, 2000, 3000, 5000, 10000): eyes['route x=%d m' % xm] = np.array([xm * 100.0, 0, 0])
def blocked(e, t):
    d = t - e; L = np.linalg.norm(d); u = d / L; hits = []
    for p in placed:
        c = np.array(p['locationUeCm']); k = np.clip((c - e) @ u, 0, L)
        if np.linalg.norm(e + u * k - c) < p['_r']: hits.append(p['id'])
    return hits
sight = {k: sum(1 for t in targets if blocked(e, t)) for k, e in eyes.items()}; assert all(v == 0 for v in sight.values()), sight
counts = {}
for p in placed: counts.setdefault(p['id'][0] if p['layer'] == 'middle' else 'D', {}).setdefault(p['mesh'], 0); counts[p['id'][0] if p['layer'] == 'middle' else 'D'][p['mesh']] += 1
minAxis = min(math.hypot(np.clip(0, p['boundsUeCm'][0][1], p['boundsUeCm'][1][1]), np.clip(0, p['boundsUeCm'][0][2], p['boundsUeCm'][1][2])) for p in placed) / 100.0
rep = {'schema': 'e4-layout/1', 'task': 'MAIN571 main', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'sourcePack': [{'path': rel(h['path']), 'sha256': h['sha256']} for h in CT['sourcePackHashes']],
       'frame': 'World428 site-local UE cm; location + scale * (lx xAxis + ly yAxis + lz zAxis) over piece-local UE vertices (raw.y, raw.x, raw.z); the engine adds its imported +90 yaw once (as for every installed row) - do not convert twice',
       'incomingSide': ROUTE['incomingSide'], 'oldFixedArrivalSide': ROUTE['oldFixedArrivalSide'],
       'assets': {k: {'asset': v['asset'], 'material': '/Game/World428/Finish568/' + MI[k], 'source': v['source'], 'sourceSHA': v['sourceSHA'], 'lod0Triangles': v['tris'], 'boundingRadiusCmAtScale1': round(v['r'], 1)} for k, v in ASSETS.items()},
       'groups': {G['id']: {'layer': G['layer'], 'centreMetres': G['centre'], 'role': G['role'], 'meshes': counts.get(G['id'])} for G in GROUPS} | {'D': {'layer': 'far', 'role': 'far band: large rocks 2.3-11 km along the belt plane, none within %.0f deg of the station from the incoming camera' % FAR_GAP_DEG, 'meshes': counts.get('D')}},
       'beltPlane': {'tiltDegAboutX': 22.0, 'u': BU.tolist(), 'v': BV.round(6).tolist(), 'w': BW.round(6).tolist(), 'note': 'the route lies in the band; seen from the route the band crosses the frame through the station'},
       'budget': {'instances': len(placed), 'instancesMax': BUD['newInstancesMax'], 'lod0Triangles': tris, 'lod0TrianglesMax': BUD['visibleLOD0TrianglesMax'], 'scaleRange': [min(p['scale'] for p in placed), max(p['scale'] for p in placed)], 'newFBX': 0, 'newTextures': 0, 'newMaterials': 0},
       'checks': {'layerRanges': 'pass', 'transitBufferMetres': BUF / 100.0, 'minAabbDistanceToTransitAxisMetres': round(minAxis, 1), 'keepClearAndAssemblyBoxesMarginMetres': MARGIN / 100.0, 'newNewOverlap': 'none (bounding spheres x 0.95)',
                  'blockedStationSightlines': sight, 'stationSamplePoints': len(targets), 'placementRejections': {str(k): v for k, v in tries.items() if k}},
       'instances': [{k: v for k, v in p.items() if not k.startswith('_')} for p in placed]}
json.dump(rep, open(os.path.join(OUT, 'layout.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
np.savez_compressed(os.path.join(OUT, 'layout-geometry.npz'), **{p['id']: p['_W'] for p in placed})
print('LAYOUT', len(placed), 'instances', tris, 'tris', 'min axis dist %.0f m' % minAxis, counts, 'rejections', {k: v for k, v in tries.items() if k})
