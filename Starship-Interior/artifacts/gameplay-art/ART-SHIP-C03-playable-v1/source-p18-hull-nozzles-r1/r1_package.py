# ART-SHIP-C03 candidate-p18-hull-nozzles-r1 (Claude): data files and the freeze. Usage: python r1_package.py <work dir> "<accepted top heading prefix>"
import sys, os, json, hashlib
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import w6_freeze as F
W, ACCEPT = sys.argv[1], sys.argv[2]; SHIP = os.path.dirname(HERE); GAME = os.path.abspath(os.path.join(SHIP, '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
TOP = F.guard_top(LAB, (ACCEPT,))                 # the caller passes the heading it has just read in full
assert sha(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-hull-refinement-main512.json')) == 'df098ac19565ad7702e3af84550d2c30ea97797b2d1c8f77fcd6c5b22b906d02', 'MAIN512 hull contract changed: read it again'
PKG = os.path.join(SHIP, 'candidate-p18-hull-nozzles-r1'); FR = jl(os.path.join(W, 'fbx-report.json')); CK = jl(os.path.join(W, 'check-r1.json')); assert CK['passed'] == CK['total'] and not CK['errors']
assert sha(os.path.join(W, 'fbx', 'SM_C03_Hull.fbx')) == FR['sha256'] and sha(os.path.join(SHIP, 'candidate-p18-hull-nozzles', 'SHA256SUMS.txt')).startswith('182b819d')
DATA = os.path.join(W, 'data'); os.makedirs(DATA, exist_ok=True)
pm = {'schema': 'c03-p18r1-part-map/1', 'source': FR['source'], 'fbx': {'path': 'fbx/SM_C03_Hull.fbx', 'sha256': FR['sha256']}, 'triangles': FR['triangles'], 'netOverP18': FR['net'], 'regions': FR['regions'],
      'pieces': {p: v for p, v in FR['pieces'].items() if v['insetFaces'] or v['wallFaces']}, 'unchangedPieces': [p for p, v in FR['pieces'].items() if not v['insetFaces'] and not v['wallFaces']],
      'rule': 'inset faces keep their index inside the piece (insetFaces = offsets from the piece faceStart) with moved positions and their own normals / UV0; walls are appended after the piece faces (wallFaces = count at the end of the range)'}
json.dump(pm, open(os.path.join(DATA, 'part-map.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
rb = {'schema': 'c03-p18r1-rollback/1', 'replace': {'mesh': 'SM_C03_Hull', 'newFbx': 'fbx/SM_C03_Hull.fbx', 'sha256': FR['sha256'], 'expectedTriangles': FR['triangles'][1], 'slots': 'unchanged (mat_0028, mat_0004, mat_0000, mat_0003)', 'isolationPath': '/Game/Wayfarer/Inspection512/C03HullR1/Meshes/SM_C03_Hull (suggested)'},
      'levels': ['1: keep P18 (nozzles only, frozen 182b819d)', '2: keep the installed P7 hull', '3: re-import either FBX by SHA'], 'lod1': 'installed P7 hull, as proposed for P18', 'unchanged': 'materials, textures, collision, doors, gear, stair, lift, interior, bindings, P10 plume'}
json.dump(rb, open(os.path.join(DATA, 'rollback.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = {'fbx/SM_C03_Hull.fbx': os.path.join(W, 'fbx', 'SM_C03_Hull.fbx'), 'data/part-map.json': os.path.join(DATA, 'part-map.json'), 'data/rollback.json': os.path.join(DATA, 'rollback.json'), 'data/views.json': os.path.join(W, 'views.json'),
         'reports/check-r1.json': os.path.join(W, 'check-r1.json'), 'reports/fbx-report.json': os.path.join(W, 'fbx-report.json'), 'reports/render-report.json': os.path.join(W, 'render-report-final.json'), 'reports/visual-diff.json': os.path.join(W, 'visual-diff.json'),
         'blend/C03_p18r1_hull_joints.blend': os.path.join(W, 'blend', 'C03_p18r1_hull_joints.blend')}
for st in ('before', 'after'):
    p = os.path.join(W, 'views', 'C03P18r1_exterior-front_%s.png' % st); assert Image.open(p).size == (1280, 720); files['views/C03P18r1_exterior-front_%s.png' % st] = p
files |= {'source/' + f: os.path.join(HERE, f) for f in ('r1_build.py', 'r1_render.py', 'r1_diff.py', 'r1_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'README-r1.md')}
man = {'package': 'ART-SHIP-C03-playable-v1/candidate-p18-hull-nozzles-r1', 'task': 'P18 second and last directed attempt (user chat 2026-11-14): loft joints - fore joint belt, aft power-shoulder joint belt, port nose service cover; inward only, >= 8 cm from openings',
       'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-SHIP-C03-hull-refinement-main512.json', 'sha256': 'df098ac19565ad7702e3af84550d2c30ea97797b2d1c8f77fcd6c5b22b906d02'},
       'source': FR['source'], 'p18': {'sha256sums': '182b819d1df01f2ab5118e7346eca7dcdeaffb4eba343f7279eae78f466fb4ab', 'unchanged': True}, 'dispatch': TOP, 'netOverP18': FR['net'], 'netBatch': FR['net'] + 1206, 'checks': '%d/%d' % (CK['passed'], CK['total']),
       'attempt': '2 of 2 (P18 attempt 1 = nozzles; this is the last directed attempt)', 'views': '1 pair x 720p, front-oblique contract camera; the rear is reused from P18 (geometry there unchanged except the aft belt)', 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-r1.md')); print('R1_PACKAGE_OK', n, 'files SHA256SUMS', s)
