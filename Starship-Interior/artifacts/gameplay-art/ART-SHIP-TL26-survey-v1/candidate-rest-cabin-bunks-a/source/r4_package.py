# TL26 rest cabin bunks A, formal (Claude): freeze the candidate once (<name>.building -> SHA256SUMS -> rename): fbx/ (SM_TL26_Interior_Crew.fbx), blend/ (editable source),
# views/ (three before | after figures) + views/raw/ (the four now / A frames of the study, SHA256 equal, and six grey frames), data/ (check, build report, pieces, collision
# proposal + diff, layout, shots, render report), source/ and README.md; writes the sibling source directory and the handoff file.
# Usage: python -B r4_package.py <scratch dir> <work dir>
import sys, os, json, hashlib, shutil
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO = 'candidate-rest-cabin-bunks-a', 'source-rest-cabin-bunks-a', 'handoff-rest-cabin-bunks-a.json'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
STUDY = j(ART, 'preview-rest-cabin-bunks')
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen candidate, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'blend', 'views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SUMS = {}
for nm, pre in (('preview-rest-cabin-bunks', '7bb7226e'), ('candidate-b6-r1-suit-drape', '7c3da04c'), ('candidate-b4-g2-helm-console', '87fc997e')):
    P = j(ART, nm); s = sha(j(P, 'SHA256SUMS.txt')); SUMS[nm] = s; assert s.startswith(pre), (nm, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, (nm, bad)
assert sha(j(WORK, 'data', 'pieces.npz')) == sha(j(STUDY, 'data', 'pieces_A.npz')), 'pieces differ from the chosen study A'
CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
FBXP = j(WORK, 'fbx', 'SM_TL26_Interior_Crew.fbx'); assert sha(FBXP) == CK['fbx']['SM_TL26_Interior_Crew']['candidate']['sha256']
shutil.copy2(FBXP, j(BLD, 'fbx', 'SM_TL26_Interior_Crew.fbx')); shutil.copy2(j(WORK, 'blend', 'TL26_rest_cabin_bunks_a.blend'), j(BLD, 'blend', 'TL26_rest_cabin_bunks_a.blend'))
STF = ['M1_r3_stand_mat_now.png', 'M1_r3_stand_mat_A.png', 'M1_foot_close_mat_now.png', 'M1_foot_close_mat_A.png']
for f in STF: shutil.copy2(j(STUDY, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
GRF = sorted(f for f in os.listdir(j(WORK, 'views', 'raw')) if f.startswith('M1_grey_') and f.endswith('.png')); assert len(GRF) == 6, GRF
for f in GRF: shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
for f in ('R4_r3_stand_before_after.png', 'R4_foot_before_after.png', 'R4_grey_before_after.png'): shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('check.json', 'build-report.json', 'pieces.npz', 'collision-proposal.json', 'collision-diff.json'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
for f in ('layout.json', 'r3_shots.json'): shutil.copy2(j(STUDY, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(S, 'r4_shots.json'), j(BLD, 'data', 'r4_shots.json'))
RS = json.load(open(j(STUDY, 'data', 'render-report.json'), encoding='utf-8')); REN = [r for r in RS['renders'] if r['file'] in STF]; assert len(REN) == 4, len(REN)
for t in ('prev', 'cand'): REN += [r for r in json.load(open(j(WORK, 'views', 'raw', 'render-report-%s.json' % t), encoding='utf-8'))['renders'] if r['file'] in GRF]
assert len(REN) == 10, len(REN)
json.dump({'renders': REN, 'note': 'M1_r3_stand_* / M1_foot_close_*: the now / A frames of preview-rest-cabin-bunks (same files, SHA256 equal; the suit cloth, the only place where the preview builder shades differently, is out of frame). M1_grey_*: r4_build_bl.py (the export builder), prev = current assembly, cand = this asset. Blender Cycles CPU, 64 samples, AgX, P0 preview lights, exposure 0; author renders, not client captures.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['r3_base.py', 'r3_cams.py', 'r3_kit.py', 'r3_layout.py', 'r3_check.py', 'r3_shots.py', 'r3_figs.py', 'r3_package.py', 'm1_build_bl.py', 'r4_build_bl.py', 'r4_collision.py', 'r4_check.py', 'r4_shots.py', 'r4_figs.py', 'r4_package.py', 'runjob_t3.py', 'b2_kit.py', 'k6_fbxio.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-rest-cabin-bunks-a.md'), j(SRCD, 'README-rest-cabin-bunks-a.md')): shutil.copy2(j(S, 'README-rest-cabin-bunks-a.md'), dst)
assert not any('__pycache__' in dp for dp, dn, fn in os.walk(BLD))
rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn: p = j(dp, f); rows.append((os.path.relpath(p, BLD).replace('\\', '/'), sha(p)))
rows.sort(); open(j(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows)); os.rename(BLD, PKG); S256 = sha(j(PKG, 'SHA256SUMS.txt'))
FB = CK['fbx']['SM_TL26_Interior_Crew']; CO = CK['collision']
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 rest cabin: A wall-hung bunks (chosen) as the formal asset', 'author': 'Claude',
     'request': {'userMessage': '2026-12-02: "选 A" after preview-rest-cabin-bunks; that brief: after the choice editable source, private increment or cumulative replacement FBX, material binding, change scope and rollback; before / after frames plus side, back and mount grey views; cabin materials, window, bulkhead door and R3 kept', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': SUMS,
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'editable': 'blend/TL26_rest_cabin_bunks_a.blend',
                 'replace': {'fbx/SM_TL26_Interior_Crew.fbx': 'replaces candidate-b6-r1-suit-drape/fbx/SM_TL26_Interior_Crew.fbx (45b3c05f...): %d -> %d triangles, %d polygons equal to the base, %d removed (old bunk_lower / bunk_upper), %d added; slot MI_TL26_Surface, UVMap + UV1, no new texture' % (FB['base']['triangles'], FB['candidate']['triangles'], FB['polygonsEqualToBase'], FB['polygonsRemoved'], FB['polygonsAdded'])},
                 'collision': {'proposal': 'data/collision-proposal.json', 'diff': 'data/collision-diff.json', 'summary': 'bunk_lower and bunk_upper replaced by %d per-element boxes (total %d); bunk_lower_base kept; R3 margin of every box >= %.1f cm' % (CO['added'], CO['counts']['total'], CO['r3MinMarginCm'])},
                 'figures': ['views/R4_r3_stand_before_after.png', 'views/R4_foot_before_after.png', 'views/R4_grey_before_after.png']},
     'materials': {'slot': 'MI_TL26_Surface', 'zones': {'bunk': 'mattresses, wall pads', 'seat': 'blankets, cuffs', 'liner_lab': 'pillows', 'bulkhead': 'upper deck', 'alloy': 'fascia, root plates, beam ends, stiles, brackets', 'graphite': 'beams, tread bodies', 'rail': 'tread nosings, grab'}},
     'checks': {'study': {k: CK['study'][k] for k in ('route', 'use')}, 'fbx': {k: FB[k] for k in ('polygonsEqualToBase', 'polygonsRemoved', 'polygonsAdded', 'metaEqual', 'boundsDeviationCm')}, 'collision': CO, 'exported': CK['exported']},
     'camera': 'no client camera sees the bunks (preview-rest-cabin-bunks/data/cams.json); before / after at the walkable R3 waypoint 2 (110, -270), eye 162 -> (-30, -400, 92), hfov 83',
     'standby': 'not done: wardrobe and wash cell out of frame',
     'engineering': ['import fbx/SM_TL26_Interior_Crew.fbx over the b6-r1 file (normals imported, same slot, no new texture or material); Interior_Sample (cold store A 91466bf9), HelmSeat and ArchiveCore unchanged',
                     'apply data/collision-proposal.json (99 boxes) or the diff in data/collision-diff.json',
                     'suggested native check: add a Shipping capture at the R3 waypoint 2 camera above',
                     'rollback: candidate-b6-r1-suit-drape/fbx/SM_TL26_Interior_Crew.fbx and the bunk_lower / bunk_upper boxes of candidate-b4-g2-helm-console/data/collision-proposal.json']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('R4_PACKAGE_OK', S256, len(rows) + 1)
