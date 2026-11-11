# ART-SHIP-C03 window liner candidate-p5-window-liner (Claude, MAIN460): packaging. Builds <package>.building, verifies, renames. Refuses to overwrite.
# Usage: python p5_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil
from PIL import Image
ROOT, W, PKG = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
assert os.path.basename(HERE) == 'source-p5-window-liner' and os.path.basename(os.path.normpath(PKG)) == 'candidate-p5-window-liner' and os.path.dirname(os.path.normpath(PKG)) == SHIP and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
D = jl(os.path.join(W, 'p5.json')); CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-window-liner-main460.json'); assert sha(CONP) == D['contract']['sha256'], 'the contract changed: read it again'; CT = jl(CONP)
req = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); top = req[req.index('## MAIN'):req.index('## MAIN', req.index('## MAIN') + 1)]
assert top.startswith('## MAIN460') and 'window-liner-main460' in top, 'the top MAIN section changed: read it again\n' + top[:1400]
for k, want in D['previous'].items():
    assert sha(os.path.join(SHIP, k, 'SHA256SUMS.txt')) == want, k
    for l in open(os.path.join(SHIP, k, 'SHA256SUMS.txt'), encoding='utf-8'): h, f = l.rstrip('\n').split('  ', 1); assert sha(os.path.join(SHIP, k, f.replace('/', os.sep))) == h, f
CK = jl(os.path.join(W, 'reports', 'check-p5.json')); GEO = jl(os.path.join(W, 'reports', 'geometry-p5.json')); VIS = jl(os.path.join(W, 'reports', 'visibility.json')); ST = jl(os.path.join(W, 'data', 'stair-folding-treads.json'))
assert CK['passed'] == CK['total'] == 13 and not CK['errors'] and list(GEO['files']) == ['SM_C03_Interior'] and GEO['addedTriangles'] <= CT['maxAddedTriangles'] and sha(os.path.join(W, 'fbx', 'SM_C03_Interior.fbx')) == GEO['files']['SM_C03_Interior']['sha256']
VIEWS = ['pair-1-forward.png', 'pair-2-head-left.png']; assert sorted(os.listdir(os.path.join(W, 'views'))) == VIEWS and len(VIEWS) <= CT['maxImages']
for d in ('fbx', 'blend', 'data', 'reports', 'views', 'source'): os.makedirs(os.path.join(BLD, d))
shutil.copyfile(os.path.join(W, 'fbx', 'SM_C03_Interior.fbx'), os.path.join(BLD, 'fbx', 'SM_C03_Interior.fbx')); shutil.copyfile(os.path.join(W, 'blend', 'C03_window_liner_p5.blend'), os.path.join(BLD, 'blend', 'C03_window_liner_p5.blend')); shutil.copyfile(os.path.join(W, 'p5.json'), os.path.join(BLD, 'data', 'p5.json'))
for f in ('window-liner.json', 'reuse.json', 'stair-folding-treads.json'): shutil.copyfile(os.path.join(W, 'data', f), os.path.join(BLD, 'data', f))
for f in ('visibility.json', 'geometry-p5.json', 'check-p5.json'): shutil.copyfile(os.path.join(W, 'reports', f), os.path.join(BLD, 'reports', f))
for f in VIEWS: assert Image.open(os.path.join(W, 'views', f)).size == (1600, 540); shutil.copyfile(os.path.join(W, 'views', f), os.path.join(BLD, 'views', f))
SRCF = ['p5_layout.py', 'tri_kit.py', 'p5_build.py', 'p5_check.py', 'fbx_raw.py', 'p5_package.py', 'README-p5.md']
for f in SRCF: shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(HERE, 'README-p5.md'), encoding='utf-8').read().replace('\r\n', '\n'))
jd({'package': 'ART-SHIP-C03-playable-v1/candidate-p5-window-liner', 'task': 'MAIN460: inner surround of the windshield openings between X 925 and 984 (liner border strips and reveal walls continued); backup: folding stair tread mechanism feasibility (numbers only)', 'contract': D['contract'], 'previous': D['previous'], 'frame': D['frame'], 'units': 'centimetres',
    'fbx': GEO['files'], 'replaces': {'SM_C03_Interior': 'candidate-p4-windshield/fbx/SM_C03_Interior.fbx'}, 'addedTriangles': GEO['addedTriangles'], 'addedTriangleLimit': 400, 'wholeShipTriangles': GEO['wholeShipTriangles'], 'triangleLimit': 25000, 'newTextures': 0, 'newSlots': 0, 'collisionOutput': False, 'windowLiner': D['windowLiner'],
    'visibleBenefit': {y: {'bareHullAroundOpeningsRaysBefore': v['before']['bareHullAroundOpeningsRays'], 'shareOfViewBefore': v['before']['bareHullAroundOpeningsShareOfView'], 'after': v['after']['bareHullAroundOpeningsRays'], 'glassClearBefore': v['before']['glassClearFraction'], 'glassClearAfter': v['after']['glassClearFraction']} for y, v in VIS['perHeadYaw'].items()},
    'backup': {'stairFoldingTreads': 'data/stair-folding-treads.json', 'feasible': ST['feasible'], 'cannotBeMet': ST['cannotBeMet'], 'needsADecision': ST['needsADecision'], 'meshWork': False, 'collisionChanges': False},
    'checks': '%d/%d' % (CK['passed'], CK['total']), 'notes': CK['notes'], 'views': {'files': ['views/' + v for v in VIEWS], 'kind': 'before | after pairs from the pilot camera, Cycles CPU, every face two-sided; not engine pictures'}, 'reuse': 'data/reuse.json',
    'notChecked': ['native import', 'shading at the seams in Shipping', 'anything between the sampled rays'], 'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in SRCF}, 'attempts': D['attempts'], 'unrealVerified': False, 'gpuVerified': False, 'installed': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s\t%d\n' % (f, os.path.getsize(os.path.join(BLD, f.replace('/', os.sep)))) for f in files))
files = sorted(files + ['FILELIST.txt'])
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('P5_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
