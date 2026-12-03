# TL26 helm side locker study (Claude): freeze preview-helm-side-locker once (<name>.building -> SHA256SUMS -> rename, retried on a transient lock): views/ (six sheets)
# + views/raw/ (16 frames), data/ (layout, check, shots, render report, visibility rasters, pieces_<tag>), source/ and README.md; writes the sibling source directory and the handoff file. No FBX.
# Usage: python -B hl_package.py <scratch dir (tl26b5)> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO, README = 'preview-helm-side-locker', 'source-helm-side-locker', 'handoff-helm-side-locker.json', 'README-helm-side-locker.md'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
BASE = j(ART, 'candidate-duty-window-lining-b')
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen preview, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('views', 'views/raw', 'data', 'data/vis', 'source'): os.makedirs(j(BLD, *d.split('/')))
s = sha(j(BASE, 'SHA256SUMS.txt')); assert s.startswith('dc9a1e65'), s; BS = {'candidate-duty-window-lining-b': s}
bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(BASE, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(BASE, *f.split('/'))) != h]; assert not bad, bad
FC = sha(j(BASE, 'fbx', 'SM_TL26_Interior_Crew.fbx')); assert FC.startswith('79c8b3e2'), FC
assert sha(j(WORK, 'now', 'data', 'pieces.npz')) and open(j(WORK, 'now', 'data', 'pieces.npz'), 'rb').read() != b''
CK = json.load(open(j(WORK, 'check.json'), encoding='utf-8')); A, B = CK['A'], CK['B']
STOP = {'doorA': A['doorSweep']['firstValue'] == 95.0 and list(A['doorSweep']['firstPairs']) == ['SM_TL26_HelmLockerDoor/hl_a_door_stop_tab | SM_TL26_Interior_Crew/hl_front_frame'],
        'sledA': abs(A['sledSweep']['firstValue'] - 25.05) < 1e-6 and list(A['sledSweep']['firstPairs']) == ['SM_TL26_HelmLockerSled/hl_a_sled_stop_tab | SM_TL26_Interior_Crew/hl_a_sled_stop_block'],
        'boxB': abs(B['boxSweep']['firstValue'] - 46.05) < 1e-6 and list(B['boxSweep']['firstPairs']) == ['SM_TL26_HelmToolBox/hl_b_box_stop_tab | SM_TL26_Interior_Crew/hl_b_box_stop_block'],
        'closedClear': not A['movingClosedVsRest'] and not B['movingClosedVsRest'],
        'mesh': all(v['coplanar']['maxOverlapMm2'] == 0.0 and v['minCross2'] > 1e-8 for V in (A, B) for v in V['mesh'].values()),
        'routes': all(r['marginCm'] >= min(CK['routes']['now_locker'][k]['marginCm'], 3.0) for V in (A, B) for key in ('routesClosed', 'routesFullOpen') for k, r in V[key].items())}
assert all(STOP.values()), STOP
TAGS = {'now': [('hl_walkin', 'look'), ('hl_stand', 'look'), ('hl_stand', 'grey'), ('hl_detail', 'grey')], 'A': [('hl_walkin', 'look'), ('hl_stand', 'look'), ('hl_stand', 'grey'), ('hl_detail', 'grey')],
        'B': [('hl_walkin', 'look'), ('hl_stand', 'look'), ('hl_stand', 'grey'), ('hl_detail', 'grey')], 'A_open': [('hl_stand', 'grey'), ('hl_detail', 'grey')], 'B_open': [('hl_stand', 'grey'), ('hl_detail', 'grey')]}
WANT = sorted('M1_%s_%s_%s.png' % (sh, k, t) for t, L in TAGS.items() for sh, k in L)
for f in WANT: shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['HL_visibility.png', 'HL_A.png', 'HL_B.png', 'HL_A_drawing.png', 'HL_B_drawing.png', 'HL_walkin.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('layout.json', 'check.json', 'hl_shots.json'): shutil.copy2(j(WORK, f), j(BLD, 'data', f))
VISF = ['now_hl_walkin.json', 'now_hl_stand.json', 'A_hl_stand.json', 'B_hl_stand.json', 'A_open_hl_stand_grey.json', 'B_open_hl_stand_grey.json', 'now_hl_walkin.png', 'now_hl_stand.png']
for f in VISF: shutil.copy2(j(WORK, 'vis', f), j(BLD, 'data', 'vis', f))
for t in ('A', 'A_open', 'B', 'B_open'): shutil.copy2(j(WORK, t, 'data', 'pieces.npz'), j(BLD, 'data', 'pieces_%s.npz' % t))
REN = []
for t in TAGS: REN += [r for r in json.load(open(j(WORK, 'views', 'raw', 'render-report-%s.json' % t), encoding='utf-8'))['renders'] if r['file'] in WANT]
assert sorted(r['file'] for r in REN) == WANT, sorted(r['file'] for r in REN)
json.dump({'renders': REN, 'note': 'r4_build_bl.py render mode; now = candidate-duty-window-lining-b data/pieces.npz, the variants = data/pieces_<tag>.npz (the _open tags carry the half-open poses: A door 95 deg + sled 12.5, '
           'B box 23). Blender Cycles CPU, 64 samples, AgX, P0 preview lights, 1280 x 720, doors open, jump seat deployed (t0); author renders, not client captures. data/vis = CPU z-buffer rasters of the same cameras (hl_vis.py); '
           'the now overlays colour the locker regions (magenta front fore of the seat, red front at the seat mount, orange front aft, green fore end, cyan aft end, yellow top, blue jump seat).'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['hl_layout.py', 'hl_check.py', 'hl_vis.py', 'hl_shots.py', 'hl_figs.py', 'hl_package.py', 'b2_kit.py', 'k6_fbxio.py', 'r4_build_bl.py', 'runjob_t3.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', README), j(SRCD, README)): shutil.copy2(j(S, README), dst)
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
SH = json.load(open(j(WORK, 'hl_shots.json'), encoding='utf-8'))['shots']; LAY = json.load(open(j(WORK, 'layout.json'), encoding='utf-8'))
VIS = {f[:-5]: json.load(open(j(WORK, 'vis', f), encoding='utf-8')) for f in VISF if f.endswith('.json')}
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 helm side locker (helm_side_locker, cockpit port side under the jump seat): A / B for the choice; no formal mesh yet', 'author': 'Claude',
     'request': {'userMessage': '2026-12-03: next batch the TL-26 helm side locker over the cumulative assembly of candidate-duty-window-lining-b; two same-camera versions first, formal after the choice. Real constraint: '
                 'the folding jump seat wall mount plate presses 0.1 into the locker face and its hood rests on the top. First confirm from the original walk-in camera and the normal standing spot beside the seat which '
                 'part of the locker shows and can be reached. A a flush side-hinged service door with equipment pulled out on rails; B an end-pull tool box clear of the seat mount. Both: panel thickness, folds, stops, '
                 'finger points and fixing to the hull. Per version an original-size closed image and a half-open grey, jump seat in frame, direction of travel visible; if one cannot open, mark the first interfering part '
                 'and keep the one that works. Keep envelope, seat mechanism and clearances; if the front is blocked by the seat only do the exposed end.', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': BS,
     'editingBase': {'SM_TL26_Interior_Crew': {'file': 'candidate-duty-window-lining-b/fbx/SM_TL26_Interior_Crew.fbx', 'sha256': FC}, 'scene': 'candidate-duty-window-lining-b data/pieces.npz'},
     'located': LAY['locker'], 'jumpSeat': LAY['jumpSeat'],
     'visibility': {'now': {k: {'regions': {r: v['px'] for r, v in VIS[k]['regions'].items()}, 'jumpSeatPx': VIS[k]['jumpSeatPx']} for k in ('now_hl_walkin', 'now_hl_stand')},
                    'verdict': 'the original walk-in camera sees nothing of the locker or the seat; from the standing spot the front fore of the seat mount (x 979..1060, 81 cm) and the fore end show; only the mount section is '
                               'behind the seat. The end-only fallback was not needed. Nothing is in arm reach standing; kneeling / crouching 57..71 cm (data/check.json reach).'},
     'cameras': [{k: s[k] for k in ('name', 'kind', 'eye', 'target', 'hfov', 'note')} for s in SH],
     'layout': {t: {k: v for k, v in LAY[t].items()} for t in ('A', 'B')}, 'tags': LAY['tags'],
     'checks': {'verdict': STOP, 'A': {k: A[k] for k in ('doorSweep', 'doorSweepNoStop', 'sledSweep', 'clearanceFullOpen', 'routesFullOpen', 'seatContacts')},
                'B': {k: B[k] for k in ('boxSweep', 'clearanceFullOpen', 'routesFullOpen', 'seatContacts')}, 'nowSeatContacts': CK['seatContacts'], 'reach': CK['reach']},
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'figures': ['views/' + f for f in FIGS]},
     'engineering': ['nothing to import: previews only.',
                     'After the choice: SM_TL26_Interior_Crew reissued over candidate-duty-window-lining-b (79c8b3e2) with the one replaced locker face removed and the frame / compartment / fixed rails / stops / fixings added; '
                     'the moving parts (A: SM_TL26_HelmLockerDoor, SM_TL26_HelmLockerSled, SM_TL26_HelmLockerRailMid; B: SM_TL26_HelmToolBox, SM_TL26_HelmToolBoxRailMid) as own FBX with a mechanism proposal; '
                     'per-element collision proposals.', 'The jump seat, the helm console and the duty window are not changed by either version.']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('HL_PACKAGE_OK', S256, len(rows) + 1)
