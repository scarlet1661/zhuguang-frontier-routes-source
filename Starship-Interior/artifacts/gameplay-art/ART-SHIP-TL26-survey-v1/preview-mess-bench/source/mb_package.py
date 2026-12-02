# TL26 mess bench study (Claude): freeze preview-mess-bench once (<name>.building -> SHA256SUMS -> rename, retried on a transient lock): views/ (three now | A | B
# sheets) + views/raw/ (nine frames), data/ (layout, check, cams, shots, render report, pieces_A / pieces_B), source/ and README.md; writes the sibling source
# directory and the handoff file. No FBX.
# Usage: python -B mb_package.py <scratch dir> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO = 'preview-mess-bench', 'source-mess-bench', 'handoff-mess-bench.json'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
BASEPKG = j(ART, 'candidate-mess-galley-a')
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen preview, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
s = sha(j(BASEPKG, 'SHA256SUMS.txt')); assert s.startswith('255be339'), s
bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(BASEPKG, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(BASEPKG, *f.split('/'))) != h]; assert not bad, bad
FB = sha(j(BASEPKG, 'fbx', 'SM_TL26_Interior_Crew.fbx')); assert FB.startswith('b684ae82'), FB
CK = json.load(open(j(WORK, 'check.json'), encoding='utf-8')); assert CK['allPassed']
RAW = sorted(f for f in os.listdir(j(WORK, 'views', 'raw')) if f.endswith('.png')); assert len(RAW) == 9, RAW
for f in RAW: shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['MB_full_now_A_B.png', 'MB_low_now_A_B.png', 'MB_lowgrey_now_A_B.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', 'figs', f), j(BLD, 'views', f))
for f in ('layout.json', 'check.json', 'cams.json', 'mb_shots.json'): shutil.copy2(j(WORK, f), j(BLD, 'data', f))
for v in ('A', 'B'): shutil.copy2(j(WORK, v, 'data', 'pieces.npz'), j(BLD, 'data', 'pieces_%s.npz' % v))
REN = []
for t in ('now', 'A', 'B'): REN += json.load(open(j(WORK, 'views', 'raw', 'render-report-%s.json' % t), encoding='utf-8'))['renders']
assert sorted(r['file'] for r in REN) == RAW
json.dump({'renders': REN, 'note': 'r4_build_bl.py render mode (the Interior_Crew builder of candidate-mess-galley-a); now = that package\'s data/pieces.npz, A / B = data/pieces_A.npz / pieces_B.npz. Blender Cycles CPU, 64 samples, AgX, P0 preview lights, exposure 0, 1280 x 720; author renders, not client captures. M1_full_look_now.png is pixel-identical to candidate-mess-galley-a/views/raw/M1_full_look_A.png (PNG metadata differs).'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['mb_layout.py', 'mb_check.py', 'mb_cams.py', 'mb_shots.py', 'mb_figs.py', 'mb_package.py', 'ms_kit.py', 'r3_kit.py', 'b2_kit.py', 'k6_fbxio.py', 'r4_build_bl.py', 'runjob_t3.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-mess-bench.md'), j(SRCD, 'README-mess-bench.md')): shutil.copy2(j(S, 'README-mess-bench.md'), dst)
assert not any('__pycache__' in dp for dp, dn, fn in os.walk(BLD))
rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn: p = j(dp, f); rows.append((os.path.relpath(p, BLD).replace('\\', '/'), sha(p)))
rows.sort(); open(j(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows))
for k in range(10):
    try: os.rename(BLD, PKG); break
    except PermissionError:
        if k == 9: raise
        time.sleep(3)
S256 = sha(j(PKG, 'SHA256SUMS.txt'))
SHJ = json.load(open(j(WORK, 'mb_shots.json'), encoding='utf-8')); SH = {x['name']: x for x in SHJ['shots']}; LAY = json.load(open(j(WORK, 'layout.json'), encoding='utf-8'))
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 duty room mess bench under the port window, two directions (A wall-hugging thin shell, B cantilever) for the choice; no formal mesh yet', 'author': 'Claude',
     'request': {'userMessage': '2026-12-02: mess_bench next to the table under the port window, from the cumulative candidate-mess-galley-a; two previews at the same cameras. A wall-hugging thin-shell bench, whole cushion front edge rolled down, both ends show how the seat tub holds the cushion; B cantilever bench, two supports with plate thickness from the port wall, toes reach under the table when seated. Both get seat height, table-edge distance and the cushion-to-wall closure right; table, galley, bunks and aisle from version A. now / A / B full frames at the previous standing camera plus a same-scale low table-edge oblique showing the seat and the mounting roots; wait for the choice, then the formal asset', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': {'candidate-mess-galley-a': s},
     'editingBase': {'SM_TL26_Interior_Crew': {'file': 'candidate-mess-galley-a/fbx/SM_TL26_Interior_Crew.fbx', 'sha256': FB}},
     'cameras': {'full': {k: SH['full'][k] for k in ('eye', 'target', 'hfov')}, 'low': {k: SH['low'][k] for k in ('eye', 'target', 'hfov')},
                 'note': 'full = the standing camera of preview-mess-galley unchanged; low = author camera chosen in data/cams.json (96 eye x target pairs at the aft end of the table, 12 cm clear of every collision box; score = worst of A / B of min(seat-top share, mounting-root share)); not client cameras'},
     'ergonomics': LAY['ergonomics'],
     'change': {'dropped': LAY['dropped'], 'A': {k: LAY['A'][k] for k in ('newFaces', 'newTriangles')}, 'B': {k: LAY['B'][k] for k in ('newFaces', 'newTriangles')}},
     'checks': {v: {'routes': {k: r['marginToCapsuleCm'] for k, r in CK[v]['routes'].items()}, 'measured': CK[v]['measured'], 'thighs': CK[v]['thighs']['piecesInside'], 'feet': CK[v]['feet'],
                    'clear': CK[v]['clear'], 'mesh': {'minCross2': CK[v]['mesh']['minCross2'], 'coplanarMaxMm2': float(CK[v]['mesh']['coplanar']['maxOverlapMm2'])}, 'ok': CK[v]['ok']} for v in ('A', 'B')},
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'figures': ['views/' + f for f in FIGS]},
     'engineering': ['nothing to import: previews only. After the choice SM_TL26_Interior_Crew is reissued over candidate-mess-galley-a (b684ae82) with per-element collision proposals for the new bench parts (mess_bench box replaced); Interior_Sample, HelmSeat and ArchiveCore are not touched']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('MB_PACKAGE_OK', S256, len(rows) + 1)
