# TL26 archive rack cassette faces B rolled out (Claude): freeze the candidate once (<name>.building -> SHA256SUMS -> rename): fbx/ (SM_TL26_Interior_Sample.fbx), views/ (three
# before | after figures) + views/raw/ (six frames), data/ (layout, check, build report, render report, pieces, shots), source/ and README.md; writes the sibling source directory
# and the handoff file.
# Usage: python -B m2_package.py <scratch dir> <work dir>
import sys, os, json, hashlib, shutil
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO = 'candidate-archive-cassette-faces-b', 'source-archive-cassette-faces-b', 'handoff-archive-cassette-faces-b.json'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen candidate, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SUMS = {}
for nm, pre in (('preview-archive-cassette-faces', '70cd3bf6'), ('candidate-b3-g2-glovebox-a', None), ('candidate-b3-g3-read-and-archive', '591d7cd0'), ('candidate-b8-helm-seat-grey', '46e24361')):
    P = j(ART, nm); s = sha(j(P, 'SHA256SUMS.txt')); SUMS[nm] = s; assert pre is None or s.startswith(pre), (nm, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, (nm, bad)
CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed'] and CK['fbxOk'], 'checks'
shutil.copy2(j(WORK, 'fbx', 'SM_TL26_Interior_Sample.fbx'), j(BLD, 'fbx', 'SM_TL26_Interior_Sample.fbx'))
RAW = j(WORK, 'views', 'raw'); REN = []
for f in sorted(os.listdir(RAW)):
    if f.startswith('render-report-'): REN += json.load(open(j(RAW, f), encoding='utf-8'))['renders']
    elif f.startswith('M1_') and f.endswith('.png'): shutil.copy2(j(RAW, f), j(BLD, 'views', 'raw', f))
assert len(os.listdir(j(BLD, 'views', 'raw'))) == 6 and len(REN) == 6, (os.listdir(j(BLD, 'views', 'raw')), len(REN))
for f in ('M2_turn_before_after.png', 'M2_near_before_after.png', 'M2_oblique_before_after.png'): shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('layout.json', 'check.json', 'build-report.json', 'pieces.npz'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(S, 'm2_shots.json'), j(BLD, 'data', 'm2_shots.json'))
json.dump({'renders': REN, 'note': 'Blender Cycles CPU, 4 threads, 64 samples, AgX, the batch 03 preview lights, exposure 0; author renders, not client captures. Before and after frames of one camera share camera, state, light, exposure and size.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['m2_layout.py', 'm1_layout.py', 'm2_check.py', 'm2_shots.py', 'm1_build_bl.py', 't2_build_bl.py', 'runjob_t3.py', 'm2_figs.py', 'm2_package.py', 'b2_kit.py', 'k6_fbxio.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-archive-faces-b.md'), j(SRCD, 'README-archive-faces-b.md')): shutil.copy2(j(S, 'README-archive-faces-b.md'), dst)
assert not any('__pycache__' in dp for dp, dn, fn in os.walk(BLD))
rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn: p = j(dp, f); rows.append((os.path.relpath(p, BLD).replace('\\', '/'), sha(p)))
rows.sort(); open(j(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows)); os.rename(BLD, PKG); S256 = sha(j(PKG, 'SHA256SUMS.txt'))
FB = CK['fbx']['SM_TL26_Interior_Sample']
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 archive rack: cassette face B (chosen) on all 14 static cassettes', 'author': 'Claude',
     'request': {'userMessage': '2026-12-01: "选 B" after preview-archive-cassette-faces; that brief: roll the chosen face out to the other cassette faces; cores, rails, movable cassette travel and aisle kept', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': SUMS,
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC,
                 'replace': {'fbx/SM_TL26_Interior_Sample.fbx': 'replaces candidate-b3-g2-glovebox-a/fbx/SM_TL26_Interior_Sample.fbx (e5bd0f89...): %d -> %d triangles, %d polygons equal to the base, slot MI_TL26_Surface unchanged' % (FB['base']['triangles'], FB['candidate']['triangles'], FB['polygonsEqualToBase'])},
                 'figures': ['views/M2_turn_before_after.png', 'views/M2_near_before_after.png', 'views/M2_oblique_before_after.png']},
     'checks': {'static': CK['static'], 'movable': CK['movable'], 'aisle': CK['aisle'], 'sight': CK['sight']['releaseFirstHit'], 'fbx': {k: FB[k] for k in ('polygonsEqualToBase', 'polygonsRemoved', 'polygonsAdded', 'rebuiltIdentical', 'metaEqual', 'boundsDeviationCm')}},
     'collision': 'unchanged: every new point is inside the archive_racks box (y 483.6..539) of the collision proposal',
     'engineering': ['import fbx/SM_TL26_Interior_Sample.fbx over the b3-g2 file (normals imported, same slot MI_TL26_Surface, no new texture or material); capture B2_06_archive_turn and B2_06_archive_near',
                     'rollback: candidate-b3-g2-glovebox-a/fbx/SM_TL26_Interior_Sample.fbx']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('M2_PACKAGE_OK', S256, len(rows) + 1)
