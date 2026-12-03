# TL26 duty watch seat study (Claude): freeze preview-duty-seat once (<name>.building -> SHA256SUMS -> rename, retried on a transient lock): views/ (two sheets) + views/raw/
# (6 frames), data/ (layout, check, shots, render report, pieces_WSA / pieces_WSB), source/ and README.md; writes the sibling source directory and the handoff file. No FBX.
# Usage: python -B ws_package.py <scratch dir (tl26b5)> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO, README = 'preview-duty-seat', 'source-duty-seat', 'handoff-duty-seat.json', 'README-duty-seat.md'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
DC = j(ART, 'candidate-duty-console-b')
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen preview, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
s = sha(j(DC, 'SHA256SUMS.txt')); assert s.startswith('715c0307'), s; BS = {'candidate-duty-console-b': s}
bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(DC, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(DC, *f.split('/'))) != h]; assert not bad, bad
FC = sha(j(DC, 'fbx', 'SM_TL26_Interior_Crew.fbx')); assert FC.startswith('d05a4562'), FC
NOWP = j(S, 'wDC', 'data', 'pieces.npz'); assert sha(NOWP) == sha(j(DC, 'data', 'pieces.npz')), 'base pieces differ from the frozen candidate-duty-console-b'
CK = json.load(open(j(WORK, 'check.json'), encoding='utf-8')); assert CK['allPassed']
TAGS = ['now', 'WSA', 'WSB']; SHOTS = [('ws_approach', 'look'), ('ws_rear', 'grey')]
WANT = sorted('M1_%s_%s_%s.png' % (sh, k, t) for t in TAGS for sh, k in SHOTS)
for t in TAGS:
    for sh, k in SHOTS: f = 'M1_%s_%s_%s.png' % (sh, k, t); shutil.copy2(j(WORK, t, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['WS_approach_now_A_B.png', 'WS_rear_grey.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('layout.json', 'check.json', 'ws_shots.json'): shutil.copy2(j(WORK, f), j(BLD, 'data', f))
for t in ('WSA', 'WSB'): shutil.copy2(j(WORK, t, 'data', 'pieces.npz'), j(BLD, 'data', 'pieces_%s.npz' % t))
REN = []
for t in TAGS:
    REN += [r for r in json.load(open(j(WORK, t, 'views', 'raw', 'render-report-%s.json' % t), encoding='utf-8'))['renders'] if r['file'] in WANT]
assert sorted(r['file'] for r in REN) == WANT, sorted(r['file'] for r in REN)
json.dump({'renders': REN, 'note': 'r4_build_bl.py render mode; now = candidate-duty-console-b data/pieces.npz, the variants = data/pieces_<tag>.npz. Blender Cycles CPU, 64 samples, AgX, P0 preview lights, 1280 x 720; '
           'the look shot keeps the glass (as B2), the grey rear view hides it; author renders, not client captures.'}, open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['ws_layout.py', 'ws_check.py', 'ws_kit.py', 'ws_shots.py', 'ws_figs.py', 'ws_package.py', 'ms_kit.py', 'r3_kit.py', 'b2_kit.py', 'r4_build_bl.py', 'runjob_t3.py']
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
SH = {x['name']: x for x in json.load(open(j(WORK, 'ws_shots.json'), encoding='utf-8'))['shots']}; LAY = json.load(open(j(WORK, 'layout.json'), encoding='utf-8'))
def ck(t):
    r = CK[t]; return {'envelope': r['envelope'], 'routes': r['routes'], 'routesOk': r['routesOk'], 'sight': r['sight'], 'sightOk': r['sightOk'], 'knee': r['knee'], 'seat': r['seat'], 'static': r['static']['ok'],
                       'internal': r['internal']['ok'], 'joints': {k: v['crossings'] for k, v in r['internal']['pairs'].items()}, 'mesh': {'minCross2': r['mesh']['minCross2'], 'coplanarMaxMm2': float(r['mesh']['coplanar']['maxOverlapMm2'])}, 'ok': r['ok']}
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 second crew member fixed watch seat (duty_seat / duty_seat_back in front of the duty console B): A / B for the choice; no formal mesh yet', 'author': 'Claude',
     'request': {'userMessage': '2026-12-03 (pasted): next item the duty watch seat, the duty_seat / duty_seat_back seen right ahead in the walk image of candidate-duty-console-b; two same-camera versions first, '
                 'formal model after the choice. A thin-shell fixed work seat: back side edges turn back into the seat pan, thin cushion set in the pan, shell thickness readable from the walk, and how the pan '
                 'lands on a floor support. B bent-tube work seat: left and right tube frames run from behind the back to under the seat, holding two separate soft pads; the legs land clearly on the floor. '
                 'Existing duty console B, observation window and cabin colours; the walk camera of DC_full_before_after with now, A, B side by side in the same light and frame, plus one grey from the side '
                 'rear per version of the back, the under-seat support and the feet; the two versions must differ at walk size; keep the seated eye, the knee space and the R1 / R3 margins; fixed seat only '
                 '(not the helm swivel seat or the lab stool)', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': BS,
     'editingBase': {'SM_TL26_Interior_Crew': {'file': 'candidate-duty-console-b/fbx/SM_TL26_Interior_Crew.fbx', 'sha256': FC}, 'scene': 'candidate-duty-console-b data/pieces.npz (whole current assembly, Interior_Sample ce54238f)'},
     'located': 'Interior_Crew duty_seat x 496..544, y -230..-182, top 46 + duty_seat_back y -238..-230.5, z 46.5..104; operator at x 520 faces +y (window, duty console B); seated eye (520, -206, 118); R1_analyst / R3 end behind it at (520, -278)',
     'cameras': {k: {kk: SH[k][kk] for kk in ('eye', 'target', 'hfov', 'note')} for k in SH},
     'layout': {t: LAY[t] for t in ('WSA', 'WSB')}, 'notes': LAY['notes'], 'checks': {t: ck(t) for t in ('WSA', 'WSB')}, 'now': CK['now'],
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'figures': ['views/' + f for f in FIGS]},
     'engineering': ['nothing to import: previews only.',
                     'After the choice: SM_TL26_Interior_Crew reissued over candidate-duty-console-b (d05a4562) with per-element collision proposals replacing the duty_seat / duty_seat_back boxes.',
                     'Interior_Sample, HelmSeat, the wardrobe leaves, the jump seat pan and the lab stool are not touched']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('WS_PACKAGE_OK', S256, len(rows) + 1)
