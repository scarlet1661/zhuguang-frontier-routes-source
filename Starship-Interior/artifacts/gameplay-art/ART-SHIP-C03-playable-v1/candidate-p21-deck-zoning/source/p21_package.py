# ART-SHIP-C03 candidate-p21-deck-zoning (Claude, MAIN514 backup): data files and the freeze. Usage: python p21_package.py <work dir> "<accepted top heading prefix>"
import sys, os, json, hashlib
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import w6_freeze as F
W, ACCEPT = sys.argv[1], sys.argv[2]; SHIP = os.path.dirname(HERE); GAME = os.path.abspath(os.path.join(SHIP, '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
TOP = F.guard_top(LAB, (ACCEPT,))
CON = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-surface-finish-main514.json'); CON_SHA = '60575aa7093a13ba6a9957847135e4162324a3339a377269935c677d9e5bf817'
assert sha(CON) == CON_SHA, 'MAIN514 contract changed: read it again'
PKG = os.path.join(SHIP, 'candidate-p21-deck-zoning'); TR = jl(os.path.join(W, 'data', 'tex-report.json')); assert TR['attempt'] == 2; C = TR['checks']
assert C['outsideAllowed'] == 0 and C['onlyDeckTopIslandTexels'] and C['aoChannelUnchanged'] and C['overlap']['deckSelfOverlapFaces'] == 0 and C['overlap']['deckTopTexelsInsideOtherMeshUVBoxes'] == 0
BC, ORM = os.path.join(W, 'textures', 'T_C03_Interior_BC.png'), os.path.join(W, 'textures', 'T_C03_Interior_ORM.png')
for p in (BC, ORM): im = Image.open(p); assert im.size == (2048, 2048) and im.mode == 'RGB', p
assert sha(os.path.join(W, 'views.json')) == 'a6884fb7122441ce96e799218f5d3291d377e07b6c039668abd598da569c83e3'
REL = lambda *p: '/'.join(('artifacts', 'gameplay-art', 'ART-SHIP-C03-playable-v1') + p)
PARENT = '/Game/Wayfarer/Inspection472/C03Interior/Materials/M_C03_Interior'; DATA = os.path.join(W, 'data')
bind = {'schema': 'c03-p21-bindings/1', 'rule': 'one private Deck-only instance of the installed parent on the Deck slot; the shared mat_0000 instance (also used by the Interior robot home pad) is not edited; no new shader',
        'parent': {'asset': PARENT, 'sha256': '2a580af070973fb55934912134dc88494cca5747beffdfdc2a8cf231087f8aaa'},
        'textures': {'T_C03_P21_Interior_BC': {'file': 'textures/T_C03_Interior_BC.png', 'sha256': sha(BC), 'clonedFrom': 'P8 T_C03_Interior_BC 549f2916', 'size': [2048, 2048], 'sRGB': True, 'compression': 'TC_Default (BC1, RGB)', 'lodGroup': 'TEXTUREGROUP_World'},
                     'T_C03_P21_Interior_ORM': {'file': 'textures/T_C03_Interior_ORM.png', 'sha256': sha(ORM), 'clonedFrom': 'P8 T_C03_Interior_ORM 8526d552', 'size': [2048, 2048], 'sRGB': False, 'compression': 'TC_Masks (no alpha)', 'channels': 'R AO unchanged, G roughness, B metallic'},
                     'T_C03_Interior_N': {'reuse': 'the installed P8 normal texture, unchanged', 'source': REL('candidate-p8-interior-material', 'textures', 'T_C03_Interior_N.png'), 'sha256': 'ffd83f0368b931368670f5606e889b7484d3bdb7dfabe7169de52a57d0a67a80'}},
        'instances': {'MI_C03_P21_Deck_mat_0000': {'slot': 'mat_0000', 'parent': PARENT, 'textures': {'BaseColor': 'T_C03_P21_Interior_BC', 'ORM': 'T_C03_P21_Interior_ORM', 'Normal': 'T_C03_Interior_N (installed, unchanged)'}, 'parameters': 'as the installed interior mat_0000 instance (neutral)', 'uv': 'UV0'}},
        'meshes': {'SM_C03_Deck': {'installedAsset': '/Game/Wayfarer/Inspection472/C03Interior/Meshes/SM_C03_Deck', 'fbx': REL('candidate-p8-interior-material', 'fbx', 'SM_C03_Deck.fbx'), 'sha256': 'a3d15b87e2b9ece8d2333b5d1ae3eaa841ff6f10590e6041d69ffb9874a29d65', 'meshChanged': False,
                                   'slots': [{'index': 0, 'slot': 'mat_0000', 'instance': 'MI_C03_P21_Deck_mat_0000'}]}},
        'notOnThisInstance': ['SM_C03_Interior (incl. robot_home_pad)', 'SM_C03_Cooling_A', 'SM_C03_Cooling_B'], 'suggestedIsolationPath': '/Game/Wayfarer/Inspection514/C03Deck/{Textures,Materials}'}
json.dump(bind, open(os.path.join(DATA, 'bindings.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
rb = {'schema': 'c03-p21-rollback/1', 'levels': ['1: re-bind the Deck slot mat_0000 to the installed interior mat_0000 instance (P8 maps) - nothing else changed', '2: delete the P21 textures and the one P21 instance'],
      'unchanged': 'all meshes, UVs, slots, the normal texture, Interior / Cooling instances, robot pad, collision, lights, bindings.json'}
json.dump(rb, open(os.path.join(DATA, 'rollback.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = {'textures/T_C03_Interior_BC.png': BC, 'textures/T_C03_Interior_ORM.png': ORM, 'data/changed-texels.png': os.path.join(DATA, 'changed-texels.png'), 'data/tex-report.json': os.path.join(DATA, 'tex-report.json'),
         'data/bindings.json': os.path.join(DATA, 'bindings.json'), 'data/rollback.json': os.path.join(DATA, 'rollback.json'), 'data/attempts.json': os.path.join(HERE, 'attempts-p21.json'), 'data/views.json': os.path.join(W, 'views.json'),
         'reports/render-report.json': os.path.join(W, 'render-report-final.json'), 'reports/visual-diff.json': os.path.join(W, 'visual-diff.json'), 'blend/C03_p21_deck_zoning.blend': os.path.join(W, 'blend', 'C03_p21_deck_zoning.blend')}
for st in ('before', 'after'):
    p = os.path.join(W, 'views', 'C03P21_aisle_%s.png' % st); assert Image.open(p).size == (1280, 720); files['views/C03P21_aisle_%s.png' % st] = p
files |= {'source/' + f: os.path.join(HERE, f) for f in ('p21_tex.py', 'p21_render.py', 'p21_diff.py', 'p21_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'attempts-p21.json', 'README-p21.md')}
man = {'package': 'ART-SHIP-C03-playable-v1/candidate-p21-deck-zoning', 'task': 'MAIN514 backup P21: deck walking / work zoning on the main-deck top texels, one private Deck-only instance',
       'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-SHIP-C03-surface-finish-main514.json', 'sha256': CON_SHA}, 'dispatch': TOP,
       'base': {'p8': 'candidate-p8-interior-material (BC 549f2916, ORM 8526d552, N ffd83f03, Deck FBX a3d15b87)'}, 'changedMaps': ['T_C03_Interior_BC (deck-top texels)', 'T_C03_Interior_ORM (deck-top G / B)'],
       'attempt': '2 of 2 (attempt 1 preview only, not delivered)', 'views': '1 pair x 720p, contract aisle view (P16 views.json a6884fb7); 2 of the 6 allowed CPU images (P20 used 4)', 'independentOf': 'P20 (no shared file)',
       'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-p21.md')); print('P21_PACKAGE_OK', n, 'files SHA256SUMS', s)
