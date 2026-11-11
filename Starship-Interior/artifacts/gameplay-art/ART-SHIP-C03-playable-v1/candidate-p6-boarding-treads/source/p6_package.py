# ART-SHIP-C03 boarding treads candidate-p6-boarding-treads (Claude, MAIN461): packaging of the stop report (no mesh). Builds <package>.building, verifies, renames.
# Usage: python p6_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil
from PIL import Image
ROOT, W, PKG = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
assert os.path.basename(HERE) == 'source-p6-boarding-treads' and os.path.basename(os.path.normpath(PKG)) == 'candidate-p6-boarding-treads' and os.path.dirname(os.path.normpath(PKG)) == SHIP and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
D = jl(os.path.join(W, 'data', 'boarding-treads-findings.json')); CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-boarding-treads-main461.json'); assert sha(CONP) == D['contract']['sha256'], 'the contract changed: read it again'; CT = jl(CONP)
req = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); top = req[req.index('## MAIN'):req.index('## MAIN', req.index('## MAIN') + 1)]
assert top.startswith('## MAIN461') and 'boarding-treads-main461' in top, 'the top MAIN section changed: read it again\n' + top[:1400]
for k, want in D['previous'].items():
    assert sha(os.path.join(SHIP, k, 'SHA256SUMS.txt')) == want, k
    for l in open(os.path.join(SHIP, k, 'SHA256SUMS.txt'), encoding='utf-8'): h, f = l.rstrip('\n').split('  ', 1); assert sha(os.path.join(SHIP, k, f.replace('/', os.sep))) == h, f
CK = jl(os.path.join(W, 'reports', 'check-p6.json')); assert CK['passed'] == CK['total'] == 7 and not CK['errors'] and len(CK['unmet']) == 2 and D['built']['treadMeshes'] == 0 and D['attempts'] == {'used': 2, 'allowed': 2}
VIEWS = ['section-1-across-the-flights.png', 'section-2-side-elevation.png']; assert sorted(os.listdir(os.path.join(W, 'views'))) == VIEWS and len(VIEWS) <= CT['maxImages'] and not os.path.exists(os.path.join(W, 'fbx'))
for d in ('data', 'reports', 'views', 'source'): os.makedirs(os.path.join(BLD, d))
for f in ('boarding-treads-findings.json', 'reuse.json'): shutil.copyfile(os.path.join(W, 'data', f), os.path.join(BLD, 'data', f))
shutil.copyfile(os.path.join(W, 'reports', 'check-p6.json'), os.path.join(BLD, 'reports', 'check-p6.json'))
for f in VIEWS: assert Image.open(os.path.join(W, 'views', f)).size == (1600, 900); shutil.copyfile(os.path.join(W, 'views', f), os.path.join(BLD, 'views', f))
SRCF = ['p6_measure.py', 'p6_package.py', 'README-p6.md']
for f in SRCF: shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(HERE, 'README-p6.md'), encoding='utf-8').read().replace('\r\n', '\n'))
jd({'package': 'ART-SHIP-C03-playable-v1/candidate-p6-boarding-treads', 'kind': 'STOP REPORT - no mesh, no changed file', 'task': 'MAIN461: 11 articulated boarding treads were NOT built; two worked arrangements both conflict with the frozen stair. Corrects the stair figures of candidate-p4 and candidate-p5',
    'contract': D['contract'], 'previous': D['previous'], 'built': D['built'], 'correction': D['correction'], 'realSection': D['realSection'], 'stair': D['stair'], 'attempt1': {k: D['attempt1'][k] for k in ('what', 'firstRiserFromTheSillCm', 'lastRiserToTheGroundCm', 'result')},
    'attempt2': {k: D['attempt2'][k] for k in ('what', 'split', 'treadAtTheJoint', 'topOfTheStair', 'otherConflicts', 'result')}, 'options': D['options'], 'backup': D['backup'], 'checks': '%d/%d on the measurement itself' % (CK['passed'], CK['total']), 'unmet': CK['unmet'],
    'views': {'files': ['views/' + v for v in VIEWS], 'kind': 'CPU drawings from the measured numbers (PIL); not engine pictures, no render'}, 'reuse': 'data/reuse.json', 'addedTriangles': 0, 'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in SRCF}, 'attempts': D['attempts'], 'unrealVerified': False, 'gpuVerified': False, 'installed': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s\t%d\n' % (f, os.path.getsize(os.path.join(BLD, f.replace('/', os.sep)))) for f in files))
files = sorted(files + ['FILELIST.txt'])
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('P6_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
