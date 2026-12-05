# TL26 machinery-room loaded-cart return, A lift-up yoke, formal (Claude): freeze the candidate once (<name>.building -> SHA256SUMS -> rename, retried on a transient lock):
# fbx/ (7 parts), blend/, views/ (demo sheet, demo gif, detail sheet) + views/raw/ (30 author renders), data/ (check, geometry check, split, build report, pieces, placements, demo, route, route with the door closed,
# collision proposal + diff, replacement = install and rollback list, layout, shots, views, render report), source/ and README.md; writes the sibling source directory and the handoff.
# Usage: python -B mrf_package.py <scratch dir (tl26b5)> <work dir (wMRF)>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO, README = 'candidate-machinery-cart-return-a', 'source-machinery-cart-return-a', 'handoff-machinery-cart-return-a.json', 'README-machinery-cart-return-a.md'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
BASE = 'candidate-machinery-handover-b'; BLEND = 'TL26_machinery_cart_return_a.blend'; CART = 'SM_TL26_ServiceCart'
NEWP = ['SM_TL26_CartYoke', 'SM_TL26_CartFloorLock', 'SM_TL26_CartCastorDockFar', 'SM_TL26_CartCastorDockLever', 'SM_TL26_CartCastorPedalFar', 'SM_TL26_CartCastorPedalLever']; PARTS = [CART] + NEWP
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen candidate, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'blend', 'views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SUMS = {}
for nm, pre in ((BASE, '10387b62'), ('preview-machinery-cart-return', 'a3d56281'), ('staging-p0', '36c185a0')):
    P = j(ART, nm); s = sha(j(P, 'SHA256SUMS.txt')); SUMS[nm] = s; assert s.startswith(pre), (nm, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, (nm, bad)
CK = jl(j(WORK, 'data', 'check.json')); assert CK['allPassed']; FB, NP, SP, CD, GE = CK['fbx'], CK['newParts'], CK['split'], CK['collision'], CK['geometry']; fb = FB[CART]
assert sha(j(ART, BASE, 'fbx', CART + '.fbx')) == fb['base']['sha256']
for q in PARTS:
    p = j(WORK, 'fbx', q + '.fbx'); want = fb['candidate']['sha256'] if q == CART else NP[q]['candidate']['sha256']; assert sha(p) == want, q; shutil.copy2(p, j(BLD, 'fbx', q + '.fbx'))
assert sorted(os.listdir(j(WORK, 'fbx'))) == sorted(q + '.fbx' for q in PARTS) and sorted(os.listdir(j(WORK, 'blend'))) == [BLEND]; shutil.copy2(j(WORK, 'blend', BLEND), j(BLD, 'blend', BLEND))
SHOTS = jl(j(WORK, 'mrf_shots.json'))['shots']; RAW = sorted('M1_%s_%s_%s.png' % (s['name'], s['kind'], s['tags'][0]) for s in SHOTS); assert len(RAW) == 30
assert sorted(f for f in os.listdir(j(WORK, 'views', 'raw')) if f.endswith('.png')) == RAW, sorted(os.listdir(j(WORK, 'views', 'raw')))
for f in RAW: shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['MRF_demo.png', 'MRF_demo.gif', 'MRF_detail.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('check.json', 'check-geometry.json', 'split.json', 'build-report.json', 'pieces.npz', 'placements.json', 'demo.json', 'collision-proposal.json', 'collision-diff.json', 'layout.json', 'views.json'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
for f in ('route.json', 'route_closed.json'): shutil.copy2(j(WORK, 'route', 'data', f), j(BLD, 'data', f))
shutil.copy2(j(WORK, 'mrf_shots.json'), j(BLD, 'data', 'mrf_shots.json'))
REN = [r for r in jl(j(WORK, 'views', 'raw', 'render-report-cand.json'))['renders'] if r['file'] in RAW]; assert sorted(r['file'] for r in REN) == RAW, [r['file'] for r in REN]
json.dump({'renders': REN, 'note': 'r4_build_bl.py render mode, prefix M1_; cand = data/pieces.npz (the formal scene: candidate-machinery-handover-b assembly with the reissued cart and the six new parts, the cart group authored parked on the end-wall dock). '
           'door_01..door_19 are the demonstration frames, each posed with the placements state demo_NN (data/placements.json, data/demo.json); c_* close-ups ride with the cart pose of their frame; look_* use the Xiyuan surface swatches. '
           'Grey frames: one clay grey with the six new parts in the person orange (the reissued cart body stays grey). The operator capsule is not drawn. Blender Cycles CPU, 64 samples, AgX, P0 preview lights, 1280 x 720, exposure 0, machinery door open (door_machinery t1); '
           'author renders, not client captures.'}, open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
PL = jl(j(WORK, 'data', 'placements.json')); LO = jl(j(WORK, 'data', 'layout.json')); DM = jl(j(WORK, 'data', 'demo.json')); RT = DM['route']; MECH = {m['id']: m for m in PL['mechanisms']}
MECHOF = {'SM_TL26_CartYoke': 'cart_yoke (translate +28.0 Z: t0 lowered = authored, t1 raised and pinned); rides on the cart', 'SM_TL26_CartFloorLock': 'cart_floor_lock (translate +2.3 Z: t0 set on the deck = authored, t1 released); rides on the cart',
          'SM_TL26_CartCastorDockFar': 'cart_castor_dockfar (free swivel about its vertical axis); rides on the cart', 'SM_TL26_CartCastorDockLever': 'cart_castor_docklever (free swivel about its vertical axis); rides on the cart',
          'SM_TL26_CartCastorPedalFar': 'cart_castor_pedalfar (free swivel about its vertical axis); rides on the cart', 'SM_TL26_CartCastorPedalLever': 'cart_castor_pedallever (free swivel about its vertical axis); rides on the cart'}
for q in NEWP: assert MECHOF[q].split(' ')[0] in MECH, q
ROLL = 'import candidate-machinery-handover-b/fbx/SM_TL26_ServiceCart.fbx (%s...) again under the same asset name, remove the six new assets, restore the candidate-machinery-handover-b collision proposal (%d boxes) and placements' % (fb['base']['sha256'][:8], CD['baseCounts']['total'])
REPL = {'schema': 'tl26-replacement/3', 'task': 'TL-26 machinery-room loaded-cart return, A lift-up yoke (chosen in preview-machinery-cart-return): reissued cart on four swivel castors, yoke, floor lock; formal', 'bases': {k: {'package': REL + k, 'sha256sums': v} for k, v in SUMS.items()},
        'install': ['1. import fbx/SM_TL26_ServiceCart.fbx over the candidate-machinery-handover-b asset of the same name', '2. add the six new parts (same node, slot and UV convention; no new texture or material)',
                    '3. mechanisms and states: data/placements.json (candidate-machinery-handover-b entries unchanged for the old parts + six new entries; the accepted state names keep the old parts exactly and place the new ones)',
                    '4. collision: data/collision-proposal.json replaces the candidate-machinery-handover-b proposal', '5. the seven files belong together: the reissued cart body has no wheels of its own'],
        'replace': [{'part': CART, 'node': CART, 'candidate': {'file': 'fbx/%s.fbx' % CART, 'sha256': fb['candidate']['sha256'], 'polygons': fb['candidate']['polygons'], 'triangles': fb['candidate']['triangles']},
                     'base': {'file': BASE + '/fbx/%s.fbx' % CART, 'sha256': fb['base']['sha256'], 'polygons': fb['base']['polygons'], 'triangles': fb['base']['triangles']}, 'inheritsFrom': BASE, 'rollback': ROLL,
                     'dropped': SP['dropped'], 'newPieces': fb['newPieces'], 'polygonsEqualToBase': fb['polygonsEqualToBase'], 'polygonsRemoved': fb['polygonsRemoved'], 'polygonsAdded': fb['polygonsAdded'],
                     'cumulative': 'over candidate-machinery-handover-b: every kept polygon corner for corner; the four fixed wheels and their stems are gone (88 faces); adds two yoke sleeves with standoffs and spring-pin knobs on the pedal-end posts and the floor-lock guide on the pedal-end base tube'}],
        'add': [{'part': q, 'node': q, 'candidate': {'file': 'fbx/%s.fbx' % q, 'sha256': NP[q]['candidate']['sha256'], 'triangles': NP[q]['candidate']['triangles']}, 'slot': 'MI_TL26_Surface', 'uvLayers': ['UVMap', 'UV1'],
                 'parent': 'ship root, identity (Lcl Rotation 0, 0, 180 as every part)', 'authoredPose': 'rest: on the cart parked and latched on the end-wall dock; yoke lowered, floor lock set, castors trailing away from the end wall', 'follows': CART,
                 'mechanism': MECHOF[q], 'boundsUECm': NP[q]['boundsUECm'], 'rollback': 'remove the asset'} for q in NEWP],
        'remove': [], 'unchanged': [{'part': 'SM_TL26_Interior_Crew', 'note': 'unchanged (candidate-machinery-handover-b fbx, both docks as accepted)'}, {'part': 'SM_TL26_CartLatch / CartLiftStrips / CartLiftShaftF / CartLiftShaftR / CartLiftLink', 'note': 'unchanged (candidate-machinery-handover-b)'},
                                    {'part': 'SM_TL26_ServiceModule / ServiceHookL / ServiceHookR', 'note': 'geometry unchanged; the module rides the cart through the new states'}, {'part': 'SM_TL26_DoorMachinery', 'note': 'unchanged'}],
        'bindings': {'reissued': 'no difference: node at the ship origin (Lcl Rotation 0, 0, 180), single slot MI_TL26_Surface, UV layers UVMap + UV1', 'new': 'same node convention, same slot, same two UV layers; poses in data/placements.json (4x4 ship-frame transforms on the parts as authored)',
                     'slots': {q: 'MI_TL26_Surface' for q in PARTS}, 'textures': 'no new texture or swatch', 'materials': 'no new material', 'newZonesNotOnCartBase': fb['newZonesNotOnBasePart']},
        'mechanisms': 'staging-p0/data/mechanisms.json unchanged. data/placements.json carries the candidate-machinery-handover-b entries and adds cart_yoke, cart_floor_lock, cart_castor_dockfar / docklever / pedalfar / pedallever; service_cart gets the route and carries the new parts. '
                      'States: the accepted cart_docked / cart_stop / cart_lifted / cart_out / cart_seated / cart_rolled / cart_landed keep the old parts matrix for matrix; new cart_secured, cart_turning, cart_landed_unlocked and demo_01..demo_19 (data/demo.json)',
        'collision': 'data/collision-proposal.json replaces the candidate-machinery-handover-b proposal (%d -> %d boxes): no fixed box changed; on the cart the 4 fixed-wheel boxes go, the 4 leg boxes lose the stem, 4 swivel-castor boxes (axis + swept radius), 2 sleeve boxes and 4 yoke boxes (t0 lowered / t1 raised) are added. '
                     'data/collision-diff.json lists the change and the graphics without box.' % (CD['baseCounts']['total'], CD['counts']['total']),
        'triangles': {'perPart': {**{CART: {'base': fb['base']['triangles'], 'candidate': fb['candidate']['triangles']}}, **{q: {'base': 0, 'candidate': NP[q]['candidate']['triangles']} for q in NEWP}}},
        'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
REPL['triangles']['reissuedPartsBase'] = sum(v['base'] for v in REPL['triangles']['perPart'].values()); REPL['triangles']['reissuedAndNewParts'] = sum(v['candidate'] for v in REPL['triangles']['perPart'].values())
REPL['triangles']['delta'] = REPL['triangles']['reissuedAndNewParts'] - REPL['triangles']['reissuedPartsBase']; assert REPL['triangles']['delta'] == SP['triangleDelta'] == 1056, REPL['triangles']
json.dump(REPL, open(j(BLD, 'data', 'replacement.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
ho = GE['hold']
def handoff(S256, NFILES):
    H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 machinery room: one person secures the pump on the service cart, pushes it from the pump bay back to the end wall and locks it. A lift-up yoke (chosen in preview-machinery-cart-return) as formal assets: '
         'SM_TL26_ServiceCart reissued (fixed wheels out; sleeves, pins, lock guide in), six new parts (yoke, floor lock, four swivel castors), six mechanisms, collision proposal, a 19-step demonstration', 'author': 'Claude',
         'request': {'userMessage': '2026-12-05: "选 A 升降叉架" after preview-machinery-cart-return; the study brief asked, after the choice, for editable source, private modified parts, install and rollback list and one continuous fetch / receive / secure / push back / lock demonstration', 'contract': 'none',
                     'notChosenByUser': 'the castor arrangement (done here: four swivel castors, the 8.8 cm route of the study) and whether the lowered lift-lever grip should be drawn inside the cart outline (left as accepted)'},
         'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': SUMS,
         'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': NFILES, 'source': REL + SRC, 'editable': 'blend/' + BLEND, 'replacement': 'data/replacement.json (install + rollback)', 'demonstration': 'data/demo.json + states demo_01..demo_19 in data/placements.json; views/MRF_demo.png, views/MRF_demo.gif',
                     'replace': {'fbx/%s.fbx' % CART: 'replaces %s/fbx/%s.fbx (%s...): %d -> %d triangles; %d base polygons kept corner for corner, %d removed (four fixed wheels + stems), %d added (sleeves, standoffs, pin knobs, lock guide)'
                                 % (BASE, CART, fb['base']['sha256'][:8], fb['base']['triangles'], fb['candidate']['triangles'], fb['polygonsEqualToBase'], fb['polygonsRemoved'], fb['polygonsAdded'])},
                     'add': {'fbx/%s.fbx' % q: '%d triangles, node %s, slot MI_TL26_Surface, UV layers UVMap + UV1, authored on the parked cart; %s' % (NP[q]['candidate']['triangles'], q, MECHOF[q]) for q in NEWP},
                     'rollback': ROLL,
                     'collision': {'proposal': 'data/collision-proposal.json (%d boxes, over %s %d)' % (CD['counts']['total'], BASE, CD['baseCounts']['total']), 'diff': 'data/collision-diff.json',
                                   'summary': '4 fixed-wheel boxes removed, 4 leg boxes shortened, 4 swivel-castor boxes with axis and swept radius, 2 sleeve boxes, 4 yoke boxes (t0 lowered / t1 raised, on the parked and on the docked cart); forks, pins, standoffs, lock parts are graphics'},
                     'figures': ['views/' + f for f in FIGS]},
         'fixedAndMoving': {'fixedWithShip': ['nothing new: SM_TL26_Interior_Crew and both docks are the accepted candidate-machinery-handover-b ones'],
                            'moving': ['SM_TL26_ServiceCart: frame, now on four swivel castors, rolls and turns between the two docks (service_cart t0 / t1 + route)', 'SM_TL26_CartYoke: lift-up yoke, +28 Z (cart_yoke); push bar = hand point',
                                       'SM_TL26_CartFloorLock: plunger with foot plate, 2.3 Z (cart_floor_lock)', 'SM_TL26_CartCastor x 4: free swivel about the vertical axis; wheels do not spin'],
                            'comesOff': ['the service module rides the cart from the bay to the end-wall dock (state cart_landed) held by the yoke forks']},
         'demonstration': DM, 'placements': PL, 'layout': {k: LO[k] for k in LO if k != 'base'},
         'cameras': [{k: s_[k] for k in ('name', 'kind', 'eye', 'target', 'hfov', 'state', 'xf', 'tint', 'exposure', 'tags', 'note', 'demoFrame') if k in s_} for s_ in SHOTS],
         'checks': {'reused': 'docking at both ends, latch, cam lift and the 32.3 cm transfer are the accepted candidate-machinery-handover-b states, replayed matrix for matrix (geometry.replayOfAcceptedStates); only the new travel and the modified parts are checked here',
                    'geometry': GE, 'fbx': {k: v for k, v in fb.items() if k != 'metaEqual'}, 'newParts': {q: ({k: v for k, v in NP[q].items() if not k.startswith('metaEqual')} if isinstance(NP[q], dict) else NP[q]) for q in NP}, 'collision': CD, 'exported': CK['exported']},
         'openDecisions': ['module mass (the centroid is an equal-density volume estimate; no strength or tipping check)', 'castor arrangement was not chosen by the user: four swivel castors made; two fixed at the pedal end stays possible with 4.0 cm',
                           'direction locks or brakes on the castors (none; the floor lock is the only parking brake)', 'whether the lowered lift-lever grip should come inside the cart outline (it is the cart piece nearest to the room on the route, 9.16 cm)'],
         'knownLimits': ['no LOD', 'preview-level primitives: boxes and faceted cylinders, no labels', 'the castor headings in the demonstration are the steady trailing direction of each move; the flip of a castor when the direction reverses is not modelled, the wheels do not spin',
                         'the route is 19 key poses (data/demo.json), not a spline; in between: straight moves and one rotation about the pivot', 'the spring pins are static graphics on the sleeves (no pull travel authored)',
                         'castor trail is only 1.5 cm: at full swivel the castor passes the cabinet face / end wall with %.2f cm' % ho['castors']['toFixedRoomOverFullCircleCm']['bayDock']['minCm'],
                         'with the dock-end castors trailing inwards the centroid at the rail stop is %.2f cm inside the wheel line (accepted fixed wheels: %.2f): dock and latch before pulling the pump, as already required'
                         % (ho['wheelContactLine']['centroidInsideDockEndWheelsAtStopCm']['castorsTrailingIn'], ho['wheelContactLine']['centroidInsideDockEndWheelsAtStopCm']['accepted']),
                         'the yoke holds the top of the pump (handle and front bar); it does not hold the tray down', 'the operator capsule is not drawn in the renders (it stands between the door camera and the cart); its position per frame is in data/demo.json and the plans',
                         'the room is lit by the P0 preview point light only (no client light fit)'],
         'engineering': ['import fbx/SM_TL26_ServiceCart.fbx over candidate-machinery-handover-b (%s...); add the six new parts (same node, slot and UV convention; no new texture or material)' % fb['base']['sha256'][:8],
                         'the seven files belong together: the reissued cart body has no wheels of its own',
                         'mechanisms: data/placements.json (six entries added; matrices are ship-frame 4x4 on the parts as authored = cart parked; a riding part takes cart transform x its own motion x inverse park transform)',
                         'castors: free swivel about the vertical axis through axisAuthored (data/layout.json castor); an engine may drive the heading from the velocity of the swivel axis (trailing = against the velocity) or leave it free',
                         'order: yoke lowered while the pump comes on to the cart (min 3.05 cm to the module); raise and pin it before the latch pedal; set the floor lock after docking at the end wall',
                         'collision: data/collision-proposal.json replaces the candidate-machinery-handover-b proposal; data/collision-diff.json lists removed, changed and added boxes and the graphics without box',
                         'suggested native check: Shipping captures at 720p with the machinery door open from the door station (-150, -270, 162) -> (-330, -272, 72) hfov 76 in demo_01, demo_12, demo_15 and demo_19',
                         'rollback: ' + ROLL]}
    return H
json.dumps(handoff('0' * 64, 0), ensure_ascii=False, default=float)                              # dry run before anything outside the building directory is written
SCRIPTS = ['mrf_probe.py', 'mrf_probe2.py', 'mrf_probe3.py', 'mrf_build.py', 'mrf_states.py', 'mrf_check.py', 'mrf_shots.py', 'mrf_views.py', 'mrf_figs.py', 'mrf_package.py', 'mr_route.py', 'b2_kit.py', 'cf_ras.py', 'k6_fbxio.py', 'r4_build_bl.py', 'runjob_t3.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for f in ('run_route.ps1', 'run_geo.ps1', 'run_mrf.ps1'): shutil.copy2(j(WORK, f), j(BLD, 'source', f)); shutil.copy2(j(WORK, f), j(SRCD, f))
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
S256 = sha(j(PKG, 'SHA256SUMS.txt')); json.dump(handoff(S256, len(rows) + 1), open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float); print('MRF_PACKAGE_OK', S256, len(rows) + 1)
