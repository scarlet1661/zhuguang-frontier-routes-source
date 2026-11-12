# ART-MODULE-02 jump-core preview candidate-preview-p0 (Claude, MAIN493): packaging. Builds <package>.building, verifies, renames. Refuses to overwrite.
# Usage: python jc_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil
import numpy as np
from PIL import Image
ROOT, W, PKG = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); rel = lambda p: os.path.relpath(p, ROOT).replace('\\', '/')
assert os.path.basename(HERE) == 'source-preview-p0' and os.path.basename(os.path.dirname(HERE)) == 'ART-MODULE-02-jump-core-v1'
assert os.path.basename(os.path.normpath(PKG)) == 'candidate-preview-p0' and os.path.dirname(os.path.normpath(PKG)) == os.path.dirname(HERE) and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-MODULE-02-jump-core-main493.json'); CON = jl(CONP); MC = CON['main']
assert MC['delivery'] == 'ART-MODULE-02-jump-core-v1/candidate-preview-p0' and MC['trianglesMax'] == 4000 and MC['slotsMax'] == 3 and MC['textures'] == 0 and MC['dimensionsMaxCm'] == [160, 100, 100] and MC['imagesMax'] == 2, 'contract changed: read it again'
for s in CON['sources']: assert sha(s['path']) == s['sha256'], s['path']
req = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); i0 = req.index('## MAIN'); top = req[i0:req.index('## MAIN', i0 + 1)]
# top read 2026-11-12: MAIN493 (Codex) dispatches ART-MODULE-02 jump-core preview to Claude; guard on that section.
assert top.startswith('## MAIN493') and 'ART-MODULE-02' in top, 'the top MAIN section changed: read it again\n' + top[:1400]
FROZEN = {'ART-UI-16-module-manufacturing-v1/candidate-preview-p0': '5d3690135912b773f611e836814703ce71d71faa04fd4252f56efa9f94f5c0b7',
          'ART-SHIP-C03-playable-v1/candidate-p15-loading-lighting': '2fa7247e313828b96605add7a81c1eb32cfbab7fb50f98c71037f1f313d0da32', 'ART-SHIP-C03-playable-v1/candidate-p14-lift-material': '77e78e4841d191939428c289e429d01d030c6c0520bc31591ad4bc17ffbd69e5'}
GA = os.path.dirname(os.path.dirname(HERE))
for k, want in FROZEN.items(): assert sha(os.path.join(GA, *k.split('/'), 'SHA256SUMS.txt')) == want, k + ' must stay frozen'
NAME = 'SM_JumpCore'; CK = jl(os.path.join(W, 'data', 'model-check.json')); REP = jl(os.path.join(W, 'data', 'build-report.json')); VS = jl(os.path.join(W, 'data', 'view-setup.json'))
assert CK['passed'] == CK['total'] == 13 and not CK['errors'] and CK['fbx']['sha256'] == sha(os.path.join(W, 'fbx', NAME + '.fbx')) and REP['attempt'] == CK['attempt'] == 'attempt-2', 'run jc_check.py on the adopted build first'
VIEWS = ['preview-default-yaw-35-pitch18.png', 'preview-rear-yaw145-pitch18.png']; assert sorted(os.listdir(os.path.join(W, 'views'))) == sorted(VIEWS), os.listdir(os.path.join(W, 'views'))
MIS = {s: '/Game/Wayfarer/Materials/Instances/MI_' + s for s in REP['slots']}; mi_file = lambda g: os.path.join(LAB, 'Content', *g.split('/')[2:]) + '.uasset'
for g in MIS.values(): assert os.path.isfile(mi_file(g)), g
cov = {}
for v in VIEWS:
    im = Image.open(os.path.join(W, 'views', v)); assert im.size == (512, 384) and max(im.size) <= MC['imageSizeMax']; a = np.asarray(im.convert('RGB')).astype(int); m = np.abs(a - a[2, 2]).sum(2) > 6; ys, xs = np.nonzero(m)
    cov[v] = {'modelPixelsPct': round(100 * float(m.mean()), 1), 'bboxPx': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]}
PREV = os.path.join(LAB, 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private', 'WayfarerModelPreview.cpp')
FRAMING = {'schema': 'module-preview-framing/1', 'widget': {'source': rel(PREV), 'sha256': sha(PREV), 'defaults': {'yaw': -35, 'pitch': 18, 'zoom': 1}, 'zoomRange': [0.7, 2.5], 'pitchRange': [-70, 70], 'target': [512, 384], 'horizontalFovDeg': 35, 'fit': 'bounds sphere / sin(vertical half) x 1.1 x zoom'},
           'recommendation': {'initialYaw': -35, 'initialPitch': 18, 'initialZoom': 1, 'changeUi': False, 'why': 'the default front-left-top angle shows the front power interface, the open left side with the core cavity and the top frame at once'},
           'bounds': {'centreCm': [0, 0, 0], 'extentCm': REP['extentCm'], 'sphereRadiusCm': VS['sphereRadiusCm'], 'distanceAtZoom1Cm': VS['distanceZoom1Cm']},
           'views': {v: VS['views'][v[:-4]] | cov[v] for v in VIEWS}, 'secondaryAngle': {'yaw': 145, 'pitch': 18, 'shows': 'rear X-brace and the right side'},
           'note': 'CPU stand-in lighting after the widget code; not an engine capture'}
REUSE = {'schema': 'module-preview-reuse/1', 'searched': ['Starship-Unreal-Lab/Content (*jump* *quantum* *core* *reactor* *drive* *power* ...)', 'Starship-Interior/artifacts (*.fbx / *.blend with the same words)'],
         'candidates': [
             {'asset': '/Game/Flight237/Meshes/SM_FX_QuantumSheath', 'sha256': sha(os.path.join(LAB, 'Content', 'Flight237', 'Meshes', 'SM_FX_QuantumSheath.uasset')), 'used': False, 'why': 'quantum-travel effect shell around the ship, not a device'},
             {'asset': '/Game/InterceptorP2/Assembly/SM_GP007_power', 'sha256': sha(os.path.join(LAB, 'Content', 'InterceptorP2', 'Assembly', 'SM_GP007_power.uasset')), 'used': False, 'why': 'sub-assembly of the hostile interceptor; contract: no weapon / whole-ship look'},
             {'asset': '/Game/InterceptorP2/Assembly/SM_GP007_drive_main', 'sha256': sha(os.path.join(LAB, 'Content', 'InterceptorP2', 'Assembly', 'SM_GP007_drive_main.uasset')), 'used': False, 'why': 'interceptor drive, same reason'},
             {'asset': 'exterior-plan-v114 KestrelDrivesP4a / freight-art-v132 EXT_DriveHazard / SIGN_Power_A,B', 'used': False, 'why': 'ship drive nacelles, a decal and signs, not a product'},
             {'asset': '/Game/Wayfarer/Runtime/Manufacturing/SM_ColdChainComponent', 'sha256': sha(os.path.join(LAB, 'Content', 'Wayfarer', 'Runtime', 'Manufacturing', 'SM_ColdChainComponent.uasset')), 'used': 'method only',
              'why': 'axis, two-UV and export convention and the raw-FBX check reused; outline deliberately different (closed cabinet vs open frame)'}],
         'materials': {s: {'installed': g, 'sha256': sha(mi_file(g)), 'modified': False} for s, g in MIS.items()}, 'newTextures': 0,
         'binding': {'expectedAssetPath': '/Game/Wayfarer/Runtime/Manufacturing/%s.%s' % (NAME, NAME), 'slots': [{'index': i, 'slot': s, 'material': MIS[s]} for i, s in enumerate(REP['slots'])], 'collision': 'none', 'lod': 'none', 'decidedBy': 'engineering (UI not changed here)',
                     'currentPage': 'WayfarerManufacturing446.inl shows text only for the jump product (no preview); hooking the asset path is an engineering change'},
         'rollback': {'replaces': None, 'how': 'do not bind / delete the imported SM_JumpCore; the jump product returns to the current text-only detail; no shared material or existing asset is touched'}}
for d in ('fbx', 'blend', 'data', 'views', 'source'): os.makedirs(os.path.join(BLD, d))
shutil.copyfile(os.path.join(W, 'fbx', NAME + '.fbx'), os.path.join(BLD, 'fbx', NAME + '.fbx')); shutil.copyfile(os.path.join(W, 'blend', NAME + '.blend'), os.path.join(BLD, 'blend', NAME + '.blend'))
for f in ('build-report.json', 'model-check.json', 'preview-mesh.json', 'view-setup.json'): shutil.copyfile(os.path.join(W, 'data', f), os.path.join(BLD, 'data', f))
jd(FRAMING, os.path.join(BLD, 'data', 'preview-framing.json')); jd(REUSE, os.path.join(BLD, 'data', 'reuse-rollback.json'))
for v in VIEWS: shutil.copyfile(os.path.join(W, 'views', v), os.path.join(BLD, 'views', v))
SRCF = ['jc_build.py', 'jc_check.py', 'fbx_raw.py', 'jc_package.py', 'README-preview-p0.md']
for f in SRCF: shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(HERE, 'README-preview-p0.md'), encoding='utf-8').read().replace('\r\n', '\n'))
ME = CK['measured']
jd({'package': 'ART-MODULE-02-jump-core-v1/candidate-preview-p0', 'task': 'MAIN493 main + backup: jump-core manufacturing-page preview model, framing, reuse / rollback', 'contract': {'path': rel(CONP), 'sha256': sha(CONP)},
    'asset': {'name': NAME, 'fbx': 'fbx/%s.fbx' % NAME, 'sha256': CK['fbx']['sha256'], 'triangles': ME['triangles'], 'trianglesPerSlot': ME['trianglesPerSlot'], 'parts': REP['parts'], 'boundsCm': ME['boundsCm'], 'extentCm': ME['extentCm'],
              'frame': 'cm, +X front (power interface), +Y right, +Z up, origin at the bounding-box centre; UE = (file x, -file y, file z)', 'uv': ME['uvChannels'], 'slots': [{'index': i, 'slot': s, 'material': MIS[s]} for i, s in enumerate(REP['slots'])],
              'collision': False, 'lod': False, 'animation': False, 'markers': False, 'textures': 0},
    'checks': '%d/%d' % (CK['passed'], CK['total']), 'attempts': {'used': 2, 'limit': 2, 'adopted': 2, 'why': 'attempt 1: metal flanges / rods / rims and a dark panel read black in the preview lighting (no sky, no reflections) and the panel hid the vessel front; attempt 2: coat flanges and rods, lowered coat panel with dark sockets, metal only on the pins, longer cavity. Attempt 1 rebuilds from DES[attempt-1]; its image is not kept (two-image limit).'},
    'views': {'files': ['views/' + v for v in VIEWS], 'kind': 'Blender CPU, 512 x 384 at the widget framing and light directions, stand-in colours; not an engine capture'},
    'frozenPackagesChecked': FROZEN, 'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in SRCF}, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s\t%d\n' % (f, os.path.getsize(os.path.join(BLD, f.replace('/', os.sep)))) for f in files))
files = sorted(files + ['FILELIST.txt'])
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('JC_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
