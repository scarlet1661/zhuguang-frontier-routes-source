# ART-UI-16 module manufacturing staging-p1 (Claude, MAIN446): packaging of the preview-area increment. Builds <package>.building, verifies, renames.
# Usage: python mf_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil
from PIL import Image
ROOT, W, PKG = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
D = jl(os.path.join(W, 'manufacturing.json')); CK = jl(os.path.join(W, 'manufacturing-check.json')); UI16 = os.path.dirname(os.path.normpath(PKG))
assert os.path.basename(os.path.normpath(PKG)) == 'staging-p1' and UI16 == os.path.dirname(HERE) and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
req = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); top = req[req.index('## MAIN'):req.index('## MAIN', req.index('## MAIN') + 1)]; assert top.startswith('## MAIN446') and '预览' in top, 'the top MAIN section changed: read it again\n' + top[:500]
assert sha(os.path.join(LAB, *D['previewContract']['path'].split('/')[1:])) == D['previewContract']['sha256'], 'the preview contract changed: read it again'
for name, want in (('staging-p0', D['previous']['sha256']), ('candidate-preview-p0', D['model']['sha256'])):
    d = os.path.join(UI16, name); assert sha(os.path.join(d, 'SHA256SUMS.txt')) == want, name
    for l in open(os.path.join(d, 'SHA256SUMS.txt'), encoding='utf-8'): h, f = l.rstrip('\n').split('  ', 1); assert sha(os.path.join(d, f.replace('/', os.sep))) == h, (name, f)
assert CK['passed'] == CK['total'] == 34 and not CK['errors']
FR = ['k01-quote-with-preview.png', 'k02-retry-with-preview.png', 'k03-install-with-preview.png']
for d in ('frames/720', 'frames/1080', 'source'): os.makedirs(os.path.join(BLD, *d.split('/')))
for r, size in ((720, (1280, 720)), (1080, (1920, 1080))):
    assert sorted(os.listdir(os.path.join(W, 'frames', str(r)))) == FR
    for f in FR: p = os.path.join(W, 'frames', str(r), f); assert Image.open(p).size == size; shutil.copyfile(p, os.path.join(BLD, 'frames', str(r), f))
for f in ('manufacturing-sample.html', 'manufacturing.json', 'manufacturing-check.json'): shutil.copyfile(os.path.join(W, f), os.path.join(BLD, f))
P0 = os.path.join(UI16, 'staging-p0')
for f in ('engine.js', 'view.js'): shutil.copyfile(os.path.join(P0, f), os.path.join(BLD, f)); assert open(os.path.join(P0, f), encoding='utf-8').read() in open(os.path.join(BLD, 'manufacturing-sample.html'), encoding='utf-8').read(), f
SRCF = ['mf_prep.py', 'manufacturing.template.html', 'mf_shots.js', 'mf_package.py', 'README-p1.md']
for f in SRCF: shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
ref = lambda pkg, f: {'path': 'Starship-Interior/artifacts/gameplay-art/ART-UI-16-module-manufacturing-v1/%s/%s' % (pkg, f), 'sha256': sha(os.path.join(UI16, pkg, f.replace('/', os.sep)))}; PV = D['preview']
jd({'schema': 'ui16-p1-preview-mapping/1', 'contract': D['previewContract'], 'rule': 'the preview only looks: it reads no rule, changes no page state and submits no transaction',
    'area': {'sizeUnits': PV['size'], 'place': 'top left of the 组件制造 detail panel; the rows sit to its right; reason and buttons stay at the bottom of the panel', 'from': 'contract rendering.width / height'},
    'input': [{'gesture': 'left drag', 'effect': 'orbit; pitch clamped to %d..%d degrees' % tuple(PV['pitch']), 'from': 'contract input[0]'}, {'gesture': 'wheel over the area', 'effect': 'zoom, clamped to %g..%g' % tuple(PV['zoom']), 'from': 'contract input[1]; no global input'},
              {'gesture': 'right drag, wheel elsewhere', 'effect': 'none'}],
    'redraw': {'when': 'only after a change', 'maxPerSecond': PV['maxHz'], 'continuous': False, 'from': 'contract rendering.maxDirtyHz / continuousCapture'},
    'model': {'asset': D['model']['expectedAssetPath'], 'candidate': D['model'], 'missing': {'text': PV['missingText'], 'from': 'engineering wording in the MAIN446 prompt', 'behaviour': 'no drawing, no hint; everything else works'}},
    'proposals': {'hint': PV['hint'], 'authorDrawing': PV['authorDrawing'], 'titleLine': 'the item name and its state moved from a table row to one line under the heading, to free the column beside the preview'},
    'engineeringOwns': ['the independent preview scene and its rendering', 'orbit / zoom input and focus return', 'on-demand capture', 'client acceptance'],
    'unchanged': {'rules': [ref('staging-p0', 'engine.js'), ref('staging-p0', 'view.js')], 'fieldMapping': ref('staging-p0', 'field-mapping.json'), 'backupCostOwnership': ref('staging-p0', 'cost-ownership.json')}}, os.path.join(BLD, 'preview-mapping.json'))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(HERE, 'README-p1.md'), encoding='utf-8').read().replace('\r\n', '\n'))
jd({'package': 'ART-UI-16-module-manufacturing-v1/staging-p1', 'task': 'MAIN446: model preview area added to the MAIN445 manufacturing flow', 'previewContract': D['previewContract'], 'previous': D['previous'], 'model': D['model'], 'gameplayEnabled': False,
    'entry': 'manufacturing-sample.html', 'frames': {'720': FR, '1080': FR}, 'checks': '%d/%d' % (CK['passed'], CK['total']), 'notRepeated': 'the 77 flow checks of staging-p0', 'backup': ref('staging-p0', 'cost-ownership.json'), 'newModelsInThisPackage': 0, 'newTextures': 0, 'video': False,
    'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in SRCF}, 'attempts': {'used': 1, 'allowed': 2}, 'unrealVerified': False, 'gpuVerified': False, 'installed': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('MF_PACKAGE_OK p1', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
