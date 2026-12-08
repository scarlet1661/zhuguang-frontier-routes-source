# ART-K01-01 (Claude, MAIN406 backup): freeze the 4 cowl / aft-seal parts with their same-package assembly mapping into a fresh directory.
# Requires the frozen main candidate-p0 next to it (textures, material and swatches are referenced, not copied), every backup check and every
# assembly check passed; copies the FBX, data, the one rear before / after pair (1080 + 720 downsampled from it), the flat part mask and the source;
# writes mapping, rear coverage, README, manifest, FILELIST, SHA256SUMS.
# Usage: python k1_package_backup.py <游戏 root> <source dir> <backup build dir> <out dir> <before png> <after png> <part mask png> <mask log json>
import sys, os, json, hashlib, shutil
import numpy as np
from PIL import Image
G, SRC, CAND, OUT, BEFORE, AFTER, MASK, MASKLOG = sys.argv[1:9]
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def jl(p): return json.load(open(p, encoding='utf-8'))
AR = os.path.join(G, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md')
LINES = open(AR, encoding='utf-8').read().splitlines(); i0 = next(i for i, l in enumerate(LINES) if l.startswith('## MAIN')); top = LINES[i0]
sect = '\n'.join(LINES[i0:next((i for i in range(i0 + 1, len(LINES)) if LINES[i].startswith('## ')), len(LINES))])
assert ('K-01' in sect or 'K01' in sect or '红隼' in sect), top
assert not os.path.exists(OUT), 'refusing to overwrite ' + OUT
NAME = os.path.basename(os.path.normpath(OUT)); PARENT = os.path.dirname(os.path.normpath(OUT))
MAIN = os.path.join(PARENT, 'candidate-p0'); P0 = os.path.join(PARENT, 'candidate-engine-joints-p0')
for d in (MAIN, P0): assert os.path.exists(os.path.join(d, 'SHA256SUMS.txt')), d + ' missing'
CHK = jl(os.path.join(CAND, 'data', 'checks.json')); assert CHK['passed'], [c['name'] for c in CHK['checks'] if not c['ok']]
ASM = jl(os.path.join(CAND, 'data', 'assembly.json')); assert ASM['passed'], [k for k, v in ASM['checks'].items() if not v]
assert ASM['requires'] == {'path': '../candidate-p0', 'sha256sums': sha(os.path.join(MAIN, 'SHA256SUMS.txt'))}, ASM['requires']
CJ = jl(os.path.join(CAND, 'data', 'candidate.json')); BL = jl(os.path.join(CAND, 'data', 'build-log.json'))
for k, v in CJ['textures'].items(): assert os.path.exists(os.path.normpath(os.path.join(OUT, v.replace('/', os.sep)))), v
os.makedirs(OUT); copied = []
def cp(src, rel):
    dst = os.path.join(OUT, rel.replace('/', os.sep)); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst); copied.append(rel)
for pid, r in sorted(CJ['parts'].items()):
    cp(os.path.join(CAND, r['fbx']), r['fbx']); assert sha(os.path.join(OUT, r['fbx'])) == ASM['parts'][pid]['sha256'], pid
for f in ('candidate.json', 'build-log.json', 'checks.json', 'assembly.json'): cp(os.path.join(CAND, 'data', f), 'data/' + f)
# ---------------------------------------------------------------- the one same-camera pair, 720 downsampled from it, and the part mask
shots = []
for tag, src, scene in (('before', BEFORE, 'main candidate-p0 + the installed backup parts (source FBX, M_Industrial)'), ('after', AFTER, 'main candidate-p0 + this package')):
    cp(src, 'renders/1080/rear_%s.png' % tag); rel = 'renders/720/rear_%s_720from1080.png' % tag
    os.makedirs(os.path.dirname(os.path.join(OUT, rel)), exist_ok=True); Image.open(src).convert('RGB').resize((1280, 720), Image.LANCZOS).save(os.path.join(OUT, rel)); copied.append(rel)
    shots += [{'path': 'renders/1080/rear_%s.png' % tag, 'state': tag, 'size': [1920, 1080], 'scene': scene}, {'path': rel, 'state': tag, 'size': [1280, 720], 'source': 'downsampled from the 1080 frame'}]
cp(MASK, 'data/rear-partmask.png')
F = [np.asarray(Image.open(os.path.join(OUT, 'renders/1080/rear_%s.png' % t)).convert('RGB')).astype(np.int16) for t in ('before', 'after')]
M = np.asarray(Image.open(MASK).convert('RGB')).astype(np.int16); d = np.abs(F[0] - F[1]).max(axis=2)
def srgb(c): return 255 * (12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055)
COV = {'frame': [1920, 1080], 'view': 'rear (k1_views.json)', 'mask': 'data/rear-partmask.png: 1 sample, flat emission per MAIN406 part, everything else held out',
       'changedMeans': 'max channel difference between renders/1080/rear_before.png and rear_after.png above 12 of 255, inside the part mask grown by 1 px',
       'parts': {}}
for pid, c in sorted(jl(MASKLOG)['maskColours'].items()):
    m = np.abs(M - np.array([round(srgb(v)) for v in c], np.int16)).max(axis=2) <= 24; g = m.copy()
    g[1:, :] |= m[:-1, :]; g[:-1, :] |= m[1:, :]; g[:, 1:] |= m[:, :-1]; g[:, :-1] |= m[:, 1:]
    COV['parts'][pid] = {'maskColourLinear': c, 'phase': ASM['parts'][pid]['phase'], 'pixels': int(m.sum()), 'share': round(float(m.mean()), 5),
                         'changedPixels': int((g & (d > 12)).sum()), 'meanAbsChange8bit': round(float(d[m].mean()), 2) if m.any() else None}
COV['backupShare'] = round(sum(COV['parts'][p]['share'] for p in CJ['parts']), 4)
json.dump(COV, open(os.path.join(OUT, 'data', 'rear-coverage.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); copied.append('data/rear-coverage.json')
for f in ('k1_fbx.py', 'k1_mat.py', 'k1_scene.py', 'k1_views.json', 'k1_build.py', 'k1_check.py', 'k1_assembly.py', 'k1_params_backup.json', 'k1_package_backup.py', 'k1_README_backup.md'):
    cp(os.path.join(SRC, f), 'source/' + f)
# ---------------------------------------------------------------- slot mapping per backup part (p0 layout, plus the p0 identity)
MAP = {'rule': ASM['rule'], 'texturesFrom': '../candidate-p0 (same material MI_K01Ext)', 'assembly': 'data/assembly.json', 'parts': {}}
for pid in sorted(CJ['parts']):
    a = ASM['parts'][pid]
    MAP['parts'][pid] = {'name': a['name'], 'sourcePath': a['source']['sourcePath'], 'source': {'fbx': a['source']['fbx'], 'node': a['source']['node'], 'triangles': a['triangles']['source'],
                         'slots': list(a['slots'])}, 'candidate': {'fbx': a['fbx'], 'sha256': a['sha256'], 'triangles': a['triangles']['candidate'], 'material': a['slots'],
                         'swatchFacesBySlot': a['swatchFacesBySlot']}, 'rollback': {k: a['rollback'][k] for k in ('nativeAsset', 'objectPath', 'sha256', 'bytes')},
                         'p0': a['p0'], 'geometry': a['geometry']}
json.dump(MAP, open(os.path.join(OUT, 'data', 'mapping.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); copied.append('data/mapping.json')
# ---------------------------------------------------------------- README with the measured numbers filled in
cov = COV['parts']; sm = BL['swatchMapping']; seams = ASM['seams']
def nb(pid, key): return next(r for q, r in seams[pid]['neighbours'].items() if r['name'].startswith(key))
VAL = {'{{TRIS}}': '{:,}'.format(CHK['triangles']), '{{CHECKS}}': str(len(CHK['checks'])), '{{ACHECKS}}': str(len(ASM['checks'])),
       '{{SHARE}}': '%.1f' % (100 * COV['backupShare']), '{{TEXM}}': '%.2f' % sm['texelsPerMetre'], '{{HALF}}': '%.2f' % sm['largestFaceHalfExtentM'],
       '{{MOVED}}': str(BL['parts']['part_02478']['widen']['moved']), '{{CHAMF}}': str(BL['parts']['part_02478']['chamfered']),
       '{{C78}}': '{:,}'.format(cov['part_02478']['changedPixels']), '{{C79}}': '{:,}'.format(cov['part_02479']['changedPixels']),
       '{{C09}}': '{:,}'.format(cov['part_02509']['changedPixels']), '{{C10}}': '{:,}'.format(cov['part_02510']['changedPixels']),
       '{{P78}}': '{:,}'.format(cov['part_02478']['pixels']), '{{P79}}': '{:,}'.format(cov['part_02479']['pixels']),
       '{{M78}}': '%.1f' % cov['part_02478']['meanAbsChange8bit'], '{{M79}}': '%.1f' % cov['part_02479']['meanAbsChange8bit'],
       '{{CP78}}': str(seams['part_02478']['contactPositions']['source']), '{{CP09}}': str(seams['part_02509']['contactPositions']['source']),
       '{{RING}}': str(nb('part_02478', 'Hull_CowlExitRing')['positionsWithin2cm']['source']), '{{HULL}}': str(nb('part_02478', 'Hull_Main')['positionsWithin2cm']['source']),
       '{{SHLD}}': str(nb('part_02478', 'Hull_PowerShoulder')['positionsWithin2cm']['source']),
       '{{GROW}}': '%.3f' % max([r['maxGapGrowthCm'] or 0 for s in seams.values() for r in s['neighbours'].values()] +
                                [r['otherSide']['maxGapGrowthCm'] or 0 for s in seams.values() for r in s['neighbours'].values() if 'otherSide' in r]),
       '{{SEAL78}}': str(seams['part_02478']['sealFaces']), '{{SEAL79}}': str(seams['part_02479']['sealFaces'])}
readme = open(os.path.join(SRC, 'k1_README_backup.md'), encoding='utf-8').read()
for k, v in VAL.items(): assert k in readme, k; readme = readme.replace(k, v)
assert '{{' not in readme, readme[readme.index('{{'):readme.index('{{') + 20]
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8', newline='\n').write(readme); copied.append('README.md')
files = [{'path': rel, 'sha256': sha(os.path.join(OUT, rel)), 'bytes': os.path.getsize(os.path.join(OUT, rel))} for rel in sorted(copied)]
MAN = {'id': 'ART-K01-01-exterior-refinement-v1', 'candidate': NAME, 'task': 'MAIN406 backup: 4 engine cowls / aft seals + same-package assembly mapping', 'author': 'Claude',
       'artRequestsTop': top, 'requires': ASM['requires'],
       'relatesTo': {'path': '../candidate-engine-joints-p0', 'sha256sums': sha(os.path.join(P0, 'SHA256SUMS.txt')), 'relation': 'same material and swatches; p0 keeps the source cowl geometry'},
       'parts': sorted(CJ['parts']), 'triangles': {'source': ASM['triangles']['backup']['source'], 'candidate': CHK['triangles'], 'max': 3500},
       'checks': {'build': len(CHK['checks']), 'assembly': len(ASM['checks']), 'failed': 0}, 'renders': shots,
       'attempts': {'b1': 'material continuity only (= candidate-engine-joints-p0)', 'b2': 'cowl edge strips widened inside the source surface + eased free edges (this package)'},
       'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'gpuUsed': False, 'newTextures': False, 'newModels': False, 'lod': False, 'outlineGrowthCm': 0.0},
       'files': files}
json.dump(MAN, open(os.path.join(OUT, 'manifest.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
allf = sorted(copied + ['manifest.json'])
open(os.path.join(OUT, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(sorted(allf + ['FILELIST.txt', 'SHA256SUMS.txt'])) + '\n')
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, r)), r) for r in allf + ['FILELIST.txt']))
print('K1_PACKAGE_BACKUP', OUT, 'files', len(allf) + 2, 'tris', CHK['triangles'], 'checks', len(CHK['checks']), '+', len(ASM['checks']), 'sums', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
