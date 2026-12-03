# TL26 helm jump seat study (Claude): freeze preview-helm-jump-seat once (<name>.building -> SHA256SUMS -> rename, retried on a transient lock): views/ (three 2 x 2 sheets)
# + views/raw/ (twelve frames: full / side / prof x now / A / Bd / Bu), data/ (layout, check, cams_now, shots, render report, pieces_A / pieces_Bd / pieces_Bu), source/ and README.md;
# writes the sibling source directory and the handoff file. No FBX.
# Usage: python -B js_package.py <scratch dir> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO = 'preview-helm-jump-seat', 'source-helm-jump-seat', 'handoff-helm-jump-seat.json'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
BASEPKG = j(ART, 'candidate-rest-wash-cell-b')
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen preview, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
s = sha(j(BASEPKG, 'SHA256SUMS.txt')); assert s.startswith('177acc8c'), s
bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(BASEPKG, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(BASEPKG, *f.split('/'))) != h]; assert not bad, bad
FB = sha(j(BASEPKG, 'fbx', 'SM_TL26_Interior_Crew.fbx')); assert FB.startswith('5cfc4996'), FB
assert sha(j(BASEPKG, 'data', 'pieces.npz')) == sha(j(WORK, 'data', 'pieces_now.npz')), 'base pieces differ from the frozen rest wash cell B'
CK = json.load(open(j(WORK, 'check.json'), encoding='utf-8')); assert CK['allPassed']
RAW = sorted(f for f in os.listdir(j(WORK, 'views', 'raw')) if f.endswith('.png') and not f.startswith('M1_probe')); assert len(RAW) == 12, RAW
for f in RAW: shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['JS_full_now_A_B.png', 'JS_side_grey.png', 'JS_prof_grey.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', 'figs', f), j(BLD, 'views', f))
for f in ('layout.json', 'check.json', 'js_shots.json'): shutil.copy2(j(WORK, f), j(BLD, 'data', f))
shutil.copy2(j(WORK, 'data', 'cams_now.json'), j(BLD, 'data', 'cams_now.json'))
for v in ('A', 'Bd', 'Bu'): shutil.copy2(j(WORK, v, 'data', 'pieces.npz'), j(BLD, 'data', 'pieces_%s.npz' % v))
REN = []
for t in ('now', 'A', 'Bd', 'Bu'): REN += [r for r in json.load(open(j(WORK, 'views', 'raw', 'render-report-%s.json' % t), encoding='utf-8'))['renders'] if not r['file'].startswith('M1_probe')]
assert sorted(r['file'] for r in REN) == RAW, sorted(r['file'] for r in REN)
json.dump({'renders': REN, 'note': 'r4_build_bl.py render mode (the Interior_Crew builder of candidate-rest-wash-cell-b); now = that package\'s data/pieces.npz, A / Bd / Bu = data/pieces_A.npz / pieces_Bd.npz / pieces_Bu.npz. Blender Cycles CPU, 64 samples, AgX, P0 preview lights, 1280 x 720; helm door open, glass hidden; author renders, not client captures.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['js_cams.py', 'js_layout.py', 'js_check.py', 'js_shots.py', 'js_figs.py', 'js_package.py', 'ms_kit.py', 'r3_kit.py', 'b2_kit.py', 'k6_fbxio.py', 'r4_build_bl.py', 'runjob_t3.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, 'tl26b5', f), j(BLD, 'source', f)); shutil.copy2(j(S, 'tl26b5', f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-helm-jump-seat.md'), j(SRCD, 'README-helm-jump-seat.md')): shutil.copy2(j(S, 'tl26b5', 'README-helm-jump-seat.md'), dst)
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
SHJ = json.load(open(j(WORK, 'js_shots.json'), encoding='utf-8')); SH = {x['name']: x for x in SHJ['shots']}; LAY = json.load(open(j(WORK, 'layout.json'), encoding='utf-8'))
CA = {tuple(a['eye'][:2]): a for a in json.load(open(j(WORK, 'data', 'cams_now.json'), encoding='utf-8'))['eyes']}
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 helm jump seat (helm_jump_seat), two directions (A thin-shell wall-hung seat, B folding seat on two short side arms, shown down and stowed) for the choice; no formal mesh yet', 'author': 'Claude',
     'request': {'userMessage': '2026-12-02: the jump seat beside the cockpit wall only (the helm swivel seat is already refined), base = cumulative SM_TL26_Interior_Crew.fbx of candidate-rest-wash-cell-b (commit ff41bf98). Walk R2 from the boarding vestibule to the helm and find where a passing player sees the jump seat best, camera at a normal standing eye height in the passage, deliver the current state at original size; if the helm seat or the bulkhead leaves only an edge, deliver the occlusion image and close. If visible: A thin-shell wall-hung seat (back following the wall, the pan side folds running back to the wall mount, front edge of the cushion rolling down); B folding seat whose two short side arms hold the pan from wall hinge seats, stowed and down as two static poses, showing how the underside lies against the wall and how the top is caught. Existing Tinglan colour zones; cushion, shell and wall mount told apart by real thickness, gaps and material. One same-camera, same-light now / A / B full frame and one same-scale oblique grey view of how the pan is carried and fixed to the wall. Check the envelope against the passage clear width, the helm seat 0-80 deg swivel and the pilot sight to the sampling zone. CPU previews, deliver up to the A / B choice', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': {'candidate-rest-wash-cell-b': s},
     'editingBase': {'SM_TL26_Interior_Crew': {'file': 'candidate-rest-wash-cell-b/fbx/SM_TL26_Interior_Crew.fbx', 'sha256': FB}},
     'visibility': {'method': 'js_cams.py: every 10 cm along R2_pilot, eye 162, looking at the jump seat centre, hfov 70; first-hit rays on the seat faces (helm door open, glass left out, helm seat at t0)',
                    'answer': 'visible, not an edge: the bulkhead hides it up to x ~850; at the helm door sill (880, -270) every face turned to the player is 100 % visible with no occluder; further in, its aft side turns away and the seat no longer fits a 70 deg frame. The helm seat never covers it',
                    'samples': {str(list(k)): CA[k]['shareAll'] for k in ((800.0, -270.0), (850.0, -270.0), (870.0, -270.0), (880.0, -270.0), (910.0, -282.9), (950.0, -300.0), (1008.0, -300.0))}},
     'cameras': {k: {kk: SH[k][kk] for kk in ('eye', 'target', 'hfov')} for k in ('full', 'side', 'prof')},
     'cameraNote': 'full = R2 waypoint at the helm door sill, standing eye 162, not moved for the design; side / prof = author grey views. Author cameras, not client cameras',
     'layout': {k: LAY[k] for k in ('now', 'mount', 'dropped')}, 'A': LAY['A'], 'B': {'down': LAY['Bd'], 'stowed': LAY['Bu']},
     'checks': {v: {'routes': {k: r['marginToCapsuleCm'] for k, r in CK[v]['routes'].items()}, 'footprint': CK[v]['footprint'], 'passage': CK[v]['passage'], 'sight': {k: CK[v]['sight'][k] for k in ('seatSkipped', 'seatDrawn', 'of')},
                    'seated': CK[v]['seated'], 'camera': {g: x['share'] for g, x in CK[v]['camera'].items()},
                    'mesh': {'minCross2': CK[v]['mesh']['minCross2'], 'coplanarMaxMm2': float(CK[v]['mesh']['coplanar']['maxOverlapMm2'])}, 'ok': CK[v]['ok']} for v in ('A', 'Bd', 'Bu')},
     'checksNow': {k: CK['now'][k] for k in ('passage', 'sight', 'seated')}, 'foldB': CK['foldB'],
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'figures': ['views/' + f for f in FIGS], 'currentStateFrame': 'views/raw/M1_full_look_now.png'},
     'engineering': ['nothing to import: previews only. After the choice SM_TL26_Interior_Crew is reissued over candidate-rest-wash-cell-b (5cfc4996) with per-element collision proposals for the jump seat parts (the old helm_jump_seat / helm_jump_back boxes replaced); B would also need a fold mechanism entry (rotate about the hinge tube, 0..90 deg). HelmSeat, Interior_Sample and ArchiveCore are not touched']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('JS_PACKAGE_OK', S256, len(rows) + 1)
