# ART-SHIP-C03 candidate-p25-cockpit-lighting (Claude, MAIN523): analysis-only freeze (no image, contract stop rule).
# Usage: python p25_package.py <work> <surfaces json> "<accepted top heading prefix>"
import sys, os, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import w6_freeze as F
W, SURF, ACCEPT = sys.argv[1], sys.argv[2], sys.argv[3]; SHIP = os.path.dirname(HERE); GAME = os.path.abspath(os.path.join(SHIP, '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
TOP = F.guard_top(LAB, (ACCEPT,))
CON = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-cockpit-lighting-main523.json'); CON_SHA = '4abc1f59ea8fabdce1b3db6908ca0b804aa4bc075c0199c644472205d6aee352'; assert sha(CON) == CON_SHA, 'MAIN523 contract changed'
CT = jl(CON); PKG = os.path.join(SHIP, 'candidate-p25-cockpit-lighting')
LL = jl(os.path.join(W, 'lighting-layout.json')); assert LL['positioningImages'] == [] and LL['flags']['recommendedForCapture'] is False and LL['decision']['result'].startswith('STOP')
CK = jl(os.path.join(W, 'layout-checks.json')); assert all(CK['checks'][k]['fixtureTriangleCrossings'] == 0 and max(CK['checks'][k]['seatingGapCm']) <= 1.0 and CK['checks'][k]['coneClearOfMountPlane'] for k in ('cockpit_ambient', 'cockpit_task'))
PM = jl(os.path.join(W, 'pump-work-entry-map.json')); assert all(v.get('matchesContract') in (True, None) for v in PM['sources'].values())
srcs = {'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-SHIP-C03-cockpit-lighting-main523.json', 'sha256': CON_SHA},
        'sources': [{'path': os.path.relpath(s['path'], GAME).replace(os.sep, '/'), 'sha256': sha(s['path']), 'matchesContract': sha(s['path']) == s['sha256']} for s in CT['sources']],
        'evidence': [{'path': os.path.relpath(s['path'], GAME).replace(os.sep, '/'), 'sha256': sha(s['path']), 'matchesContract': sha(s['path']) == s['sha256']} for s in CT['evidence']]}
assert all(s['matchesContract'] for s in srcs['sources'] + srcs['evidence'])
json.dump(srcs, open(os.path.join(W, 'sources.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = {'data/lighting-layout.json': os.path.join(W, 'lighting-layout.json'), 'data/lights.json': os.path.join(W, 'lights.json'), 'data/sources.json': os.path.join(W, 'sources.json'),
         'reports/layout-checks.json': os.path.join(W, 'layout-checks.json'), 'reports/layout-checks-first.json': os.path.join(W, 'layout-checks-first.json'),
         'reports/light-map.json': os.path.join(W, 'light-map.json'), 'reports/light-map-first.json': os.path.join(W, 'light-map-first.json'), 'reports/configs.json': os.path.join(W, 'configs.json'),
         'reports/mounting-surfaces.json': SURF, 'backup/pump-work-entry-map.json': os.path.join(W, 'pump-work-entry-map.json')}
files |= {'source/' + f: os.path.join(HERE, f) for f in ('p25_surfaces.py', 'p25_layout.py', 'p25_configs.py', 'p25_light_map.py', 'p25_analysis.py', 'p25_pump_map.py', 'p25_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'README-p25.md')}
man = {'package': 'ART-SHIP-C03-playable-v1/candidate-p25-cockpit-lighting', 'task': 'MAIN523 cockpit lighting layout (analysis only, contract stop rule) + backup read-only pump work entry map',
       'contract': srcs['contract'], 'dispatch': TOP, 'decision': LL['decision']['result'], 'positioningImages': 0, 'geometricCorrections': 1,
       'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'recommendedForCapture': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-p25.md')); print('P25_PACKAGE_OK', n, 'files SHA256SUMS', s)
