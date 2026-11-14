# ART-SHIP-C03 candidate-p24-cockpit-joints (Claude, MAIN519): data files and the freeze. Usage: python p24_package.py <work> <contact map json> "<accepted top heading prefix>"
import sys, os, json, hashlib
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import w6_freeze as F
W, CMAP, ACCEPT = sys.argv[1], sys.argv[2], sys.argv[3]; SHIP = os.path.dirname(HERE); GAME = os.path.abspath(os.path.join(SHIP, '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
TOP = F.guard_top(LAB, (ACCEPT,))
CON = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-cockpit-joints-main519.json'); CON_SHA = '851847119aa3da011d631ec704096bf0f669d338183e0d9a38a549d4bacbe1d7'; assert sha(CON) == CON_SHA, 'MAIN519 P24 contract changed'
CT = jl(CON); PKG = os.path.join(SHIP, 'candidate-p24-cockpit-joints'); DATA = os.path.join(W, 'data')
RP = jl(os.path.join(DATA, 'p24-report.json')); assert RP['attempt'] == 2 and RP['triangles'] <= 240
EX = jl(os.path.join(DATA, 'exact-check.json')); assert all(v['properCrossings'] == 0 and v['coplanarOverlaps'] == 0 for v in EX['meshes'].values())
RG = jl(os.path.join(DATA, 'ray-guard.json'))
for v in RG['views'].values(): assert all(k.split(' -> ')[0] in ('cavity', 'closure', 'liner', 'reveal') for k in v['transitions']), v['transitions']
FBX = os.path.join(W, 'fbx', 'SM_C03_CockpitClosure.fbx'); assert sha(FBX) == RP['fbx']['sha256']
asm = {'schema': 'c03-p24-assembly/1', 'replace': {'id': 'SM_C03_CockpitClosure', 'installed': 'MAIN519 /Game/Wayfarer/Inspection519/C03Closure (P23 af60f0bc)', 'newFbx': 'fbx/SM_C03_CockpitClosure.fbx', 'sha256': RP['fbx']['sha256'], 'triangles': RP['triangles']},
       'unchanged': 'the scene.meshes row, ship-root parent, model transform (Lcl Rotation 0, 0, 180), slot mat_0028 bound to the installed P22 private Interior instance (P8 riser swatch), NoCollision, no light / mechanism row',
       'import': 'Import Normals; same name and slot as the installed P23 asset; UVMap + UV1'}
json.dump(asm, open(os.path.join(DATA, 'assembly.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
rb = {'schema': 'c03-p24-rollback/1', 'rollback': 're-import the installed P23 FBX (candidate-p23-cockpit-closure/fbx/SM_C03_CockpitClosure.fbx, 5185e264) into the same asset; or remove the row to return to the pre-P23 state', 'unchanged': 'every other installed asset'}
json.dump(rb, open(os.path.join(DATA, 'rollback.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
srcs = {'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-SHIP-C03-cockpit-joints-main519.json', 'sha256': CON_SHA}, 'sources': [{'path': os.path.relpath(s['path'], GAME).replace(os.sep, '/'), 'sha256': sha(s['path']), 'matchesContract': sha(s['path']) == s['sha256']} for s in CT['sources']]}
json.dump(srcs, open(os.path.join(DATA, 'sources.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
files = {'fbx/SM_C03_CockpitClosure.fbx': FBX, 'data/p24-report.json': os.path.join(DATA, 'p24-report.json'), 'data/exact-check.json': os.path.join(DATA, 'exact-check.json'), 'data/ray-guard.json': os.path.join(DATA, 'ray-guard.json'),
         'data/assembly.json': os.path.join(DATA, 'assembly.json'), 'data/rollback.json': os.path.join(DATA, 'rollback.json'), 'data/sources.json': os.path.join(DATA, 'sources.json'), 'data/attempts.json': os.path.join(HERE, 'attempts-p24.json'),
         'reports/render-report.json': os.path.join(W, 'render-report-final.json'), 'reports/visual-diff.json': os.path.join(W, 'visual-diff.json'), 'blend/C03_p24_cockpit_joints.blend': os.path.join(W, 'blend', 'C03_p24_cockpit_joints.blend'),
         'backup/engineering-contact-map.json': CMAP}
for v in ('approach', 'seated'):
    for st in ('before', 'after'):
        p = os.path.join(W, 'views', 'C03P24_%s_%s.png' % (v, st)); assert Image.open(p).size == (1280, 720); files['views/C03P24_%s_%s.png' % (v, st)] = p
files |= {'source/' + f: os.path.join(HERE, f) for f in ('p24_rays.py', 'p24_build.py', 'p24_verify.py', 'p24_exact.py', 'p24_render.py', 'p24_diff.py', 'p24_contact_map.py', 'p24_package.py', 'k6_fbxio.py', 'w6_freeze.py', 'attempts-p24.json', 'README-p24.md')}
man = {'package': 'ART-SHIP-C03-playable-v1/candidate-p24-cockpit-joints', 'task': 'MAIN519 P24 complete cockpit closure joints (replaces SM_C03_CockpitClosure) + backup read-only engineering contact map',
       'contract': srcs['contract'], 'dispatch': TOP, 'triangles': RP['triangles'], 'byPart': RP['byPart'], 'attempt': '2 of 2 (attempt 1 rays only, no image)', 'views': '2 pairs x 720p (approach, seated), P22 cameras, FOV 76',
       'rayGuard': {vn: {k: v[k] for k in ('cavityP23', 'cavityP24', 'protectedRaysChanged')} for vn, v in RG['views'].items()}, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}
s, n = F.freeze(PKG, files, man, os.path.join(HERE, 'README-p24.md')); print('P24_PACKAGE_OK', n, 'files SHA256SUMS', s)
