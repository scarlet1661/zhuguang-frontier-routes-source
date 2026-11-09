# ART-K01-01 starboard section (Claude, MAIN412): freeze candidate-starboard-section-p0 into a fresh directory (never overwrites).
# Re-reads the ArtRequests top before freezing; requires every check passed, the MAIN412 slot order and budgets; copies the 2 FBX, the new shoulder
# BC / ORM (+ AO bake), data, the one same-camera starboard whole-ship before / after pair (1080), one local joint view and the part mask, the
# editable source; writes candidate / materials / reuse / replacement / contacts data, the normal-distance coverage, README, manifest,
# FILELIST, SHA256SUMS. Reused port files are referenced by path + SHA, never copied.
# Usage: python k4_package.py <游戏 root> <source dir> <build dir> <render dir> <out dir>
import sys, os, json, hashlib, shutil
import numpy as np
from PIL import Image
G, SRC, BUILD, FIN, OUT = sys.argv[1:6]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import k1_fbx
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
def jl(p): return json.load(open(p, encoding='utf-8'))
LAB = os.path.join(G, 'Starship-Unreal-Lab'); ART = os.path.dirname(os.path.normpath(OUT))
LINES = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read().splitlines(); i0 = next(i for i, l in enumerate(LINES) if l.startswith('## MAIN')); top = LINES[i0]
sect = '\n'.join(LINES[i0:next((i for i in range(i0 + 1, len(LINES)) if LINES[i].startswith('## ')), len(LINES))])
assert 'MAIN412' in sect and 'candidate-starboard-section-p0' in sect and '第三件' in sect, top    # the top still sends Claude to the MAIN412 two parts
assert not os.path.exists(OUT), 'refusing to overwrite ' + OUT
CP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-K01-01-starboard-section-main412.json'); IP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-K01-01-starboard-integration-main412.json')
C412 = jl(CP); I412 = jl(IP); assert os.path.basename(os.path.normpath(OUT)) == os.path.basename(C412['output']), OUT
CHK = jl(os.path.join(BUILD, 'data', 'checks.json')); assert CHK['passed'], [c['name'] for c in CHK['checks'] if not c['ok']]
CJ = jl(os.path.join(BUILD, 'data', 'candidate.json')); BL = jl(os.path.join(BUILD, 'data', 'build-log.json')); CMJ = jl(os.path.join(BUILD, 'data', 'cowl-mirror.json'))
PR = jl(os.path.join(SRC, 'k4_params.json')); LOOK = jl(os.path.join(SRC, 'k4_look.json')); SPEC = {p['id']: p for p in C412['parts']}; TL = jl(os.path.join(BUILD, 'data', 'textures-log.json'))
assert set(CJ['parts']) == set(C412['scope']['allowed']), CJ['parts']
assert CHK['triangles'] <= C412['budget']['totalTrianglesMax']
for pid, order in C412['budget']['materialSlots'].items():
    got = k1_fbx.batch_models(os.path.join(BUILD, CJ['parts'][pid]['fbx']), wanted={pid})[pid]; assert got['slots'] == order, (pid, got['slots'], order)
    assert int((got['sizes'] - 2).sum()) <= C412['budget']['partTrianglesMax'][pid], pid
REUSE = {}                                                                                 # reused author files: path + SHA from the contract, verified
for r in C412['materials']['reusedAuthorFiles']:
    p = os.path.join(G, r['path'].replace('/', os.sep)); REUSE[r['path']] = {'sha256': r['sha256'], 'verified': os.path.exists(p) and sha(p) == r['sha256']}; assert REUSE[r['path']]['verified'], r['path']
os.makedirs(OUT); copied = []
def cp(src, rel):
    dst = os.path.join(OUT, rel.replace('/', os.sep)); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copyfile(src, dst); copied.append(rel)
def wj(rel, obj):
    p = os.path.join(OUT, rel.replace('/', os.sep)); os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(obj, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); copied.append(rel)
for pid, r in sorted(CJ['parts'].items()): cp(os.path.join(BUILD, r['fbx']), r['fbx'])
for k in (PR['material']['bc'], PR['material']['orm'], 'ao_bake.png'): cp(os.path.join(BUILD, 'textures', k), 'textures/' + k)
for k in ('build-log.json', 'checks.json', 'textures-log.json', 'changed-faces.json', 'roles.json', 'normal-sources.json', 'cowl-mirror.json', 'slot-correspondence.json'):
    cp(os.path.join(BUILD, 'data', k), 'data/' + k)
P0REL = '../candidate-port-section-p0'
CJP = {'attempt': CJ['attempt'], 'parts': CJ['parts'], 'materials': {}}
for k, v in CJ['materials'].items():
    m = dict(v)
    if v.get('reused'): m['bc'] = P0REL + '/textures/T_K01Port_BC.png'; m['orm'] = P0REL + '/textures/T_K01Port_ORM.png'
    CJP['materials'][k] = m
wj('data/candidate.json', CJP)
# ---------------------------------------------------------------- the one starboard whole-ship pair, the local view, the mask, coverage
shots = []
for tag in ('before', 'after'):
    rel = 'renders/1080/sb_oblique_%s.png' % tag; cp(os.path.join(FIN, '%s_sbOblique.png' % tag), rel)
    shots.append({'path': rel, 'state': tag, 'size': [1920, 1080], 'camera': 'sbOblique (k4_views.json): starboard mirror of the MAIN406 oblique capture camera, X=1100 Y=2200 Z=850 P-15.98 Y-117.91 FOV76',
                  'scene': 'whole ship, CPU Cycles, neutral surround, mirrored sun; ' + ('MAIN411 installed state' if tag == 'before' else 'MAIN411 installed state + this candidate')})
cp(os.path.join(FIN, 'local_sbJoint.png'), 'renders/local/sb_joint_after_1280x720.png')
shots.append({'path': 'renders/local/sb_joint_after_1280x720.png', 'state': 'after', 'size': [1280, 720], 'camera': 'sbJoint', 'note': 'optional local view of the shoulder / cowl / hull joints (CPU)'})
cp(os.path.join(FIN, 'mask_sbOblique.png'), 'data/oblique-partmask.png')
B = np.asarray(Image.open(os.path.join(FIN, 'before_sbOblique.png')).convert('RGB')).astype(np.int16); A = np.asarray(Image.open(os.path.join(FIN, 'after_sbOblique.png')).convert('RGB')).astype(np.int16)
M = np.asarray(Image.open(os.path.join(FIN, 'mask_sbOblique.png')).convert('RGB')).astype(np.int16); d = np.abs(A - B).max(axis=2)
def srgb(c): return 255 * (12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055)
COV = {'camera': 'sbOblique 1920x1080', 'changedMeans': 'max channel difference between the 1080 before / after frames above 12 of 255, inside each part mask', 'parts': {}}
for pid, c in sorted(jl(os.path.join(FIN, 'mask-log.json'))['maskColours'].items()):
    m = np.abs(M - np.array([round(srgb(v)) for v in c])).max(axis=2) <= 24
    COV['parts'][pid] = {'pixels': int(m.sum()), 'changedPixels': int((m & (d > 12)).sum()), 'changedShare': round(float((m & (d > 12)).sum() / max(m.sum(), 1)), 4),
                         'meanAbsChange8bit': round(float(d[m].mean()), 2), 'meanLumaBefore': round(float(B[m].mean()), 1), 'meanLumaAfter': round(float(A[m].mean()), 1), 'maskColourLinear': c}
outside = ~np.any([np.abs(M - np.array([round(srgb(v)) for v in c])).max(axis=2) <= 24 for c in jl(os.path.join(FIN, 'mask-log.json'))['maskColours'].values()], axis=0)
COV['outsideTheTwoParts'] = {'pixelsChangedOver12': int((outside & (d > 12)).sum()), 'note': 'the rest of the frame (other parts, background): shadows / reflections of the two parts only'}
wj('data/oblique-coverage.json', COV)
# ---------------------------------------------------------------- materials, reuse, replacement / rollback, contacts
TEX = {'T_K01Starboard_BC': {'file': 'textures/' + PR['material']['bc'], 'size': PR['atlas']['size'], 'sRGB': True, 'compression': 'TC_DEFAULT'},
       'T_K01Starboard_ORM': {'file': 'textures/' + PR['material']['orm'], 'size': PR['atlas']['size'], 'sRGB': False, 'compression': 'TC_MASKS', 'channels': 'R=AO G=Roughness B=Metallic'}}
MSPEC = {'parent': {'name': 'M_K01_Surface', 'objectPath': PR['material']['parent'], 'installedSha256': I412['existingResourcesVerified']['Content/Exterior408/Materials/M_K01_Surface.uasset'],
                    'inputs': {'BaseColor': 'BC.rgb, sRGB, TexCoord[0]', 'AmbientOcclusion': 'ORM.r', 'Roughness': 'ORM.g', 'Metallic': 'ORM.b', 'Normal': 'none'}},
         'instances': {'MI_K01StarboardShoulder': {'new': True, 'parent': 'M_K01_Surface', 'textures': TEX, 'usedBy': {'part_02488': C412['budget']['materialSlots']['part_02488']}},
                       'MI_K01Port': {'new': False, 'installed': 'Content/Exterior408/Materials/MI_K01Port.uasset', 'installedSha256': I412['existingResourcesVerified']['Content/Exterior408/Materials/MI_K01Port.uasset'],
                                      'textures': {'T_K01Port_BC': {'file': P0REL + '/textures/T_K01Port_BC.png', 'sha256': REUSE[next(k for k in REUSE if k.endswith('T_K01Port_BC.png'))]['sha256']},
                                                   'T_K01Port_ORM': {'file': P0REL + '/textures/T_K01Port_ORM.png', 'sha256': REUSE[next(k for k in REUSE if k.endswith('T_K01Port_ORM.png'))]['sha256']}},
                                      'usedBy': {'part_02479': C412['budget']['materialSlots']['part_02479']}}},
         'roles': {k: {kk: v[kk] for kk in ('hex', 'albedo', 'rough', 'metal', 'why') if kk in v} for k, v in LOOK['roles'].items()},
         'rolesPerFace': 'data/roles.json lists the role of every FBX polygon of both parts; the texture follows it. A slot index never stands for a role: both slots of a part bind one instance.',
         'lookValues': 'source/k4_look.json is byte-identical to the frozen port source k2_look.json (SHA %s): the values the verified T_K01Port page was composed from' % sha(os.path.join(SRC, 'k4_look.json')),
         'perRoleVsPortPage': CHK['parts']['part_02488']['textureVsPortPage'], 'normalMap': 'none: no real relief gain at normal distance (MAIN412 optional normal not delivered)',
         'binding': {pid: {s: ('MI_K01StarboardShoulder' if m == 'K01StarboardShoulder' else 'MI_K01Port') for s, m in r['slotMaterials'].items()} for pid, r in CJ['parts'].items()}}
wj('data/materials.json', MSPEC)
wj('data/reuse.json', {'rule': 'files of the frozen port packages this candidate uses, by path + SHA (verified against the MAIN412 contract); none is copied',
                       'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/' + os.path.basename(CP), 'sha256': sha(CP)},
                       'files': [{'path': k, 'sha256': v['sha256'], 'verified': v['verified'],
                                  'use': ('mirror source of part_02479' if k.endswith('part_02478.fbx') else 'MI_K01Port texture of part_02479' if '/textures/' in k else
                                          'texture continuity reference (per-role values)' if k.endswith('part_02487.fbx') else 'data structure / material reference')} for k, v in REUSE.items()]})
REP = {'rule': 'each FBX replaces the visual static mesh of the same part (same origin and transform; Lcl Translation 0, placed at the manifest origin); slot names, order '
               'and count unchanged; part_02488 binds MI_K01StarboardShoulder on both slots, part_02479 binds the installed MI_K01Port on both; collision actors, shadow '
               'flags and LOD settings stay as installed (engineering: visual components NoCollision); rollback = the installed uasset bytes listed here, never a '
               're-import of the old FBX',
       'contracts': {'MAIN412': {'path': 'Docs/ArtContracts/' + os.path.basename(CP), 'sha256': sha(CP)}, 'integration': {'path': 'Docs/ArtContracts/' + os.path.basename(IP), 'sha256': sha(IP)}}, 'parts': {}}
IM = {r['part']: r for r in I412['resources']}
for pid, r in sorted(CJ['parts'].items()):
    s = SPEC[pid]; na = s['nativeAsset']; p = os.path.join(G, na['path'].replace('/', os.sep)); ck = CHK['parts'][pid]
    REP['parts'][pid] = {'name': s['name'], 'sourcePath': s['sourcePath'], 'fbx': r['fbx'], 'sha256': sha(os.path.join(OUT, r['fbx'])), 'triangles': {'source': s['triangles'], 'candidate': ck['tris'], 'max': C412['budget']['partTrianglesMax'][pid]},
                         'slots': [{'index': i, 'name': n, 'material': MSPEC['binding'][pid][n]} for i, n in enumerate(C412['budget']['materialSlots'][pid])],
                         'origin': {'manifestUeCm': s['originUeCm'], 'fbxLclTranslation': [0.0, 0.0, 0.0]}, 'contactPositionsKept': ck['contactPositions'],
                         'integrationTarget': IM[pid]['mesh'], 'target': {'uasset': na['path'], 'objectPath': s['nativeObjectPath'], 'installedSha256': na['sha256'], 'bytes': na['bytes'],
                                                                           'installedBytesMatch': os.path.exists(p) and sha(p) == na['sha256']},
                         'rollback': 'keep the installed uasset bytes (installedSha256); do not rebuild from the old FBX'}
    assert REP['parts'][pid]['target']['installedBytesMatch'], pid
wj('data/replacement.json', REP)
PREP = jl(os.path.join(ART, 'prep-port-followup', 'starboard-reuse.json'))
wj('data/contacts.json', {'rule': 'contact = a starboard source vertex within %.1f cm of another part (counted per neighbour); every such position is kept in the candidate' % PR['contactGapCm'],
                          'parts': {pid: {'contactPositions': CHK['parts'][pid]['contactPositions'], 'byNeighbour': CHK['parts'][pid]['contactsByNeighbour'],
                                          'moved': ('none: frozen in the rebuild' if pid == 'part_02488' else 'mirrored vertices put onto the starboard source, at most %s cm' % CMJ['contacts']['maxMovedCm'])}
                                    for pid in sorted(CJ['parts'])},
                          'portSideDifferences': {sid: PREP['pairs'][sid]['neighboursWithin2cm'] for sid in PREP['pairs']},
                          'portSideDifferencesSource': 'prep-port-followup/starboard-reuse.json (SHA256SUMS d3dce758...): neighbours by bounds without a mirror twin'})
for f in ('k1_fbx.py', 'k1_mat.py', 'k4_build.py', 'k4_cowl.py', 'k4_check.py', 'k4_tex.py', 'k4_scene.py', 'k4_params.json', 'k4_look.json', 'k4_views.json', 'k4_package.py', 'k4_README.md'):
    cp(os.path.join(SRC, f), 'source/' + f)
# ---------------------------------------------------------------- README with the measured numbers
cv = COV['parts']; c88, c79 = CHK['parts']['part_02488'], CHK['parts']['part_02479']; why = {}
for r_ in CMJ['restoredCorners']: why[r_['why']] = why.get(r_['why'], 0) + 1
VAL = {'{{T88}}': '{:,}'.format(c88['tris']), '{{T79}}': '{:,}'.format(c79['tris']), '{{TRIS}}': '{:,}'.format(CHK['triangles']), '{{CHECKS}}': str(len(CHK['checks'])),
       '{{C88S}}': '%.0f' % (100 * cv['part_02488']['changedShare']), '{{C79S}}': '%.0f' % (100 * cv['part_02479']['changedShare']),
       '{{L88}}': '%.0f → %.0f' % (cv['part_02488']['meanLumaBefore'], cv['part_02488']['meanLumaAfter']), '{{L79}}': '%.0f → %.0f' % (cv['part_02479']['meanLumaBefore'], cv['part_02479']['meanLumaAfter']),
       '{{P88}}': '{:,}'.format(cv['part_02488']['pixels']), '{{P79}}': '{:,}'.format(cv['part_02479']['pixels']),
       '{{TEXDIFF}}': str(max(v['maxDiff8bit'] for v in c88['textureVsPortPage'].values())), '{{SPREAD}}': str(max(b - a for st in TL['perRole'].values() for a, b in st['bcP5P95Srgb8'])),
       '{{SLOTDIFF}}': str(c79['slotDifferences']['candidateFaces']), '{{SLOTSRC}}': str(c79['slotDifferences']['starboardSourceFaces']),
       '{{SOFT88}}': '%.1f' % BL['parts']['part_02488']['softCreases']['creaseLengthM'], '{{FLV}}': str(c88['frontLowerCorner']['vertices']), '{{FLD}}': '%.2f' % c88['frontLowerCorner']['maxToMirroredPortSourceCm'],
       '{{TW88}}': str(c88['normalAudit']['twistVertices']), '{{TWC88}}': str(c88['normalAudit']['twistCorners']), '{{SNAP}}': '%.4f' % CMJ['contacts']['maxMovedCm'], '{{CONT79}}': str(CMJ['contacts']['snapped']),
       '{{REST}}': str(len(CMJ['restoredCorners'])), '{{RTW}}': str(why.get('twist', 0)), '{{RFN}}': str(why.get('faceNormal', 0)), '{{RRO}}': str(why.get('reoriented', 0)), '{{RFC}}': str(why.get('faceNormalCut', 0)),
       '{{C88}}': str(c88['contactPositions']), '{{C79}}': str(c79['contactPositions']), '{{ISL}}': str(c88['uvPadding']['islands']), '{{PAD88}}': str(c88['uvPadding']['minPaddingPx']),
       '{{PAD79}}': str(c79['uvPaddingOnPortPage']['minPaddingPx']), '{{PAD79N}}': str(c79['uvPaddingOnPortPage']['islandsBelowMin']), '{{ISL79}}': str(c79['uvPaddingOnPortPage']['islands'])}
readme = open(os.path.join(SRC, 'k4_README.md'), encoding='utf-8').read()
for k, v in VAL.items(): assert k in readme, k; readme = readme.replace(k, v)
assert '{{' not in readme
open(os.path.join(OUT, 'README.md'), 'w', encoding='utf-8', newline='\n').write(readme); copied.append('README.md')
files = [{'path': rel, 'sha256': sha(os.path.join(OUT, rel)), 'bytes': os.path.getsize(os.path.join(OUT, rel))} for rel in sorted(copied)]
MAN = {'id': 'ART-K01-01-starboard-section', 'candidate': os.path.basename(os.path.normpath(OUT)), 'task': 'MAIN412 starboard section: power shoulder S rebuilt + engine cowl S mirrored',
       'author': 'Claude', 'artRequestsTop': top, 'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/' + os.path.basename(CP), 'sha256': sha(CP)},
       'reuses': [{'path': k, 'sha256': v['sha256']} for k, v in REUSE.items()], 'parts': sorted(CJ['parts']),
       'triangles': {'source': C412['budget']['sourceTriangles'], 'candidate': CHK['triangles'], 'max': C412['budget']['totalTrianglesMax'],
                     'perPart': {pid: CHK['parts'][pid]['tris'] for pid in sorted(CJ['parts'])}},
       'checks': {'total': len(CHK['checks']), 'failed': 0}, 'renders': shots, 'normalDistanceChange': {pid: v['changedShare'] for pid, v in cv.items()},
       'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'gpuUsed': False, 'normalMap': False, 'outlineGrowthCm': 0.0}, 'files': files}
json.dump(MAN, open(os.path.join(OUT, 'manifest.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
allf = sorted(copied + ['manifest.json'])
open(os.path.join(OUT, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(sorted(allf + ['FILELIST.txt', 'SHA256SUMS.txt'])) + '\n')
open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(OUT, r)), r) for r in allf + ['FILELIST.txt']))
print('K4_PACKAGE', OUT, 'files', len(allf) + 2, 'tris', CHK['triangles'], 'checks', len(CHK['checks']), 'coverage', {k: v['changedShare'] for k, v in cv.items()}, 'sums', sha(os.path.join(OUT, 'SHA256SUMS.txt')))
