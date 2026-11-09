# ART-K01-01 port section (Claude, MAIN407 / MAIN408): freeze candidate-port-section-p0 into a fresh directory (never overwrites).
# Requires every check passed and the MAIN408 slot order; copies the 3 FBX, the shared BC / ORM (+ AO bake), data, one same-camera whole-ship
# before / after pair (1080 + 720 downsampled from it), one optional local view, the part mask and the editable source; writes the replacement /
# rollback list, the material spec, the normal-distance coverage, README, manifest, FILELIST, SHA256SUMS.
# Usage: python k2_package.py <游戏 root> <source dir> <build dir> <final render dir> <out dir>
import sys, os, json, hashlib, shutil
import numpy as np
from PIL import Image
G, SRC, BUILD, FIN, OUT = sys.argv[1:6]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def jl(p): return json.load(open(p, encoding='utf-8'))
LAB = os.path.join(G, 'Starship-Unreal-Lab')
LINES = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read().splitlines(); i0 = next(i for i, l in enumerate(LINES) if l.startswith('## MAIN')); top = LINES[i0]
sect = '\n'.join(LINES[i0:next((i for i in range(i0 + 1, len(LINES)) if LINES[i].startswith('## ')), len(LINES))])
assert 'candidate-port-section-p0' in sect or '左舷' in sect, top
assert not os.path.exists(OUT), 'refusing to overwrite ' + OUT
C407 = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-K01-01-port-section-main407.json')); C408 = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-K01-01-port-materials-main408.json'))
assert os.path.basename(os.path.normpath(OUT)) == os.path.basename(C407['output']) == os.path.basename(C408['output']), OUT
CHK = jl(os.path.join(BUILD, 'data', 'checks.json')); assert CHK['passed'], [c['name'] for c in CHK['checks'] if not c['ok']]
CJ = jl(os.path.join(BUILD, 'data', 'candidate.json')); BL = jl(os.path.join(BUILD, 'data', 'build-log.json')); CF = jl(os.path.join(BUILD, 'data', 'changed-faces.json'))
PR = jl(os.path.join(SRC, 'k2_params.json')); LOOK = jl(os.path.join(SRC, 'k2_look.json')); SPEC = {p['id']: p for p in C407['parts']}
assert CHK['triangles'] <= C407['budget']['candidateTrianglesWholeThreePartsMax']
for pid, order in C408['slotException']['approvedOrder'].items():
    got = k1_fbx.batch_models(os.path.join(BUILD, CJ['parts'][pid]['fbx']), wanted={pid})[pid]['slots']; assert got == order, (pid, got, order)
MAINP = os.path.join(os.path.dirname(os.path.normpath(OUT)), 'candidate-p0'); MAIN_SUMS = sha(os.path.join(MAINP, 'SHA256SUMS.txt'))
os.makedirs(OUT); copied = []
def cp(src, rel):
    dst = os.path.join(OUT, rel.replace('/', os.sep)); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst); copied.append(rel)
for pid, r in sorted(CJ['parts'].items()): cp(os.path.join(BUILD, r['fbx']), r['fbx'])
for k in ('T_K01Port_BC.png', 'T_K01Port_ORM.png', 'ao_bake.png'): cp(os.path.join(BUILD, 'textures', k), 'textures/' + k)
for k in ('candidate.json', 'build-log.json', 'checks.json', 'textures-log.json', 'changed-faces.json', 'roles.json'): cp(os.path.join(BUILD, 'data', k), 'data/' + k)
# ---------------------------------------------------------------- the one whole-ship pair (same camera as the MAIN406 capture), 720 from it, local view, mask
shots = []
for tag in ('before', 'after'):
    src = os.path.join(FIN, '%s_gpuOblique.png' % tag); cp(src, 'renders/1080/oblique_%s.png' % tag); rel = 'renders/720/oblique_%s_720from1080.png' % tag
    os.makedirs(os.path.dirname(os.path.join(OUT, rel)), exist_ok=True); Image.open(src).convert('RGB').resize((1280, 720), Image.LANCZOS).save(os.path.join(OUT, rel)); copied.append(rel)
    shots += [{'path': 'renders/1080/oblique_%s.png' % tag, 'state': tag, 'size': [1920, 1080], 'camera': 'gpuOblique (k2_views.json): MAIN406 capture camera X=1100 Y=-2200 Z=850 P-15.98 Y117.91 FOV76',
               'scene': 'whole ship, CPU Cycles, neutral surround' + (', installed source parts' if tag == 'before' else ', this candidate')},
              {'path': rel, 'state': tag, 'size': [1280, 720], 'source': 'downsampled from the 1080 frame'}]
cp(os.path.join(FIN, 'local_portClose.png'), 'renders/local/port_joint_after_1280x720.png')
shots.append({'path': 'renders/local/port_joint_after_1280x720.png', 'state': 'after', 'size': [1280, 720], 'camera': 'portClose', 'note': 'optional local view of the joints (CPU)'})
cp(os.path.join(FIN, 'mask_gpuOblique.png'), 'data/oblique-partmask.png')
B = np.asarray(Image.open(os.path.join(FIN, 'before_gpuOblique.png')).convert('RGB')).astype(np.int16); A = np.asarray(Image.open(os.path.join(FIN, 'after_gpuOblique.png')).convert('RGB')).astype(np.int16)
M = np.asarray(Image.open(os.path.join(FIN, 'mask_gpuOblique.png')).convert('RGB')).astype(np.int16); d = np.abs(A - B).max(axis=2)
def srgb(c): return 255 * (12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055)
COV = {'camera': 'gpuOblique 1920x1080', 'changedMeans': 'max channel difference between the 1080 before / after frames above 12 of 255, inside each part mask', 'parts': {}}
for pid, c in sorted(jl(os.path.join(FIN, 'mask-log.json'))['maskColours'].items()):
    m = np.abs(M - np.array([round(srgb(v)) for v in c])).max(axis=2) <= 24
    COV['parts'][pid] = {'pixels': int(m.sum()), 'changedPixels': int((m & (d > 12)).sum()), 'changedShare': round(float((m & (d > 12)).sum() / max(m.sum(), 1)), 4),
                         'meanAbsChange8bit': round(float(d[m].mean()), 2), 'meanLumaBefore': round(float(B[m].mean()), 1), 'meanLumaAfter': round(float(A[m].mean()), 1), 'maskColourLinear': c}
json.dump(COV, open(os.path.join(OUT, 'data', 'oblique-coverage.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); copied.append('data/oblique-coverage.json')
# ---------------------------------------------------------------- material spec + replacement / rollback list
MSPEC = {'parent': {'name': 'M_K01Exterior', 'reuse': '../candidate-p0/data/materials.json (same node interface; candidate-p0 SHA256SUMS %s)' % MAIN_SUMS,
                    'inputs': {'BaseColor': 'T_K01Port_BC.rgb, sRGB, TexCoord[0]', 'AmbientOcclusion': 'T_K01Port_ORM.r', 'Roughness': 'T_K01Port_ORM.g', 'Metallic': 'T_K01Port_ORM.b', 'Normal': 'none'}},
         'instance': 'MI_K01Port', 'textures': {'T_K01Port_BC': {'file': 'textures/T_K01Port_BC.png', 'size': 2048, 'sRGB': True, 'compression': 'TC_DEFAULT'},
                                                  'T_K01Port_ORM': {'file': 'textures/T_K01Port_ORM.png', 'size': 2048, 'sRGB': False, 'compression': 'TC_MASKS'}},
         'roles': {k: {kk: v[kk] for kk in ('hex', 'albedo', 'rough', 'metal', 'why') if kk in v} for k, v in LOOK['roles'].items()},
         'binding': {pid: {s: ('SRC ' + C408['slotException']['sourceMaterialBindings'][s] if m == 'SRC' else 'MI_K01Port') for s, m in r['slotMaterials'].items()} for pid, r in CJ['parts'].items()}}
json.dump(MSPEC, open(os.path.join(OUT, 'data', 'materials.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); copied.append('data/materials.json')
REP = {'rule': 'each FBX replaces the static mesh of the same part at the same object path, origin and transform; part_02484 keeps its three source slots (SRC, installed '
               'MI) and appends mat_k01port for the port faces only; part_02487 / part_02478 keep their slots and bind MI_K01Port; collision, LOD settings and every '
               'other part stay as installed; rollback = keep the installed uasset bytes listed here',
       'contracts': {k: {'path': 'Docs/ArtContracts/' + f, 'sha256': sha(os.path.join(LAB, 'Docs', 'ArtContracts', f))}
                     for k, f in (('MAIN407', 'ART-K01-01-port-section-main407.json'), ('MAIN408', 'ART-K01-01-port-materials-main408.json'))}, 'parts': {}}
for pid, r in sorted(CJ['parts'].items()):
    s = SPEC[pid]; na = s['nativeAsset']; p = os.path.join(G, na['path'].replace('/', os.sep)); bp = BL['parts'][pid]; ck = CHK['parts'][pid]
    REP['parts'][pid] = {'name': s['name'], 'sourcePath': s['sourcePath'], 'fbx': r['fbx'], 'sha256': sha(os.path.join(OUT, r['fbx'])), 'triangles': {'source': s['triangles'], 'candidate': ck['tris']},
                         'slots': [{'index': i, 'name': n, 'material': MSPEC['binding'][pid][n]} for i, n in enumerate(C408['slotException']['approvedOrder'][pid])],
                         'changedSourceFaces': len(CF['parts'][pid]['changeableSourceFaces']), 'sourceFaces': CF['parts'][pid]['sourceFaces'],
                         'untouchedFacesIdentical': ck.get('untouched', 'whole part in scope'), 'contactPositionsKept': ck['contactPositions'],
                         'target': {'uasset': na['path'], 'objectPath': s['nativeObjectPath'], 'installedSha256': na['sha256'], 'bytes': na['bytes'],
                                    'installedBytesMatch': os.path.exists(p) and sha(p) == na['sha256']},
                         'rollback': 'keep the installed uasset bytes (installedSha256); do not rebuild from the old FBX'}
    assert REP['parts'][pid]['target']['installedBytesMatch'], pid
json.dump(REP, open(os.path.join(OUT, 'data', 'replacement.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); copied.append('data/replacement.json')
for f in ('k1_fbx.py', 'k1_mat.py', 'k2_build.py', 'k2_check.py', 'k2_tex.py', 'k2_scene.py', 'k2_params.json', 'k2_look.json', 'k2_views.json', 'k2_package.py', 'k2_README.md'):
    cp(os.path.join(SRC, f), 'source/' + f)
# ---------------------------------------------------------------- README with the measured numbers
cv = COV['parts']; sp = {pid: BL['parts'][pid]['softCreases'] for pid in CJ['parts']}; st = BL['parts']['part_02484']['steps']
VAL = {'{{TRIS}}': '{:,}'.format(CHK['triangles']), '{{CHECKS}}': str(len(CHK['checks'])),
       '{{C87}}': '%.0f' % (100 * cv['part_02487']['changedShare']), '{{C78}}': '%.0f' % (100 * cv['part_02478']['changedShare']), '{{C84}}': '%.1f' % (100 * cv['part_02484']['changedShare']),
       '{{L87}}': '%.0f → %.0f' % (cv['part_02487']['meanLumaBefore'], cv['part_02487']['meanLumaAfter']), '{{L78}}': '%.0f → %.0f' % (cv['part_02478']['meanLumaBefore'], cv['part_02478']['meanLumaAfter']),
       '{{SOFT84}}': '%.1f' % sp['part_02484']['creaseLengthM'], '{{SOFT87}}': '%.1f' % sp['part_02487']['creaseLengthM'], '{{SOFT78}}': '%.1f' % sp['part_02478']['creaseLengthM'],
       '{{STEPS}}': str(st['edges']), '{{MOVED}}': str(st['moved']), '{{REV}}': str(st['reverted']), '{{UNT}}': '{:,}'.format(CHK['parts']['part_02484']['untouched']['source'])}
readme = open(os.path.join(SRC, 'k2_README.md'), encoding='utf-8').read()
for k, v in VAL.items(): assert k in readme, k; readme = readme.replace(k, v)
assert '{{' not in readme
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8', newline='\n').write(readme); copied.append('README.md')
files = [{'path': rel, 'sha256': sha(os.path.join(OUT, rel)), 'bytes': os.path.getsize(os.path.join(OUT, rel))} for rel in sorted(copied)]
MAN = {'id': 'ART-K01-01-port-section', 'candidate': os.path.basename(os.path.normpath(OUT)), 'task': 'MAIN407 / MAIN408 port section: Hull_Main port faces + power shoulder P + engine cowl P',
       'author': 'Claude', 'artRequestsTop': top, 'reuses': {'parentMaterial': '../candidate-p0 (M_K01Exterior spec)', 'candidate-p0 SHA256SUMS': MAIN_SUMS},
       'parts': sorted(CJ['parts']), 'triangles': {'source': C407['budget']['sourceTrianglesWholeThreeParts'], 'candidate': CHK['triangles'],
       'max': C407['budget']['candidateTrianglesWholeThreePartsMax']}, 'checks': {'total': len(CHK['checks']), 'failed': 0}, 'renders': shots,
       'normalDistanceChange': {pid: v['changedShare'] for pid, v in cv.items()},
       'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'gpuUsed': False, 'normalMap': False, 'outlineGrowthCm': 0.0}, 'files': files}
json.dump(MAN, open(os.path.join(OUT, 'manifest.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
allf = sorted(copied + ['manifest.json'])
open(os.path.join(OUT, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(sorted(allf + ['FILELIST.txt', 'SHA256SUMS.txt'])) + '\n')
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, r)), r) for r in allf + ['FILELIST.txt']))
print('K2_PACKAGE', OUT, 'files', len(allf) + 2, 'tris', CHK['triangles'], 'checks', len(CHK['checks']), 'sums', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
