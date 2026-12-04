# TL26 probe service position B, formal (Claude): freeze the candidate once (<name>.building -> SHA256SUMS -> rename, retried on a transient lock): fbx/ (5 parts), blend/,
# views/ (before / after, hinge detail) + views/raw/ (formal frames, the preview's now frame and the preview B frames compared), data/ (check, study rules on the formal build, split,
# build report, pieces, placements, collision proposal + diff, replacement, layout, shots, render report), source/ and README.md; writes the sibling source directory and the handoff.
# Usage: python -B prb_package.py <scratch dir (tl26b5)> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO, README = 'candidate-probe-service-b', 'source-probe-service-b', 'handoff-probe-service-b.json', 'README-probe-service-b.md'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
PRE = j(ART, 'preview-probe-service'); BLEND = 'TL26_probe_service_b.blend'
HEAD, STRAP, MOUNT, CART, CARR = 'SM_TL26_Probe_Head', 'SM_TL26_ProbeStrap', 'SM_TL26_ProbeMount', 'SM_TL26_SampleCartridge', 'SM_TL26_CoreCarrier'; LEVER_F, LEVER_R = 'SM_TL26_ProbeLeverF', 'SM_TL26_ProbeLeverR'
PARTS = [MOUNT, HEAD, STRAP, LEVER_F, LEVER_R]
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen candidate, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'blend', 'views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SUMS = {}
for nm, pre in (('preview-probe-service', '5d99bec3'), ('candidate-canopy-inner-frame-a', 'edd2d6b2'), ('staging-p0', '36c185a0'), ('candidate-b3-g1-core-and-cradle', 'fca17c1e'), ('candidate-helm-door-b', '541b0452')):
    P = j(ART, nm); s = sha(j(P, 'SHA256SUMS.txt')); SUMS[nm] = s; assert s.startswith(pre), (nm, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, (nm, bad)
CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
for q in PARTS:
    p = j(WORK, 'fbx', q + '.fbx'); want = CK['fbx'][q]['candidate']['sha256'] if q in CK['fbx'] else CK['newParts'][q]['candidate']['sha256']; assert sha(p) == want, q; shutil.copy2(p, j(BLD, 'fbx', q + '.fbx'))
assert sorted(os.listdir(j(WORK, 'blend'))) == [BLEND]; shutil.copy2(j(WORK, 'blend', BLEND), j(BLD, 'blend', BLEND))
RAW = sorted(['M1_reach_look_cand.png', 'M1_obl_grey_cand.png', 'M1_oblC_grey_cand.png', 'M1_hinge_grey_cand.png'])
assert sorted(f for f in os.listdir(j(WORK, 'views', 'raw')) if f.endswith('.png')) == RAW, sorted(os.listdir(j(WORK, 'views', 'raw')))
for f in RAW: shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
PRAW = ['M1_reach_look_now.png', 'M1_reach_look_B.png', 'M1_obl_grey_B.png', 'M1_oblC_grey_B.png']          # the preview frames used in the sheets and the frame compare (same base, cameras, script, samples)
for f in PRAW: shutil.copy2(j(PRE, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['PRB_before_after.png', 'PRB_hinge.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('check.json', 'check-study-rules.json', 'split.json', 'build-report.json', 'pieces.npz', 'placements.json', 'collision-proposal.json', 'collision-diff.json', 'layout.json'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(WORK, 'prb_shots.json'), j(BLD, 'data', 'prb_shots.json'))
REN = [r for r in json.load(open(j(WORK, 'views', 'raw', 'render-report-cand.json'), encoding='utf-8'))['renders'] if r['file'] in RAW]; assert sorted(r['file'] for r in REN) == RAW
PR = [r for r in json.load(open(j(PRE, 'data', 'render-report.json'), encoding='utf-8'))['renders'] if r['file'] in PRAW]; assert sorted(r['file'] for r in PR) == sorted(PRAW), [r['file'] for r in PR]
for r in PR: r['source'] = 'preview-probe-service/views/raw/' + r['file'] + ' (copied; sha256 ' + sha(j(PRE, 'views', 'raw', r['file'])) + ')'
json.dump({'renders': REN + PR, 'note': 'r4_build_bl.py render mode, prefix M1_; cand = data/pieces.npz (the formal scene: candidate-canopy-inner-frame-a plus the B pieces and the strap details). look = material preview with the '
           'Xiyuan swatches, grey = one clay material. obl poses data/placements.json state taken_off and draws a person capsule at the standing point; hinge is a low detail camera on the clamped probe. The preview frames (now, B) are copied for '
           'the sheets and the frame compare in data/check.json. Blender Cycles CPU, 64 samples, AgX, P0 preview lights, 1280 x 720, exposure 0; author renders, not client captures.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
# replacement table (engineering), from the checks
FB, NP, SP = CK['fbx'], CK['newParts'], CK['split']
REPL = {'schema': 'tl26-replacement/3', 'task': 'TL-26 probe service position B (operator-side unlock and take-off), formal', 'bases': {k: {'package': REL + k, 'sha256sums': v} for k, v in SUMS.items()},
        'replace': [{'part': MOUNT, 'node': MOUNT, 'candidate': {'file': 'fbx/%s.fbx' % MOUNT, 'sha256': FB[MOUNT]['candidate']['sha256'], 'triangles': FB[MOUNT]['candidate']['triangles']},
                     'base': {'file': 'staging-p0/fbx/%s.fbx' % MOUNT, 'sha256': FB[MOUNT]['base']['sha256'], 'polygons': FB[MOUNT]['base']['polygons'], 'triangles': FB[MOUNT]['base']['triangles']}, 'inheritsFrom': 'staging-p0',
                     'rollback': 'import the base file again under the same asset name', 'dropped': [], 'newPieces': ['pr_b_foot', 'pr_b_riser', 'pr_b_pad', 'pr_b_pad_rubber', 'pr_b_stop'], 'polygonsEqualToBase': FB[MOUNT]['polygonsEqualToBase'],
                     'cumulative': 'over staging-p0: beam, brace and pedestal unchanged; the rest seat (fixed with the ship) added'},
                    {'part': HEAD, 'node': HEAD, 'candidate': {'file': 'fbx/%s.fbx' % HEAD, 'sha256': FB[HEAD]['candidate']['sha256'], 'triangles': FB[HEAD]['candidate']['triangles']},
                     'base': {'file': 'candidate-b3-g1-core-and-cradle/fbx/%s.fbx' % HEAD, 'sha256': FB[HEAD]['base']['sha256'], 'polygons': FB[HEAD]['base']['polygons'], 'triangles': FB[HEAD]['base']['triangles']}, 'inheritsFrom': 'candidate-b3-g1-core-and-cradle',
                     'rollback': 'import the base file again under the same asset name and remove SM_TL26_ProbeStrap, SM_TL26_ProbeLeverF, SM_TL26_ProbeLeverR (the four files belong together)', 'dropped': ['carrier_strap', 'carrier_latch'],
                     'newPieces': ['pr_b_knuckle'], 'polygonsEqualToBase': FB[HEAD]['polygonsEqualToBase'], 'cumulative': 'over candidate-b3-g1-core-and-cradle: sleeve, carrier and saddle unchanged; the straps and latch pins moved to SM_TL26_ProbeStrap; hinge knuckles added'}],
        'add': [{'part': q, 'node': q, 'candidate': {'file': 'fbx/%s.fbx' % q, 'sha256': NP[q]['candidate']['sha256'], 'triangles': NP[q]['candidate']['triangles']}, 'slot': 'MI_TL26_Surface', 'uvLayers': ['UVMap', 'UV1'],
                 'parent': 'ship root, identity (Lcl Rotation 0, 0, 180 as every part)', 'authoredPose': 'on the stowed probe head' + (' where batch 02 had the straps and latch pins' if q == STRAP else ', upright on the latch pin'), 'follows': HEAD + ' in every probe pose',
                 'mechanism': {STRAP: 'probe_strap (hinge +Y through x 882.7, z 127.3; 0..-90 deg)', LEVER_F: 'probe_lever_fore (hinge +X through y 245, z 135; 0..-90 deg), then rides on probe_strap', LEVER_R: 'probe_lever_aft (hinge +X through y 260, z 135; 0..-90 deg), then rides on probe_strap'}[q],
                 'rollback': 'remove the asset' + (' (and re-import the batch 03 SM_TL26_Probe_Head, which contains the straps)' if q == STRAP else '')} for q in (STRAP, LEVER_F, LEVER_R)],
        'bindings': {'reissued': 'no difference: node at the ship origin (Lcl Rotation 0, 0, 180), single slot MI_TL26_Surface, UV layers UVMap + UV1', 'new': 'same node convention, same slot, same two UV layers; poses in data/placements.json (4x4 ship-frame transforms on the part as authored)',
                     'slots': {q: 'MI_TL26_Surface' for q in PARTS}, 'textures': 'no new texture or swatch', 'materials': 'no new material; zones graphite / gasket / alloy / rail already in the atlas'},
        'mechanisms': 'staging-p0/data/mechanisms.json unchanged (probe pose table). New in data/placements.json: follow rule (strap and levers ride on SM_TL26_Probe_Head like the cartridge), probe_strap, probe_lever_fore, probe_lever_aft, cartridge_take_off and the named states',
        'collision': 'data/collision-proposal.json is a new revision over candidate-helm-door-b: %d boxes, %d added under exterior (one per fixed element of the rest seat). See data/collision-diff.json.' % (CK['collision']['counts']['total'], len(CK['collision']['added'])),
        'triangles': {'perPart': {**{q: {'base': FB[q]['base']['triangles'], 'candidate': FB[q]['candidate']['triangles']} for q in FB}, **{q: {'base': 0, 'candidate': NP[q]['candidate']['triangles']} for q in NP}}},
        'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
REPL['triangles']['reissuedPartsBase'] = sum(v['base'] for v in REPL['triangles']['perPart'].values()); REPL['triangles']['reissuedAndNewParts'] = sum(v['candidate'] for v in REPL['triangles']['perPart'].values())
REPL['triangles']['delta'] = REPL['triangles']['reissuedAndNewParts'] - REPL['triangles']['reissuedPartsBase']
json.dump(REPL, open(j(BLD, 'data', 'replacement.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['pr_layout.py', 'pr_check.py', 'pr_figs.py', 'pr_package.py', 'prb_split.py', 'prb_check.py', 'prb_figs.py', 'prb_package.py', 'cf_ras.py', 'b2_kit.py', 'k6_fbxio.py', 'r4_build_bl.py', 'runjob_t3.py']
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
S256 = sha(j(PKG, 'SHA256SUMS.txt'))
LO = json.load(open(j(WORK, 'data', 'layout.json'), encoding='utf-8')); PL = json.load(open(j(WORK, 'data', 'placements.json'), encoding='utf-8')); st = CK['study']
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 probe service position: B operator-side unlock and take-off (chosen) as the formal assets: SM_TL26_ProbeMount and SM_TL26_Probe_Head reissued, SM_TL26_ProbeStrap / ProbeLeverF / ProbeLeverR new, mechanism entries, collision boxes', 'author': 'Claude',
     'request': {'userMessage': '2026-12-04: "选 B" after preview-probe-service; the brief asked for the formal piece after the choice (B: the operator side: unlock and take-off)', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': SUMS,
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'editable': 'blend/' + BLEND, 'replacement': 'data/replacement.json',
                 'replace': {'fbx/%s.fbx' % MOUNT: 'replaces staging-p0/fbx/%s.fbx (%s...): %d -> %d triangles; all %d base polygons kept corner for corner, %d added (pr_b_foot, pr_b_riser, pr_b_pad, pr_b_pad_rubber, pr_b_stop), none removed'
                             % (MOUNT, FB[MOUNT]['base']['sha256'][:8], FB[MOUNT]['base']['triangles'], FB[MOUNT]['candidate']['triangles'], FB[MOUNT]['polygonsEqualToBase'], FB[MOUNT]['polygonsAdded']),
                             'fbx/%s.fbx' % HEAD: 'replaces candidate-b3-g1-core-and-cradle/fbx/%s.fbx (%s...): %d -> %d triangles; %d base polygons kept corner for corner, %d (carrier_strap, carrier_latch) moved to SM_TL26_ProbeStrap, %d added (pr_b_knuckle)'
                             % (HEAD, FB[HEAD]['base']['sha256'][:8], FB[HEAD]['base']['triangles'], FB[HEAD]['candidate']['triangles'], FB[HEAD]['polygonsEqualToBase'], FB[HEAD]['polygonsRemoved'], FB[HEAD]['polygonsAdded'])},
                 'add': {'fbx/%s.fbx' % q: '%d triangles, node %s, slot MI_TL26_Surface, UV layers UVMap + UV1, authored on the stowed head, rides on SM_TL26_Probe_Head' % (NP[q]['candidate']['triangles'], q) for q in NP},
                 'collision': {'proposal': 'data/collision-proposal.json', 'diff': 'data/collision-diff.json', 'summary': '%d -> %d boxes: one box per fixed element of the rest seat (foot, riser, pad with rubber top, stop) under exterior; the foot box is let into probe_beam by design; straps and levers without box'
                               % (CK['collision']['baseCounts']['total'], CK['collision']['counts']['total'])}, 'figures': ['views/' + f for f in FIGS]},
     'fixedAndMoving': {'fixedWithShip': ['SM_TL26_ProbeMount: beam, brace, pedestal (existing) + pr_b_foot, pr_b_riser, pr_b_pad, pr_b_pad_rubber, pr_b_stop'],
                        'ridesOnTheHead': ['SM_TL26_Probe_Head: carrier_saddle, carrier, wrist_sleeve_rnd (existing) + pr_b_knuckle', 'SM_TL26_ProbeStrap: carrier_strap, carrier_latch, carrier_strap_inner, carrier_strap_cap, carrier_strap_barrel: hinge probe_strap',
                                           'SM_TL26_ProbeLeverF / R: pr_b_lever_boss, pr_b_lever: hinges probe_lever_fore / aft on the latch pins, then with the straps'],
                        'ridesOnTheForearm': ['wrist pin and wrist_pin_grip (existing, SM_TL26_Probe_Fore): the whole head detaches there'], 'comesOff': ['SM_TL26_SampleCartridge with SM_TL26_CoreCarrier inside: -X out of the half-round saddle cut towards the player, then up (cartridge_take_off)']},
     'placements': PL, 'layout': {k: LO[k] for k in LO if k != 'base'},
     'cameras': [{k: s_[k] for k in ('name', 'kind', 'eye', 'target', 'hfov', 'state', 'xf', 'people', 'exposure', 'tags', 'note') if k in s_} for s_ in json.load(open(j(WORK, 'prb_shots.json'), encoding='utf-8'))['shots']],
     'checks': {'study': st, 'fbx': {q: {k: v for k, v in FB[q].items() if k != 'metaEqual'} for q in FB}, 'newParts': {q: {k: v for k, v in NP[q].items() if k != 'metaEqualToHeadBase'} for q in NP}, 'collision': CK['collision'], 'exported': CK['exported'], 'frameCompare': CK['frameCompare']},
     'knownLimits': ['no LOD', 'the levers, knuckles, barrels and rubber pad are readable sizes without thread or chamfer', 'the straps still rub the saddle block by 0 to 0.2 cm while swinging (the hoop end is 0.1 inside the block face; the barrel turns in place)',
                     'the taken-off cartridge pose is a held pose inside the body proxy, not a clearance pose', 'the strap latch itself (how the pin holds the hoop) is not modelled beyond the pin and the cam lever'],
     'engineering': ['import fbx/SM_TL26_ProbeMount.fbx over staging-p0 (%s...) and fbx/SM_TL26_Probe_Head.fbx over candidate-b3-g1-core-and-cradle (%s...); add SM_TL26_ProbeStrap, SM_TL26_ProbeLeverF, SM_TL26_ProbeLeverR (same node, slot and UV convention; no new texture or material)' % (FB[MOUNT]['base']['sha256'][:8], FB[HEAD]['base']['sha256'][:8]),
                     'the four head-side files belong together: the batch 03 head still contains the straps; do not mix it with the new strap part',
                     'mechanisms: data/placements.json (probe_strap, probe_lever_fore, probe_lever_aft, cartridge_take_off; order levers -> straps -> cartridge; all three new parts follow SM_TL26_Probe_Head in every probe pose like the cartridge)',
                     'collision: data/collision-proposal.json (245 boxes) replaces the candidate-helm-door-b proposal; data/collision-diff.json lists the four added boxes',
                     'suggested native check: a Shipping capture from B2_01_service_reach (838, 224, 156) -> (884, 249, 134), hfov 62, service door open, at 720p; then the probe sequence stowed -> deliver with the straps clamped',
                     'rollback: staging-p0/fbx/SM_TL26_ProbeMount.fbx, candidate-b3-g1-core-and-cradle/fbx/SM_TL26_Probe_Head.fbx, remove the three new assets, keep the candidate-helm-door-b collision proposal']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float); print('PRB_PACKAGE_OK', S256, len(rows) + 1)
