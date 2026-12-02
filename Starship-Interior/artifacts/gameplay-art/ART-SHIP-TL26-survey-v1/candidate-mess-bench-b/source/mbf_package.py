# TL26 mess bench B, formal (Claude): freeze the candidate once (<name>.building -> SHA256SUMS -> rename, retried on a transient lock): fbx/ (SM_TL26_Interior_Crew.fbx),
# blend/ (editable source), views/ (three before | after figures) + views/raw/ (the six now / B frames of the study and six grey frames), data/ (check, build report,
# pieces, collision proposal + diff, layout, shots, render report), source/ and README.md; writes the sibling source directory and the handoff file.
# Usage: python -B mbf_package.py <scratch dir> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO = 'candidate-mess-bench-b', 'source-mess-bench-b', 'handoff-mess-bench-b.json'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
STUDY = j(ART, 'preview-mess-bench')
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen candidate, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'blend', 'views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SUMS = {}
for nm, pre in (('preview-mess-bench', 'b4a3f7fd'), ('candidate-mess-galley-a', '255be339')):
    P = j(ART, nm); s = sha(j(P, 'SHA256SUMS.txt')); SUMS[nm] = s; assert s.startswith(pre), (nm, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, (nm, bad)
assert sha(j(WORK, 'data', 'pieces.npz')) == sha(j(STUDY, 'data', 'pieces_B.npz')), 'pieces differ from the chosen study B'
CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
FBXP = j(WORK, 'fbx', 'SM_TL26_Interior_Crew.fbx'); assert sha(FBXP) == CK['fbx']['SM_TL26_Interior_Crew']['candidate']['sha256']
shutil.copy2(FBXP, j(BLD, 'fbx', 'SM_TL26_Interior_Crew.fbx')); shutil.copy2(j(WORK, 'blend', 'TL26_mess_bench_b.blend'), j(BLD, 'blend', 'TL26_mess_bench_b.blend'))
STF = ['M1_full_look_now.png', 'M1_full_look_B.png', 'M1_low_look_now.png', 'M1_low_look_B.png', 'M1_lowgrey_grey_now.png', 'M1_lowgrey_grey_B.png']
for f in STF: shutil.copy2(j(STUDY, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
GRF = sorted(f for f in os.listdir(j(WORK, 'views', 'raw')) if f.startswith('M1_grey_') and f.endswith('.png')); assert len(GRF) == 6, GRF
for f in GRF: shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['MBF_full_before_after.png', 'MBF_low_before_after.png', 'MBF_grey_before_after.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('check.json', 'build-report.json', 'pieces.npz', 'collision-proposal.json', 'collision-diff.json'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
for f in ('layout.json', 'mb_shots.json'): shutil.copy2(j(STUDY, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(S, 'mbf_shots.json'), j(BLD, 'data', 'mbf_shots.json'))
RS = json.load(open(j(STUDY, 'data', 'render-report.json'), encoding='utf-8')); REN = [r for r in RS['renders'] if r['file'] in STF]; assert len(REN) == 6, len(REN)
for t in ('prev', 'cand'): REN += [r for r in json.load(open(j(WORK, 'views', 'raw', 'render-report-%s.json' % t), encoding='utf-8'))['renders'] if r['file'] in GRF]
assert len(REN) == 12, len(REN)
json.dump({'renders': REN, 'note': 'M1_full_* / M1_low_* / M1_lowgrey_*: the now / B frames of preview-mess-bench (same files; same builder r4_build_bl.py, same pieces). M1_grey_*: r4_build_bl.py, prev = current assembly, cand = this asset. Blender Cycles CPU, 64 samples, AgX, P0 preview lights, exposure 0; author renders, not client captures.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['mb_layout.py', 'mb_check.py', 'mb_cams.py', 'mb_shots.py', 'mb_figs.py', 'mb_package.py', 'ms_kit.py', 'r3_kit.py', 'b2_kit.py', 'k6_fbxio.py', 'r4_build_bl.py', 'runjob_t3.py',
           'mbf_collision.py', 'mbf_check.py', 'mbf_shots.py', 'mbf_figs.py', 'mbf_package.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-mess-bench-b.md'), j(SRCD, 'README-mess-bench-b.md')): shutil.copy2(j(S, 'README-mess-bench-b.md'), dst)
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
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 duty room mess bench under the port window: B cantilever (chosen) as the formal asset', 'author': 'Claude',
     'request': {'userMessage': '2026-12-02: "选 B" after preview-mess-bench (brief: cantilever bench, two supports with plate thickness from the port wall, toes under the table; seat height, table-edge distance and cushion-to-wall closure right; table, galley, bunks and aisle kept)', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': SUMS,
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'editable': 'blend/TL26_mess_bench_b.blend',
                 'replace': {'fbx/SM_TL26_Interior_Crew.fbx': 'replaces candidate-mess-galley-a/fbx/SM_TL26_Interior_Crew.fbx (b684ae82...): %d -> %d triangles, %d polygons equal to the base, %d removed (old mess_bench box), %d added; slot MI_TL26_Surface, UVMap + UV1, no new texture' % (FB['base']['triangles'], FB['candidate']['triangles'], FB['polygonsEqualToBase'], FB['polygonsRemoved'], FB['polygonsAdded'])},
                 'collision': {'proposal': 'data/collision-proposal.json', 'diff': 'data/collision-diff.json', 'summary': 'mess_bench replaced by %d per-element boxes (total %d); back pad, wall plates and bolts inside crew_wall_port; route margins new %s vs old %s' % (CO['added'], CO['counts']['total'], CO['routeMarginCm']['new'], CO['routeMarginCm']['old'])},
                 'figures': ['views/' + f for f in FIGS]},
     'materials': {'slot': 'MI_TL26_Surface', 'zones': {'seat': 'cushion, back pad', 'alloy': 'pan, bolts', 'bulkhead': 'brackets', 'graphite': 'wall plates'}},
     'checks': {'study': {k: CK['study'][k] for k in ('routes', 'measured', 'thighs', 'feet', 'clear', 'mesh')}, 'fbx': {k: FB[k] for k in ('polygonsEqualToBase', 'polygonsRemoved', 'polygonsAdded', 'metaEqual', 'boundsDeviationCm')}, 'collision': CO, 'exported': CK['exported']},
     'cameras': {'full': 'standing (300, -240, 162) -> (565, -400, 80), hfov 70 (preview-mess-galley camera)', 'low': 'author (350, -330, 85) -> (475, -432, 30), hfov 60', 'note': 'not client cameras'},
     'knownLimits': ['no LOD', 'cushion and back pad are hard surfaces in the seat zone (no fabric normal)', 'back pad, wall plates and bolts rely on crew_wall_port for collision; they need boxes if the wall collision is ever fitted to the curved liner'],
     'engineering': ['import fbx/SM_TL26_Interior_Crew.fbx over b684ae82 (normals imported, same slot, no new texture or material); Interior_Sample (91466bf9), HelmSeat and ArchiveCore unchanged',
                     'apply data/collision-proposal.json (108 boxes) or the diff in data/collision-diff.json',
                     'suggested native check: add a Shipping capture at the standing camera above',
                     'rollback: candidate-mess-galley-a/fbx/SM_TL26_Interior_Crew.fbx and its data/collision-proposal.json']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('MBF_PACKAGE_OK', S256, len(rows) + 1)
