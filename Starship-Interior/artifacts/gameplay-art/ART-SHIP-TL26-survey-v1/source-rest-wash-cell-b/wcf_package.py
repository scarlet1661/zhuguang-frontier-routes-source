# TL26 rest cabin wash cell B, formal (Claude): freeze the candidate once (<name>.building -> SHA256SUMS -> rename, retried on a transient lock): fbx/ (SM_TL26_Interior_Crew.fbx),
# blend/ (editable source), views/ (three before | after figures) + views/raw/ (the four now / B frames of the study and eight grey frames), data/ (check, build report,
# pieces, collision proposal + diff, layout, shots, render report), source/ and README.md; writes the sibling source directory and the handoff file.
# Usage: python -B wcf_package.py <scratch dir (tl26b5)> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO = 'candidate-rest-wash-cell-b', 'source-rest-wash-cell-b', 'handoff-rest-wash-cell-b.json'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
STUDY = j(ART, 'preview-rest-wash-cell')
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen candidate, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'blend', 'views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SUMS = {}
for nm, pre in (('preview-rest-wash-cell', '988e1abb'), ('candidate-lobby-lockers-b', '0def11a2')):
    P = j(ART, nm); s = sha(j(P, 'SHA256SUMS.txt')); SUMS[nm] = s; assert s.startswith(pre), (nm, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, (nm, bad)
assert sha(j(WORK, 'data', 'pieces.npz')) == sha(j(STUDY, 'data', 'pieces_B.npz')), 'pieces differ from the chosen study B'
CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
FBXP = j(WORK, 'fbx', 'SM_TL26_Interior_Crew.fbx'); assert sha(FBXP) == CK['fbx']['SM_TL26_Interior_Crew']['candidate']['sha256']
shutil.copy2(FBXP, j(BLD, 'fbx', 'SM_TL26_Interior_Crew.fbx')); shutil.copy2(j(WORK, 'blend', 'TL26_wash_cell_b.blend'), j(BLD, 'blend', 'TL26_wash_cell_b.blend'))
STF = ['M1_full_look_now.png', 'M1_full_look_B.png', 'M1_close_look_now.png', 'M1_close_look_B.png']
for f in STF: shutil.copy2(j(STUDY, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
GRF = sorted(f for f in os.listdir(j(WORK, 'views', 'raw')) if f.startswith('M1_grey_') and f.endswith('.png')); assert len(GRF) == 8, GRF
for f in GRF: shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['WCF_full_before_after.png', 'WCF_close_before_after.png', 'WCF_grey_before_after.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('check.json', 'build-report.json', 'pieces.npz', 'collision-proposal.json', 'collision-diff.json'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
for f in ('layout.json', 'wc_shots.json', 'cams_now.json'): shutil.copy2(j(STUDY, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(WORK, 'wcf_shots.json'), j(BLD, 'data', 'wcf_shots.json'))
RS = json.load(open(j(STUDY, 'data', 'render-report.json'), encoding='utf-8')); REN = [r for r in RS['renders'] if r['file'] in STF and r['tag'] in ('now', 'B')]; assert len(REN) == 4, len(REN)
for t in ('prev', 'cand'): REN += [r for r in json.load(open(j(WORK, 'views', 'raw', 'render-report-%s.json' % t), encoding='utf-8'))['renders'] if r['file'] in GRF]
assert len(REN) == 12, len(REN)
json.dump({'renders': REN, 'note': 'M1_full_* / M1_close_*: the now / B frames of preview-rest-wash-cell (same files; same builder r4_build_bl.py, same pieces). M1_grey_*: r4_build_bl.py, prev = current assembly, cand = this asset. Blender Cycles CPU, 64 samples, AgX, P0 preview lights, exposure 0; author renders, not client captures.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['wc_cams.py', 'wc_layout.py', 'wc_check.py', 'wc_shots.py', 'wc_figs.py', 'wc_package.py', 'ms_kit.py', 'r3_kit.py', 'b2_kit.py', 'k6_fbxio.py', 'r4_build_bl.py', 'runjob_t3.py',
           'wcf_collision.py', 'wcf_check.py', 'wcf_shots.py', 'wcf_figs.py', 'wcf_package.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-rest-wash-cell-b.md'), j(SRCD, 'README-rest-wash-cell-b.md')): shutil.copy2(j(S, 'README-rest-wash-cell-b.md'), dst)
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
FB = CK['fbx']['SM_TL26_Interior_Crew']; CO = CK['collision']; ST = CK['study']
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 rest cabin wash cell: B one-piece shallow basin with side splash boards (chosen) as the formal asset', 'author': 'Claude',
     'request': {'userMessage': '2026-12-02: "选 B" after preview-rest-wash-cell (brief: from a normal R3 standing eye first check which face the player sees; A compact niche set into the bulkhead, B one-piece shallow basin with side splash boards; show where the water comes out, where it flows and where the user stands)', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': SUMS,
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'editable': 'blend/TL26_wash_cell_b.blend',
                 'replace': {'fbx/SM_TL26_Interior_Crew.fbx': 'replaces candidate-lobby-lockers-b/fbx/SM_TL26_Interior_Crew.fbx (5063baba...): %d -> %d triangles, %d polygons equal to the base, %d removed (old wash_cell box), %d added; slot MI_TL26_Surface, UVMap + UV1, no new texture' % (FB['base']['triangles'], FB['candidate']['triangles'], FB['polygonsEqualToBase'], FB['polygonsRemoved'], FB['polygonsAdded'])},
                 'collision': {'proposal': 'data/collision-proposal.json', 'diff': 'data/collision-diff.json', 'summary': 'wash_cell replaced by %d per-element boxes (total %d); drain inside the basin box, stand pad a floor plate; route margins new %s vs old %s' % (CO['added'], CO['counts']['total'], CO['routeMarginCm']['new'], CO['routeMarginCm']['old'])},
                 'figures': ['views/' + f for f in FIGS]},
     'materials': {'slot': 'MI_TL26_Surface', 'zones': {'liner_lab': 'basin and splash boards (one moulding)', 'liner_tech': 'chase front', 'liner': 'chase sides / top', 'bulkhead': 'cabinet and cheek', 'graphite': 'kick plate, nozzle', 'alloy': 'spout, drain grate', 'gasket': 'drain ring', 'rail': 'push valve', 'grating': 'stand pad'}},
     'checks': {'study': {k: ST[k] for k in ('routes', 'footprint', 'water', 'mesh')}, 'sight': {k: {g: x['share'] for g, x in ST['sight'][k]['groups'].items()} for k in ('full', 'close')},
                'fbx': {k: FB[k] for k in ('polygonsEqualToBase', 'polygonsRemoved', 'polygonsAdded', 'metaEqual', 'boundsDeviationCm')}, 'collision': CO, 'exported': CK['exported']},
     'cameras': {'full': 'R3 waypoint (110, -270, 162) -> (-125, -140, 75), hfov 70', 'close': 'author (-15, -210, 148) -> (-125, -140, 100), hfov 55', 'note': 'not client cameras; no client camera sees the wash cell'},
     'knownLimits': ['no LOD', 'no water, valve action or tap animation: static mesh', 'cabinet door not modelled (closed front panel)', 'chase / cheek backs rely on crew_wall_starboard and bulkhead_machinery where they pass behind their faces',
                     'the stand pad (0.8 cm) has no box: the player walks onto it'],
     'engineering': ['import fbx/SM_TL26_Interior_Crew.fbx over 5063baba (normals imported, same slot, no new texture or material); Interior_Sample (91466bf9), HelmSeat and ArchiveCore unchanged',
                     'apply data/collision-proposal.json (%d boxes) or the diff in data/collision-diff.json' % CO['counts']['total'],
                     'suggested native check: a Shipping capture at the R3 camera above',
                     'rollback: candidate-lobby-lockers-b/fbx/SM_TL26_Interior_Crew.fbx and its data/collision-proposal.json']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('WCF_PACKAGE_OK', S256, len(rows) + 1)
