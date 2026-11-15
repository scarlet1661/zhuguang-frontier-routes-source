# ART-SHIP-C03 candidate-p27-side-liner (Claude, MAIN527): data files and the freeze. Usage: python p27_package.py <work> <shared work> "<accepted top heading prefix>"
import sys, os, json, hashlib
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import w6_freeze as F
W, SW, ACCEPT = sys.argv[1], sys.argv[2], sys.argv[3]; SHIP = os.path.dirname(HERE); GAME = os.path.abspath(os.path.join(SHIP, '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
TOP = F.guard_top(LAB, (ACCEPT,))
CON = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-side-liner-main527.json'); CON_SHA = 'd418f6d8cbc2746ce9d77c34b619f5df5ac461c0ec712dfb23732a9dd32f4b9c'; assert sha(CON) == CON_SHA, 'MAIN527 P27 contract changed'
CT = jl(CON); PKG = os.path.join(SHIP, 'candidate-p27-side-liner'); DATA = os.path.join(W, 'data')
RP = jl(os.path.join(DATA, 'p27-report.json')); assert RP['attempt'] == 1 and RP['triangles'] <= CT['main']['maxTriangles']
FBX = os.path.join(W, 'fbx', 'SM_C03_StarboardLiner.fbx'); assert sha(FBX) == RP['fbx']['sha256']
EX = jl(os.path.join(DATA, 'exact-check.json')); assert all(v['properCrossings'] == 0 and v['coplanarOverlaps'] == 0 for v in EX['meshes'].values())
RG = jl(os.path.join(W, 'ray-guard.json')); assert all(v['protectedRaysChanged'] == 0 and v['linerBackHits'] == 0 and v['residualInBoundsRays'] == 0 for v in RG['views'].values())
GQ = jl(os.path.join(SW, 'glass-quantum-map.json')); assert GQ['glass']['toInspectNatively'] and GQ['quantum']['toInspectNatively']
asm = {'schema': 'c03-p27-assembly/1', 'add': {'id': 'SM_C03_StarboardLiner', 'fbx': 'fbx/SM_C03_StarboardLiner.fbx', 'sha256': RP['fbx']['sha256'], 'triangles': RP['triangles'], 'suggestedPath': '/Game/Wayfarer/Inspection527/C03StarboardLiner/SM_C03_StarboardLiner'},
       'row': 'scene.meshes: one new row, parent = ship root, transform as SM_C03_Interior / SM_C03_CockpitClosure / SM_C03_ForwardLiner (FBX Lcl Rotation 0, 0, 180 = the ship origin), no light / mechanism / collision row',
       'material': {'slot': 'mat_0028', 'bind': CT['main']['material'], 'uv0': RP['fbx']['uv0']}, 'collision': 'NoCollision', 'import': 'Import Normals; UVMap + UV1; no new texture', 'unchanged': 'Hull, Interior, P24 closure, P26 forward liner and every other installed asset'}
json.dump(asm, open(os.path.join(DATA, 'assembly.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
rb = {'schema': 'c03-p27-rollback/1', 'rollback': 'remove the SM_C03_StarboardLiner row from scene.meshes (and the imported asset if wanted); nothing else references it', 'unchanged': 'every installed mesh, material, texture, light, collision and mechanism; P24 / P26 and all frozen packages'}
json.dump(rb, open(os.path.join(DATA, 'rollback.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
srcs = {'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-SHIP-C03-side-liner-main527.json', 'sha256': CON_SHA},
        'sources': [{'path': os.path.relpath(s['path'], GAME).replace(os.sep, '/'), 'sha256': sha(s['path']), 'matchesContract': sha(s['path']) == s['sha256']} for s in CT['sources'] + CT['backup']['sources']]}
assert all(s['matchesContract'] for s in srcs['sources'])
json.dump(srcs, open(os.path.join(DATA, 'sources.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = {'fbx/SM_C03_StarboardLiner.fbx': FBX, 'data/p27-report.json': os.path.join(DATA, 'p27-report.json'), 'data/exact-check.json': os.path.join(DATA, 'exact-check.json'), 'data/ray-guard.json': os.path.join(W, 'ray-guard.json'),
         'data/assembly.json': os.path.join(DATA, 'assembly.json'), 'data/rollback.json': os.path.join(DATA, 'rollback.json'), 'data/sources.json': os.path.join(DATA, 'sources.json'),
         'reports/starboard-sections.json': os.path.join(SW, 'survey.json'), 'reports/render-report.json': os.path.join(W, 'render-report-final.json'), 'reports/visual-diff.json': os.path.join(W, 'visual-diff.json'),
         'blend/C03_p27_side_liner.blend': os.path.join(W, 'blend', 'C03_p27_side_liner.blend'), 'backup/glass-quantum-map.json': os.path.join(SW, 'glass-quantum-map.json'), 'backup/glass-quantum-map.md': os.path.join(HERE, 'glass-quantum-map.md')}
for st in ('before', 'after'):
    p = os.path.join(W, 'views', 'C03P27_approach_%s.png' % st); assert Image.open(p).size == (1280, 720); files['views/C03P27_approach_%s.png' % st] = p
files |= {'source/' + f: os.path.join(HERE, f) for f in ('p27_survey.py', 'p27_build.py', 'p27_exact.py', 'p27_rays.py', 'p27_verify.py', 'p27_render.py', 'p27_glass_quantum.py', 'p27_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'glass-quantum-map.md', 'README-p27.md')}
man = {'package': 'ART-SHIP-C03-playable-v1/candidate-p27-side-liner', 'task': 'MAIN527 P27 starboard cockpit liner (new SM_C03_StarboardLiner) + backup read-only glass / quantum occlusion map',
       'contract': srcs['contract'], 'dispatch': TOP, 'triangles': RP['triangles'], 'attempt': '1 of 2', 'views': '1 pair x 720p (approach), P22 camera, FOV 76, explicit back-face culling',
       'rays': {vn: {k: v[k] for k in ('cavityBefore', 'cavityAfter', 'linerFrontHits', 'protectedRaysChanged')} for vn, v in RG['views'].items()}, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-p27.md')); print('P27_PACKAGE_OK', n, 'files SHA256SUMS', s)
