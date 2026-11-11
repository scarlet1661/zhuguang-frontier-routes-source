# ART-UI-15 destination overview staging-p1 (Claude, MAIN443): packaging. Builds <package>.building, writes field-mapping.json, slate-layout.json,
# marks-slate.json, README.md, manifest.json and SHA256SUMS.txt, verifies, renames. Refuses to overwrite. staging-p0 is only read.
# Usage: python du_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil, math
from PIL import Image
ROOT, W, PKG = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
D = jl(os.path.join(W, 'overview.json')); CK = jl(os.path.join(W, 'overview-check.json')); UI15 = os.path.dirname(os.path.normpath(PKG)); P0 = os.path.join(UI15, 'staging-p0')
assert os.path.basename(os.path.normpath(PKG)) == 'staging-p1' and UI15 == os.path.dirname(HERE) and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
req = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); top = req[req.index('## MAIN'):req.index('## MAIN', req.index('## MAIN') + 1)]; i443 = req.index('## MAIN443'); s443 = req[i443:req.index('## MAIN', i443 + 5)]
# MAIN444 (engineering evidence, read 2026-11-10) sits above MAIN443 and says the author continues the MAIN443 main item with no new author work
assert 'UI15 P1' in s443 and (top.startswith('## MAIN443') or (top.startswith('## MAIN444') and 'Claude继续MAIN443主项' in top)), 'the top MAIN section changed: read it again\n' + top[:400]
for k in ('contract', 'review'): assert sha(os.path.join(LAB, *D[k]['path'].split('/')[1:])) == D[k]['sha256'], 'the ' + k + ' changed: read it again'
assert sha(os.path.join(P0, 'SHA256SUMS.txt')) == D['previous']['sha256']
for l in open(os.path.join(P0, 'SHA256SUMS.txt'), encoding='utf-8'): h, f = l.rstrip('\n').split('  ', 1); assert sha(os.path.join(P0, f.replace('/', os.sep))) == h, f
assert CK['passed'] == CK['total'] and not CK['errors'] and all(v['same'] for v in D['sourceStatus'].values())
FR = ['k01-near-port-choice.png', 'k02-outer-long-chain-scrolled.png', 'k03-transit-read-only.png']
for d in ('frames/720', 'frames/1080', 'source'): os.makedirs(os.path.join(BLD, *d.split('/')))
for r, size in ((720, (1280, 720)), (1080, (1920, 1080))):
    assert sorted(os.listdir(os.path.join(W, 'frames', str(r)))) == FR
    for f in FR: p = os.path.join(W, 'frames', str(r), f); assert Image.open(p).size == size; shutil.copyfile(p, os.path.join(BLD, 'frames', str(r), f))
for f in ('destination-overview.html', 'destination-overview.svg', 'overview.json', 'overview-check.json'): shutil.copyfile(os.path.join(W, f), os.path.join(BLD, f))
SRCF = ['du_prep.py', 'overview-adapter.js', 'overview.template.html', 'fixture.json', 'du_shots.js', 'du_package.py', 'README-p1.md']
for f in SRCF: shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
for f in ('overview-adapter.js', 'fixture.json'): shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, f))
A = D['anchors']; at = lambda k: '%s:%d' % (A[k]['file'].split('/')[-1], A[k]['line']); ref = lambda f: {'path': 'Starship-Interior/artifacts/gameplay-art/ART-UI-15-destination-overview-v1/staging-p0/' + f, 'sha256': sha(os.path.join(P0, f.replace('/', os.sep)))}
jd({'schema': 'ui15-p1-field-mapping/1', 'adapter': 'overview-adapter.js: adaptDestinationOverview({data, snapshot, flight, preview}) -> values; destinationOverviewList(values) -> display list in Slate units, 352 wide',
    'ends': [{'case': 'admitted transfer: snapshot.HasTransit && snapshot.Valid', 'origin': 'G.TransitPresentation().Origin', 'destination': 'G.TransitPresentation().Destination', 'source': [at('transitOrigin'), at('snapshotOriginField')], 'unknownId': 'the origin marker and its legend are hidden; the destination stays'},
             {'case': 'otherwise, Flight.State.Dock is a known place', 'current': 'G.Flight.State.Dock', 'destination': 'G.Flight.Destination', 'source': [at('destinationsOnlyDocked'), at('placeButtons')]},
             {'case': 'neither', 'origin': None, 'destination': 'G.Flight.Destination if it is a known place', 'rule': 'no origin is inferred from an old port or from a name'}],
    'idRule': 'stable place ids only; names come from WFCatalog at drawing time; a localized name is never mapped back to an id', 'notRead': ['Suspended', 'Phase', 'Epoch', 'ElapsedSeconds: pause, load and phase changes keep the ends'],
    'readout': {'input': 'preview.valid, preview.straightMetres', 'installedField': 'WFRoutePreview::Query(...).valid / straightMetres', 'source': [at('straightMetres'), at('distanceFormat')], 'rule': 'shown once, only while docked, only for a finite number >= 0'},
    'routeRows': {'rule': 'UI-14 staging-p2: ports at both ends, known quantum legs between, unknown = the two ports', 'input': 'preview.quantumLegs', 'sample': 'the state "long" feeds a synthetic 4'},
    'staticData': 'positions, bodies, names, types, display groups, projection: unchanged from staging-p0 (asserted equal); see overview.json anchors', 'operation': {'entry': 'the existing port buttons port:<id>; 启航 · C unchanged', 'preview': 'no hit area', 'inTransit': 'no destination list; read-only'},
    'notDrawn': ['route line, orbit, jump point', 'ship position in transit', 'quantum seconds (no value given)', 'body names'], 'sourceStatus': D['sourceStatus'], 'anchors': A}, os.path.join(BLD, 'field-mapping.json'))
jd({'schema': 'ui15-p1-slate-layout/1', 'unit': 'Slate units (SU); one SU is one pixel at 1080p', 'panel': D['panel'], 'panelSource': at('panelWidth'),
    'structure': {'proposal': 'the installed panel is one non-scrolling column; this draft needs: fixed header, SScrollBox content, fixed footer', 'header': ['收起船务 (in flight): height 34, gap 8', 'tabs: 2 rows x 3, height 34, row pitch 38, block 76'],
                  'scrollContent': ['目的地 line: height 38, text 22', 'list header 外缘矿带: height 30, text 18', 'port button: height 36, pitch 40, text 21', 'preview block: see preview', 'gap 12', 'route rows: row 34, padding 14, port text 22, leg text 18'],
                  'footer': 'only when 启航 is offered: gap 10, button height 40, text 21; a 2 SU rule above it while the content scrolls', 'scrollBar': {'x': 'inner right edge + 5', 'width': 4, 'inside': 'the 14 SU right padding, so the content keeps 352', 'thumbMin': 40},
                  'maxPanelHeight': '1080 - 32 - 100 = 948; the scroll view takes what the header and footer leave'},
    'text': {'placeName': 21, 'distance': 21, 'action': 21, 'destinationLine': 22, 'routePort': 22, 'secondary': 18, 'rule': 'never shrunk to fit; 14 px and 12 px at 720p'},
    'preview': {'order': ['legend row 30', 'overview %d x %d' % tuple(D['overview']['size']), 'gap 14 with the two zoom guides', 'local zoom %d x %d (absent for 远望站)' % tuple(D['locals'][0]['size']), 'distance row 30 (docked only)'],
                'marks': {'from': 'filled square 12, teal', 'to': 'outlined diamond 18 across, amber, stroke 2.5', 'other': 'circle r 3.5, outline 1.5', 'bothInOverview': 'diamond 24 across with a square 9 inside'}, 'focusFrame': 'square 30 around the focus mark, 1 SU', 'scaleBar': 'overview: top left; local: bottom left; bar 2 SU, text 18',
                'labels': 'eight to twelve candidate positions around each mark, first clear one; positions are in the adapter output (labelBox)'},
    'measured': CK.get('info', {})}, os.path.join(BLD, 'slate-layout.json'))
# ---- backup: the accepted staging-p0 marks, rewritten as directly drawable Slate elements. No redraw, no new board.
MK = jl(os.path.join(P0, 'marks', 'place-marks.json')); out = {}
for mid, m in MK['marks'].items():
    el = []
    for p in m['prims']:
        if p['t'] == 'rect': el.append({'draw': 'box', 'x': p['x'], 'y': p['y'], 'w': p['w'], 'h': p['h']})
        elif p['t'] == 'poly': el.append({'draw': 'filled polygon', 'points': p['pts']})
        else:
            pts = [[round(p['cx'] + p['r'] * math.cos(2 * math.pi * i / 24), 3), round(p['cy'] + p['r'] * math.sin(2 * math.pi * i / 24), 3)] for i in range(24)]; assert all(abs(math.hypot(x - p['cx'], y - p['cy']) - p['r']) < 1e-3 for x, y in pts)
            el.append({'draw': 'closed polyline', 'thickness': p['sw'], 'points': pts, 'from': 'ring cx %g cy %g r %g' % (p['cx'], p['cy'], p['r'])})
    out[mid] = {'name': m['name'], 'elements': el}
jd({'schema': 'ui15-p1-marks-slate/1', 'note': 'the three accepted place marks of staging-p0, same geometry, written as Slate draw elements; nothing redrawn. Reserve asset: not used in the main picture (MAIN443 receipt).', 'grid': 16, 'scale': 'side / 16, uniform; snap the origin to whole pixels',
    'sizes': {'minimumSU': 18, 'usualSU': 24, 'at720px': {'18': 12, '24': 16}, 'evidence': 'staging-p0 board: silhouettes stay apart at 12 px and 16 px'}, 'tints': MK['tints'], 'tintRule': 'the shape carries the kind of place; a tint alone carries nothing',
    'sources': [ref('marks/place-marks.json'), ref('marks/place-marks.svg'), ref('marks/place-marks-board.png'), ref('marks/place-marks-check.json')], 'marks': out}, os.path.join(BLD, 'marks-slate.json'))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(HERE, 'README-p1.md'), encoding='utf-8').read().replace('\r\n', '\n'))
jd({'package': 'ART-UI-15-destination-overview-v1/staging-p1', 'task': 'MAIN443: E443-01 readable text (21 / 18 SU), E443-02 scrolling content with a fixed main action, origin id binding; backup: Slate elements of the accepted marks', 'contract': D['contract'], 'review': D['review'], 'previous': D['previous'], 'gameplayEnabled': False,
    'entry': 'destination-overview.html', 'adapter': 'overview-adapter.js', 'layouts': {'near at the top': FR[0], 'outer with a six-row chain, scrolled to the end': FR[1], 'transit read-only': FR[2]}, 'frames': {'720': FR, '1080': FR}, 'checks': '%d/%d' % (CK['passed'], CK['total']), 'measured': CK.get('info', {}),
    'notRetested': 'coordinates, projection, straight distances, marks: staging-p0 evidence, asserted equal by du_prep.py', 'newModels': 0, 'newTextures': 0, 'video': False, 'sourceStatus': D['sourceStatus'], 'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in SRCF}, 'attempts': {'used': 1, 'allowed': 2}, 'unrealVerified': False, 'gpuVerified': False, 'installed': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('DU_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
