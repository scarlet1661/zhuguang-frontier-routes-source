# ART-UI-16 preview model candidate-preview-p0 (Claude, MAIN446): packaging. Builds <package>.building, verifies, renames. Refuses to overwrite.
# Usage: python cc_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil
from PIL import Image
ROOT, W, PKG = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
assert os.path.basename(os.path.normpath(PKG)) == 'candidate-preview-p0' and os.path.dirname(os.path.normpath(PKG)) == os.path.dirname(HERE) and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-UI-16-preview-main446.json'); CON = jl(CONP); assert CON['asset']['trianglesMax'] == 5000 and CON['asset']['materialSlotsMax'] == 1 and CON['asset']['path'].endswith('SM_ColdChainComponent.SM_ColdChainComponent'), 'the contract changed: read it again'
req = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); top = req[req.index('## MAIN'):req.index('## MAIN', req.index('## MAIN') + 1)]; assert top.startswith('## MAIN446') and '5000' in top, 'the top MAIN section changed: read it again\n' + top[:500]
MI = os.path.join(LAB, 'Content', 'Wayfarer', 'Materials', 'Instances', 'MI_mat_0028.uasset'); assert os.path.isfile(MI), 'the installed material instance is gone'
CK = jl(os.path.join(W, 'data', 'model-check.json')); REP = jl(os.path.join(W, 'data', 'build-report.json')); NAME = 'SM_ColdChainComponent'
assert CK['passed'] == CK['total'] == 11 and not CK['errors'] and CK['fbx']['sha256'] == sha(os.path.join(W, 'fbx', NAME + '.fbx')), 'run cc_check.py on this build first'
VIEWS = ['view-front-right.png', 'view-rear-left.png']; assert sorted(os.listdir(os.path.join(W, 'views'))) == VIEWS
for d in ('fbx', 'blend', 'data', 'views', 'source'): os.makedirs(os.path.join(BLD, d))
shutil.copyfile(os.path.join(W, 'fbx', NAME + '.fbx'), os.path.join(BLD, 'fbx', NAME + '.fbx')); shutil.copyfile(os.path.join(W, 'blend', NAME + '.blend'), os.path.join(BLD, 'blend', NAME + '.blend'))
for f in ('build-report.json', 'model-check.json', 'preview-mesh.json'): shutil.copyfile(os.path.join(W, 'data', f), os.path.join(BLD, 'data', f))
for f in VIEWS: assert Image.open(os.path.join(W, 'views', f)).size == (1280, 960); shutil.copyfile(os.path.join(W, 'views', f), os.path.join(BLD, 'views', f))
SRCF = ['cc_build.py', 'cc_check.py', 'fbx_raw.py', 'cc_package.py', 'README-preview-p0.md']
for f in SRCF: shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(HERE, 'README-preview-p0.md'), encoding='utf-8').read().replace('\r\n', '\n'))
ME = CK['measured']; assert ME['boundsCm'] == {'min': [-81.0, -42.0, -50.0], 'max': [81.0, 42.0, 50.0]} and ME['triangles'] == 1492, ME
jd({'package': 'ART-UI-16-module-manufacturing-v1/candidate-preview-p0', 'task': 'MAIN446: preview-only cold-chain component model for the manufacturing page', 'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-UI-16-preview-main446.json', 'sha256': sha(CONP)},
    'model': {'name': NAME, 'fbx': 'fbx/%s.fbx' % NAME, 'fbxSha256': CK['fbx']['sha256'], 'editableSource': 'blend/%s.blend' % NAME, 'builder': 'source/cc_build.py', 'expectedAssetPath': '/Game/Wayfarer/Runtime/Manufacturing/SM_ColdChainComponent', 'previewOnly': True,
              'meshes': 1, 'triangles': ME['triangles'], 'trianglesMax': 5000, 'vertices': ME['vertices'], 'parts': REP['parts'], 'groups': REP['groups']},
    'units': 'centimetres', 'axes': {'forward': '+X (machinery end)', 'right': '+Y (door side)', 'up': '+Z', 'origin': 'centre of the bounding box', 'floorZ': -50.0},
    'boundsCm': ME['boundsCm'], 'extentCm': ME['extentCm'], 'sizeNote': 'author choice; not derived from any ship mount',
    'fbxConvention': {'unitScaleFactor': ME['unitScaleFactor'], 'lclRotation': ME['lclRotation'], 'rule': 'UE local = (file x, -file y, file z), as GP-011 / GP-012 / K-01; not changed here'},
    'materials': [{'slot': 'mat_0028', 'nativePath': '/Game/Wayfarer/Materials/Instances/MI_mat_0028', 'installed': True, 'parent': '/Game/Wayfarer/Materials/M_Industrial', 'colorSrgb': [0.278, 0.341, 0.369], 'roughness': 0.66, 'metallic': 0.0,
                   'reason': 'the coat of the K-01 cargo-bay cold cabinet (ART-FUT-DETAIL-03 zone coat_body)', 'uv': 'two channels, box projection in metres; M_Industrial reads the second'}],
    'textures': {'new': 0, 'inFbx': 0}, 'notIncluded': ['collision', 'sockets or ship mount', 'animation', 'LODs', 'interior'],
    'reuseSearch': {'completeComponentFound': False, 'looked': [{'what': 'ART-FUT-DETAIL-03-workbay-cargo-equipment-v1/staging-p4', 'finding': '24 loose pieces of fixed cargo-bay structure (housing, grille panel and slats, connectors, pipe clamps); its texture set and material are not installed'},
                                                                 {'what': 'SIGN_CoolantPump, SM_GP007_cooling_*, SM_ServiceTools_InsulatedTool', 'finding': 'not cold-chain equipment'}], 'rule': 'no pump core or other part passed off as the whole component'},
    'views': {'files': ['views/' + v for v in VIEWS], 'renderer': 'Cycles, CPU device, 48 samples, plain coat colour', 'note': 'not the engine look'}, 'checks': '%d/%d' % (CK['passed'], CK['total']),
    'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in SRCF}, 'attempts': {'used': 1, 'allowed': 2}, 'unrealVerified': False, 'gpuVerified': False, 'installed': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('CC_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
