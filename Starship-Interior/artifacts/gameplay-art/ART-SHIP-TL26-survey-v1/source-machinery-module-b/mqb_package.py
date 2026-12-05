# TL26 machinery-room service module B, formal (Claude): freeze the candidate once (<name>.building -> SHA256SUMS -> rename, retried on a transient lock): fbx/ (4 parts), blend/,
# views/ (one sheet) + views/raw/ (4 formal frames, the study's 4 B frames compared + its 2 now frames), data/ (check, study rules on the formal build, split, build report, pieces,
# placements, collision proposal + diff, replacement, layout, shots, render report), source/ and README.md; writes the sibling source directory and the handoff.
# Usage: python -B mqb_package.py <scratch dir (tl26b5)> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO, README = 'candidate-machinery-module-b', 'source-machinery-module-b', 'handoff-machinery-module-b.json', 'README-machinery-module-b.md'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
PRE = j(ART, 'preview-machinery-service'); BLEND = 'TL26_machinery_module_b.blend'
IC, MOD, HOOK_L, HOOK_R = 'SM_TL26_Interior_Crew', 'SM_TL26_ServiceModule', 'SM_TL26_ServiceHookL', 'SM_TL26_ServiceHookR'; HOOKS = [HOOK_L, HOOK_R]; PARTS = [IC, MOD, HOOK_L, HOOK_R]
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen candidate, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'blend', 'views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SUMS = {}
for nm, pre in (('preview-machinery-service', '62d8e6f0'), ('candidate-canopy-inner-frame-a', 'edd2d6b2'), ('candidate-roof-covers-b', '8bbc2969'), ('candidate-probe-service-b', 'c6816b79'), ('staging-p0', '36c185a0')):
    P = j(ART, nm); s = sha(j(P, 'SHA256SUMS.txt')); SUMS[nm] = s; assert s.startswith(pre), (nm, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, (nm, bad)
CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
for q in PARTS:
    p = j(WORK, 'fbx', q + '.fbx'); want = CK['fbx'][q]['candidate']['sha256'] if q in CK['fbx'] else CK['newParts'][q]['candidate']['sha256']; assert sha(p) == want, q; shutil.copy2(p, j(BLD, 'fbx', q + '.fbx'))
assert sorted(os.listdir(j(WORK, 'blend'))) == [BLEND]; shutil.copy2(j(WORK, 'blend', BLEND), j(BLD, 'blend', BLEND))
RAW = sorted(['M1_door_look_cand.png', 'M1_inside_look_cand.png', 'M1_close_look_cand.png', 'M1_close_pulled_look_cand.png'])
assert sorted(f for f in os.listdir(j(WORK, 'views', 'raw')) if f.endswith('.png')) == RAW, sorted(os.listdir(j(WORK, 'views', 'raw')))
for f in RAW: shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
PRAW = ['M1_door_look_B.png', 'M1_inside_look_B.png', 'M1_close_look_B.png', 'M1_close_pulled_look_B.png', 'M1_door_look_now.png', 'M1_inside_look_now.png']   # study frames: B compared in data/check.json, now in the sheet
for f in PRAW: shutil.copy2(j(PRE, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['MQB_formal.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('check.json', 'check-study-rules.json', 'split.json', 'build-report.json', 'pieces.npz', 'placements.json', 'collision-proposal.json', 'collision-diff.json', 'layout.json'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(WORK, 'mqb_shots.json'), j(BLD, 'data', 'mqb_shots.json'))
REN = [r for r in json.load(open(j(WORK, 'views', 'raw', 'render-report-cand.json'), encoding='utf-8'))['renders'] if r['file'] in RAW]; assert sorted(r['file'] for r in REN) == RAW
PR = [r for r in json.load(open(j(PRE, 'views', 'raw', 'render-report.json'), encoding='utf-8'))['renders'] if r['file'] in PRAW]; assert sorted(r['file'] for r in PR) == sorted(PRAW), [r['file'] for r in PR]
for r in PR: r['source'] = 'preview-machinery-service/views/raw/' + r['file'] + ' (copied; sha256 ' + sha(j(PRE, 'views', 'raw', r['file'])) + ')'
json.dump({'renders': REN + PR, 'note': 'r4_build_bl.py render mode, prefix M1_; cand = data/pieces.npz (the formal scene: candidate-roof-covers-b assembly with the machine_port +Y face replaced and the chosen B pieces under the formal part names). '
           'Material preview with the Xiyuan swatches; close_pulled poses the module and hooks with placements state "pulled". The study B frames are copied for the frame compare in data/check.json, the study now frames for the sheet. '
           'Blender Cycles CPU, 64 samples, AgX, P0 preview lights, 1280 x 720, exposure 0, machinery door open (door_machinery t1); author renders, not client captures.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
# replacement table (engineering), from the checks
FB, NP, SP, CD = CK['fbx'], CK['newParts'], CK['split'], CK['collision']; fb = FB[IC]; PL = json.load(open(j(WORK, 'data', 'placements.json'), encoding='utf-8')); LO = json.load(open(j(WORK, 'data', 'layout.json'), encoding='utf-8'))
REPL = {'schema': 'tl26-replacement/3', 'task': 'TL-26 machinery-room service equipment B (pull-out module), formal', 'bases': {k: {'package': REL + k, 'sha256sums': v} for k, v in SUMS.items()},
        'replace': [{'part': IC, 'node': IC, 'candidate': {'file': 'fbx/%s.fbx' % IC, 'sha256': fb['candidate']['sha256'], 'triangles': fb['candidate']['triangles']},
                     'base': {'file': 'candidate-canopy-inner-frame-a/fbx/%s.fbx' % IC, 'sha256': fb['base']['sha256'], 'polygons': fb['base']['polygons'], 'triangles': fb['base']['triangles']}, 'inheritsFrom': 'candidate-canopy-inner-frame-a',
                     'rollback': 'import the base file again under the same asset name and remove the three module assets (the files belong together)', 'dropped': ['machine_port: the +Y (aisle-side) face'],
                     'newPieces': sorted(k.split('/')[1] for k in SP['newPieces'] if k.startswith(IC + '/')), 'polygonsEqualToBase': fb['polygonsEqualToBase'],
                     'cumulative': 'over candidate-canopy-inner-frame-a: everything kept corner for corner except one face; the port machine block gets a service bay in its aisle-side face with lip, wall flanges, manifold block + spigots, rails, keeper pins and stop blocks'}],
        'add': [{'part': q, 'node': q, 'candidate': {'file': 'fbx/%s.fbx' % q, 'sha256': NP[q]['candidate']['sha256'], 'triangles': NP[q]['candidate']['triangles']}, 'slot': 'MI_TL26_Surface', 'uvLayers': ['UVMap', 'UV1'],
                 'parent': 'ship root, identity (Lcl Rotation 0, 0, 180 as every part)',
                 'authoredPose': {MOD: 'latched: tray on the rails, socket tubes over the manifold spigots, rear stop lugs 18.3 cm behind the stop blocks', HOOK_L: 'latched: nose behind the keeper pin on the -X bay wall, grip up', HOOK_R: 'latched: nose behind the keeper pin on the +X bay wall, grip up'}[q],
                 'follows': {MOD: 'nothing (fixed with the ship when latched)', HOOK_L: MOD + ' in every module pose', HOOK_R: MOD + ' in every module pose'}[q],
                 'mechanism': {MOD: 'service_module (translate +Y 0..18.3 cm on the rails to the stops; after both hooks at t1; then lifted off by hand)', HOOK_L: 'service_hook_l (hinge +X through (x -360.75, y -347, z 104); 0..-40 deg, grip towards the aisle)', HOOK_R: 'service_hook_r (hinge +X through (x -239.25, y -347, z 104); 0..-40 deg)'}[q],
                 'boundsUECm': NP[q]['boundsUECm'], 'rollback': 'remove the asset'} for q in [MOD] + HOOKS],
        'remove': [], 'unchanged': [{'part': 'SM_TL26_DoorMachinery', 'note': 'the machinery door and its mechanism door_machinery are unchanged'}],
        'bindings': {'reissued': 'no difference: node at the ship origin (Lcl Rotation 0, 0, 180), single slot MI_TL26_Surface, UV layers UVMap + UV1', 'new': 'same node convention, same slot, same two UV layers; poses in data/placements.json (4x4 ship-frame transforms on the part as authored)',
                     'slots': {q: 'MI_TL26_Surface' for q in PARTS}, 'textures': 'no new texture or swatch', 'materials': 'no new material; zones graphite / liner_tech / alloy / enamel / enamel_dark / rail already in the atlas', 'newZonesNotOnInteriorCrewBase': fb['newZonesNotOnBasePart']},
        'mechanisms': 'staging-p0/data/mechanisms.json unchanged. data/placements.json adds service_hook_l, service_hook_r (hinges on the module cheeks) and service_module (translate on the rails); order hooks -> module -> lift off; states latched / released / pulled',
        'collision': 'data/collision-proposal.json replaces the candidate-probe-service-b proposal (%d -> %d boxes): furniture machine_port split into five boxes round the bay + manifold + two rails; moving boxes for %d module elements (t0 latched / t1 pulled). data/collision-diff.json lists the change and the graphics without box.' % (CD['baseCounts']['total'], CD['counts']['total'], len(CD['addedMoving'])),
        'triangles': {'perPart': {IC: {'base': fb['base']['triangles'], 'candidate': fb['candidate']['triangles']}, **{q: {'base': 0, 'candidate': NP[q]['candidate']['triangles']} for q in [MOD] + HOOKS}}},
        'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
REPL['triangles']['reissuedPartsBase'] = sum(v['base'] for v in REPL['triangles']['perPart'].values()); REPL['triangles']['reissuedAndNewParts'] = sum(v['candidate'] for v in REPL['triangles']['perPart'].values())
REPL['triangles']['delta'] = REPL['triangles']['reissuedAndNewParts'] - REPL['triangles']['reissuedPartsBase']
json.dump(REPL, open(j(BLD, 'data', 'replacement.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['mq_layout.py', 'mq_check.py', 'mqb_split.py', 'mqb_check.py', 'mqb_figs.py', 'mqb_package.py', 'b2_kit.py', 'cf_ras.py', 'k6_fbxio.py', 'r4_build_bl.py', 'runjob_t3.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
shutil.copy2(j(WORK, 'run_mqb.ps1'), j(BLD, 'source', 'run_mqb.ps1')); shutil.copy2(j(WORK, 'run_mqb.ps1'), j(SRCD, 'run_mqb.ps1'))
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
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 machinery-room service equipment: B pull-out module (chosen in preview-machinery-service) as the formal assets: SM_TL26_Interior_Crew reissued (service bay in the port machine block), SM_TL26_ServiceModule + SM_TL26_ServiceHookL / R new, mechanism entries, collision proposal', 'author': 'Claude',
     'request': {'userMessage': '2026-12-04: "选 B 抽出模块" after preview-machinery-service; the study brief asked for the formal piece after the choice', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': SUMS,
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'editable': 'blend/' + BLEND, 'replacement': 'data/replacement.json',
                 'replace': {'fbx/%s.fbx' % IC: 'replaces candidate-canopy-inner-frame-a/fbx/%s.fbx (%s...): %d -> %d triangles; %d base polygons kept corner for corner, 1 removed (the machine_port aisle-side face, matched by position), %d added'
                             % (IC, fb['base']['sha256'][:8], fb['base']['triangles'], fb['candidate']['triangles'], fb['polygonsEqualToBase'], fb['polygonsAdded'])},
                 'add': {'fbx/%s.fbx' % q: '%d triangles, node %s, slot MI_TL26_Surface, UV layers UVMap + UV1, authored latched' % (NP[q]['candidate']['triangles'], q) for q in [MOD] + HOOKS},
                 'collision': {'proposal': 'data/collision-proposal.json (%d boxes, over candidate-probe-service-b 245)' % CD['counts']['total'], 'diff': 'data/collision-diff.json',
                               'summary': 'machine_port box split round the bay (5) + manifold + 2 rails; %d moving boxes on the module (t0 / t1); hooks and fittings graphics' % len(CD['addedMoving'])}, 'figures': ['views/' + f for f in FIGS]},
     'fixedAndMoving': {'fixedWithShip': ['SM_TL26_Interior_Crew: the block with the bay (face sheet, bay walls, lip, wall flanges + bolts, feed pipes, manifold block + spigots, rails, keeper bosses + pins, stop blocks)'],
                        'moving': ['SM_TL26_ServiceModule: tray + stop lugs, cheeks, front / rear bars, handle posts + handle, pump (casing, ring, nozzles, flange, coupling guard, motor, cap, terminal box, drain cock, feet), socket tubes, elbows, runs, riser: translate service_module',
                                   'SM_TL26_ServiceHookL / R: plate, pivot pin, grip: hinges service_hook_l / r on the module cheeks (they ride on the module)'],
                        'comesOff': ['the whole module with its hooks after t1 of service_module (lifted off the rails by hand; held pose, not posed)']},
     'placements': PL, 'layout': {k: LO[k] for k in LO if k != 'base'},
     'cameras': [{k: s_[k] for k in ('name', 'kind', 'eye', 'target', 'hfov', 'state', 'xf', 'exposure', 'tags', 'note') if k in s_} for s_ in json.load(open(j(WORK, 'mqb_shots.json'), encoding='utf-8'))['shots']],
     'checks': {'study': st, 'fbx': {k: v for k, v in fb.items() if k != 'metaEqual'}, 'newParts': {q: ({k: v for k, v in NP[q].items() if k != 'metaEqualToInteriorCrewBase'} if isinstance(NP[q], dict) and 'candidate' in NP[q] else NP[q]) for q in NP},
                'collision': CD, 'exported': CK['exported'], 'frameCompare': CK['frameCompare']},
     'knownLimits': ['no LOD', 'preview-level primitives: 12 / 16-gon cylinders and boxes, no bolts on the casing split, no labels, no hose or cable to the motor; the pump size (casing r 11, motor r 9.5) is a stand-in',
                     'the coolant-loop use is a design suggestion: nothing is defined in the P0 source for this room', 'the module is guided only by the two flat rails (no side guides); the lift-off after the pull is stated, not posed',
                     'the room is lit by the P0 preview point light only (no client light fit); the block face is graphite (sRGB 0.13) and may read darker in the client', 'the pulled close-up is tight (handle 48 cm from the eye); a client check should stand further back'],
     'engineering': ['import fbx/SM_TL26_Interior_Crew.fbx over candidate-canopy-inner-frame-a (%s...); add SM_TL26_ServiceModule, SM_TL26_ServiceHookL, SM_TL26_ServiceHookR (same node, slot and UV convention; no new texture or material)' % fb['base']['sha256'][:8],
                     'the four files belong together: the bay in the block only makes sense with the module in it',
                     'mechanisms: data/placements.json (service_hook_l, service_hook_r, service_module; order hooks -> module -> lift off; the hooks follow SM_TL26_ServiceModule in every module pose)',
                     'collision: data/collision-proposal.json replaces the candidate-probe-service-b proposal; data/collision-diff.json lists the removed / added boxes and the graphics without box',
                     'suggested native check: Shipping captures from the door station (-150, -270, 162) -> (-370, -300, 90) hfov 76 and the inside station (-290, -240, 162) -> (-300, -345, 95) hfov 76 with the machinery door open, at 720p; then hooks released -> module pulled, and back to latched',
                     'rollback: candidate-canopy-inner-frame-a fbx/SM_TL26_Interior_Crew.fbx and the candidate-probe-service-b collision proposal; remove the three module assets']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float); print('MQB_PACKAGE_OK', S256, len(rows) + 1)
