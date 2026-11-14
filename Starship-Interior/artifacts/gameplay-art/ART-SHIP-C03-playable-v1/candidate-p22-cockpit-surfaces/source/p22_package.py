# ART-SHIP-C03 candidate-p22-cockpit-surfaces (Claude, MAIN516): data files and the freeze. Usage: python p22_package.py <work> <liner work> "<accepted top heading prefix>"
import sys, os, json, hashlib
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import w6_freeze as F
W, LW, ACCEPT = sys.argv[1], sys.argv[2], sys.argv[3]; SHIP = os.path.dirname(HERE); GAME = os.path.abspath(os.path.join(SHIP, '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
TOP = F.guard_top(LAB, (ACCEPT,))
CON = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-cockpit-surface-main516.json'); CON_SHA = '443b8ece8607b933fad7438e5c2fee712b6023d69e0684d51a55cfae8b47a2f7'; assert sha(CON) == CON_SHA, 'MAIN516 contract changed'
PKG = os.path.join(SHIP, 'candidate-p22-cockpit-surfaces'); RP = jl(os.path.join(W, 'data', 'p22-report.json')); assert RP['attempt'] == 2; C = RP['checks']
assert C['changedOutsideIslands'] == 0 and C['islandsTouchingProtectedUVBoxes'] == 0 and C['protectedTexelsChanged'] == 0 and C['fbxOnlyUVMapArraysChanged']
FBX = os.path.join(W, 'fbx', 'SM_C03_Interior.fbx'); assert sha(FBX) == RP['fbx']['sha256']
T = {fn: os.path.join(W, 'textures', fn) for fn in ('T_C03_Interior_BC.png', 'T_C03_Interior_ORM.png', 'T_C03_Interior_N.png')}
for p in T.values(): im = Image.open(p); assert im.size == (2048, 2048) and im.mode == 'RGB', p
REL = lambda *p: '/'.join(('artifacts', 'gameplay-art', 'ART-SHIP-C03-playable-v1') + p); DATA = os.path.join(W, 'data')
PARENT = '/Game/Wayfarer/Inspection472/C03Interior/Materials/M_C03_Interior'
bind = {'schema': 'c03-p22-bindings/1', 'rule': 'SM_C03_Interior slot mat_0028 only -> one new private copy of the installed MI_C03_Interior_mat_0028 (same parent, same neutral parameters) reading the three P22 maps. Slots mat_0004 / mat_0000 / mat_0003 and every Deck / Cooling instance stay as installed. The FBX and the private instance must be installed together: the moved faces sample atlas texels that only the P22 maps fill.',
        'mesh': {'asset': 'SM_C03_Interior (installed /Game/Wayfarer/Inspection511/C03Cockpit/Meshes/SM_C03_Interior)', 'fbx': 'fbx/SM_C03_Interior.fbx', 'sha256': sha(FBX), 'replaces': jl(CON)['baseline']['mesh']['sha256'],
                 'changed': 'UVMap (UV0) only: %d faces of the six allowed pieces moved to new islands; vertices, indices, normals, UV1, slots, pivot unchanged' % C['movedFaces'],
                 'slots': [{'index': 0, 'slot': 'mat_0028', 'instance': 'MI_C03_P22_Interior_mat_0028 (private, new)'}, {'index': 1, 'slot': 'mat_0004', 'instance': 'MI_C03_Interior_mat_0004 (installed, unchanged)'},
                           {'index': 2, 'slot': 'mat_0003', 'instance': '/Game/Wayfarer/Materials/Instances/MI_mat_0003 (shared, protected, unchanged)'}, {'index': 3, 'slot': 'mat_0000', 'instance': 'MI_C03_Interior_mat_0000 (installed, unchanged)'}]},
        'instance': {'MI_C03_P22_Interior_mat_0028': {'parent': PARENT, 'copyOf': 'MI_C03_Interior_mat_0028', 'textures': {'BaseColor': 'T_C03_P22_Interior_BC', 'ORM': 'T_C03_P22_Interior_ORM', 'Normal': 'T_C03_P22_Interior_N'}}},
        'textures': {'T_C03_P22_Interior_BC': {'file': 'textures/T_C03_Interior_BC.png', 'sha256': sha(T['T_C03_Interior_BC.png']), 'clonedFrom': 'P8 549f2916', 'sRGB': True, 'compression': 'TC_Default (BC1, RGB)'},
                     'T_C03_P22_Interior_ORM': {'file': 'textures/T_C03_Interior_ORM.png', 'sha256': sha(T['T_C03_Interior_ORM.png']), 'clonedFrom': 'P8 8526d552', 'sRGB': False, 'compression': 'TC_Masks (no alpha)', 'channels': 'R AO, G roughness, B metallic'},
                     'T_C03_P22_Interior_N': {'file': 'textures/T_C03_Interior_N.png', 'sha256': sha(T['T_C03_Interior_N.png']), 'clonedFrom': 'P8 ffd83f03', 'sRGB': False, 'compression': 'TC_Normalmap (BC5)', 'flipGreenChannel': False, 'convention': 'DirectX',
                                                'why': 'the new islands lie in atlas space whose P8 normal texels hold dilated neighbour normals; they are set to P8 own flat value (128, 128, 255); every other texel byte-identical'}},
        'suggestedIsolationPath': '/Game/Wayfarer/Inspection516/C03CockpitSurfaces/{Meshes,Textures,Materials}'}
json.dump(bind, open(os.path.join(DATA, 'bindings.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
rb = {'schema': 'c03-p22-rollback/1', 'levels': ['1: re-import the installed P17 SM_C03_Interior (19090ea9) and keep MI_C03_Interior_mat_0028 on slot 0 - restores UV0 and sampling exactly', '2: delete the three P22 textures and the one P22 instance (nothing else references them)'],
      'unchanged': 'Deck, Cooling A / B, their instances, shared MI_mat_0003, screens, collision, lights, bindings.json'}
json.dump(rb, open(os.path.join(DATA, 'rollback.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = {'fbx/SM_C03_Interior.fbx': FBX, 'data/changed-texels.png': os.path.join(DATA, 'changed-texels.png'), 'data/p22-report.json': os.path.join(DATA, 'p22-report.json'), 'data/bindings.json': os.path.join(DATA, 'bindings.json'),
         'data/rollback.json': os.path.join(DATA, 'rollback.json'), 'data/attempts.json': os.path.join(HERE, 'attempts-p22.json'), 'data/views.json': os.path.join(W, 'views.json'), 'reports/render-report.json': os.path.join(W, 'render-report-final.json'),
         'reports/visual-diff.json': os.path.join(W, 'visual-diff.json'), 'blend/C03_p22_cockpit_surfaces.blend': os.path.join(W, 'blend', 'C03_p22_cockpit_surfaces.blend'),
         'backup/liner-scope.json': os.path.join(LW, 'out', 'liner-scope.json'), 'backup/liner-rays-summary.json': os.path.join(LW, 'out', 'liner-rays-summary.json'), 'backup/liner-seated-annotated.png': os.path.join(LW, 'out', 'liner-seated-annotated.png')}
files |= {'textures/' + k: v for k, v in T.items()}
for v in ('approach', 'seated'):
    for st in ('before', 'after'):
        p = os.path.join(W, 'views', 'C03P22_%s_%s.png' % (v, st)); assert Image.open(p).size == (1280, 720); files['views/C03P22_%s_%s.png' % (v, st)] = p
files |= {'source/' + f: os.path.join(HERE, f) for f in ('p22_build.py', 'p22_render.py', 'p22_diff.py', 'p22_check.py', 'p22_liner_rays.py', 'p22_liner_scope.py', 'p22_backup.py', 'p22_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'attempts-p22.json', 'README-p22.md')}
man = {'package': 'ART-SHIP-C03-playable-v1/candidate-p22-cockpit-surfaces', 'task': 'MAIN516 P22 cockpit material sample (seat upholstery, painted console, metal supports) + backup read-only liner study',
       'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-SHIP-C03-cockpit-surface-main516.json', 'sha256': CON_SHA}, 'dispatch': TOP, 'base': {'mesh': 'P17 SM_C03_Interior 19090ea9', 'textures': 'P8 BC 549f2916 / ORM 8526d552 / N ffd83f03'},
       'attempt': '2 of 2 (attempt 1 preview only)', 'views': '2 pairs x 720p (approach, seated), same camera / light', 'newTriangles': 0, 'newSlots': 0, 'privateInstances': 1, 'textureSets': 1,
       'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-p22.md')); print('P22_PACKAGE_OK', n, 'files SHA256SUMS', s)
