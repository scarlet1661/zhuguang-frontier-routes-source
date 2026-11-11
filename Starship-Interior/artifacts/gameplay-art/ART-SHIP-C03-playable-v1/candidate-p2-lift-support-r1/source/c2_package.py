# ART-SHIP-C03 lift carriage repair candidate-p2-lift-support-r1 (Claude, MAIN456): packaging. Builds <package>.building, verifies, renames. Refuses to overwrite.
# Usage: python c2_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil
from PIL import Image
ROOT, W, PKG = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
assert os.path.basename(HERE) == 'source-p2-lift-support-r1' and os.path.basename(os.path.normpath(PKG)) == 'candidate-p2-lift-support-r1' and os.path.dirname(os.path.normpath(PKG)) == SHIP and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
D = jl(os.path.join(W, 'c2.json')); CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-lift-support-repair-main456.json'); assert sha(CONP) == D['contract']['sha256'], 'the contract changed: read it again'; CT = jl(CONP)
req = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); top = req[req.index('## MAIN'):req.index('## MAIN', req.index('## MAIN') + 1)]
assert top.startswith('## MAIN456') and ('ART-SHIP-C03-lift-support-repair-main456.json' in top or 'Claude继续MAIN455货梯支承，未改派工' in top), 'the top MAIN section changed: read it again\n' + top[:1200]
for k, want in D['previous'].items():
    assert sha(os.path.join(SHIP, k, 'SHA256SUMS.txt')) == want, k
    for l in open(os.path.join(SHIP, k, 'SHA256SUMS.txt'), encoding='utf-8'): h, f = l.rstrip('\n').split('  ', 1); assert sha(os.path.join(SHIP, k, f.replace('/', os.sep))) == h, f
CK = jl(os.path.join(W, 'reports', 'check-p2r1.json')); GEO = jl(os.path.join(W, 'reports', 'geometry-p2r1.json')); RC = jl(os.path.join(W, 'data', 'robot-contact-sites.json')); assert CK['passed'] == CK['total'] == 21 and not CK['errors'] and list(GEO['files']) == ['SM_C03_CargoLift_Carriage'] and GEO['files']['SM_C03_CargoLift_Carriage']['triangles'] <= CT['budget']['trianglesMax']
assert sha(os.path.join(W, 'fbx', 'SM_C03_CargoLift_Carriage.fbx')) == GEO['files']['SM_C03_CargoLift_Carriage']['sha256'], 'run c2_check.py on this build first'
VIEWS = ['section-1-across-folded.png', 'section-2-along-notches-and-open.png']; assert sorted(os.listdir(os.path.join(W, 'views'))) == VIEWS and len(VIEWS) <= CT['budget']['imagesMax']
for d in ('fbx', 'blend', 'data', 'reports', 'views', 'source'): os.makedirs(os.path.join(BLD, d))
shutil.copyfile(os.path.join(W, 'fbx', 'SM_C03_CargoLift_Carriage.fbx'), os.path.join(BLD, 'fbx', 'SM_C03_CargoLift_Carriage.fbx')); shutil.copyfile(os.path.join(W, 'blend', 'C03_lift_carriage_p2r1.blend'), os.path.join(BLD, 'blend', 'C03_lift_carriage_p2r1.blend'))
shutil.copyfile(os.path.join(W, 'c2.json'), os.path.join(BLD, 'data', 'c2.json')); shutil.copyfile(os.path.join(W, 'robot-sweep.json'), os.path.join(BLD, 'data', 'robot-sweep.json'))
for f in ('carriage-p2r1.json', 'reuse.json', 'robot-contact-sites.json'): shutil.copyfile(os.path.join(W, 'data', f), os.path.join(BLD, 'data', f))
for f in ('sweep-p2r1.json', 'geometry-p2r1.json', 'check-p2r1.json'): shutil.copyfile(os.path.join(W, 'reports', f), os.path.join(BLD, 'reports', f))
for f in VIEWS: assert Image.open(os.path.join(W, 'views', f)).size == (1600, 900); shutil.copyfile(os.path.join(W, 'views', f), os.path.join(BLD, 'views', f))
SRCF = ['c2_layout.py', 'tri_kit.py', 'c2_build.py', 'c2_check.py', 'r2_sweep.py', 'fbx_raw.py', 'c2_package.py', 'README-r1.md']
for f in SRCF: shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(HERE, 'README-r1.md'), encoding='utf-8').read().replace('\r\n', '\n'))
S = D['sweep']
jd({'package': 'ART-SHIP-C03-playable-v1/candidate-p2-lift-support-r1', 'task': 'MAIN456 repairs E456-01 (real channel beams around the support sweep) and E456-02 (beam underside trimmed to Z -28.5); backup: robot contact placements at the two cooling cabinets for the existing work action', 'contract': D['contract'], 'previous': D['previous'], 'frame': D['frame'], 'units': 'centimetres',
    'fbx': GEO['files'], 'replaces': {'SM_C03_CargoLift_Carriage': 'staging-p0/fbx/SM_C03_CargoLift_Carriage.fbx'}, 'wholeShipTriangles': GEO['wholeShipTriangles'], 'triangleLimit': 25000, 'newTextures': 0, 'newSlots': 0, 'beam': D['beam'], 'allowedIntersections': D['allowedIntersections'],
    'sweep': {'positions': S['positions'], 'newBeams': S['newBeams'], 'jointMaxMismatchCm': S['jointMaxMismatchCm']}, 'checks': '%d/%d' % (CK['passed'], CK['total']), 'notes': CK['notes'],
    'backup': {'robotContactSites': 'data/robot-contact-sites.json', 'verdict': RC['verdict'], 'stands': {k: v['stand']['positionUECm'] for k, v in RC['sites'].items()}, 'contacts': {k: v['contact']['pointUECm'] for k, v in RC['sites'].items()}, 'newAnimation': False},
    'views': {'files': ['views/' + v for v in VIEWS], 'kind': 'CPU section drawings cut from the real triangles (PIL); not engine pictures, no render'}, 'reuse': 'data/reuse.json', 'collisionProposalReissued': False,
    'notChecked': ['native import, binding and overlap', 'real load (not verified, not claimed)', 'appearance in Shipping', 'anything between the sampled positions'], 'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in SRCF}, 'attempts': {'carriage': {'used': 1, 'allowed': 2}, 'robotSites': {'used': 1, 'allowed': 2}}, 'unrealVerified': False, 'gpuVerified': False, 'installed': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s\t%d\n' % (f, os.path.getsize(os.path.join(BLD, f.replace('/', os.sep)))) for f in files))
files = sorted(files + ['FILELIST.txt'])
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('C2_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
