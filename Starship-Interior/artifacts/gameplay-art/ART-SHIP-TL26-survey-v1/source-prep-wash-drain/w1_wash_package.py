# TL26 prep wash station drain surface (Claude): freeze the preview directory once (<name>.building -> SHA256SUMS -> rename): views/ (three figures), views/raw/ (nine frames),
# data/ (layout, check, shots, render report, the A / B pieces), source/ and README.md; writes the sibling source directory and the handoff file. No FBX.
# Usage: python -B w1_wash_package.py <scratch dir> <work dir>
import sys, os, json, hashlib, shutil
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO = 'preview-prep-wash-drain', 'source-prep-wash-drain', 'handoff-prep-wash-drain.json'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen preview, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SUMS = {}
for nm, pre in (('candidate-glovebox-glove-ports-a', '5548dc2f'), ('candidate-b2-g2-crew-stations', None)):
    P = j(ART, nm); s = sha(j(P, 'SHA256SUMS.txt')); SUMS[nm] = s; assert pre is None or s.startswith(pre), (nm, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, (nm, bad)
assert sha(j(S, 'wP', 'data', 'pieces.npz')) == sha(j(ART, 'candidate-glovebox-glove-ports-a', 'data', 'pieces.npz')), 'base pieces differ from the frozen glove ports A'
CK = json.load(open(j(WORK, 'check.json'), encoding='utf-8')); assert CK['allPassed']
RAW = j(WORK, 'views', 'raw'); REN = []
for f in sorted(os.listdir(RAW)):
    if f.startswith('render-report-'): REN += json.load(open(j(RAW, f), encoding='utf-8'))['renders']
    elif f.startswith('M1_') and f.endswith('.png'): shutil.copy2(j(RAW, f), j(BLD, 'views', 'raw', f))
REN = list({r['file']: r for r in REN}.values()); assert len(os.listdir(j(BLD, 'views', 'raw'))) == 9 and len(REN) == 9, (os.listdir(j(BLD, 'views', 'raw')), len(REN))
for f in ('W1_starboard_now_A_B.png', 'W1_close_top_now_A_B.png', 'W1_close_rim_now_A_B.png'): shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
shutil.copy2(j(WORK, 'layout.json'), j(BLD, 'data', 'layout.json')); shutil.copy2(j(WORK, 'check.json'), j(BLD, 'data', 'check.json')); shutil.copy2(j(S, 'w1_wash_shots.json'), j(BLD, 'data', 'w1_wash_shots.json'))
for v in ('A', 'B'): shutil.copy2(j(WORK, v, 'data', 'pieces.npz'), j(BLD, 'data', 'pieces_%s.npz' % v))
json.dump({'renders': REN, 'note': 'Blender Cycles CPU, 4 threads, 64 samples, AgX, the batch 03 preview lights, exposure 0, 1280 x 720; CPU previews, not client captures. now / A / B frames of one camera share camera, light, exposure and size.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['w1_wash_layout.py', 'w1_wash_check.py', 'w1_wash_shots.py', 'm1_build_bl.py', 'runjob_t3.py', 'w1_wash_figs.py', 'w1_wash_package.py', 'b2_kit.py', 'k6_fbxio.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-prep-wash.md'), j(SRCD, 'README-prep-wash.md')): shutil.copy2(j(S, 'README-prep-wash.md'), dst)
assert not any('__pycache__' in dp for dp, dn, fn in os.walk(BLD))
rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn: p = j(dp, f); rows.append((os.path.relpath(p, BLD).replace('\\', '/'), sha(p)))
rows.sort(); open(j(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows)); os.rename(BLD, PKG); S256 = sha(j(PKG, 'SHA256SUMS.txt'))
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 prep wash station drain surface: two directions (A removable drain board, B folded sloping drain deck) for the choice; no formal asset yet', 'author': 'Claude',
     'request': {'userMessage': '2026-12-01 (pasted) + ArtRequests "TL26 · 准备间洗样台沥水面选稿": from the cumulative Interior_Sample of candidate-glovebox-glove-ports-a, camera B2_05_prep_starboard; show where the wet core lies, how it is held and how rinse water returns to the basin; A flush removable drain board with saddles, a finger notch and an edge on the basin rim; B the basin right rim folded into a sloping drain deck with a retaining edge, one folded sheet; one temporary wet core for scale; cabin materials, light and exposure; now / A / B full frame and two same-scale oblique close views; cold store, glove ports, archive rack, aisle and collision kept; CPU previews, formal asset after the choice', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': SUMS,
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'figures': ['views/W1_starboard_now_A_B.png', 'views/W1_close_top_now_A_B.png', 'views/W1_close_rim_now_A_B.png']},
     'engineering': ['nothing to import: previews only. After the choice SM_TL26_Interior_Sample is reissued over candidate-glovebox-glove-ports-a; the demo core is not an asset']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('W1_PACKAGE_OK', S256, len(rows) + 1)
