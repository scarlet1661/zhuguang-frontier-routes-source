# TL26 rest cabin bunk study (Claude): freeze the preview directory once (<name>.building -> SHA256SUMS -> rename): views/ (now / A / B full frames with caption, the
# foot-end close-up now | A | B), views/raw/ (six frames), data/ (layout, check, camera search, shots, render report, the A / B pieces), source/ and README.md; writes the
# sibling source directory and the handoff file. No FBX.
# Usage: python -B r3_package.py <scratch dir> <work dir>
import sys, os, json, hashlib, shutil
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO = 'preview-rest-cabin-bunks', 'source-rest-cabin-bunks', 'handoff-rest-cabin-bunks.json'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen preview, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SUMS = {}
for nm, pre in (('candidate-b6-r1-suit-drape', '7c3da04c'), ('candidate-prep-cold-store-a', '48b3f9cb'), ('candidate-b8-helm-seat-grey', '46e24361')):
    P = j(ART, nm); s = sha(j(P, 'SHA256SUMS.txt')); SUMS[nm] = s; assert s.startswith(pre), (nm, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, (nm, bad)
CREW = sha(j(ART, 'candidate-b6-r1-suit-drape', 'fbx', 'SM_TL26_Interior_Crew.fbx')); assert CREW.startswith('45b3c05f'), CREW
CK = json.load(open(j(WORK, 'check.json'), encoding='utf-8')); assert CK['allPassed']
RAW = j(WORK, 'views', 'raw'); REN = []
for f in sorted(os.listdir(RAW)):
    if f.startswith('render-report-'): REN += json.load(open(j(RAW, f), encoding='utf-8'))['renders']
    elif f.startswith('M1_') and f.endswith('.png'): shutil.copy2(j(RAW, f), j(BLD, 'views', 'raw', f))
REN = list({r['file']: r for r in REN}.values()); assert len(os.listdir(j(BLD, 'views', 'raw'))) == 6 and len(REN) == 6, (os.listdir(j(BLD, 'views', 'raw')), len(REN))
for f in ('R3_stand_now.png', 'R3_stand_A.png', 'R3_stand_B.png', 'R3_foot_now_A_B.png'): shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('layout.json', 'check.json', 'cams.json'): shutil.copy2(j(WORK, f), j(BLD, 'data', f))
shutil.copy2(j(S, 'r3_shots.json'), j(BLD, 'data', 'r3_shots.json'))
for v in ('A', 'B'): shutil.copy2(j(WORK, v, 'data', 'pieces.npz'), j(BLD, 'data', 'pieces_%s.npz' % v))
json.dump({'renders': REN, 'note': 'Blender Cycles CPU, 4 threads, 64 samples, AgX, the P0 preview room lights (the rest cabin has its own at (0, -270, 250)), exposure 0, 1280 x 720; design previews, not client captures. No client camera sees the bunks (data/cams.json).'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['r3_base.py', 'r3_cams.py', 'r3_kit.py', 'r3_layout.py', 'r3_check.py', 'r3_shots.py', 'm1_build_bl.py', 'runjob_t3.py', 'r3_figs.py', 'r3_package.py', 'b2_kit.py', 'k6_fbxio.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-rest-cabin-bunks.md'), j(SRCD, 'README-rest-cabin-bunks.md')): shutil.copy2(j(S, 'README-rest-cabin-bunks.md'), dst)
assert not any('__pycache__' in dp for dp, dn, fn in os.walk(BLD))
rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn: p = j(dp, f); rows.append((os.path.relpath(p, BLD).replace('\\', '/'), sha(p)))
rows.sort(); open(j(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows)); os.rename(BLD, PKG); S256 = sha(j(PKG, 'SHA256SUMS.txt'))
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 rest cabin: bunks, mattresses and upper-bunk access, two directions (A wall-hung, B side frames) for the choice; no formal mesh yet', 'author': 'Claude',
     'request': {'userMessage': '2026-12-01 (pasted brief): rest_cabin bunks from the current cumulative assembly; a standing view on R3 where the bunks are naturally seen; A wall-hung bunks (thin upper deck cantilevered from the wall, visible beam roots and ends, two-level steps and the upper grab as one group at the foot end), B side-frame bunks (end frames from the base to the upper bunk carrying both, step up inside the end frame, wide opening on the aisle side); mattresses with compressed thickness, rounded edges and wall closure, made-up bedding; now / A / B same camera and light + foot-end close-up; feet, hands, lower sit-up and R3 checked; standby (wardrobe / wash cell) only if the same camera sees them', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': SUMS, 'editingBase': {'SM_TL26_Interior_Crew': {'file': 'candidate-b6-r1-suit-drape/fbx/SM_TL26_Interior_Crew.fbx', 'sha256': CREW}},
     'camera': {'name': 'r3_stand (author, walkable: route R3 waypoint (110, -270))', 'eye': [110, -270, 162], 'target': [-30, -400, 92], 'hfov': 83, 'clientFrame': None,
                'search': 'data/cams.json: 160 TL26 client cameras with Shipping captures; 16 have the bunks inside their frame, none sees a single bunk sample (walls / hull in the way); the rest cabin has no client capture'},
     'standby': 'not started: from r3_stand the wardrobe and the wash cell are out of frame',
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'figures': ['views/R3_stand_now.png', 'views/R3_stand_A.png', 'views/R3_stand_B.png', 'views/R3_foot_now_A_B.png']},
     'engineering': ['nothing to import: previews only. After the choice SM_TL26_Interior_Crew is reissued over candidate-b6-r1-suit-drape (45b3c05f) with per-element collision proposals for the new bunk parts; SM_TL26_Interior_Sample (cold store A 91466bf9) is not touched']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('R3_PACKAGE_OK', S256, len(rows) + 1)
