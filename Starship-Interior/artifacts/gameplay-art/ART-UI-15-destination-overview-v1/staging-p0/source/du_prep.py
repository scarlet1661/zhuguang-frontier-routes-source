# ART-UI-15 destination overview staging-p0 (Claude, MAIN442): data step. Evaluates the installed position expressions of the eight places and the two
# bodies (WayfarerStellar.cpp Bodies / Locations, metres), each asserted as a source line, takes names and types from WayfarerCatalog.cpp Places, groups
# places into regions by distance, and projects everything with ONE fixed oblique projection: once for the whole system, once per region.
# No place is moved; no orbit, jump point or route is invented. Output: <work>/overview.json (positions, regions, screen coordinates, scales).
# Usage: python du_prep.py <游戏 root> <work dir>
import sys, os, json, hashlib, math
ROOT, W = sys.argv[1:3]; LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); SRC = 'Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/'
lab = lambda rel: os.path.join(LAB, *rel.replace('\\', '/').split('/')); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
CONP = 'Docs/ArtContracts/ART-UI-15-destination-overview-main442.json'; CON = json.load(open(lab(CONP), encoding='utf-8')); A = {}
def need(key, rel, s):
    t = open(lab(rel), encoding='utf-8').read(); assert s in t, ('source line not found: read it again', key, s); A[key] = {'file': rel, 'line': t[:t.index(s)].count('\n') + 1, 'text': s}
ST, CAT, HUD, RP = SRC + 'WayfarerStellar.cpp', SRC + 'WayfarerCatalog.cpp', SRC + 'WayfarerClientHUD.cpp', SRC + 'WayfarerRoutePreview.cpp'
need('bodyAgri', ST, '{TEXT("agri_world"),FVector3d(42000000000.,1200000000.,-9000000000.),6000000.},'); need('bodyMoon', ST, '{TEXT("mining_moon"),FVector3d(55000000000.,-2800000000.,18000000000.),1800000.}')
need('haven', ST, 'auto Haven=Green.Center+FVector3d(0,1200000.,-7500000.);'); need('meadow', ST, 'auto Meadow=Green.Center+FVector3d(7800000.,900000.,1000000.);'); need('relay', ST, 'auto Relay=FVector3d(49000000000.,6000000000.,4000000000.);')
need('mineUp', ST, 'const auto MineUp=FVector3d(.2,.9,.3).GetSafeNormal();'); need('agriSurface', ST, 'Add(TEXT("agri_surface"),TEXT("agri_world"),Green.Center+FVector3d(0,Green.Radius+1000,0),')
need('mineSurface', ST, 'Add(TEXT("mine_surface"),TEXT("mining_moon"),Rock.Center+MineUp*(Rock.Radius+1000),'); need('outerHub', ST, 'Add(TEXT("outer_hub"),TEXT(""),FVector3d(80e9,4e9,32e9),')
need('beltMine', ST, 'Add(TEXT("belt_mine"),TEXT(""),FVector3d(80.22e9,4.12e9,32.18e9),'); need('silentRelay', ST, 'Add(TEXT("silent_relay"),TEXT(""),FVector3d(79.84e9,3.85e9,32.31e9),')
NAMES = [('haven', '启明港'), ('relay', '远望站'), ('meadow', '麦穗站'), ('agri_surface', '青禾地表港'), ('mine_surface', '石脊矿港'), ('outer_hub', '北辰补给站'), ('belt_mine', '砾环采掘点'), ('silent_relay', '寂静中继站')]
for i, n in NAMES: need('place_' + i, CAT, '{TEXT("%s"),TEXT("%s"),' % (i, n))
need('outerHeader', HUD, 'if(Place.Id==TEXT("outer_hub"))Line(Body,TEXT("外缘矿带"),18);'); need('placeButtons', HUD, 'Cmd(Body,Place.Name+(Here?TEXT(" · 当前停靠"):TEXT(" · ")+WFUI225::RouteRow('); need('destinationsOnlyDocked', HUD, 'if(!G.Flight.State.Dock.IsEmpty()){')
need('panelWidth', HUD, 'Root->AddSlot().HAlign(HAlign_Right).VAlign(VAlign_Top).Padding(32)[SNew(SBox).WidthOverride(380)[SNew(SBorder).BorderImage(Theme->Brush(TEXT("panel"))).Padding(14)[Body]]];')
need('straightMetres', RP, '{"straightMetres",(B0->Frame.Origin-A->Frame.Origin).Size()},{"quantumMetres",Route.LengthMetres},'); need('distanceFormat', RP, 'return Km>=100000.?FString::Printf(TEXT("%.2f万 km"),Km/10000.):FString::Printf(TEXT("%.1f km"),Km);')
need('surfaceType', RP, '{"destinationType",WFCatalog::IsSurface(Destination)?"地表港":"空间站"},')
STATUS = {rel.replace('\\', '/'): {'contractSha256': h, 'currentSha256': sha(lab(rel)), 'same': sha(lab(rel)) == h} for rel, h in CON['sourceHashes'].items()}
# ---- the installed expressions, evaluated (metres; Y is the up axis of the system frame)
add = lambda a, b: [a[i] + b[i] for i in range(3)]; mul = lambda a, k: [x * k for x in a]; norm = lambda a: mul(a, 1 / math.sqrt(sum(x * x for x in a))); dist = lambda a, b: math.sqrt(sum((a[i] - b[i]) ** 2 for i in range(3)))
BODY = {'agri_world': {'center': [42000000000., 1200000000., -9000000000.], 'radius': 6000000.}, 'mining_moon': {'center': [55000000000., -2800000000., 18000000000.], 'radius': 1800000.}}; G, R = BODY['agri_world'], BODY['mining_moon']; MU = norm([.2, .9, .3])
POS = {'haven': add(G['center'], [0, 1200000., -7500000.]), 'meadow': add(G['center'], [7800000., 900000., 1000000.]), 'relay': [49000000000., 6000000000., 4000000000.], 'agri_surface': add(G['center'], [0, G['radius'] + 1000, 0]),
       'mine_surface': add(R['center'], mul(MU, R['radius'] + 1000)), 'outer_hub': [80e9, 4e9, 32e9], 'belt_mine': [80.22e9, 4.12e9, 32.18e9], 'silent_relay': [79.84e9, 3.85e9, 32.31e9]}
BODYOF = {'haven': 'agri_world', 'meadow': 'agri_world', 'agri_surface': 'agri_world', 'mine_surface': 'mining_moon'}; SURFACE = {'agri_surface', 'mine_surface'}
KIND = {i: ('surface' if i in SURFACE else 'mining' if i == 'belt_mine' else 'station') for i, _ in NAMES}
# ---- regions: places closer than 1e9 m to each other belong together (single-link); a body joins the region of its places
ids = [i for i, _ in NAMES]; grp = {i: i for i in ids}
def find(i):
    while grp[i] != i: i = grp[i]
    return i
for a in ids:
    for b in ids:
        if a < b and dist(POS[a], POS[b]) < 1e9: grp[find(a)] = find(b)
REG = {}
for i in ids: REG.setdefault(find(i), []).append(i)
REG = sorted(REG.values(), key=lambda m: min(ids.index(x) for x in m)); assert [len(m) for m in REG] == [3, 1, 1, 3], REG
# ---- one fixed oblique projection for everything: screen x = X + 0.5 cos30 Z, screen y (up) = Y + 0.5 sin30 Z
CX, CY = 0.5 * math.cos(math.radians(30)), 0.5 * math.sin(math.radians(30)); proj = lambda p: (p[0] + CX * p[2], p[1] + CY * p[2]); ground = lambda p: (p[0] + CX * p[2], CY * p[2])
def fit(points, w, h, pad):
    xs = [q[0] for q in points]; ys = [q[1] for q in points]; sx = (w - 2 * pad) / max(max(xs) - min(xs), 1e-9); sy = (h - 2 * pad) / max(max(ys) - min(ys), 1e-9); k = min(sx, sy); ox = (w - (max(xs) + min(xs)) * k) / 2; oy = (h + (max(ys) + min(ys)) * k) / 2
    return k, (lambda q: [round(ox + q[0] * k, 2), round(oy - q[1] * k, 2)])
def nice(metres_per_px, target_px):
    raw = metres_per_px * target_px; e = 10 ** math.floor(math.log10(raw)); m = min((1, 2, 5, 10), key=lambda c: abs(c * e - raw)) * e; return m
def km(m):
    k = m / 1000.; return '%.2f万 km' % (k / 10000.) if k >= 100000. else '%.1f km' % k
def barlabel(m): k = m / 1000.; return ('%g万 km' % (k / 10000.)) if k >= 10000 else ('%g km' % k)
need('frameOrigin', ST, 'const auto LocalFrame=Frame(Position,Up);'); need('bodyNamesOpen', ST, '// Stable prototype body identities; public planet names/art remain open.')
P2 = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-UI-14-quantum-chain-v1', 'staging-p2'); P2SHA = '7a50fad5305e20f5faf8b1eeb3ec37c820a6d01b1d7142b9437075b59c6b2475'; assert sha(os.path.join(P2, 'SHA256SUMS.txt')) == P2SHA
COL = json.load(open(os.path.join(P2, 'quantum.json'), encoding='utf-8'))['installed']['colours']; COL['amber'] = '#FFB547'
OW, OH, LW, LH = 352, 112, 352, 116
cent = {n: [sum(POS[i][a] for i in m) / len(m) for a in range(3)] for n, m in enumerate(REG)}
k, S = fit([proj(c) for c in cent.values()] + [ground(c) for c in cent.values()], OW, OH, 26); bar = nice(1 / k, 70)
OV = {'size': [OW, OH], 'metresPerUnit': 1 / k, 'scaleBar': {'metres': bar, 'units': round(bar * k, 2), 'label': barlabel(bar)}, 'regions': [{'index': n, 'places': m, 'at': S(proj(cent[n])), 'foot': S(ground(cent[n])), 'heightMetres': cent[n][1]} for n, m in enumerate(REG)]}
LOC = []
for n, m in enumerate(REG):
    # the reference plane of a local view passes through the lowest place of the region, so the stems show height differences inside the region
    y0 = min(POS[i][1] for i in m); foot = lambda p, y0=y0: (p[0] + CX * p[2], y0 + CY * p[2])
    bodies = sorted({BODYOF[i] for i in m if i in BODYOF}); pts = [proj(POS[i]) for i in m] + ([] if bodies else [foot(POS[i]) for i in m]); c0 = cent[n]
    for b in bodies:
        c, r = BODY[b]['center'], BODY[b]['radius']; pts += [(proj(c)[0] + sx * r, proj(c)[1] + sy * r) for sx in (-1, 1) for sy in (-1, 1)]
    if len(m) == 1 and not bodies: half = 50000.; pts += [(proj(c0)[0] + sx * half, proj(c0)[1] + sy * half * .3) for sx in (-1, 1) for sy in (-1, 1)]
    k, S = fit(pts, LW, LH, 26); bar = nice(1 / k, 60)
    LOC.append({'index': n, 'size': [LW, LH], 'shown': len(m) > 1 or bool(bodies), 'stems': not bodies,'metresPerUnit': 1 / k, 'scaleBar': {'metres': bar, 'units': round(bar * k, 2), 'label': barlabel(bar)}, 'planeHeightMetres': y0,
                'places': [{'id': i, 'at': S(proj(POS[i])), 'foot': S(foot(POS[i])), 'aboveThePlaneMetres': POS[i][1] - y0} for i in m], 'bodies': [{'id': b, 'at': S(proj(BODY[b]['center'])), 'radiusUnits': round(BODY[b]['radius'] * k, 2)} for b in bodies]})
PAIRS = {a: {b: {'straightMetres': dist(POS[a], POS[b]), 'label': km(dist(POS[a], POS[b]))} for b in ids if b != a} for a in ids}
assert abs(dist(POS['haven'], POS['meadow']) - math.sqrt(7.8e6 ** 2 + 3e5 ** 2 + 8.5e6 ** 2)) < 1e-3
D = {'task': 'ART-UI-15 destination overview staging-p0 (MAIN442)', 'contract': {'path': 'Starship-Unreal-Lab/' + CONP, 'sha256': sha(lab(CONP))}, 'gameplayEnabled': False, 'units': 'metres; Y is up',
     'places': [{'id': i, 'name': n, 'type': '地表港' if i in SURFACE else '空间站', 'kind': KIND[i], 'position': POS[i], 'body': BODYOF.get(i), 'region': next(k for k, m in enumerate(REG) if i in m)} for i, n in NAMES], 'bodies': BODY,
     'kindNote': 'station / surface follow the installed IsSurface; "mining" for belt_mine is the author\'s reading of its installed name 砾环采掘点 (proposal for the backup mark)', 'regions': [{'index': n, 'places': m, 'header': '外缘矿带' if 'outer_hub' in m else None} for n, m in enumerate(REG)], 'regionRule': 'single-link grouping at 1e9 m; gives 3 / 1 / 1 / 3',
     'projection': {'kind': 'fixed oblique (cabinet): right = X + 0.5 cos30 Z, up = Y + 0.5 sin30 Z', 'cx': CX, 'cy': CY, 'sameInEveryView': True, 'stems': 'a thin line from each mark down to the reference plane shows the height (Y) it has in the real coordinates'}, 'overview': OV, 'locals': LOC, 'straight': PAIRS,
     'colours': COL, 'coloursFrom': {'package': 'ART-UI-14-quantum-chain-v1/staging-p2', 'sha256': P2SHA, 'note': 'installed.colours; amber #FFB547 is the F1 tab accent used in the UI-14 samples'},
     'panel': {'outerSU': 380, 'innerSU': 352, 'rightSU': 32, 'topSU': 32, 'paddingSU': 14}, 'sourceStatus': STATUS, 'anchors': A}
os.makedirs(W, exist_ok=True); json.dump(D, open(os.path.join(W, 'overview.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
HERE = os.path.dirname(os.path.abspath(__file__)); rd = lambda f: open(os.path.join(HERE, f), encoding='utf-8').read(); T = rd('overview.template.html')
for mk, v in (('/*@ADAPTER@*/', rd('overview-adapter.js')), ('/*@DATA@*/{}', json.dumps(D, ensure_ascii=False)), ('/*@FIXTURE@*/{}', json.dumps(json.loads(rd('fixture.json')), ensure_ascii=False))): assert T.count(mk) == 1, mk; T = T.replace(mk, v)
open(os.path.join(W, 'destination-overview.html'), 'w', encoding='utf-8', newline='\n').write(T)
print('DU_PREP anchors', len(A), '| regions', REG, '| overview bar', OV['scaleBar']['label'], '| local bars', [l['scaleBar']['label'] for l in LOC], '| moved:', [k.split('/')[-1] for k, v in STATUS.items() if not v['same']])
for r in OV['regions']: print('  overview region', r['index'], r['at'], 'foot', r['foot'])
for l in LOC: print('  local', l['index'], [(p['id'], p['at'], p['foot']) for p in l['places']], l['bodies'])
print('  straight 启明→远望', PAIRS['haven']['relay']['label'], '| 启明→北辰', PAIRS['haven']['outer_hub']['label'], '| 启明→麦穗', PAIRS['haven']['meadow']['label'])
