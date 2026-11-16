# ART-WORLD-14 candidate-pad-supports-p0 (Claude, MAIN577 stage 3): freeze once - the two pad side foundation FBX, assembly.json (rows, slots, axis witnesses, rollback),
# the build / Blender / visibility / render reports with the 720p change metric, the one near-exterior CPU pair and the read-only backup anchors table.
# Usage: python p7_package.py <work dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as WF
WORK = sys.argv[1]; GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-pad-supports-main577.json'); CT = jl(CONP); O = CT['output']
PKG = os.path.join(O['root'], O['candidate']); assert os.path.normcase(os.path.join(O['root'], O['source'])) == os.path.normcase(HERE)
TOP = WF.guard_top(LAB, ['## MAIN577'])
REP = jl(os.path.join(WORK, 'build-report.json')); CHK = jl(os.path.join(WORK, 'check-blender.json')); RR = jl(os.path.join(WORK, 'views', 'render-report.json')); VIS = jl(os.path.join(WORK, 'visibility.json'))
ANC = jl(os.path.join(WORK, 'backup', 'anchors-table.json'))
assert REP['contract']['sha256'] == sha(CONP) and CHK['allPass'] and REP['coplanar']['stray'] == 0 and set(RR['views']) == {'near-exterior'} and VIS['views']['berth-wide']['unoccluded'] == 0
assert REP['budget']['triangles'] <= CT['main']['budget']['trianglesTotalMax'] and ANC['contract']['sha256'] == sha(CONP)
for m in REP['meshes'].values(): assert sha(os.path.join(WORK, *m['fbx'].split('/'))) == m['sha256'] and m['openEdges'] == 0
P = os.path.join(WORK, 'views'); a = np.asarray(Image.open(os.path.join(P, 'P7M_near-exterior_after.png')).convert('RGB')).astype(int); b = np.asarray(Image.open(os.path.join(P, 'P7M_near-exterior_before.png')).convert('RGB')).astype(int)
d = np.abs(a - b).max(2); ys, xs = np.where(d > 6)
MET = {'schema': 'p7-metrics/1', 'view': 'near-exterior (MAIN576 r3 ordinary camera, CPU preview 1280 x 720)', 'pixelsChangedOver6': int((d > 6).sum()), 'pixelsChangedOver12': int((d > 12).sum()),
       'changedBox720': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())], 'perSide': {}, 'berthWide': VIS['decision']['berth-wide']}
for side, (x0, x1) in (('N (screen left)', (690, 760)), ('S (screen right)', (900, 975))):
    m = d[:, x0:x1] > 6; MET['perSide'][side] = {'changed': int(m.sum()), 'rows': [int(np.where(m.any(1))[0].min()), int(np.where(m.any(1))[0].max())],
                                                  'slitMeanBefore': b[193:196, x0:x1].reshape(-1, 3).mean(0).round(1).tolist(), 'slitMeanAfter': a[193:196, x0:x1].reshape(-1, 3).mean(0).round(1).tolist()}
MET['reading'] = 'the black slit under both pad side ends (rows 192-195) becomes a grey grounded base mass (mean ~10 -> ~50) with the darker shadowed cap / frames above it; the open centre is the approach channel (keep-clear) and stays open'
json.dump(MET, open(os.path.join(WORK, 'metrics.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = {'assembly.json': os.path.join(WORK, 'assembly.json'), 'reports/metrics.json': os.path.join(WORK, 'metrics.json'), 'reports/visibility.json': os.path.join(WORK, 'visibility.json'), 'backup/anchors-table.json': os.path.join(WORK, 'backup', 'anchors-table.json')}
for m in REP['meshes'].values(): files[m['fbx']] = os.path.join(WORK, *m['fbx'].split('/'))
for s in ('before', 'after'): files['views/P7M_near-exterior_%s.png' % s] = os.path.join(P, 'P7M_near-exterior_%s.png' % s)
for f in ('build-report.json', 'check-blender.json'): files['reports/' + f] = os.path.join(WORK, f)
files['reports/render-report.json'] = os.path.join(P, 'render-report.json')
SRC = ['p7_build.py', 'p7_render.py', 'p7_check_bl.py', 'p7_visibility.py', 'p7_anchors.py', 'p7_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'p7_README_pad_supports.md']
for f in SRC: files['source/' + f] = os.path.join(HERE, f)
man = {'package': 'ART-WORLD-14-belt-environment-v1/' + O['candidate'], 'task': 'MAIN577 stage 3 (Claude): pad side foundations + read-only scale anchors', 'attempt': '1 of 2 (stopped: the grounded side ends read at the normal near-exterior camera)',
       'artRequestsTop': TOP, 'artRequestsSha256': sha(os.path.join(LAB, 'Docs', 'ArtRequests.md')), 'contract': {'path': rel(CONP), 'sha256': sha(CONP)},
       'sourceDirectory': 'ART-WORLD-14-belt-environment-v1/' + O['source'], 'sourceSha256': {f: sha(os.path.join(HERE, f)) for f in SRC},
       'budget': {'meshes': '%d / %d' % (REP['budget']['meshes'], CT['main']['budget']['meshesMax']), 'instances': '%d / %d' % (REP['budget']['instances'], CT['main']['budget']['instancesMax']),
                  'triangles': '%d / %d' % (REP['budget']['triangles'], CT['main']['budget']['trianglesTotalMax']), 'newTextures': 0, 'newMaterials': 0, 'newLights': 0},
       'cpuPairs720': 1, 'backup': ANC['decision'], 'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'cpuPreviewOnly': True}
h, n = WF.freeze(PKG, files, man, os.path.join(HERE, 'p7_README_pad_supports.md'))
print('FROZEN', PKG, 'SHA256SUMS', h, 'files', n, 'metrics', MET['pixelsChangedOver6'], MET['perSide'])
