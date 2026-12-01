# TL26 archive rack cassette face study (Claude): freeze the preview directory once (<name>.building -> SHA256SUMS -> rename): views/ (three figures), views/raw/ (ten frames),
# data/ (layout, check, shots, render report, the A / B ship pieces), source/ and README.md; writes the sibling source directory and the handoff file. No FBX.
# Usage: python -B m1_package.py <scratch dir> <work dir>
import sys, os, json, hashlib, shutil
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO = 'preview-archive-cassette-faces', 'source-archive-cassette-faces', 'handoff-archive-cassette-faces.json'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen preview, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SUMS = {}
for nm, pre in (('candidate-b8-helm-seat-grey', '46e24361'), ('candidate-b3-g3-read-and-archive', '591d7cd0')):
    P = j(ART, nm); s = sha(j(P, 'SHA256SUMS.txt')); SUMS[nm] = s; assert s.startswith(pre), (nm, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, (nm, bad)
assert sha(j(WORK, 'now', 'data', 'pieces.npz')) == sha(j(ART, 'candidate-b8-helm-seat-grey', 'data', 'pieces.npz'))
CK = json.load(open(j(WORK, 'check.json'), encoding='utf-8')); assert CK['allPassed']
RAW = j(WORK, 'views', 'raw'); REN = []
for f in sorted(os.listdir(RAW)):
    if f.startswith('render-report-'): REN += json.load(open(j(RAW, f), encoding='utf-8'))['renders']
    elif f.startswith('M1_') and f.endswith('.png'): shutil.copy2(j(RAW, f), j(BLD, 'views', 'raw', f))
assert len(os.listdir(j(BLD, 'views', 'raw'))) == 10 and len({r['file'] for r in REN}) == 10, (os.listdir(j(BLD, 'views', 'raw')), len(REN))
REN = list({r['file']: r for r in REN}.values())
for f in ('M1_turn_now_A_B.png', 'M1_near_now_A_B.png', 'M1_grey_A_B.png'): shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
shutil.copy2(j(WORK, 'layout.json'), j(BLD, 'data', 'layout.json')); shutil.copy2(j(WORK, 'check.json'), j(BLD, 'data', 'check.json')); shutil.copy2(j(S, 'm1_shots.json'), j(BLD, 'data', 'm1_shots.json'))
for v in ('A', 'B'): shutil.copy2(j(WORK, v, 'data', 'pieces.npz'), j(BLD, 'data', 'pieces_%s.npz' % v))
json.dump({'renders': REN, 'note': 'Blender Cycles CPU, 4 threads, 64 samples, AgX, the batch 03 preview lights, exposure 0 (grey views: studio key and fill); author previews, not client captures. now / A / B frames of one camera share camera, state, light, exposure and size.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['m1_layout.py', 'm1_check.py', 'm1_shots.py', 'm1_build_bl.py', 'runjob_t3.py', 'm1_figs.py', 'm1_package.py', 'b2_kit.py', 'k6_fbxio.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-archive-faces.md'), j(SRCD, 'README-archive-faces.md')): shutil.copy2(j(S, 'README-archive-faces.md'), dst)
assert not any('__pycache__' in dp for dp, dn, fn in os.walk(BLD))
rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn: p = j(dp, f); rows.append((os.path.relpath(p, BLD).replace('\\', '/'), sha(p)))
rows.sort(); open(j(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows)); os.rename(BLD, PKG); S256 = sha(j(PKG, 'SHA256SUMS.txt'))
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 archive rack: cassette face study A / B on one static cassette, for the choice; rollout to the other faces after the choice', 'author': 'Claude',
     'request': {'userMessage': '2026-12-01: one static cassette of the middle column, the original next to it for comparison; cameras, light and exposure of B2_06_archive_turn and B2_06_archive_near; A top edge folded back into a continuous recessed grip with visible sheet thickness and finger room, B short bridge handle with its ends sunk into stamped seats; yellow only at the actual release; clear layers of rack mouth, face and handle; two now / A / B figures at the same cameras and a grey oblique of thickness and joints; cores, rails, movable cassette travel and aisle kept', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': SUMS, 'slot': CK and json.load(open(j(WORK, 'layout.json'), encoding='utf-8'))['slot'],
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'figures': ['views/M1_turn_now_A_B.png', 'views/M1_near_now_A_B.png', 'views/M1_grey_A_B.png']},
     'engineering': ['nothing to import: previews only. After the choice the chosen face goes on every static cassette (SM_TL26_Interior_Sample reissued); the movable cassette, rails, cores and placements stay']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('M1_PACKAGE_OK', S256, len(rows) + 1)
