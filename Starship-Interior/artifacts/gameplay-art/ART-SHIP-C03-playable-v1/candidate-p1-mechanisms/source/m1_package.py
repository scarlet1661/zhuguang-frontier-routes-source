# ART-SHIP-C03 mechanisms increment candidate-p1 (Claude, MAIN452): packaging. Builds <package>.building, verifies, renames. Refuses to overwrite.
# Usage: python m1_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil
from PIL import Image
ROOT, W, PKG = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
assert os.path.basename(os.path.normpath(PKG)) == 'candidate-p1-mechanisms' and os.path.dirname(os.path.normpath(PKG)) == SHIP and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
D = jl(os.path.join(W, 'm1.json')); CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-mechanisms-main452.json'); assert sha(CONP) == D['contract']['sha256'], 'the contract changed: read it again'
req = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); top = req[req.index('## MAIN'):req.index('## MAIN', req.index('## MAIN') + 1)]
# MAIN453 (Codex's own walk test) appeared above MAIN452 during packaging; read 2026-11-11: "作者机构修正仍按MAIN452，范围未变，不重复派工", so this delivery is unchanged.
m452 = req[req.index('## MAIN452'):req.index('## MAIN', req.index('## MAIN452') + 5)]; assert 'ART-SHIP-C03-mechanisms-main452.json' in m452
assert top.startswith('## MAIN452') or (top.startswith('## MAIN453') and '作者机构修正仍按MAIN452，范围未变' in top), 'the top MAIN section changed: read it again\n' + top[:500]
P0 = os.path.join(SHIP, 'staging-p0'); assert sha(os.path.join(P0, 'SHA256SUMS.txt')) == D['previous']['sha256']
for l in open(os.path.join(P0, 'SHA256SUMS.txt'), encoding='utf-8'): h, f = l.rstrip('\n').split('  ', 1); assert sha(os.path.join(P0, f.replace('/', os.sep))) == h, f
CK = jl(os.path.join(W, 'reports', 'check-p1.json')); GEO = jl(os.path.join(W, 'reports', 'geometry-p1.json')); assert CK['passed'] == CK['total'] == 48 and not CK['errors'] and len(GEO['files']) == 19
for f, g in GEO['files'].items(): assert sha(os.path.join(W, 'fbx', f + '.fbx')) == g['sha256'], ('run m1_check.py on this build first', f)
VIEWS = ['view-1-cutaway-interior.png', 'view-2-gear-stowed-doors-open.png', 'view-3-lift-ground-ramp.png']; assert sorted(os.listdir(os.path.join(W, 'views'))) == VIEWS
for d in ('fbx', 'blend', 'data', 'reports', 'views', 'source'): os.makedirs(os.path.join(BLD, d))
for f in GEO['files']: shutil.copyfile(os.path.join(W, 'fbx', f + '.fbx'), os.path.join(BLD, 'fbx', f + '.fbx'))
shutil.copyfile(os.path.join(W, 'blend', 'C03_mechanisms_p1.blend'), os.path.join(BLD, 'blend', 'C03_mechanisms_p1.blend')); shutil.copyfile(os.path.join(W, 'm1.json'), os.path.join(BLD, 'data', 'm1.json'))
for f in ('mechanisms-p1.json', 'collision-proposal-p1.json', 'seat-and-headroom.json', 'reuse.json'): shutil.copyfile(os.path.join(W, 'data', f), os.path.join(BLD, 'data', f))
for f in ('gear-sweep.json', 'geometry-p1.json', 'check-p1.json'): shutil.copyfile(os.path.join(W, 'reports', f), os.path.join(BLD, 'reports', f))
for f in VIEWS: assert Image.open(os.path.join(W, 'views', f)).size == (1600, 900); shutil.copyfile(os.path.join(W, 'views', f), os.path.join(BLD, 'views', f))
SRCF = ['m1_layout.py', 'm1_build.py', 'm1_check.py', 'fbx_raw.py', 'm1_package.py', 'README-p1.md']
for f in SRCF: shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(HERE, 'README-p1.md'), encoding='utf-8').read().replace('\r\n', '\n'))
G = D['gear']
jd({'package': 'ART-SHIP-C03-playable-v1/candidate-p1-mechanisms', 'task': 'MAIN452: landing gear stowage (level pad + telescoping strut) and cargo lift ramp flaps as one mechanism increment; backup: a real cutaway and the seat ingress / headroom note', 'contract': D['contract'], 'previous': D['previous'], 'supersedesNoFiles': True,
    'frame': D['frame'], 'units': 'centimetres', 'fbx': {f: g for f, g in GEO['files'].items()}, 'newOrChangedTriangles': GEO['newOrChangedTriangles'], 'wholeShipTriangles': GEO['wholeShipTriangles'], 'triangleLimit': 25000, 'slots': GEO['slots'], 'slotLimit': 6, 'newTextures': 0,
    'gear': {k: {'legLengthCm': g['legLengthCm'], 'rakeFromVerticalDeg': g['rakeFromVerticalDeg'], 'openingUECm': g['openingUECm'], 'stowedMarginsCm': g['sweep']['stowedMarginsCm'], 'sweepViolations': g['sweep']['violationCount'], 'deployedContact': g['deployedContact']} for k, g in G.items()},
    'liftRamps': {k: D['liftRamps'][k] for k in ('runCm', 'riseCm', 'tipCm', 'slopeDeg', 'jointStepCm', 'roverWheelRadiusCm', 'platformClearCm')}, 'assumptions': D['assumptions'], 'checks': '%d/%d' % (CK['passed'], CK['total']), 'notes': CK['notes'],
    'backup': {'cutaway': 'views/view-1-cutaway-interior.png', 'replacesAsEvidence': 'staging-p0/views/view-2-cutaway-access.png (hull was occluding)', 'seatAndHeadroom': 'data/seat-and-headroom.json', 'geometryChanged': False},
    'views': {'files': ['views/' + v for v in VIEWS], 'renderer': 'Cycles, CPU device, 40 samples; design views, not engine pictures'}, 'reuse': 'data/reuse.json', 'notChecked': ['real rover on the ramps', 'gear loads, stability with raked legs', 'structure thickness of door and deck', 'port and berth clearance'],
    'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in SRCF}, 'attempts': {'used': 1, 'allowed': 2}, 'unrealVerified': False, 'gpuVerified': False, 'installed': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s\t%d\n' % (f, os.path.getsize(os.path.join(BLD, f.replace('/', os.sep)))) for f in files))
files = sorted(files + ['FILELIST.txt'])
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('M1_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
