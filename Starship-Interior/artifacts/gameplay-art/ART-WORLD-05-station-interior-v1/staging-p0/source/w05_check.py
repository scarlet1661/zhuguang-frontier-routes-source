# ART-WORLD-05 北辰 station interior P0 (Claude, MAIN426): read-only check. numpy only. It does not import the kit, the layout or the build step: it reads the
# exported FBX files raw (w05_fbx), assembly.json, markers.json, collision-proposal.json, reuse.json, both contracts and the frozen WORLD-04 package, and
# re-assembles the interior and the shell from them. Usage: python w05_check.py <游戏 root> <folder with fbx/ and data/> [--no-write]
import sys, os, json, hashlib, time
import numpy as np
G, OUT = sys.argv[1:3]; NOW = '--no-write' in sys.argv; SRC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w05_fbx as FX, w04_geom as GE
T0 = time.time()
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
def jl(p): return json.load(open(p, encoding='utf-8'))
ASM = jl(os.path.join(OUT, 'data', 'assembly.json')); MARK = jl(os.path.join(OUT, 'data', 'markers.json')); COLL = jl(os.path.join(OUT, 'data', 'collision-proposal.json')); REU = jl(os.path.join(OUT, 'data', 'reuse.json'))
CON = jl(gp(ASM['contract']['path'])); ENV = CON['candidateBoundsCm']; TR = CON['traversal']; B4 = 'Starship-Unreal-Lab/' + CON['baseContract']['path'].replace('\\', '/'); C4 = jl(gp(B4)); CHK = []   # the contract gives its base relative to the engineering folder
def chk(name, ok, detail): CHK.append({'check': name, 'passed': bool(ok), 'detail': detail}); print('  %s %s | %s' % ('ok  ' if ok else 'FAIL', name, json.dumps(detail, ensure_ascii=False)[:340]), flush=True)
chk('contract: the assembly names the MAIN426 contract; its base contract is the MAIN425 one', sha(gp(ASM['contract']['path'])) == ASM['contract']['sha256'] and sha(gp(B4)) == CON['baseContract']['sha256'] and ASM['site'] == CON['site'], {'contract': ASM['contract']['sha256'][:16], 'site': ASM['site']})
RAW = {}; tri = []; owner = []; slots = set(); dets = []; bad = []; conv = set(); wit = 0.0
for pc in ASM['pieces']:
    r = FX.read(os.path.join(OUT, pc['fbx'].replace('/', os.sep))); RAW[pc['piece']] = r; conv.add((r['unitScaleFactor'], tuple(r['lclRotation']), tuple(r['axes'])))
    if len(r['F']) != pc['triangles'] or r['materials'] != pc['slots']: bad.append(pc['piece'])
    first = next(e for e in ASM['instances'] if e['piece'] == pc['piece'])
    for w in pc['axisWitnesses']: loc = np.array(w['rawFbxCm'])[[1, 0, 2]]; wit = max(wit, float(np.abs(loc - np.array(w['pieceLocalUeCm'])).max()), float(np.abs(FX.place(loc[None, None], first)[0, 0] - np.array(w['siteUeCmOfFirstInstance'])).max()))
for e in ASM['instances']:
    T = FX.place(RAW[e['piece']]['localUe'], e); tri.append(T); owner += [e['id'] + ' ' + e['piece']] * len(T); slots |= set(RAW[e['piece']]['materials']); dets.append(float(np.linalg.det(np.array([e['xAxisUe'], e['yAxisUe'], e['zAxisUe']]))))
T = np.concatenate(tri); own = np.array(owner, object); P_ = T.reshape(-1, 3); files = sorted(os.listdir(os.path.join(OUT, 'fbx')))
chk('files and FBX: every piece FBX is used; triangles and slot lists equal the assembly; centimetres; the station node convention', files == sorted(p['piece'] + '.fbx' for p in ASM['pieces']) and not bad and len(conv) == 1 and abs(list(conv)[0][0] - 1) < 1e-9,
    {'fbx': len(files), 'mismatched': bad, 'unitScaleFactor': list(conv)[0][0], 'lclRotation': list(list(conv)[0][1])})
chk('budget: triangles, shared grey slots, no texture', len(T) <= CON['budget']['trianglesTotalMax'] and len(slots) <= CON['budget']['sharedMaterialSlotsMax'] and ASM['triangles'] == len(T), {'triangles': int(len(T)), 'max': CON['budget']['trianglesTotalMax'], 'slots': sorted(slots), 'pieces': len(ASM['pieces']), 'instances': len(ASM['instances'])})
chk('placement and witnesses: proper rotations; raw FBX point -> piece-local UE -> site UE reproduces the stated numbers', all(abs(d - 1) < 1e-6 for d in dets) and wit < 0.01, {'instances': len(dets), 'maxWitnessErrorCm': round(wit, 5)})
def inbox(b, pts, tol=1e-6): return np.all(pts >= np.array(b['min'], float) - tol, 1) & np.all(pts <= np.array(b['max'], float) + tol, 1)
env = inbox(ENV['connector'], P_) | inbox(ENV['interior'], P_)
chk('envelope: every vertex lies inside the connector or the interior candidate volume of the contract', bool(env.all()), {'vertices': int(len(P_)), 'outside': int((~env).sum()), 'boundsUeCm': [[round(float(x), 1) for x in P_.min(0)], [round(float(x), 1) for x in P_.max(0)]]})
kc = {k: int(GE.tri_box_hits(T, np.array(v['min'], float), np.array(v['max'], float), eps=-0.1).sum()) for k, v in C4['keepClearCm'].items()}
chk('MAIN425 keep-clear: nothing enters the approach box or the pad box', not any(kc.values()), kc)
# the frozen shell
W04 = os.path.dirname(gp(REU['exteriorShell']['path'])); assert sha(gp(REU['exteriorShell']['path'])) == REU['exteriorShell']['sha256']; A4 = jl(os.path.join(W04, 'data', 'assembly.json'))['sites']['outer_hub']; R4 = {}; t4 = []; o4 = []
for e in A4['instances']:
    if e['piece'] not in R4: R4[e['piece']] = FX.read(os.path.join(W04, e['fbx'].replace('/', os.sep)))
    X = FX.place(R4[e['piece']]['localUe'], e); t4.append(X); o4 += [e['piece']] * len(X)
T4 = np.concatenate(t4); O4 = np.array(o4, object); gap = GE.piece_dist(T / 100.0, T4 / 100.0, reach=0.5) * 100; cop = [h for h in GE.coplanar_pairs(np.concatenate([T, T4]) / 100.0, owner=owner + ['W04 ' + o for o in o4]) if not (h[0].startswith('W04') and h[1].startswith('W04'))]
chk('frozen shell: the interior does not touch the WORLD-04 greybox and shares no plane with it or with itself', gap >= 0.5 and not cop, {'nearestGapCm': round(float(gap), 2), 'coplanarPairs': len(cop), 'first': [list(map(str, h)) for h in cop[:3]], 'shellTriangles': int(len(T4)), 'degenerate': int(len(GE.ue_drops(T)))})
# walking: floor height under the paths, clearance boxes along them
A_, E1, E2 = T[:, 0], T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
def ray(o, d, tris=None):
    a, e1, e2 = (A_, E1, E2) if tris is None else (tris[:, 0], tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]); pv = np.cross(d, e2); det = (pv * e1).sum(1); inv = 1.0 / np.where(np.abs(det) < 1e-12, np.nan, det); tv = o - a
    u = (tv * pv).sum(1) * inv; qv = np.cross(tv, e1); v = (qv @ d) * inv; t = (e2 * qv).sum(1) * inv; t = np.where((u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 1e-6), t, np.inf); j = int(np.argmin(t)); return float(t[j]), j
F = -165.0; hs = []; names = []
for k, pl in MARK['walkPaths']['polylinesXYCm'].items():
    for a, b in zip(pl[:-1], pl[1:]):
        n = max(2, int(np.hypot(b[0] - a[0], b[1] - a[1]) / 10))
        for s in np.linspace(0, 1, n): x, y = a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s; t, j = ray(np.array([x, y, -60.0]), np.array([0, 0, -1.0])); hs.append(-60.0 - t); names.append(own[j].split(' ')[1])
hs = np.array(hs)
chk('walk surface: under every path sample there is floor at the nominal height; the only steps are the 1 cm door sills (limit %g cm)' % TR['thresholdHeightMaxCm'], bool(np.isfinite(hs).all() and hs.min() >= F - 1e-6 and hs.max() <= F + TR['thresholdHeightMaxCm']),
    {'samples': int(len(hs)), 'lowestCm': round(float(hs.min()), 2), 'highestCm': round(float(hs.max()), 2), 'surfaces': sorted(set(names))})
Wm, Wd, Hc = TR['minMainPathWidthCm'], TR['minDoorClearWidthCm'], TR['minDoorClearHeightCm']; doors = [d for d in ASM['doors'] if d['id'] != 'spineMouth']; zs = [(d['planeY'][0] - 25, d['planeY'][1] + 25) for d in doors]; z0 = F + 1.5
main = MARK['walkPaths']['polylinesXYCm']['main']; y0, y1 = main[0][1], main[-1][1] + TR['playerCapsuleRadiusCm']; cuts = [y0] + [v for z in zs for v in z] + [y1]; boxes = []
for i in range(0, len(cuts), 2): boxes.append(('main path %d..%d, %g cm wide' % (cuts[i], cuts[i + 1], Wm), [-Wm / 2, cuts[i], z0], [Wm / 2, cuts[i + 1], F + Hc]))
for d, z in zip(doors, zs): boxes.append(('%s door, %g cm wide' % (d['id'], Wd), [-Wd / 2, z[0], z0], [Wd / 2, z[1], F + Hc]))
r = TR['playerCapsuleRadiusCm']
for k in ('toSupply', 'toView'):
    a, b = MARK['walkPaths']['polylinesXYCm'][k]; boxes.append(('%s, capsule width' % k, [min(a[0], b[0]) - r, a[1] - r, z0], [max(a[0], b[0]) + r, a[1] + r, F + 2 * TR['playerCapsuleHalfHeightCm']]))
res = {n: sorted(set(own[GE.tri_box_hits(T, np.array(lo, float), np.array(hi, float), eps=-0.05)].tolist())) for n, lo, hi in boxes}
chk('clearance: the main path is free %g cm wide and %g cm high, each door %g cm wide and %g cm high, the side paths a capsule wide' % (Wm, Hc, Wd, Hc), not any(res.values()), {'boxes': len(boxes), 'blocked': {k: v[:3] for k, v in res.items() if v}, 'doorClearCm': {d['id']: [d['clearWidthCm'], d['clearHeightCm']] for d in ASM['doors']}})
an = {}
for a in MARK['serviceAnchors']:
    p = np.array(a['positionUeCm'], float); t, j = ray(np.array([p[0], p[1], -60.0]), np.array([0, 0, -1.0])); h = GE.tri_box_hits(T, [p[0] - r, p[1] - r, z0], [p[0] + r, p[1] + r, F + 2 * TR['playerCapsuleHalfHeightCm']], eps=-0.05); an[a['id'].split('/')[-1]] = {'floorCm': round(-60.0 - t, 2), 'blockedBy': sorted(set(own[h].tolist()))[:2]}
chk('anchors: every proposed standing place is on the floor with room for the player capsule', all(abs(v['floorCm'] - F) <= 1.01 and not v['blockedBy'] for v in an.values()), an)
cb = COLL['boxes']; fl = [c for c in cb if c['kind'] == 'floor']; pts = np.array([[a[0] + (b[0] - a[0]) * s, a[1] + (b[1] - a[1]) * s] for pl in MARK['walkPaths']['polylinesXYCm'].values() for a, b in zip(pl[:-1], pl[1:]) for s in np.linspace(0, 1, 60)])
cov = np.zeros(len(pts), bool); cin = True
for c in cb:
    lo, hi = np.array(c['minUeCm']), np.array(c['maxUeCm']); cin &= bool(inbox(ENV['connector'], np.array([lo, hi])).all() or inbox(ENV['interior'], np.array([lo, hi])).all())
    if c['kind'] == 'floor': cov |= (pts[:, 0] >= lo[0]) & (pts[:, 0] <= hi[0]) & (pts[:, 1] >= lo[1] - 1.6) & (pts[:, 1] <= hi[1] + 1.6)
chk('collision proposal: boxes inside the envelope, floor boxes under every path sample, marked OFF', cin and bool(cov.all()) and 'OFF' in COLL['status'], {'boxes': len(cb), 'floors': len(fl), 'pathSamplesWithoutFloorBox': int((~cov).sum())})
# sight line from the view window to the berth
eye = np.array(next(a['positionUeCm'] for a in MARK['serviceAnchors'] if a['id'].endswith('/view')), float) + np.array([0, 0, 160.0]); keep = np.array(['Pane' not in o for o in owner]); TA = np.concatenate([T[keep], T4]); OA = np.concatenate([own[keep], np.array(['W04 ' + o for o in o4], object)])
tg = [np.array([x, y, z], float) for x in (-800, 0, 800) for y in (-300, 300) for z in (-100, 200)]; first = []
for g in tg: d = g - eye; L = np.linalg.norm(d); t, j = ray(eye, d / L, TA); first.append(OA[j] if t < L else 'clear')
own_block = [f for f in first if f != 'clear' and not f.startswith('W04')]
chk('view window: nothing of this package stands between the window and the berth (the frozen shell does: recorded as a conflict, not repaired here)', not own_block, {'eyeUeCm': eye.tolist(), 'raysToTheShipBox': len(tg), 'clear': first.count('clear'), 'firstBlockers': {k: first.count(k) for k in sorted(set(first))}})
REP = {'task': 'ART-WORLD-05 北辰 station interior P0 (MAIN426)', 'passed': sum(c['passed'] for c in CHK), 'total': len(CHK), 'checks': CHK, 'method': 'read-only, numpy; raw FBX read; the kit, the layout and the build step are not imported',
       'conflicts': [{'id': 'W05-C01', 'what': 'the sight line from the view window to the berth is closed by the frozen WORLD-04 terminal front wall', 'blocker': 'SM_W04_Hub_Terminal, front wall block X 300..1214, Y 8302..8490, Z -211..365 (and its glass band box Y 8294..8306)',
                      'neededOpeningUeCm': {'min': [430, 8290, -75], 'max': [1000, 8495, 135]}, 'status': 'not repaired: the contract forbids changing the frozen shell; the hall window, the bench and the view anchor are in place and need no change if engineering opens the wall'}],
       'notChecked': ['engine import', 'runtime collision and camera', 'walk time (needs the runtime speed)', 'service panels', 'look in the game'], 'seconds': round(time.time() - T0, 1)}
if not NOW: json.dump(REP, open(os.path.join(OUT, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('W05_CHECK', '%d/%d' % (REP['passed'], REP['total']), 'written' if not NOW else 'not written', round(time.time() - T0, 1)); sys.exit(0 if REP['passed'] == REP['total'] else 1)
