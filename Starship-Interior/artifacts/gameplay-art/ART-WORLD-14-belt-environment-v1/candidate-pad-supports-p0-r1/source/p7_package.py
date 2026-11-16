# ART-WORLD-14 candidate-pad-supports-p0-r1 (Claude, MAIN577 stage 3 floor correction, ART-WORLD-14-pad-supports-main577-floor.json): freeze once - the two r1 FBX
# (cap top bearing moved to the measured -215.45001192), assembly.json, the rerun build / Blender / visibility reports, the r1 diff proof, the read-only anchors table,
# and the near-exterior CPU pair REUSED from the frozen candidate-pad-supports-p0 (sub-pixel 0.5 cm datum change, no new render - labelled in render-report-reuse.json).
# Usage: python p7_package.py <r1 work dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as WF
WORK = sys.argv[1]; GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-pad-supports-main577.json'); CT = jl(CONP); O = CT['output']
CORRP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-pad-supports-main577-floor.json'); CORR = jl(CORRP)
PKG = os.path.join(O['root'], O['candidate'] + '-r1'); P0 = os.path.join(O['root'], O['candidate']); assert os.path.normcase(os.path.join(O['root'], O['source'] + '-r1')) == os.path.normcase(HERE)
p0sums = {l.split()[1].lstrip('*'): l.split()[0] for l in open(os.path.join(P0, 'SHA256SUMS.txt'), encoding='utf-8').read().splitlines() if l.strip()}
assert hashlib.sha256(open(os.path.join(P0, 'SHA256SUMS.txt'), 'rb').read()).hexdigest().startswith('431e9aea')
TOP = WF.guard_top(LAB, ['## MAIN577'])
REP = jl(os.path.join(WORK, 'build-report.json')); CHK = jl(os.path.join(WORK, 'check-blender.json')); VIS = jl(os.path.join(WORK, 'visibility.json')); ANC = jl(os.path.join(WORK, 'backup', 'anchors-table.json')); DIF = jl(os.path.join(WORK, 'r1-diff.json'))
assert REP['design'] == 'r1' and REP['floorCorrection']['sha256'] == sha(CORRP) and abs(REP['floorCorrection']['overlapIntoMeasuredUndersideCm'] - 0.05) < 1e-6
assert REP['contract']['sha256'] == sha(CONP) and CHK['allPass'] and REP['coplanar']['stray'] == 0 and VIS['views']['berth-wide']['unoccluded'] == 0 and DIF['a1EqualsFrozenP0Fbx']
assert REP['budget']['triangles'] <= CT['main']['budget']['trianglesTotalMax'] and ANC['contract']['sha256'] == sha(CONP)
for m in REP['meshes'].values(): assert sha(os.path.join(WORK, *m['fbx'].split('/'))) == m['sha256'] and m['openEdges'] == 0
VIEWS = {s: os.path.join(P0, 'views', 'P7M_near-exterior_%s.png' % s) for s in ('before', 'after')}
for s, p in VIEWS.items(): assert sha(p) == p0sums['views/P7M_near-exterior_%s.png' % s]
a = np.asarray(Image.open(VIEWS['after']).convert('RGB')).astype(int); b = np.asarray(Image.open(VIEWS['before']).convert('RGB')).astype(int); d = np.abs(a - b).max(2)
MET = jl(os.path.join(P0, 'reports', 'metrics.json')); assert MET['pixelsChangedOver6'] == int((d > 6).sum())
MET['r1'] = 'images reused from candidate-pad-supports-p0 (frozen); the r1 cap top moves 0.5 cm down (about 0.01 px at the 677 m near-exterior depth, 1.94 px/m): no visible change, no re-render (floor-correction contract reuse clause)'
json.dump(MET, open(os.path.join(WORK, 'metrics.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
RR = jl(os.path.join(P0, 'reports', 'render-report.json'))
REUSE = {'schema': 'p7-render-reuse/1', 'reusedFrom': {'package': rel(P0), 'sha256sums': '431e9aeadbf246bb14364844172fa16425c75fa6d204aebf70cc62c01d6ea69d', 'views': {s: p0sums['views/P7M_near-exterior_%s.png' % s] for s in VIEWS}},
         'label': 'CPU preview of the p0 draft geometry (cap top -214.95); r1 differs only by the 0.5 cm cap-top datum shift (sub-pixel). Not a new render, not an in-game capture.',
         'originalRenderReport': RR, 'contractClause': CORR['reuse']}
json.dump(REUSE, open(os.path.join(WORK, 'render-report-reuse.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = {'assembly.json': os.path.join(WORK, 'assembly.json'), 'reports/metrics.json': os.path.join(WORK, 'metrics.json'), 'reports/visibility.json': os.path.join(WORK, 'visibility.json'), 'reports/r1-diff.json': os.path.join(WORK, 'r1-diff.json'),
         'reports/render-report-reuse.json': os.path.join(WORK, 'render-report-reuse.json'), 'backup/anchors-table.json': os.path.join(WORK, 'backup', 'anchors-table.json')}
for m in REP['meshes'].values(): files[m['fbx']] = os.path.join(WORK, *m['fbx'].split('/'))
for s, p in VIEWS.items(): files['views/P7M_near-exterior_%s.png' % s] = p
for f in ('build-report.json', 'check-blender.json'): files['reports/' + f] = os.path.join(WORK, f)
SRC = ['p7_build.py', 'p7_render.py', 'p7_check_bl.py', 'p7_visibility.py', 'p7_anchors.py', 'p7_r1diff.py', 'p7_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'p7_README_pad_supports.md']
for f in SRC: files['source/' + f] = os.path.join(HERE, f)
man = {'package': 'ART-WORLD-14-belt-environment-v1/' + O['candidate'] + '-r1', 'task': 'MAIN577 stage 3 floor correction (Claude): cap-top bearing datum only', 'supersedes': 'ART-WORLD-14-belt-environment-v1/' + O['candidate'] + ' (431e9aea, kept frozen)',
       'attempt': 'r1 of attempt 1 (no art attempt charged, per the floor-correction contract)', 'artRequestsTop': TOP, 'artRequestsSha256': sha(os.path.join(LAB, 'Docs', 'ArtRequests.md')),
       'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'floorCorrection': {'path': rel(CORRP), 'sha256': sha(CORRP)},
       'sourceDirectory': 'ART-WORLD-14-belt-environment-v1/' + O['source'] + '-r1', 'sourceSha256': {f: sha(os.path.join(HERE, f)) for f in SRC},
       'budget': {'meshes': '%d / %d' % (REP['budget']['meshes'], CT['main']['budget']['meshesMax']), 'instances': '%d / %d' % (REP['budget']['instances'], CT['main']['budget']['instancesMax']),
                  'triangles': '%d / %d' % (REP['budget']['triangles'], CT['main']['budget']['trianglesTotalMax']), 'newTextures': 0, 'newMaterials': 0, 'newLights': 0},
       'cpuPairs720': '1 (reused from p0)', 'backup': ANC['decision'], 'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'cpuPreviewOnly': True}
h, n = WF.freeze(PKG, files, man, os.path.join(HERE, 'p7_README_pad_supports.md'))
print('FROZEN', PKG, 'SHA256SUMS', h, 'files', n)
