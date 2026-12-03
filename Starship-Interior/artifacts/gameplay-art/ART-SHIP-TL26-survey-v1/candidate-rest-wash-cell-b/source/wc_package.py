# TL26 rest cabin wash cell study (Claude): freeze preview-rest-wash-cell once (<name>.building -> SHA256SUMS -> rename, retried on a transient lock): views/ (two now | A | B
# sheets) + views/raw/ (six frames), data/ (layout, check, cams_now, shots, render report, pieces_A / pieces_B), source/ and README.md; writes the sibling source
# directory and the handoff file. No FBX.
# Usage: python -B wc_package.py <scratch dir> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO = 'preview-rest-wash-cell', 'source-rest-wash-cell', 'handoff-rest-wash-cell.json'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
BASEPKG = j(ART, 'candidate-lobby-lockers-b')
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen preview, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
s = sha(j(BASEPKG, 'SHA256SUMS.txt')); assert s.startswith('0def11a2'), s
bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(BASEPKG, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(BASEPKG, *f.split('/'))) != h]; assert not bad, bad
FB = sha(j(BASEPKG, 'fbx', 'SM_TL26_Interior_Crew.fbx')); assert FB.startswith('5063baba'), FB
assert sha(j(BASEPKG, 'data', 'pieces.npz')) == sha(j(S, 'tl26b5', 'wLLF', 'data', 'pieces.npz')), 'base pieces differ from the frozen lobby lockers B'
CK = json.load(open(j(WORK, 'check.json'), encoding='utf-8')); assert CK['allPassed'] and CK['A']['sightOk'] and CK['B']['sightOk']
RAW = sorted(f for f in os.listdir(j(WORK, 'views', 'raw')) if f.endswith('.png')); assert len(RAW) == 6, RAW
for f in RAW: shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['WC_full_now_A_B.png', 'WC_close_now_A_B.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', 'figs', f), j(BLD, 'views', f))
for f in ('layout.json', 'check.json', 'cams_now.json', 'wc_shots.json'): shutil.copy2(j(WORK, f), j(BLD, 'data', f))
for v in ('A', 'B'): shutil.copy2(j(WORK, v, 'data', 'pieces.npz'), j(BLD, 'data', 'pieces_%s.npz' % v))
REN = []
for t in ('now', 'A', 'B'): REN += json.load(open(j(WORK, 'views', 'raw', 'render-report-%s.json' % t), encoding='utf-8'))['renders']
assert sorted(r['file'] for r in REN) == RAW
json.dump({'renders': REN, 'note': 'r4_build_bl.py render mode (the Interior_Crew builder of candidate-lobby-lockers-b); now = that package\'s data/pieces.npz, A / B = data/pieces_A.npz / pieces_B.npz. Blender Cycles CPU, 64 samples, AgX, P0 preview lights, exposure 0, 1280 x 720; author renders, not client captures.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['wc_cams.py', 'wc_layout.py', 'wc_check.py', 'wc_shots.py', 'wc_figs.py', 'wc_package.py', 'ms_kit.py', 'r3_kit.py', 'b2_kit.py', 'k6_fbxio.py', 'r4_build_bl.py', 'runjob_t3.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, 'tl26b5', f), j(BLD, 'source', f)); shutil.copy2(j(S, 'tl26b5', f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-rest-wash-cell.md'), j(SRCD, 'README-rest-wash-cell.md')): shutil.copy2(j(S, 'tl26b5', 'README-rest-wash-cell.md'), dst)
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
SHJ = json.load(open(j(WORK, 'wc_shots.json'), encoding='utf-8')); SH = {x['name']: x for x in SHJ['shots']}; LAY = json.load(open(j(WORK, 'layout.json'), encoding='utf-8'))
CA = {tuple(a['eye'][:2]): a for a in json.load(open(j(WORK, 'cams_now.json'), encoding='utf-8'))['eyes']}
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 rest cabin wash cell, two directions (A compact wash niche set into a wet wall, B one-piece shallow basin with side splash boards) for the choice; no formal mesh yet', 'author': 'Claude',
     'request': {'userMessage': '2026-12-02: wash_cell of the Tinglan rest cabin from the cumulative interior of candidate-lobby-lockers-b. First check from a normal R3 standing eye which face the player actually sees. Two same-camera previews: A a compact wash niche set into the bulkhead, B a one-piece shallow basin with side splash boards; each must show where the water comes out, where it flows and where the user stands. One now / A / B full frame and one close-up; build the formal part after the choice. If a normal standing eye cannot see the basin surface at all, deliver site images explaining that first instead of moving the camera to make a gain', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': {'candidate-lobby-lockers-b': s},
     'editingBase': {'SM_TL26_Interior_Crew': {'file': 'candidate-lobby-lockers-b/fbx/SM_TL26_Interior_Crew.fbx', 'sha256': FB}},
     'visibility': {'method': 'wc_cams.py: every 10 cm along R3_rest_to_watch inside the rest cabin, eye 162, looking at the wash cell, hfov 70; z 85 test planes for a basin',
                    'answer': 'the basin surface is visible from every R3 eye inside the rest cabin (depression 16..25 deg, no occluder; at the rest door sill the closed door leaf of the static scene blocks it); the face the player sees head-on is the forward face x -100 (the port face y -190 only from the bunk end, and it faces the machinery door approach), so both versions put the basin on the forward face',
                    'samples': {str(list(k)): {g: CA[k][g]['share'] for g in ('faceX', 'faceY', 'basinFwd')} for k in ((-50.0, -305.0), (50.0, -283.1), (110.0, -270.0), (160.0, -270.0))}},
     'cameras': {k: {kk: SH[k][kk] for kk in ('eye', 'target', 'hfov')} for k in ('full', 'close')},
     'cameraNote': 'full = R3 waypoint just inside the rest door (110, -270), standing eye 162, not moved for the design; close = author close-up from the open floor beside the stand pad. Author cameras, not client cameras (no client camera sees the wash cell)',
     'layout': {k: LAY[k] for k in ('now', 'standPad', 'user', 'dropped')}, 'A': LAY['A'], 'B': LAY['B'],
     'checks': {v: {'routes': {k: r['marginToCapsuleCm'] for k, r in CK[v]['routes'].items()}, 'footprint': CK[v]['footprint'], 'water': CK[v]['water'],
                    'sight': {k: {g: x['share'] for g, x in CK[v]['sight'][k]['groups'].items()} for k in ('full', 'close')},
                    'mesh': {'minCross2': CK[v]['mesh']['minCross2'], 'coplanarMaxMm2': float(CK[v]['mesh']['coplanar']['maxOverlapMm2'])}, 'ok': CK[v]['ok']} for v in ('A', 'B')},
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'figures': ['views/' + f for f in FIGS]},
     'engineering': ['nothing to import: previews only. After the choice SM_TL26_Interior_Crew is reissued over candidate-lobby-lockers-b (5063baba) with per-element collision proposals for the wash parts (wash_cell box replaced); Interior_Sample, HelmSeat and ArchiveCore are not touched']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('WC_PACKAGE_OK', S256, len(rows) + 1)
