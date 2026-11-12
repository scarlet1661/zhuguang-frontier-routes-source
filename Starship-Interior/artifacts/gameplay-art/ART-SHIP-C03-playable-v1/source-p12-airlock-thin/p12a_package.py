# ART-SHIP-C03 candidate-p12-airlock-thin (Claude, MAIN482 small fix): packaging. Builds <package>.building, verifies, renames. Refuses to overwrite.
# Usage: python p12a_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil
from PIL import Image
ROOT, W, PKG = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
assert os.path.basename(HERE) == 'source-p12-airlock-thin' and os.path.basename(os.path.normpath(PKG)) == 'candidate-p12-airlock-thin' and os.path.dirname(os.path.normpath(PKG)) == SHIP and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-boarding-material-main482.json'); CSHA = sha(CONP); CON = jl(CONP)['smallFix']
assert CON['newDirectory'] == 'candidate-p12-airlock-thin' and CON['lightPosition'] == [160, 352, 279.18] and CON['lightDirection'] == [0, 0, -1] and CON['maxAttempts'] == 1
req = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); top = req[req.index('## MAIN'):req.index('## MAIN', req.index('## MAIN') + 1)]
# top read 2026-11-12 (MAIN482: "小补齐 ... 气闸灯 ... 主要任务 ... 登船梯首版表面材质 ... boarding-material-main482") - scope as contracted.
assert top.startswith('## MAIN482') and 'boarding-material-main482' in top, 'the top MAIN section changed: read it again\n' + top[:1400]
for k, want in (('candidate-p11-cabin-lighting', '371e4956ddcd99066e97ebbf74c1cb422d10ebf9c37dd3239526bda182e68ee3'), ('candidate-p12-cabin-fixtures', '98e7843fb4950ac24c7a97fd504b79040d5458410426331ce9c944d257c9a86f'),
                ('candidate-p7-exterior-material-r1', '0d70de1fe62391683968e54674f89f7dfafb25622be7d22c92f31fa6a45f776a'), ('candidate-p7-exterior-material', 'e8c6a4ea0fa2cf99c0f73e234f90a3bb99dad27ab1e2798db67b9988e52678f9')):
    assert sha(os.path.join(SHIP, k, 'SHA256SUMS.txt')) == want, k + ' must stay frozen'
CK = jl(os.path.join(W, 'check-p12a.json')); assert CK['passed'] == CK['total'] == 12; INS = jl(os.path.join(W, 'instances.json')); BI = jl(os.path.join(W, 'bindings.json'))
I0 = INS['instances'][0]; assert len(INS['instances']) == 1 and I0['id'] == 'airlock_wash' and I0['p11Light']['positionUECm'] == [160.0, 352.0, 279.18] and I0['p11Light']['directionUE'] == [0.0, 0.0, -1.0] and not INS['notFitting']
for m, b in BI['meshes'].items(): assert sha(os.path.join(W, 'fbx', m + '.fbx')) == b['sha256'] and b['triangles'] <= 200, m
for d in ('fbx', 'blend', 'data', 'reports', 'views', 'source'): os.makedirs(os.path.join(BLD, d))
for m in BI['meshes']: shutil.copyfile(os.path.join(W, 'fbx', m + '.fbx'), os.path.join(BLD, 'fbx', m + '.fbx'))
shutil.copyfile(os.path.join(W, 'C03_p12_airlock_fixture.blend'), os.path.join(BLD, 'blend', 'C03_p12_airlock_fixture.blend'))
for f in ('instances.json', 'bindings.json', 'fixtures.json'): shutil.copyfile(os.path.join(W, f), os.path.join(BLD, 'data', f))
shutil.copyfile(os.path.join(W, 'check-p12a.json'), os.path.join(BLD, 'reports', 'check-p12a.json'))
Image.open(os.path.join(W, 'airlock-section.png')).verify(); shutil.copyfile(os.path.join(W, 'airlock-section.png'), os.path.join(BLD, 'views', 'airlock-section.png'))
SRCF = ['p12a_mesh.py', 'p12a_place.py', 'p12a_export.py', 'p12a_check.py', 'p12a_draw.py', 'p12a_package.py', 'k6_fbxio.py', 'tri_kit.py', 'fbx_raw.py', 'README-p12a.md']
for f in SRCF: shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(HERE, 'README-p12a.md'), encoding='utf-8').read().replace('\r\n', '\n'))
jd({'package': 'ART-SHIP-C03-playable-v1/candidate-p12-airlock-thin', 'task': 'MAIN482 small fix: thin fixture for the P11 airlock_wash light', 'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-SHIP-C03-boarding-material-main482.json', 'sha256': CSHA},
    'meshes': {m: {'sha256': b['sha256'], 'triangles': b['triangles']} for m, b in BI['meshes'].items()}, 'envelopeCm': [16.0, 10.0, 0.9], 'transform': {k: I0[k] for k in ('locationUECm', 'rotatorPitchYawRoll', 'quaternionXYZW', 'scale')},
    'lightInFrontOfLensCm': I0['lightInFrontOfLensCm'], 'seatingGapCm': I0['seatingGapCm'], 'beam': I0['beam'], 'clearance': I0['clearance'], 'p11Unchanged': True, 'hullChanged': False, 'newTextures': 0, 'collision': False, 'lod': False,
    'checks': '%d/%d' % (CK['passed'], CK['total']), 'attempts': {'used': 1, 'limit': 1}, 'views': {'files': ['views/airlock-section.png'], 'kind': 'section drawing from the frozen geometry; no render, no brightness claim'},
    'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in SRCF}, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s\t%d\n' % (f, os.path.getsize(os.path.join(BLD, f.replace('/', os.sep)))) for f in files))
files = sorted(files + ['FILELIST.txt'])
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('P12A_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
