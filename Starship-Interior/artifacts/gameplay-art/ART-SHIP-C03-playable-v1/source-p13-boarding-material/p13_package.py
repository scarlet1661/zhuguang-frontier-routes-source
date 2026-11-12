# ART-SHIP-C03 candidate-p13-boarding-material (Claude, MAIN482 main): packaging. Builds <package>.building, verifies, renames. Refuses to overwrite.
# Usage: python p13_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil
from PIL import Image
ROOT, W, PKG = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
assert os.path.basename(HERE) == 'source-p13-boarding-material' and os.path.basename(os.path.normpath(PKG)) == 'candidate-p13-boarding-material' and os.path.dirname(os.path.normpath(PKG)) == SHIP and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-boarding-material-main482.json'); CSHA = sha(CONP); CON = jl(CONP)['main']
assert CON['output'] == 'candidate-p13-boarding-material' and CON['editable'] == 'source-p13-boarding-material'
req = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); top = req[req.index('## MAIN'):req.index('## MAIN', req.index('## MAIN') + 1)]
# top read 2026-11-12 (MAIN482: "主项仅staging-p0两件AirlockStair/Lower的UV0与≤1024 BC/ORM首版材质、≤3私有MI ... boarding-material-main482") - scope as contracted.
assert top.startswith('## MAIN482') and 'boarding-material-main482' in top, 'the top MAIN section changed: read it again\n' + top[:1400]
for s in CON['sources']: assert sha(s['path']) == s['sha256'], s['mesh'] + ' source changed'
for k, want in (('candidate-p7-exterior-material', 'e8c6a4ea0fa2cf99c0f73e234f90a3bb99dad27ab1e2798db67b9988e52678f9'), ('candidate-p8-interior-material', 'a940ab58fe019fe6f80643555c0b21d04bd5ae06a58f6cc21b84492155f6ee5b'),
                ('candidate-p9-gear-material', None), ('candidate-p11-cabin-lighting', '371e4956ddcd99066e97ebbf74c1cb422d10ebf9c37dd3239526bda182e68ee3'),
                ('candidate-p12-cabin-fixtures', '98e7843fb4950ac24c7a97fd504b79040d5458410426331ce9c944d257c9a86f'), ('candidate-p7-exterior-material-r1', '0d70de1fe62391683968e54674f89f7dfafb25622be7d22c92f31fa6a45f776a')):
    assert want is None or sha(os.path.join(SHIP, k, 'SHA256SUMS.txt')) == want, k + ' must stay frozen'
CK = jl(os.path.join(W, 'check-p13.json')); assert CK['passed'] == CK['total'] == 9; BI = jl(os.path.join(W, 'bindings.json')); FR = jl(os.path.join(W, 'fbx-report.json'))
assert len(BI['instances']) <= 3 and set(BI['meshes']) == {s['mesh'] for s in CON['sources']}
for m, b in BI['meshes'].items(): assert sha(os.path.join(W, 'fbx', m + '.fbx')) == b['sha256'] == FR[m]['sha256'], m
for t, b in BI['textures'].items():
    p = os.path.join(W, 'textures', t + '.png'); assert sha(p) == b['sha256'], t; im = Image.open(p); assert im.size[0] <= 1024 and im.size[1] <= 1024 and im.mode == 'RGB', t
VIEWS = ['C03P13_boarding_before_CPU.png', 'C03P13_boarding_after_CPU.png']
for v in VIEWS: im = Image.open(os.path.join(W, 'views', v)); assert im.size == (1280, 720), v
for d in ('fbx', 'textures', 'blend', 'data', 'reports', 'views', 'source'): os.makedirs(os.path.join(BLD, d))
for m in BI['meshes']: shutil.copyfile(os.path.join(W, 'fbx', m + '.fbx'), os.path.join(BLD, 'fbx', m + '.fbx'))
for t in BI['textures']: shutil.copyfile(os.path.join(W, 'textures', t + '.png'), os.path.join(BLD, 'textures', t + '.png'))
shutil.copyfile(os.path.join(W, 'C03_p13_uv.blend'), os.path.join(BLD, 'blend', 'C03_p13_uv.blend')); shutil.copyfile(os.path.join(W, 'blend', 'C03_p13_airstair_material.blend'), os.path.join(BLD, 'blend', 'C03_p13_airstair_material.blend'))
for f in ('bindings.json', 'rollback.json', 'surfaces.json'): shutil.copyfile(os.path.join(W, f), os.path.join(BLD, 'data', f))
for f in ('check-p13.json', 'uv-report.json', 'tex-report.json', 'fbx-report.json', 'render-final.log'): shutil.copyfile(os.path.join(W, f), os.path.join(BLD, 'reports', f))
for v in VIEWS: shutil.copyfile(os.path.join(W, 'views', v), os.path.join(BLD, 'views', v))
SRCF = ['p13_common.py', 'p13_uv.py', 'p13_tex.py', 'p13_fbx.py', 'p13_render.py', 'p13_check.py', 'p13_package.py', 'k6_fbxio.py', 'fbx_raw.py', 'README-p13.md']
for f in SRCF: shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(HERE, 'README-p13.md'), encoding='utf-8').read().replace('\r\n', '\n'))
CKD = {c['check'][:40]: c['detail'] for c in CK['checks']}
jd({'package': 'ART-SHIP-C03-playable-v1/candidate-p13-boarding-material', 'task': 'MAIN482 main: first surface material for SM_C03_AirlockStair / _Lower (UV0 only)', 'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-SHIP-C03-boarding-material-main482.json', 'sha256': CSHA},
    'sources': {s['mesh']: s['sha256'] for s in CON['sources']}, 'meshes': {m: {'sha256': b['sha256'], 'slots': [x['slot'] for x in b['slots']], 'changedProperties': FR[m]['changedProperties']} for m, b in BI['meshes'].items()},
    'textures': {t: {'sha256': b['sha256'], 'size': 1024, 'sRGB': b['sRGB']} for t, b in BI['textures'].items()}, 'privateInstances': sorted(BI['instances']), 'normalMap': False, 'emissive': False,
    'memoryMiB': {'expectedWithMips': 1.333, 'upperBound': 2.0}, 'texelCm': 0.369, 'checks': '%d/%d' % (CK['passed'], CK['total']), 'attempts': {'used': 1, 'limit': 2, 'stoppedBecause': 'attempt 1 already shows a visible gain at the boarding distance'},
    'views': {'files': ['views/' + v for v in VIEWS], 'kind': 'Blender CPU preview, same camera, 1280x720; not an in-engine capture', 'changedFractionOfFrame': 0.076},
    'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in SRCF}, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s\t%d\n' % (f, os.path.getsize(os.path.join(BLD, f.replace('/', os.sep)))) for f in files))
files = sorted(files + ['FILELIST.txt'])
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('P13_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
