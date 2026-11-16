# ART-UI-19 navigation map staging-p0 (Claude, MAIN573): freeze once - navigation-map.html (single clickable file), the pure nm_adapter.js, nav.json,
# fixture.resolved.json, field-mapping.json, the 6 CPU design PNGs, checks.json, the backup marker-state.json + marks/state-marks.svg, and the editable source.
# Refuses unless every self-check passed and the contract / ArtRequests top are the ones read. Usage: python nm_package.py <work dir>
import sys, os, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as WF
WORK = sys.argv[1]; GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-UI-19-navigation-map-main573.json'); CT = jl(CONP)
ROOT = os.path.join(GAME, *CT['outputRoot'].split('/')); PKG = os.path.join(ROOT, CT['candidateDirectory']); assert os.path.normcase(os.path.join(ROOT, CT['sourceDirectory'])) == os.path.normcase(HERE)
TOP = WF.guard_top(LAB, ['## MAIN576', '## MAIN575', '## MAIN574', '## MAIN573'])
NAV = jl(os.path.join(WORK, 'nav.json')); CHK = jl(os.path.join(WORK, 'checks.json')); MS = jl(os.path.join(WORK, 'marker-state.json'))
assert NAV['contract']['sha256'] == sha(CONP) and CHK['pass'] and all(c['pass'] for c in CHK['checks']) and len(CHK.get('nativeFrames', {}).get('frames', [])) == 8
SHOTS = sorted(f for f in os.listdir(os.path.join(WORK, 'shots')) if f.endswith('.png')); assert len(SHOTS) == 6, SHOTS
files = {f: os.path.join(WORK, f) for f in ('navigation-map.html', 'nav.json', 'fixture.resolved.json', 'field-mapping.json', 'checks.json', 'marker-state.json')}
files['nm_adapter.js'] = os.path.join(HERE, 'nm_adapter.js'); files['marks/state-marks.svg'] = os.path.join(WORK, 'marks', 'state-marks.svg')
for f in SHOTS: files['shots/' + f] = os.path.join(WORK, 'shots', f)
SRC = ['nm_prep.py', 'nm_adapter.js', 'nm.template.html', 'fixture.json', 'nm_build.py', 'nm_shots.js', 'nm_package.py', 'w6_freeze.py', 'nm_README.md']
for f in SRC: files['source/' + f] = os.path.join(HERE, f)
man = {'package': 'ART-UI-19-navigation-map-v1/staging-p0', 'task': 'MAIN573 ART-UI-19 navigation map (Claude); resumed after MAIN574 as MAIN575 / MAIN576 directed', 'attempt': '1 of 2',
       'artRequestsTop': TOP, 'artRequestsSha256': sha(os.path.join(LAB, 'Docs', 'ArtRequests.md')), 'contract': {'path': rel(CONP), 'sha256': sha(CONP)},
       'sourceDirectory': 'ART-UI-19-navigation-map-v1/source-p0', 'sourceSha256': {f: sha(os.path.join(HERE, f)) for f in SRC},
       'checks': '%d / %d passed (layout x 9 presets, interaction, vocabulary, 8 MAIN575 native frames, backup marker shapes)' % (sum(c['pass'] for c in CHK['checks']), len(CHK['checks'])),
       'markerState': {'maxIou': MS['maxIou'], 'minContrast': MS['minContrast']}, 'shots': SHOTS, 'cpuDesignOnly': True,
       'gameplayEnabled': False, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
h, n = WF.freeze(PKG, files, man, os.path.join(HERE, 'nm_README.md'))
print('FROZEN', PKG, 'SHA256SUMS', h, 'files', n)
