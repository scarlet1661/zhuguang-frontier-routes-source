# ART-K01-01 (Claude, MAIN406): freeze the main candidate into candidate-p0 (fresh directory only).
# Asserts the ArtRequests top still assigns this work and every check passed; copies the changed FBX, the shared textures, data, the fixed-camera
# before / after frames (1080 + 720 downsampled from them, named as such), the c1 attempt evidence and the editable source; writes the
# source -> candidate -> rollback mapping, README.md, manifest.json, FILELIST.txt, SHA256SUMS.txt.
# Usage: python k1_package.py <游戏 root> <source dir> <work dir> <candidate work dir> <out dir>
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
CHK = jl(os.path.join(CAND, 'data', 'checks.json')); assert CHK['passed'], [c['name'] for c in CHK['checks'] if not c['ok']]
CJ = jl(os.path.join(CAND, 'data', 'candidate.json')); BL = jl(os.path.join(CAND, 'data', 'build-log.json'))
IDX = jl(os.path.join(G, 'Starship-Unreal-Lab/Automation/Evidence/Exterior406/source-index.json')); SI = {p['id']: p for p in IDX['parts']}
CON = 'Starship-Unreal-Lab/Docs/ArtContracts/ART-K01-01-exterior-main406.json'
os.makedirs(OUT); copied = []
def cp(src, rel):
    dst = os.path.join(OUT, rel.replace('/', os.sep)); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst); copied.append(rel)
for pid, r in sorted(CJ['parts'].items()): cp(os.path.join(CAND, r['fbx']), r['fbx'])
for f in ('T_K01Ext_BC.png', 'T_K01Ext_ORM.png', 'ao_bake.png'): cp(os.path.join(CAND, 'textures', f), 'textures/' + f)
for f in ('candidate.json', 'materials.json', 'build-log.json', 'checks.json'): cp(os.path.join(CAND, 'data', f), 'data/' + f)
cp(os.path.join(WORK, 'data', 'analysis.json'), 'data/analysis.json'); cp(os.path.join(WORK, 'roundtrip', 'roundtrip-check.json'), 'data/roundtrip-check.json')
shots = []
for tag in ('before', 'after'):
    for v in ('oblique', 'rear'):
        src = os.path.join(WORK, 'final', 'final_%s_%s.png' % (tag, v)); cp(src, 'renders/1080/%s_%s.png' % (tag, v))
        im = Image.open(src).convert('RGB').resize((1280, 720), Image.LANCZOS); rel = 'renders/720/%s_%s_720from1080.png' % (tag, v)
        os.makedirs(os.path.dirname(os.path.join(OUT, rel)), exist_ok=True); im.save(os.path.join(OUT, rel)); copied.append(rel)
        shots += [{'path': 'renders/1080/%s_%s.png' % (tag, v), 'view': v, 'state': tag, 'size': [1920, 1080], 'source': 'CPU Cycles, 64 samples'},
                  {'path': rel, 'view': v, 'state': tag, 'size': [1280, 720], 'source': 'downsampled from the 1080 frame (not a separate render)'}]
    cp(os.path.join(WORK, 'final', 'final_%s-log.json' % tag), 'renders/final_%s-log.json' % tag)
for src, rel in (('test_oblique.png', 'renders/attempts/source_oblique_960.png'), ('test_rear.png', 'renders/attempts/source_rear_960.png'),
                 ('c1_oblique.png', 'renders/attempts/c1_oblique_960.png'), ('c1_rear.png', 'renders/attempts/c1_rear_960.png')): cp(os.path.join(WORK, 'renders', src), rel)
for f in ('k1_fbx.py', 'k1_mat.py', 'k1_scene.py', 'k1_views.json', 'k1_analyse.py', 'k1_roundtrip.py', 'k1_build.py', 'k1_params.json', 'k1_look.json', 'k1_tex.py',
          'k1_check.py', 'k1_package.py', 'k1_README.md'): cp(os.path.join(SRC, f), 'source/' + f)
MAP = {'rule': 'source FBX / raw mesh read-only; candidate FBX replaces the static mesh of the same part; rollback = keep the installed uasset bytes (not rebuilt from the old FBX)', 'parts': {}}
for pid, r in sorted(CJ['parts'].items()):
    s = SI[pid]; b = BL['parts'][pid]
    MAP['parts'][pid] = {'name': s['name'], 'sourcePath': s['sourcePath'], 'source': {'fbx': s['sourceFbx'], 'node': s['fbxNode'], 'rawMesh': s['rawMesh'], 'triangles': s['triangles'], 'slots': s['slotNames'],
                         'originUeCm': s['originUeCm']}, 'candidate': {'fbx': r['fbx'], 'sha256': sha(os.path.join(OUT, r['fbx'])), 'triangles': b['tris'], 'slots': s['slotNames'],
                         'material': {k: 'MI_K01Ext' for k in s['slotNames']}}, 'rollback': {'nativeAsset': s['nativeAsset'], 'objectPath': s['nativeObjectPath'], 'note': s['rollback']},
                         'changes': {'widenedStripVertices': b['widen'].get('moved', 0), 'seamEdges': b['groove']['edges'], 'railInsertEdges': b['insert']['grooveEdges'], 'chamferedEdges': b['chamfered']}}
json.dump(MAP, open(os.path.join(OUT, 'data', 'mapping.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); copied.append('data/mapping.json')
P = BL['parts']; readme = open(os.path.join(SRC, 'k1_README.md'), encoding='utf-8').read()
for k, v in (('{{TRIS}}', '{:,}'.format(CHK['triangles'])), ('{{CHECKS}}', str(len(CHK['checks']))), ('{{WIDENED_HULL}}', str(P['part_02484']['widen']['moved'])),
             ('{{WIDENED_SH}}', '%d / %d' % (P['part_02487']['widen']['moved'], P['part_02488']['widen']['moved'])), ('{{SEAMS}}', str(P['part_02484']['groove']['edges'])),
             ('{{UVOV}}', str(CHK['uv0OverlapTexels']))):
    assert k in readme, k; readme = readme.replace(k, v)
assert '{{' not in readme
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8', newline='\n').write(readme); copied.append('README.md')
files = [{'path': rel, 'sha256': sha(os.path.join(OUT, rel)), 'bytes': os.path.getsize(os.path.join(OUT, rel))} for rel in sorted(copied)]
MAN = {'id': 'ART-K01-01-exterior-refinement-v1', 'candidate': 'candidate-p0', 'task': 'MAIN406 main stage', 'author': 'Claude', 'attempt': CJ.get('attempt'),
       'contract': {'path': CON, 'sha256': sha(os.path.join(G, CON))}, 'sourceIndex': {'path': 'Starship-Unreal-Lab/Automation/Evidence/Exterior406/source-index.json', 'sha256': sha(os.path.join(G, 'Starship-Unreal-Lab/Automation/Evidence/Exterior406/source-index.json'))},
       'artRequestsTop': top, 'parts': sorted(CJ['parts']), 'triangles': {'source': 11581, 'candidate': CHK['triangles'], 'max': 18000},
       'checks': {'total': len(CHK['checks']), 'failed': 0}, 'renders': shots,
       'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'gpuUsed': False, 'longVideo': False, 'normalMap': False, 'sharedMaterialsChanged': False,
                 'unrealWritten': False, 'personalSaveAccessed': False, 'unityWritten': False, 'frozenPackagesWritten': False, 'outlineGrowthCm': 0.0},
       'files': files}
json.dump(MAN, open(os.path.join(OUT, 'manifest.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
allf = sorted(copied + ['manifest.json'])
open(os.path.join(OUT, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(sorted(allf + ['FILELIST.txt', 'SHA256SUMS.txt'])) + '\n')
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, r)), r) for r in allf + ['FILELIST.txt']))
print('K1_PACKAGE', OUT, 'files', len(allf) + 2, 'tris', CHK['triangles'], 'checks', len(CHK['checks']), 'top', top[:40], 'sums', sha(os.path.join(OUT, 'SHA256SUMS.txt'))[:8])
