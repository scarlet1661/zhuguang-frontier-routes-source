# ART-SHIP-C03 playable greybox staging-p0 (Claude, MAIN449): packaging. Builds <package>.building, verifies, renames. Refuses to overwrite.
# Usage: python c3_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil
from PIL import Image
ROOT, W, PKG = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
assert os.path.basename(os.path.normpath(PKG)) == 'staging-p0' and os.path.dirname(os.path.normpath(PKG)) == os.path.dirname(HERE) and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-greybox-main449.json'); D = jl(os.path.join(W, 'layout.json')); assert sha(CONP) == D['contract']['sha256'] == 'e1635f007eb6495ba3f552c01610e17a0828c1f840a18dc99a6005669dd86045', 'the contract changed: read it again'
req = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); top = req[req.index('## MAIN'):req.index('## MAIN', req.index('## MAIN') + 1)]; i449 = req.index('## MAIN449'); s449 = req[i449:req.index('## MAIN', i449 + 5)]
# MAIN450 (ship-building transactions) and MAIN451 (per-ship cargo paths), both engineering work read on 2026-11-11, sit above MAIN449; each says the
# author keeps to the MAIN449 greybox and is given no other task. Any other top section stops the packaging so that it is read first.
keeps = (top.startswith('## MAIN450') and 'MAIN449雪鸮灰模主任务' in top) or (top.startswith('## MAIN451') and 'Claude仍按MAIN449做灰模' in top)
assert 'ART-SHIP-C03-greybox-main449.json' in s449 and (top.startswith('## MAIN449') or keeps), 'the top MAIN section changed: read it again\n' + top[:500]
CK = jl(os.path.join(W, 'reports', 'check.json')); GEO = jl(os.path.join(W, 'reports', 'geometry.json')); assert CK['passed'] == CK['total'] == 44 and not CK['errors'] and [c['id'] for c in CK['conflicts']] == ['C-GEAR-NOSE', 'C-GEAR-MAIN_LEFT', 'C-GEAR-MAIN_RIGHT']
for f, g in GEO['files'].items(): assert sha(os.path.join(W, 'fbx', f + '.fbx')) == g['sha256'], ('run c3_check.py on this build first', f)
VIEWS = ['view-1-whole-ship-flight.png', 'view-2-cutaway-access.png', 'view-3-landed-cargo.png', 'view-4-boarding.png']; assert sorted(os.listdir(os.path.join(W, 'views'))) == VIEWS
for d in ('fbx', 'blend', 'data', 'reports', 'views', 'source'): os.makedirs(os.path.join(BLD, d))
for f in GEO['files']: shutil.copyfile(os.path.join(W, 'fbx', f + '.fbx'), os.path.join(BLD, 'fbx', f + '.fbx'))
shutil.copyfile(os.path.join(W, 'blend', 'C03_playable_greybox.blend'), os.path.join(BLD, 'blend', 'C03_playable_greybox.blend')); shutil.copyfile(os.path.join(W, 'layout.json'), os.path.join(BLD, 'data', 'layout.json'))
DATA = ['assembly.json', 'markers.json', 'mechanisms.json', 'collision-proposal.json', 'cooling-service.json', 'material-reuse.json']; REPS = ['geometry.json', 'access-and-transfer.json', 'check.json']
for f in DATA: shutil.copyfile(os.path.join(W, 'data', f), os.path.join(BLD, 'data', f))
for f in REPS: shutil.copyfile(os.path.join(W, 'reports', f), os.path.join(BLD, 'reports', f))
for f in VIEWS: assert Image.open(os.path.join(W, 'views', f)).size == (1600, 900); shutil.copyfile(os.path.join(W, 'views', f), os.path.join(BLD, 'views', f))
SRCF = ['c3_measure.py', 'c3_layout.py', 'c3_build.py', 'c3_check.py', 'fbx_raw.py', 'c3_package.py', 'README-p0.md']
for f in SRCF: shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(HERE, 'README-p0.md'), encoding='utf-8').read().replace('\r\n', '\n'))
MK = jl(os.path.join(W, 'data', 'markers.json'))['markers']; MECH = jl(os.path.join(W, 'data', 'mechanisms.json'))['mechanisms']
jd({'package': 'ART-SHIP-C03-playable-v1/staging-p0', 'task': 'MAIN449: Snowy Owl C-03 operable engineering greybox on the confirmed v2.1 hull; backup: cooling service space and material reuse table', 'contract': D['contract'], 'concept': D['concept'], 'prototypeOnly': True, 'finalGameplayDimensions': False,
    'frame': D['frame'], 'units': 'centimetres', 'origin': 'concept origin kept', 'levels': D['levels'], 'closedBoundsUECm': GEO['closedBoundsUECm'], 'contractConceptFlightBoundsUECm': GEO['contractConceptFlightBoundsUECm'],
    'totalTriangles': GEO['totalTriangles'], 'triangleBudget': 25000, 'lod': 'LOD0 only', 'slots': GEO['slots'], 'slotsAllowed': 6, 'newTextures': 0,
    'fbx': {f: {'file': g['fbx'], 'sha256': g['sha256'], 'triangles': g['triangles'], 'slots': g['slots'], 'boundsUECm': g['boundsUECm']} for f, g in GEO['files'].items()}, 'editableSource': 'blend/C03_playable_greybox.blend', 'generator': ['source/c3_layout.py', 'source/c3_build.py', 'source/c3_check.py'],
    'cargo': {'bays': [{'id': b['id'], 'units': b['units'], 'prototype': True} for b in D['layout']['bays']], 'prototypeUnits': 32, 'hatches': 2, 'lift': D['layout']['lift']}, 'markers': sorted(MK), 'mechanisms': [m['id'] for m in MECH],
    'checks': '%d/%d' % (CK['passed'], CK['total']), 'conflicts': CK['conflicts'], 'backup': ['data/cooling-service.json', 'data/material-reuse.json'], 'views': {'files': ['views/' + v for v in VIEWS], 'renderer': 'Cycles, CPU device, 40 samples; design views, not engine pictures'},
    'notBuilt': GEO['notBuilt'], 'undecidedEngineering': ['final capacity and cold-chain balance', 'speed, mass, centre of gravity, gear loads', 'port and berth clearance', 'real rover sweep', 'gear retraction design'],
    'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in SRCF}, 'attempts': {'used': 1, 'allowed': 2}, 'unrealVerified': False, 'gpuVerified': False, 'installed': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s\t%d\n' % (f, os.path.getsize(os.path.join(BLD, f.replace('/', os.sep)))) for f in files + ['FILELIST.txt', 'SHA256SUMS.txt'] if f not in ('FILELIST.txt', 'SHA256SUMS.txt')))
files = sorted(files + ['FILELIST.txt'])
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('C3_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
