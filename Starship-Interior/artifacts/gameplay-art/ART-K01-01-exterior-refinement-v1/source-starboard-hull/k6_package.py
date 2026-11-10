# ART-K01-01 starboard fore hull (Claude, MAIN416): freeze candidate-starboard-hull-p0 into a fresh directory (never overwrites).
# Re-reads the ArtRequests top before freezing; requires every check passed and the MAIN416 contract values; copies the FBX, the two textures,
# the data (face map, protection evidence, checks, logs, AO bake), the same-camera CPU pairs (engineering oblique and rear cameras, 1080) and the
# selection mask, the editable source; writes candidate / materials / reuse / replacement data, README, manifest, FILELIST, SHA256SUMS.
# Reused files (base FBX, port page, parent material, look values) are referenced by path + SHA, never copied.
# Usage: python k6_package.py <游戏 root> <source dir> <work dir> <render dir> <out dir>
import sys, os, json, hashlib, shutil
G, SRC, BUILD, REN, OUT = sys.argv[1:6]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def jl(p): return json.load(open(p, encoding='utf-8'))
def gp(rel): return os.path.join(G, rel.replace('/', os.sep))
LAB = os.path.join(G, 'Starship-Unreal-Lab'); PR = jl(os.path.join(SRC, 'k6_params.json')); PID = PR['part']; LOOK = jl(os.path.join(SRC, 'k6_look.json'))
LINES = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read().splitlines(); i0 = next(i for i, l in enumerate(LINES) if l.startswith('## MAIN')); top = LINES[i0]
sect = '\n'.join(LINES[i0:next((i for i in range(i0 + 1, len(LINES)) if LINES[i].startswith('## ')), len(LINES))])
assert 'ART-K01-01-starboard-hull-main416.json' in sect and '598' in sect and '不重渲重包' in sect, top                 # the top still sends Claude to the MAIN416 fore hull sample
assert not os.path.exists(OUT), 'refusing to overwrite ' + OUT
CP = gp(PR['contract']); CON = jl(CP); assert os.path.basename(os.path.normpath(OUT)) == os.path.basename(CON['output'].replace('\\', '/')), OUT
CHK = jl(os.path.join(BUILD, 'data', 'checks.json')); assert CHK['passed'], [c['name'] for c in CHK['checks'] if not c['ok']]
CJ = jl(os.path.join(BUILD, 'data', 'candidate.json')); BL = jl(os.path.join(BUILD, 'data', 'build-log.json')); TL = jl(os.path.join(BUILD, 'data', 'textures-log.json'))
COV = jl(os.path.join(BUILD, 'data', 'oblique-coverage.json')); PROT = jl(os.path.join(BUILD, 'data', 'protection.json')); ISL = jl(os.path.join(BUILD, 'data', 'uv-islands.json')); FM = jl(os.path.join(BUILD, 'data', 'face-map.json'))
SCOPE = jl(gp(PR['scope']['path'])); FBXREL = CJ['parts'][PID]['fbx']; FBXP = os.path.join(BUILD, FBXREL)
assert sha(FBXP) == CHK['fbxSha256'] == BL['fbx']['sha256'], 'the FBX changed after the checks'
got = k1_fbx.batch_models(FBXP)[PID]; assert got['slots'] == CON['slots'] and len(got['starts']) == CON['triangles'] == CHK['triangles']
assert all(r['verified'] for r in CHK['reuse']) and CON['installed'] is False and CON['gpuVerified'] is False
os.makedirs(OUT); copied = []
def cp(src, rel):
    dst = os.path.join(OUT, rel.replace('/', os.sep)); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst); copied.append(rel)
def wj(rel, obj):
    p = os.path.join(OUT, rel.replace('/', os.sep)); os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(obj, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); copied.append(rel)
cp(FBXP, FBXREL)
for k in (PR['material']['bc'], PR['material']['orm']): cp(os.path.join(BUILD, 'textures', k), 'textures/' + k)
for k in ('face-map.json', 'uv-islands.json', 'protection.json', 'checks.json', 'blender-import.json', 'build-log.json', 'bake-log.json', 'textures-log.json', 'oblique-coverage.json', 'ao_bake.png'):
    cp(os.path.join(BUILD, 'data', k), 'data/' + k)
P0REL = '../candidate-port-section-p0'; MK = PR['material']['key']
CJP = {'attempt': CJ['attempt'], 'parts': CJ['parts'], 'materials': dict(CJ['materials'])}
CJP['materials']['K01Port'] = {'instance': 'MI_K01Port', 'reused': True, 'bc': P0REL + '/textures/T_K01Port_BC.png', 'orm': P0REL + '/textures/T_K01Port_ORM.png'}
wj('data/candidate.json', CJP)
# ---------------------------------------------------------------- CPU frames: one same-camera pair per engineering camera, the selection mask
CAM = jl(os.path.join(SRC, 'k6_views.json'))['views']; shots = []
for view, stem in (('engOblique', 'oblique'), ('engRear', 'rear')):
    for tag in ('before', 'after'):
        rel = 'renders/cpu-1080/%s_%s.png' % (stem, tag); cp(os.path.join(REN, '%s_%s.png' % (tag, view)), rel); v = CAM[view]
        shots.append({'path': rel, 'state': tag, 'cpu': True, 'size': [1920, 1080], 'camera': '%s (k6_views.json): eye %s, target %s, FOV %s' % (view, [round(x, 1) for x in v['eye']], [round(x, 1) for x in v['target']], v['fovH']),
                      'scene': 'whole ship, CPU Cycles, neutral surround, fixed sun lamps; ' + ('MAIN416 installed state' if tag == 'before' else 'MAIN416 installed state with this candidate Hull_Main')})
cp(os.path.join(REN, 'mask_engOblique.png'), 'data/oblique-selection-mask.png')
# ---------------------------------------------------------------- materials, reuse, replacement / rollback
S = PR['atlas']['size']; BCN = PR['material']['bc'][:-4]; ORMN = PR['material']['orm'][:-4]; RU = {r['path']: r for r in CHK['reuse']}
def rsha(tail): return next(v['sha256'] for k, v in RU.items() if k.endswith(tail))
SLOTC = PROT['slotCounts']; BIND = {'mat_0237': 'MI_mat_0237', 'mat_0239': 'MI_mat_0239', 'mat_0241': 'MI_mat_0241', 'mat_k01port': 'MI_K01Port', PR['newSlot']: PR['material']['instance']}
MSPEC = {'parent': {'name': 'M_K01_Surface', 'objectPath': PR['material']['parent'], 'installedSha256': rsha('M_K01_Surface.uasset'),
                    'inputs': {'BaseColor': 'BC.rgb, sRGB, TexCoord[0]', 'AmbientOcclusion': 'ORM.r', 'Roughness': 'ORM.g', 'Metallic': 'ORM.b', 'Normal': 'none'}},
         'instances': {PR['material']['instance']: {'new': True, 'parent': 'M_K01_Surface', 'usedBy': {PID: [PR['newSlot']]},
                                                   'textures': {BCN: {'file': 'textures/' + PR['material']['bc'], 'size': S, 'sRGB': True, 'compression': 'TC_DEFAULT'},
                                                                ORMN: {'file': 'textures/' + PR['material']['orm'], 'size': S, 'sRGB': False, 'compression': 'TC_MASKS', 'channels': 'R=AO G=Roughness B=Metallic'}}},
                       'MI_K01Port': {'new': False, 'installed': 'Content/Exterior408/Materials/MI_K01Port.uasset', 'installedSha256': rsha('MI_K01Port.uasset'), 'usedBy': {PID: ['mat_k01port']},
                                      'textures': {'T_K01Port_BC': {'file': P0REL + '/textures/T_K01Port_BC.png', 'sha256': rsha('T_K01Port_BC.png')},
                                                   'T_K01Port_ORM': {'file': P0REL + '/textures/T_K01Port_ORM.png', 'sha256': rsha('T_K01Port_ORM.png')}},
                                      'note': 'unchanged: the port region of the base FBX keeps its slot, UV0 and page'}},
         'sharedSlots': {s: 'installed shared material of the slot, unchanged (the faces still on it keep UV0 / UV1)' for s in CON['slots'][:3]},
         'roles': {k: {kk: LOOK['roles'][k][kk] for kk in ('hex', 'albedo', 'rough', 'metal', 'why')} for k in ('hullPaint', 'structure')},
         'rolesPerFace': 'data/face-map.json lists the role of each of the 598 selected faces (installed slot rule: mat_0239 hullPaint, mat_0237 structure); the texture follows it',
         'lookValues': 'source/k6_look.json is byte-identical to the frozen port source k2_look.json (SHA %s): the values the installed T_K01Port page was composed from' % sha(os.path.join(SRC, 'k6_look.json')),
         'perRoleVsPortPage': CHK['textureVsPortPage'], 'colourSpace': TL['colourSpace'], 'normalMap': 'none (MAIN416: no new normal map)',
         'scalarParameters': 'RoughnessScale / MetallicScale: use the values of the installed MI_K01Port - the page is composed from the same role values as the port page, so equal scalars give the same paint on both sides',
         'binding': {PID: {s: BIND[s] for s in CON['slots']}}}
wj('data/materials.json', MSPEC)
wj('data/reuse.json', {'rule': 'files this candidate is built on or continues, by path + SHA (each verified on disk against the MAIN416 contract); none is copied into the package',
                       'contract': {'path': PR['contract'], 'sha256': sha(CP)},
                       'base': {'path': PR['base']['fbx'], 'sha256': PR['base']['sha256'], 'use': 'base FBX: every record except the edited ones is carried through as bytes'},
                       'scope': {'path': PR['scope']['path'], 'sha256': PR['scope']['sha256'], 'use': 'selection (faceLists.proposedFore) and the protected face lists'},
                       'files': [{'path': r['path'], 'sha256': r['sha256'], 'verified': r['verified'], 'use': r['what']} for r in CHK['reuse']]})
TGT = next(e for e in SCOPE['sourceIndex'] + SCOPE['reuse'] if e['path'].endswith('batch_013_part_02484.uasset')); TP = gp(TGT['path']); assert os.path.exists(TP), TGT['path']
MANP = {p['id']: p for p in jl(os.path.join(LAB, 'SourceData', 'import-manifest.json'))['parts']}[PID]
REP = {'rule': 'the FBX replaces the visual static mesh of Hull_Main (same origin and transform; placed at the manifest origin); the first four slots keep their names, order and bindings, '
               'the fifth slot is new and binds MI_K01StarboardHullFore; collision actors, shadow flags and LOD settings stay as installed; rollback = the installed uasset bytes listed here, '
               'never a re-import of an older FBX',
       'contract': {'path': PR['contract'], 'sha256': sha(CP)},
       'parts': {PID: {'name': MANP.get('name'), 'sourcePath': MANP.get('sourcePath'), 'fbx': FBXREL, 'sha256': sha(os.path.join(OUT, FBXREL)), 'base': {'path': PR['base']['fbx'], 'sha256': PR['base']['sha256']},
                       'triangles': {'base': BL['base']['triangles'], 'candidate': CHK['triangles'], 'contract': CON['triangles']},
                       'slots': [{'index': i, 'name': n, 'material': BIND[n], 'new': n == PR['newSlot'], 'trianglesBase': SLOTC['base'][i], 'trianglesCandidate': SLOTC['candidate'][i]} for i, n in enumerate(CON['slots'])],
                       'origin': {'manifestUeCm': MANP['origin'], 'fbxLclTranslation': got['lcl'].get('Lcl Translation', [0.0, 0.0, 0.0]),
                                  'note': 'the model record is the base record byte for byte (no Lcl Translation written = 0, 0, 0)'},
                       'target': {'uasset': TGT['path'], 'installedSha256': sha(TP), 'bytes': os.path.getsize(TP), 'sameAsInThePrepTable': sha(TP) == TGT['sha256'],
                                  'note': 'the installed MAIN411 Hull_Main mesh, made from the base FBX'},
                       'rollback': 'keep the installed uasset bytes (installedSha256); do not rebuild from an older FBX'}}}
wj('data/replacement.json', REP)
for f in ('k1_fbx.py', 'k1_mat.py', 'k6_fbxio.py', 'k6_build.py', 'k6_bake.py', 'k6_tex.py', 'k6_scene.py', 'k6_verify.py', 'k6_check.py', 'k6_package.py', 'k6_params.json', 'k6_look.json', 'k6_views.json', 'k6_README.md'):
    cp(os.path.join(SRC, f), 'source/' + f)
# ---------------------------------------------------------------- README with the measured numbers
ob = COV['views']['engOblique']; UVP = CHK['uvPadding']; DEN = CHK['texelDensity']
def rgb(v): return '(%s)' % ', '.join('%.0f' % x for x in v)
VAL = {'{{AREA}}': '%.1f' % DEN['selectedAreaM2'], '{{TRIS}}': '{:,}'.format(CHK['triangles']), '{{CHECKS}}': str(len(CHK['checks'])), '{{PX}}': '{:,}'.format(ob['selectedPixels']),
       '{{LB}}': rgb(ob['lightPlatePixels']['meanRgbBefore']), '{{LA}}': rgb(ob['lightPlatePixels']['meanRgbAfter']), '{{DB}}': rgb(ob['darkBandPixels']['meanRgbBefore']), '{{DA}}': rgb(ob['darkBandPixels']['meanRgbAfter']),
       '{{MAD}}': '%.1f' % ob['meanAbsChange8bit'], '{{C12}}': '%.0f' % (100 * ob['changedOver12Share']),
       '{{NPAINT}}': str(sum(1 for f in FM['faces'] if f[3] == 'hullPaint')), '{{NSTRUCT}}': str(sum(1 for f in FM['faces'] if f[3] == 'structure')),
       '{{TEXDIFF}}': str(max(v['maxDiff8bit'] for v in CHK['textureVsPortPage'].values())), '{{SPREAD}}': str(max(b - a for st in TL['perRole'].values() for a, b in st['bcP5P95Srgb8'])),
       '{{KEPT}}': str(len(PROT['arraysWithBaseBytes'])), '{{UNTOUCHED}}': '{:,}'.format(PROT['corners']['untouched']), '{{UVADD}}': str(BL['fbx']['uvEntries']['added']), '{{TWIST}}': str(PROT['twistCornersInSelection']),
       '{{ISL}}': str(UVP['islands']), '{{ANG}}': '%.0f' % max(c['maxAngleDeg'] for c in ISL['charts']), '{{SCALE}}': '%.2f' % ISL['scalePxPerCm'], '{{DMIN}}': '%.2f' % DEN['px2PerCm2']['min'], '{{DMAX}}': '%.2f' % DEN['px2PerCm2']['max'],
       '{{PAD}}': str(UVP['minPaddingPx']), '{{EDGE}}': str(UVP['minDistanceToPageEdgePx']), '{{TARGET}}': TGT['path'], '{{TSHA}}': sha(TP)[:8], '{{NREUSE}}': str(len(CHK['reuse']))}
for i in range(5): VAL['{{B%d}}' % i] = '{:,}'.format(SLOTC['base'][i]); VAL['{{C%d}}' % i] = '{:,}'.format(SLOTC['candidate'][i])
readme = open(os.path.join(SRC, 'k6_README.md'), encoding='utf-8').read()
for k, v in VAL.items(): assert k in readme, k; readme = readme.replace(k, v)
assert '{{' not in readme
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8', newline='\n').write(readme); copied.append('README.md')
files = [{'path': rel, 'sha256': sha(os.path.join(OUT, rel)), 'bytes': os.path.getsize(os.path.join(OUT, rel))} for rel in sorted(copied)]
MAN = {'id': 'ART-K01-01-starboard-hull', 'candidate': os.path.basename(os.path.normpath(OUT)), 'task': 'MAIN416 starboard fore hull, material only: 598 selected faces of Hull_Main on a fifth slot with their own UV0 and 1K BC / ORM',
       'author': 'Claude', 'artRequestsTop': top, 'contract': {'path': PR['contract'], 'sha256': sha(CP)}, 'attempt': {'number': 1, 'max': CON['maxAttempts']},
       'base': {'path': PR['base']['fbx'], 'sha256': PR['base']['sha256']}, 'scope': {'path': PR['scope']['path'], 'sha256': PR['scope']['sha256'], 'selection': 'faceLists.' + PR['scope']['selection'], 'faces': len(FM['faces'])},
       'parts': [PID], 'triangles': {'base': BL['base']['triangles'], 'candidate': CHK['triangles'], 'contract': CON['triangles']}, 'slots': CON['slots'],
       'textures': {'size': S, 'files': ['textures/' + PR['material']['bc'], 'textures/' + PR['material']['orm']], 'uvPadding': UVP},
       'checks': {'total': len(CHK['checks']), 'failed': 0}, 'renders': shots,
       'normalDistanceChange': {v: {q: d[q] for q in ('selectedPixels', 'changedOver12Share', 'meanAbsChange8bit')} for v, d in COV['views'].items()},
       'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'gpuUsed': False, 'normalMap': False, 'geometryChanged': False, 'cpuPreviewOnly': True}, 'files': files}
json.dump(MAN, open(os.path.join(OUT, 'manifest.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
allf = sorted(copied + ['manifest.json'])
open(os.path.join(OUT, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(sorted(allf + ['FILELIST.txt', 'SHA256SUMS.txt'])) + '\n')
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, r)), r) for r in allf + ['FILELIST.txt']))
print('K6_PACKAGE', OUT, 'files', len(allf) + 2, 'tris', CHK['triangles'], 'checks', len(CHK['checks']), 'change', MAN['normalDistanceChange'], 'sums', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
