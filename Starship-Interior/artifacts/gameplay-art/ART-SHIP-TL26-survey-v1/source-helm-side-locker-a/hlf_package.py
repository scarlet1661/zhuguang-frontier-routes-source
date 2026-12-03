# TL26 helm side locker A, formal (Claude): freeze the candidate once (<name>.building -> SHA256SUMS -> rename, retried on a transient lock): fbx/ (SM_TL26_Interior_Crew.fbx and the
# three moving parts), blend/, views/ (two figures + the study's A drawing) + views/raw/ (the study's now frames and the seven formal frames), data/ (check, build report, pieces closed / half / open,
# split, placements, collision proposal + diff, change list, frame comparison, the study layout and shots, render report), source/ and README.md; writes the sibling source directory and the handoff.
# Usage: python -B hlf_package.py <scratch dir (tl26b5)> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO = 'candidate-helm-side-locker-a', 'source-helm-side-locker-a', 'handoff-helm-side-locker-a.json'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
STUDY = j(ART, 'preview-helm-side-locker'); IC, DP, SP, MP = 'SM_TL26_Interior_Crew', 'SM_TL26_HelmLockerDoor', 'SM_TL26_HelmLockerSled', 'SM_TL26_HelmLockerRailMid'; PARTS = (IC, DP, SP, MP)
BLEND = 'TL26_helm_side_locker_a.blend'
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen candidate, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'blend', 'views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SUMS = {}
for nm, pre in (('preview-helm-side-locker', '97b36e7d'), ('candidate-duty-window-lining-b', 'dc9a1e65')):
    P = j(ART, nm); s = sha(j(P, 'SHA256SUMS.txt')); SUMS[nm] = s; assert s.startswith(pre), (nm, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, (nm, bad)
CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
for part in PARTS:
    p = j(WORK, 'fbx', part + '.fbx'); assert sha(p) == CK['fbx'][part]['candidate']['sha256'], part; shutil.copy2(p, j(BLD, 'fbx', part + '.fbx'))
assert sorted(os.listdir(j(WORK, 'blend'))) == [BLEND]; shutil.copy2(j(WORK, 'blend', BLEND), j(BLD, 'blend', BLEND))
NOW = ['M1_hl_stand_look_now.png', 'M1_hl_detail_grey_now.png', 'M1_hl_walkin_look_now.png']
for f in NOW: shutil.copy2(j(STUDY, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
RAW = ['M1_hl_walkin_look_cand.png', 'M1_hl_stand_look_cand.png', 'M1_hl_standopen_look_cand.png', 'M1_hl_stand_grey_cand.png', 'M1_hl_standhalf_grey_cand.png', 'M1_hl_detail_grey_cand.png', 'M1_hl_detailhalf_grey_cand.png']
assert sorted(f for f in os.listdir(j(WORK, 'views', 'raw')) if f.endswith('.png')) == sorted(RAW)
for f in RAW: shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['HLF_before_after.png', 'HLF_collision.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
shutil.copy2(j(STUDY, 'views', 'HL_A_drawing.png'), j(BLD, 'views', 'HL_A_drawing.png'))
for f in ('check.json', 'build-report.json', 'pieces.npz', 'pieces_half.npz', 'pieces_open.npz', 'split.json', 'placements.json', 'collision-proposal.json', 'collision-diff.json', 'change-list.json', 'frame-compare.json'):
    shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
for f in ('layout.json', 'hl_shots.json'): shutil.copy2(j(STUDY, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(WORK, 'hlf_shots.json'), j(BLD, 'data', 'hlf_shots.json'))
RS = json.load(open(j(STUDY, 'data', 'render-report.json'), encoding='utf-8')); REN = [r for r in RS['renders'] if r['file'] in NOW]; assert len(REN) == len(NOW), len(REN)
REN += [r for r in json.load(open(j(WORK, 'views', 'raw', 'render-report-cand.json'), encoding='utf-8'))['renders'] if r['file'] in RAW]; assert len(REN) == len(NOW) + len(RAW), len(REN)
json.dump({'renders': REN, 'note': '*_now: the now frames of preview-helm-side-locker (same builder r4_build_bl.py). *_cand: r4_build_bl.py on the formal pieces, the moving parts posed by data/placements.json. Blender Cycles CPU, 64 samples, AgX, P0 preview lights; author renders, not client captures.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['hl_layout.py', 'hl_check.py', 'hl_vis.py', 'hl_shots.py', 'hl_figs.py', 'hl_package.py', 'b2_kit.py', 'k6_fbxio.py', 'r4_build_bl.py', 'runjob_t3.py',
           'hlf_layout.py', 'hlf_collision.py', 'hlf_check.py', 'hlf_changes.py', 'hlf_figs.py', 'hlf_package.py']
os.makedirs(SRCD)
for f in SCRIPTS:
    src = j(S, 'hl_frozen_src', f) if os.path.exists(j(S, 'hl_frozen_src', f)) else j(S, f)          # the study scripts as delivered in preview-helm-side-locker/source
    shutil.copy2(src, j(BLD, 'source', f)); shutil.copy2(src, j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-helm-side-locker-a.md'), j(SRCD, 'README-helm-side-locker-a.md')): shutil.copy2(j(S, 'README-helm-side-locker-a.md'), dst)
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
FB = CK['fbx']; CO = CK['collision']; ST = CK['study']; PL = json.load(open(j(WORK, 'data', 'placements.json'), encoding='utf-8')); MD = {m['id']: m for m in PL['mechanisms']}
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 helm side locker: A flush side-hinged service door + equipment sled on three-member rails (chosen) as the formal asset', 'author': 'Claude',
     'request': {'userMessage': '2026-12-03: "选 A" after preview-helm-side-locker (brief: the helm side locker over candidate-duty-window-lining-b; A flush side-opening service door with the equipment drawn out on rails, '
                                'B end-pull tool box clear of the jump seat mount; keep the locker envelope, the seat mechanism and the clear passage; after the choice deliver the cumulative mesh, editable source, change list and same-camera before / after images)', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': SUMS,
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'editable': 'blend/' + BLEND,
                 'replace': {'fbx/SM_TL26_Interior_Crew.fbx': 'replaces candidate-duty-window-lining-b/fbx/SM_TL26_Interior_Crew.fbx (79c8b3e2...): %d -> %d triangles, %d polygons equal to the base, %d removed (old locker front), %d added (fixed locker pieces)'
                             % (FB[IC]['base']['triangles'], FB[IC]['candidate']['triangles'], FB[IC]['polygonsEqualToBase'], FB[IC]['polygonsRemoved'], FB[IC]['polygonsAdded'])},
                 'new': {'fbx/%s.fbx' % p: 'new part, %s: %d polygons / %d triangles, authored closed in the ship frame, node at the ship origin' % (w, FB[p]['candidate']['polygons'], FB[p]['candidate']['triangles'])
                         for p, w in ((DP, 'the service door (pan, back, finger pocket, two door knuckles, door leaf, stop tab)'), (SP, 'the equipment sled (tray, front with pull bar, module with vents, stop tab, two inner rail members)'),
                                      (MP, 'the two middle rail members (half travel)'))},
                 'mechanism': {'file': 'data/placements.json', 'helm_locker_door': {k: MD['helm_locker_door'][k] for k in ('part', 'type', 'axisPointUECm', 'axis', 'rangeDeg', 'states')},
                               'helm_locker_sled': {k: MD['helm_locker_sled'][k] for k in ('parts', 'type', 'axis', 'rangeCm', 'states', 'requires')}, 'states': sorted(PL['states'])},
                 'collision': {'proposal': 'data/collision-proposal.json', 'diff': 'data/collision-diff.json', 'summary': 'helm_side_locker replaced by %d fixed per-element boxes (furniture) and %d moving boxes on the door, sled and middle rails with states t0 / t1 (moving); total %d; R2 margin old %.1f -> closed %.1f / open %.1f'
                               % (CO['added'], CO['addedMoving'], CO['counts']['total'], CO['routeMarginCm']['old']['R2_pilot'], CO['routeMarginCm']['closed']['R2_pilot'], CO['routeMarginCm']['open']['R2_pilot'])},
                 'changeList': 'data/change-list.json', 'figures': ['views/' + f for f in FIGS] + ['views/HL_A_drawing.png']},
     'materials': {'slot': 'MI_TL26_Surface', 'zonesPerPiece': 'data/change-list.json materials.zoneFacesPerPiece', 'newTexture': False},
     'checks': {'formalVsStudy': ST['formalVsStudy'], 'study': {k: ST['A'][k] for k in ('doorSweepFirstDeg', 'doorSweepFirstPairs', 'sledSweepFirstCm', 'sledSweepFirstPairs', 'movingClosedVsRest', 'clearanceFullOpen', 'mesh')},
                'mechanism': CK['mechanism'], 'fbx': {p: {k: FB[p][k] for k in (('polygonsEqualToBase', 'polygonsRemoved', 'polygonsAdded', 'metaEqual', 'boundsDeviationCm') if p == IC else ('polygonsEqualToPieces', 'maxCornerDevCm', 'boundsDeviationCm', 'metaEqualToInteriorCrewExceptNode'))} for p in PARTS},
                'collision': CO, 'exported': CK['exported'], 'frameCompare': 'data/frame-compare.json'},
     'cameras': {'stand': 'standing spot beside the jump seat (study hl_stand), material', 'detail': 'study hl_detail, grey', 'walkin': 'original walk-in camera: the locker is not visible (0 px)', 'note': 'author cameras, not client cameras'},
     'knownLimits': ['no LOD', 'static poses and mechanism matrices only: no door / sled animation, latch action or interaction logic', 'the sled moves only with the door at t1 (requires); engineering enforces the order',
                     'the finger pocket and the pull bar need a kneel or crouch (shoulder to pocket 64.2, to bar 62.9..71.1 cm); from standing they are out of reach'],
     'engineering': ['import fbx/SM_TL26_Interior_Crew.fbx over 79c8b3e2 (normals imported, same slot, no new texture or material); Interior_Sample, HelmSeat and ArchiveCore unchanged',
                     'add fbx/SM_TL26_HelmLockerDoor.fbx, SM_TL26_HelmLockerSled.fbx and SM_TL26_HelmLockerRailMid.fbx as new static meshes, node at the ship origin, and the mechanisms helm_locker_door / helm_locker_sled of data/placements.json; the default pose (closed) is an engineering choice',
                     'apply data/collision-proposal.json (%d boxes) or the diff; the moving boxes follow their parts (states t0 / t1)' % CO['counts']['total'],
                     'suggested native check: a Shipping capture from the standing spot beside the jump seat, closed and open',
                     'rollback: candidate-duty-window-lining-b/fbx/SM_TL26_Interior_Crew.fbx and its data/collision-proposal.json, remove the three moving parts']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('HLF_PACKAGE_OK', S256, len(rows) + 1)
