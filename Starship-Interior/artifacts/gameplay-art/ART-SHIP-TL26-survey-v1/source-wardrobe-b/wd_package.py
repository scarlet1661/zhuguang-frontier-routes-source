# TL26 three-group refinement study (Claude): freeze preview-wardrobe-desk-stool once (<name>.building -> SHA256SUMS -> rename, retried on a transient lock): views/ (seven sheets + three
# schematics) + views/raw/ (26 frames), data/ (layout, check, cams_now, shots, render report, pieces_<tag> for the ten variant tags), source/ and README.md; writes the sibling source
# directory and the handoff file. No FBX.
# Usage: python -B wd_package.py <scratch dir> <work dir>
import sys, os, json, hashlib, shutil, time
import numpy as np
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO = 'preview-wardrobe-desk-stool', 'source-wardrobe-desk-stool', 'handoff-wardrobe-desk-stool.json'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
CREW, SAMP = j(ART, 'candidate-helm-jump-seat-b'), j(ART, 'candidate-prep-cold-store-a')
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen preview, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
BS = {}
for pk, pre in ((CREW, '4831d29f'), (SAMP, '48b3f9cb')):
    s = sha(j(pk, 'SHA256SUMS.txt')); assert s.startswith(pre), (pk, s); BS[os.path.basename(pk)] = s
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(pk, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(pk, *f.split('/'))) != h]; assert not bad, (pk, bad)
FC = sha(j(CREW, 'fbx', 'SM_TL26_Interior_Crew.fbx')); assert FC.startswith('05c34182'), FC
FS = sha(j(SAMP, 'fbx', 'SM_TL26_Interior_Sample.fbx')); assert FS.startswith('91466bf9'), FS
assert sha(j(CREW, 'data', 'pieces.npz')) == sha(j(WORK, 'data', 'pieces_now.npz')), 'base pieces differ from the frozen helm jump seat B'
A_, B_ = np.load(j(WORK, 'data', 'pieces_now.npz')), np.load(j(SAMP, 'data', 'pieces.npz'))
def part_faces(D, pt):
    p = D['part'].astype(str); off = np.r_[0, np.cumsum(D['n'])]; idx = np.flatnonzero(p == pt)
    return [(str(D['piece'][i]), D['pts'][off[i]:off[i + 1]].round(5).tobytes()) for i in idx]
assert part_faces(A_, 'SM_TL26_Interior_Sample') == part_faces(B_, 'SM_TL26_Interior_Sample'), 'Interior_Sample in the base differs from candidate-prep-cold-store-a'
CK = json.load(open(j(WORK, 'var', 'check.json'), encoding='utf-8')); assert CK['allPassed']
TAGS = ['WA', 'WAo', 'WB', 'WBo', 'DA', 'DB', 'SAu', 'SAp', 'SBu', 'SBp']
WANT = sorted(['M1_w_full_look_now.png', 'M1_w_obl_grey_now.png', 'M1_d_full_look_now.png', 'M1_d_obl_grey_now.png', 'M1_s_full_look_now.png', 'M1_s_obl_grey_now.png'] +
              ['M1_%s_%s_%s.png' % (sh, k, t) for t in TAGS for sh, k in ((t[0].lower() + '_full', 'look'), (t[0].lower() + '_obl', 'grey'))])
for f in WANT: shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['WD_wardrobe_full.png', 'WD_wardrobe_obl.png', 'WD_wardrobe_plan.png', 'WD_desk_full.png', 'WD_desk_obl.png', 'WD_desk_section.png', 'WD_stool_full.png', 'WD_stool_obl.png', 'WD_stool_plan.png']
for f in FIGS: shutil.copy2(j(WORK, 'figs', f), j(BLD, 'views', f))
for f in ('layout.json', 'check.json'): shutil.copy2(j(WORK, 'var', f), j(BLD, 'data', f))
shutil.copy2(j(WORK, 'wd_shots.json'), j(BLD, 'data', 'wd_shots.json')); shutil.copy2(j(WORK, 'data', 'cams_now.json'), j(BLD, 'data', 'cams_now.json'))
for t in TAGS: shutil.copy2(j(WORK, 'var', t, 'data', 'pieces.npz'), j(BLD, 'data', 'pieces_%s.npz' % t))
REN = []
for t in ['now'] + TAGS:
    REN += [r for r in json.load(open(j(WORK, 'views', 'raw', 'render-report-%s.json' % t), encoding='utf-8'))['renders'] if r['file'] in WANT]
assert sorted(r['file'] for r in REN) == WANT, sorted(r['file'] for r in REN)
json.dump({'renders': REN, 'note': 'r4_build_bl.py render mode; now = candidate-helm-jump-seat-b data/pieces.npz, the variants = data/pieces_<tag>.npz. Blender Cycles CPU, 64 samples, AgX, P0 preview lights, 1280 x 720; '
           'rest door open for the wardrobe shots, glass hidden; author renders, not client captures.'}, open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['wd_cams.py', 'wd_layout.py', 'wd_check.py', 'wd_shots.py', 'wd_figs.py', 'wd_package.py', 'ms_kit.py', 'r3_kit.py', 'b2_kit.py', 'r4_build_bl.py', 'runjob_t3.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, 'tl26b5', f), j(BLD, 'source', f)); shutil.copy2(j(S, 'tl26b5', f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-wardrobe-desk-stool.md'), j(SRCD, 'README-wardrobe-desk-stool.md')): shutil.copy2(j(S, 'tl26b5', 'README-wardrobe-desk-stool.md'), dst)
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
SH = {x['name']: x for x in json.load(open(j(WORK, 'wd_shots.json'), encoding='utf-8'))['shots']}; LAY = json.load(open(j(WORK, 'var', 'layout.json'), encoding='utf-8'))
CA = json.load(open(j(WORK, 'data', 'cams_now.json'), encoding='utf-8'))
def eye_stat(name, xy):
    for a in CA[name]['routeEyes']:
        if abs(a['eye'][0] - xy[0]) < 1e-6 and abs(a['eye'][1] - xy[1]) < 1e-6: return {k: a.get(k) for k in ('route', 'eye', 'shareOfAll', 'shareOfFacing', 'occluders', 'horizontalDistanceCm')}
def ck(t):
    r = CK[t]; o = {'routes': {k: v['marginToCapsuleCm'] for k, v in r['routes'].items()}, 'routesOk': r['routesOk'], 'routesExempt': r.get('routesExempt'), 'static': r['static']['ok'], 'internal': r['internal']['ok'],
                    'mesh': {'minCross2': r['mesh']['minCross2'], 'coplanarMaxMm2': float(r['mesh']['coplanar']['maxOverlapMm2'])}, 'ok': r['ok']}
    for k in ('liner', 'swing', 'knee', 'stool'):
        if k in r: o[k] = r[k]
    return o
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 three refinement groups for the choice (A / B each): rest cabin wardrobe, lab record desk, lab stool; no formal mesh yet', 'author': 'Claude',
     'request': {'userMessage': '2026-12-02: three groups, ten refinement items, A / B structure per group, the user picks per group, then formal pieces. Wardrobe (opposite the bunks, separate from lobby_lockers): '
                 'carcass ends to bulkhead / deck readable from the rest cabin entry, real door thickness with a thin folded edge and stop, flush when closed, pull / latch / hinge positions, hanging rod end '
                 'seats, a restraint strap under the clothes and room to take clothes; A one full-height light leaf, B linked bi-fold standing at the carcass side when open; judge the cost with the real aisle and bunks. '
                 'Record desk (keep the instruments, confirm the real orientation first): front edge and arm rest with a readable section and knee space, a record board pick up / put down / hold position plus a free '
                 'writing area, load path to the hull with hidden mount ends and cable entry; A wall cantilever, B one floor-standing folded leg joined to the board holder; the same board as scale. Stool by the analysis '
                 'bench: a thick cushion with a rounded front on a shell, shell to support, where the feet go, use and parked positions against bench / drawers / aisle; A single post with a foot ring, B bent-tube frame '
                 'with a low footrest and docking feet. Per group one 720p normal standing same-camera now / A / B comparison and one oblique grey of joints and use; reuse real cameras, else a standable point and record it. '
                 'Previews only; frozen packages read-only; desktop release and native acceptance by engineering; after the choice deliver per group, stacking in order on the same cumulative mesh', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': BS,
     'editingBase': {'SM_TL26_Interior_Crew': {'file': 'candidate-helm-jump-seat-b/fbx/SM_TL26_Interior_Crew.fbx', 'sha256': FC, 'groups': ['wardrobe']},
                     'SM_TL26_Interior_Sample': {'file': 'candidate-prep-cold-store-a/fbx/SM_TL26_Interior_Sample.fbx', 'sha256': FS, 'groups': ['lab_desk', 'lab_stool'], 'note': 'equal to the Interior_Sample faces carried in candidate-helm-jump-seat-b data/pieces.npz'}},
     'located': {'wardrobe': 'Interior_Crew piece wardrobe, P0 box x 60..162, y -152..-98, z 0..190, rest cabin starboard opposite the bunks (x -150..50, y -466..-360); rest door opening x 167.5, y -315..-225',
                 'lab_desk': 'Interior_Sample piece lab_desk, P0 box x -4.4..58, y 260..440, top 76 against the lab aft wall; lab_desk_screen x 2..8 faces +x, so the user is at x > 58 facing aft (kept)',
                 'lab_stool': 'Interior_Sample piece lab_stool, P0 12-sided prism x 283..317, y 275..309, z 0..55 in front of analysis_bench (x 334..393.4, y 121..345, top 90, a closed box to the deck: no legs, drawers or knee recess)'},
     'p0Conflicts': LAY['notes']['wardrobeConflictsInP0'],
     'cameras': {k: {kk: SH[k][kk] for kk in ('eye', 'target', 'hfov', 'note')} for k in SH},
     'cameraNote': 'no existing camera sees the wardrobe or the desk; LAB_bench_wide shows the stool 83 px wide. Full frames are standing route eyes (R3 start, R1_analyst neck exit), obliques are author grey views. Author cameras, not client cameras',
     'visibility': {'wardrobe': eye_stat('wardrobe', (-50.0, -305.0)), 'lab_desk': eye_stat('lab_desk', (250.0, 150.0)), 'lab_stool': eye_stat('lab_stool', (250.0, 150.0))},
     'layout': {t: LAY[t] for t in TAGS}, 'notes': LAY['notes'], 'checks': {t: ck(t) for t in TAGS}, 'routesNow': CK['now'],
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'figures': ['views/' + f for f in FIGS],
                 'currentStateFrames': ['views/raw/M1_w_full_look_now.png', 'views/raw/M1_d_full_look_now.png', 'views/raw/M1_s_full_look_now.png']},
     'engineering': ['nothing to import: previews only.',
                     'After the choice: wardrobe -> SM_TL26_Interior_Crew reissued over candidate-helm-jump-seat-b (05c34182) with per-element collision proposals and a door mechanism entry (A: rotate about z through (160.05, -152.9), 0..90 deg; B: fore leaf about (158.8, -151.1) 0..90 deg with the aft leaf folding -2t about the fold axis).',
                     'Desk and stool both change SM_TL26_Interior_Sample (over candidate-prep-cold-store-a 91466bf9): delivered one after the other, the second stacked on the first so it does not drop it; stool use / parked as placements.',
                     'Seat height 60 replaces the P0 55 (bench top 90). HelmSeat, JumpSeatPan and ArchiveCore are not touched']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('WD_PACKAGE_OK', S256, len(rows) + 1)
