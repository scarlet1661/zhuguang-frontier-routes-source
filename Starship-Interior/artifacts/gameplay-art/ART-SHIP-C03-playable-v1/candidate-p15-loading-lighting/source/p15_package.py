# ART-SHIP-C03 candidate-p15-loading-lighting (Claude, MAIN484): packaging. Builds <package>.building, verifies, renames. Refuses to overwrite.
# Usage: python p15_package.py <work dir> <package dir>
import sys, os, json, shutil
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
import p15_common as C
W, PKG = sys.argv[1:3]; SHIP = C.SHIP; sha, jl, jd, rel = C.sha, C.jl, C.jd, C.rel
assert os.path.basename(HERE) == 'source-p15-loading-lighting' and os.path.basename(os.path.normpath(PKG)) == 'candidate-p15-loading-lighting' and os.path.dirname(os.path.normpath(PKG)) == SHIP and not os.path.exists(PKG)
BLD = PKG + '.building'; assert not os.path.exists(BLD)
CONP = os.path.join(C.LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-loading-light-main484.json'); CON = jl(CONP)
for s in CON['sources']: assert sha(s['path']) == s['sha256'], s['path']
req = open(os.path.join(C.LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); i0 = req.index('## MAIN'); top = req[i0:req.index('## MAIN', i0 + 1)]
# top read 2026-11-12: MAIN492 (Codex, engineering) says "Claude P15任务保持，未交不重复派工" - the MAIN484 loading-light contract is still Claude's task.
assert (top.startswith('## MAIN492') and 'P15' in top) or 'loading-light-main484' in top, 'the top MAIN section changed: read it again\n' + top[:1400]
FROZEN = {'staging-p0': '285b7b653796fc5c333f462b52f80d64265f29bd272f60c0dce01c880a1f9fa6', 'candidate-p1-mechanisms': 'eaf6cb6bc0d0b5b0f2c308746d4eb89bcac5588b40480f49e5f95609d064f55f',
          'candidate-p1-mechanisms-r1': '319d288f610bdca9b02a90c6f5c1cd3e19eb906786c5bcf69c9ea0b55fefa1f7', 'candidate-p2-lift-support': '60bc8fbc78cb2c4f7f5858ef8d5886ae2760821f75bf1da4b397426872bf4bd8',
          'candidate-p2-lift-support-r1': '1df26bc3b2520a377d3dfc7303740938cc514bb16c70e88ea2a66a15a1f5c206', 'candidate-p3-cockpit-r1': 'c40711ef0df19c67edfa9fc0626b7393fe8164d7bd5fce1bca69ffa61195a1ed',
          'candidate-p5-window-liner': '7ae54f2d83e637868d2e029f001b2d27cb858f8f372bf7b65b46e6f1e73a0a27', 'candidate-p7-exterior-material': 'e8c6a4ea0fa2cf99c0f73e234f90a3bb99dad27ab1e2798db67b9988e52678f9',
          'candidate-p8-interior-material': 'a940ab58fe019fe6f80643555c0b21d04bd5ae06a58f6cc21b84492155f6ee5b', 'candidate-p11-cabin-lighting': '371e4956ddcd99066e97ebbf74c1cb422d10ebf9c37dd3239526bda182e68ee3',
          'candidate-p12-cabin-fixtures': '98e7843fb4950ac24c7a97fd504b79040d5458410426331ce9c944d257c9a86f', 'candidate-p12-airlock-thin': '739808270d7446cd5de1fff8228a72b61068a8d4547eac2b70824b07af4fb491',
          'candidate-p13-boarding-material': 'bed28847b8f4559f076a49619e247b4b689f7d5f81a46900a32875f19a34d386', 'candidate-p14-lift-material': '77e78e4841d191939428c289e429d01d030c6c0520bc31591ad4bc17ffbd69e5'}
for k, want in FROZEN.items(): assert sha(os.path.join(SHIP, k, 'SHA256SUMS.txt')) == want, k + ' must stay frozen'
CK = jl(os.path.join(W, 'check-p15.json')); assert CK['passed'] == CK['total'] == 14 and CK['attempt'] == 'attempt-1'
LAY = jl(os.path.join(W, 'lighting-layout.json')); assert len(LAY['lights']) <= 2
VIEWS = ['p15-plan-640.png', 'p15-section-640.png']
for v in VIEWS: assert Image.open(os.path.join(W, 'views', v)).size[0] == 640, v
BNDP = CON['sources'][0]['path']; BND = jl(BNDP); FIELDS = list(BND['scene']['lights'][1].keys()); FXF = list(BND['scene']['lights'][1]['fixture'].keys())
entries = []
for l in LAY['lights']:
    e = {'id': l['id'], 'position': l['positionUECm'], 'direction': l['directionUE'], **{k: l['light'][k] for k in ('preset', 'type', 'sourceIntensity', 'rangeCm', 'coneDegrees', 'color')},
         'fixture': {'mesh': l['fixture']['mesh'], 'matrix': l['fixture']['matrix'], 'housing': l['fixture']['housing'], 'lens': l['fixture']['lens']}}
    assert list(e.keys()) == FIELDS and list(e['fixture'].keys()) == FXF, 'binding fields must match the installed entries exactly'; entries.append(e)
assert not {e['id'] for e in entries} & {x['id'] for x in BND['scene']['lights']}
BIND = {'schema': 'c03-loading-light-bindings/1', 'target': {'path': rel(BNDP), 'sha256': sha(BNDP), 'array': 'scene.lights'}, 'action': 'append these entries after the existing ten; change nothing else',
        'newRuntimeFields': [], 'fieldsMatchInstalledEntry': FIELDS, 'existingLights': [x['id'] for x in BND['scene']['lights']], 'append': entries,
        'component': {'collision': 'none (NoCollision)', 'castShadow': False, 'reason': 'as P12: each housing sits a few cm from its own light', 'lod': 'none'},
        'intensity': 'sourceIntensity copied from the installed ServiceSpotLight_1022 entries (aisle_*); engineering calibrates in real lighting, no exposure change'}
ROLL = {'schema': 'c03-loading-light-rollback/1', 'bindings': {'path': rel(BNDP), 'sha256Before': sha(BNDP)}, 'remove': [{'array': 'scene.lights', 'id': e['id']} for e in entries],
        'orRestoreFile': 'restore the bindings file with sha256Before', 'untouched': ['the ten existing lights', 'SM_C03_Fixture_Panel / M_C03_FixtureLens / MI_mat_0004 assets (reused, not modified)', 'hull, mechanisms, collision, screens, exposure, P14 material'],
        'nativeAssetsReused': {g: sha(os.path.join(C.LAB, 'Content', *g.split('/')[2:]) + '.uasset') for g in ('/Game/Wayfarer/Inspection482/Fixtures/SM_C03_Fixture_Panel', '/Game/Wayfarer/Inspection482/Fixtures/M_C03_FixtureLens')}}
for d in ('data', 'reports', 'views', 'source'): os.makedirs(os.path.join(BLD, d))
for f in ('lighting-layout.json', 'loading-light-states.json'): shutil.copyfile(os.path.join(W, f), os.path.join(BLD, 'data', f))
jd(BIND, os.path.join(BLD, 'data', 'bindings.json')); jd(ROLL, os.path.join(BLD, 'data', 'rollback.json'))
for f in ('clearance.json', 'check-p15.json'): shutil.copyfile(os.path.join(W, f), os.path.join(BLD, 'reports', f))
shutil.copyfile(os.path.join(W, 'layout-attempt1.log'), os.path.join(BLD, 'reports', 'layout-attempt1.log'))
for v in VIEWS: shutil.copyfile(os.path.join(W, 'views', v), os.path.join(BLD, 'views', v))
SRCF = ['p15_common.py', 'p15_layout.py', 'p15_draw.py', 'p15_package.py', 'k6_fbxio.py', 'tri_kit.py', 'README-p15.md']
for f in SRCF: shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(HERE, 'README-p15.md'), encoding='utf-8').read().replace('\r\n', '\n'))
jd({'package': 'ART-SHIP-C03-playable-v1/candidate-p15-loading-lighting', 'task': 'MAIN484 main + backup: port loading work lights (max 2), three-state occlusion, bindings / rollback', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)},
    'lights': {l['id']: {'positionUECm': l['positionUECm'], 'directionUE': l['directionUE'], 'fixtureMatrix': l['fixture']['matrix']} for l in LAY['lights']}, 'checks': '%d/%d' % (CK['passed'], CK['total']),
    'attempts': {'used': 1, 'limit': 2}, 'reused': ['SM_C03_Fixture_Panel (P12, installed Inspection482)', 'M_C03_FixtureLens (installed)', 'ServiceSpotLight_1022 fields from installed bindings aisle_2'], 'newMeshes': 0, 'newTextures': 0,
    'views': {'files': ['views/' + v for v in VIEWS], 'kind': 'CPU line drawings cut from frozen triangles (PIL); mounting and occlusion only, no brightness claim'},
    'frozenPackagesChecked': FROZEN, 'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in SRCF}, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s\t%d\n' % (f, os.path.getsize(os.path.join(BLD, f.replace('/', os.sep)))) for f in files))
files = sorted(files + ['FILELIST.txt'])
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('P15_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
