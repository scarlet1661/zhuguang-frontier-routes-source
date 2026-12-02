# TL26 prep cold store study (Claude): freeze the preview directory once (<name>.building -> SHA256SUMS -> rename): views/ (A and B full frames with caption, the close-up
# now | A | B), views/raw/ (six frames), data/ (layout, check, camera search, shots, render report, the A / B pieces), source/ and README.md; writes the sibling source
# directory and the handoff file. No FBX.
# Usage: python -B c1_cold_package.py <scratch dir> <work dir>
import sys, os, json, hashlib, shutil
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
EV = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence'
NAME, SRC, HO = 'preview-prep-cold-store', 'source-prep-cold-store', 'handoff-prep-cold-store.json'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen preview, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SUMS = {}
for nm, pre in (('candidate-prep-wash-drain-a', 'a8fd6c08'), ('import-plan-interior-sample-chain', 'dfdd481e')):
    P = j(ART, nm); s = sha(j(P, 'SHA256SUMS.txt')); SUMS[nm] = s; assert s.startswith(pre), (nm, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, (nm, bad)
assert sha(j(S, 'wX', 'data', 'pieces.npz')) == sha(j(ART, 'candidate-prep-wash-drain-a', 'data', 'pieces.npz')), 'base pieces differ from the frozen wash drain A'
BASEF = {'720': j(EV, 'TL26Batch02', 'shipping', 'after', '720', 'B2_05_prep_starboard_mat.png'), '1080': j(EV, 'TL26Batch02', 'shipping', 'after', '1080', 'B2_05_prep_starboard_mat.png')}
BASESHA = {k: sha(p) for k, p in BASEF.items()}; assert BASESHA['720'].startswith('9397a5a3') and BASESHA['1080'].startswith('c9c46a6f'), BASESHA
CK = json.load(open(j(WORK, 'check.json'), encoding='utf-8')); assert CK['allPassed']
RAW = j(WORK, 'views', 'raw'); REN = []
for f in sorted(os.listdir(RAW)):
    if f.startswith('render-report-'): REN += json.load(open(j(RAW, f), encoding='utf-8'))['renders']
    elif f.startswith('M1_') and f.endswith('.png'): shutil.copy2(j(RAW, f), j(BLD, 'views', 'raw', f))
REN = list({r['file']: r for r in REN}.values()); assert len(os.listdir(j(BLD, 'views', 'raw'))) == 6 and len(REN) == 6, (os.listdir(j(BLD, 'views', 'raw')), len(REN))
for f in ('C1_starboard_A.png', 'C1_starboard_B.png', 'C1_close_now_A_B.png'): shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('layout.json', 'check.json', 'cams.json'): shutil.copy2(j(WORK, f), j(BLD, 'data', f))
shutil.copy2(j(S, 'c1_cold_shots.json'), j(BLD, 'data', 'c1_cold_shots.json'))
for v in ('A', 'B'): shutil.copy2(j(WORK, v, 'data', 'pieces.npz'), j(BLD, 'data', 'pieces_%s.npz' % v))
json.dump({'renders': REN, 'baseClientFrame': {k: {'file': os.path.relpath(p, os.path.dirname(os.path.dirname(EV))).replace('\\', '/'), 'sha256': BASESHA[k]} for k, p in BASEF.items()},
           'note': 'Blender Cycles CPU, 4 threads, 64 samples, AgX, the batch 03 preview lights, exposure 0, 1280 x 720, doors closed; CPU previews, not client captures. The scene is the cumulative Interior_Sample 0cf67e37 without the wash study demo core (not an asset).'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['c1_cold_cams.py', 'c1_base.py', 'c1_cold_layout.py', 'c1_cold_check.py', 'c1_cold_shots.py', 'm1_build_bl.py', 'runjob_t3.py', 'c1_cold_figs.py', 'c1_cold_package.py', 'b2_kit.py', 'k6_fbxio.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-prep-cold-store.md'), j(SRCD, 'README-prep-cold-store.md')): shutil.copy2(j(S, 'README-prep-cold-store.md'), dst)
assert not any('__pycache__' in dp for dp, dn, fn in os.walk(BLD))
rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn: p = j(dp, f); rows.append((os.path.relpath(p, BLD).replace('\\', '/'), sha(p)))
rows.sort(); open(j(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows)); os.rename(BLD, PKG); S256 = sha(j(PKG, 'SHA256SUMS.txt'))
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 prep cold store: two exterior directions (A flush insulated door, B split upper / lower sample cold store) for the choice; no formal mesh yet', 'author': 'Claude',
     'request': {'userMessage': '2026-12-01: from the cumulative Interior_Sample 0cf67e37, an existing normal-client base camera where a passing player sees the door; same camera / light, doors closed; A flush insulated door with the thick edge in the mouth, a short compression handle and a short visible seal lip; B upper / lower compartments with grip and door seam in one horizontal structure; door opening and thickness readable at normal distance first; aisle, collision and neighbours kept, cabin materials; full frames + one close comparison, camera and image source marked; formal mesh after the choice', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': SUMS,
     'camera': {'name': 'B2_05_prep_starboard_mat', 'eye': [500, 372, 162], 'target': [505, 520, 98], 'hfov': 83, 'baseClientFrame': {k: v for k, v in BASESHA.items()}, 'search': 'data/cams.json: 160 TL26 client cameras; the door face is seen only by this material camera (67 % of the door samples) and by two grey assembly cameras'},
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'figures': ['views/C1_starboard_A.png', 'views/C1_starboard_B.png', 'views/C1_close_now_A_B.png']},
     'engineering': ['nothing to import: previews only. After the choice SM_TL26_Interior_Sample is reissued over candidate-prep-wash-drain-a (0cf67e37); collision box prep_cold_store unchanged']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('C1_PACKAGE_OK', S256, len(rows) + 1)
