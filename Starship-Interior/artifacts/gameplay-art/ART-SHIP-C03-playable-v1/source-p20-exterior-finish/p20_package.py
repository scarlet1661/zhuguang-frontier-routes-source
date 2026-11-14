# ART-SHIP-C03 candidate-p20-exterior-finish (Claude, MAIN514): data files and the freeze. Usage: python p20_package.py <work dir> "<accepted top heading prefix>"
import sys, os, json, hashlib
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import w6_freeze as F
W, ACCEPT = sys.argv[1], sys.argv[2]; SHIP = os.path.dirname(HERE); GAME = os.path.abspath(os.path.join(SHIP, '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
TOP = F.guard_top(LAB, (ACCEPT,))                 # the caller passes the heading it has just read in full
CON = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-surface-finish-main514.json'); CON_SHA = '60575aa7093a13ba6a9957847135e4162324a3339a377269935c677d9e5bf817'
assert sha(CON) == CON_SHA, 'MAIN514 contract changed: read it again'
PKG = os.path.join(SHIP, 'candidate-p20-exterior-finish'); TR = jl(os.path.join(W, 'data', 'tex-report.json')); assert TR['attempt'] == 2
C = TR['checks']
for k in ('wearRuleSameTexels', 'chipTexelsByteIdenticalBC', 'chipTexelsByteIdenticalORM', 'allWearTexelsByteIdentical', 'protectedTexelsUnchanged', 'aoChannelUnchanged', 'gutterFollowsNearestIsland'): assert C[k] is True, k
BC, ORM = os.path.join(W, 'textures', 'T_C03_Exterior_BC.png'), os.path.join(W, 'textures', 'T_C03_Exterior_ORM.png')
for p in (BC, ORM): im = Image.open(p); assert im.size == (2048, 2048) and im.mode == 'RGB', p
REL = lambda *p: '/'.join(('artifacts', 'gameplay-art', 'ART-SHIP-C03-playable-v1') + p)
N7 = os.path.join(SHIP, 'candidate-p7-exterior-material', 'textures', 'T_C03_Exterior_N.png'); assert sha(N7) == 'af09b1717fd2f9415401672770af23fa34766d711aa23ae27d975cfb6eec2331'
MESH = {'SM_C03_Hull': (REL('candidate-p18-hull-nozzles-r1', 'fbx', 'SM_C03_Hull.fbx'), '9084b99523369594e6f1ed1726143849741d4bbeb64ff31cd82e0e4c04ef2354', '/Game/Wayfarer/Inspection512/C03Hull/Meshes/SM_C03_Hull', ['mat_0028', 'mat_0000', 'mat_0004', 'mat_0003']),
        'SM_C03_CargoDoor_Fore': (REL('candidate-p7-exterior-material', 'fbx', 'SM_C03_CargoDoor_Fore.fbx'), 'aa1c85c50e2e339768a789d7909e3e727ed18ab2f65907e372672a5b7b1985ca', '/Game/Wayfarer/Inspection482/Wear/Meshes/SM_C03_CargoDoor_Fore', ['mat_0028']),
        'SM_C03_CargoDoor_Aft': (REL('candidate-p7-exterior-material', 'fbx', 'SM_C03_CargoDoor_Aft.fbx'), '84b09925020fbe6e2f206285ecd451ddf5af8a86dd5693c580f17804265630b1', '/Game/Wayfarer/Inspection482/Wear/Meshes/SM_C03_CargoDoor_Aft', ['mat_0028'])}
for k, (p, s, _, _) in MESH.items(): assert sha(os.path.join(GAME, 'Starship-Interior', *p.split('/'))) == s, k
DATA = os.path.join(W, 'data')
PARENT = '/Game/Wayfarer/Inspection471/C03Exterior/Materials/M_C03_Exterior'
bind = {'schema': 'c03-p20-bindings/1', 'rule': 'four private instances of the installed parent, one per original slot name; all read the one P20 texture pair plus the unchanged installed normal map; per-slot scalars stay neutral. Shared MI_mat_* and the installed instances are not edited.',
        'parent': {'asset': PARENT, 'sha256': 'ec4caf857632dbce6735d08c1baf4d13b5a49321d04e8cc19be7207f6ff31634', 'newShader': False},
        'textures': {'T_C03_P20_Exterior_BC': {'file': 'textures/T_C03_Exterior_BC.png', 'sha256': sha(BC), 'size': [2048, 2048], 'sRGB': True, 'compression': 'TC_Default (BC1, RGB)', 'lodGroup': 'TEXTUREGROUP_World', 'mips': 'FromTextureGroup'},
                     'T_C03_P20_Exterior_ORM': {'file': 'textures/T_C03_Exterior_ORM.png', 'sha256': sha(ORM), 'size': [2048, 2048], 'sRGB': False, 'compression': 'TC_Masks (no alpha)', 'channels': 'R AO (unchanged from P7), G roughness, B metallic', 'lodGroup': 'TEXTUREGROUP_World'},
                     'T_C03_Exterior_N': {'reuse': 'the installed normal texture the current exterior instances already use; source P7 file unchanged', 'source': REL('candidate-p7-exterior-material', 'textures', 'T_C03_Exterior_N.png'), 'sha256': sha(N7), 'convention': 'DirectX BC5, flipGreen false'}},
        'instances': {'MI_C03_P20_Exterior_%s' % s: {'slot': s, 'parent': PARENT, 'textures': {'BaseColor': 'T_C03_P20_Exterior_BC', 'ORM': 'T_C03_P20_Exterior_ORM', 'Normal': 'T_C03_Exterior_N (installed, unchanged)'},
                                                      'parameters': 'as the installed exterior instances (neutral: Tint 1, RoughnessScale 1, MetallicScale 1, NormalStrength 1)', 'uv': 'UV0'} for s in ('mat_0028', 'mat_0000', 'mat_0004', 'mat_0003')},
        'meshes': {k: {'installedAsset': a, 'fbx': p, 'sha256': s, 'meshChanged': False, 'slots': [{'index': i, 'slot': sl, 'instance': 'MI_C03_P20_Exterior_%s' % sl} for i, sl in enumerate(slots)]} for k, (p, s, a, slots) in MESH.items()},
        'suggestedIsolationPath': '/Game/Wayfarer/Inspection514/C03Finish/{Textures,Materials}',
        'note': 'slot order read from the FBX files themselves (hull: mat_0028, mat_0000, mat_0004, mat_0003); the P18-r1 rollback text lists 0004 before 0000 - the FBX order is the one to use'}
json.dump(bind, open(os.path.join(DATA, 'bindings.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
rb = {'schema': 'c03-p20-rollback/1', 'levels': ['1: re-bind the four slots of SM_C03_Hull and the one slot of each cargo door to the installed exterior instances (P7-r1 BC 8ae07052 / ORM 54646497 + P7 normal) - nothing else changed',
                                                '2: delete the P20 textures and the four P20 instances (no other asset references them)'],
      'unchanged': 'all meshes, UVs, normals, slots, the normal texture, collision, lights, emission, plume, doors animation, interior, bindings.json', 'installedBaseline': {'bc': '8ae07052891eb2794ccc840fa4386d234892ea84dd407f2fbc9a97b7e44478f3', 'orm': '54646497762c271e82a9ae9e831b39ed0aabad5e9999b6fd90fa9798be3133ca'}}
json.dump(rb, open(os.path.join(DATA, 'rollback.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = {'textures/T_C03_Exterior_BC.png': BC, 'textures/T_C03_Exterior_ORM.png': ORM, 'data/changed-texels.png': os.path.join(DATA, 'changed-texels.png'), 'data/tex-report.json': os.path.join(DATA, 'tex-report.json'),
         'data/bindings.json': os.path.join(DATA, 'bindings.json'), 'data/rollback.json': os.path.join(DATA, 'rollback.json'), 'data/attempts.json': os.path.join(HERE, 'attempts-p20.json'), 'data/views.json': os.path.join(W, 'views.json'),
         'reports/render-report.json': os.path.join(W, 'render-report-final.json'), 'reports/visual-diff.json': os.path.join(W, 'visual-diff.json'), 'blend/C03_p20_exterior_finish.blend': os.path.join(W, 'blend', 'C03_p20_exterior_finish.blend')}
for v in ('front', 'rear'):
    for st in ('before', 'after'):
        p = os.path.join(W, 'views', 'C03P20_%s_%s.png' % (v, st)); assert Image.open(p).size == (1280, 720); files['views/C03P20_%s_%s.png' % (v, st)] = p
files |= {'source/' + f: os.path.join(HERE, f) for f in ('p20_base.py', 'p20_tex.py', 'p20_render.py', 'p20_diff.py', 'p20_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'attempts-p20.json', 'README-p20.md')}
man = {'package': 'ART-SHIP-C03-playable-v1/candidate-p20-exterior-finish', 'task': 'MAIN514 primary P20: coherent whole-ship finish (BC + roughness / metallic only) on the installed hull and both cargo doors',
       'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-SHIP-C03-surface-finish-main514.json', 'sha256': CON_SHA}, 'dispatch': TOP,
       'base': {'p7r1Sha256sums': '0d70de1fe62391683968e54674f89f7dfafb25622be7d22c92f31fa6a45f776a', 'reusableTool': 'candidate-p7-exterior-material-r1/source/p7r1_tex.py 5c2736d2 (run unchanged; reproduces the installed P7-r1 maps byte for byte)', 'p18r1Sha256sums': 'cf19dcecfbff6b1cc426e21d14f72ec456ab3e5fe3c5660520aa29543c6b608a'},
       'changedMaps': ['T_C03_Exterior_BC', 'T_C03_Exterior_ORM (G / B only)'], 'reused': {'normal': 'P7 T_C03_Exterior_N af09b171 (not copied)', 'meshes': {k: v[1] for k, v in MESH.items()}},
       'attempt': '2 of 2 (attempt 1 = preview only, not delivered)', 'views': '2 pairs x 720p (front, rear contract cameras); 4 of the 6 allowed CPU images', 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-p20.md')); print('P20_PACKAGE_OK', n, 'files SHA256SUMS', s)
