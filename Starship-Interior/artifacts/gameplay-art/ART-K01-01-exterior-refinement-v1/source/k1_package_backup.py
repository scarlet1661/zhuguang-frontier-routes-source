# ART-K01-01 (Claude, MAIN406 backup): freeze the 4 cowl / aft-seal parts into candidate-engine-joints-p0 (fresh directory only).
# Requires the frozen main candidate-p0 next to it (textures are referenced, not copied), every backup check passed; copies the FBX, data,
# the one rear before / after pair (1080 + 720 downsampled from it) and the source; writes mapping, README, manifest, FILELIST, SHA256SUMS.
# Usage: python k1_package_backup.py <游戏 root> <source dir> <work dir> <backup work dir> <out dir>
import sys, os, json, hashlib, shutil
from PIL import Image
G, SRC, WORK, CAND, OUT = sys.argv[1:6]
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def jl(p): return json.load(open(p, encoding='utf-8'))
AR = os.path.join(G, 'Starship-Unreal-Lab', 'Docs', 'ArtRequests.md')
LINES = open(AR, encoding='utf-8').read().splitlines(); i0 = next(i for i, l in enumerate(LINES) if l.startswith('## MAIN')); top = LINES[i0]
sect = '\n'.join(LINES[i0:next((i for i in range(i0 + 1, len(LINES)) if LINES[i].startswith('## ')), len(LINES))])
assert (top.startswith('## MAIN406 ') and 'K-01' in sect) or ('K01-01' in sect or '红隼' in sect), top
assert not os.path.exists(OUT), 'refusing to overwrite ' + OUT
MAIN = os.path.join(os.path.dirname(OUT), 'candidate-p0'); assert os.path.exists(os.path.join(MAIN, 'SHA256SUMS.txt')), 'main candidate-p0 missing'
CHK = jl(os.path.join(CAND, 'data', 'checks.json')); assert CHK['passed'], [c['name'] for c in CHK['checks'] if not c['ok']]
CJ = jl(os.path.join(CAND, 'data', 'candidate.json')); BL = jl(os.path.join(CAND, 'data', 'build-log.json'))
for k, v in CJ['textures'].items(): assert os.path.exists(os.path.normpath(os.path.join(OUT, v.replace('/', os.sep)))), v
IDX = jl(os.path.join(G, 'Starship-Unreal-Lab/Automation/Evidence/Exterior406/source-index.json')); SI = {p['id']: p for p in IDX['parts']}
os.makedirs(OUT); copied = []
def cp(src, rel):
    dst = os.path.join(OUT, rel.replace('/', os.sep)); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst); copied.append(rel)
for pid, r in sorted(CJ['parts'].items()): cp(os.path.join(CAND, r['fbx']), r['fbx'])
for f in ('candidate.json', 'build-log.json', 'checks.json'): cp(os.path.join(CAND, 'data', f), 'data/' + f)
shots = []
for tag, src in (('before', 'b1before_rear.png'), ('after', 'b1after_rear.png')):
    p = os.path.join(WORK, 'final', src); cp(p, 'renders/1080/rear_%s.png' % tag)
    rel = 'renders/720/rear_%s_720from1080.png' % tag; os.makedirs(os.path.dirname(os.path.join(OUT, rel)), exist_ok=True)
    Image.open(p).convert('RGB').resize((1280, 720), Image.LANCZOS).save(os.path.join(OUT, rel)); copied.append(rel)
    shots += [{'path': 'renders/1080/rear_%s.png' % tag, 'state': tag, 'size': [1920, 1080], 'scene': 'main candidate-p0 + %s backup parts' % ('source' if tag == 'before' else 'candidate')},
              {'path': rel, 'state': tag, 'size': [1280, 720], 'source': 'downsampled from the 1080 frame'}]
for f in ('k1_fbx.py', 'k1_mat.py', 'k1_scene.py', 'k1_views.json', 'k1_build.py', 'k1_check.py', 'k1_params_backup.json', 'k1_package_backup.py', 'k1_README_backup.md'):
    cp(os.path.join(SRC, f), 'source/' + f)
MAP = {'rule': 'source FBX read-only; candidate FBX replaces the static mesh of the same part; rollback = keep the installed uasset bytes', 'texturesFrom': '../candidate-p0 (same material MI_K01Ext)', 'parts': {}}
for pid, r in sorted(CJ['parts'].items()):
    s = SI[pid]; b = BL['parts'][pid]
    MAP['parts'][pid] = {'name': s['name'], 'sourcePath': s['sourcePath'], 'source': {'fbx': s['sourceFbx'], 'node': s['fbxNode'], 'triangles': s['triangles'], 'slots': s['slotNames']},
                         'candidate': {'fbx': r['fbx'], 'sha256': sha(os.path.join(OUT, r['fbx'])), 'triangles': b['tris'], 'material': {k: 'MI_K01Ext' for k in s['slotNames']},
                                       'swatches': BL['swatchUse'][pid]}, 'rollback': {'nativeAsset': s['nativeAsset'], 'objectPath': s['nativeObjectPath']},
                         'geometry': {'widenedStripVertices': b['widen'].get('moved', 0), 'chamferedEdges': b['chamfered'], 'chamferSkipped': b['skipped']}}
json.dump(MAP, open(os.path.join(OUT, 'data', 'mapping.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); copied.append('data/mapping.json')
readme = open(os.path.join(SRC, 'k1_README_backup.md'), encoding='utf-8').read()
for k, v in (('{{TRIS}}', '{:,}'.format(CHK['triangles'])), ('{{CHECKS}}', str(len(CHK['checks'])))):
    assert k in readme, k; readme = readme.replace(k, v)
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8', newline='\n').write(readme); copied.append('README.md')
files = [{'path': rel, 'sha256': sha(os.path.join(OUT, rel)), 'bytes': os.path.getsize(os.path.join(OUT, rel))} for rel in sorted(copied)]
MAN = {'id': 'ART-K01-01-exterior-refinement-v1', 'candidate': 'candidate-engine-joints-p0', 'task': 'MAIN406 backup', 'author': 'Claude', 'artRequestsTop': top,
       'requires': {'path': '../candidate-p0', 'sha256sums': sha(os.path.join(MAIN, 'SHA256SUMS.txt'))}, 'parts': sorted(CJ['parts']),
       'triangles': {'source': 2096, 'candidate': CHK['triangles'], 'max': 3500}, 'checks': {'total': len(CHK['checks']), 'failed': 0}, 'renders': shots,
       'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'gpuUsed': False, 'newTextures': False, 'outlineGrowthCm': 0.0},
       'stopped': 'visible geometric closure not possible inside the boundaries (narrow cowl faces, interface-only aft seals); material continuity delivered', 'files': files}
json.dump(MAN, open(os.path.join(OUT, 'manifest.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
allf = sorted(copied + ['manifest.json'])
open(os.path.join(OUT, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(sorted(allf + ['FILELIST.txt', 'SHA256SUMS.txt'])) + '\n')
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, r)), r) for r in allf + ['FILELIST.txt']))
print('K1_PACKAGE_BACKUP', OUT, 'files', len(allf) + 2, 'tris', CHK['triangles'], 'checks', len(CHK['checks']), 'sums', sha(os.path.join(OUT, 'SHA256SUMS.txt'))[:8])
