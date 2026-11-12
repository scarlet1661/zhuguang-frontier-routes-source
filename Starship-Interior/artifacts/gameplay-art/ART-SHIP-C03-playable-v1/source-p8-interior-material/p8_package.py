# ART-SHIP-C03 candidate-p8-interior-material (Claude, MAIN471): packaging. Builds <package>.building, verifies, renames. Refuses to overwrite.
# Usage: python p8_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil
from PIL import Image
ROOT, W, PKG = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
assert os.path.basename(HERE) == 'source-p8-interior-material' and os.path.basename(os.path.normpath(PKG)) == 'candidate-p8-interior-material' and os.path.dirname(os.path.normpath(PKG)) == SHIP and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-interior-material-main471.json'); CSHA = 'f285b5950d39d7f83cb6baf16aaae485c60e98ccbacfa76909fe28281984dfd4'; assert sha(CONP) == CSHA, 'the contract changed: read it again'; CT = jl(CONP)
req = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); top = req[req.index('## MAIN'):req.index('## MAIN', req.index('## MAIN') + 1)]
# top read 2026-11-11 (MAIN471, Codex): "主要阶段仅P0甲板、制冷柜A/B和P5内衬的首版舱内材质 ... 源和候选各用p8新目录，P7冻结不动" - scope as contracted.
assert top.startswith('## MAIN471') and 'interior-material-main471' in top, 'the top MAIN section changed: read it again\n' + top[:1400]
assert sha(os.path.join(SHIP, 'candidate-p7-exterior-material', 'SHA256SUMS.txt')) == 'e8c6a4ea0fa2cf99c0f73e234f90a3bb99dad27ab1e2798db67b9988e52678f9', 'P7 must stay frozen'
CK = jl(os.path.join(W, 'reports', 'check-p8.json')); FR = jl(os.path.join(W, 'fbx-report.json')); BI = jl(os.path.join(W, 'data', 'bindings.json')); MEM = jl(os.path.join(W, 'data', 'memory.json')); UT = jl(os.path.join(W, 'reports', 'uv-texture-p8.json'))
assert CK['passed'] == CK['total'] == 27 and CK['contractSha256'] == CSHA
for m, r in FR.items(): assert sha(os.path.join(W, 'fbx', m + '.fbx')) == r['sha256'], ('run p8_check.py on this build first', m)
for t in BI['textures'].values(): assert sha(os.path.join(W, t['file'].replace('/', os.sep))) == t['sha256'], t['file']
VIEWS = sorted(os.listdir(os.path.join(W, 'views'))); assert VIEWS == sorted('C03P8_%s_%s.png' % (v, s) for v in ('aisle-to-cooling', 'seated-front') for s in ('before', 'after'))
A1 = jl(os.path.join(W, 'tex-report-attempt-1.json')); A2 = jl(os.path.join(W, 'tex-report.json')); assert A2['tag'] == 'attempt-2'
for d in ('fbx', 'textures', 'blend', 'data', 'reports', 'views', 'source'): os.makedirs(os.path.join(BLD, d))
for m in FR: shutil.copyfile(os.path.join(W, 'fbx', m + '.fbx'), os.path.join(BLD, 'fbx', m + '.fbx'))
for t in BI['textures'].values(): shutil.copyfile(os.path.join(W, t['file'].replace('/', os.sep)), os.path.join(BLD, t['file'].replace('/', os.sep)))
shutil.copyfile(os.path.join(W, 'C03_p8_uv.blend'), os.path.join(BLD, 'blend', 'C03_p8_uv.blend')); shutil.copyfile(os.path.join(W, 'blend', 'C03_p8_interior_material.blend'), os.path.join(BLD, 'blend', 'C03_p8_interior_material.blend'))
for f in ('bindings.json', 'rollback.json', 'coverage.json', 'protected-screens.json', 'memory.json'): shutil.copyfile(os.path.join(W, 'data', f), os.path.join(BLD, 'data', f))
jd({'attempts': [{'tag': 'attempt-1', 'result': 'not adopted: under the same lights the deck read lighter than before, chipped panel frames all round looked ragged, bays as light as the cabinets; renders deleted', 'look': A1['look'], 'wear': A1['wear']},
    {'tag': 'attempt-2', 'result': 'adopted: deck back to medium-dark grey, traffic polish +6 %, chips only on the lower 40 cm of service panels, bays and bay panels one step darker; UV visibility re-sampled densely from the pilot / aisle eyes (one seated-view sliver had no texels)', 'look': A2['look'], 'wear': A2['wear']}], 'limit': 2},
   os.path.join(BLD, 'data', 'attempts.json'))
for f in ('check-p8.json', 'uv-texture-p8.json'): shutil.copyfile(os.path.join(W, 'reports', f), os.path.join(BLD, 'reports', f))
for f in VIEWS: assert Image.open(os.path.join(W, 'views', f)).size == (1280, 720); shutil.copyfile(os.path.join(W, 'views', f), os.path.join(BLD, 'views', f))
SRCF = ['p8_common.py', 'p8_uv.py', 'p8_tex.py', 'p8_fbx.py', 'p8_render.py', 'p8_check.py', 'p8_package.py', 'k6_fbxio.py', 'fbx_raw.py', 'README-p8.md']
for f in SRCF: shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(HERE, 'README-p8.md'), encoding='utf-8').read().replace('\r\n', '\n'))
jd({'package': 'ART-SHIP-C03-playable-v1/candidate-p8-interior-material', 'task': 'MAIN471: first interior material of the Snowy Owl C-03 (deck, lining, cooling cabinets A / B); backup: bindings, per-file replacement / rollback, visible-face coverage, protected screens, colour space and memory in the same package',
    'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-SHIP-C03-interior-material-main471.json', 'sha256': CSHA}, 'units': 'centimetres; FBX raw frame = (UE x, -UE y, UE z)',
    'fbx': {m: {'sha256': r['sha256'], 'source': r['source'], 'sourceSha256': r['sourceSha256'], 'changedProperties': r['changedProperties'], 'unchangedNodes': r['unchangedNodes']} for m, r in FR.items()},
    'textures': {k: {'file': v['file'], 'sha256': v['sha256'], 'sRGB': v['sRGB'], 'compression': v['compression']} for k, v in BI['textures'].items()}, 'privateInstances': {k: v['slot'] for k, v in BI['instances'].items()},
    'protected': 'SM_C03_Interior slot mat_0003 (three screen planes + supports): source UV0, shared MI_mat_0003, not in the atlas', 'slotAssignmentChanged': False, 'addedTriangles': 0, 'emissive': False, 'sharedInstancesChanged': False,
    'estimatedGpuMemoryMiB': MEM['estimatedWithFullMipsMiB'], 'upperBoundMiB': MEM['upperBoundMiB_BC7_ORM'], 'uv0': {k: UT['uv'][k] for k in ('minGutterTexels', 'visibleTexelCm', 'hiddenTexelCm', 'stretchP95', 'mirroredTriangles', 'coveredFraction', 'overlapTexels')},
    'checks': '%d/%d' % (CK['passed'], CK['total']), 'views': {'files': ['views/' + v for v in VIEWS], 'kind': 'CPU preview (Blender Cycles), before / after with the same camera, lights, exposure; before = old flat slot stand-ins; NOT game captures',
    'changedFractionOfFrame': {k: v['changedFractionOfFrame'] for k, v in UT['views'].items()}}, 'reused': 'geometry / mechanism / collision / station evidence of staging-p0 and P1-P5 (frozen, not re-run); P7 frozen and untouched',
    'notChecked': ['parent material M_C03_Interior (engineering-owned)', 'native import and MikkTSpace tangents', 'real cabin lighting, Shipping / GPU captures'], 'attempts': 'data/attempts.json (2 of 2 used)',
    'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in SRCF}, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s\t%d\n' % (f, os.path.getsize(os.path.join(BLD, f.replace('/', os.sep)))) for f in files))
files = sorted(files + ['FILELIST.txt'])
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('P8_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
