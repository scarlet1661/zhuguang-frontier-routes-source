# TL26 mess table + galley study (Claude): freeze preview-mess-galley once (<name>.building -> SHA256SUMS -> rename): views/ (three now | A | B sheets) + views/raw/ (nine
# frames), data/ (layout, check, cams, shots, render report, pieces_A / pieces_B), source/ and README.md; writes the sibling source directory and the handoff file. No FBX.
# Usage: python -B ms_package.py <scratch dir> <work dir>
import sys, os, json, hashlib, shutil
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO = 'preview-mess-galley', 'source-mess-galley', 'handoff-mess-galley.json'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
BASEPKG = j(ART, 'candidate-rest-cabin-bunks-a')
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen preview, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
s = sha(j(BASEPKG, 'SHA256SUMS.txt')); assert s.startswith('cf563e24'), s
bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(BASEPKG, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(BASEPKG, *f.split('/'))) != h]; assert not bad, bad
assert sha(j(S, 'wRA', 'data', 'pieces.npz')) == sha(j(BASEPKG, 'data', 'pieces.npz')), 'base pieces differ from candidate-rest-cabin-bunks-a'
FB = sha(j(BASEPKG, 'fbx', 'SM_TL26_Interior_Crew.fbx'))
CK = json.load(open(j(WORK, 'check.json'), encoding='utf-8')); assert CK['allPassed']
RAW = sorted(f for f in os.listdir(j(WORK, 'views', 'raw')) if f.endswith('.png')); assert len(RAW) == 9, RAW
for f in RAW: shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['MS_full_now_A_B.png', 'MS_near_now_A_B.png', 'MS_side_now_A_B.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', 'figs', f), j(BLD, 'views', f))
for f in ('layout.json', 'check.json', 'cams.json', 'ms_shots.json'): shutil.copy2(j(WORK, f), j(BLD, 'data', f))
for v in ('A', 'B'): shutil.copy2(j(WORK, v, 'data', 'pieces.npz'), j(BLD, 'data', 'pieces_%s.npz' % v))
REN = []
for t in ('now', 'A', 'B'): REN += json.load(open(j(WORK, 'views', 'raw', 'render-report-%s.json' % t), encoding='utf-8'))['renders']
assert sorted(r['file'] for r in REN) == RAW
json.dump({'renders': REN, 'note': 'r4_build_bl.py render mode (the Interior_Crew export builder of candidate-rest-cabin-bunks-a); now = that package\'s pieces, A / B = data/pieces_A.npz / pieces_B.npz. Blender Cycles CPU, 64 samples, AgX, P0 preview lights, exposure 0, 1280 x 720; author renders, not client captures.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['ms_kit.py', 'ms_layout.py', 'ms_check.py', 'ms_cams.py', 'ms_shots.py', 'ms_figs.py', 'ms_package.py', 'r3_kit.py', 'b2_kit.py', 'r4_build_bl.py', 'runjob_t3.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-mess-galley.md'), j(SRCD, 'README-mess-galley.md')): shutil.copy2(j(S, 'README-mess-galley.md'), dst)
assert not any('__pycache__' in dp for dp, dn, fn in os.walk(BLD))
rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn: p = j(dp, f); rows.append((os.path.relpath(p, BLD).replace('\\', '/'), sha(p)))
rows.sort(); open(j(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows)); os.rename(BLD, PKG); S256 = sha(j(PKG, 'SHA256SUMS.txt'))
SHJ = json.load(open(j(WORK, 'ms_shots.json'), encoding='utf-8')); FULL = next(x for x in SHJ['shots'] if x['name'] == 'full'); LAY = json.load(open(j(WORK, 'layout.json'), encoding='utf-8'))
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 duty room mess table and galley counter, two directions (A short-stop meal place, B shift-handover shared place) for the choice; no formal mesh yet', 'author': 'Claude',
     'request': {'userMessage': '2026-12-02 (pasted brief): mess table + galley from candidate-rest-cabin-bunks-a (bunks kept); locate mess_table / galley / galley_upper by staging-p0 layout and the current collision; one walkable standing camera showing table and counter; A hot meal tray let into the counter, cup at hand, one clear setting on the table, visible edge and support roots; B one removable restraint tray linking counter and table, real support edge and finger openings, cutlery held in the stowed position; now / A / B full frames same camera / exposure / frame, a table-edge oblique close-up and a side grey view each; aisle, door travel and bunk use kept; backup (two eyes) only if table and counter hide each other', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': {'candidate-rest-cabin-bunks-a': s},
     'editingBase': {'SM_TL26_Interior_Crew': {'file': 'candidate-rest-cabin-bunks-a/fbx/SM_TL26_Interior_Crew.fbx', 'sha256': FB}},
     'camera': {'name': 'full (author, walkable standing eye)', 'eye': FULL['eye'], 'target': FULL['target'], 'hfov': FULL['hfov'], 'clientFrame': None,
                'search': 'data/cams.json: 105 standing eyes (162) on a 25 x 20 cm grid of the duty room where the R3 capsule clears every collision box; chosen = best worst-case score over now / A / B (table top and counter top 100 % visible now); client cameras not searched'},
     'standby': 'not triggered: at the standing eye the table and the counter do not hide each other',
     'change': {'dropped': LAY['dropped'], 'A': {k: LAY['A'][k] for k in ('newFaces', 'newTriangles')}, 'B': {k: LAY['B'][k] for k in ('newFaces', 'newTriangles')}},
     'checks': {v: {'routes': {k: r['marginToCapsuleCm'] for k, r in CK[v]['routes'].items()}, 'door': CK[v]['door'], 'bunks': CK[v]['bunks'], 'knees': CK[v]['knees']['piecesInside'], 'mesh': {'minCross2': CK[v]['mesh']['minCross2'], 'coplanarMaxMm2': float(CK[v]['mesh']['coplanar']['maxOverlapMm2'])}, 'ok': CK[v]['ok']} for v in ('A', 'B')},
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'figures': ['views/' + f for f in FIGS]},
     'engineering': ['nothing to import: previews only. After the choice SM_TL26_Interior_Crew is reissued over candidate-rest-cabin-bunks-a (33f0efbb) with per-element collision proposals for the new mess / galley parts; Interior_Sample, HelmSeat and ArchiveCore are not touched']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('MS_PACKAGE_OK', S256, len(rows) + 1)
