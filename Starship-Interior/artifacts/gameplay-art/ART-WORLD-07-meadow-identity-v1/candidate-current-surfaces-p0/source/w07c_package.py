# ART-WORLD-07 candidate-current-surfaces-p0 (Claude, MAIN531): freeze attempt 2. Usage: python w07c_package.py <work root> "<accepted top heading prefix>"
import sys, os, json, hashlib, shutil
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import w6_freeze as F
R, ACCEPT = sys.argv[1], sys.argv[2]; W = os.path.join(R, 'a2'); GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
TOP = F.guard_top(LAB, (ACCEPT,))                                                             # a tuple: a bare string would match any first character
CON = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-07-visible-surfaces-main531.json'); CON_SHA = 'ac1cf7c7ccd4d6ea4c81e2ac171c706c3313b1c042c716ce62493c044832c3a4'; assert sha(CON) == CON_SHA, 'MAIN531 contract changed'
CT = json.load(open(CON, encoding='utf-8-sig')); PKG = os.path.join(GA, 'ART-WORLD-07-meadow-identity-v1', 'candidate-current-surfaces-p0'); D = os.path.join(W, 'data')
BR = jl(os.path.join(D, 'build-report.json')); FD = jl(os.path.join(D, 'fbx-diff.json')); assert BR['attempt'] == 2 and BR['newTriangles'] == 0 and FD['onlyUVMapLayers'] and sha(os.path.join(W, 'fbx', 'batch_008.fbx')) == FD['candidate']['sha256']
for t in ('BC', 'ORM'): assert Image.open(os.path.join(W, 'textures', 'T_W07_FreightCore_%s.png' % t)).size == (1024, 1024)
srcs = [{'path': s['path'], 'sha256': sha(os.path.join(GAME, *s['path'].split('/'))), 'matchesContract': sha(os.path.join(GAME, *s['path'].split('/'))) == s['sha256']} for s in CT['inputs']]; assert all(s['matchesContract'] for s in srcs)
json.dump({'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-07-visible-surfaces-main531.json', 'sha256': CON_SHA}, 'inputs': srcs}, open(os.path.join(D, 'sources.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
att = {'limit': 2, 'attempts': [{'n': 1, 'seamRib': [-0.30, -0.45], 'result': jl(os.path.join(R, 'a1', 'benefit.json')), 'verdict': 'seams ~10 / 255 below the panel in the lit band: too faint'},
                                 {'n': 2, 'seamRib': [-0.55, -0.65], 'seamWidthM': 0.14, 'result': jl(os.path.join(W, 'benefit.json')), 'verdict': 'the 4 m panel rhythm reads in the lit band; modest overall (core mostly in shadow in this frame); delivered'}], 'third': 'not made (contract limit)'}
json.dump(att, open(os.path.join(D, 'attempts.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
sj = jl(os.path.join(R, 'scene.json')); sj.pop('perPart', None); json.dump(sj, open(os.path.join(D, 'scene-summary.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = {'fbx/batch_008.fbx': os.path.join(W, 'fbx', 'batch_008.fbx'), 'textures/T_W07_FreightCore_BC.png': os.path.join(W, 'textures', 'T_W07_FreightCore_BC.png'), 'textures/T_W07_FreightCore_ORM.png': os.path.join(W, 'textures', 'T_W07_FreightCore_ORM.png'),
         'data/selection.json': os.path.join(D, 'selection.json'), 'data/fbx-diff.json': os.path.join(D, 'fbx-diff.json'), 'data/materials.json': os.path.join(D, 'materials.json'), 'data/build-report.json': os.path.join(D, 'build-report.json'),
         'data/visibility.json': os.path.join(R, 'visibility.json'), 'data/scene.json': os.path.join(D, 'scene-summary.json'), 'data/benefit-a1.json': os.path.join(R, 'a1', 'benefit.json'), 'data/benefit-a2.json': os.path.join(W, 'benefit.json'),
         'data/attempts.json': os.path.join(D, 'attempts.json'), 'data/sources.json': os.path.join(D, 'sources.json'), 'data/render-report.json': os.path.join(W, 'render-report.json'), 'backup/reuse.json': os.path.join(R, 'reuse.json')}
for st in ('baseline', 'candidate'):
    p = os.path.join(W, 'views', 'W07C_meadow95m_%s.png' % st); assert Image.open(p).size == (1280, 720); files['views/W07C_meadow95m_%s.png' % st] = p
files |= {'source/' + f: os.path.join(HERE, f) for f in ('w07c_scene.py', 'w07c_visibility.py', 'w07c_build.py', 'w07c_render.py', 'w07c_reuse.py', 'w07c_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'README-w07c.md')}
man = {'package': 'ART-WORLD-07-meadow-identity-v1/candidate-current-surfaces-p0', 'task': 'MAIN531 current meadow FreightCore texture-only segment + backup reuse table', 'contract': {'sha256': CON_SHA}, 'dispatch': TOP, 'selected': ['wpart_01464'],
       'attempt': '2 of 2', 'newTriangles': 0, 'privateMI': 1, 'textures': 2, 'views': '1 pair x 720p, historical meadow_95m_default, CPU', 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-w07c.md')); print('W07C_PACKAGE_OK', n, 'files SHA256SUMS', s)
