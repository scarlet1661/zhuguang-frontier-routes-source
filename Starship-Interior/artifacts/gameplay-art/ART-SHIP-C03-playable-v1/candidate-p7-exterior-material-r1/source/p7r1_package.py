# ART-SHIP-C03 candidate-p7-exterior-material-r1 (Claude, MAIN481 backup): packaging. Only the two changed maps, the diff and one CPU pair.
# Usage: python p7r1_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil
import numpy as np
from PIL import Image
ROOT, W, PKG = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
assert os.path.basename(HERE) == 'source-p7-exterior-material-r1' and os.path.basename(os.path.normpath(PKG)) == 'candidate-p7-exterior-material-r1' and os.path.dirname(os.path.normpath(PKG)) == SHIP and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-fixtures-main481.json')
req = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); top = req[req.index('## MAIN'):req.index('## MAIN', req.index('## MAIN') + 1)]
assert top.startswith('## MAIN481') and 'fixtures-main481' in top, 'the top MAIN section changed: read it again\n' + top[:1400]    # MAIN481 backup item, read 2026-11-12
P7 = os.path.join(SHIP, 'candidate-p7-exterior-material'); assert sha(os.path.join(P7, 'SHA256SUMS.txt')) == 'e8c6a4ea0fa2cf99c0f73e234f90a3bb99dad27ab1e2798db67b9988e52678f9', 'P7 must stay frozen'
TR = jl(os.path.join(W, 'tex-report.json')); D = TR['diff']; assert D['reproducedFrozenP7'] == {'bcDifferentTexels': 0, 'ormDifferentTexels': 0} and D['onlyWearTexelsChanged'] and D['aoChannelUnchanged']
VIEWS = sorted(os.listdir(os.path.join(W, 'views'))); assert VIEWS == ['C03P7r1_doors_after_CPU.png', 'C03P7r1_doors_before_CPU.png']
for d in ('textures', 'data', 'views', 'source'): os.makedirs(os.path.join(BLD, d))
for f in ('T_C03_Exterior_BC.png', 'T_C03_Exterior_ORM.png'): shutil.copyfile(os.path.join(W, 'textures', f), os.path.join(BLD, 'textures', f))
m = np.load(os.path.join(W, 'changed_mask.npy')); Image.fromarray((m * 255).astype(np.uint8), 'L').save(os.path.join(BLD, 'data', 'changed-texels.png'), optimize=True)
a = np.asarray(Image.open(os.path.join(W, 'views', VIEWS[1])).convert('RGB')).astype(int); b = np.asarray(Image.open(os.path.join(W, 'views', VIEWS[0])).convert('RGB')).astype(int); ch = np.abs(a - b).max(2) > 12; yy, xx = np.nonzero(ch)
for f in VIEWS: shutil.copyfile(os.path.join(W, 'views', f), os.path.join(BLD, 'views', f))
DIFF = {'schema': 'c03-p7r1-diff/1', 'rule': TR['rule'], 'statistics': D, 'screenChange': {'pixelsOver12': int(ch.sum()), 'fractionOfFrame': round(float(ch.mean()), 4), 'boxPx': [int(xx.min()), int(yy.min()), int(xx.max()), int(yy.max())] if len(xx) else None},
        'maps': {f: {'r1': sha(os.path.join(BLD, 'textures', f)), 'p7': sha(os.path.join(P7, 'textures', f))} for f in ('T_C03_Exterior_BC.png', 'T_C03_Exterior_ORM.png')},
        'reusedFromP7Unchanged': {p: sha(os.path.join(P7, p.replace('/', os.sep))) for p in ('textures/T_C03_Exterior_N.png', 'fbx/SM_C03_Hull.fbx', 'fbx/SM_C03_CargoDoor_Fore.fbx', 'fbx/SM_C03_CargoDoor_Aft.fbx', 'data/bindings.json')},
        'install': 'replace the two installed maps T_C03_Exterior_BC / _ORM (BC sRGB BC1, ORM linear Masks as P7 data/bindings.json); normal map, meshes, UV0, instances unchanged', 'rollback': 'put the P7 maps back (SHAs above)'}
jd(DIFF, os.path.join(BLD, 'data', 'diff.json'))
SRCF = ['p7r1_tex.py', 'p7r1_render.py', 'p7r1_package.py', 'k6_fbxio.py', 'README-p7r1.md']
for f in SRCF: shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(HERE, 'README-p7r1.md'), encoding='utf-8').read().replace('\r\n', '\n'))
jd({'package': 'ART-SHIP-C03-playable-v1/candidate-p7-exterior-material-r1', 'task': 'MAIN481 backup: P7 door-edge wear - one 6 cm noise layer, door chips only below 40 cm, hull chips only below Z 40; BC / ORM only',
    'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-SHIP-C03-fixtures-main481.json', 'sha256': sha(CONP)}, 'base': {'package': 'candidate-p7-exterior-material', 'sha256sums': 'e8c6a4ea0fa2cf99c0f73e234f90a3bb99dad27ab1e2798db67b9988e52678f9'},
    'changedFiles': list(DIFF['maps']), 'attempts': {'used': 1, 'limit': 2}, 'views': {'files': ['views/' + v for v in VIEWS], 'kind': 'one same-camera CPU pair, NOT engine pictures'},
    'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in SRCF}, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s\t%d\n' % (f, os.path.getsize(os.path.join(BLD, f.replace('/', os.sep)))) for f in files))
files = sorted(files + ['FILELIST.txt'])
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('P7R1_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
