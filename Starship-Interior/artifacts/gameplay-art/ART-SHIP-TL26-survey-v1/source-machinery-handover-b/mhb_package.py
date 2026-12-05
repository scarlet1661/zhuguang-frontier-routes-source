# TL26 machinery-room pump-group handover B (low service cart), formal (Claude): freeze the candidate once (<name>.building -> SHA256SUMS -> rename, retried on a transient lock):
# fbx/ (7 parts), blend/, views/ (one sheet) + views/raw/ (5 formal frames, the study's 5 B frames compared + its now frame), data/ (check, study rules rerun, states check, split,
# build report, pieces, placements, collision proposal + diff, replacement, layout, shots, render report), source/ and README.md; writes the sibling source directory and the handoff.
# Usage: python -B mhb_package.py <scratch dir (tl26b5)> <work dir (wMHB)>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO, README = 'candidate-machinery-handover-b', 'source-machinery-handover-b', 'handoff-machinery-handover-b.json', 'README-machinery-handover-b.md'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
PRE = j(ART, 'preview-machinery-handover'); BLEND = 'TL26_machinery_handover_b.blend'
IC = 'SM_TL26_Interior_Crew'; NEWP = ['SM_TL26_ServiceCart', 'SM_TL26_CartLatch', 'SM_TL26_CartLiftStrips', 'SM_TL26_CartLiftShaftF', 'SM_TL26_CartLiftShaftR', 'SM_TL26_CartLiftLink']; PARTS = [IC] + NEWP
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen candidate, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'blend', 'views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SUMS = {}
for nm, pre in (('preview-machinery-handover', '8ebbea0a'), ('candidate-machinery-starboard-b', 'abe48add'), ('candidate-machinery-module-b', '8a25ea0c'), ('staging-p0', '36c185a0')):
    P = j(ART, nm); s = sha(j(P, 'SHA256SUMS.txt')); SUMS[nm] = s; assert s.startswith(pre), (nm, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, (nm, bad)
CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
for q in PARTS:
    p = j(WORK, 'fbx', q + '.fbx'); want = CK['fbx'][q]['candidate']['sha256'] if q in CK['fbx'] else CK['newParts'][q]['candidate']['sha256']; assert sha(p) == want, q; shutil.copy2(p, j(BLD, 'fbx', q + '.fbx'))
assert sorted(os.listdir(j(WORK, 'fbx'))) == sorted(q + '.fbx' for q in PARTS) and sorted(os.listdir(j(WORK, 'blend'))) == [BLEND]; shutil.copy2(j(WORK, 'blend', BLEND), j(BLD, 'blend', BLEND))
RAW = sorted(['M1_door_parked_look_cand.png', 'M1_door_seated_look_cand.png', 'M1_aisle_seated_look_cand.png', 'M1_door_landed_look_cand.png', 'M1_side_lifted_grey_cand.png'])
assert sorted(f for f in os.listdir(j(WORK, 'views', 'raw')) if f.endswith('.png')) == RAW, sorted(os.listdir(j(WORK, 'views', 'raw')))
for f in RAW: assert hashlib.md5(open(j(WORK, 'views', 'raw', f), 'rb').read()).hexdigest() in [v['md5Formal'] for v in CK['frameCompare'].values()], f; shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
PRAW = ['M1_door_b_parked_look_B.png', 'M1_door_b_look_B.png', 'M1_aisle_b_look_B.png', 'M1_door_b_landed_look_B.png', 'M1_side_b_grey_B.png', 'M1_door_now_look_now.png']   # study frames: B compared in data/check.json, now in the sheet
for f in PRAW: shutil.copy2(j(PRE, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['MHB_formal.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('check.json', 'states-check.json', 'split.json', 'build-report.json', 'pieces.npz', 'placements.json', 'collision-proposal.json', 'collision-diff.json', 'layout.json'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(WORK, 'study', 'data', 'check.json'), j(BLD, 'data', 'check-study-rules.json')); shutil.copy2(j(WORK, 'mhb_shots.json'), j(BLD, 'data', 'mhb_shots.json'))
REN = [r for r in json.load(open(j(WORK, 'views', 'raw', 'render-report-cand.json'), encoding='utf-8'))['renders'] if r['file'] in RAW]; assert sorted(r['file'] for r in REN) == RAW, [r['file'] for r in REN]
PR = [r for r in json.load(open(j(PRE, 'views', 'raw', 'render-report.json'), encoding='utf-8'))['renders'] if r['file'] in PRAW]; assert sorted(r['file'] for r in PR) == sorted(PRAW), [r['file'] for r in PR]
for r in PR: r['source'] = 'preview-machinery-handover/views/raw/' + r['file'] + ' (copied; sha256 ' + sha(j(PRE, 'views', 'raw', r['file'])) + ')'
json.dump({'renders': REN + PR, 'note': 'r4_build_bl.py render mode, prefix M1_; cand = data/pieces.npz (the formal scene: candidate-machinery-starboard-b assembly + the chosen B pieces under the formal part names, the cart group authored parked on the end-wall dock). '
           'door_parked shows the scene as authored; the other frames are posed with the placements states cart_seated / cart_landed / cart_lifted (data/placements.json). Material preview with the Xiyuan swatches; the grey frame is one clay grey with the lift parts in the person orange. '
           'The study B frames are copied for the frame compare in data/check.json, the study now frame for the sheet. Blender Cycles CPU, 64 samples, AgX, P0 preview lights, 1280 x 720, exposure 0, machinery door open (door_machinery t1); author renders, not client captures.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
FB, NP, SP, CD = CK['fbx'], CK['newParts'], CK['split'], CK['collision']; fb = FB[IC]; PL = json.load(open(j(WORK, 'data', 'placements.json'), encoding='utf-8')); LO = json.load(open(j(WORK, 'data', 'layout.json'), encoding='utf-8'))
MECHOF = {'SM_TL26_ServiceCart': 'service_cart (dock: t0 parked on the end wall = authored, t1 docked at the bay; free rolling in between)', 'SM_TL26_CartLatch': 'cart_latch (hinge 0..-12 deg, pedal releases); rides on the cart',
          'SM_TL26_CartLiftStrips': 'cart_lift_strips (translate +3.0 Z); rides on the cart, driven by cart_lift_shaft_f', 'SM_TL26_CartLiftShaftF': 'cart_lift_shaft_f (hinge 0..-90 deg, the lever); rides on the cart, drives the rear shaft, link and strips',
          'SM_TL26_CartLiftShaftR': 'cart_lift_shaft_r (hinge 0..-90 deg); rides on the cart', 'SM_TL26_CartLiftLink': 'cart_lift_link (arc with the cranks); rides on the cart'}
REPL = {'schema': 'tl26-replacement/3', 'task': 'TL-26 machinery-room pump-group handover B (low service cart with a bay dock and an end-wall parking dock), formal', 'bases': {k: {'package': REL + k, 'sha256sums': v} for k, v in SUMS.items()},
        'replace': [{'part': IC, 'node': IC, 'candidate': {'file': 'fbx/%s.fbx' % IC, 'sha256': fb['candidate']['sha256'], 'triangles': fb['candidate']['triangles']},
                     'base': {'file': 'candidate-machinery-starboard-b/fbx/%s.fbx' % IC, 'sha256': fb['base']['sha256'], 'polygons': fb['base']['polygons'], 'triangles': fb['base']['triangles']}, 'inheritsFrom': 'candidate-machinery-starboard-b',
                     'rollback': 'import the base file again under the same asset name and remove the six cart assets (the files belong together)', 'dropped': [],
                     'newPieces': fb['newPieces'], 'polygonsEqualToBase': fb['polygonsEqualToBase'],
                     'cumulative': 'over candidate-machinery-starboard-b: every polygon kept corner for corner (port service bay, module seat, starboard isolation niche included); adds the bay dock (two cone sockets + keeper bar on the cabinet face under the sill) and the parking dock (the same on the end wall)'}],
        'add': [{'part': q, 'node': q, 'candidate': {'file': 'fbx/%s.fbx' % q, 'sha256': NP[q]['candidate']['sha256'], 'triangles': NP[q]['candidate']['triangles']}, 'slot': 'MI_TL26_Surface', 'uvLayers': ['UVMap', 'UV1'],
                 'parent': 'ship root, identity (Lcl Rotation 0, 0, 180 as every part)', 'authoredPose': 'rest: the cart parked and latched on the end-wall dock, lift lowered', 'follows': 'nothing' if q == NEWP[0] else NEWP[0],
                 'mechanism': MECHOF[q], 'boundsUECm': NP[q]['boundsUECm'], 'rollback': 'remove the asset'} for q in NEWP],
        'remove': [], 'unchanged': [{'part': 'SM_TL26_ServiceModule / ServiceHookL / ServiceHookR', 'note': 'geometry unchanged (candidate-machinery-module-b); new mechanism service_module_handover and states on the cart in data/placements.json'},
                                    {'part': 'SM_TL26_IsoHandle', 'note': 'unchanged (candidate-machinery-starboard-b)'}, {'part': 'SM_TL26_DoorMachinery', 'note': 'unchanged'}],
        'bindings': {'reissued': 'no difference: node at the ship origin (Lcl Rotation 0, 0, 180), single slot MI_TL26_Surface, UV layers UVMap + UV1', 'new': 'same node convention, same slot, same two UV layers; poses in data/placements.json (4x4 ship-frame transforms on the parts as authored)',
                     'slots': {q: 'MI_TL26_Surface' for q in PARTS}, 'textures': 'no new texture or swatch', 'materials': 'no new material; zones alloy / enamel_dark / gasket / rail already in the atlas', 'newZonesNotOnInteriorCrewBase': fb['newZonesNotOnBasePart']},
        'mechanisms': 'staging-p0/data/mechanisms.json unchanged. data/placements.json carries the starboard-b entries (service_hook_l / r, service_module, iso_handle) and adds service_cart, cart_latch, cart_lift_shaft_f, cart_lift_shaft_r, cart_lift_link, cart_lift_strips, service_module_handover; '
                      'states cart_docked / cart_stop / cart_lifted / cart_out / cart_seated / cart_rolled / cart_landed; alias cart_parked = latched',
        'collision': 'data/collision-proposal.json replaces the candidate-machinery-starboard-b proposal (%d -> %d boxes): no fixed box added; 15 moving boxes on the cart (t0 parked / t1 docked); the 8 module boxes get handover.seated / handover.landed. data/collision-diff.json lists the change and the graphics without box.' % (CD['baseCounts']['total'], CD['counts']['total']),
        'triangles': {'perPart': {**{IC: {'base': fb['base']['triangles'], 'candidate': fb['candidate']['triangles']}}, **{q: {'base': 0, 'candidate': NP[q]['candidate']['triangles']} for q in NEWP}}},
        'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
REPL['triangles']['reissuedPartsBase'] = sum(v['base'] for v in REPL['triangles']['perPart'].values()); REPL['triangles']['reissuedAndNewParts'] = sum(v['candidate'] for v in REPL['triangles']['perPart'].values())
REPL['triangles']['delta'] = REPL['triangles']['reissuedAndNewParts'] - REPL['triangles']['reissuedPartsBase']; assert REPL['triangles']['delta'] == 1500
json.dump(REPL, open(j(BLD, 'data', 'replacement.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['mh_layout.py', 'mh_check.py', 'mhb_split.py', 'mhb_states.py', 'mhb_check.py', 'mhb_figs.py', 'mhb_package.py', 'b2_kit.py', 'cf_ras.py', 'k6_fbxio.py', 'r4_build_bl.py', 'runjob_t3.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for f in ('run_mhb.ps1', 'run_mhb2.ps1'): shutil.copy2(j(WORK, f), j(BLD, 'source', f)); shutil.copy2(j(WORK, f), j(SRCD, f))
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
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 machinery-room pump-group handover from the rail stop to removed-for-service: B low service cart (chosen in preview-machinery-handover) as the formal assets: SM_TL26_Interior_Crew reissued (bay dock + end-wall parking dock), six new cart parts, seven mechanisms, collision proposal', 'author': 'Claude',
     'request': {'userMessage': '2026-12-05: "选 B 检修车" after preview-machinery-handover; the study brief asked for the formal piece after the choice', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': SUMS,
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'editable': 'blend/' + BLEND, 'replacement': 'data/replacement.json',
                 'replace': {'fbx/%s.fbx' % IC: 'replaces candidate-machinery-starboard-b/fbx/%s.fbx (%s...): %d -> %d triangles; %d base polygons kept corner for corner, none removed, %d added (bay dock + parking dock)'
                             % (IC, fb['base']['sha256'][:8], fb['base']['triangles'], fb['candidate']['triangles'], fb['polygonsEqualToBase'], fb['polygonsAdded'])},
                 'add': {'fbx/%s.fbx' % q: '%d triangles, node %s, slot MI_TL26_Surface, UV layers UVMap + UV1, authored parked on the end-wall dock; %s' % (NP[q]['candidate']['triangles'], q, MECHOF[q]) for q in NEWP},
                 'collision': {'proposal': 'data/collision-proposal.json (%d boxes, over candidate-machinery-starboard-b %d)' % (CD['counts']['total'], CD['baseCounts']['total']), 'diff': 'data/collision-diff.json',
                               'summary': '15 moving boxes on the cart, one per element (t0 parked / t1 docked); module boxes get handover.seated / handover.landed; docks, cones, latch, pedal, lever, shafts, cams, link graphics'},
                 'figures': ['views/' + f for f in FIGS]},
     'fixedAndMoving': {'fixedWithShip': ['SM_TL26_Interior_Crew: two cone sockets + keeper bar and lugs on the port cabinet face under the sill (bay dock); the same on the end wall (parking dock)'],
                        'moving': ['SM_TL26_ServiceCart: frame on four castors, rolls between the two docks (service_cart t0 / t1)', 'SM_TL26_CartLatch: see-saw latch with pedal (cart_latch)', 'SM_TL26_CartLiftShaftF / R, CartLiftLink, CartLiftStrips: the cam lift (lever 0..-90 deg raises the strips 3.0)',
                                   'SM_TL26_ServiceModule + hooks: from the stop on to the cart (service_module_handover), then with the cart'], 'comesOff': ['the service module, on the cart: wheeled to the end-wall dock (state cart_landed) or out through the door (loaded width 47.2 < door 90)']},
     'placements': PL, 'layout': {k: LO[k] for k in LO if k != 'base'},
     'cameras': [{k: s_[k] for k in ('name', 'kind', 'eye', 'target', 'hfov', 'state', 'xf', 'tint', 'exposure', 'tags', 'note') if k in s_} for s_ in json.load(open(j(WORK, 'mhb_shots.json'), encoding='utf-8'))['shots']],
     'checks': {'study': st, 'fbx': {k: v for k, v in fb.items() if k != 'metaEqual'}, 'newParts': {q: ({k: v for k, v in NP[q].items() if k != 'metaEqualToInteriorCrewBase'} if isinstance(NP[q], dict) and 'candidate' in NP[q] else NP[q]) for q in NP},
                'collision': CD, 'exported': CK['exported'], 'frameCompare': CK['frameCompare']},
     'openDecisions': ['module mass (the centroid is an equal-density volume estimate; the P0 source defines none)', 'hold-down strap for the module on the cart (the lugs hold fore and aft only)', 'push handle on the cart', 'wheel brakes / swivel castors'],
     'knownLimits': ['no LOD', 'preview-level primitives: boxes and faceted cylinders, no labels', 'the castors are part of the cart mesh: they do not spin or swivel', 'the route between the two docks is not authored as a path (free rolling); cart_rolled is one frame 30 cm off the bay dock',
                     'the sockets and keeper lugs are let 0.1 cm into the cabinet face / end wall; the cam shafts pass through the beam walls and the latch pin through the latch arm as bearings',
                     'first grab of the module handle is 78 cm from the standing capsule (59 with the shins against the cart); turning the loaded cart leaves 5.2 cm each side', 'the lowered lever stands about 10 cm outside the lever-side beam and has no collision box',
                     'the room is lit by the P0 preview point light only (no client light fit)'],
     'engineering': ['import fbx/SM_TL26_Interior_Crew.fbx over candidate-machinery-starboard-b (%s...); add the six cart parts (same node, slot and UV convention; no new texture or material)' % fb['base']['sha256'][:8],
                     'the seven files belong together: the docks only make sense with the cart',
                     'mechanisms: data/placements.json (seven entries added; matrices are ship-frame 4x4 on the parts as authored = cart parked; a riding part takes cart transform x its own motion)',
                     'order: service_cart t1 (dock and latch at the bay) BEFORE service_module t1: at the stop the centroid is only 2 cm inside the rear wheel line',
                     'collision: data/collision-proposal.json replaces the candidate-machinery-starboard-b proposal; data/collision-diff.json lists the added moving boxes, the handover poses of the module boxes and the graphics without box',
                     'suggested native check: Shipping captures at 720p with the machinery door open from the door station (-150, -270, 162) -> (-330, -272, 72) hfov 76 in the rest state, cart_seated and cart_landed, and from the aisle station (-238, -245, 162) -> (-290, -325, 55) hfov 76 in cart_seated',
                     'rollback: candidate-machinery-starboard-b fbx/SM_TL26_Interior_Crew.fbx and its collision proposal; remove the six cart assets']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float); print('MHB_PACKAGE_OK', S256, len(rows) + 1)
