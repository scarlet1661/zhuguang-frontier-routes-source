# TL26 drive radiators A, formal (Claude): freeze the candidate once (<name>.building -> SHA256SUMS -> rename, retried on a transient lock): fbx/ (Hull_Crew), blend/,
# views/ (one sheet) + views/raw/ (4 formal frames, the study's 4 A frames compared), data/ (check, study rules on the formal build, split, build report, pieces,
# collision diff, replacement, layout, shots, render report), source/ and README.md; writes the sibling source directory and the handoff.
# Usage: python -B rd2_package.py <scratch dir (tl26b5)> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO, README = 'candidate-drive-radiators-a', 'source-drive-radiators-a', 'handoff-drive-radiators-a.json', 'README-drive-radiators-a.md'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
PRE = j(ART, 'preview-drive-radiators'); BLEND = 'TL26_drive_radiators_a.blend'; HC = 'SM_TL26_Hull_Crew'; G3 = 'candidate-b2-g3-exterior-works'
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen candidate, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'blend', 'views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SUMS = {}
for nm, pre in (('preview-drive-radiators', '521a47ee'), ('candidate-probe-latch-b', 'f02bf06b'), (G3, '6dd46bda'), ('candidate-probe-service-b', 'c6816b79'), ('staging-p0', '36c185a0')):
    P = j(ART, nm); s = sha(j(P, 'SHA256SUMS.txt')); SUMS[nm] = s; assert s.startswith(pre), (nm, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, (nm, bad)
CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
FB = CK['fbx'][HC]; p = j(WORK, 'fbx', HC + '.fbx'); assert sha(p) == FB['candidate']['sha256']; shutil.copy2(p, j(BLD, 'fbx', HC + '.fbx'))
assert sorted(os.listdir(j(WORK, 'blend'))) == [BLEND]; shutil.copy2(j(WORK, 'blend', BLEND), j(BLD, 'blend', BLEND))
RAW = sorted(['M1_front_sb_look_F.png', 'M1_rear_port_look_F.png', 'M1_root_grey_F.png', 'M1_root_below_grey_F.png'])
assert sorted(f for f in os.listdir(j(WORK, 'views', 'raw')) if f.endswith('.png')) == RAW, sorted(os.listdir(j(WORK, 'views', 'raw')))
for f in RAW: shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
PRAW = ['M1_front_sb_look_A.png', 'M1_rear_port_look_A.png', 'M1_root_grey_A.png', 'M1_root_below_grey_A.png']        # the study's A frames compared in data/check.json
for f in PRAW: shutil.copy2(j(PRE, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['RDA_formal.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
shutil.copy2(j(WORK, 'check.json'), j(BLD, 'data', 'check-study-rules.json'))
for f in ('check.json', 'split.json', 'build-report.json', 'pieces.npz', 'collision-diff.json', 'layout.json'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(WORK, 'rd2_shots.json'), j(BLD, 'data', 'rd2_shots.json'))
REN = [r for r in json.load(open(j(WORK, 'views', 'raw', 'render-report-F.json'), encoding='utf-8'))['renders'] if r['file'] in RAW]; assert sorted(r['file'] for r in REN) == RAW
PR = [r for r in json.load(open(j(PRE, 'views', 'raw', 'render-report.json'), encoding='utf-8'))['renders'] if r['file'] in PRAW]; assert sorted(r['file'] for r in PR) == sorted(PRAW), [r['file'] for r in PR]
for r in PR: r['source'] = 'preview-drive-radiators/views/raw/' + r['file'] + ' (copied; sha256 ' + sha(j(PRE, 'views', 'raw', r['file'])) + ')'
json.dump({'renders': REN + PR, 'note': 'r4_build_bl.py render mode, prefix M1_; F = data/pieces.npz (the formal scene: candidate-probe-latch-b with the eight Hull_Crew radiator pieces replaced by the chosen A pieces, saddle pads renamed). '
           'look = material preview with the Xiyuan swatches at the two staging-p0 exterior cameras (same light, state and figure as the P0 previews); grey = one mid grey at the root cameras. The study A frames are copied for the frame compare in '
           'data/check.json. Blender Cycles CPU, 64 samples, AgX, P0 preview lights, 1280 x 720, exposure 0 (root_below +0.7, ground hidden); author renders, not client captures.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SP = CK['split']; LO = json.load(open(j(WORK, 'data', 'layout.json'), encoding='utf-8'))
REPL = {'schema': 'tl26-replacement/3', 'task': 'TL-26 drive-section side radiators A (thin-wall pressed panel), formal', 'bases': {k: {'package': REL + k, 'sha256sums': v} for k, v in SUMS.items()},
        'replace': [{'part': HC, 'node': HC, 'candidate': {'file': 'fbx/%s.fbx' % HC, 'sha256': FB['candidate']['sha256'], 'triangles': FB['candidate']['triangles']},
                     'base': {'file': G3 + '/fbx/%s.fbx' % HC, 'sha256': FB['base']['sha256'], 'polygons': FB['base']['polygons'], 'triangles': FB['base']['triangles']}, 'inheritsFrom': G3,
                     'rollback': 'import the base file again under the same asset name', 'dropped': list(SP['dropped']), 'newPieces': sorted(SP['newPieces']), 'polygonsEqualToBase': FB['polygonsEqualToBase'],
                     'cumulative': 'over %s: hull shell, nose / aft caps, dorsal trunk, nozzles, thrusters, reveals, roof hatches and units unchanged corner for corner; the eight radiator pieces (slab, ribs, struts, feet, both sides) replaced by the A radiators' % G3}],
        'add': [], 'remove': [], 'unchanged': [{'part': 'every other TL-26 part', 'note': 'not reissued'}],
        'bindings': {'reissued': 'no difference: node at the ship origin (Lcl Rotation 0, 0, 180), single slot MI_TL26_Surface, UV layers UVMap + UV1', 'slots': {HC: 'MI_TL26_Surface'}, 'textures': 'no new texture or swatch',
                     'materials': 'no new material; zones graphite (sheet, folds, channels) / alloy (header, feed block, pipes, struts, saddles, feet) / gasket (bellows) already in the atlas'},
        'mechanisms': 'unchanged (the radiators are fixed with the hull)', 'collision': 'unchanged: candidate-probe-service-b/data/collision-proposal.json (245 boxes) stands; the radiators had no box and get none (data/collision-diff.json)',
        'triangles': {'perPart': {HC: {'base': FB['base']['triangles'], 'candidate': FB['candidate']['triangles']}}, 'delta': FB['candidate']['triangles'] - FB['base']['triangles']},
        'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
json.dump(REPL, open(j(BLD, 'data', 'replacement.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['rd_layout.py', 'rd_check.py', 'rd2_formal.py', 'rd2_check.py', 'rd2_figs.py', 'rd2_package.py', 'b2_kit.py', 'k6_fbxio.py', 'r4_build_bl.py', 'runjob_t3.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
shutil.copy2(j(WORK, 'run_rda.ps1'), j(BLD, 'source', 'run_rda.ps1')); shutil.copy2(j(WORK, 'run_rda.ps1'), j(SRCD, 'run_rda.ps1'))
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
S256 = sha(j(PKG, 'SHA256SUMS.txt')); st = CK['study']
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 drive-section side radiators: A thin-wall pressed panel (chosen in preview-drive-radiators) as the formal asset: SM_TL26_Hull_Crew reissued with the eight radiator pieces replaced on both sides', 'author': 'Claude',
     'request': {'userMessage': '2026-12-04: "选 A 薄壁压道" after preview-drive-radiators; the study brief asked for the formal piece after the choice', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': SUMS,
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'editable': 'blend/' + BLEND, 'replacement': 'data/replacement.json',
                 'replace': {'fbx/%s.fbx' % HC: 'replaces %s/fbx/%s.fbx (%s...): %d -> %d triangles; %d of %d base polygons kept corner for corner, %d removed (the P0 / B2-g3 radiators, matched by position), %d added (rad_a_*, flat shaded)'
                             % (G3, HC, FB['base']['sha256'][:8], FB['base']['triangles'], FB['candidate']['triangles'], FB['polygonsEqualToBase'], FB['base']['polygons'], FB['polygonsRemoved'], FB['polygonsAdded'])},
                 'collision': {'proposal': 'candidate-probe-service-b/data/collision-proposal.json (unchanged, 245 boxes)', 'diff': 'data/collision-diff.json', 'summary': 'no change: the radiators had no box and get none'}, 'figures': ['views/' + f for f in FIGS]},
     'radiatorA': LO['A'], 'outline': LO['outline'], 'stations': LO['stations'], 'dropped': LO['dropped'], 'formal': LO['formal'],
     'cameras': [{k: s_[k] for k in ('name', 'kind', 'grey', 'eye', 'target', 'hfov', 'state', 'people', 'exposure', 'noGround', 'tags', 'note') if k in s_} for s_ in json.load(open(j(WORK, 'rd2_shots.json'), encoding='utf-8'))['shots']],
     'checks': {'study': st, 'fbx': {k: v for k, v in FB.items() if k != 'metaEqual'}, 'collision': CK['collision'], 'exported': CK['exported'], 'frameCompare': CK['frameCompare']},
     'knownLimits': ['no LOD; the header and pipes are 16 / 12-gon tubes, the channels trapezoid pressings, all flat shaded like the rest of the radiator; no weld, bolt or seam detail',
                     'the pressed channels stand 2.5 cm proud of the old outer face, the header 2.1; outline x -940..-330 / z 23..147 and the 14 cm hull offset kept',
                     'the feed enters at the middle lower station only; the drive-section skin is facetted (44 cm), the 18 x 18 feet sit on a mean plane let 1.2 cm in (facet deviation up to 0.65 cm)',
                     'the gap behind the panel is only readable along its length or from below (preview cameras root / root_below); from any outboard camera the panel face hides the struts'],
     'engineering': ['import fbx/%s.fbx over %s/fbx/%s.fbx (%s...) under the same asset name; same node, slot MI_TL26_Surface and UV layers; no new texture or material' % (HC, G3, HC, FB['base']['sha256'][:8]),
                     'every other part unchanged; mechanisms unchanged; collision unchanged (245 boxes)',
                     'suggested native check: Shipping captures at the staging-p0 exterior cameras exterior_front_starboard (2600, 2700, 1300) -> (261, -242, -25) and exterior_rear_port (-2800, -2600, 1250) -> (17, -34, -31), hfov 40, 720p, ship landed with the ramp down; the port panel also from (-1150, -500, 250) -> (-640, -456, 90) hfov 30',
                     'rollback: %s/fbx/%s.fbx' % (G3, HC)]}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float); print('RD2_PACKAGE_OK', S256, len(rows) + 1)
