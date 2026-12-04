# TL26 canopy inner frame study (Claude): freeze preview-canopy-inner-frame once (<name>.building -> SHA256SUMS -> rename, retried on a transient lock):
# views/ (three sheets) + views/raw/ (9 frames), data/ (layout, check, shots, render report, pieces_A / pieces_B), source/ and README.md; writes the sibling
# source directory and the handoff file. No FBX.
# Usage: python -B cf_package.py <scratch dir (tl26b5)> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
import numpy as np
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO, README = 'preview-canopy-inner-frame', 'source-canopy-inner-frame', 'handoff-canopy-inner-frame.json', 'README-canopy-inner-frame.md'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
BASE = j(ART, 'candidate-sample-exterior-a')
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen preview, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
s = sha(j(BASE, 'SHA256SUMS.txt')); assert s.startswith('ffcea659'), s; BS = {'candidate-sample-exterior-a': s}
bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(BASE, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(BASE, *f.split('/'))) != h]; assert not bad, bad
# the "now" scene is the base pieces unchanged (isNew cleared); A / B keep every base face and add theirs at the end
d0, d1 = np.load(j(BASE, 'data', 'pieces.npz')), np.load(j(WORK, 'data', 'pieces_now.npz'))
assert all(np.array_equal(d0[k], d1[k]) for k in ('n', 'pts', 'part', 'piece', 'zone')), 'now differs from the base'
for t in ('A', 'B'):
    dt = np.load(j(WORK, 'data', 'pieces_%s.npz' % t)); nb = len(d0['n']); pb = int(d0['n'].sum())
    assert np.array_equal(dt['n'][:nb], d0['n']) and np.array_equal(dt['pts'][:pb], d0['pts']) and all(np.array_equal(dt[k][:nb], d0[k]) for k in ('part', 'piece', 'zone')), t
CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
SHOTS = [('fwd', 'look'), ('joint', 'look'), ('jointG', 'grey')]; TAGS = ['now', 'A', 'B']
WANT = sorted('M1_%s_%s_%s.png' % (sh, k, t) for sh, k in SHOTS for t in TAGS)
for f in WANT: shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['CF_forward.png', 'CF_forward_joint2x.png', 'CF_joint.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('layout.json', 'check.json'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(WORK, 'cf_shots.json'), j(BLD, 'data', 'cf_shots.json'))
for t in ('A', 'B'): shutil.copy2(j(WORK, 'data', 'pieces_%s.npz' % t), j(BLD, 'data', 'pieces_%s.npz' % t))
REN = []
for t in TAGS: REN += [r for r in json.load(open(j(WORK, 'views', 'raw', 'render-report-%s.json' % t), encoding='utf-8'))['renders'] if r['file'] in WANT]
assert sorted(r['file'] for r in REN) == WANT, sorted(r['file'] for r in REN)
json.dump({'renders': REN, 'note': 'r4_build_bl.py render mode, prefix M1_; now = candidate-sample-exterior-a data/pieces.npz unchanged, A / B = data/pieces_<tag>.npz (the new faces flagged isNew, part '
           'SM_TL26_Interior_Crew, pieces cf_a_* / cf_b_*). look = material preview with the Xiyuan swatches, grey = one clay material. Blender Cycles CPU, 64 samples, AgX, P0 preview lights, '
           '1280 x 720, exposure 0 for every tag; author renders, not client captures. Default mechanism states (helm seat forward).'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['cf_layout.py', 'cf_check.py', 'cf_ras.py', 'cf_figs.py', 'cf_package.py', 'b2_kit.py', 'r4_build_bl.py', 'runjob_t3.py']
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
SH = json.load(open(j(WORK, 'cf_shots.json'), encoding='utf-8'))['shots']; LO = json.load(open(j(WORK, 'data', 'layout.json'), encoding='utf-8'))
V = CK['versions']; KEYS = ('newTris', 'pieces', 'joinsWithShip', 'unintendedJoins', 'joinsInside', 'nearestOtherPiecesCm', 'crossingsWithGlass', 'minDistToGlassCm', 'forwardGlassPx', 'forwardGlassPxChange', 'sight', 'minCross2', 'coplanar', 'passed')
LO = {k: v for k, v in LO.items() if k != 'base'}
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 cockpit windshield inner frame: A one-piece shallow-fold mullions / B removable clamp frame as previews for the choice; no formal mesh yet', 'author': 'Claude',
     'request': {'userMessage': '2026-12-04: next TL-26 item, the cockpit windshield inner frame. A/B from the same cameras first, formal model after the choice. Look at TL26Batch04Scope/shipping/before/720/'
                 'r2-helm-forward.png; the focus is where the two wide slanted struts meet the round head above the console. Take parts from the current cumulative assembly and render with the current '
                 'helm; the old capture only locks the eye and locates the problem. A: one-piece shallow-fold mullions, the strut sections widen toward the joint and turn into the sill, the glass sits in on a '
                 'narrow seal lip. B: removable clamp frame, the outer support stays on the hull, inner clamp strips run along the window edges into a central node; show where the strips end and how they are '
                 'fixed. Real sections with plate thickness and joints, detail only where visible from the pilot distance. Keep the Xiyuan materials, the pilot eye and the glass openings; sample exterior A, '
                 'helm and seat as background. Two sets: pilot forward from the original camera now/A/B, and an oblique on the central joint at the same scale now/A/B. Judge forward at 720p native; also '
                 'compare the 78/81 sampling-zone points with the seat swivelled 80 deg and state any new occlusion. Label CPU or capture.', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': BS,
     'editingBase': {'scene': 'candidate-sample-exterior-a data/pieces.npz (whole current ship)', 'interiorCrewFbx': 'unchanged in this preview; the formal step reissues SM_TL26_Interior_Crew over the current file (1d676198)'},
     'layout': LO, 'cameras': [{k: s_[k] for k in ('name', 'kind', 'eye', 'target', 'hfov', 'state', 'exposure', 'tags', 'note') if k in s_} for s_ in SH],
     'checks': {'allPassed': CK['allPassed'], 'sightNow': CK['sightNow'], 'forwardGlassPxNow': CK['forwardGlassPxNow'], 'A': {k: V['A'][k] for k in KEYS}, 'B': {k: V['B'][k] for k in KEYS}},
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'figures': ['views/' + f for f in FIGS]},
     'engineering': ['nothing to import: previews only.',
                     'After the choice: SM_TL26_Interior_Crew reissued with the chosen pieces (A: cf_a_frame_* / cf_a_mullion_* / cf_a_collar / cf_a_sill_apron in bulkhead + gasket; B: cf_b_support_* '
                     'graphite, cf_b_strip_* alloy + gasket bead, cf_b_screw / cf_b_corner_block / cf_b_node_standoff / cf_b_node_bolt graphite, cf_b_node_ring alloy) in the existing Xiyuan zones; '
                     'the canopy glass, reveals and hull are unchanged; the new pieces stand at most ~6 cm proud of the liner / nose cap, the collision proposal is checked at the formal step.',
                     'Intended joins: A cf_a_collar is let into the nose cap liner disc; B cf_b_node_standoff likewise. Joins inside a version are welds / fasteners by design.']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float); print('CF_PACKAGE_OK', S256, len(rows) + 1)
