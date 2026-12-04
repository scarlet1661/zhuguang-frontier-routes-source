# TL26 helm door B, formal (Claude): freeze the candidate once (<name>.building -> SHA256SUMS -> rename, retried on a transient lock): fbx/ (SM_TL26_Interior_Crew, SM_TL26_DoorHelm,
# SM_TL26_DoorHelmGlass), blend/, views/ (three figures + the study's B section) + views/raw/ (the study's now frames and the four formal frames), data/ (check, study rules on the formal pieces,
# build report, pieces closed / near / half / open, split, placements, collision proposal + diff, change list, frame comparison, the study layout and shots, formal shots, render report),
# source/ and README.md; writes the sibling source directory and the handoff.
# Usage: python -B dhf_package.py <scratch dir (tl26b5)> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO = 'candidate-helm-door-b', 'source-helm-door-b', 'handoff-helm-door-b.json'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
STUDY = j(ART, 'preview-helm-door'); IC, DH, DG = 'SM_TL26_Interior_Crew', 'SM_TL26_DoorHelm', 'SM_TL26_DoorHelmGlass'; PARTS = (IC, DH, DG); BLEND = 'TL26_helm_door_b.blend'; README = 'README-helm-door-b.md'
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen candidate, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'blend', 'views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SUMS = {}
for nm, pre in (('preview-helm-door', '00fc1e0f'), ('candidate-helm-side-locker-a', 'f97c3c8f')):
    P = j(ART, nm); s = sha(j(P, 'SHA256SUMS.txt')); SUMS[nm] = s; assert s.startswith(pre), (nm, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, (nm, bad)
CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
for part in PARTS:
    p = j(WORK, 'fbx', part + '.fbx'); assert sha(p) == CK['fbx'][part]['candidate']['sha256'], part; shutil.copy2(p, j(BLD, 'fbx', part + '.fbx'))
assert sorted(os.listdir(j(WORK, 'blend'))) == [BLEND]; shutil.copy2(j(WORK, 'blend', BLEND), j(BLD, 'blend', BLEND))
NOW = ['M1_dh_r2_look_now.png', 'M1_dh_edge_grey_now_near.png']
for f in NOW: shutil.copy2(j(STUDY, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
RAW = ['M1_dh_r2_look_cand.png', 'M1_dh_r2half_look_cand.png', 'M1_dh_r2open_look_cand.png', 'M1_dh_edgenear_grey_cand.png']
assert sorted(f for f in os.listdir(j(WORK, 'views', 'raw')) if f.endswith('.png')) == sorted(RAW)
for f in RAW: shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['DHF_before_after.png', 'DHF_head_section.png', 'DHF_collision.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
shutil.copy2(j(STUDY, 'views', 'DH_B_section.png'), j(BLD, 'views', 'DH_B_section.png'))
for f in ('check.json', 'check-study-rules.json', 'build-report.json', 'pieces.npz', 'pieces_near.npz', 'pieces_half.npz', 'pieces_open.npz', 'split.json', 'placements.json', 'collision-proposal.json', 'collision-diff.json',
          'change-list.json', 'frame-compare.json'):
    shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
for f in ('layout.json', 'dh_shots.json'): shutil.copy2(j(STUDY, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(WORK, 'dhf_shots.json'), j(BLD, 'data', 'dhf_shots.json'))
RS = json.load(open(j(STUDY, 'data', 'render-report.json'), encoding='utf-8')); REN = [r for r in RS['renders'] if r['file'] in NOW]; assert len(REN) == len(NOW), len(REN)
REN += [r for r in json.load(open(j(WORK, 'views', 'raw', 'render-report-cand.json'), encoding='utf-8'))['renders'] if r['file'] in RAW]; assert len(REN) == len(NOW) + len(RAW), len(REN)
json.dump({'renders': REN, 'note': '*_now*: the now frames of preview-helm-door (same builder r4_build_bl.py). *_cand: r4_build_bl.py on the formal pieces, the leaf and pane posed by data/placements.json. '
           'Blender Cycles CPU, 64 samples, AgX, P0 preview lights; author renders, not client captures.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['dh_layout.py', 'dh_check.py', 'dh_shots.py', 'dh_figs.py', 'dh_package.py', 'b2_kit.py', 'k6_fbxio.py', 'r4_build_bl.py', 'runjob_t3.py',
           'dhf_layout.py', 'dhf_collision.py', 'dhf_check.py', 'dhf_changes.py', 'dhf_figs.py', 'dhf_package.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', README), j(SRCD, README)): shutil.copy2(j(S, README), dst)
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
FB = CK['fbx']; CO = CK['collision']; ST = CK['study']; PL = json.load(open(j(WORK, 'data', 'placements.json'), encoding='utf-8')); M = PL['mechanisms'][0]
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 helm sliding door SM_TL26_DoorHelm: B narrow vision window door (chosen) as the formal asset', 'author': 'Claude',
     'request': {'userMessage': '2026-12-03: "选 B" after preview-helm-door (brief: the vestibule-to-cockpit sliding door over candidate-helm-side-locker-a, R2_pilot eye, existing opening, clear width and the 93 cm slide '
                                'toward -Y kept; B a door with a narrow vision window, frames with thickness on both faces, real room in the wall pocket; leaf, receiving frame and pocket mouth with real sections; formal asset after the choice)', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': SUMS,
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'editable': 'blend/' + BLEND,
                 'replace': {'fbx/SM_TL26_Interior_Crew.fbx': 'replaces candidate-helm-side-locker-a/fbx/SM_TL26_Interior_Crew.fbx (12f4ad30...): %d -> %d triangles, %d polygons equal to the base, %d removed (plain opening returns), %d added (door frame)'
                             % (FB[IC]['base']['triangles'], FB[IC]['candidate']['triangles'], FB[IC]['polygonsEqualToBase'], FB[IC]['polygonsRemoved'], FB[IC]['polygonsAdded']),
                             'fbx/SM_TL26_DoorHelm.fbx': 'replaces staging-p0/fbx/SM_TL26_DoorHelm.fbx (621efedd...): whole part, %d -> %d polygons / %d -> %d triangles; authored closed in the ship frame, node at the ship origin'
                             % (FB[DH]['base']['polygons'], FB[DH]['candidate']['polygons'], FB[DH]['base']['triangles'], FB[DH]['candidate']['triangles'])},
                 'new': {'fbx/SM_TL26_DoorHelmGlass.fbx': 'new part: the window pane, %d polygons / %d triangles, slot M_Glass_TwoSided, authored closed in the ship frame, node at the ship origin; moves with the leaf'
                         % (FB[DG]['candidate']['polygons'], FB[DG]['candidate']['triangles'])},
                 'mechanism': {'file': 'data/placements.json', 'door_helm': {k: M[k] for k in ('parts', 'type', 'axis', 'rangeCm', 'slideUECm', 'states', 'unchangedFromStagingP0')}, 'states': sorted(PL['states'])},
                 'collision': {'proposal': 'data/collision-proposal.json', 'diff': 'data/collision-diff.json', 'summary': '%d bulkhead boxes added for the proud door casing (per face two legs + the head strip), none removed, no box on the leaf / pane (no box closes a doorway); total %d -> %d; R2 margin %.1f -> %.1f'
                               % (len(CO['added']), CO['baseCounts']['total'], CO['counts']['total'], CO['routeMarginCm']['old']['R2_pilot'], CO['routeMarginCm']['new']['R2_pilot'])},
                 'changeList': 'data/change-list.json', 'figures': ['views/' + f for f in FIGS] + ['views/DH_B_section.png']},
     'materials': {'slots': {IC: 'MI_TL26_Surface', DH: 'MI_TL26_Surface', DG: 'M_Glass_TwoSided'}, 'zonesPerPiece': 'data/change-list.json materials.zoneFacesPerPiece', 'newTexture': False},
     'checks': {'formalVsStudy': ST['formalVsStudy'], 'studyRulesOnFormal': {k: ST['studyRulesOnFormal'][k] for k in ('slideOpen', 'slideClose', 'gapsClosed', 'gapsOpen', 'mesh')},
                'mechanism': CK['mechanism'], 'fbx': {p: {k: FB[p][k] for k in FB[p] if k not in ('metaEqual',)} for p in PARTS}, 'collision': CO, 'exported': CK['exported'], 'frameCompare': 'data/frame-compare.json'},
     'cameras': {'r2': 'staging-p0 R2_pilot vestibule point (790, -300), eyeStanding 162 -> (880, -268, 149), hfov 76, material', 'edge': '(848, -258, 150) -> (879, -229, 118), hfov 42, grey, leaf 10 cm short of closed', 'note': 'author cameras, not client cameras'},
     'knownLimits': ['no LOD', 'static poses and the mechanism matrices only: no door animation, latch, closer or interaction logic', 'the hanger rollers (sub-cm, inside the cheeks) are not modelled',
                     'fully open the leaf tail stays 1.5 inside the pocket mouth (as in P0): the leading-edge pull and the window frame are the hand holds', 'the floor guide holds the leaf bottom by about 1 cm at the ends of travel'],
     'engineering': ['import fbx/SM_TL26_Interior_Crew.fbx over 12f4ad30 (normals imported, same slot, no new texture or material); Interior_Sample, HelmSeat, ArchiveCore, SM_TL26_Glass and the locker parts unchanged',
                     'replace SM_TL26_DoorHelm with fbx/SM_TL26_DoorHelm.fbx; add fbx/SM_TL26_DoorHelmGlass.fbx as a new static mesh, node at the ship origin, and add it to movingParts of door_helm with the same transform as the leaf (data/placements.json)',
                     'apply data/collision-proposal.json (%d boxes) or the diff' % CO['counts']['total'],
                     'suggested native check: Shipping captures from the R2_pilot vestibule point, door closed and open; the seated pilot should show through the window',
                     'rollback: candidate-helm-side-locker-a/fbx/SM_TL26_Interior_Crew.fbx and its data/collision-proposal.json, staging-p0/fbx/SM_TL26_DoorHelm.fbx, remove SM_TL26_DoorHelmGlass']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('DHF_PACKAGE_OK', S256, len(rows) + 1)
