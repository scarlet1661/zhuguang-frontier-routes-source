# TL26 lobby lockers B, formal (Claude): freeze the candidate once (<name>.building -> SHA256SUMS -> rename, retried on a transient lock): fbx/ (SM_TL26_Interior_Crew.fbx),
# blend/ (editable source), views/ (three before | after figures) + views/raw/ (the four now / B frames of the study and eight grey frames), data/ (check, build report,
# pieces, collision proposal + diff, layout, shots, render report), source/ and README.md; writes the sibling source directory and the handoff file.
# Usage: python -B llf_package.py <scratch dir> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO = 'candidate-lobby-lockers-b', 'source-lobby-lockers-b', 'handoff-lobby-lockers-b.json'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
STUDY = j(ART, 'preview-lobby-lockers')
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen candidate, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'blend', 'views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SUMS = {}
for nm, pre in (('preview-lobby-lockers', '36c6ddbf'), ('candidate-mess-bench-b', '765ea87c')):
    P = j(ART, nm); s = sha(j(P, 'SHA256SUMS.txt')); SUMS[nm] = s; assert s.startswith(pre), (nm, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, (nm, bad)
assert sha(j(WORK, 'data', 'pieces.npz')) == sha(j(STUDY, 'data', 'pieces_B.npz')), 'pieces differ from the chosen study B'
CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
FBXP = j(WORK, 'fbx', 'SM_TL26_Interior_Crew.fbx'); assert sha(FBXP) == CK['fbx']['SM_TL26_Interior_Crew']['candidate']['sha256']
shutil.copy2(FBXP, j(BLD, 'fbx', 'SM_TL26_Interior_Crew.fbx')); shutil.copy2(j(WORK, 'blend', 'TL26_lobby_lockers_b.blend'), j(BLD, 'blend', 'TL26_lobby_lockers_b.blend'))
STF = ['M1_full_look_now.png', 'M1_full_look_B.png', 'M1_close_look_now.png', 'M1_close_look_B.png']
for f in STF: shutil.copy2(j(STUDY, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
GRF = sorted(f for f in os.listdir(j(WORK, 'views', 'raw')) if f.startswith('M1_grey_') and f.endswith('.png')); assert len(GRF) == 8, GRF
for f in GRF: shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['LLF_full_before_after.png', 'LLF_close_before_after.png', 'LLF_grey_before_after.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('check.json', 'build-report.json', 'pieces.npz', 'collision-proposal.json', 'collision-diff.json'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
for f in ('layout.json', 'll_shots.json'): shutil.copy2(j(STUDY, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(WORK, 'llf_shots.json'), j(BLD, 'data', 'llf_shots.json'))
RS = json.load(open(j(STUDY, 'data', 'render-report.json'), encoding='utf-8')); REN = [r for r in RS['renders'] if r['file'] in STF]; assert len(REN) == 4, len(REN)
for t in ('prev', 'cand'): REN += [r for r in json.load(open(j(WORK, 'views', 'raw', 'render-report-%s.json' % t), encoding='utf-8'))['renders'] if r['file'] in GRF]
assert len(REN) == 12, len(REN)
json.dump({'renders': REN, 'note': 'M1_full_* / M1_close_*: the now / B frames of preview-lobby-lockers (same files; same builder r4_build_bl.py, same pieces). M1_grey_*: r4_build_bl.py, prev = current assembly, cand = this asset. Blender Cycles CPU, 64 samples, AgX, P0 preview lights, exposure 0; author renders, not client captures.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['ll_layout.py', 'll_check.py', 'll_cams.py', 'll_proj.py', 'll_shots.py', 'll_figs.py', 'll_package.py', 'ms_kit.py', 'r3_kit.py', 'b2_kit.py', 'k6_fbxio.py', 'r4_build_bl.py', 'runjob_t3.py',
           'llf_collision.py', 'llf_check.py', 'llf_shots.py', 'llf_figs.py', 'llf_package.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-lobby-lockers-b.md'), j(SRCD, 'README-lobby-lockers-b.md')): shutil.copy2(j(S, 'README-lobby-lockers-b.md'), dst)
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
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 lobby lockers at the rest cabin / duty room junction: B quick-grab niche (chosen) as the formal asset', 'author': 'Claude',
     'request': {'userMessage': '2026-12-02: "选 B" after preview-lobby-lockers (brief: one open quick-grab niche near the doorway holding one duty bag that comes out from the front, other doors flush; top meets the hull wall, toe recess, readable opening / taking positions; palette, footprint and walkway kept; bench, table, galley and helm seat as delivered)', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': SUMS,
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'editable': 'blend/TL26_lobby_lockers_b.blend',
                 'replace': {'fbx/SM_TL26_Interior_Crew.fbx': 'replaces candidate-mess-bench-b/fbx/SM_TL26_Interior_Crew.fbx (f96af800...): %d -> %d triangles, %d polygons equal to the base, %d removed (old lobby_lockers box), %d added; slot MI_TL26_Surface, UVMap + UV1, no new texture' % (FB['base']['triangles'], FB['candidate']['triangles'], FB['polygonsEqualToBase'], FB['polygonsRemoved'], FB['polygonsAdded'])},
                 'collision': {'proposal': 'data/collision-proposal.json', 'diff': 'data/collision-diff.json', 'summary': 'lobby_lockers replaced by %d per-element boxes (total %d); pull folds and backers enclosed in the closed cabinet; route margins new %s vs old %s' % (CO['added'], CO['counts']['total'], CO['routeMarginCm']['new'], CO['routeMarginCm']['old'])},
                 'figures': ['views/' + f for f in FIGS]},
     'materials': {'slot': 'MI_TL26_Surface', 'zones': {'liner': 'end panels, top, bottom', 'bulkhead': 'doors', 'graphite': 'kick plate, dividers, pull folds and backers', 'liner_tech': 'niche floor and back', 'alloy': 'niche sill', 'bunk': 'duty bag', 'gasket': 'bag grab loop'}},
     'checks': {'study': {k: CK['study'][k] for k in ('routes', 'footprint', 'wall', 'aisle', 'measured', 'mesh')}, 'fbx': {k: FB[k] for k in ('polygonsEqualToBase', 'polygonsRemoved', 'polygonsAdded', 'metaEqual', 'boundsDeviationCm')}, 'collision': CO, 'exported': CK['exported']},
     'cameras': {'full': 'standing (450, -255, 162) -> (255, -424, 80), hfov 70 (R3 in the duty room looking aft)', 'close': 'author (380, -285, 160) -> (262, -420, 105), hfov 55', 'note': 'not client cameras'},
     'knownLimits': ['no LOD', 'doors do not open (static flush panels); the cabinet interior is an empty cavity', 'the duty bag is static mesh in Interior_Crew; a pickup needs its own actor (its box lobby_duty_bag moves with it)',
                     'end panel / top / divider backs rely on crew_wall_port where they pass behind its face'],
     'engineering': ['import fbx/SM_TL26_Interior_Crew.fbx over f96af800 (normals imported, same slot, no new texture or material); Interior_Sample (91466bf9), HelmSeat and ArchiveCore unchanged',
                     'apply data/collision-proposal.json (%d boxes) or the diff in data/collision-diff.json' % CO['counts']['total'],
                     'suggested native check: add a Shipping capture at the standing camera above',
                     'rollback: candidate-mess-bench-b/fbx/SM_TL26_Interior_Crew.fbx and its data/collision-proposal.json']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('LLF_PACKAGE_OK', S256, len(rows) + 1)
