# TL26 wardrobe B / record desk A / lab stool A, formal (Claude): freeze one formal candidate once (<name>.building -> SHA256SUMS -> rename, retried on a transient lock):
# fbx/, blend/, views/ (three figures) + views/raw/ (the study's now frames and the formal frames), data/ (check, build report, pieces, split, placements, collision proposal + diff,
# frame comparison, the study layout and shots, the formal shots, render report), source/ and README.md; writes the sibling source directory and the handoff file.
# Usage: python -B fm_package.py <W|D|S> <scratch dir (tl26b5)> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
MODE, S, WORK = sys.argv[1:4]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
CFG = {'W': dict(name='candidate-wardrobe-b', src='source-wardrobe-b', ho='handoff-wardrobe-b.json', blend='TL26_wardrobe_b.blend', readme='README-wardrobe-b.md', X='WF', now=['w_full_look_now', 'w_obl_grey_now'],
                 bases=(('preview-wardrobe-desk-stool', 'c04de6f0'), ('candidate-helm-jump-seat-b', '4831d29f')), reissued='SM_TL26_Interior_Crew', new=['SM_TL26_WardrobeLeafFore', 'SM_TL26_WardrobeLeafAft'],
                 npz=['pieces.npz', 'pieces_open.npz', 'pieces_half.npz'], placements=True),
       'D': dict(name='candidate-lab-desk-a', src='source-lab-desk-a', ho='handoff-lab-desk-a.json', blend='TL26_lab_desk_a.blend', readme='README-lab-desk-a.md', X='DF', now=['d_full_look_now', 'd_obl_grey_now'],
                 bases=(('preview-wardrobe-desk-stool', 'c04de6f0'), ('candidate-prep-cold-store-a', '48b3f9cb'), ('candidate-wardrobe-b', None)), reissued='SM_TL26_Interior_Sample', new=[], npz=['pieces.npz'], placements=False),
       'S': dict(name='candidate-lab-stool-a', src='source-lab-stool-a', ho='handoff-lab-stool-a.json', blend='TL26_lab_stool_a.blend', readme='README-lab-stool-a.md', X='SF', now=['s_full_look_now', 's_obl_grey_now'],
                 bases=(('preview-wardrobe-desk-stool', 'c04de6f0'), ('candidate-lab-desk-a', None)), reissued='SM_TL26_Interior_Sample', new=['SM_TL26_LabStool'], npz=['pieces.npz', 'pieces_use.npz'], placements=True)}[MODE]
NAME = CFG['name']; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, CFG['src']); HOFF = j(ART, CFG['ho']); STUDY = j(ART, 'preview-wardrobe-desk-stool')
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen candidate, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'blend', 'views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SUMS = {}
for nm, pre in CFG['bases']:
    P = j(ART, nm); s = sha(j(P, 'SHA256SUMS.txt')); SUMS[nm] = s; assert pre is None or s.startswith(pre), (nm, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, (nm, bad)
CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
for part in [CFG['reissued']] + CFG['new']:
    p = j(WORK, 'fbx', part + '.fbx'); assert sha(p) == CK['fbx'][part]['candidate']['sha256'], part; shutil.copy2(p, j(BLD, 'fbx', part + '.fbx'))
assert sorted(os.listdir(j(WORK, 'fbx'))) == sorted(p + '.fbx' for p in [CFG['reissued']] + CFG['new'])
shutil.copy2(j(WORK, 'blend', CFG['blend']), j(BLD, 'blend', CFG['blend']))
for f in CFG['now']: shutil.copy2(j(STUDY, 'views', 'raw', 'M1_%s.png' % f), j(BLD, 'views', 'raw', 'M1_%s.png' % f))
SH = json.load(open(j(WORK, 'fm_shots.json'), encoding='utf-8'))['shots']; RAW = sorted('M1_%s_%s_cand.png' % (s['name'], s['kind']) for s in SH)
assert sorted(f for f in os.listdir(j(WORK, 'views', 'raw')) if f.endswith('.png')) == RAW, sorted(os.listdir(j(WORK, 'views', 'raw')))
for f in RAW: shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = [CFG['X'] + s for s in ('_full_before_after.png', '_grey.png', '_collision.png')]
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
DATA = ['check.json', 'build-report.json', 'split.json', 'collision-proposal.json', 'collision-diff.json', 'frame-compare.json'] + CFG['npz'] + (['placements.json'] if CFG['placements'] else [])
for f in DATA: shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
for f in ('layout.json', 'wd_shots.json'): shutil.copy2(j(STUDY, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(WORK, 'fm_shots.json'), j(BLD, 'data', 'fm_shots.json'))
RS = json.load(open(j(STUDY, 'data', 'render-report.json'), encoding='utf-8')); NOWF = ['M1_%s.png' % f for f in CFG['now']]; REN = [r for r in RS['renders'] if r['file'] in NOWF]; assert len(REN) == len(NOWF), len(REN)
REN += [r for r in json.load(open(j(WORK, 'views', 'raw', 'render-report-cand.json'), encoding='utf-8'))['renders'] if r['file'] in RAW]; assert len(REN) == len(NOWF) + len(RAW), len(REN)
json.dump({'renders': REN, 'note': '*_now: the now frames of preview-wardrobe-desk-stool (same builder r4_build_bl.py). *_cand: r4_build_bl.py on the formal pieces, moving parts posed by data/placements.json. Blender Cycles CPU, 64 samples, AgX, P0 preview lights; author renders, not client captures.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['wd_cams.py', 'wd_layout.py', 'wd_check.py', 'wd_shots.py', 'wd_figs.py', 'wd_package.py', 'ms_kit.py', 'r3_kit.py', 'b2_kit.py', 'k6_fbxio.py', 'r4_build_bl.py', 'runjob_t3.py',
           'fm_layout.py', 'fm_collision.py', 'fm_check.py', 'fm_shots.py', 'fm_figs.py', 'fm_package.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', CFG['readme']), j(SRCD, CFG['readme'])): shutil.copy2(j(S, CFG['readme']), dst)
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
FB = CK['fbx'][CFG['reissued']]; CO = CK['collision']; PL = json.load(open(j(WORK, 'data', 'placements.json'), encoding='utf-8')) if CFG['placements'] else None
prevpkg = {'W': 'candidate-helm-jump-seat-b', 'D': 'candidate-prep-cold-store-a', 'S': 'candidate-lab-desk-a'}[MODE]; collbase = {'W': 'candidate-helm-jump-seat-b', 'D': 'candidate-wardrobe-b', 'S': 'candidate-lab-desk-a'}[MODE]
TASK = {'W': 'TL-26 rest cabin wardrobe: B linked bi-fold doors (chosen) as the formal asset', 'D': 'TL-26 lab record desk: A wall cantilever (chosen) as the formal asset', 'S': 'TL-26 lab work stool: A single post with foot ring (chosen) as the formal asset'}[MODE]
H = {'schema': 'tl26-handoff/1', 'task': TASK, 'author': 'Claude',
     'request': {'userMessage': '2026-12-03: "衣柜B 桌A 凳A" after preview-wardrobe-desk-stool (brief: three groups A / B, chosen per group, then formal pieces; deliver each group on its own, stacking in order where they change the same cumulative mesh; desktop release and native acceptance belong to engineering)', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': SUMS, 'stackOrder': ['candidate-wardrobe-b (Interior_Crew)', 'candidate-lab-desk-a (Interior_Sample)', 'candidate-lab-stool-a (Interior_Sample, over the desk)'],
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + CFG['src'], 'editable': 'blend/' + CFG['blend'],
                 'replace': {'fbx/%s.fbx' % CFG['reissued']: 'replaces %s/fbx/%s.fbx (%s...): %d -> %d triangles, %d polygons equal to the base, %d removed, %d added' % (prevpkg, CFG['reissued'], FB['base']['sha256'][:8], FB['base']['triangles'], FB['candidate']['triangles'], FB['polygonsEqualToBase'], FB['polygonsRemoved'], FB['polygonsAdded'])},
                 'new': {'fbx/%s.fbx' % p: 'new part: %d polygons / %d triangles, authored in the ship frame, node at the ship origin' % (CK['fbx'][p]['candidate']['polygons'], CK['fbx'][p]['candidate']['triangles']) for p in CFG['new']},
                 'mechanism': ({'file': 'data/placements.json', 'mechanisms': PL['mechanisms'], 'states': sorted(PL['states'])} if PL else None),
                 'collision': {'proposal': 'data/collision-proposal.json', 'diff': 'data/collision-diff.json', 'base': collbase + '/data/collision-proposal.json', 'removed': CO['removed'], 'added': CO['added'], 'addedMoving': CO['addedMoving'], 'counts': CO['counts'], 'noBox': CO['noBox'],
                               'routeMarginCm': CO['routeMarginCm']},
                 'figures': ['views/' + f for f in FIGS]},
     'materials': {'slot': 'MI_TL26_Surface', 'newTexture': False, 'uvLayers': FB['uvLayers']},
     'checks': {'study': CK['study']['formalVsStudy'], 'mechanism': CK['mechanism'], 'fbx': {p: {k: v for k, v in CK['fbx'][p].items() if k not in ('metaEqualToReissuedExceptNode',)} for p in CK['fbx']}, 'collisionOk': CK['collisionOk'], 'allPassed': CK['allPassed'],
                'frameCompare': 'data/frame-compare.json'},
     'readme': 'README.md'}
NOTES = json.load(open(j(S, 'fm_notes_%s.json' % MODE), encoding='utf-8')); H['cameras'] = NOTES['cameras']; H['knownLimits'] = NOTES['knownLimits']; H['engineering'] = NOTES['engineering']
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('FM_PACKAGE_OK', MODE, S256, len(rows) + 1)
