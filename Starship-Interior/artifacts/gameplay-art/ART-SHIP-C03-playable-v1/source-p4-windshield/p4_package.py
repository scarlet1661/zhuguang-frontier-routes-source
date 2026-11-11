# ART-SHIP-C03 windshield aperture candidate-p4-windshield (Claude, MAIN459): packaging. Builds <package>.building, verifies, renames. Refuses to overwrite.
# Usage: python p4_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil
from PIL import Image
ROOT, W, PKG = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
assert os.path.basename(HERE) == 'source-p4-windshield' and os.path.basename(os.path.normpath(PKG)) == 'candidate-p4-windshield' and os.path.dirname(os.path.normpath(PKG)) == SHIP and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
D = jl(os.path.join(W, 'p4.json')); CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-windshield-main459.json'); assert sha(CONP) == D['contract']['sha256'], 'the contract changed: read it again'; CT = jl(CONP)
req = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); top = req[req.index('## MAIN'):req.index('## MAIN', req.index('## MAIN') + 1)]
# top read 2026-11-11 (MAIN459, 隔离事务通过): "MAIN459风挡真实开口 … 见Vessel459/claude-prompt.txt及windshield-main459契约，不重复派工" - scope as contracted.
assert top.startswith('## MAIN459') and 'windshield-main459' in top and 'MAIN459风挡真实开口' in top, 'the top MAIN section changed: read it again\n' + top[:1400]
for k, want in D['previous'].items():
    assert sha(os.path.join(SHIP, k, 'SHA256SUMS.txt')) == want, k
    for l in open(os.path.join(SHIP, k, 'SHA256SUMS.txt'), encoding='utf-8'): h, f = l.rstrip('\n').split('  ', 1); assert sha(os.path.join(SHIP, k, f.replace('/', os.sep))) == h, f
CK = jl(os.path.join(W, 'reports', 'check-p4.json')); GEO = jl(os.path.join(W, 'reports', 'geometry-p4.json')); COV = jl(os.path.join(W, 'reports', 'glass-ray-coverage.json')); ST = jl(os.path.join(W, 'data', 'stair-tread-feasibility.json'))
assert CK['passed'] == CK['total'] == 17 and not CK['errors'] and sorted(GEO['files']) == ['SM_C03_Hull', 'SM_C03_Interior'] and GEO['addedTriangles'] <= CT['addedTriangleLimit']
for f, g in GEO['files'].items(): assert sha(os.path.join(W, 'fbx', f + '.fbx')) == g['sha256'], ('run p4_check.py on this build first', f)
VIEWS = ['pair-1-forward.png', 'pair-2-head-left.png']; assert sorted(os.listdir(os.path.join(W, 'views'))) == VIEWS and len(VIEWS) <= CT['maxCpuImages']
for d in ('fbx', 'blend', 'data', 'reports', 'views', 'source'): os.makedirs(os.path.join(BLD, d))
for f in GEO['files']: shutil.copyfile(os.path.join(W, 'fbx', f + '.fbx'), os.path.join(BLD, 'fbx', f + '.fbx'))
shutil.copyfile(os.path.join(W, 'blend', 'C03_windshield_p4.blend'), os.path.join(BLD, 'blend', 'C03_windshield_p4.blend')); shutil.copyfile(os.path.join(W, 'p4.json'), os.path.join(BLD, 'data', 'p4.json'))
for f in ('aperture.json', 'reuse.json', 'stair-tread-feasibility.json'): shutil.copyfile(os.path.join(W, 'data', f), os.path.join(BLD, 'data', f))
for f in ('glass-ray-coverage.json', 'geometry-p4.json', 'check-p4.json'): shutil.copyfile(os.path.join(W, 'reports', f), os.path.join(BLD, 'reports', f))
for f in VIEWS: assert Image.open(os.path.join(W, 'views', f)).size == (1600, 540); shutil.copyfile(os.path.join(W, 'views', f), os.path.join(BLD, 'views', f))
SRCF = ['p4_layout.py', 'tri_kit.py', 'p4_build.py', 'p4_check.py', 'fbx_raw.py', 'p4_package.py', 'README-p4.md']
for f in SRCF: shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(HERE, 'README-p4.md'), encoding='utf-8').read().replace('\r\n', '\n'))
jd({'package': 'ART-SHIP-C03-playable-v1/candidate-p4-windshield', 'task': 'MAIN459: real windshield aperture in the hull loft and the inner liner behind the existing panes, with reveal walls; backup: boarding stair tread feasibility (numbers only)', 'contract': D['contract'], 'previous': D['previous'], 'frame': D['frame'], 'units': 'centimetres',
    'fbx': GEO['files'], 'replaces': {'SM_C03_Hull': 'candidate-p1-mechanisms/fbx/SM_C03_Hull.fbx', 'SM_C03_Interior': 'candidate-p3-cockpit-r1/fbx/SM_C03_Interior.fbx'}, 'addedTriangles': D['addedTriangles'], 'addedTriangleLimit': 800, 'wholeShipTriangles': GEO['wholeShipTriangles'], 'triangleLimit': 25000, 'newTextures': 0, 'newSlots': 0, 'collisionOutput': False,
    'aperture': {k: v for k, v in D['aperture'].items()}, 'glassRayCoverage': {y: {'raysMeetingGlass': c['raysMeetingGlass'], 'clearBefore': c['before']['clearFractionOfGlassRays'], 'clearAfter': c['after']['clearFractionOfGlassRays'], 'afterBlockedBy': c['after']['blockedBy']} for y, c in COV['perHeadYaw'].items()},
    'backup': {'stairTreadFeasibility': 'data/stair-tread-feasibility.json', 'pitchLine': ST['conclusion']['pitchLine'], 'insideTheOriginalEnvelope': ST['conclusion']['insideTheOriginalEnvelope'], 'meshWork': False, 'collisionChanges': False},
    'checks': '%d/%d' % (CK['passed'], CK['total']), 'notes': CK['notes'], 'views': {'files': ['views/' + v for v in VIEWS], 'kind': 'before | after pairs from the pilot camera, Cycles CPU, every face two-sided; not engine pictures'}, 'reuse': 'data/reuse.json',
    'notChecked': ['native import', 'appearance and shading at the opening edges in Shipping', 'anything between the sampled rays'], 'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in SRCF}, 'attempts': D['attempts'], 'unrealVerified': False, 'gpuVerified': False, 'installed': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s\t%d\n' % (f, os.path.getsize(os.path.join(BLD, f.replace('/', os.sep)))) for f in files))
files = sorted(files + ['FILELIST.txt'])
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('P4_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
