# ART-WORLD-05 北辰 station interior P0 (Claude, MAIN426): build step, numpy only. Turns w05_layout.py into piece arrays (npz for the Blender exporter),
# assembly.json, markers.json, collision-proposal.json, modules.json, reuse.json and a build log with the self-checks.
# Usage: python w05_build.py <游戏 root> <work dir>
import sys, os, json, hashlib, time
import numpy as np
G, WORK = sys.argv[1:3]; SRC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w04_kit as K, w05_layout as LY, w04_geom as GE
T0 = time.time(); CONP = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-05-station-interior-main426.json'; W04 = 'Starship-Interior/artifacts/gameplay-art/ART-WORLD-04-outer-belt-v1/staging-p0'
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
def jd(o, p): json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
def r3(a): return [round(float(x), 3) for x in np.asarray(a).ravel()]
def r9(a): return [round(float(x), 9) for x in np.asarray(a).ravel()]
CON = json.load(open(gp(CONP), encoding='utf-8')); ENV = CON['candidateBoundsCm']; TR = CON['traversal']
for d in ('npz', 'data'): os.makedirs(os.path.join(WORK, d), exist_ok=True)
SH = LY.shared(); L = LY.build(); PIECES = dict(SH)
for p in L['unique']: assert p.name not in PIECES; PIECES[p.name] = p
ARR = {}
for name, p in PIECES.items(): V, F, S = p.arrays(); ARR[name] = (V, F, S); np.savez(os.path.join(WORK, 'npz', name + '.npz'), V=V, F=F, S=S)
def local_ue(name): V, F, S = ARR[name]; return (V @ K.P.T)[F]
insts = [LY.inst(p.name, p.pivot, what=p.what) for p in L['unique']] + L['instances']; tri = []; owner = []; AI = []; slots = set(); used = []
for k, it in enumerate(insts):
    T = np.asarray(it['locationUeCm'], float) + (local_ue(it['piece']) @ it['M'].T); tri.append(T); owner += ['%s#%d' % (it['piece'], k)] * len(T); slots |= set(PIECES[it['piece']].slots); assert abs(np.linalg.det(it['M']) - 1) < 1e-9
    AI.append({'id': 'outer_hub/interior/%03d' % k, 'piece': it['piece'], 'fbx': 'fbx/%s.fbx' % it['piece'], 'locationUeCm': r9(it['locationUeCm']), 'xAxisUe': r9(it['M'][:, 0]), 'yAxisUe': r9(it['M'][:, 1]), 'zAxisUe': r9(it['M'][:, 2]), 'scale': 1.0,
               'boundsUeCm': [r3(T.reshape(-1, 3).min(0)), r3(T.reshape(-1, 3).max(0))], 'what': it['what']})
    if it['piece'] not in used: used.append(it['piece'])
T = np.concatenate(tri); P_ = T.reshape(-1, 3); own = np.array(owner, object); APc = []
for pn in used:
    V, F, S = ARR[pn]; Lc = V @ K.P.T; first = next(i for i in insts if i['piece'] == pn); wit = []
    for ax, nm in ((0, '+x'), (1, '+y'), (2, '+z')):
        j = int(np.argmax(Lc[:, ax])); wit.append({'extremeOfPieceLocalUe': nm, 'rawFbxCm': r3(V[j]), 'pieceLocalUeCm': r3(Lc[j]), 'siteUeCmOfFirstInstance': r3(np.asarray(first['locationUeCm']) + first['M'] @ Lc[j])})
    APc.append({'piece': pn, 'fbx': 'fbx/%s.fbx' % pn, 'shared': pn in SH, 'instances': sum(1 for i in insts if i['piece'] == pn), 'triangles': int(len(F)), 'slots': PIECES[pn].slots, 'boundsPieceLocalUeCm': [r3(Lc.min(0)), r3(Lc.max(0))], 'what': PIECES[pn].what, 'axisWitnesses': wit})
def inside(lo, hi): return np.all(P_ >= np.asarray(lo) - 1e-6, 1) & np.all(P_ <= np.asarray(hi) + 1e-6, 1)
env = inside(ENV['connector']['min'], ENV['connector']['max']) | inside(ENV['interior']['min'], ENV['interior']['max']); cop = GE.coplanar_pairs(T / 100.0, owner=owner)
ok = len(T) <= CON['budget']['trianglesTotalMax'] and len(slots) <= CON['budget']['sharedMaterialSlotsMax'] and bool(env.all()) and not cop and len(GE.ue_drops(T)) == 0
print('interior  triangles %d / %d | slots %d | vertices outside the envelope %d | coplanar %d | degenerate %d | %s' % (len(T), CON['budget']['trianglesTotalMax'], len(slots), int((~env).sum()), len(cop), len(GE.ue_drops(T)), 'ok' if ok else 'FAIL'))
for h in cop[:10]: print('   coplanar', h)
if (~env).any(): print('   outside', sorted(set(np.repeat(own, 3)[~env].tolist()))[:8], r3(P_[~env].min(0)), r3(P_[~env].max(0)))
FRAME = 'outer_hub site-local Unreal centimetres (MAIN425): +X ship forward, +Y right, +Z up; origin = docked ship origin; nominal floor top Z %g, adapted by engineering together with the pad' % LY.F
jd({'schema': 'w05-p0-assembly/1', 'contract': {'path': CONP, 'sha256': sha(gp(CONP))}, 'site': 'outer_hub', 'frame': FRAME,
    'fbxConvention': 'as ART-WORLD-04: raw FBX vertices are native centimetres relative to the piece pivot in the author frame (x right, y forward, z up); piece-local UE cm = (raw.y, raw.x, raw.z); node convention of the accepted station pieces.',
    'placement': 'site UE cm = locationUeCm + xAxisUe * l.x + yAxisUe * l.y + zAxisUe * l.z for a piece-local UE point l; the axes form a proper rotation and are not an FRotator.',
    'greySlots': sorted(slots), 'greyPreviewColours': {k: LY.GREY[k] for k in sorted(slots)}, 'triangles': int(len(T)), 'budget': CON['budget']['trianglesTotalMax'],
    'rooms': {'connector': {'minXY': [-240, 6000], 'maxXY': [240, 8500], 'clearHeightCm': 350}, 'arrival': {'minXY': [-250, 8521], 'maxXY': [250, 8989], 'clearHeightCm': LY.H_LOW - LY.F}, 'spine': {'minXY': [-200, 9011], 'maxXY': [200, 9880], 'clearHeightCm': LY.H_LOW - LY.F},
              'services': {'minXY': [-1000, 9900], 'maxXY': [1000, 11200], 'clearHeightCm': LY.H_HALL - LY.F}, 'view': {'containedIn': 'services', 'window': {'minUeCm': [350, 9880, -75], 'maxUeCm': [950, 9900, 135]}}},
    'doors': [{'id': 'outer', 'planeY': [8501, 8521], 'clearWidthCm': LY.DOOR['clearWidth'], 'clearHeightCm': LY.DOOR['clearHeight'], 'sillCm': 1.0}, {'id': 'inner', 'planeY': [8989, 9011], 'clearWidthCm': LY.DOOR['clearWidth'], 'clearHeightCm': LY.DOOR['clearHeight'], 'sillCm': 1.0},
              {'id': 'spineMouth', 'planeY': [9880, 9900], 'clearWidthCm': 400.0, 'clearHeightCm': 301.0, 'sillCm': 0.0}],
    'pieces': APc, 'instances': AI}, os.path.join(WORK, 'data', 'assembly.json'))
seg = lambda a, b: float(np.hypot(b[0] - a[0], b[1] - a[1])); plen = {k: round(sum(seg(v[i], v[i + 1]) for i in range(len(v) - 1)), 1) for k, v in L['paths'].items()}
jd({'schema': 'w05-p0-markers/1', 'frame': FRAME, 'serviceAnchors': L['anchors'], 'walkPaths': {'polylinesXYCm': L['paths'], 'lengthsCm': plen, 'note': 'centre lines the check sweeps for clearance; from the pad edge to the counter standing place it is %.0f m. Walk time depends on the runtime speed and must be measured in the game; no speed is assumed here.' % (plen['main'] / 100)},
    'guidance': L['guidance'], 'unknown': {'panelOpenCommand': None, 'interactionRadius': None, 'loadTrigger': None, 'doorMechanism': None, 'note': 'engineering fields the author does not know; left empty on purpose'}}, os.path.join(WORK, 'data', 'markers.json'))
jd({'schema': 'w05-p0-collision-proposal/1', 'status': 'proposal only, default OFF; runtime collision is engineering-owned (contract budget.runtimeCollisionOwner)', 'frame': FRAME,
    'rule': 'axis-aligned boxes in site UE cm, one per solid floor / wall part of the greybox; counters, bench, door leaves, signs, trims and panes are left out (decoration or moving parts)',
    'capsule': {'radiusCm': TR['playerCapsuleRadiusCm'], 'halfHeightCm': TR['playerCapsuleHalfHeightCm']}, 'boxes': [dict(c, id='W05_%03d' % i) for i, c in enumerate(L['collision'])],
    'counters': [{'piece': 'SM_W05_Counter', 'instance': a['id'], 'boundsUeCm': a['boundsUeCm'], 'note': 'optional blocking box'} for a in AI if a['piece'] == 'SM_W05_Counter']}, os.path.join(WORK, 'data', 'collision-proposal.json'))
jd({'schema': 'w05-p0-modules/1', 'note': 'backup item: the parts of this greybox that can be reused for the next station interiors, with the sizes that matter',
    'wall': {'thicknessCm': 20, 'heights': {'lowRoomsClearCm': LY.H_LOW - LY.F, 'hallClearCm': LY.H_HALL - LY.F}, 'rule': 'walls are plain boxes cut to the room; they are not instanced modules in P0'},
    'doorFrame': {'structuralOpeningCm': [200, 250], 'clearBetweenTrimsCm': [LY.DOOR['clearWidth'], LY.DOOR['clearHeight']], 'wallDepthCm': 20, 'leaf': 'SM_W05_DoorLeaf (two per door, sliding)', 'sill': 'SM_W05_DoorSill'},
    'windows': {'view': {'openingCm': [600, 210], 'sillAboveFloorCm': 90, 'pane': 'SM_W05_Pane_View'}, 'supply': {'openingCm': [400, 150], 'sillAboveFloorCm': 100, 'pane': None}},
    'modules': [{'piece': a['piece'], 'fbx': a['fbx'], 'instances': a['instances'], 'triangles': a['triangles'], 'boundsPieceLocalUeCm': a['boundsPieceLocalUeCm'], 'what': a['what']} for a in APc if a['shared']]}, os.path.join(WORK, 'data', 'modules.json'))
jd({'schema': 'w05-p0-reuse/1', 'note': 'frozen inputs, referenced by path (from the 游戏 root) and SHA256; nothing is copied, modified or re-exported',
    'exteriorShell': {'path': W04 + '/SHA256SUMS.txt', 'sha256': sha(gp(W04 + '/SHA256SUMS.txt')), 'what': 'ART-WORLD-04 outer belt greybox P0 (accepted MAIN428): the terminal shell and the connector skin this interior sits in',
                      'pieces': [{'path': W04 + '/fbx/' + f, 'sha256': sha(gp(W04 + '/fbx/' + f))} for f in ('SM_W04_Hub_Terminal.fbx', 'SM_W04_Hub_Connector.fbx', 'SM_W04_Hub_DeckNorth.fbx')], 'assembly': {'path': W04 + '/data/assembly.json', 'sha256': sha(gp(W04 + '/data/assembly.json'))}},
    'kit': 'w04_kit.py, w04_geom.py and fbx_raw.py are byte copies of the frozen ART-WORLD-04 source', 'material': '/Game/Wayfarer/Materials/M_Industrial.M_Industrial (contract reuseReadOnly): the four grey slots are instances of it, engineering-owned'}, os.path.join(WORK, 'data', 'reuse.json'))
jd({'triangles': int(len(T)), 'slots': sorted(slots), 'pieces': len(used), 'instances': len(insts), 'coplanarPairs': len(cop), 'outsideEnvelopeVertices': int((~env).sum()), 'passed': bool(ok), 'seconds': round(time.time() - T0, 1)}, os.path.join(WORK, 'data', 'build-log.json'))
print('W05_BUILD', 'OK' if ok else 'FAILED', 'pieces', len(used), 'instances', len(insts), round(time.time() - T0, 1)); sys.exit(0 if ok else 1)
