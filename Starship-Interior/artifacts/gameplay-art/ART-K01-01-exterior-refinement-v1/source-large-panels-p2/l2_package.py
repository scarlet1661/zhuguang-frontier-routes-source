# ART-K01-01 candidate-large-panels-p2 (Claude, MAIN577 stage 2 large panels): freeze once - the replacement part_02484 FBX, binding (replacement / import /
# rollback), the source-to-candidate change map, build report, read-only joint table (backup), 720p change metric and the one engOblique CPU pair.
# Usage: python l2_package.py <work dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as WF
WORK = sys.argv[1]; GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-K01-01-large-panels-main577.json'); CT = jl(CONP); O = CT['output']; PKG = os.path.join(O['root'], O['candidate']); MAIN = CT['main']
assert os.path.normcase(os.path.join(O['root'], O['source'])) == os.path.normcase(HERE)
TOP = WF.guard_top(LAB, ['## MAIN577', '## MAIN578'])
REP = jl(os.path.join(WORK, 'build-report.json')); JT = jl(os.path.join(WORK, 'joints-table.json'))
assert REP['contract']['sha256'] == sha(CONP) and REP['openEdges']['candidate'] == REP['openEdges']['source'] and REP['openEdges']['nonManifoldCandidate'] == 0 and not REP['neighbours']['newContactsOrWorse']
assert not REP['neighbours']['partsOnRecessedArea'] and REP['coplanar']['overlaps'] == 0 and REP['domain']['inwardOnly'] and REP['domain']['maxInwardCm'] <= MAIN['maximumInwardDepthCm'] and not JT['issues']
assert sha(os.path.join(WORK, 'fbx', 'part_02484.fbx')) == REP['mesh']['sha256'] and JT['candidate']['fbx'] == REP['mesh']['sha256']
V = os.path.join(WORK, 'views'); a = np.asarray(Image.open(os.path.join(V, 'K01LP_after_engOblique.png')).convert('RGB')).astype(int); b = np.asarray(Image.open(os.path.join(V, 'K01LP_before_engOblique.png')).convert('RGB')).astype(int)
d = np.abs(a - b).max(2); ys, xs = np.where(d > 6)
MET = {'schema': 'l2-metrics/1', 'view': 'engOblique = contract cameras.oblique (eye / target / FOV 76 verbatim), whole ship, CPU Cycles 1280 x 720, 64 samples, MAIN416 lights, AgX, exposure 0, same in both',
       'pixelsChangedOver6': int((d > 6).sum()), 'pixelsChangedOver12': int((d > 12).sum()), 'changedBox720': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
       'previousAttemptsSameView': {'p1 attempt 1 (steps, 3.5 cm)': 72, 'p1 attempt 2 (groove)': 98},
       'reading': 'a long recessed panel above the K-01 / ochre plate (sunlit lower return, shaded upper return) and a second recessed panel on the bow wedge; K-01 text, ochre band, outline and perimeter unchanged',
       'decision': 'the one approved version shows a readable panel structure at the whole-ship CPU view: delivered; ordinary 720 / 1080 client captures decide'}
json.dump(MET, open(os.path.join(WORK, 'metrics.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
binding = {'schema': 'l2-binding/1', 'task': 'MAIN577 stage 2 large panels', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)},
           'replace': {'installedAsset': MAIN['installedAsset'], 'isolatedAsset': '/Game/Wayfarer/Inspection577/K01LargePanels/Meshes/part_02484', 'fbx': 'fbx/part_02484.fbx', 'fbxSha256': REP['mesh']['sha256'],
                       'import': MAIN['importSettings'], 'transform': MAIN['sourceTransform'],
                       'slots': 'five slots, names / order unchanged; every new triangle on slot 4 mat_k01starboardhull (MI_K01StarboardHullFore with the installed MAIN550 identity BC; no new texture or material)'},
           'changedFaces': {'map': 'change-map.json', 'sourceTrianglesSplit': REP['domain']['sourceTrianglesSplit'], 'addedTriangles': REP['mesh']['added'], 'untouched': REP['identity']},
           'rollback': 'reimport / point back to the installed batch_013_part_02484 (source a98728f4); texture pages untouched'}
json.dump(binding, open(os.path.join(WORK, 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = {'binding.json': os.path.join(WORK, 'binding.json'), 'change-map.json': os.path.join(WORK, 'change-map.json'), 'fbx/part_02484.fbx': os.path.join(WORK, 'fbx', 'part_02484.fbx'),
         'reports/build-report.json': os.path.join(WORK, 'build-report.json'), 'reports/metrics.json': os.path.join(WORK, 'metrics.json'), 'backup/joints-table.json': os.path.join(WORK, 'joints-table.json'),
         'views/K01LP_engOblique_before_720.png': os.path.join(V, 'K01LP_before_engOblique.png'), 'views/K01LP_engOblique_after_720.png': os.path.join(V, 'K01LP_after_engOblique.png')}
SRC = ['l2_build.py', 'l2_joints.py', 'l2_package.py', 'h1_scene.py', 'k1_fbx.py', 'k1_mat.py', 'k6_views.json', 'k6_fbxio.py', 'w6_freeze.py', 'l2_README_large_panels.md']
for f in SRC: files['source/' + f] = os.path.join(HERE, f)
man = {'package': 'ART-K01-01-exterior-refinement-v1/' + O['candidate'], 'task': 'MAIN577 stage 2 large panels (Claude), the one user-approved version + read-only joint table', 'attempts': '1 of 1',
       'artRequestsTop': TOP, 'artRequestsSha256': sha(os.path.join(LAB, 'Docs', 'ArtRequests.md')), 'contract': {'path': rel(CONP), 'sha256': sha(CONP)},
       'sourceDirectory': 'ART-K01-01-exterior-refinement-v1/' + O['source'], 'sourceSha256': {f: sha(os.path.join(HERE, f)) for f in SRC}, 'metrics': MET,
       'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'cpuPreviewOnly': True}
h, n = WF.freeze(PKG, files, man, os.path.join(HERE, 'l2_README_large_panels.md'))
print('FROZEN', PKG, 'SHA256SUMS', h, 'files', n, 'px', MET['pixelsChangedOver6'])
