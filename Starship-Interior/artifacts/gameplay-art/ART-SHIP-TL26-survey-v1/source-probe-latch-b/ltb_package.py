# TL26 probe strap latch B (pressure hook), formal (Claude): freeze the candidate once (<name>.building -> SHA256SUMS -> rename, retried on a transient lock): fbx/ (4 parts), blend/,
# views/ (one sheet) + views/raw/ (5 formal frames, the study's 4 B frames compared), data/ (check, study rules on the formal build, split, build report, pieces, placements,
# collision diff, replacement, layout, shots, render report), source/ and README.md; writes the sibling source directory and the handoff.
# Usage: python -B ltb_package.py <scratch dir (tl26b5)> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO, README = 'candidate-probe-latch-b', 'source-probe-latch-b', 'handoff-probe-latch-b.json', 'README-probe-latch-b.md'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
PRE = j(ART, 'preview-probe-latch'); BLEND = 'TL26_probe_latch_b.blend'
HEAD, STRAP, MOUNT, CART, CARR = 'SM_TL26_Probe_Head', 'SM_TL26_ProbeStrap', 'SM_TL26_ProbeMount', 'SM_TL26_SampleCartridge', 'SM_TL26_CoreCarrier'; HOOK_F, HOOK_R = 'SM_TL26_ProbeHookF', 'SM_TL26_ProbeHookR'
LEVER_F, LEVER_R = 'SM_TL26_ProbeLeverF', 'SM_TL26_ProbeLeverR'; PARTS = [HEAD, STRAP, HOOK_F, HOOK_R]
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen candidate, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'blend', 'views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SUMS = {}
for nm, pre in (('preview-probe-latch', '78dcb5da'), ('candidate-probe-service-b', 'c6816b79'), ('staging-p0', '36c185a0')):
    P = j(ART, nm); s = sha(j(P, 'SHA256SUMS.txt')); SUMS[nm] = s; assert s.startswith(pre), (nm, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, (nm, bad)
CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
for q in PARTS:
    p = j(WORK, 'fbx', q + '.fbx'); want = CK['fbx'][q]['candidate']['sha256'] if q in CK['fbx'] else CK['newParts'][q]['candidate']['sha256']; assert sha(p) == want, q; shutil.copy2(p, j(BLD, 'fbx', q + '.fbx'))
assert sorted(os.listdir(j(WORK, 'blend'))) == [BLEND]; shutil.copy2(j(WORK, 'blend', BLEND), j(BLD, 'blend', BLEND))
RAW = sorted(['M1_reach_look_cand.png', 'M1_lock_grey_cand.png', 'M1_rel_grey_cand.png', 'M1_open_grey_cand.png', 'M1_obl_grey_cand.png'])
assert sorted(f for f in os.listdir(j(WORK, 'views', 'raw')) if f.endswith('.png')) == RAW, sorted(os.listdir(j(WORK, 'views', 'raw')))
for f in RAW: shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
PRAW = ['M1_reachB_look_B.png', 'M1_lockB_grey_B.png', 'M1_relB_grey_B.png', 'M1_openB_grey_B.png']          # the study's B frames compared in data/check.json (same cameras, script, samples)
for f in PRAW: shutil.copy2(j(PRE, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['LTB_formal.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('check.json', 'check-study-rules.json', 'split.json', 'build-report.json', 'pieces.npz', 'placements.json', 'collision-diff.json', 'layout.json'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(WORK, 'ltb_shots.json'), j(BLD, 'data', 'ltb_shots.json'))
REN = [r for r in json.load(open(j(WORK, 'views', 'raw', 'render-report-cand.json'), encoding='utf-8'))['renders'] if r['file'] in RAW]; assert sorted(r['file'] for r in REN) == RAW
PR = [r for r in json.load(open(j(PRE, 'views', 'raw', 'render-report.json'), encoding='utf-8'))['renders'] if r['file'] in PRAW]; assert sorted(r['file'] for r in PR) == sorted(PRAW), [r['file'] for r in PR]
for r in PR: r['source'] = 'preview-probe-latch/views/raw/' + r['file'] + ' (copied; sha256 ' + sha(j(PRE, 'views', 'raw', r['file'])) + ')'
json.dump({'renders': REN + PR, 'note': 'r4_build_bl.py render mode, prefix M1_; cand = data/pieces.npz (the formal scene: candidate-probe-service-b without carrier_latch and the lever parts, plus the chosen B latch pieces under the formal part names). '
           'look = material preview with the Xiyuan swatches, grey = one clay material with the hook parts tinted. Poses from data/placements.json states stowed_clamped / hooks_laid / straps_open / taken_off; obl draws a person capsule at the '
           'standing point. The study B frames are copied for the frame compare in data/check.json. Blender Cycles CPU, 64 samples, AgX, P0 preview lights, 1280 x 720, exposure 0; author renders, not client captures.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
# replacement table (engineering), from the checks
FB, NP, SP, RM = CK['fbx'], CK['newParts'], CK['split'], CK['removedParts']
REPL = {'schema': 'tl26-replacement/3', 'task': 'TL-26 probe strap latch B (pressure hook), formal', 'bases': {k: {'package': REL + k, 'sha256sums': v} for k, v in SUMS.items()},
        'replace': [{'part': HEAD, 'node': HEAD, 'candidate': {'file': 'fbx/%s.fbx' % HEAD, 'sha256': FB[HEAD]['candidate']['sha256'], 'triangles': FB[HEAD]['candidate']['triangles']},
                     'base': {'file': 'candidate-probe-service-b/fbx/%s.fbx' % HEAD, 'sha256': FB[HEAD]['base']['sha256'], 'polygons': FB[HEAD]['base']['polygons'], 'triangles': FB[HEAD]['base']['triangles']}, 'inheritsFrom': 'candidate-probe-service-b',
                     'rollback': 'import the base file again under the same asset name, with the base SM_TL26_ProbeStrap and SM_TL26_ProbeLeverF / R (the files belong together)', 'dropped': [],
                     'newPieces': ['lt_b_lug', 'lt_b_stop'], 'polygonsEqualToBase': FB[HEAD]['polygonsEqualToBase'], 'cumulative': 'over candidate-probe-service-b: sleeve, carrier, saddle and knuckles unchanged; the two U-brackets (plates with hole, stop tab) added on the saddle block top'},
                    {'part': STRAP, 'node': STRAP, 'candidate': {'file': 'fbx/%s.fbx' % STRAP, 'sha256': FB[STRAP]['candidate']['sha256'], 'triangles': FB[STRAP]['candidate']['triangles']},
                     'base': {'file': 'candidate-probe-service-b/fbx/%s.fbx' % STRAP, 'sha256': FB[STRAP]['base']['sha256'], 'polygons': FB[STRAP]['base']['polygons'], 'triangles': FB[STRAP]['base']['triangles']}, 'inheritsFrom': 'candidate-probe-service-b',
                     'rollback': 'as SM_TL26_Probe_Head', 'dropped': ['carrier_latch'], 'newPieces': ['lt_b_ear'], 'polygonsEqualToBase': FB[STRAP]['polygonsEqualToBase'],
                     'cumulative': 'over candidate-probe-service-b: hoops, inner strips, caps and barrels unchanged; the mid-height latch pin removed (it held nothing); an ear on each hoop top added'}],
        'add': [{'part': q, 'node': q, 'candidate': {'file': 'fbx/%s.fbx' % q, 'sha256': NP[q]['candidate']['sha256'], 'triangles': NP[q]['candidate']['triangles']}, 'slot': 'MI_TL26_Surface', 'uvLayers': ['UVMap', 'UV1'],
                 'parent': 'ship root, identity (Lcl Rotation 0, 0, 180 as every part)', 'authoredPose': 'locked: on its bracket on the saddle block top, nose on the strap ear, handle upright against the stop tab', 'follows': HEAD + ' in every probe pose',
                 'mechanism': {HOOK_F: 'probe_hook_fore (hinge +Y through x 884.5, y 244, z 144.4; 0..+60 deg, handle towards the bow); rides on the head, not on the strap', HOOK_R: 'probe_hook_aft (hinge +Y through x 884.5, y 259, z 144.4; 0..+60 deg); rides on the head, not on the strap'}[q],
                 'boundsUECm': NP[q]['boundsUECm'], 'rollback': 'remove the asset'} for q in (HOOK_F, HOOK_R)],
        'remove': [{'part': q, 'base': RM[q]['base'], 'sha256': RM[q]['sha256'], 'triangles': RM[q]['triangles'], 'why': SP['removedParts'][q]['why'], 'mechanismsDropped': {LEVER_F: 'probe_lever_fore', LEVER_R: 'probe_lever_aft'}[q]} for q in (LEVER_F, LEVER_R)],
        'unchanged': [{'part': MOUNT, 'file': 'candidate-probe-service-b/fbx/%s.fbx' % MOUNT, 'note': 'rest seat unchanged, not reissued'}],
        'bindings': {'reissued': 'no difference: node at the ship origin (Lcl Rotation 0, 0, 180), single slot MI_TL26_Surface, UV layers UVMap + UV1', 'new': 'same node convention, same slot, same two UV layers; poses in data/placements.json (4x4 ship-frame transforms on the part as authored)',
                     'slots': {q: 'MI_TL26_Surface' for q in PARTS}, 'textures': 'no new texture or swatch', 'materials': 'no new material; zones graphite (brackets, stops) / alloy (ears, hook bodies) / rail (handles, paddles) already in the atlas'},
        'mechanisms': 'staging-p0/data/mechanisms.json unchanged (probe pose table). data/placements.json replaces the candidate-probe-service-b table: probe_hook_fore / probe_hook_aft (new, before probe_strap) replace probe_lever_fore / probe_lever_aft; probe_strap and cartridge_take_off unchanged; order hooks -> straps -> cartridge',
        'collision': 'unchanged: candidate-probe-service-b/data/collision-proposal.json (245 boxes) stands; data/collision-diff.json lists the new pieces (all ride on the head, no box). The removed levers had no box.',
        'triangles': {'perPart': {**{q: {'base': FB[q]['base']['triangles'], 'candidate': FB[q]['candidate']['triangles']} for q in FB}, **{q: {'base': 0, 'candidate': NP[q]['candidate']['triangles']} for q in (HOOK_F, HOOK_R)}, **{q: {'base': RM[q]['triangles'], 'candidate': 0} for q in RM}}},
        'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
REPL['triangles']['reissuedAndRemovedPartsBase'] = sum(v['base'] for v in REPL['triangles']['perPart'].values()); REPL['triangles']['reissuedAndNewParts'] = sum(v['candidate'] for v in REPL['triangles']['perPart'].values())
REPL['triangles']['delta'] = REPL['triangles']['reissuedAndNewParts'] - REPL['triangles']['reissuedAndRemovedPartsBase']
json.dump(REPL, open(j(BLD, 'data', 'replacement.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['lt_layout.py', 'lt_check.py', 'ltb_split.py', 'ltb_check.py', 'ltb_figs.py', 'ltb_package.py', 'b2_kit.py', 'k6_fbxio.py', 'r4_build_bl.py', 'runjob_t3.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
shutil.copy2(j(WORK, 'run_ltb.ps1'), j(BLD, 'source', 'run_ltb.ps1')); shutil.copy2(j(WORK, 'run_ltb.ps1'), j(SRCD, 'run_ltb.ps1'))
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
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 probe strap latch: B pressure hook (chosen in preview-probe-latch) as the formal assets: SM_TL26_Probe_Head and SM_TL26_ProbeStrap reissued, SM_TL26_ProbeHookF / R new, SM_TL26_ProbeLeverF / R removed, mechanism entries', 'author': 'Claude',
     'request': {'userMessage': '2026-12-04: "选 B 压钩" after preview-probe-latch; the study brief asked for the formal piece after the choice', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': SUMS,
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'editable': 'blend/' + BLEND, 'replacement': 'data/replacement.json',
                 'replace': {'fbx/%s.fbx' % HEAD: 'replaces candidate-probe-service-b/fbx/%s.fbx (%s...): %d -> %d triangles; all %d base polygons kept corner for corner, %d added (lt_b_lug, lt_b_stop), none removed'
                             % (HEAD, FB[HEAD]['base']['sha256'][:8], FB[HEAD]['base']['triangles'], FB[HEAD]['candidate']['triangles'], FB[HEAD]['polygonsEqualToBase'], FB[HEAD]['polygonsAdded']),
                             'fbx/%s.fbx' % STRAP: 'replaces candidate-probe-service-b/fbx/%s.fbx (%s...): %d -> %d triangles; %d base polygons kept corner for corner, %d removed (carrier_latch, matched by position), %d added (lt_b_ear)'
                             % (STRAP, FB[STRAP]['base']['sha256'][:8], FB[STRAP]['base']['triangles'], FB[STRAP]['candidate']['triangles'], FB[STRAP]['polygonsEqualToBase'], FB[STRAP]['polygonsRemoved'], FB[STRAP]['polygonsAdded'])},
                 'add': {'fbx/%s.fbx' % q: '%d triangles, node %s, slot MI_TL26_Surface, UV layers UVMap + UV1, authored locked on its bracket, rides on SM_TL26_Probe_Head' % (NP[q]['candidate']['triangles'], q) for q in (HOOK_F, HOOK_R)},
                 'remove': {q: 'remove the asset (candidate-probe-service-b/fbx/%s.fbx, %s...); its mechanism entry goes with it' % (q, RM[q]['sha256'][:8]) for q in RM},
                 'collision': {'proposal': 'candidate-probe-service-b/data/collision-proposal.json (unchanged, 245 boxes)', 'diff': 'data/collision-diff.json', 'summary': 'no change: brackets, ears and hooks ride on the head and are graphics'}, 'figures': ['views/' + f for f in FIGS]},
     'fixedAndMoving': {'fixedWithShip': ['SM_TL26_ProbeMount (unchanged): beam, brace, pedestal, rest seat'],
                        'ridesOnTheHead': ['SM_TL26_Probe_Head: carrier_saddle, carrier, wrist_sleeve_rnd, pr_b_knuckle (existing) + lt_b_lug (two U-brackets), lt_b_stop', 'SM_TL26_ProbeStrap: carrier_strap, carrier_strap_inner, carrier_strap_cap, carrier_strap_barrel (existing) + lt_b_ear: hinge probe_strap',
                                           'SM_TL26_ProbeHookF / R: lt_b_axle, lt_b_hub, lt_b_riser, lt_b_bridge, lt_b_nose, lt_b_handle, lt_b_paddle: hinges probe_hook_fore / aft on the brackets (they stay on the head when the straps swing)'],
                        'ridesOnTheForearm': ['wrist pin and wrist_pin_grip (existing, SM_TL26_Probe_Fore): the whole head detaches there'], 'comesOff': ['SM_TL26_SampleCartridge with SM_TL26_CoreCarrier inside: -X out of the half-round saddle cut towards the player, then up (cartridge_take_off)']},
     'placements': PL, 'layout': {k: LO[k] for k in LO if k != 'base'},
     'cameras': [{k: s_[k] for k in ('name', 'kind', 'eye', 'target', 'hfov', 'state', 'xf', 'people', 'exposure', 'tags', 'note') if k in s_} for s_ in json.load(open(j(WORK, 'ltb_shots.json'), encoding='utf-8'))['shots']],
     'checks': {'study': st, 'fbx': {q: {k: v for k, v in FB[q].items() if k != 'metaEqual'} for q in FB}, 'newParts': {q: ({k: v for k, v in NP[q].items() if k != 'metaEqualToHeadBase'} if isinstance(NP[q], dict) and 'candidate' in NP[q] else NP[q]) for q in NP},
                'collision': CK['collision'], 'exported': CK['exported'], 'frameCompare': CK['frameCompare'], 'removedParts': RM},
     'knownLimits': ['no LOD', 'the hooks, brackets and ears are readable sizes without chamfer; the axle is a 12-gon in a 12-gon hole (0.1 radial)', 'the straps still rub the saddle block by 0 to 0.2 cm while swinging (as candidate-probe-service-b)',
                     'the taken-off cartridge pose is a held pose inside the body proxy, not a clearance pose', 'the handle lies towards the bow over the saddle block, not towards the player (a handle laid towards the player would end in the sampler rod lift path)'],
     'engineering': ['import fbx/SM_TL26_Probe_Head.fbx and fbx/SM_TL26_ProbeStrap.fbx over candidate-probe-service-b (%s... / %s...); add SM_TL26_ProbeHookF, SM_TL26_ProbeHookR (same node, slot and UV convention; no new texture or material); remove SM_TL26_ProbeLeverF, SM_TL26_ProbeLeverR'
                     % (FB[HEAD]['base']['sha256'][:8], FB[STRAP]['base']['sha256'][:8]),
                     'the four files belong together with the unchanged candidate-probe-service-b SM_TL26_ProbeMount: do not mix the old strap (with its mid-height pin) or the old levers with the new hooks',
                     'mechanisms: data/placements.json (probe_hook_fore, probe_hook_aft, probe_strap, cartridge_take_off; order hooks -> straps -> cartridge; the strap and the hooks follow SM_TL26_Probe_Head in every probe pose like the cartridge; the hooks ride on the head, not on the strap)',
                     'collision: no change (candidate-probe-service-b proposal, 245 boxes)',
                     'suggested native check: a Shipping capture from B2_01_service_reach (838, 224, 156) -> (884, 249, 134), hfov 62, service door open, at 720p; then hooks laid -> straps open -> cartridge off, and back to clamped',
                     'rollback: candidate-probe-service-b fbx/SM_TL26_Probe_Head.fbx + fbx/SM_TL26_ProbeStrap.fbx + fbx/SM_TL26_ProbeLeverF.fbx + fbx/SM_TL26_ProbeLeverR.fbx and its placements.json; remove the two hook assets']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float); print('LTB_PACKAGE_OK', S256, len(rows) + 1)
