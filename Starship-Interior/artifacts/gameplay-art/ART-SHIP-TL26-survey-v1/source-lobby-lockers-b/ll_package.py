# TL26 lobby lockers study (Claude): freeze preview-lobby-lockers once (<name>.building -> SHA256SUMS -> rename, retried on a transient lock): views/ (three now | A | B
# sheets) + views/raw/ (nine frames), data/ (layout, check, cams, shots, render report, pieces_A / pieces_B), source/ and README.md; writes the sibling source
# directory and the handoff file. No FBX.
# Usage: python -B ll_package.py <scratch dir> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO = 'preview-lobby-lockers', 'source-lobby-lockers', 'handoff-lobby-lockers.json'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
BASEPKG = j(ART, 'candidate-mess-bench-b')
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen preview, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
s = sha(j(BASEPKG, 'SHA256SUMS.txt')); assert s.startswith('765ea87c'), s
bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(BASEPKG, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(BASEPKG, *f.split('/'))) != h]; assert not bad, bad
FB = sha(j(BASEPKG, 'fbx', 'SM_TL26_Interior_Crew.fbx')); assert FB.startswith('f96af800'), FB
CK = json.load(open(j(WORK, 'check.json'), encoding='utf-8')); assert CK['allPassed']
RAW = sorted(f for f in os.listdir(j(WORK, 'views', 'raw')) if f.endswith('.png')); assert len(RAW) == 9, RAW
for f in RAW: shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['LL_full_now_A_B.png', 'LL_close_now_A_B.png', 'LL_walk_now_A_B.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', 'figs', f), j(BLD, 'views', f))
for f in ('layout.json', 'check.json', 'cams.json', 'll_shots.json'): shutil.copy2(j(WORK, f), j(BLD, 'data', f))
for v in ('A', 'B'): shutil.copy2(j(WORK, v, 'data', 'pieces.npz'), j(BLD, 'data', 'pieces_%s.npz' % v))
REN = []
for t in ('now', 'A', 'B'): REN += json.load(open(j(WORK, 'views', 'raw', 'render-report-%s.json' % t), encoding='utf-8'))['renders']
assert sorted(r['file'] for r in REN) == RAW
json.dump({'renders': REN, 'note': 'r4_build_bl.py render mode (the Interior_Crew builder of candidate-mess-bench-b); now = that package\'s data/pieces.npz, A / B = data/pieces_A.npz / pieces_B.npz. Blender Cycles CPU, 64 samples, AgX, P0 preview lights, exposure 0, 1280 x 720; author renders, not client captures.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['ll_layout.py', 'll_check.py', 'll_cams.py', 'll_proj.py', 'll_shots.py', 'll_figs.py', 'll_package.py', 'ms_kit.py', 'r3_kit.py', 'b2_kit.py', 'k6_fbxio.py', 'r4_build_bl.py', 'runjob_t3.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-lobby-lockers.md'), j(SRCD, 'README-lobby-lockers.md')): shutil.copy2(j(S, 'README-lobby-lockers.md'), dst)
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
SHJ = json.load(open(j(WORK, 'll_shots.json'), encoding='utf-8')); SH = {x['name']: x for x in SHJ['shots']}; LAY = json.load(open(j(WORK, 'layout.json'), encoding='utf-8'))
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 lobby lockers at the rest cabin / duty room junction, two directions (A continuous flush doors with folded-edge finger pulls, B one open quick-grab niche by the doorway holding a duty bag, other doors flush) for the choice; no formal mesh yet', 'author': 'Claude',
     'request': {'userMessage': '2026-12-02: from the cumulative SM_TL26_Interior_Crew of candidate-mess-bench-b, two same-camera design previews of lobby_lockers at the duty room / rest cabin junction. Look at the original first from a normal standing eye walking from the R3 rest cabin toward the duty station and pick a spot that sees the door fronts and a side. A continuous flush doors with hidden finger pulls folded into the door edges; B one open quick-grab niche near the doorway holding one duty supplies bag that comes out from the front, other doors flush. Top meets the hull wall, toe recess at the bottom, opening / taking positions readable at normal distance; keep the Tinglan palette, the footprint and the walkway. One now / A / B 720p full frame at the same camera and one same-scale oblique side close-up; wait for the choice. Bench, table, galley and helm seat stay as delivered', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': {'candidate-mess-bench-b': s},
     'editingBase': {'SM_TL26_Interior_Crew': {'file': 'candidate-mess-bench-b/fbx/SM_TL26_Interior_Crew.fbx', 'sha256': FB}},
     'cameras': {k: {kk: SH[k][kk] for kk in ('eye', 'target', 'hfov')} for k in ('full', 'close', 'walk')},
     'cameraNote': 'full = best of data/cams.json (standing eyes 162 cm along R3, 12 cm clear of every collision box; score = worst of now / A / B of min(front share, side share)). No eye on the walk from the rest door toward the duty station sees an end panel: the aft end panel stands 17.5 cm fore of partition_rest. The chosen eye stands on R3 in the duty room (450, -255) looking aft. close = ll_proj.py (top / wall junction, fore end panel, all pull slots and the B niche in frame); walk = supporting forward view just inside the rest door. Author cameras, not client cameras',
     'layout': {k: LAY[k] for k in ('footprint', 'bays', 'now', 'dropped')}, 'A': LAY['A'], 'B': LAY['B'],
     'checks': {v: {'routes': {k: r['marginToCapsuleCm'] for k, r in CK[v]['routes'].items()}, 'footprint': CK[v]['footprint'], 'wall': CK[v]['wall'], 'aisle': CK[v]['aisle'], 'measured': CK[v]['measured'],
                    'mesh': {'minCross2': CK[v]['mesh']['minCross2'], 'coplanarMaxMm2': float(CK[v]['mesh']['coplanar']['maxOverlapMm2'])}, 'ok': CK[v]['ok']} for v in ('A', 'B')},
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'figures': ['views/' + f for f in FIGS]},
     'engineering': ['nothing to import: previews only. After the choice SM_TL26_Interior_Crew is reissued over candidate-mess-bench-b (f96af800) with per-element collision proposals for the locker parts (lobby_lockers box replaced); Interior_Sample, HelmSeat and ArchiveCore are not touched']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('LL_PACKAGE_OK', S256, len(rows) + 1)
