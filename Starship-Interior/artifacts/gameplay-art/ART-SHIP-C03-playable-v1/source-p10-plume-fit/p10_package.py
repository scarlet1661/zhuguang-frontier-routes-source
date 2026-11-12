# ART-SHIP-C03 candidate-p10-plume-fit (Claude, MAIN473): packaging. No asset is copied: GP008 texture / cone and the Hulls are referenced by path + SHA.
# Usage: python p10_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil
from PIL import Image
ROOT, W, PKG = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
assert os.path.basename(HERE) == 'source-p10-plume-fit' and os.path.basename(os.path.normpath(PKG)) == 'candidate-p10-plume-fit' and os.path.dirname(os.path.normpath(PKG)) == SHIP and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-plume-fit-main473.json'); CSHA = 'c22e1d36cf80f17e606a7fd3a137423206860b0d2e54da00ea49247b17dfecff'; assert sha(CONP) == CSHA, 'the contract changed: read it again'
req = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); top = req[req.index('## MAIN'):req.index('## MAIN', req.index('## MAIN') + 1)]
# top read 2026-11-11 (MAIN473, Codex): "C03双喷口复用GP008尾焰映射 ... 只尺寸/变换建议，不新纹理/粒子/船体 ... plume-fit-main473" - scope as contracted.
# MAIN474 (Codex, cooling release prep) appeared above while packaging; read: "作者继续MAIN473双喷口GP008映射及同包绑定回退，无新派工或重包" - scope unchanged.
assert (top.startswith('## MAIN473') and 'plume-fit-main473' in top) or (top.startswith('## MAIN474') and '作者继续MAIN473双喷口GP008映射' in top), 'the top MAIN section changed: read it again\n' + top[:1400]
for k, want in (('candidate-p7-exterior-material', 'e8c6a4ea0fa2cf99c0f73e234f90a3bb99dad27ab1e2798db67b9988e52678f9'), ('candidate-p8-interior-material', 'a940ab58fe019fe6f80643555c0b21d04bd5ae06a58f6cc21b84492155f6ee5b'), ('candidate-p9-gear-material', '10b9936cf360891feb4b7dc822fb33a91ff96acb1b233920c423c47d9022415d')):
    assert sha(os.path.join(SHIP, k, 'SHA256SUMS.txt')) == want, k + ' must stay frozen'
CK = jl(os.path.join(W, 'check-p10.json')); FIT = jl(os.path.join(W, 'plume-fit.json')); assert CK['passed'] == CK['total'] == 17 and CK['contractSha256'] == CSHA
VIEWS = sorted(os.listdir(os.path.join(W, 'views'))); assert VIEWS == ['C03P10_rear-oblique_full-output_CPU.png', 'C03P10_rear_full-output_CPU.png'] and len(VIEWS) <= 2
for d in ('data', 'reports', 'views', 'source'): os.makedirs(os.path.join(BLD, d))
for f in ('plume-fit.json', 'nozzles.json', 'core-slot.json'): shutil.copyfile(os.path.join(W, f), os.path.join(BLD, 'data', f))
shutil.copyfile(os.path.join(W, 'check-p10.json'), os.path.join(BLD, 'reports', 'check-p10.json'))
for f in VIEWS: assert Image.open(os.path.join(W, 'views', f)).size == (1280, 720); shutil.copyfile(os.path.join(W, 'views', f), os.path.join(BLD, 'views', f))
SRCF = ['p10_fit.py', 'p10_render.py', 'p10_package.py', 'k6_fbxio.py', 'tri_kit.py', 'README-p10.md']
for f in SRCF: shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(HERE, 'README-p10.md'), encoding='utf-8').read().replace('\r\n', '\n'))
CT = jl(CONP)
jd({'package': 'ART-SHIP-C03-playable-v1/candidate-p10-plume-fit', 'task': 'MAIN473: GP008 thrust plume fitted to the two C-03 nozzles - transforms, sizes and fit checks only; backup: nozzle core slot, original binding, rollback',
    'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-SHIP-C03-plume-fit-main473.json', 'sha256': CSHA}, 'sourcesBySha': {os.path.relpath(p, ROOT).replace('\\', '/'): h for p, h in CT['sources'].items()},
    'newAssets': 0, 'copiedFrozenFiles': 0, 'geometryChanged': False, 'fit': {'scale': FIT['scale'], 'sides': FIT['sides'], 'rule': FIT['rule']}, 'markerMismatch': None, 'checks': '%d/%d' % (CK['passed'], CK['total']),
    'views': {'files': ['views/' + v for v in VIEWS], 'kind': 'CPU inspection (Blender Cycles), full output, GP008 additive with FLIGHT-03 tint / intensity; NOT game captures'}, 'attempts': {'used': 1, 'limit': 2},
    'engineering': ['C-03 branch in InitializeDrivePlumes (the installed code needs part_02513 / 02514 and returns early without them)', 'real lighting, output rules, brightness, ship switch, pause, GPU'],
    'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in SRCF}, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s\t%d\n' % (f, os.path.getsize(os.path.join(BLD, f.replace('/', os.sep)))) for f in files))
files = sorted(files + ['FILELIST.txt'])
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('P10_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
