# TL26 prep glovebox glove ports (Claude): freeze the preview directory once (<name>.building -> SHA256SUMS -> rename): views/ (two figures), views/raw/ (nine frames),
# data/ (layout, check, shots, render report, the A / B pieces), source/ and README.md; writes the sibling source directory and the handoff file. No FBX.
# Usage: python -B g1_package.py <scratch dir> <work dir>
import sys, os, json, hashlib, shutil
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO = 'preview-glovebox-glove-ports', 'source-glovebox-glove-ports', 'handoff-glovebox-glove-ports.json'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen preview, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SUMS = {}
for nm, pre in (('candidate-archive-cassette-faces-b', 'f9f940fa'), ('candidate-b3-g2-glovebox-a', None)):
    P = j(ART, nm); s = sha(j(P, 'SHA256SUMS.txt')); SUMS[nm] = s; assert pre is None or s.startswith(pre), (nm, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, (nm, bad)
assert sha(j(S, 'wE', 'data', 'pieces.npz')) == sha(j(ART, 'candidate-archive-cassette-faces-b', 'data', 'pieces.npz')), 'base pieces differ from the frozen rack faces B'
CK = json.load(open(j(WORK, 'check.json'), encoding='utf-8')); assert CK['allPassed']
RAW = j(WORK, 'views', 'raw'); REN = []
for f in sorted(os.listdir(RAW)):
    if f.startswith('render-report-'): REN += json.load(open(j(RAW, f), encoding='utf-8'))['renders']
    elif f.startswith('M1_') and f.endswith('.png'): shutil.copy2(j(RAW, f), j(BLD, 'views', 'raw', f))
REN = list({r['file']: r for r in REN}.values()); assert len(os.listdir(j(BLD, 'views', 'raw'))) == 9 and len(REN) == 9, (os.listdir(j(BLD, 'views', 'raw')), len(REN))
for f in ('G1_work_now_A_B.png', 'G1_grey_now_A_B.png'): shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
shutil.copy2(j(WORK, 'layout.json'), j(BLD, 'data', 'layout.json')); shutil.copy2(j(WORK, 'check.json'), j(BLD, 'data', 'check.json')); shutil.copy2(j(S, 'g1_shots.json'), j(BLD, 'data', 'g1_shots.json'))
for v in ('A', 'B'): shutil.copy2(j(WORK, v, 'data', 'pieces.npz'), j(BLD, 'data', 'pieces_%s.npz' % v))
json.dump({'renders': REN, 'note': 'Blender Cycles CPU, 4 threads, 64 samples, AgX; the work view with the batch 03 preview lights, exposure 0, 1280 x 720; the grey views with a studio key and fill, one mid grey. Author previews, not client captures.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['g1_layout.py', 'g1_check.py', 'g1_shots.py', 'm1_build_bl.py', 'runjob_t3.py', 'g1_figs.py', 'g1_package.py', 'b2_kit.py', 'k6_fbxio.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-glove-ports.md'), j(SRCD, 'README-glove-ports.md')): shutil.copy2(j(S, 'README-glove-ports.md'), dst)
assert not any('__pycache__' in dp for dp, dn, fn in os.walk(BLD))
rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn: p = j(dp, f); rows.append((os.path.relpath(p, BLD).replace('\\', '/'), sha(p)))
rows.sort(); open(j(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows)); os.rename(BLD, PKG); S256 = sha(j(PKG, 'SHA256SUMS.txt'))
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 prep glovebox: two glove-port directions (A folded press ring, B split clamp) for the choice; no formal asset yet', 'author': 'Claude',
     'request': {'userMessage': '2026-12-01: the two glove ports of the prep glovebox; see TL26Batch03/shipping/after/720 B3_07_prep_gloves_mat.png and B2_04_prep_work_mat.png; show how the rubber cuff is fixed to the panel; A folded metal press ring over the everted cuff, B removable split clamp hinged on one side, a short catch against the panel on the other; base = the cumulative Interior_Sample of candidate-archive-cassette-faces-b; keep rack faces B, the bore, the glove pose and the work tray clearance; original materials and lighting; 720p now / A / B at the normal working distance and one grey oblique comparison; formal asset after the choice', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': SUMS,
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'figures': ['views/G1_work_now_A_B.png', 'views/G1_grey_now_A_B.png']},
     'engineering': ['nothing to import: previews only. After the choice SM_TL26_Interior_Sample is reissued with the chosen ports over candidate-archive-cassette-faces-b']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('G1_PACKAGE_OK', S256, len(rows) + 1)
