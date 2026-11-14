# ART-SHIP-C03 candidate-p23-cockpit-closure (Claude, MAIN517): data files and the freeze. Usage: python p23_package.py <work> <rays work> <light work> "<accepted top heading prefix>"
import sys, os, json, hashlib
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import w6_freeze as F
W, RW, LW, ACCEPT = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]; SHIP = os.path.dirname(HERE); GAME = os.path.abspath(os.path.join(SHIP, '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
TOP = F.guard_top(LAB, (ACCEPT,))
CON = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-cockpit-closure-main517.json'); CON_SHA = '5b441ef57dedc93f87c9c594954a95ccc35bb13c1a4c0538c4930279db79b5da'; assert sha(CON) == CON_SHA, 'MAIN517 contract changed'
PKG = os.path.join(SHIP, 'candidate-p23-cockpit-closure'); RP = jl(os.path.join(W, 'data', 'p23-report.json')); assert RP['attempt'] == 2; C = RP['checks']
PR = jl(os.path.join(W, 'data', 'ray-protection.json')); assert all(v['protectedRaysChanged'] == 0 for v in PR['views'].values())
assert C['sectionSegmentsInsideOutline'] == 0 and all(v['intersectingFaces'] == 0 for v in C['clearance3d'].values()) and C['triangles'] <= 96
FBX = os.path.join(W, 'fbx', 'SM_C03_CockpitClosure.fbx'); assert sha(FBX) == C['fbx']['sha256']; DATA = os.path.join(W, 'data')
asm = {'schema': 'c03-p23-assembly/1', 'row': {'id': 'SM_C03_CockpitClosure', 'path': '/Game/Wayfarer/Inspection517/C03Closure/Meshes/SM_C03_CockpitClosure.SM_C03_CockpitClosure (suggested isolation path)'},
       'add': 'append this row to scene.meshes of Content/Vessels/C03/bindings.json; no parents entry (attached to the ship root like SM_C03_Interior); no box / convex / mechanism / light row',
       'transform': 'identity relative to the ship root: the FBX model carries only Lcl Rotation (0, 0, 180) - the same model transform as SM_C03_Interior - and vertices in ship centimetres',
       'material': {'slot': 'mat_0028', 'bind': 'the Interior mat_0028 instance currently installed (MAIN517: the P22 private MI_C03_P22_Interior_mat_0028; the P8 MI_C03_Interior_mat_0028 works the same) - UV0 samples only the P8 riser swatch (row 780, col 1991), identical in the P8 and P22 maps', 'newTextures': 0, 'newSlots': 0, 'newMaterials': 0},
       'collision': 'none (NoCollision; the wall is ahead of the console and outside every walk / ingress path)', 'castShadow': 'default; the wall faces aft, X 933.5, Z 100-205', 'import': 'Import Normals; combine meshes; the FBX has UVMap and UV1 like the other C-03 meshes',
       'fbx': {'file': 'fbx/SM_C03_CockpitClosure.fbx', 'sha256': C['fbx']['sha256'], 'triangles': C['triangles'], 'vertices': C['vertices']}}
json.dump(asm, open(os.path.join(DATA, 'assembly.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
rb = {'schema': 'c03-p23-rollback/1', 'rollback': 'remove the SM_C03_CockpitClosure row from scene.meshes (and the imported asset if wanted); nothing else references it', 'unchanged': 'every installed mesh, material, texture, light, collision and mechanism; P22 and all frozen packages'}
json.dump(rb, open(os.path.join(DATA, 'rollback.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
srcs = {'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-SHIP-C03-cockpit-closure-main517.json', 'sha256': CON_SHA}}
for k, p in (('p22Interior', os.path.join(SHIP, 'candidate-p22-cockpit-surfaces', 'fbx', 'SM_C03_Interior.fbx')), ('p18r1Hull', os.path.join(SHIP, 'candidate-p18-hull-nozzles-r1', 'fbx', 'SM_C03_Hull.fbx')), ('glass', os.path.join(SHIP, 'staging-p0', 'fbx', 'SM_C03_Glass.fbx')),
             ('p8Deck', os.path.join(SHIP, 'candidate-p8-interior-material', 'fbx', 'SM_C03_Deck.fbx')), ('template', os.path.join(SHIP, 'candidate-p7-exterior-material', 'fbx', 'SM_C03_CargoDoor_Fore.fbx'))): srcs[k] = {'path': os.path.relpath(p, GAME).replace(os.sep, '/'), 'sha256': sha(p)}
json.dump(srcs, open(os.path.join(DATA, 'sources.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = {'fbx/SM_C03_CockpitClosure.fbx': FBX, 'data/p23-report.json': os.path.join(DATA, 'p23-report.json'), 'data/ray-protection.json': os.path.join(DATA, 'ray-protection.json'), 'data/assembly.json': os.path.join(DATA, 'assembly.json'),
         'data/rollback.json': os.path.join(DATA, 'rollback.json'), 'data/sources.json': os.path.join(DATA, 'sources.json'), 'data/attempts.json': os.path.join(HERE, 'attempts-p23.json'),
         'reports/render-report.json': os.path.join(W, 'render-report-final.json'), 'reports/visual-diff.json': os.path.join(W, 'visual-diff.json'), 'blend/C03_p23_cockpit_closure.blend': os.path.join(W, 'blend', 'C03_p23_cockpit_closure.blend'),
         'backup/lighting-scope.json': os.path.join(LW, 'lighting-scope.json')}
for v in ('approach', 'seated'):
    for st in ('before', 'after'):
        p = os.path.join(W, 'views', 'C03P23_%s_%s.png' % (v, st)); assert Image.open(p).size == (1280, 720); files['views/C03P23_%s_%s.png' % (v, st)] = p
files |= {'source/' + f: os.path.join(HERE, f) for f in ('p23_rays.py', 'p23_build.py', 'p23_verify.py', 'p23_clearance.py', 'p23_render.py', 'p23_diff.py', 'p23_light_scope.py', 'p23_stair.py', 'p23_lighting_backup.py', 'p23_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'attempts-p23.json', 'README-p23.md')}
man = {'package': 'ART-SHIP-C03-playable-v1/candidate-p23-cockpit-closure', 'task': 'MAIN517 P23 independent cockpit forward closure + backup read-only cockpit light calibration map',
       'contract': srcs['contract'], 'dispatch': TOP, 'newMesh': 'SM_C03_CockpitClosure', 'triangles': C['triangles'], 'attempt': '2 of 2 (attempt 1 rays only, no image)', 'views': '2 pairs x 720p (approach, seated), P22 cameras, FOV 76',
       'rayProtection': {vn: {k: v[k] for k in ('cavityBefore', 'cavityAfter', 'cavityClosedShare', 'protectedRaysChanged')} for vn, v in PR['views'].items()}, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-p23.md')); print('P23_PACKAGE_OK', n, 'files SHA256SUMS', s)
