# TL26 mess table + galley A, formal (Claude): freeze the candidate once (<name>.building -> SHA256SUMS -> rename): fbx/ (SM_TL26_Interior_Crew.fbx), blend/ (editable source),
# views/ (three before | after figures) + views/raw/ (the six now / A frames of the study, SHA256 equal, and six grey frames), data/ (check, build report, pieces, collision
# proposal + diff, layout, shots, render report), source/ and README.md; writes the sibling source directory and the handoff file.
# The rename is retried a few times: a transient lock refused it once for preview-mess-galley (WinError 5).
# Usage: python -B mf_package.py <scratch dir> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO = 'candidate-mess-galley-a', 'source-mess-galley-a', 'handoff-mess-galley-a.json'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
STUDY = j(ART, 'preview-mess-galley')
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen candidate, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'blend', 'views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SUMS = {}
for nm, pre in (('preview-mess-galley', '56fa934a'), ('candidate-rest-cabin-bunks-a', 'cf563e24')):
    P = j(ART, nm); s = sha(j(P, 'SHA256SUMS.txt')); SUMS[nm] = s; assert s.startswith(pre), (nm, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, (nm, bad)
assert sha(j(WORK, 'data', 'pieces.npz')) == sha(j(STUDY, 'data', 'pieces_A.npz')), 'pieces differ from the chosen study A'
CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
FBXP = j(WORK, 'fbx', 'SM_TL26_Interior_Crew.fbx'); assert sha(FBXP) == CK['fbx']['SM_TL26_Interior_Crew']['candidate']['sha256']
shutil.copy2(FBXP, j(BLD, 'fbx', 'SM_TL26_Interior_Crew.fbx')); shutil.copy2(j(WORK, 'blend', 'TL26_mess_galley_a.blend'), j(BLD, 'blend', 'TL26_mess_galley_a.blend'))
STF = ['M1_full_look_now.png', 'M1_full_look_A.png', 'M1_near_look_now.png', 'M1_near_look_A.png', 'M1_side_grey_now.png', 'M1_side_grey_A.png']
for f in STF: shutil.copy2(j(STUDY, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
GRF = sorted(f for f in os.listdir(j(WORK, 'views', 'raw')) if f.startswith('M1_grey_') and f.endswith('.png')); assert len(GRF) == 6, GRF
for f in GRF: shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['MF_full_before_after.png', 'MF_near_before_after.png', 'MF_grey_before_after.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('check.json', 'build-report.json', 'pieces.npz', 'collision-proposal.json', 'collision-diff.json'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
for f in ('layout.json', 'ms_shots.json'): shutil.copy2(j(STUDY, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(S, 'mf_shots.json'), j(BLD, 'data', 'mf_shots.json'))
RS = json.load(open(j(STUDY, 'data', 'render-report.json'), encoding='utf-8')); REN = [r for r in RS['renders'] if r['file'] in STF]; assert len(REN) == 6, len(REN)
for t in ('prev', 'cand'): REN += [r for r in json.load(open(j(WORK, 'views', 'raw', 'render-report-%s.json' % t), encoding='utf-8'))['renders'] if r['file'] in GRF]
assert len(REN) == 12, len(REN)
json.dump({'renders': REN, 'note': 'M1_full_* / M1_near_* / M1_side_*: the now / A frames of preview-mess-galley (same files, SHA256 equal; same builder r4_build_bl.py, same pieces). M1_grey_*: r4_build_bl.py, prev = current assembly, cand = this asset. Blender Cycles CPU, 64 samples, AgX, P0 preview lights, exposure 0; author renders, not client captures.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['ms_kit.py', 'ms_layout.py', 'ms_check.py', 'ms_cams.py', 'ms_shots.py', 'ms_figs.py', 'ms_package.py', 'r3_kit.py', 'b2_kit.py', 'k6_fbxio.py', 'r4_build_bl.py', 'runjob_t3.py',
           'mf_collision.py', 'mf_check.py', 'mf_shots.py', 'mf_figs.py', 'mf_package.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-mess-galley-a.md'), j(SRCD, 'README-mess-galley-a.md')): shutil.copy2(j(S, 'README-mess-galley-a.md'), dst)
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
FB = CK['fbx']['SM_TL26_Interior_Crew']; CO = CK['collision']
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 duty room mess table + galley: A short-stop meal place (chosen) as the formal asset', 'author': 'Claude',
     'request': {'userMessage': '2026-12-02: "选 A" after preview-mess-galley (brief: hot meal tray let into the counter, cup at hand, one clear setting on the table, visible edge and support roots; aisle, door travel and bunk use kept)', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': SUMS,
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'editable': 'blend/TL26_mess_galley_a.blend',
                 'replace': {'fbx/SM_TL26_Interior_Crew.fbx': 'replaces candidate-rest-cabin-bunks-a/fbx/SM_TL26_Interior_Crew.fbx (33f0efbb...): %d -> %d triangles, %d polygons equal to the base, %d removed (old mess_table / mess_table_leg / galley / galley_upper), %d added; slot MI_TL26_Surface, UVMap + UV1, no new texture' % (FB['base']['triangles'], FB['candidate']['triangles'], FB['polygonsEqualToBase'], FB['polygonsRemoved'], FB['polygonsAdded'])},
                 'collision': {'proposal': 'data/collision-proposal.json', 'diff': 'data/collision-diff.json', 'summary': 'mess_table, galley and galley_upper replaced by %d per-element boxes (total %d); mess_bench kept; route margins new %s vs old %s' % (CO['added'], CO['counts']['total'], CO['routeMarginCm']['new'], CO['routeMarginCm']['old'])},
                 'figures': ['views/' + f for f in FIGS]},
     'materials': {'slot': 'MI_TL26_Surface', 'zones': {'liner': 'galley carcass, upper cabinet', 'bulkhead': 'door fronts', 'alloy': 'counter top, lip, table top, cup holder', 'console': 'table column', 'graphite': 'pull channels, warming well, deck plate, spider, braces, cup lid', 'ring': 'meal tray, dividers', 'liner_lab': 'cup', 'gasket': 'setting mat'}},
     'checks': {'study': {k: CK['study'][k] for k in ('routes', 'door', 'bunks', 'knees', 'reach', 'mesh')}, 'fbx': {k: FB[k] for k in ('polygonsEqualToBase', 'polygonsRemoved', 'polygonsAdded', 'metaEqual', 'boundsDeviationCm')}, 'collision': CO, 'exported': CK['exported']},
     'camera': 'standing eye (300, -240, 162) -> (565, -400, 80), hfov 70, walkable, chosen from 105 eyes (preview-mess-galley/data/cams.json); not a client camera',
     'knownLimits': ['the middle galley bay has no back panel between z 78.5 and 88 (a closed cavity 0.8 cm off the liner behind the warming well; seen only with hull and liner hidden)', 'no LOD'],
     'engineering': ['import fbx/SM_TL26_Interior_Crew.fbx over the bunks A file 33f0efbb (normals imported, same slot, no new texture or material); Interior_Sample (91466bf9), HelmSeat and ArchiveCore unchanged',
                     'apply data/collision-proposal.json (105 boxes) or the diff in data/collision-diff.json',
                     'suggested native check: add a Shipping capture at the standing camera above',
                     'rollback: candidate-rest-cabin-bunks-a/fbx/SM_TL26_Interior_Crew.fbx and its data/collision-proposal.json']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('MF_PACKAGE_OK', S256, len(rows) + 1)
