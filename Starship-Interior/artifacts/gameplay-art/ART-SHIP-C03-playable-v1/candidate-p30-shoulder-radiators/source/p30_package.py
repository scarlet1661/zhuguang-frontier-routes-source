# ART-SHIP-C03 candidate-p30-shoulder-radiators (Claude, MAIN751): package in <pkg>.building, SHA256SUMS, rename (freeze once); also writes the
# sibling source-p30-shoulder-radiators directory (scripts + README).
# Usage: python -B p30_package.py <scratch p30 dir> <work dir (both sides)> <camera fit dir>
import sys, os, json, hashlib, shutil
sys.dont_write_bytecode = True
S, WORK, FIT = sys.argv[1:4]
SHIP = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-C03-playable-v1'
PKG = os.path.join(SHIP, 'candidate-p30-shoulder-radiators'); BLD = PKG + '.building'; SRCD = os.path.join(SHIP, 'source-p30-shoulder-radiators')
assert not os.path.exists(PKG) and not os.path.exists(SRCD), 'frozen package or source exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'blend', 'views', 'data', 'source'): os.makedirs(os.path.join(BLD, d))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); j = os.path.join
PM = json.load(open(j(WORK, 'data', 'part-map.json'), encoding='utf-8')); CK = json.load(open(j(WORK, 'data', 'check-p30.json'), encoding='utf-8')); assert CK['passed'] == CK['total'] == 11
shutil.copy2(j(WORK, 'fbx', 'SM_C03_Hull.fbx'), j(BLD, 'fbx', 'SM_C03_Hull.fbx')); assert sha(j(BLD, 'fbx', 'SM_C03_Hull.fbx')) == PM['fbx']['sha256']
shutil.copy2(j(WORK, 'blend', 'C03_p30_shoulder_radiators.blend'), j(BLD, 'blend', 'C03_p30_shoulder_radiators.blend'))
for f in ('part-map.json', 'check-p30.json', 'visual-diff.json', 'new_faces.npz'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(S, 'views.json'), j(BLD, 'data', 'views.json')); shutil.copy2(j(FIT, 'camera-fit.json'), j(BLD, 'data', 'camera-fit.json'))
REN = {'pair': json.load(open(j(WORK, 'views', 'render-report.json'), encoding='utf-8')), 'grey': json.load(open(j(WORK, 'grey', 'render-report.json'), encoding='utf-8')),
       'note': 'Blender Cycles CPU, 4 threads, AgX exposure 0, seed 7, OIDN; pair 128 samples 1280 x 720, grey 64 samples'}
json.dump(REN, open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
RB = {'schema': 'c03-p30-rollback/1', 'asset': '/Game/Wayfarer/Inspection512/C03Hull/Meshes/SM_C03_Hull', 'restoreFbx': PM['source']['path'], 'restoreSha256': PM['source']['sha256'],
      'slots': PM['slots'], 'materials': 'unchanged: the four P20 instances MI_C03_P20_Exterior_mat_0028 / 0000 / 0004 / 0003 by slot name', 'collision': 'unchanged (separate proposal, not part of the display mesh)',
      'how': 'reimport the restore FBX to the same asset; nothing else was added or changed by P30'}
json.dump(RB, open(j(BLD, 'data', 'rollback.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for f in sorted(os.listdir(j(WORK, 'views'))):
    if f.endswith('.png'): shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in sorted(os.listdir(j(WORK, 'grey'))):
    if f.endswith('.png'): shutil.copy2(j(WORK, 'grey', f), j(BLD, 'views', f))
SCRIPTS = ('p30_build.py', 'p30_check.py', 'p30_render.py', 'p30_diff.py', 'p30_fit2.py', 'p30_package.py', 'k6_fbxio.py')
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
shutil.copy2(j(S, 'README-p30.md'), j(BLD, 'README.md')); shutil.copy2(j(S, 'README-p30.md'), j(BLD, 'source', 'README-p30.md')); shutil.copy2(j(S, 'README-p30.md'), j(SRCD, 'README-p30.md'))
assert not any('__pycache__' in dp for dp, dn, fn in os.walk(BLD))
rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn:
        p = j(dp, f); rel = os.path.relpath(p, BLD).replace('\\', '/')
        if rel != 'SHA256SUMS.txt': rows.append((rel, sha(p)))
rows.sort(); open(j(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows))
os.rename(BLD, PKG); print('P30_PACKAGE_OK', sha(j(PKG, 'SHA256SUMS.txt')), len(rows) + 1, PM['fbx']['sha256'][:8])
