# ART-SHIP-C03 cockpit instrument surfaces candidate-p3-cockpit-r1 (Claude, MAIN457 follow-up): packaging. Builds <package>.building, verifies, renames. Refuses to overwrite.
# Usage: python p3_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil
from PIL import Image
ROOT, W, PKG = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
assert os.path.basename(HERE) == 'source-p3-cockpit-r1' and os.path.basename(os.path.normpath(PKG)) == 'candidate-p3-cockpit-r1' and os.path.dirname(os.path.normpath(PKG)) == SHIP and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
D = jl(os.path.join(W, 'p3.json')); CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-cockpit-surfaces-main457.json'); assert sha(CONP) == D['contract']['sha256'], 'the contract changed: read it again'; CT = jl(CONP)
req = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); top = req[req.index('## MAIN'):req.index('## MAIN', req.index('## MAIN') + 1)]
# top read 2026-11-11: MAIN458 (Codex's robot contact adaptation) says "MAIN457驾驶仪表作者任务不变，无需重发提示词": this delivery stays as contracted.
# top read again 2026-11-11: MAIN459 (Codex's ship switching) says "Claude保持MAIN457三驾驶屏安装面及检修屏挂点备用，不重复派工；无新作者制作要求". The X 928 move is the user's decision in chat, recorded in p3.json.
assert top.startswith('## MAIN457') or (top.startswith('## MAIN458') and 'MAIN457驾驶仪表作者任务不变' in top) or (top.startswith('## MAIN459') and 'Claude保持MAIN457三驾驶屏安装面及检修屏挂点备用' in top), 'the top MAIN section changed: read it again\n' + top[:1200]
for k, want in D['previous'].items():
    assert sha(os.path.join(SHIP, k, 'SHA256SUMS.txt')) == want, k
    for l in open(os.path.join(SHIP, k, 'SHA256SUMS.txt'), encoding='utf-8'): h, f = l.rstrip('\n').split('  ', 1); assert sha(os.path.join(SHIP, k, f.replace('/', os.sep))) == h, f
CK = jl(os.path.join(W, 'reports', 'check-p3.json')); GEO = jl(os.path.join(W, 'reports', 'geometry-p3.json')); SB = jl(os.path.join(W, 'data', 'surface-bindings.json')); assert CK['passed'] == CK['total'] == 16 and not CK['errors'] and len(CK['unmet']) == 0 and D['userDecision']['words'] == '屏面前移到 X 928' and GEO['addedTriangles'] <= CT['geometry']['addedTrianglesMax']
assert sha(os.path.join(W, 'fbx', 'SM_C03_Interior.fbx')) == GEO['files']['SM_C03_Interior']['sha256'], 'run p3_check.py on this build first'
VIEWS = ['view-1-pilot-forward.png', 'view-2-pilot-turned-to-instrument1.png']; assert sorted(os.listdir(os.path.join(W, 'views'))) == VIEWS and len(VIEWS) <= CT['delivery']['imagesMax']
for d in ('fbx', 'blend', 'data', 'reports', 'views', 'source'): os.makedirs(os.path.join(BLD, d))
shutil.copyfile(os.path.join(W, 'fbx', 'SM_C03_Interior.fbx'), os.path.join(BLD, 'fbx', 'SM_C03_Interior.fbx')); shutil.copyfile(os.path.join(W, 'blend', 'C03_cockpit_p3r1.blend'), os.path.join(BLD, 'blend', 'C03_cockpit_p3r1.blend')); shutil.copyfile(os.path.join(W, 'p3.json'), os.path.join(BLD, 'data', 'p3.json'))
for f in ('surface-bindings.json', 'reuse.json'): shutil.copyfile(os.path.join(W, 'data', f), os.path.join(BLD, 'data', f))
for f in ('projection-occlusion.json', 'geometry-p3.json', 'check-p3.json'): shutil.copyfile(os.path.join(W, 'reports', f), os.path.join(BLD, 'reports', f))
for f in VIEWS: assert Image.open(os.path.join(W, 'views', f)).size == (1600, 900); shutil.copyfile(os.path.join(W, 'views', f), os.path.join(BLD, 'views', f))
SRCF = ['p3_layout.py', 'tri_kit.py', 'p3_build.py', 'p3_check.py', 'fbx_raw.py', 'p3_package.py', 'README-p3r1.md']
for f in SRCF: shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(HERE, 'README-p3r1.md'), encoding='utf-8').read().replace('\r\n', '\n'))
jd({'package': 'ART-SHIP-C03-playable-v1/candidate-p3-cockpit-r1', 'supersedes': 'candidate-p3-cockpit (b243f18d)', 'userDecision': D['userDecision'], 'task': 'MAIN457 follow-up: as candidate-p3-cockpit, with instrument0 moved forward to X 928 by the user so that it is fully inside the forward view; backup: 2:1 rectangles on the two cooling service panels', 'contract': D['contract'], 'previous': D['previous'], 'frame': D['frame'], 'units': 'centimetres',
    'result': {'primaryInstrument0FullInForwardView': True, 'instrument0BeyondContractRangeCm': 16.0, 'secondaryInstrument1And2': True, 'backupCoolingScreens': True}, 'unmet': CK['unmet'],
    'fbx': GEO['files'], 'replaces': {'SM_C03_Interior': 'candidate-p1-mechanisms-r1/fbx/SM_C03_Interior.fbx'}, 'addedTriangles': GEO['addedTriangles'], 'addedTrianglesLimit': 600, 'wholeShipTriangles': GEO['wholeShipTriangles'], 'triangleLimit': 25000, 'newTextures': 0, 'newSlots': 0, 'newCollision': False,
    'screens': {k: {x: v[x] for x in ('centerCm', 'normal', 'up', 'validSizeCm', 'drawSize', 'requirement', 'requirementMet', 'visibility')} for k, v in SB['cockpit'].items()}, 'coolingServiceScreens': {k: {x: v[x] for x in ('centerCm', 'normal', 'up', 'validSizeCm', 'clearOfRobot')} for k, v in SB['coolingServiceScreens'].items()},
    'checks': '%d/%d' % (CK['passed'], CK['total']), 'notes': CK['notes'], 'views': {'files': ['views/' + v for v in VIEWS], 'renderer': 'Cycles, CPU device, 48 samples, from the pilot camera position, faces drawn one-sided; the lit faces are view props; not engine pictures'}, 'reuse': 'data/reuse.json',
    'notChecked': ['native import and widget binding', 'readability of the existing widgets at these sizes and angles', 'appearance in Shipping', 'anything between the sampled eye rays'], 'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in SRCF}, 'attempts': D['attempts'], 'unrealVerified': False, 'gpuVerified': False, 'installed': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s\t%d\n' % (f, os.path.getsize(os.path.join(BLD, f.replace('/', os.sep)))) for f in files))
files = sorted(files + ['FILELIST.txt'])
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('P3_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
