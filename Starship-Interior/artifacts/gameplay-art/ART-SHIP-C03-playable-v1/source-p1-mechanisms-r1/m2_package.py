# ART-SHIP-C03 mechanisms repair candidate-p1-mechanisms-r1 (Claude, MAIN454): packaging. Builds <package>.building, verifies, renames. Refuses to overwrite.
# Usage: python m2_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil
ROOT, W, PKG = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
assert os.path.basename(HERE) == 'source-p1-mechanisms-r1' and os.path.basename(os.path.normpath(PKG)) == 'candidate-p1-mechanisms-r1' and os.path.dirname(os.path.normpath(PKG)) == SHIP and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
D = jl(os.path.join(W, 'm2.json')); CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-mechanisms-repair-main454.json'); assert sha(CONP) == D['contract']['sha256'], 'the contract changed: read it again'; CT = jl(CONP); assert CT['delivery'] == 'candidate-p1-mechanisms-r1' and CT['work'] == 'source-p1-mechanisms-r1'
req = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); top = req[req.index('## MAIN'):req.index('## MAIN', req.index('## MAIN') + 1)]
# top read 2026-11-11: MAIN455 (Codex's loading test) says "作者MAIN454修内衬与前架门的范围不变，不重复派工或出包": this repair stays as contracted.
assert top.startswith('## MAIN454') or (top.startswith('## MAIN455') and '作者MAIN454修内衬与前架门的范围不变' in top), 'the top MAIN section changed: read it again\n' + top[:600]
for pk, k in ((os.path.join(SHIP, 'staging-p0'), 'staging-p0'), (os.path.join(SHIP, 'candidate-p1-mechanisms'), 'candidate-p1-mechanisms')):
    assert sha(os.path.join(pk, 'SHA256SUMS.txt')) == D['previous'][k]
    for l in open(os.path.join(pk, 'SHA256SUMS.txt'), encoding='utf-8'): h, f = l.rstrip('\n').split('  ', 1); assert sha(os.path.join(pk, f.replace('/', os.sep))) == h, f
CK = jl(os.path.join(W, 'reports', 'check-p1r1.json')); GEO = jl(os.path.join(W, 'reports', 'geometry-p1r1.json')); CL = jl(os.path.join(W, 'reports', 'clearance-p1r1.json')); assert CK['passed'] == CK['total'] == 23 and not CK['errors'] and len(GEO['files']) == 3 <= CT['budget']['changedFbxMax']
for f, g in GEO['files'].items(): assert sha(os.path.join(W, 'fbx', f + '.fbx')) == g['sha256'], ('run m2_check.py on this build first', f)
for d in ('fbx', 'blend', 'data', 'reports', 'source'): os.makedirs(os.path.join(BLD, d))
for f in GEO['files']: shutil.copyfile(os.path.join(W, 'fbx', f + '.fbx'), os.path.join(BLD, 'fbx', f + '.fbx'))
shutil.copyfile(os.path.join(W, 'blend', 'C03_mechanisms_p1r1.blend'), os.path.join(BLD, 'blend', 'C03_mechanisms_p1r1.blend')); shutil.copyfile(os.path.join(W, 'm2.json'), os.path.join(BLD, 'data', 'm2.json'))
for f in ('reuse.json', 'transfer-sequence.json'): shutil.copyfile(os.path.join(W, 'data', f), os.path.join(BLD, 'data', f))
for f in ('clearance-p1r1.json', 'geometry-p1r1.json', 'check-p1r1.json'): shutil.copyfile(os.path.join(W, 'reports', f), os.path.join(BLD, 'reports', f))
SRCF = ['m2_layout.py', 'm2_build.py', 'm2_check.py', 'fbx_raw.py', 'm2_package.py', 'README-r1.md']
for f in SRCF: shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(HERE, 'README-r1.md'), encoding='utf-8').read().replace('\r\n', '\n'))
jd({'package': 'ART-SHIP-C03-playable-v1/candidate-p1-mechanisms-r1', 'task': 'MAIN454 repairs E454-01 (under-deck liner out of the three gear wells) and E454-02 (nose door inner-face relief); backup: transfer pose sequence', 'contract': D['contract'], 'previous': D['previous'], 'evidenceRead': D['evidenceRead'],
    'frame': D['frame'], 'units': 'centimetres', 'fbx': GEO['files'], 'replaces': {'SM_C03_Interior': 'staging-p0/fbx/SM_C03_Interior.fbx', 'SM_C03_Gear_Nose_DoorA': 'candidate-p1-mechanisms/fbx/SM_C03_Gear_Nose_DoorA.fbx', 'SM_C03_Gear_Nose_DoorB': 'candidate-p1-mechanisms/fbx/SM_C03_Gear_Nose_DoorB.fbx'},
    'wholeShipTriangles': GEO['wholeShipTriangles'], 'triangleLimit': 25000, 'newTextures': 0, 'newSlots': 0, 'liner': D['liner'], 'noseDoors': D['noseDoors'], 'method': D['method'], 'clearanceFromFbxCm': CL['afterFromFbx'],
    'beyondNamedPieces': 'tiles gear_nose_doorA_6_0 and gear_nose_doorB_6_1 are relieved too: 0.014 cm from the pad before, below the 0.2 cm target', 'checks': '%d/%d' % (CK['passed'], CK['total']), 'notes': CK['notes'],
    'backup': {'transferSequence': 'data/transfer-sequence.json', 'newGeometry': False, 'newTimings': False}, 'diagnosticImages': 0, 'reuse': 'data/reuse.json', 'collisionProposalReissued': False,
    'notChecked': ['native Chaos overlap', 'engine triangulation of the quads (both diagonals of the door tiles were tested)', 'anything between the 401 sampled positions'],
    'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in SRCF}, 'attempts': {'used': 1, 'allowed': 2}, 'unrealVerified': False, 'gpuVerified': False, 'installed': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s\t%d\n' % (f, os.path.getsize(os.path.join(BLD, f.replace('/', os.sep)))) for f in files))
files = sorted(files + ['FILELIST.txt'])
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('M2_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
