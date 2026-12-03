# TL26 duty console study (Claude): freeze preview-duty-console once (<name>.building -> SHA256SUMS -> rename, retried on a transient lock): views/ (three sheets) + views/raw/
# (9 frames), data/ (layout, check, shots, render report, pieces_DTA / pieces_DTB), source/ and README.md; writes the sibling source directory and the handoff file. No FBX.
# Usage: python -B dt_package.py <scratch dir> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO = 'preview-duty-console', 'source-duty-console', 'handoff-duty-console.json'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
CREW, STOOL = j(ART, 'candidate-wardrobe-b'), j(ART, 'candidate-lab-stool-a')
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen preview, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
BS = {}
for pk, pre in ((CREW, 'f2b30afd'), (STOOL, '33843962')):
    s = sha(j(pk, 'SHA256SUMS.txt')); assert s.startswith(pre), (pk, s); BS[os.path.basename(pk)] = s
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(pk, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(pk, *f.split('/'))) != h]; assert not bad, (pk, bad)
FC = sha(j(CREW, 'fbx', 'SM_TL26_Interior_Crew.fbx')); assert FC.startswith('ff982ee0'), FC
NOWP = j(S, 'tl26b5', 'wSF', 'data', 'pieces.npz'); assert sha(NOWP) == sha(j(STOOL, 'data', 'pieces.npz')), 'base pieces differ from the frozen candidate-lab-stool-a'
CK = json.load(open(j(WORK, 'check.json'), encoding='utf-8')); assert CK['allPassed']
TAGS = ['now', 'DTA', 'DTB']; SHOTS = [('dt_approach', 'look'), ('dt_seated', 'look'), ('dt_obl', 'grey')]
WANT = sorted('M1_%s_%s_%s.png' % (sh, k, t) for t in TAGS for sh, k in SHOTS)
for t in TAGS:
    for sh, k in SHOTS: f = 'M1_%s_%s_%s.png' % (sh, k, t); shutil.copy2(j(WORK, t, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['DT_approach_now_A_B.png', 'DT_seated_now_A_B.png', 'DT_obl_grey.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('layout.json', 'check.json', 'dt_shots.json'): shutil.copy2(j(WORK, f), j(BLD, 'data', f))
for t in ('DTA', 'DTB'): shutil.copy2(j(WORK, t, 'data', 'pieces.npz'), j(BLD, 'data', 'pieces_%s.npz' % t))
REN = []
for t in TAGS:
    REN += [r for r in json.load(open(j(WORK, t, 'views', 'raw', 'render-report-%s.json' % t), encoding='utf-8'))['renders'] if r['file'] in WANT]
assert sorted(r['file'] for r in REN) == WANT, sorted(r['file'] for r in REN)
json.dump({'renders': REN, 'note': 'r4_build_bl.py render mode; now = candidate-lab-stool-a data/pieces.npz, the variants = data/pieces_<tag>.npz. Blender Cycles CPU, 64 samples, AgX, P0 preview lights, 1280 x 720; '
           'look shots keep the glass (as B2), the grey oblique hides it; author renders, not client captures.'}, open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['dt_layout.py', 'dt_check.py', 'dt_shots.py', 'dt_figs.py', 'dt_package.py', 'ms_kit.py', 'r3_kit.py', 'b2_kit.py', 'r4_build_bl.py', 'runjob_t3.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, 'tl26b5', f), j(BLD, 'source', f)); shutil.copy2(j(S, 'tl26b5', f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-duty-console.md'), j(SRCD, 'README-duty-console.md')): shutil.copy2(j(S, 'tl26b5', 'README-duty-console.md'), dst)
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
SH = {x['name']: x for x in json.load(open(j(WORK, 'dt_shots.json'), encoding='utf-8'))['shots']}; LAY = json.load(open(j(WORK, 'layout.json'), encoding='utf-8'))
def ck(t):
    r = CK[t]; return {'routes': r['routes'], 'routesOk': r['routesOk'], 'sight': r['sight'], 'sightOk': r['sightOk'], 'screenKept': r['screenKept'], 'knee': r['knee'], 'static': r['static']['ok'],
                       'internal': r['internal']['ok'], 'mesh': {'minCross2': r['mesh']['minCross2'], 'coplanarMaxMm2': float(r['mesh']['coplanar']['maxOverlapMm2'])}, 'ok': r['ok']}
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 second crew member duty console (duty_console by the observation window, lobby -> helm): A / B structure for the choice; no formal mesh yet', 'author': 'Claude',
     'request': {'userMessage': '2026-12-03 (pasted): refine only the duty console; start from the cumulative SM_TL26_Interior_Crew of candidate-wardrobe-b; original cameras B2_08_duty_approach and B2_08_duty_seated on the '
                 'current assembly; both versions must read three actions: grab the desk corner coming from the passage, sit and see the screen and out of the window, reach and take the hand-over clipboard. '
                 'A window cantilever: top from the under-window structure, support readable from the approach; the lone yellow post becomes a grip bent round the desk corner with both ends landing; a short arm '
                 'behind the screen with the cable along it into the top; clipboard set in on the dominant-hand side with a finger-lift edge. B side frame: one bent frame on the passage side from the foot to the '
                 'grip, the top resting on it, knee space when seated; screen held from the side, window view kept; clipboard slides along shallow guides, press catch openable with gloves; A and B must be told '
                 'apart at a glance on approach. Detail where seen when seated: screen back cover to arm, catch on the board, forearm pad into the desk edge. Xiyuan palette and existing lights; keep the screen '
                 'area, the window sight, the seat and R3; no new screen text. Per version one approach full frame and one seated full frame as two now / A / B sheets, plus one oblique grey of support and catch; '
                 'author previews; formal FBX after the choice', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': BS,
     'editingBase': {'SM_TL26_Interior_Crew': {'file': 'candidate-wardrobe-b/fbx/SM_TL26_Interior_Crew.fbx', 'sha256': FC}, 'scene': 'candidate-lab-stool-a data/pieces.npz (whole current assembly, Interior_Sample ce54238f)'},
     'located': 'Interior_Crew duty_console x 440..600, y -160..-97.5, top 76 against the starboard window wall of the crew hull (pane x 440..600, z 32.5..186.5); seat x 496..544, y -230..-182; operator faces +y, right hand on the -x side',
     'cameras': {k: {kk: SH[k][kk] for kk in ('eye', 'target', 'hfov', 'note')} for k in SH},
     'layout': {t: LAY[t] for t in ('DTA', 'DTB')}, 'notes': LAY['notes'], 'checks': {t: ck(t) for t in ('DTA', 'DTB')}, 'now': CK['now'],
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'figures': ['views/' + f for f in FIGS]},
     'engineering': ['nothing to import: previews only.',
                     'After the choice: SM_TL26_Interior_Crew reissued over candidate-wardrobe-b (ff982ee0) with per-element collision proposals replacing the duty_console box; the kept duty_screen polygons stay as they are.',
                     'Interior_Sample, HelmSeat, the wardrobe leaves and the stool are not touched']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('DT_PACKAGE_OK', S256, len(rows) + 1)
