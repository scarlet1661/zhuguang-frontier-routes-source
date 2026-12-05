# TL26 machinery-room starboard cabinet B, formal (Claude): freeze the candidate once (<name>.building -> SHA256SUMS -> rename, retried on a transient lock): fbx/ (2 parts), blend/,
# views/ (one sheet) + views/raw/ (4 formal frames, the study's 4 B frames compared + its 2 now frames), data/ (check, study rules on the formal build, split, build report, pieces,
# placements, collision proposal + diff, replacement, layout, shots, render report), source/ and README.md; writes the sibling source directory and the handoff.
# Usage: python -B msb_package.py <scratch dir (tl26b5)> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO, README = 'candidate-machinery-starboard-b', 'source-machinery-starboard-b', 'handoff-machinery-starboard-b.json', 'README-machinery-starboard-b.md'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
PRE = j(ART, 'preview-machinery-starboard'); BLEND = 'TL26_machinery_starboard_b.blend'
IC, HAND = 'SM_TL26_Interior_Crew', 'SM_TL26_IsoHandle'; PARTS = [IC, HAND]
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen candidate, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'blend', 'views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SUMS = {}
for nm, pre in (('preview-machinery-starboard', 'a0acac7c'), ('candidate-machinery-module-b', '8a25ea0c'), ('staging-p0', '36c185a0')):
    P = j(ART, nm); s = sha(j(P, 'SHA256SUMS.txt')); SUMS[nm] = s; assert s.startswith(pre), (nm, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, (nm, bad)
CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
for q in PARTS:
    p = j(WORK, 'fbx', q + '.fbx'); want = CK['fbx'][q]['candidate']['sha256'] if q in CK['fbx'] else CK['newParts'][q]['candidate']['sha256']; assert sha(p) == want, q; shutil.copy2(p, j(BLD, 'fbx', q + '.fbx'))
assert sorted(os.listdir(j(WORK, 'blend'))) == [BLEND]; shutil.copy2(j(WORK, 'blend', BLEND), j(BLD, 'blend', BLEND))
RAW = sorted(['M1_door_look_cand.png', 'M1_oblique_look_cand.png', 'M1_close_off_grey_cand.png', 'M1_close_on_grey_cand.png'])
assert sorted(f for f in os.listdir(j(WORK, 'views', 'raw')) if f.endswith('.png')) == RAW, sorted(os.listdir(j(WORK, 'views', 'raw')))
for f in RAW: shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
PRAW = ['M1_door_look_B.png', 'M1_oblique_look_B.png', 'M1_close_off_grey_B.png', 'M1_close_on_grey_B.png', 'M1_door_look_now.png', 'M1_oblique_look_now.png']   # study frames: B compared in data/check.json, now in the sheet
for f in PRAW: shutil.copy2(j(PRE, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['MSB_formal.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('check.json', 'check-study-rules.json', 'split.json', 'build-report.json', 'pieces.npz', 'placements.json', 'collision-proposal.json', 'collision-diff.json', 'layout.json'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(WORK, 'msb_shots.json'), j(BLD, 'data', 'msb_shots.json'))
REN = [r for r in json.load(open(j(WORK, 'views', 'raw', 'render-report-cand.json'), encoding='utf-8'))['renders'] if r['file'] in RAW]; assert sorted(r['file'] for r in REN) == RAW
PR = [r for r in json.load(open(j(PRE, 'views', 'raw', 'render-report.json'), encoding='utf-8'))['renders'] if r['file'] in PRAW]; assert sorted(r['file'] for r in PR) == sorted(PRAW), [r['file'] for r in PR]
for r in PR: r['source'] = 'preview-machinery-starboard/views/raw/' + r['file'] + ' (copied; sha256 ' + sha(j(PRE, 'views', 'raw', r['file'])) + ')'
json.dump({'renders': REN + PR, 'note': 'r4_build_bl.py render mode, prefix M1_; cand = data/pieces.npz (the formal scene: candidate-machinery-module-b assembly with the machine_starboard -Y face replaced and the chosen B pieces under the formal part name). '
           'Material preview with the Xiyuan swatches; close_on poses the handle with placements state "on"; grey close-ups one clay grey with the handle in the person orange. The study B frames are copied for the frame compare in data/check.json, the study now frames for the sheet. '
           'Blender Cycles CPU, 64 samples, AgX, P0 preview lights, 1280 x 720, exposure 0, machinery door open (door_machinery t1); author renders, not client captures.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
FB, NP, SP, CD = CK['fbx'], CK['newParts'], CK['split'], CK['collision']; fb = FB[IC]; PL = json.load(open(j(WORK, 'data', 'placements.json'), encoding='utf-8')); LO = json.load(open(j(WORK, 'data', 'layout.json'), encoding='utf-8'))
REPL = {'schema': 'tl26-replacement/3', 'task': 'TL-26 machinery-room starboard cabinet B (recessed operating niche, power isolation station), formal', 'bases': {k: {'package': REL + k, 'sha256sums': v} for k, v in SUMS.items()},
        'replace': [{'part': IC, 'node': IC, 'candidate': {'file': 'fbx/%s.fbx' % IC, 'sha256': fb['candidate']['sha256'], 'triangles': fb['candidate']['triangles']},
                     'base': {'file': 'candidate-machinery-module-b/fbx/%s.fbx' % IC, 'sha256': fb['base']['sha256'], 'polygons': fb['base']['polygons'], 'triangles': fb['base']['triangles']}, 'inheritsFrom': 'candidate-machinery-module-b',
                     'rollback': 'import the base file again under the same asset name and remove the handle asset (the files belong together)', 'dropped': ['machine_starboard: the -Y (aisle-side) face'],
                     'newPieces': sorted(k.split('/')[1] for k in SP['newPieces'] if k.startswith(IC + '/')), 'polygonsEqualToBase': fb['polygonsEqualToBase'],
                     'cumulative': 'over candidate-machinery-module-b: everything kept corner for corner except one face (the port service bay and module seat included); the starboard machine block gets an operating niche in its aisle-side face with lip, folded plate, switch body, guard ring and harness fittings'}],
        'add': [{'part': HAND, 'node': HAND, 'candidate': {'file': 'fbx/%s.fbx' % HAND, 'sha256': NP[HAND]['candidate']['sha256'], 'triangles': NP[HAND]['candidate']['triangles']}, 'slot': 'MI_TL26_Surface', 'uvLayers': ['UVMap', 'UV1'],
                 'parent': 'ship root, identity (Lcl Rotation 0, 0, 180 as every part)', 'authoredPose': 'OFF: lever down inside the guard ring, hub on the shaft boss of the switch body', 'follows': 'nothing (fixed shaft on the plate in the niche)',
                 'mechanism': 'iso_handle (hinge +Y through (x -315, y -195, z 118); 0..+90 deg, t1 = lever towards the end wall -X)', 'boundsUECm': NP[HAND]['boundsUECm'], 'rollback': 'remove the asset'}],
        'remove': [], 'unchanged': [{'part': 'SM_TL26_ServiceModule / ServiceHookL / ServiceHookR', 'note': 'the port service module and its mechanisms are unchanged (their placements entries are carried over)'}, {'part': 'SM_TL26_DoorMachinery', 'note': 'unchanged'}],
        'bindings': {'reissued': 'no difference: node at the ship origin (Lcl Rotation 0, 0, 180), single slot MI_TL26_Surface, UV layers UVMap + UV1', 'new': 'same node convention, same slot, same two UV layers; poses in data/placements.json (4x4 ship-frame transforms on the part as authored)',
                     'slots': {q: 'MI_TL26_Surface' for q in PARTS}, 'textures': 'no new texture or swatch', 'materials': 'no new material; zones graphite / liner_tech / alloy / enamel_dark / rail already in the atlas', 'newZonesNotOnInteriorCrewBase': fb['newZonesNotOnBasePart']},
        'mechanisms': 'staging-p0/data/mechanisms.json unchanged. data/placements.json carries the module-b entries (service_hook_l / r, service_module) and adds iso_handle (hinge about +Y); states off / on added, pulled_on = pulled + on',
        'collision': 'data/collision-proposal.json replaces the candidate-machinery-module-b proposal (%d -> %d boxes): furniture machine_starboard split into five boxes round the niche; one moving box for the handle (t0 OFF / t1 ON). data/collision-diff.json lists the change and the graphics without box.' % (CD['baseCounts']['total'], CD['counts']['total']),
        'triangles': {'perPart': {IC: {'base': fb['base']['triangles'], 'candidate': fb['candidate']['triangles']}, HAND: {'base': 0, 'candidate': NP[HAND]['candidate']['triangles']}}},
        'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
REPL['triangles']['reissuedPartsBase'] = sum(v['base'] for v in REPL['triangles']['perPart'].values()); REPL['triangles']['reissuedAndNewParts'] = sum(v['candidate'] for v in REPL['triangles']['perPart'].values())
REPL['triangles']['delta'] = REPL['triangles']['reissuedAndNewParts'] - REPL['triangles']['reissuedPartsBase']
json.dump(REPL, open(j(BLD, 'data', 'replacement.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['ms_layout.py', 'ms_check.py', 'msb_split.py', 'msb_check.py', 'msb_figs.py', 'msb_package.py', 'b2_kit.py', 'cf_ras.py', 'k6_fbxio.py', 'r4_build_bl.py', 'runjob_t3.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
shutil.copy2(j(WORK, 'run_msb.ps1'), j(BLD, 'source', 'run_msb.ps1')); shutil.copy2(j(WORK, 'run_msb.ps1'), j(SRCD, 'run_msb.ps1'))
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
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 machinery-room starboard cabinet: B recessed operating niche (chosen in preview-machinery-starboard) as the formal assets: SM_TL26_Interior_Crew reissued (niche in the starboard machine block with folded plate, switch body, guard ring, harness fittings), SM_TL26_IsoHandle new, mechanism iso_handle, collision proposal', 'author': 'Claude',
     'request': {'userMessage': '2026-12-04: "选 B 内凹龛" after preview-machinery-starboard; the study brief asked for the formal piece after the choice', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': SUMS,
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'editable': 'blend/' + BLEND, 'replacement': 'data/replacement.json',
                 'replace': {'fbx/%s.fbx' % IC: 'replaces candidate-machinery-module-b/fbx/%s.fbx (%s...): %d -> %d triangles; %d base polygons kept corner for corner, 1 removed (the machine_starboard aisle-side face, matched by position), %d added'
                             % (IC, fb['base']['sha256'][:8], fb['base']['triangles'], fb['candidate']['triangles'], fb['polygonsEqualToBase'], fb['polygonsAdded'])},
                 'add': {'fbx/%s.fbx' % HAND: '%d triangles, node %s, slot MI_TL26_Surface, UV layers UVMap + UV1, authored OFF' % (NP[HAND]['candidate']['triangles'], HAND)},
                 'collision': {'proposal': 'data/collision-proposal.json (%d boxes, over candidate-machinery-module-b 260)' % CD['counts']['total'], 'diff': 'data/collision-diff.json', 'summary': 'machine_starboard box split round the niche (5); one moving box for the handle (t0 / t1); lip, plate, body, ring and harness fittings graphics'},
                 'figures': ['views/' + f for f in FIGS]},
     'fixedAndMoving': {'fixedWithShip': ['SM_TL26_Interior_Crew: the block with the niche (face sheet, niche walls, lip, folded plate + spacers + screws, switch body + shaft boss, guard ring + posts, gland, harness, saddle clamp + screws, conduit elbow + collar, gland nut)'],
                        'moving': ['SM_TL26_IsoHandle: hub + lever + knob: hinge iso_handle about +Y through the shaft (x -315, z 118), 0..+90 deg'], 'comesOff': []},
     'placements': PL, 'layout': {k: LO[k] for k in LO if k != 'base'},
     'cameras': [{k: s_[k] for k in ('name', 'kind', 'eye', 'target', 'hfov', 'state', 'xf', 'tint', 'exposure', 'tags', 'note') if k in s_} for s_ in json.load(open(j(WORK, 'msb_shots.json'), encoding='utf-8'))['shots']],
     'checks': {'study': st, 'fbx': {k: v for k, v in fb.items() if k != 'metaEqual'}, 'newParts': {q: ({k: v for k, v in NP[q].items() if k != 'metaEqualToInteriorCrewBase'} if isinstance(NP[q], dict) and 'candidate' in NP[q] else NP[q]) for q in NP},
                'collision': CD, 'exported': CK['exported'], 'frameCompare': CK['frameCompare']},
     'knownLimits': ['no LOD', 'preview-level primitives: 8 / 10 / 12-gon cylinders and boxes, no labels or engraving, no cable from the niche to the port pump (the isolator is the station, the circuit is implied)',
                     'the hub is let 0.1 cm into its shaft boss (the bearing as modelled; the shaft itself is not a separate piece)', 'the harness between the switch body and the elbow is 10 cm long and reads small from the aisle; the clamp and the gland nut carry the reading',
                     'the room is lit by the P0 preview point light only (no client light fit); the block face is graphite (sRGB 0.13) and may read darker in the client', 'the power-isolation use is a design suggestion: nothing electrical is defined in the P0 source for this room'],
     'engineering': ['import fbx/SM_TL26_Interior_Crew.fbx over candidate-machinery-module-b (%s...); add SM_TL26_IsoHandle (same node, slot and UV convention; no new texture or material)' % fb['base']['sha256'][:8],
                     'the two files belong together: the niche in the block only makes sense with the handle in it',
                     'mechanisms: data/placements.json (iso_handle added to the module-b entries; states off / on, pulled_on)',
                     'collision: data/collision-proposal.json replaces the candidate-machinery-module-b proposal; data/collision-diff.json lists the removed / added boxes and the graphics without box',
                     'suggested native check: Shipping captures from the door station (-150, -270, 162) -> (-340, -210, 95) hfov 76 and the aisle station (-245, -255, 162) -> (-305, -195, 118) hfov 60 with the machinery door open, at 720p; then iso_handle to t1 and back',
                     'rollback: candidate-machinery-module-b fbx/SM_TL26_Interior_Crew.fbx and its collision proposal; remove the handle asset']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float); print('MSB_PACKAGE_OK', S256, len(rows) + 1)
