# ART-SHIP-C03 candidate-p26-forward-liner (Claude, MAIN526): data files and the freeze. Usage: python p26_package.py <work> <shared work> "<accepted top heading prefix>"
import sys, os, json, hashlib
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import w6_freeze as F
W, SW, ACCEPT = sys.argv[1], sys.argv[2], sys.argv[3]; SHIP = os.path.dirname(HERE); GAME = os.path.abspath(os.path.join(SHIP, '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
TOP = F.guard_top(LAB, (ACCEPT,))
CON = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-forward-liner-main526.json'); CON_SHA = '3049334a09b9d941c6f3b2c0cf842df8757e093ce1d5d575a9a3b9c734585986'; assert sha(CON) == CON_SHA, 'MAIN526 contract changed'
CT = jl(CON); PKG = os.path.join(SHIP, 'candidate-p26-forward-liner'); DATA = os.path.join(W, 'data')
RP = jl(os.path.join(DATA, 'p26-report.json')); assert RP['attempt'] == 2 and RP['triangles'] <= CT['main']['maxTriangles']
FBX = os.path.join(W, 'fbx', 'SM_C03_ForwardLiner.fbx'); assert sha(FBX) == RP['fbx']['sha256']
EX = jl(os.path.join(DATA, 'exact-check.json')); assert all(v['properCrossings'] == 0 and v['coplanarOverlaps'] == 0 for v in EX['meshes'].values())
RG = jl(os.path.join(W, 'ray-guard.json')); assert all(v['protectedRaysChanged'] == 0 and v['linerBackHits'] == 0 and v['residualInBoundsRays'] <= 1 for v in RG['views'].values())
DK = jl(os.path.join(SW, 'dark-surfaces.json')); assert not DK['assetDefectsFound']
asm = {'schema': 'c03-p26-assembly/1', 'add': {'id': 'SM_C03_ForwardLiner', 'fbx': 'fbx/SM_C03_ForwardLiner.fbx', 'sha256': RP['fbx']['sha256'], 'triangles': RP['triangles'], 'suggestedPath': '/Game/Wayfarer/Inspection526/C03ForwardLiner/SM_C03_ForwardLiner'},
       'row': 'scene.meshes: one new row, parent = ship root, transform as SM_C03_Interior / SM_C03_CockpitClosure (FBX Lcl Rotation 0, 0, 180 = the ship origin), no light / mechanism / collision row',
       'material': {'slot': 'mat_0028', 'bind': CT['main']['material'], 'uv0': RP['fbx']['uv0']}, 'collision': 'NoCollision', 'import': 'Import Normals; UVMap + UV1; no new texture', 'unchanged': 'Hull, Interior, P24 closure and every other installed asset'}
json.dump(asm, open(os.path.join(DATA, 'assembly.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
rb = {'schema': 'c03-p26-rollback/1', 'rollback': 'remove the SM_C03_ForwardLiner row from scene.meshes (and the imported asset if wanted); nothing else references it', 'unchanged': 'every installed mesh, material, texture, light, collision and mechanism; P24 and all frozen packages'}
json.dump(rb, open(os.path.join(DATA, 'rollback.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
srcs = {'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-SHIP-C03-forward-liner-main526.json', 'sha256': CON_SHA}, 'sources': [{'path': os.path.relpath(s['path'], GAME).replace(os.sep, '/'), 'sha256': sha(s['path']), 'matchesContract': sha(s['path']) == s['sha256']} for s in CT['sources']]}
assert all(s['matchesContract'] for s in srcs['sources'])
json.dump(srcs, open(os.path.join(DATA, 'sources.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = {'fbx/SM_C03_ForwardLiner.fbx': FBX, 'data/p26-report.json': os.path.join(DATA, 'p26-report.json'), 'data/exact-check.json': os.path.join(DATA, 'exact-check.json'), 'data/ray-guard.json': os.path.join(W, 'ray-guard.json'),
         'data/cavity-before.json': os.path.join(SW, 'cavity-base.json'), 'data/residual-paths.json': os.path.join(W, 'residual-paths.json'), 'data/assembly.json': os.path.join(DATA, 'assembly.json'), 'data/rollback.json': os.path.join(DATA, 'rollback.json'),
         'data/sources.json': os.path.join(DATA, 'sources.json'), 'reports/nose-sections.json': os.path.join(SW, 'survey.json'), 'reports/render-report.json': os.path.join(W, 'render-report-final.json'), 'reports/visual-diff.json': os.path.join(W, 'visual-diff.json'),
         'blend/C03_p26_forward_liner.blend': os.path.join(W, 'blend', 'C03_p26_forward_liner.blend'), 'backup/dark-surfaces.json': os.path.join(SW, 'dark-surfaces.json')}
for st in ('before', 'after'):
    p = os.path.join(W, 'views', 'C03P26_approach_%s.png' % st); assert Image.open(p).size == (1280, 720); files['views/C03P26_approach_%s.png' % st] = p
files |= {'source/' + f: os.path.join(HERE, f) for f in ('p26_survey.py', 'p26_yslice.py', 'p26_rays.py', 'p26_cavity.py', 'p26_build.py', 'p26_exact.py', 'p26_verify.py', 'p26_render.py', 'p26_dark.py', 'p26_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'attempts-p26.json', 'README-p26.md')}
man = {'package': 'ART-SHIP-C03-playable-v1/candidate-p26-forward-liner', 'task': 'MAIN526 P26 forward nose liner (new SM_C03_ForwardLiner) + backup read-only dark-surface table',
       'contract': srcs['contract'], 'dispatch': TOP, 'triangles': RP['triangles'], 'byPart': RP['byPart'], 'attempt': '2 of 2 (attempt 1 rejected by the exact check, no image)', 'views': '1 pair x 720p (approach), P22 camera, FOV 76, explicit back-face culling',
       'rays': {vn: {k: v[k] for k in ('cavityBefore', 'cavityAfter', 'linerFrontHits', 'protectedRaysChanged', 'residualInBoundsRays', 'residualOutOfBoundsRays')} for vn, v in RG['views'].items()}, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-p26.md')); print('P26_PACKAGE_OK', n, 'files SHA256SUMS', s)
