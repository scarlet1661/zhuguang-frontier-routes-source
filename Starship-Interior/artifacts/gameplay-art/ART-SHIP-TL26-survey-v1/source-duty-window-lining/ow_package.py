# TL26 duty observation-window lining study (Claude): freeze preview-duty-window-lining once (<name>.building -> SHA256SUMS -> rename, retried on a transient lock): views/ (four sheets)
# + views/raw/ (12 frames), data/ (layout, check, shots, render report, visibility rasters, pieces_OWA / pieces_OWB), source/ and README.md; writes the sibling source directory and the handoff file. No FBX.
# Usage: python -B ow_package.py <scratch dir (tl26b5)> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO, README = 'preview-duty-window-lining', 'source-duty-window-lining', 'handoff-duty-window-lining.json', 'README-duty-window-lining.md'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
BASE = j(ART, 'candidate-duty-seat-b')
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen preview, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('views', 'views/raw', 'data', 'data/vis', 'source'): os.makedirs(j(BLD, *d.split('/')))
s = sha(j(BASE, 'SHA256SUMS.txt')); assert s.startswith('f2604a24'), s; BS = {'candidate-duty-seat-b': s}
bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(BASE, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(BASE, *f.split('/'))) != h]; assert not bad, bad
FC = sha(j(BASE, 'fbx', 'SM_TL26_Interior_Crew.fbx')); assert FC.startswith('117e231e'), FC
CK = json.load(open(j(WORK, 'check.json'), encoding='utf-8')); assert CK['allPassed']
TAGS = ['now', 'OWA', 'OWB']; SHOTS = [('ow_approach', 'look'), ('ow_seated', 'look'), ('ow_seam', 'grey'), ('ow_end', 'grey')]
WANT = sorted('M1_%s_%s_%s.png' % (sh, k, t) for t in TAGS for sh, k in SHOTS)
for t in TAGS:
    for sh, k in SHOTS: f = 'M1_%s_%s_%s.png' % (sh, k, t); shutil.copy2(j(WORK, t, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['OW_approach_now_A_B.png', 'OW_seated_now_A_B.png', 'OW_behind_grey.png', 'OW_install.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('layout.json', 'check.json', 'ow_shots.json'): shutil.copy2(j(WORK, f), j(BLD, 'data', f))
VISF = ['vis_approach_now.json', 'vis_seated_now.json'] + ['vis_%s_%s.json' % (c, t) for c in ('ow_approach', 'ow_seated') for t in ('OWA', 'OWB')]
for f in VISF: shutil.copy2(j(WORK, 'vis', f), j(BLD, 'data', 'vis', f))
for f in ('vis_approach_now.png', 'vis_seated_now.png'): shutil.copy2(j(WORK, 'vis', f), j(BLD, 'data', 'vis', f))
for t in ('OWA', 'OWB'): shutil.copy2(j(WORK, t, 'data', 'pieces.npz'), j(BLD, 'data', 'pieces_%s.npz' % t))
REN = []
for t in TAGS:
    REN += [r for r in json.load(open(j(WORK, t, 'views', 'raw', 'render-report-%s.json' % t), encoding='utf-8'))['renders'] if r['file'] in WANT]
assert sorted(r['file'] for r in REN) == WANT, sorted(r['file'] for r in REN)
json.dump({'renders': REN, 'note': 'r4_build_bl.py render mode; now = candidate-duty-seat-b data/pieces.npz, the variants = data/pieces_<tag>.npz. Blender Cycles CPU, 64 samples, AgX, P0 preview lights, 1280 x 720; '
           'the two original cameras keep the glass, the grey author views hide it; author renders, not client captures. data/vis = CPU z-buffer rasters of the same cameras (ow_vis.py), '
           'the now overlays colour the window regions on the now frames (red sill, green fore jamb, cyan aft jamb, yellow head, magenta liner by the opening, white = lining behind / under the console top).'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['ow_layout.py', 'ow_check.py', 'ow_vis.py', 'ow_shots.py', 'ow_figs.py', 'ow_package.py', 'ws_kit.py', 'b2_kit.py', 'k6_fbxio.py', 'r4_build_bl.py', 'runjob_t3.py']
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
SH = {x['name']: x for x in json.load(open(j(WORK, 'ow_shots.json'), encoding='utf-8'))['shots']}; LAY = json.load(open(j(WORK, 'layout.json'), encoding='utf-8'))
VIS = {f[:-5]: json.load(open(j(WORK, 'vis', f), encoding='utf-8')) for f in VISF}
def ck(t):
    r = CK[t]; return {'static': r['static']['ok'], 'internal': r['internal']['ok'], 'joints': {k: v['crossings'] for k, v in r['internal']['pairs'].items()}, 'console': r['console'], 'opening': r['opening'],
                       'sight': r['sight'], 'sightOk': r['sightOk'], 'routesOk': r['routesOk'], 'mesh': {'minCross2': r['mesh']['minCross2'], 'coplanarMaxMm2': float(r['mesh']['coplanar']['maxOverlapMm2'])}, 'ok': r['ok']}
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 observation-window lining behind the duty console (starboard duty window, x 440..600): A / B for the choice; no formal mesh yet', 'author': 'Claude',
     'request': {'userMessage': '2026-12-03: base = 37b2041e (duty console B + bent-tube seat B); next the whole observation-window lining behind the console. First check with B2_08_duty_approach and '
                 'B2_08_duty_seated what the player sees of the sill, the frame returns and the wall junction. Two same-camera versions: A a continuous folded sheet joining the sill into the side wall, '
                 'B segmented removable clamp frames holding the glass. Show clearly how the section behind the console is actually fitted; keep the glass clear opening, the screen mount and the seated '
                 'sight. Deliver now and both versions at original size to choose; build after the choice. If at normal viewing distance both are hidden by the console top, look instead at the aisle-side '
                 'window post / lining junction; do not redo the chair or the console.', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': BS,
     'editingBase': {'SM_TL26_Interior_Crew': {'file': 'candidate-duty-seat-b/fbx/SM_TL26_Interior_Crew.fbx', 'sha256': FC}, 'scene': 'candidate-duty-seat-b data/pieces.npz (whole current assembly, Interior_Sample ce54238f)'},
     'located': 'liner cut x 440..600 between the sill edge z 34.27 and the head edge z 183; Hull_Crew reveal_duty_starboard closes the 14 cm wall; pane at mid depth (7 cm behind the liner edge); console top z 73..76, '
                'back edge y -97.5, 20..22 cm in front of the wall; console fore strut x 595.6..596.8 let into the liner at z 16..30.6',
     'visibility': {'now': {k: VIS[k]['regions'] for k in ('vis_approach_now', 'vis_seated_now')},
                    'newLining': {k: {'px': VIS[k]['newLiningPx'], 'belowConsoleTopPx': VIS[k]['newLiningBelowTopPx']} for k in VIS if '_OW' in k},
                    'verdict': 'not hidden: from the walk the lining is seen whole round the opening and under the console (below the top); seated only the upper jambs show. The window-post fallback was not needed.'},
     'cameras': {k: {kk: SH[k][kk] for kk in ('eye', 'target', 'hfov', 'note')} for k in SH},
     'layout': {t: LAY[t] for t in ('OWA', 'OWB')}, 'wall': LAY['wall'], 'strut': LAY['strut'], 'notes': LAY['notes'], 'checks': {t: ck(t) for t in ('OWA', 'OWB')}, 'now': CK['now'],
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'figures': ['views/' + f for f in FIGS]},
     'engineering': ['nothing to import: previews only.',
                     'After the choice: SM_TL26_Interior_Crew reissued over candidate-duty-seat-b (117e231e) with the chosen lining added (nothing removed; Hull_Crew, Glass and every other part untouched) and per-element collision proposals for the lining.',
                     'The console, the seat and the glass are not changed by either version.']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('OW_PACKAGE_OK', S256, len(rows) + 1)
