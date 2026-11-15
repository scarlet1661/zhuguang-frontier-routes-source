# ART-WORLD-07 candidate-wall-skins-p0 (Claude, MAIN533): freeze. Usage: python w07w_package.py <work root> "<accepted top heading prefix>"
import sys, os, json, hashlib
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import w6_freeze as F
R, ACCEPT = sys.argv[1], sys.argv[2]; W = os.path.join(R, 'a1'); GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
TOP = F.guard_top(LAB, (ACCEPT,))
CON = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-07-wall-skins-main533.json'); CON_SHA = '60d62bac82e87fc01e395b2f2139eab3d7f6d492472dde518b1dbb37c867eb06'; assert sha(CON) == CON_SHA, 'MAIN533 contract changed'
CT = json.load(open(CON, encoding='utf-8-sig')); PKG = os.path.join(GA, 'ART-WORLD-07-meadow-identity-v1', 'candidate-wall-skins-p0'); D = os.path.join(W, 'data')
BR = jl(os.path.join(D, 'build-report.json')); FD = jl(os.path.join(D, 'fbx-diff.json')); assert BR['newTriangles'] == 0 and BR['newTextures'] == 0
for k, v in FD.items(): assert sha(os.path.join(W, 'fbx', k)) == v['candidate']['sha256'] and v['onlyUVMapLayersOfTheListedNodes']
BEN = jl(os.path.join(W, 'benefit.json')); GH = jl(os.path.join(R, 'greenhouse-map.json')); assert GH['allNativeMeshesPresent'] and not GH['recoveryChain']['visualFileHits']
srcs = [{'path': s['path'], 'sha256': sha(os.path.join(GAME, *s['path'].split('/'))), 'matchesContract': sha(os.path.join(GAME, *s['path'].split('/'))) == s['sha256']} for s in CT['inputs']]; assert all(s['matchesContract'] for s in srcs)
json.dump({'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-WORLD-07-wall-skins-main533.json', 'sha256': CON_SHA}, 'inputs': srcs}, open(os.path.join(D, 'sources.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = {'fbx/batch_008.fbx': os.path.join(W, 'fbx', 'batch_008.fbx'), 'fbx/batch_009.fbx': os.path.join(W, 'fbx', 'batch_009.fbx'), 'data/fbx-diff.json': os.path.join(D, 'fbx-diff.json'), 'data/materials.json': os.path.join(D, 'materials.json'),
         'data/build-report.json': os.path.join(D, 'build-report.json'), 'data/benefit.json': os.path.join(W, 'benefit.json'), 'data/visibility.json': os.path.join(R, 'visibility.json'), 'data/sources.json': os.path.join(D, 'sources.json'),
         'data/render-report.json': os.path.join(W, 'render-report.json'), 'backup/greenhouse-map.json': os.path.join(R, 'greenhouse-map.json')}
for st in ('before', 'after'):
    p = os.path.join(W, 'views', 'W07W_meadow95m_%s.png' % st); assert Image.open(p).size == (1280, 720); files['views/W07W_meadow95m_%s.png' % st] = p
files |= {'source/' + f: os.path.join(HERE, f) for f in ('w07w_build.py', 'w07w_render.py', 'w07w_greenhouse.py', 'w07w_package.py', 'w07c_scene.py', 'w07c_visibility.py', 'k6_fbxio.py', 'w6_freeze.py', 'README-w07w.md')}
man = {'package': 'ART-WORLD-07-meadow-identity-v1/candidate-wall-skins-p0', 'task': 'MAIN533 four meadow wall skins continuous material (UV0 only, reused MAIN531 textures, 1 private MI) + backup greenhouse map', 'contract': {'sha256': CON_SHA}, 'dispatch': TOP,
       'nodes': BR['run'], 'attempt': '1 of 2', 'newTriangles': 0, 'newTextures': 0, 'privateMI': 1, 'benefit': {k: BEN[k] for k in ('skinPx', 'skinLitPx', 'changed>2 in skins', 'changed>6 in skins', 'changed>2 outside')}, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-w07w.md')); print('W07W_PACKAGE_OK', n, 'files SHA256SUMS', s)
