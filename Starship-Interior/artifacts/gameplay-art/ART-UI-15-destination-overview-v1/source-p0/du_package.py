# ART-UI-15 destination overview staging-p0 (Claude, MAIN442): packaging. Builds <package>.building, writes field-mapping.json, README.md, manifest.json
# and SHA256SUMS.txt, verifies, renames. Refuses to overwrite. Nothing outside the package is written.
# Usage: python du_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil
from PIL import Image
ROOT, W, PKG = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
D = jl(os.path.join(W, 'overview.json')); CK = jl(os.path.join(W, 'overview-check.json')); MK = jl(os.path.join(W, 'marks', 'place-marks-check.json'))
assert os.path.basename(os.path.normpath(PKG)) == 'staging-p0' and os.path.dirname(os.path.normpath(PKG)) == os.path.dirname(HERE) and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
req = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); top = req[req.index('## MAIN'):req.index('## MAIN', req.index('## MAIN') + 1)]; assert 'UI15' in top and 'ART-UI-15-destination-overview-main442.json' in top, 'the top MAIN section changed: read it again\n' + top[:400]
assert sha(os.path.join(LAB, *D['contract']['path'].split('/')[1:])) == D['contract']['sha256'], 'the contract changed: read it again'
assert CK['passed'] == CK['total'] and not CK['errors'] and MK['passed'] == MK['total'] and not MK['errors'] and all(v['same'] for v in D['sourceStatus'].values())
FR = ['k01-near-port-choice.png', 'k02-outer-destination.png', 'k03-transit-read-only.png']
for d in ('frames/720', 'frames/1080', 'marks', 'source'): os.makedirs(os.path.join(BLD, *d.split('/')))
for r, size in ((720, (1280, 720)), (1080, (1920, 1080))):
    assert sorted(os.listdir(os.path.join(W, 'frames', str(r)))) == FR
    for f in FR: p = os.path.join(W, 'frames', str(r), f); assert Image.open(p).size == size; shutil.copyfile(p, os.path.join(BLD, 'frames', str(r), f))
MF = ['place-marks.json', 'place-marks.svg', 'place-marks-board.html', 'place-marks-board.png', 'place-marks-check.json']; assert sorted(os.listdir(os.path.join(W, 'marks'))) == sorted(MF)
for f in MF: shutil.copyfile(os.path.join(W, 'marks', f), os.path.join(BLD, 'marks', f))
for f in ('destination-overview.html', 'destination-overview.svg', 'overview.json', 'overview-check.json'): shutil.copyfile(os.path.join(W, f), os.path.join(BLD, f))
SRCF = ['du_prep.py', 'overview-adapter.js', 'overview.template.html', 'fixture.json', 'du_shots.js', 'du_marks.js', 'du_package.py', 'README-p0.md']
for f in SRCF: shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
for f in ('overview-adapter.js', 'fixture.json'): shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, f))
A = D['anchors']; at = lambda k: '%s:%d' % (A[k]['file'].split('/')[-1], A[k]['line'])
jd({'schema': 'ui15-p0-field-mapping/1', 'adapter': 'overview-adapter.js: adaptDestinationOverview({data, ui, preview}) -> values; destinationOverviewList(values) -> display list in Slate units, 352 wide',
    'inputs': [{'input': 'ui.docked', 'installedField': 'WFUI225::FSnapshot.Docked', 'missing': 'not docked: no current place is claimed'}, {'input': 'ui.dock', 'installedField': 'G.Flight.State.Dock', 'source': at('destinationsOnlyDocked')}, {'input': 'ui.destination', 'installedField': 'G.Flight.Destination', 'source': at('placeButtons')},
               {'input': 'ui.hasTransit', 'installedField': 'WFTransitPresentation::FSnapshot.HasTransit'}, {'input': 'ui.origin', 'installedField': 'the origin id of the running transfer (the UI-14 samples read its name as ui.origin)', 'note': 'an id is needed here; if only the name is available, map it through WFCatalog::Places'},
               {'input': 'preview.valid, preview.straightMetres', 'installedField': 'WFRoutePreview::Query(...).valid / straightMetres', 'source': [at('straightMetres'), at('distanceFormat')], 'rule': 'shown once, only while docked, only for a finite number >= 0'}],
    'staticData': [{'data': 'places[].position', 'from': 'WFStellar::Locations, each expression evaluated as written', 'source': [at(k) for k in ('haven', 'meadow', 'relay', 'agriSurface', 'mineUp', 'mineSurface', 'outerHub', 'beltMine', 'silentRelay')], 'note': 'the route preview measures between Frame.Origin, which is this position (' + at('frameOrigin') + ')'},
                   {'data': 'bodies', 'from': 'WFStellar::Bodies', 'source': [at('bodyAgri'), at('bodyMoon')], 'names': 'none drawn: ' + at('bodyNamesOpen')}, {'data': 'places[].name, type', 'from': 'WFCatalog::Places, IsSurface', 'source': [at('place_haven'), at('surfaceType')]},
                   {'data': 'regions[].header', 'from': 'the installed list header 外缘矿带', 'source': at('outerHeader')}, {'data': 'regions', 'from': D['regionRule'], 'note': 'layout grouping by the author, not an installed concept'}, {'data': 'projection', 'from': D['projection']}],
    'operation': {'entry': 'the existing port buttons port:<id>; travel and stop unchanged', 'preview': 'no hit area', 'inTransit': 'no destination list (' + at('destinationsOnlyDocked') + '); read-only'},
    'notDrawn': ['route line, orbit, jump point: no installed route array to read; only the two ends are marked', 'quantum seconds: no value given in the fixture', 'body names', 'ship position in transit: no installed field was read for it'],
    'panel': D['panel'], 'panelSource': at('panelWidth'), 'layout': {'unit': 'Slate units inside the 352 SU inner width', 'overview': D['overview']['size'], 'local': D['locals'][0]['size'], 'gapBetweenViews': 14, 'legendRow': 26, 'labelText': 15, 'scaleText': 13, 'position': 'below the port buttons, above the route rows and 启航 · C',
               'marks': {'from': 'filled square 10, teal', 'to': 'outlined diamond 16 across, amber, stroke 2.5', 'other': 'circle r 3, outline', 'bothInOverview': 'diamond 22 across with a square 8 inside'}},
    'sourceStatus': D['sourceStatus'], 'anchors': A}, os.path.join(BLD, 'field-mapping.json'))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(HERE, 'README-p0.md'), encoding='utf-8').read().replace('\r\n', '\n'))
jd({'package': 'ART-UI-15-destination-overview-v1/staging-p0', 'task': 'MAIN442 main item: read-only destination spatial preview inside the existing F1 flight page; backup: three place marks', 'contract': D['contract'], 'gameplayEnabled': False, 'entry': 'destination-overview.html', 'adapter': 'overview-adapter.js',
    'states': {'near': 'k01-near-port-choice.png', 'outer': 'k02-outer-destination.png', 'transit': 'k03-transit-read-only.png'}, 'frames': {'720': FR, '1080': FR}, 'checks': {'main': '%d/%d' % (CK['passed'], CK['total']), 'backupMarks': '%d/%d' % (MK['passed'], MK['total'])},
    'coloursFrom': D['coloursFrom'], 'newModels': 0, 'newTextures': 0, 'video': False, 'sourceStatus': D['sourceStatus'], 'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in SRCF}, 'attempts': {'used': 1, 'allowed': 2}, 'unrealVerified': False, 'gpuVerified': False, 'installed': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('DU_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
