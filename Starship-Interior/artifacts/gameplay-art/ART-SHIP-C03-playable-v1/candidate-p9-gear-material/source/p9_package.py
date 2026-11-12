# ART-SHIP-C03 candidate-p9-gear-material (Claude, MAIN472): packaging. Builds <package>.building, verifies, renames. Refuses to overwrite.
# Usage: python p9_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil
from PIL import Image
ROOT, W, PKG = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
assert os.path.basename(HERE) == 'source-p9-gear-material' and os.path.basename(os.path.normpath(PKG)) == 'candidate-p9-gear-material' and os.path.dirname(os.path.normpath(PKG)) == SHIP and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-gear-material-main472.json'); CSHA = 'bd81f5f778c6a05fafac2d4b21df971958f278ece69cdf185ce7be4605865721'; assert sha(CONP) == CSHA, 'the contract changed: read it again'
req = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); top = req[req.index('## MAIN'):req.index('## MAIN', req.index('## MAIN') + 1)]
# top read 2026-11-11 (MAIN472, Codex): "仅P1三条腿Outer/Inner/Pad九件 ... 无正常视距收益则停止 ... 另建p9源/候选目录，P7/P8冻结" - scope as contracted.
assert top.startswith('## MAIN472') and 'gear-material-main472' in top, 'the top MAIN section changed: read it again\n' + top[:1400]
for k, want in (('candidate-p7-exterior-material', 'e8c6a4ea0fa2cf99c0f73e234f90a3bb99dad27ab1e2798db67b9988e52678f9'), ('candidate-p8-interior-material', 'a940ab58fe019fe6f80643555c0b21d04bd5ae06a58f6cc21b84492155f6ee5b')): assert sha(os.path.join(SHIP, k, 'SHA256SUMS.txt')) == want, k + ' must stay frozen'
CK = jl(os.path.join(W, 'reports', 'check-p9.json')); FR = jl(os.path.join(W, 'fbx-report.json')); BI = jl(os.path.join(W, 'data', 'bindings.json')); MEM = jl(os.path.join(W, 'data', 'memory.json')); UT = jl(os.path.join(W, 'reports', 'uv-texture-p9.json'))
assert CK['passed'] == CK['total'] == 26 and CK['contractSha256'] == CSHA and CK['verdict']['installRecommendation'] is False
for m, r in FR.items(): assert sha(os.path.join(W, 'fbx', m + '.fbx')) == r['sha256'], m
for t in BI['textures'].values(): assert sha(os.path.join(W, t['file'].replace('/', os.sep))) == t['sha256'], t['file']
VIEWS = sorted(os.listdir(os.path.join(W, 'views'))); assert VIEWS == sorted('C03P9_%s_%s.png' % (v, s) for v in ('whole-ship-landed', 'main-gear-mid') for s in ('before', 'after'))
for d in ('fbx', 'textures', 'blend', 'data', 'reports', 'views', 'source'): os.makedirs(os.path.join(BLD, d))
for m in FR: shutil.copyfile(os.path.join(W, 'fbx', m + '.fbx'), os.path.join(BLD, 'fbx', m + '.fbx'))
for t in BI['textures'].values(): shutil.copyfile(os.path.join(W, t['file'].replace('/', os.sep)), os.path.join(BLD, t['file'].replace('/', os.sep)))
shutil.copyfile(os.path.join(W, 'C03_p9_uv.blend'), os.path.join(BLD, 'blend', 'C03_p9_uv.blend')); shutil.copyfile(os.path.join(W, 'blend', 'C03_p9_gear_material.blend'), os.path.join(BLD, 'blend', 'C03_p9_gear_material.blend'))
for f in ('bindings.json', 'material-boundary.json', 'hidden-regions.json', 'rollback.json', 'memory.json', 'verdict.json'): shutil.copyfile(os.path.join(W, 'data', f), os.path.join(BLD, 'data', f))
for f in ('check-p9.json', 'uv-texture-p9.json'): shutil.copyfile(os.path.join(W, 'reports', f), os.path.join(BLD, 'reports', f))
for f in VIEWS: assert Image.open(os.path.join(W, 'views', f)).size == (1280, 720); shutil.copyfile(os.path.join(W, 'views', f), os.path.join(BLD, 'views', f))
SRCF = ['p9_common.py', 'p9_uv.py', 'p9_tex.py', 'p9_fbx.py', 'p9_render.py', 'p9_check.py', 'p9_package.py', 'k6_fbxio.py', 'fbx_raw.py', 'README-p9.md']
for f in SRCF: shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(HERE, 'README-p9.md'), encoding='utf-8').read().replace('\r\n', '\n'))
jd({'package': 'ART-SHIP-C03-playable-v1/candidate-p9-gear-material', 'task': 'MAIN472: first landing-gear material (Outer / Inner / Pad of the three legs); STOPPED after attempt 1: no gain at the ordinary whole-ship distance, no install recommendation',
    'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-SHIP-C03-gear-material-main472.json', 'sha256': CSHA}, 'verdict': CK['verdict'], 'installRecommendation': False,
    'fbx': {m: {'sha256': r['sha256'], 'source': r['source'], 'sourceSha256': r['sourceSha256'], 'changedProperties': r['changedProperties'], 'unchangedNodes': r['unchangedNodes']} for m, r in FR.items()},
    'textures': {k: {'file': v['file'], 'sha256': v['sha256'], 'sRGB': v['sRGB'], 'compression': v['compression']} for k, v in BI['textures'].items()}, 'normalMap': None, 'privateInstances': list(BI['instances']),
    'estimatedGpuMemoryMiB': MEM['estimatedWithFullMipsMiB'], 'upperBoundMiB': MEM['upperBoundMiB_BC7_ORM'], 'uv0': UT['uv'], 'checks': '%d/%d' % (CK['passed'], CK['total']),
    'views': {'files': ['views/' + v for v in VIEWS], 'kind': 'CPU preview (Blender Cycles), landed, doors posed open (m1 t 0.00), same lights / exposure as P7; before = old flat slot stand-ins; NOT game captures', 'change': UT['views']},
    'attempts': {'used': 1, 'limit': 2, 'why no second': 'only brightness or larger wear would add whole-ship contrast; both excluded'}, 'reused': 'geometry / mechanism / collision evidence of P1 / P1-r1 (frozen); P7 / P8 frozen',
    'notChecked': ['native import', 'parent material (engineering-owned)', 'Shipping / GPU captures'], 'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in SRCF}, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s\t%d\n' % (f, os.path.getsize(os.path.join(BLD, f.replace('/', os.sep)))) for f in files))
files = sorted(files + ['FILELIST.txt'])
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('P9_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
