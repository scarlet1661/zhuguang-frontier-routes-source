# ART-SHIP-C03 candidate-p7-exterior-material (Claude, MAIN465): packaging. Builds <package>.building, verifies, renames. Refuses to overwrite.
# Usage: python p7_package.py <游戏 root> <work dir> <package dir>
import sys, os, json, hashlib, shutil
from PIL import Image
ROOT, W, PKG = sys.argv[1:4]; HERE = os.path.dirname(os.path.abspath(__file__)); SHIP = os.path.dirname(HERE); LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
jl = lambda p: json.load(open(p, encoding='utf-8')); jd = lambda o, p: json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
assert os.path.basename(HERE) == 'source-p7-exterior-material' and os.path.basename(os.path.normpath(PKG)) == 'candidate-p7-exterior-material' and os.path.dirname(os.path.normpath(PKG)) == SHIP and not os.path.exists(PKG); BLD = PKG + '.building'; assert not os.path.exists(BLD)
CONP = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-SHIP-C03-exterior-material-main465.json'); CSHA = '17b3f70ba77f7b10c79f0ed06ab059700e040ae4aa396e6b3eebcd6aaafabb97'; assert sha(CONP) == CSHA, 'the contract changed: read it again'; CT = jl(CONP)
req = open(os.path.join(LAB, 'Docs', 'ArtRequests.md'), encoding='utf-8').read(); top = req[req.index('## MAIN'):req.index('## MAIN', req.index('## MAIN') + 1)]
# top read 2026-11-11 (MAIN469, Codex cold-chain lifecycle): "Claude继续MAIN465外观材质，无新增返修或重包" - scope as contracted.
assert top.startswith('## MAIN469') and 'Claude继续MAIN465外观材质' in top, 'the top MAIN section changed: read it again\n' + top[:1400]
CK = jl(os.path.join(W, 'reports', 'check-p7.json')); FR = jl(os.path.join(W, 'fbx-report.json')); BI = jl(os.path.join(W, 'data', 'bindings.json')); MEM = jl(os.path.join(W, 'data', 'memory.json')); UT = jl(os.path.join(W, 'reports', 'uv-texture-p7.json'))
assert CK['passed'] == CK['total'] == 18 and CK['contractSha256'] == CSHA
for m, r in FR.items(): assert sha(os.path.join(W, 'fbx', m + '.fbx')) == r['sha256'], ('run p7_check.py on this build first', m)
for t in BI['textures'].values(): assert sha(os.path.join(W, t['file'].replace('/', os.sep))) == t['sha256'], t['file']
VIEWS = sorted(os.listdir(os.path.join(W, 'views'))); assert VIEWS == ['C03P7_front-oblique_after.png', 'C03P7_front-oblique_before.png', 'C03P7_rear-oblique_after.png', 'C03P7_rear-oblique_before.png']
A1 = jl(os.path.join(W, 'tex-report-attempt-1.json')); A2 = jl(os.path.join(W, 'tex-report.json')); assert A2['tag'] == 'attempt-2'
for d in ('fbx', 'textures', 'blend', 'data', 'reports', 'views', 'source'): os.makedirs(os.path.join(BLD, d))
for m in FR: shutil.copyfile(os.path.join(W, 'fbx', m + '.fbx'), os.path.join(BLD, 'fbx', m + '.fbx'))
for t in BI['textures'].values(): shutil.copyfile(os.path.join(W, t['file'].replace('/', os.sep)), os.path.join(BLD, t['file'].replace('/', os.sep)))
for f in ('C03_p7_uv.blend', 'C03_p7_exterior_material.blend'): shutil.copyfile(os.path.join(W, 'blend', f), os.path.join(BLD, 'blend', f))
for f in ('bindings.json', 'rollback.json', 'memory.json'): shutil.copyfile(os.path.join(W, 'data', f), os.path.join(BLD, 'data', f))
jd({'attempts': [{'tag': 'attempt-1', 'result': 'not adopted: lighter than the old stand-ins (the wrong direction for the grey-white problem); at whole-ship distance only a few faint lines and the door tone changed; its renders were deleted', 'look': A1['look'], 'seal': A1['seal'], 'wear': A1['wear']},
    {'tag': 'attempt-2', 'result': 'adopted: deeper v2.1 grey-blue coat, light grey (not white) reefer with alternating insulation bays, dark seal + long-crease trim of the reefer module, grey door leaves, dark tail face', 'look': A2['look'], 'seal': A2['seal'], 'wear': A2['wear']}], 'limit': 2},
   os.path.join(BLD, 'data', 'attempts.json'))
for f in ('check-p7.json', 'uv-texture-p7.json'): shutil.copyfile(os.path.join(W, 'reports', f), os.path.join(BLD, 'reports', f))
for f in VIEWS: assert Image.open(os.path.join(W, 'views', f)).size == (1280, 720); shutil.copyfile(os.path.join(W, 'views', f), os.path.join(BLD, 'views', f))
SRCF = ['p7_inspect.py', 'p7_uv.py', 'p7_tex.py', 'p7_fbx.py', 'p7_render.py', 'p7_check.py', 'p7_package.py', 'k6_fbxio.py', 'fbx_raw.py', 'README-p7.md']
for f in SRCF: shutil.copyfile(os.path.join(HERE, f), os.path.join(BLD, 'source', f))
open(os.path.join(BLD, 'README.md'), 'w', encoding='utf-8', newline='\n').write(open(os.path.join(HERE, 'README-p7.md'), encoding='utf-8').read().replace('\r\n', '\n'))
jd({'package': 'ART-SHIP-C03-playable-v1/candidate-p7-exterior-material', 'task': 'MAIN465: first exterior material of the Snowy Owl C-03 (hull + two cargo doors); backup: bindings, targeted replacement, rollback and memory tables in the same package',
    'contract': {'path': 'Starship-Unreal-Lab/Docs/ArtContracts/ART-SHIP-C03-exterior-material-main465.json', 'sha256': CSHA}, 'units': 'centimetres; FBX raw frame = (UE x, -UE y, UE z) as all C-03 packages',
    'fbx': {m: {'sha256': r['sha256'], 'source': r['source'], 'sourceSha256': r['sourceSha256'], 'changedProperties': r['changedProperties'], 'unchangedNodes': r['unchangedNodes']} for m, r in FR.items()},
    'textures': {k: {'file': v['file'], 'sha256': v['sha256'], 'sRGB': v['sRGB'], 'compression': v['compression']} for k, v in BI['textures'].items()}, 'privateInstances': {k: v['slot'] for k, v in BI['instances'].items()},
    'slots': CT['slots'], 'slotAssignmentChanged': False, 'addedTriangles': 0, 'newSlots': 0, 'emissive': False, 'sharedInstancesChanged': False, 'estimatedGpuMemoryMiB': MEM['estimatedWithFullMipsMiB'], 'upperBoundMiB': MEM['upperBoundMiB_BC7_ORM'],
    'uv0': {k: UT['uv'][k] for k in ('islands', 'minGutterTexels', 'texelCmMedian', 'texelCmP5P95', 'stretchP95', 'stretchMax', 'mirroredTriangles', 'coveredFraction', 'overlapTexels')},
    'checks': '%d/%d' % (CK['passed'], CK['total']), 'views': {'files': ['views/' + v for v in VIEWS], 'kind': 'before / after, same camera, lights, exposure; Blender Cycles CPU 1280x720; before = flat slot stand-ins of every earlier C-03 CPU view (the native look is lighter); not engine pictures', 'changedFractionOfFrame': {k: v['changedFractionOfFrame'] for k, v in UT['renders'].items()}},
    'backup': {'bindings': 'data/bindings.json', 'rollback': 'data/rollback.json', 'memory': 'data/memory.json'}, 'reused': 'geometry / mechanism / collision / windshield / liner evidence of staging-p0 and P1-P5 (frozen, not re-run); 38 degree ramp kept; boarding treads closed',
    'notChecked': ['native import and MikkTSpace tangents in UE', 'parent material (engineering-owned)', 'appearance in Shipping / GPU', 'AO channel in engine lighting'], 'attempts': 'data/attempts.json (2 of 2 used)',
    'sourceFiles': {f: sha(os.path.join(BLD, 'source', f)) for f in SRCF}, 'installed': False, 'unrealVerified': False, 'gpuVerified': False}, os.path.join(BLD, 'manifest.json'))
files = sorted(os.path.relpath(os.path.join(d, f), BLD).replace(os.sep, '/') for d, _, fs in os.walk(BLD) for f in fs)
open(os.path.join(BLD, 'FILELIST.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s\t%d\n' % (f, os.path.getsize(os.path.join(BLD, f.replace('/', os.sep)))) for f in files))
files = sorted(files + ['FILELIST.txt'])
open(os.path.join(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (sha(os.path.join(BLD, f.replace('/', os.sep))), f) for f in files))
os.rename(BLD, PKG); print('P7_PACKAGE_OK', len(files) + 1, 'files', 'SHA256SUMS', sha(os.path.join(PKG, 'SHA256SUMS.txt')))
