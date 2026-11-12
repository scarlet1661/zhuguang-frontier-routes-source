# ART-SHIP-C03 candidate-p14-lift-material (Claude, MAIN483): packaging. Builds <package>.building, verifies, renames. Refuses to overwrite.
# Usage: python p14_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil
from PIL import Image
ROOT, W, PKG = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
assert os.path.basename(HERE) == 'source-p14-lift-material' and os.path.basename(os.path.normpath(PKG)) == 'candidate-p14-lift-material' and os.path.dirname(os.path.normpath(PKG)) == SHIP and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-lift-material-main483.json'); CSHA = sha(CONP); CON = jl(CONP)
assert CON['output'] == 'candidate-p14-lift-material' and CON['editableSource'] == 'source-p14-lift-material' and CON['maximumAttempts'] == 2
req = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); top = req[req.index('## MAIN'):req.index('## MAIN', req.index('## MAIN') + 1)]
# top read 2026-11-12 (MAIN483: "主任务仅货梯五件UV0与一套≤1024 BC/ORM、最多三种私有MI ... lift-material-main483") - scope as contracted.
assert top.startswith('## MAIN483') and 'lift-material-main483' in top, 'the top MAIN section changed: read it again\n' + top[:1400]
for s in CON['sources']: assert sha(s['path']) == s['sha256'], s['mesh'] + ' source changed'
FROZEN = {'staging-p0': '285b7b653796fc5c333f462b52f80d64265f29bd272f60c0dce01c880a1f9fa6', 'candidate-p1-mechanisms': 'eaf6cb6bc0d0b5b0f2c308746d4eb89bcac5588b40480f49e5f95609d064f55f',
          'candidate-p2-lift-support': '60bc8fbc78cb2c4f7f5858ef8d5886ae2760821f75bf1da4b397426872bf4bd8', 'candidate-p2-lift-support-r1': '1df26bc3b2520a377d3dfc7303740938cc514bb16c70e88ea2a66a15a1f5c206',
          'candidate-p7-exterior-material': 'e8c6a4ea0fa2cf99c0f73e234f90a3bb99dad27ab1e2798db67b9988e52678f9', 'candidate-p8-interior-material': 'a940ab58fe019fe6f80643555c0b21d04bd5ae06a58f6cc21b84492155f6ee5b',
          'candidate-p12-airlock-thin': '739808270d7446cd5de1fff8228a72b61068a8d4547eac2b70824b07af4fb491', 'candidate-p13-boarding-material': 'bed28847b8f4559f076a49619e247b4b689f7d5f81a46900a32875f19a34d386'}
for k, want in FROZEN.items(): assert sha(os.path.join(SHIP, k, 'SHA256SUMS.txt')) == want, k + ' must stay frozen'
CK = jl(os.path.join(W, 'check-p14.json')); assert CK['passed'] == CK['total'] == 16; BI = jl(os.path.join(W, 'bindings.json')); FR = jl(os.path.join(W, 'fbx-report.json')); TX = jl(os.path.join(W, 'tex-report.json'))
assert len(BI['instances']) <= 3 and set(BI['meshes']) == {s['mesh'] for s in CON['sources']} and TX['tag'] == 'attempt-2'
for m, b in BI['meshes'].items(): assert sha(os.path.join(W, 'fbx', m + '.fbx')) == b['sha256'] == FR[m]['sha256'], m
for t, b in BI['textures'].items():
    p = os.path.join(W, 'textures', t + '.png'); assert sha(p) == b['sha256'], t; im = Image.open(p); assert im.size == (1024, 1024) and im.mode == 'RGB', t
VIEWS = ['C03P14_loading_before_CPU.png', 'C03P14_loading_after_CPU.png']
for v in VIEWS: assert Image.open(os.path.join(W, 'views', v)).size == (1280, 720), v
assert Image.open(os.path.join(W, 'attempt1-preview.png')).size == (1280, 360)
for d in ('fbx', 'textures', 'blend', 'data', 'reports', 'views', 'source'): os.makedirs(os.path.join(BLD, d))
for m in BI['meshes']: shutil.copyfile(os.path.join(W, 'fbx', m + '.fbx'), os.path.join(BLD, 'fbx', m + '.fbx'))
for t in BI['textures']: shutil.copyfile(os.path.join(W, 'textures', t + '.png'), os.path.join(BLD, 'textures', t + '.png'))
shutil.copyfile(os.path.join(W, 'C03_p14_uv.blend'), os.path.join(BLD, 'blend', 'C03_p14_uv.blend')); shutil.copyfile(os.path.join(W, 'blend', 'C03_p14_lift_material.blend'), os.path.join(BLD, 'blend', 'C03_p14_lift_material.blend'))
for f in ('bindings.json', 'rollback.json', 'surfaces.json', 'reuse.json'): shutil.copyfile(os.path.join(W, f), os.path.join(BLD, 'data', f))
for f in ('check-p14.json', 'uv-report.json', 'tex-report.json', 'fbx-report.json', 'render-final.log'): shutil.copyfile(os.path.join(W, f), os.path.join(BLD, 'reports', f))
shutil.copyfile(os.path.join(W, 'attempt1-preview.png'), os.path.join(BLD, 'reports', 'attempt1-metal-edging-preview-640.png'))
for v in VIEWS: shutil.copyfile(os.path.join(W, 'views', v), os.path.join(BLD, 'views', v))
SRCF = ['p14_common.py', 'p14_uv.py', 'p14_tex.py', 'p14_fbx.py', 'p14_render.py', 'p14_check.py', 'p14_package.py', 'k6_fbxio.py', 'fbx_raw.py', 'README-p14.md']
for f in SRCF: shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(HERE, 'README-p14.md'), encoding='utf-8').read().replace('\r\n', '\n'))
VC = [c for c in CK['checks'] if c['check'].startswith('one same-camera')][0]['detail']; DC = [c for c in CK['checks'] if c['check'].startswith('texel density')][0]['detail']
jd({'package': 'ART-SHIP-C03-playable-v1/candidate-p14-lift-material', 'task': 'MAIN483 main: first surface material for the five cargo-lift parts (UV0 only)', 'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-SHIP-C03-lift-material-main483.json', 'sha256': CSHA},
    'sources': {s['mesh']: {'path': os.path.relpath(s['path'], ROOT).replace('\\', '/'), 'sha256': s['sha256']} for s in CON['sources']},
    'meshes': {m: {'sha256': b['sha256'], 'slots': [x['slot'] for x in b['slots']], 'instance': b['slots'][0]['instance'], 'changedProperties': FR[m]['changedProperties']} for m, b in BI['meshes'].items()},
    'textures': {t: {'sha256': b['sha256'], 'size': 1024, 'sRGB': b['sRGB']} for t, b in BI['textures'].items()}, 'privateInstances': sorted(BI['instances']), 'normalMap': False, 'emissive': False,
    'memoryMiB': {'expectedWithMips': 1.333, 'upperBound': 2.0}, 'texelCm': DC['medianCmPerTexel'], 'checks': '%d/%d' % (CK['passed'], CK['total']),
    'attempts': {'used': 2, 'limit': 2, 'adopted': 2, 'why': 'attempt 1 metal edging mirrored the dark belly outdoors and did not read at the loading distance (640 preview kept in reports/); attempt 2 = light painted edging (P8 equipment coating), camera raised to include the carriage'},
    'views': {'files': ['views/' + v for v in VIEWS], 'kind': 'Blender CPU preview, same camera, 1280x720, ground state; not an in-engine capture', 'changedFractionOfFrame': VC['fractionOfFrame']},
    'supportsTouched': False, 'sharedMITouched': False, 'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in SRCF}, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s\t%d\n' % (f, os.path.getsize(os.path.join(BLD, f.replace('/', os.sep)))) for f in files))
files = sorted(files + ['FILELIST.txt'])
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('P14_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
