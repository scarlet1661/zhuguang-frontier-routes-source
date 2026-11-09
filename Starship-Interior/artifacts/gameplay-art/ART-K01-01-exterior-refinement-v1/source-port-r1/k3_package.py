# ART-K01-01 port section r1 (Claude, MAIN409 / MAIN410): freeze the integrable increment candidate-port-section-p0r1 (fresh directory only).
# Holds only what changed (part_02487 FBX) plus the editable repair source, the per-corner scope, checks, the normal-distance measurement and one
# local before / after CPU image; everything unchanged is referenced from ../candidate-port-section-p0 by path + SHA in data/reuse.json.
# Usage: python k3_package.py <游戏 root> <source dir> <r1 build dir> <r1 render dir> <p0 render dir> <out dir>
import sys, os, json, hashlib, shutil
import numpy as np
from PIL import Image
G, SRC, BUILD, REN, P0REN, OUT = sys.argv[1:7]
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def jl(p): return json.load(open(p, encoding='utf-8'))
LAB = os.path.join(G, 'Starship-Unreal-Lab')
LINES = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read().splitlines(); i0 = next(i for i, l in enumerate(LINES) if l.startswith('## MAIN')); top = LINES[i0]
sect = '\n'.join(LINES[i0:next((i for i in range(i0 + 1, len(LINES)) if LINES[i].startswith('## ')), len(LINES))])
assert 'p0r1' in sect or 'E409-01' in sect, top
assert os.path.basename(os.path.normpath(OUT)) == 'candidate-port-section-p0r1' and not os.path.exists(OUT), OUT
P0 = os.path.join(os.path.dirname(os.path.normpath(OUT)), 'candidate-port-section-p0'); P0SUMS = sha(os.path.join(P0, 'SHA256SUMS.txt'))
LISTED = {}
for line in open(os.path.join(P0, 'SHA256SUMS.txt'), encoding='utf-8'):
    if line.strip(): h, rel = line.rstrip('\n').split('  ', 1); LISTED[rel] = h
CHK = jl(os.path.join(BUILD, 'data', 'checks.json')); assert CHK['passed'], [c['name'] for c in CHK['checks'] if not c['ok']]
FS = jl(os.path.join(BUILD, 'data', 'fix-scope.json')); pid = FS['part']
P0C = jl(os.path.join(P0, 'data', 'candidate.json')); P0R = jl(os.path.join(P0, 'data', 'replacement.json'))
os.makedirs(OUT); copied = []
def cp(src, rel):
    dst = os.path.join(OUT, rel.replace('/', os.sep)); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst); copied.append(rel)
cp(os.path.join(BUILD, 'fbx', pid + '.fbx'), 'fbx/%s.fbx' % pid)
for k in ('fix-scope.json', 'checks.json'): cp(os.path.join(BUILD, 'data', k), 'data/' + k)
cp(os.path.join(REN, 'corner_p0_vs_r1.png'), 'renders/local/corner_p0_vs_r1.png')
# ---------------------------------------------------------------- reuse: every unchanged file of p0 by path + SHA (verified against p0's SHA256SUMS)
REUSE = {'base': {'path': '../candidate-port-section-p0', 'sha256sums': P0SUMS}, 'files': {}}
for rel in ('fbx/part_02484.fbx', 'fbx/part_02478.fbx', 'textures/T_K01Port_BC.png', 'textures/T_K01Port_ORM.png', 'textures/ao_bake.png', 'data/materials.json',
            'data/replacement.json', 'data/changed-faces.json'):
    h = sha(os.path.join(P0, rel.replace('/', os.sep))); assert LISTED.get(rel) == h, rel
    REUSE['files'][rel] = {'path': '../candidate-port-section-p0/' + rel, 'sha256': h, 'bytes': os.path.getsize(os.path.join(P0, rel.replace('/', os.sep)))}
REUSE['replaced'] = {'fbx/%s.fbx' % pid: {'previous': {'path': '../candidate-port-section-p0/fbx/%s.fbx' % pid, 'sha256': LISTED['fbx/%s.fbx' % pid]},
                                          'now': {'path': 'fbx/%s.fbx' % pid, 'sha256': sha(os.path.join(OUT, 'fbx', pid + '.fbx'))},
                                          'target': P0R['parts'][pid]['target'], 'slots': P0R['parts'][pid]['slots'], 'rollback': P0R['parts'][pid]['rollback']}}
na = os.path.join(G, P0R['parts'][pid]['target']['uasset'].replace('/', os.sep)); assert sha(na) == P0R['parts'][pid]['target']['installedSha256'], 'installed asset changed'
json.dump(REUSE, open(os.path.join(OUT, 'data', 'reuse.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); copied.append('data/reuse.json')
CJ = {'attempt': 'p0r1', 'base': '../candidate-port-section-p0', 'increment': 'only part_02487 changes; the other parts, textures and material come from the base by path + SHA (data/reuse.json)',
      'parts': {pid: {'fbx': 'fbx/%s.fbx' % pid, 'slotMaterials': P0C['parts'][pid]['slotMaterials']}},
      'reusedParts': {q: {'fbx': '../candidate-port-section-p0/' + r['fbx'], 'slotMaterials': r['slotMaterials']} for q, r in P0C['parts'].items() if q != pid},
      'textures': {k: '../candidate-port-section-p0/' + v for k, v in P0C['textures'].items()}, 'materials': P0C['materials']}
json.dump(CJ, open(os.path.join(OUT, 'data', 'candidate.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); copied.append('data/candidate.json')
# ---------------------------------------------------------------- normal-distance measurement at the capture camera (CPU frames, not delivered)
box = (1094, 497, 1183, 532); M = {}
frames = {'source': os.path.join(P0REN, 'before_gpuOblique.png'), 'p0': os.path.join(P0REN, 'after_gpuOblique.png'), 'p0r1': os.path.join(REN, 'r1_gpuOblique.png')}
for k, p in frames.items():
    c = np.asarray(Image.open(p).convert('RGB').crop(box)).astype(float).mean(2); M[k] = {'lumaStd': round(float(c.std()), 2), 'meanVerticalStep': round(float(np.abs(np.diff(c, axis=0)).mean()), 2)}
A_ = np.asarray(Image.open(frames['p0']).convert('RGB')).astype(np.int16); B_ = np.asarray(Image.open(frames['p0r1']).convert('RGB')).astype(np.int16); d = np.abs(A_ - B_).max(2); ys, xs = np.nonzero(d > 6)
ND = {'camera': 'gpuOblique (MAIN406/409 capture camera X=1100 Y=-2200 Z=850 P-15.98 Y117.91 FOV76), 1920x1080, CPU Cycles 64 samples, same lights as p0',
      'locatorBox1080': list(box), 'box': M, 'p0ToP0r1WholeFrame': {'pixelsOver6': int((d > 6).sum()), 'bbox': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None},
      'note': 'meanVerticalStep = mean absolute luma step between neighbouring rows inside the box (the streak rows); frames are author CPU images, not captures'}
json.dump(ND, open(os.path.join(OUT, 'data', 'normal-distance.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); copied.append('data/normal-distance.json')
for f in ('k3_fix.py', 'k3_fix.json', 'k3_check.py', 'k3_package.py', 'k3_README.md', 'k1_fbx.py', 'k1_mat.py', 'k2_scene.py', 'k2_views.json'): cp(os.path.join(SRC, f), 'source/' + f)
# ---------------------------------------------------------------- README with the numbers
fx = jl(os.path.join(SRC, 'k3_fix.json')); ca = CHK['cornersAgainstFace']
VAL = {'{{FACES}}': str(CHK['facesChanged']), '{{CORNERS}}': str(CHK['cornersRestored']), '{{ZONE}}': '%d…%d / %d…%d / %d…%d' % tuple(v for pair in zip(fx['zoneMinUeCm'], fx['zoneMaxUeCm']) for v in pair),
       '{{ZONEF}}': str(FS['zoneFaces']), '{{IDENT}}': str(FS['identicalToSource']), '{{SPLIT}}': str(FS['zoneFaces'] - FS['identicalToSource']), '{{AGAINST}}': str(ca['r1']), '{{SRCAGAINST}}': str(ca['source']),
       '{{S0}}': '%.2f' % M['source']['meanVerticalStep'], '{{S1}}': '%.2f' % M['p0']['meanVerticalStep'], '{{S2}}': '%.2f' % M['p0r1']['meanVerticalStep'],
       '{{PX}}': str(ND['p0ToP0r1WholeFrame']['pixelsOver6']), '{{CHECKS}}': str(len(CHK['checks'])), '{{OLDSHA}}': LISTED['fbx/%s.fbx' % pid][:8], '{{NEWSHA}}': REUSE['replaced']['fbx/%s.fbx' % pid]['now']['sha256'][:8],
       '{{INSTALLED}}': P0R['parts'][pid]['target']['installedSha256'][:8], '{{P0SUMS}}': P0SUMS[:8]}
readme = open(os.path.join(SRC, 'k3_README.md'), encoding='utf-8').read()
for k, v in VAL.items(): assert k in readme, k; readme = readme.replace(k, v)
assert '{{' not in readme
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8', newline='\n').write(readme); copied.append('README.md')
files = [{'path': rel, 'sha256': sha(os.path.join(OUT, rel)), 'bytes': os.path.getsize(os.path.join(OUT, rel))} for rel in sorted(copied)]
MAN = {'id': 'ART-K01-01-port-section', 'candidate': 'candidate-port-section-p0r1', 'task': 'MAIN409 E409-01 / MAIN410: local normal repair of part_02487', 'author': 'Claude',
       'artRequestsTop': top, 'base': REUSE['base'], 'changedParts': [pid], 'reusedFromBase': sorted(REUSE['files']), 'checks': {'total': len(CHK['checks']), 'failed': 0},
       'normalDistance': ND, 'renders': [{'path': 'renders/local/corner_p0_vs_r1.png', 'what': 'one local CPU image: top p0, bottom p0r1, capture camera position with a long lens on the corner'}],
       'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'gpuUsed': False, 'texturesChanged': False, 'geometryChanged': False}, 'files': files}
json.dump(MAN, open(os.path.join(OUT, 'manifest.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
allf = sorted(copied + ['manifest.json'])
open(os.path.join(OUT, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(sorted(allf + ['FILELIST.txt', 'SHA256SUMS.txt'])) + '\n')
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, r)), r) for r in allf + ['FILELIST.txt']))
print('K3_PACKAGE', OUT, 'files', len(allf) + 2, 'sums', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
