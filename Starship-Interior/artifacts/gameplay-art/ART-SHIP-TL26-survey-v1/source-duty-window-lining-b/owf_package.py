# TL26 duty observation-window lining B, formal (Claude): freeze candidate-duty-window-lining-b once (<name>.building -> SHA256SUMS -> rename, retried on a transient lock):
# fbx/, blend/, views/ (three figures) + views/raw/ (the study's now frames and the formal frames), data/ (check, build report, pieces, split, collision proposal + diff,
# frame comparison, the study layout and shots, the formal shots, render report), source/ and README.md; writes the sibling source directory and the handoff file.
# Usage: python -B owf_package.py <scratch dir (tl26b5)> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO, BLEND, README = 'candidate-duty-window-lining-b', 'source-duty-window-lining-b', 'handoff-duty-window-lining-b.json', 'TL26_duty_window_lining_b.blend', 'README-duty-window-lining-b.md'
PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO); STUDY = j(ART, 'preview-duty-window-lining'); IC = 'SM_TL26_Interior_Crew'
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen candidate, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'blend', 'views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SUMS = {}
for nm, pre in (('preview-duty-window-lining', '6cc82623'), ('candidate-duty-seat-b', 'f2604a24')):
    P = j(ART, nm); s = sha(j(P, 'SHA256SUMS.txt')); SUMS[nm] = s; assert s.startswith(pre), (nm, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, (nm, bad)
CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
p = j(WORK, 'fbx', IC + '.fbx'); assert sha(p) == CK['fbx'][IC]['candidate']['sha256']; shutil.copy2(p, j(BLD, 'fbx', IC + '.fbx'))
assert sorted(os.listdir(j(WORK, 'fbx'))) == [IC + '.fbx']
shutil.copy2(j(WORK, 'blend', BLEND), j(BLD, 'blend', BLEND))
NOW = ['M1_ow_approach_look_now.png', 'M1_ow_seated_look_now.png']
for f in NOW: shutil.copy2(j(STUDY, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
SH = json.load(open(j(WORK, 'owf_shots.json'), encoding='utf-8'))['shots']; RAW = sorted('M1_%s_%s_cand.png' % (s['name'], s['kind']) for s in SH)
assert sorted(f for f in os.listdir(j(WORK, 'views', 'raw')) if f.endswith('.png')) == RAW, sorted(os.listdir(j(WORK, 'views', 'raw')))
for f in RAW: shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['OWF_full_before_after.png', 'OWF_grey.png', 'OWF_collision.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('check.json', 'build-report.json', 'split.json', 'collision-proposal.json', 'collision-diff.json', 'frame-compare.json', 'pieces.npz'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
for f in ('layout.json', 'ow_shots.json'): shutil.copy2(j(STUDY, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(WORK, 'owf_shots.json'), j(BLD, 'data', 'owf_shots.json'))
REN = [r for r in json.load(open(j(STUDY, 'data', 'render-report.json'), encoding='utf-8'))['renders'] if r['file'] in NOW]; assert len(REN) == len(NOW)
REN += [r for r in json.load(open(j(WORK, 'views', 'raw', 'render-report-cand.json'), encoding='utf-8'))['renders'] if r['file'] in RAW]; assert len(REN) == len(NOW) + len(RAW), len(REN)
json.dump({'renders': REN, 'note': '*_now: the now frames of preview-duty-window-lining (same builder r4_build_bl.py). *_cand: r4_build_bl.py on the formal pieces. Blender Cycles CPU, 64 samples, AgX, P0 preview lights; author renders, not client captures.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['ow_layout.py', 'ow_check.py', 'ow_vis.py', 'ow_shots.py', 'ow_figs.py', 'ow_package.py', 'ws_kit.py', 'b2_kit.py', 'k6_fbxio.py', 'r4_build_bl.py', 'runjob_t3.py',
           'owf_layout.py', 'owf_collision.py', 'owf_check.py', 'owf_figs.py', 'owf_package.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', README), j(SRCD, README)): shutil.copy2(j(S, README), dst)
assert not any('__pycache__' in dp for dp, dn, fn in os.walk(BLD))
rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn: q = j(dp, f); rows.append((os.path.relpath(q, BLD).replace('\\', '/'), sha(q)))
rows.sort(); open(j(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows))
for k in range(10):
    try: os.rename(BLD, PKG); break
    except PermissionError:
        if k == 9: raise
        time.sleep(3)
S256 = sha(j(PKG, 'SHA256SUMS.txt')); FB = CK['fbx'][IC]; CO = CK['collision']; SP = json.load(open(j(WORK, 'data', 'split.json'), encoding='utf-8')); CD = json.load(open(j(WORK, 'data', 'collision-diff.json'), encoding='utf-8'))
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 observation-window lining behind the duty console: B segmented removable clamp frames (chosen) as the formal asset', 'author': 'Claude',
     'request': {'userMessage': '2026-12-03: "选 B" after preview-duty-window-lining (brief: A continuous folded sheet / B segmented removable clamp frames, build after the choice; do not redo the chair or the console)', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': SUMS,
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'editable': 'blend/' + BLEND,
                 'replace': {'fbx/%s.fbx' % IC: 'replaces candidate-duty-seat-b/fbx/%s.fbx (%s...): %d -> %d triangles, %d polygons equal to the base, %d removed, %d added' % (IC, FB['base']['sha256'][:8], FB['base']['triangles'], FB['candidate']['triangles'], FB['polygonsEqualToBase'], FB['polygonsRemoved'], FB['polygonsAdded'])},
                 'new': {}, 'mechanism': None,
                 'collision': {'proposal': 'data/collision-proposal.json', 'diff': 'data/collision-diff.json', 'base': 'candidate-duty-seat-b/data/collision-proposal.json', 'removed': [], 'added': CO['added'], 'noBox': CO['noBox'], 'counts': CO['counts'],
                               'otherBoxesUnchanged': CO['otherBoxesUnchanged'], 'routeMarginCm': CO['routeMarginCm'], 'overlapsWithOtherBoxes': CO['overlapsWithOtherBoxes']},
                 'figures': ['views/' + f for f in FIGS]},
     'materials': {'slot': 'MI_TL26_Surface', 'newTexture': False, 'uvLayers': FB['uvLayers'], 'zones': SP['newZones']},
     'located': 'Interior_Crew starboard duty window x 440..600 (sill edge z 34.27, head edge z 183) behind the duty console B; new faces x 434.9..605.1, y -104.66..-67.08, z 2.51..187.22',
     'split': SP, 'elements': CD['elements'],
     'checks': {'study': CK['study']['formalVsStudy'], 'fbx': {k: v for k, v in FB.items() if k != 'metaEqual'}, 'collisionOk': CK['collisionOk'], 'allPassed': CK['allPassed'], 'frameCompare': 'data/frame-compare.json (formal frames against the study OWB frames)'},
     'cameras': {s['name']: {k: s[k] for k in ('eye', 'target', 'hfov', 'note')} for s in SH},
     'knownLimits': ['author CPU previews only; no client capture, no GPU', 'the gasket strips stop 0.05 cm in front of the pane (hairline in the model, pressed in reality)',
                     'screws and quarter-turn heads are let 0.1 cm into the part they fix (intended)', 'boxes duty_window_* overlap hull/crew_wall_starboard by design'],
     'engineering': ['overwrite candidate-duty-seat-b/fbx/SM_TL26_Interior_Crew.fbx with this fbx/SM_TL26_Interior_Crew.fbx; Interior_Sample ce54238f, Glass, Hull_Crew and every other part are unchanged',
                     'replace the collision proposal with data/collision-proposal.json (209 boxes; 18 per-element duty_window_* boxes added, nothing removed)',
                     'native check suggested: B2_08_duty_approach (whole frame and the run under the console top) and B2_08_duty_seated (upper jambs only; seated sight unchanged)'],
     'readme': 'README.md'}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('OWF_PACKAGE_OK', S256, len(rows) + 1)
