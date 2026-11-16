# ART-WORLD-14 candidate-surface-p2 (Claude, MAIN577 E577-01): freeze once - the three p2 T_W14_RockFace textures (texture-only increment for the frozen p1 mesh),
# binding.json (swap the three textures of MI_W14_RockFace; p1 FBX referenced by SHA, not copied; rollback = the p1 textures), texture / fold / render reports, one 720p CPU pair.
# Usage: python s6_package.py <work dir>   (<work dir>/tex_p2, <work dir>/views)
import sys, os, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w6_freeze as WF
WORK = sys.argv[1]; GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-surface-readability-main577.json'); REVP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-surface-main577-review.json')
REV = jl(REVP); P1 = os.path.join(HERE, '..', 'candidate-surface-p1'); PKG = os.path.abspath(os.path.join(HERE, '..', 'candidate-surface-p2'))
assert sha(os.path.join(P1, 'SHA256SUMS.txt')) == REV['packageSha256sums']
TOP = WF.guard_top(LAB, ['## MAIN577', '## MAIN578'])
TX = jl(os.path.join(WORK, 'tex_p2', 'texture-report.json')); RR = jl(os.path.join(WORK, 'views', 'render-report.json')); FM = TX['foldMetrics']
assert set(RR['views']) == {'near-exterior'} and FM['p2']['128']['neighbourPairsOver8deg'] < FM['p1']['128']['neighbourPairsOver8deg'] / 4
TEX = ['T_W14_RockFace_BC.png', 'T_W14_RockFace_N.png', 'T_W14_RockFace_ORM.png']
P1B = jl(os.path.join(P1, 'binding.json'))
binding = {'schema': 's6-binding/1', 'task': 'MAIN577 E577-01 texture-only repair (attempt 2 of 2)', 'review': {'path': rel(REVP), 'sha256': sha(REVP)}, 'contract': {'path': rel(CONP), 'sha256': sha(CONP)},
           'mesh': {'package': 'ART-WORLD-14-belt-environment-v1/candidate-surface-p1', 'sha256sums': REV['packageSha256sums'], 'fbx': P1B['replace']['fbx'], 'fbxSha256': P1B['replace']['fbxSha256'], 'changed': False},
           'material': {'mi': P1B['slots'][0]['material'], 'change': 'swap its three textures for the p2 files below; parameters, parent, slot 1 MI_W11_CutFace, UV0 and the mesh unchanged'},
           'textures': {t: {'file': 'textures/' + t, 'sha256': sha(os.path.join(WORK, 'tex_p2', t)), 'replaces': {'file': 'candidate-surface-p1/textures/' + t, 'sha256': sha(os.path.join(P1, 'textures', t))}} for t in TEX},
           'why_all_three': 'the joint layout changed: N carries it, BC darkens the same joints and ORM puts AO in the same grooves, so the three layers stay coherent',
           'memoryBytesWithMips': TX['memoryBytesWithMips'], 'rollback': 'put the three p1 textures back on the MI; nothing else changed'}
json.dump(binding, open(os.path.join(WORK, 'binding.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = {'binding.json': os.path.join(WORK, 'binding.json')}
for t in TEX: files['textures/' + t] = os.path.join(WORK, 'tex_p2', t)
for s in ('before', 'after'): files['views/S6M_near-exterior_%s.png' % s] = os.path.join(WORK, 'views', 'S6M_near-exterior_%s.png' % s)
files['reports/texture-report.json'] = os.path.join(WORK, 'tex_p2', 'texture-report.json'); files['reports/fold-metrics.json'] = os.path.join(WORK, 'tex_p2', 'fold-metrics.json'); files['reports/render-report.json'] = os.path.join(WORK, 'views', 'render-report.json')
SRC = ['s6_texture.py', 's6_render.py', 's6_package.py', 'w6_freeze.py', 's6_README_surface.md']
for f in SRC: files['source/' + f] = os.path.join(HERE, f)
man = {'package': 'ART-WORLD-14-belt-environment-v1/candidate-surface-p2', 'task': 'MAIN577 E577-01 (Claude)', 'attempt': '2 of 2 (clear gain; stop)', 'artRequestsTop': TOP, 'artRequestsSha256': sha(os.path.join(LAB, 'Docs', 'ArtRequests.md')),
       'review': {'path': rel(REVP), 'sha256': sha(REVP)}, 'sourceDirectory': 'ART-WORLD-14-belt-environment-v1/source-surface-p2', 'sourceSha256': {f: sha(os.path.join(HERE, f)) for f in SRC},
       'foldsOver8degAt3p2pxm': {'p1': FM['p1']['128']['neighbourPairsOver8deg'], 'p2': FM['p2']['128']['neighbourPairsOver8deg']}, 'cpuPairs720': 1,
       'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'cpuPreviewOnly': True}
h, n = WF.freeze(PKG, files, man, os.path.join(HERE, 's6_README_surface.md'))
print('FROZEN', PKG, 'SHA256SUMS', h, 'files', n)
