# ART-SHIP-C03 cargo lift support candidate-p2 (Claude, MAIN455): packaging. Builds <package>.building, verifies, renames. Refuses to overwrite.
# Usage: python s2_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil
from PIL import Image
ROOT, W, PKG = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
assert os.path.basename(HERE) == 'source-p2-lift-support' and os.path.basename(os.path.normpath(PKG)) == 'candidate-p2-lift-support' and os.path.dirname(os.path.normpath(PKG)) == SHIP and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
D = jl(os.path.join(W, 's2.json')); CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-lift-support-main455.json'); assert sha(CONP) == D['contract']['sha256'], 'the contract changed: read it again'; CT = jl(CONP)
req = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); top = req[req.index('## MAIN'):req.index('## MAIN', req.index('## MAIN') + 1)]
# top read 2026-11-11: MAIN456 (Codex's robot parking and paths) says "Claude继续MAIN455货梯支承，未改派工": this delivery stays as contracted.
assert top.startswith('## MAIN455') or (top.startswith('## MAIN456') and 'Claude继续MAIN455货梯支承，未改派工' in top), 'the top MAIN section changed: read it again\n' + top[:900]
for k, want in D['previous'].items():
    assert sha(os.path.join(SHIP, k, 'SHA256SUMS.txt')) == want, k
    for l in open(os.path.join(SHIP, k, 'SHA256SUMS.txt'), encoding='utf-8'): h, f = l.rstrip('\n').split('  ', 1); assert sha(os.path.join(SHIP, k, f.replace('/', os.sep))) == h, f
CK = jl(os.path.join(W, 'reports', 'check-p2.json')); GEO = jl(os.path.join(W, 'reports', 'geometry-p2.json')); assert CK['passed'] == CK['total'] == 26 and not CK['errors'] and len(GEO['files']) == 8 <= CT['budget']['newPartsMax'] and GEO['newTriangles'] <= CT['budget']['trianglesTotalMax']
for f, g in GEO['files'].items(): assert sha(os.path.join(W, 'fbx', f + '.fbx')) == g['sha256'], ('run s2_check.py on this build first', f)
VIEWS = ['view-1-support-open-t1.png', 'view-2-support-half-t075.png']; assert sorted(os.listdir(os.path.join(W, 'views'))) == VIEWS and len(VIEWS) <= CT['budget']['cpuDiagnosticImagesMax']
for d in ('fbx', 'blend', 'data', 'reports', 'views', 'source'): os.makedirs(os.path.join(BLD, d))
for f in GEO['files']: shutil.copyfile(os.path.join(W, 'fbx', f + '.fbx'), os.path.join(BLD, 'fbx', f + '.fbx'))
shutil.copyfile(os.path.join(W, 'blend', 'C03_lift_support_p2.blend'), os.path.join(BLD, 'blend', 'C03_lift_support_p2.blend')); shutil.copyfile(os.path.join(W, 's2.json'), os.path.join(BLD, 'data', 's2.json'))
for f in ('lift-support.json', 'binding-and-states.json', 'reuse.json'): shutil.copyfile(os.path.join(W, 'data', f), os.path.join(BLD, 'data', f))
for f in ('sweep-p2.json', 'geometry-p2.json', 'check-p2.json'): shutil.copyfile(os.path.join(W, 'reports', f), os.path.join(BLD, 'reports', f))
for f in VIEWS: assert Image.open(os.path.join(W, 'views', f)).size == (1600, 900); shutil.copyfile(os.path.join(W, 'views', f), os.path.join(BLD, 'views', f))
SRCF = ['s2_layout.py', 'tri_kit.py', 's2_build.py', 's2_check.py', 'fbx_raw.py', 's2_package.py', 'README-p2.md']
for f in SRCF: shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(HERE, 'README-p2.md'), encoding='utf-8').read().replace('\r\n', '\n'))
S = D['sweep']
jd({'package': 'ART-SHIP-C03-playable-v1/candidate-p2-lift-support', 'task': 'MAIN455: visible two-stage scissor support of the existing cargo lift, driven by cargo_lift t only; backup: material bindings and pose visibility', 'contract': D['contract'], 'previous': D['previous'], 'frame': D['frame'], 'units': 'centimetres',
    'fbx': GEO['files'], 'newParts': len(GEO['files']), 'newTriangles': GEO['newTriangles'], 'wholeShipTriangles': GEO['wholeShipTriangles'], 'lod': 'LOD0 only', 'slots': sorted(set(D['slots'].values())), 'newTextures': 0, 'replacesNoFile': True, 'design': D['design'], 'drive': D['evaluate'],
    'sweep': {'positions': S['positions'], 'results': S['results'], 'jointMaxMismatchCm': S['jointMaxMismatchCm'], 'foldedBoundsLeftUECm': S['foldedBoundsLeftUECm'], 'allTimes': S['allTimes']}, 'observationOutsideThisPackage': S['observationFrozenCarriageBeams'], 'insideCarriageBeamsByDesign': S['insideCarriageBeamsByDesign'],
    'checks': '%d/%d' % (CK['passed'], CK['total']), 'notes': CK['notes'], 'backup': {'bindingAndStates': 'data/binding-and-states.json', 'newOperations': 0}, 'views': {'files': ['views/' + v for v in VIEWS], 'renderer': 'Cycles, CPU device, 40 samples; design views, not engine pictures'}, 'reuse': 'data/reuse.json', 'collisionProposal': None,
    'notChecked': ['native import and overlap', 'load or structure (game mechanism presentation only)', 'anything between the sampled positions'], 'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in SRCF}, 'attempts': {'used': 1, 'allowed': 2}, 'unrealVerified': False, 'gpuVerified': False, 'installed': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s\t%d\n' % (f, os.path.getsize(os.path.join(BLD, f.replace('/', os.sep)))) for f in files))
files = sorted(files + ['FILELIST.txt'])
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('S2_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
