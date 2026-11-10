# ART-WORLD-05 candidate-window-p1 (Claude, MAIN428 follow-up): read-only check. numpy only; it does not import the builder. It reads the candidate FBX raw, the
# frozen WORLD-04 and WORLD-05 packages, the follow-up contract and the data files of this folder.
# Usage: python w06_check.py <游戏 root> <folder with fbx/ and data/> [--no-write]
import sys, os, json, hashlib, time
import numpy as np
G, OUT = sys.argv[1:3]; NOW = '--no-write' in sys.argv; SRC = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w05_fbx as FX, w04_geom as GE
T0 = time.time()
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
def jl(p): return json.load(open(p, encoding='utf-8'))
CONP = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-05-station-interior-main428-followup.json'; CON = jl(gp(CONP)); AC = CON['authorAllowedChange']; LO, HI = np.array(AC['cutRegionSiteUeCm']['min'], float), np.array(AC['cutRegionSiteUeCm']['max'], float)
IDX = jl(os.path.join(OUT, 'data', 'install-index.json')); CD = jl(os.path.join(OUT, 'data', 'collision-diff.json')); NAME = IDX['replace']['piece']; GA = 'Starship-Interior/artifacts/gameplay-art/'; W04 = GA + 'ART-WORLD-04-outer-belt-v1/staging-p0'; W05 = GA + 'ART-WORLD-05-station-interior-v1/staging-p0'
A4 = jl(gp(W04 + '/data/assembly.json'))['sites']['outer_hub']; A5 = jl(gp(W05 + '/data/assembly.json')); M5 = jl(gp(W05 + '/data/markers.json')); C4 = jl(gp('Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-04-outer-belt-main425.json')); C5 = jl(gp('Starship-Unreal-Lab/' + CON['baseContract']['path'])); CHK = []
def chk(name, ok, detail): CHK.append({'check': name, 'passed': bool(ok), 'detail': detail}); print('  %s %s | %s' % ('ok  ' if ok else 'FAIL', name, json.dumps(detail, ensure_ascii=False)[:340]), flush=True)
cand = FX.read(os.path.join(OUT, 'fbx', NAME + '.fbx')); old = FX.read(gp(W04 + '/fbx/%s.fbx' % NAME)); e4 = next(e for e in A4['instances'] if e['piece'] == NAME); TN, TO = FX.place(cand['localUe'], e4), FX.place(old['localUe'], e4)
chk('frozen inputs: the follow-up contract names the frozen interior; the replaced file is the frozen terminal', sha(gp(W05 + '/SHA256SUMS.txt')) == CON['frozenBase']['sha256'] and sha(gp(W04 + '/fbx/%s.fbx' % NAME)) == IDX['replace']['frozen']['sha256'] and sorted(os.listdir(os.path.join(OUT, 'fbx'))) == [NAME + '.fbx'],
    {'contract': sha(gp(CONP))[:16], 'frozenTerminal': IDX['replace']['frozen']['sha256'][:16], 'candidate': sha(os.path.join(OUT, 'fbx', NAME + '.fbx'))[:16]})
chk('same piece interface: slot list, units, node convention and placement as the frozen terminal', cand['materials'] == old['materials'] and cand['unitScaleFactor'] == old['unitScaleFactor'] and cand['lclRotation'] == old['lclRotation'] and cand['axes'] == old['axes'] and IDX['replace']['placement']['locationUeCm'] == e4['locationUeCm'],
    {'slots': cand['materials'], 'unitScaleFactor': cand['unitScaleFactor'], 'pivotUeCm': e4['locationUeCm']})
ky = lambda t: tuple(sorted(map(tuple, np.round(t, 2)))); ko = {ky(t) for t in TO}; kn = {ky(t) for t in TN}; gone = np.array([ky(t) not in kn for t in TO]); new = np.array([ky(t) not in ko for t in TN])
WB = [(np.array([300, 8302, -211.0]), np.array([1214, 8490, 365.0])), (np.array([424, 8294, -20.0]), np.array([3000, 8306, 260.0]))]; inb = lambda X: np.array([any(np.all(t >= lo - 0.01) and np.all(t <= hi + 0.01) for lo, hi in WB) for t in X])
grow = [(lo - 2.5, hi + 3.5) for lo, hi in WB] + [(LO - 3, HI + 3)]; inn = np.array([any(np.all(t >= lo) and np.all(t <= hi) for lo, hi in grow) for t in TN[new]])
chk('scope: only the two replaced boxes changed, new faces stay in them or in the contract cut region; every other triangle is the frozen one', bool(inb(TO[gone]).all() and inn.all()) and len(TN) - len(TO) <= AC['limits']['newTrianglesMax'],
    {'frozenTriangles': int(len(TO)), 'candidateTriangles': int(len(TN)), 'added': int(len(TN) - len(TO)), 'limit': AC['limits']['newTrianglesMax'], 'frozenTrianglesRemoved': int(gone.sum()), 'removedOutsideTheTwoBoxes': int((~inb(TO[gone])).sum()), 'newOutsideTheTwoBoxes': int((~inn).sum())})
bo, bn = [TO.reshape(-1, 3).min(0), TO.reshape(-1, 3).max(0)], [TN.reshape(-1, 3).min(0), TN.reshape(-1, 3).max(0)]
JAMB = (np.array([296, 8200, -209.0]), np.array([420, 8320, 300.0])); op = GE.tri_box_hits(TN, LO + [8, 0, 8], HI - [8, 0, 8], eps=-0.05); injamb = np.array([bool(np.all(t >= JAMB[0] - 0.01) and np.all(t <= JAMB[1] + 0.01)) for t in TN[op]])
chk('outline: the bounds of the terminal are unchanged; inside the opening there is nothing but the frozen door jamb trim that already stood there', np.allclose(bo, bn) and bool(injamb.all()),
    {'boundsUeCm': [[round(float(x), 1) for x in b] for b in bn], 'trianglesInTheOpening': int(op.sum()), 'allOfThemTheFrozenJamb': bool(injamb.all()), 'jambBoxUeCm': [JAMB[0].tolist(), JAMB[1].tolist()], 'openingBetweenFrameBarsCm': [float(HI[0] - LO[0] - 12), float(HI[2] - LO[2] - 12)], 'openingClearOfTheJambCm': [float(HI[0] - 6 - 420), float(HI[2] - LO[2] - 12)]})
# the whole scene with the candidate terminal
t4 = [TN]; o4 = [NAME + ' (candidate)']; R = {}
for e in A4['instances']:
    if e['piece'] == NAME: continue
    if e['piece'] not in R: R[e['piece']] = FX.read(gp(W04 + '/' + e['fbx']))
    X = FX.place(R[e['piece']]['localUe'], e); t4.append(X); o4 += [e['piece']] * (len(X) - 0) if False else []; o4.append(e['piece'])
own4 = np.concatenate([np.full(len(x), n, object) for x, n in zip(t4, o4)]); T4 = np.concatenate(t4); t5 = []; o5 = []
for e in A5['instances']:
    if e['piece'] not in R: R[e['piece']] = FX.read(gp(W05 + '/' + e['fbx']))
    X = FX.place(R[e['piece']]['localUe'], e); t5.append(X); o5.append(np.full(len(X), e['piece'], object))
T5 = np.concatenate(t5); own5 = np.concatenate(o5); cop = [h for h in GE.coplanar_pairs(np.concatenate([TN, T5]) / 100.0, owner=['T'] * len(TN) + ['I'] * len(T5)) if 'T' in (h[0], h[1])]; gap = GE.piece_dist(TN / 100.0, T5 / 100.0, reach=0.5) * 100
kc = {k: int(GE.tri_box_hits(TN, np.array(v['min'], float), np.array(v['max'], float), eps=-0.1).sum()) for k, v in C4['keepClearCm'].items()}; env = {k: int(GE.tri_box_hits(TN, np.array(v['min'], float), np.array(v['max'], float), eps=-1.0).sum()) for k, v in C5['candidateBoundsCm'].items()}
chk('neighbours: no coplanar or degenerate face; still clear of the interior, the MAIN425 keep-clear boxes and the MAIN426 volumes', not cop and gap >= 0.5 and not any(kc.values()) and not any(env.values()) and len(GE.ue_drops(TN)) == 0, {'coplanarPairs': len(cop), 'gapToTheInteriorCm': round(float(gap), 2), 'keepClear': kc, 'insideInteriorVolumes': env})
keep = np.array(['Pane' not in o for o in own5]); TA = np.concatenate([T4, T5[keep]]); OA = np.concatenate([own4, own5[keep]]); A_, E1, E2 = TA[:, 0], TA[:, 1] - TA[:, 0], TA[:, 2] - TA[:, 0]
def ray(o, g):
    d = g - o; L = np.linalg.norm(d); d = d / L; pv = np.cross(d, E2); det = (pv * E1).sum(1); inv = 1.0 / np.where(np.abs(det) < 1e-12, np.nan, det); tv = o - A_; u = (tv * pv).sum(1) * inv; qv = np.cross(tv, E1); v = (qv @ d) * inv; t = (E2 * qv).sum(1) * inv
    t = np.where((u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 1e-6), t, np.inf); j = int(np.argmin(t))
    if t[j] >= L: return None
    h = o + d * t[j]; nm = str(OA[j]); return (nm + ': door jamb trim') if ('Terminal' in nm and np.all(h >= JAMB[0] - 0.1) and np.all(h <= JAMB[1] + 0.1)) else (nm + ': wall' if 'Terminal' in nm else nm)
eye0 = np.array(next(a['positionUeCm'] for a in M5['serviceAnchors'] if a['id'].endswith('/view')), float) + [0, 0, 160.0]; tg = [np.array([x, y, z], float) for x in (-800, 0, 800) for y in (-300, 300) for z in (-100, 200)]; tab = []
for dx in (-32, 0, 32):
    for dz in (-10, 0, 10):
        e = eye0 + [dx, 0, dz]; hits = [ray(e, g) for g in tg]; tab.append({'eyeUeCm': e.tolist(), 'clear': sum(h is None for h in hits), 'of': len(tg), 'blockers': sorted({h for h in hits if h})})
allb = [b for r in tab for b in r['blockers']]; wallhit = [b for b in allb if b.endswith(': wall') or b.startswith('SM_W05')]
chk('sight line: from the view standing place (and +-32 cm sideways, +-10 cm in eye height) no ray to the twelve berth targets hits the front wall, the window band or the interior any more', not wallhit,
    {'eyePositions': len(tab), 'rays': len(tab) * len(tg), 'clear': sum(r['clear'] for r in tab), 'stillBlockedBy': sorted(set(allb)), 'note': 'the rays that stay blocked are conflict W05-C02', 'paneExcluded': 'SM_W05_Pane_View (tested separately by engineering)'})
P5 = jl(gp(W05 + '/data/collision-proposal.json')); F = -165.0; TR = C5['traversal']; pl = M5['walkPaths']['polylinesXYCm']; add = CD['add']; r_ = TR['playerCapsuleRadiusCm']
def over(b, lo, hi): return bool(np.all(np.array(b['minUeCm']) < np.array(hi) - 0.01) and np.all(np.array(b['maxUeCm']) > np.array(lo) + 0.01))
walk = [('main', [-TR['minMainPathWidthCm'] / 2, pl['main'][0][1], F + 1.5], [TR['minMainPathWidthCm'] / 2, pl['main'][-1][1] + r_, F + TR['minDoorClearHeightCm']])] + [(k, [min(a[0], b[0]) - r_, a[1] - r_, F + 1.5], [max(a[0], b[0]) + r_, a[1] + r_, F + 178]) for k in ('toSupply', 'toView') for a, b in [pl[k]]]
blk = {n: [b['id'] for b in add if over(b, lo, hi)] for n, lo, hi in walk}; hole = [b['id'] for b in add if b['kind'] == 'wall' and over(b, LO + [1, 20, 1], HI - [1, 20, 1])]; guards = [b for b in add if b['kind'] == 'glassGuard']; st = [b for b in add if b['kind'] == 'staticBlock']
chk('collision difference: the new wall boxes leave the hole open, the guards are separate boxes, the static blocks stay off every walk path; default OFF', not any(blk.values()) and not hole and len(guards) == 2 and len(st) == 3 and 'OFF' in CD['status'] and CD['base']['sha256'] == sha(gp(W05 + '/data/collision-proposal.json')),
    {'added': len(add), 'wallBoxesInTheHole': hole, 'glassGuards': [g['id'] for g in guards], 'staticBlocks': [s['id'] for s in st], 'blockingAWalkPath': {k: v for k, v in blk.items() if v}, 'baseBoxesKept': len(P5['boxes'])})
REP = {'task': 'ART-WORLD-05 candidate-window-p1 (MAIN428 follow-up)', 'candidate': {'path': 'fbx/%s.fbx' % NAME, 'sha256': sha(os.path.join(OUT, 'fbx', NAME + '.fbx')), 'triangles': int(len(TN))}, 'passed': sum(c['passed'] for c in CHK), 'total': len(CHK), 'checks': CHK, 'sightLines': tab, 'conflicts': [{'id': 'W05-C02', 'what': 'four of the twelve rays (the two berth targets at X -800, the stern side of the ship box) still end on frozen parts outside the allowed cut', 'blockers': ['door jamb trim of SM_W04_Hub_Terminal: box X 296..420, Y 8200..8320, Z -209..300; its part Y 8200..8290 is outside the cut region, so trimming inside the region alone would not clear the rays', 'SM_W04_Hub_Connector skin (X up to 292, Y 6000..8310) for the eye position 32 cm to +X'],
        'effect': 'the opening is clear from X 420 to X 994; rays that cross the wall plane at X 373..420 meet the jamb', 'options': ['allow the jamb trim to be narrowed to X 296..350 over its whole depth (about 0 new triangles)', 'accept 8 of 12: bow and midship of the berth are seen, the stern edge is not'], 'status': 'recorded, not repaired (outside the contract cut region)'}],
       'method': 'read-only, numpy; raw FBX read; the builder is not imported', 'notChecked': ['the pane and its material', 'manual camera positions other than the listed eye points', 'engine import, runtime collision, walking in the game'], 'seconds': round(time.time() - T0, 1)}
if not NOW: json.dump(REP, open(os.path.join(OUT, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
print('W06_CHECK', '%d/%d' % (REP['passed'], REP['total']), round(time.time() - T0, 1)); sys.exit(0 if REP['passed'] == REP['total'] else 1)
