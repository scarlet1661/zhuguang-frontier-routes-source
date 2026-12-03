# TL26 helm jump seat B, formal (Claude): freeze the candidate once (<name>.building -> SHA256SUMS -> rename, retried on a transient lock): fbx/ (SM_TL26_Interior_Crew.fbx,
# SM_TL26_JumpSeatPan.fbx), blend/, views/ (three figures) + views/raw/ (the study's now frame and the six formal frames), data/ (check, build report, pieces down / stowed,
# split, placements, collision proposal + diff, pan-vs-whole-export, the study layout and cameras, shots, render report), source/ and README.md;
# writes the sibling source directory and the handoff file.
# Usage: python -B jsf_package.py <scratch dir (tl26b5)> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO = 'candidate-helm-jump-seat-b', 'source-helm-jump-seat-b', 'handoff-helm-jump-seat-b.json'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
STUDY = j(ART, 'preview-helm-jump-seat'); IC, PN = 'SM_TL26_Interior_Crew', 'SM_TL26_JumpSeatPan'
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen candidate, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'blend', 'views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SUMS = {}
for nm, pre in (('preview-helm-jump-seat', '40ce52bc'), ('candidate-rest-wash-cell-b', '177acc8c')):
    P = j(ART, nm); s = sha(j(P, 'SHA256SUMS.txt')); SUMS[nm] = s; assert s.startswith(pre), (nm, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, (nm, bad)
CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
for part in (IC, PN):
    p = j(WORK, 'fbx', part + '.fbx'); assert sha(p) == CK['fbx'][part]['candidate']['sha256'], part; shutil.copy2(p, j(BLD, 'fbx', part + '.fbx'))
shutil.copy2(j(WORK, 'blend', 'TL26_helm_jump_seat_b.blend'), j(BLD, 'blend', 'TL26_helm_jump_seat_b.blend'))
shutil.copy2(j(STUDY, 'views', 'raw', 'M1_full_look_now.png'), j(BLD, 'views', 'raw', 'M1_full_look_now.png'))
RAW = ['M1_full_down_look_cand.png', 'M1_full_up_look_cand.png', 'M1_parts_down_grey_cand.png', 'M1_parts_up_grey_cand.png']
assert sorted(f for f in os.listdir(j(WORK, 'views', 'raw')) if f.endswith('.png')) == sorted(RAW)
for f in RAW: shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['JSF_full_before_after.png', 'JSF_parts.png', 'JSF_collision.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('check.json', 'build-report.json', 'pieces.npz', 'pieces_stowed.npz', 'split.json', 'placements.json', 'collision-proposal.json', 'collision-diff.json', 'pan-vs-whole-export.json'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
for f in ('layout.json', 'js_shots.json', 'cams_now.json'): shutil.copy2(j(STUDY, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(WORK, 'jsf_shots.json'), j(BLD, 'data', 'jsf_shots.json'))
RS = json.load(open(j(STUDY, 'data', 'render-report.json'), encoding='utf-8')); REN = [r for r in RS['renders'] if r['file'] == 'M1_full_look_now.png']; assert len(REN) == 1, len(REN)
REN += [r for r in json.load(open(j(WORK, 'views', 'raw', 'render-report-cand.json'), encoding='utf-8'))['renders'] if r['file'] in RAW]; assert len(REN) == 5, len(REN)
json.dump({'renders': REN, 'note': 'M1_full_look_now: the now frame of preview-helm-jump-seat (same builder r4_build_bl.py). *_cand: r4_build_bl.py on the formal pieces, the pan posed by data/placements.json. Blender Cycles CPU, 64 samples, AgX, P0 preview lights; author renders, not client captures.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['js_cams.py', 'js_layout.py', 'js_check.py', 'js_shots.py', 'js_figs.py', 'js_package.py', 'ms_kit.py', 'r3_kit.py', 'b2_kit.py', 'k6_fbxio.py', 'r4_build_bl.py', 'runjob_t3.py',
           'jsf_layout.py', 'jsf_collision.py', 'jsf_check.py', 'jsf_shots.py', 'jsf_figs.py', 'jsf_package.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-helm-jump-seat-b.md'), j(SRCD, 'README-helm-jump-seat-b.md')): shutil.copy2(j(S, 'README-helm-jump-seat-b.md'), dst)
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
FB = CK['fbx'][IC]; FP = CK['fbx'][PN]; CO = CK['collision']; ST = CK['study']; PL = json.load(open(j(WORK, 'data', 'placements.json'), encoding='utf-8'))['mechanisms'][0]
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 helm jump seat: B folding seat on two short side arms (chosen) as the formal asset', 'author': 'Claude',
     'request': {'userMessage': '2026-12-02: "选 B" after preview-helm-jump-seat (brief: only the jump seat beside the helm wall; A thin-shell wall-hung seat, B folding seat on two short side arms with stowed / down static poses; check clear width, helm seat 0-80 deg swivel and the pilot sight to the sampling zone)', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': SUMS,
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'editable': 'blend/TL26_helm_jump_seat_b.blend',
                 'replace': {'fbx/SM_TL26_Interior_Crew.fbx': 'replaces candidate-rest-wash-cell-b/fbx/SM_TL26_Interior_Crew.fbx (5cfc4996...): %d -> %d triangles, %d polygons equal to the base, %d removed (old jump seat box and back slab), %d added (fixed jump seat pieces)' % (FB['base']['triangles'], FB['candidate']['triangles'], FB['polygonsEqualToBase'], FB['polygonsRemoved'], FB['polygonsAdded'])},
                 'new': {'fbx/SM_TL26_JumpSeatPan.fbx': 'new part, the folding pan (tray, cushion, two arms, two arm-tip studs, four arm bolts): %d polygons / %d triangles, authored down in the ship frame, node at the ship origin' % (FP['candidate']['polygons'], FP['candidate']['triangles'])},
                 'mechanism': {'file': 'data/placements.json', 'id': PL['id'], 'part': PL['part'], 'type': 'hinge', 'axisPointUECm': PL['axisPointUECm'], 'axis': PL['axis'], 'rangeDeg': PL['rangeDeg'], 't0': 'down, identity (as authored)', 't1': PL['states']['t1']},
                 'collision': {'proposal': 'data/collision-proposal.json', 'diff': 'data/collision-diff.json', 'summary': 'helm_jump_seat / helm_jump_back replaced by %d fixed per-element boxes (furniture) and %d moving boxes on %s with states t0 / t1 (moving); total %d; R2 margin old %.1f -> down %.1f / stowed %.1f' % (CO['added'], CO['addedMoving'], PN, CO['counts']['total'], CO['routeMarginCm']['old']['R2_pilot'], CO['routeMarginCm']['down']['R2_pilot'], CO['routeMarginCm']['stowed']['R2_pilot'])},
                 'figures': ['views/' + f for f in FIGS]},
     'materials': {'slot': 'MI_TL26_Surface', 'zones': {'liner_tech': 'mount plate and hood', 'alloy': 'hinge seats, hinge tube, arms, arm-tip studs', 'seat': 'cushion and fixed back pad', 'liner': 'tray', 'rail': 'the two catches (yellow)', 'gasket': 'bolt heads'}, 'newTexture': False},
     'checks': {'formalVsStudy': ST['formalVsStudy'], 'study': {k: {g: ST[k][g] for g in ('passage', 'sight', 'routes', 'mesh')} for k in ('Bd', 'Bu')}, 'foldSweep': ST['foldB'], 'mechanism': CK['mechanism'],
                'fbx': {IC: {k: FB[k] for k in ('polygonsEqualToBase', 'polygonsRemoved', 'polygonsAdded', 'metaEqual', 'boundsDeviationCm')}, PN: {k: FP[k] for k in ('polygonsEqualToPieces', 'maxCornerDevCm', 'boundsDeviationCm', 'metaEqualToInteriorCrewExceptNode')}},
                'collision': CO, 'exported': CK['exported'], 'panVsWholeExport': 'data/pan-vs-whole-export.json (positions, normals, UVs equal)'},
     'cameras': {'full': 'R2 helm door sill (880, -270, 162) -> (962, -385, 62), hfov 70, door_helm t1, glass hidden', 'parts': 'author (1055, -318, 88) -> (953, -392, 55), hfov 58', 'note': 'author cameras, not client cameras'},
     'knownLimits': ['no LOD', 'two static poses and the mechanism matrix only: no fold animation, latch action or interaction logic', 'seated legs reach into R2 (front edge + 30 cm estimate: margin -1.9 down, now -6.0)',
                     'down frame differs from the study frame in 114 px at the arm-tip stud cap (stud 0.1 inside the arm, render-side self-intersection after the split; exported geometry and normals equal)'],
     'engineering': ['import fbx/SM_TL26_Interior_Crew.fbx over 5cfc4996 (normals imported, same slot, no new texture or material); Interior_Sample, HelmSeat and ArchiveCore unchanged',
                     'add fbx/SM_TL26_JumpSeatPan.fbx as a new static mesh, node at the ship origin, and the mechanism helm_jump_seat of data/placements.json (t0 down, t1 stowed, hinge about +x through y -403.5, z 43.5); the default pose is an engineering choice',
                     'apply data/collision-proposal.json (%d boxes) or the diff; the moving boxes follow the pan (states t0 / t1)' % CO['counts']['total'],
                     'suggested native check: a Shipping capture at the R2 camera above, pan down and stowed',
                     'rollback: candidate-rest-wash-cell-b/fbx/SM_TL26_Interior_Crew.fbx and its data/collision-proposal.json, remove SM_TL26_JumpSeatPan']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('JSF_PACKAGE_OK', S256, len(rows) + 1)
