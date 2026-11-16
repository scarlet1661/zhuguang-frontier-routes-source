# ART-K01-01 candidate-hard-surface-p1 (Claude, MAIN577 stage 2): freeze once - the final replacement part_02484 FBX, changed-face map / binding / rollback,
# build reports of both attempts, the one engOblique 720p CPU pair (+ attempt-1 frame for the record) and the read-only shoulder backup (table, analysis, diagram).
# Usage: python h1_package.py <work dir> <final build subdir> <final after png>
import sys, os, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as WF
WORK, FIN, AFTER = sys.argv[1:4]; GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-K01-01-hard-surface-main577.json'); CT = jl(CONP); O = CT['output']; PKG = os.path.join(O['root'], O['candidate'])
assert os.path.normcase(os.path.join(O['root'], O['source'])) == os.path.normcase(HERE)
TOP = WF.guard_top(LAB, ['## MAIN577', '## MAIN578'])
REP = jl(os.path.join(WORK, FIN, 'build-report.json')); REP1 = jl(os.path.join(WORK, 'attempt1', 'build-report.json')); M = jl(os.path.join(WORK, 'metrics.json'))
assert REP['contract']['sha256'] == sha(CONP) and REP['openEdges']['candidate'] == REP['openEdges']['source'] and not REP['neighbours']['newContactsOrWorse']
binding = {'schema': 'h1-binding/1', 'task': 'MAIN577 stage 2 main', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)},
           'replace': {'installedAsset': CT['main']['installedAsset'], 'isolatedAsset': '/Game/Wayfarer/Inspection577/K01HardSurface/Meshes/part_02484', 'fbx': 'fbx/part_02484.fbx', 'fbxSha256': REP['mesh']['sha256'],
                       'import': CT['main']['importSettings'], 'slots': 'five slots, names / order unchanged; new wall triangles on slot 4 mat_k01starboardhull (MI_K01StarboardHullFore, installed MAIN550 identity BC kept)'},
           'changedFaces': {'sourceTrianglesEdited': REP['domain']['sourceTriangles'], 'sourceTrianglesWithMovedCorners': 'only the plate-1 triangles touching the joint vertices (see build-report)', 'addedTriangles': REP['mesh']['added'],
                            'outsideIdentity': REP['identity']},
           'rollback': 'reimport / point to the installed batch_013_part_02484 (MAIN416 / MAIN550 state); the texture pages are untouched', 'recommendation': M.get('recommendation')}
json.dump(binding, open(os.path.join(WORK, 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = {'binding.json': os.path.join(WORK, 'binding.json'), 'fbx/part_02484.fbx': os.path.join(WORK, FIN, 'fbx', 'part_02484.fbx'), 'reports/build-report.json': os.path.join(WORK, FIN, 'build-report.json'),
         'reports/attempt1-build-report.json': os.path.join(WORK, 'attempt1', 'build-report.json'), 'reports/metrics.json': os.path.join(WORK, 'metrics.json'),
         'views/K01HS_engOblique_before_720.png': os.path.join(WORK, 'views', 'K01HS_before_engOblique.png'), 'views/K01HS_engOblique_after_720.png': AFTER,
         'views/K01HS_engOblique_attempt1_after_720.png': os.path.join(WORK, 'attempt1', 'K01HS_after_engOblique.png'),
         'backup/shoulder-table.json': os.path.join(WORK, 'shoulder', 'shoulder-table.json'), 'backup/shoulder-analysis.json': os.path.join(WORK, 'shoulder', 'shoulder-analysis.json'),
         'backup/shoulder-steps.json': os.path.join(WORK, 'shoulder', 'shoulder-steps.json'), 'backup/shoulder-diagram.png': os.path.join(WORK, 'shoulder', 'shoulder-diagram.png')}
SRC = ['h1_build.py', 'h1_shoulder.py', 'h1_scene.py', 'h1_package.py', 'k1_fbx.py', 'k1_mat.py', 'k6_views.json', 'k6_fbxio.py', 'w6_freeze.py', 'h1_README_hard_surface.md']
for f in SRC: files['source/' + f] = os.path.join(HERE, f)
man = {'package': 'ART-K01-01-exterior-refinement-v1/candidate-hard-surface-p1', 'task': 'MAIN577 stage 2 main + read-only backup (Claude)', 'attempts': '2 of 2', 'artRequestsTop': TOP, 'artRequestsSha256': sha(os.path.join(LAB, 'Docs', 'ArtRequests.md')),
       'contract': {'path': rel(CONP), 'sha256': sha(CONP)}, 'sourceDirectory': 'ART-K01-01-exterior-refinement-v1/source-hard-surface-p1', 'sourceSha256': {f: sha(os.path.join(HERE, f)) for f in SRC},
       'metrics': M, 'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'cpuPreviewOnly': True}
h, n = WF.freeze(PKG, files, man, os.path.join(HERE, 'h1_README_hard_surface.md'))
print('FROZEN', PKG, 'SHA256SUMS', h, 'files', n)
