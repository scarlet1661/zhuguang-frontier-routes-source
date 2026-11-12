# ART-SHIP-C03 candidate-p12-cabin-fixtures (Claude, MAIN481): packaging. Builds <package>.building, verifies, renames. Refuses to overwrite.
# Usage: python p12_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil
from PIL import Image
ROOT, W, PKG = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
assert os.path.basename(HERE) == 'source-p12-cabin-fixtures' and os.path.basename(os.path.normpath(PKG)) == 'candidate-p12-cabin-fixtures' and os.path.dirname(os.path.normpath(PKG)) == SHIP and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-fixtures-main481.json'); CSHA = sha(CONP)
req = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); top = req[req.index('## MAIN'):req.index('## MAIN', req.index('## MAIN') + 1)]
# top read 2026-11-12 (MAIN481: "主任务为10灯位的薄型实体灯具 ... 备用为P7 BC/ORM掉漆最小调整 ... fixtures-main481") - scope as contracted.
assert top.startswith('## MAIN481') and 'fixtures-main481' in top, 'the top MAIN section changed: read it again\n' + top[:1400]
for k, want in (('candidate-p7-exterior-material', 'e8c6a4ea0fa2cf99c0f73e234f90a3bb99dad27ab1e2798db67b9988e52678f9'), ('candidate-p8-interior-material', 'a940ab58fe019fe6f80643555c0b21d04bd5ae06a58f6cc21b84492155f6ee5b'),
                ('candidate-p11-cabin-lighting', '371e4956ddcd99066e97ebbf74c1cb422d10ebf9c37dd3239526bda182e68ee3')):
    assert sha(os.path.join(SHIP, k, 'SHA256SUMS.txt')) == want, k + ' must stay frozen'
CK = jl(os.path.join(W, 'check-p12.json')); assert CK['passed'] == CK['total'] == 14; INS = jl(os.path.join(W, 'instances.json')); BI = jl(os.path.join(W, 'bindings.json'))
for m, b in BI['meshes'].items(): assert sha(os.path.join(W, 'fbx', m + '.fbx')) == b['sha256'], m
for d in ('fbx', 'blend', 'data', 'reports', 'views', 'source'): os.makedirs(os.path.join(BLD, d))
for m in BI['meshes']: shutil.copyfile(os.path.join(W, 'fbx', m + '.fbx'), os.path.join(BLD, 'fbx', m + '.fbx'))
shutil.copyfile(os.path.join(W, 'C03_p12_cabin_fixtures.blend'), os.path.join(BLD, 'blend', 'C03_p12_cabin_fixtures.blend'))
for f in ('instances.json', 'bindings.json', 'fixtures.json'): shutil.copyfile(os.path.join(W, f), os.path.join(BLD, 'data', f))
shutil.copyfile(os.path.join(W, 'check-p12.json'), os.path.join(BLD, 'reports', 'check-p12.json'))
for f in ('fixtures.png', 'placement.png'): Image.open(os.path.join(W, f)).verify(); shutil.copyfile(os.path.join(W, f), os.path.join(BLD, 'views', f))
SRCF = ['p12_mesh.py', 'p12_place.py', 'p12_export.py', 'p12_check.py', 'p12_draw.py', 'p12_package.py', 'k6_fbxio.py', 'tri_kit.py', 'fbx_raw.py', 'README-p12.md']
for f in SRCF: shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(HERE, 'README-p12.md'), encoding='utf-8').read().replace('\r\n', '\n'))
jd({'package': 'ART-SHIP-C03-playable-v1/candidate-p12-cabin-fixtures', 'task': 'MAIN481 main: thin cabin fixtures for the P11 light positions', 'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-SHIP-C03-fixtures-main481.json', 'sha256': CSHA},
    'meshes': {m: {'sha256': b['sha256'], 'triangles': b['triangles']} for m, b in BI['meshes'].items()}, 'trianglesTotal': sum(b['triangles'] for b in BI['meshes'].values()), 'instancesPlaced': len(INS['instances']), 'notFitting': list(INS['notFitting']),
    'newTextures': 0, 'collision': False, 'lod': False, 'p11Unchanged': True, 'checks': '%d/%d' % (CK['passed'], CK['total']), 'attempts': {'used': 1, 'limit': 2},
    'views': {'files': ['views/fixtures.png', 'views/placement.png'], 'kind': 'drawings from the frozen geometry; no render, no brightness claim'},
    'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in SRCF}, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s\t%d\n' % (f, os.path.getsize(os.path.join(BLD, f.replace('/', os.sep)))) for f in files))
files = sorted(files + ['FILELIST.txt'])
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('P12_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
