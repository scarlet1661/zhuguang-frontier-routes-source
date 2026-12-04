# TL26 probe service position study (Claude): freeze preview-probe-service once (<name>.building -> SHA256SUMS -> rename, retried on a transient lock):
# views/ (two sheets) + views/raw/ (7 frames), data/ (layout, placements, check, shots, render report, pieces_A / pieces_B), source/ and README.md; writes the sibling
# source directory and the handoff file. No FBX.
# Usage: python -B pr_package.py <scratch dir (tl26b5)> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
import numpy as np
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO, README = 'preview-probe-service', 'source-probe-service', 'handoff-probe-service.json', 'README-probe-service.md'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
BASE = j(ART, 'candidate-canopy-inner-frame-a')
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen preview, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
s = sha(j(BASE, 'SHA256SUMS.txt')); assert s.startswith('edd2d6b2'), s; BS = {'candidate-canopy-inner-frame-a': s}
bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(BASE, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(BASE, *f.split('/'))) != h]; assert not bad, bad
# the "now" scene is the base pieces unchanged (isNew cleared); A / B keep every base face (the straps and latch pins carry a new part name) and add theirs at the end
d0, d1 = np.load(j(BASE, 'data', 'pieces.npz')), np.load(j(WORK, 'data', 'pieces_now.npz'))
assert all(np.array_equal(d0[k], d1[k]) for k in ('n', 'pts', 'part', 'piece', 'zone')), 'now differs from the base'
for t in ('A', 'B'):
    dt = np.load(j(WORK, 'data', 'pieces_%s.npz' % t)); nb = len(d0['n']); pb = int(d0['n'].sum())
    assert np.array_equal(dt['n'][:nb], d0['n']) and np.array_equal(dt['pts'][:pb], d0['pts']) and all(np.array_equal(dt[k][:nb], d0[k]) for k in ('piece', 'zone')), t
    moved = dt['part'][:nb].astype(str) != d0['part'].astype(str); assert set(d0['piece'][moved].astype(str)) == {'carrier_strap', 'carrier_latch'} and set(dt['part'][:nb][moved].astype(str)) == {'SM_TL26_ProbeStrap'}, t
CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
WANT = sorted(['M1_reach_look_now.png', 'M1_reach_look_A.png', 'M1_reach_look_B.png', 'M1_obl_grey_A.png', 'M1_obl_grey_B.png', 'M1_oblC_grey_A.png', 'M1_oblC_grey_B.png'])
for f in WANT: shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['PR_reach.png', 'PR_oblique.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('layout.json', 'placements.json', 'check.json'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(WORK, 'pr_shots.json'), j(BLD, 'data', 'pr_shots.json'))
for t in ('A', 'B'): shutil.copy2(j(WORK, 'data', 'pieces_%s.npz' % t), j(BLD, 'data', 'pieces_%s.npz' % t))
REN = []
for t in ('now', 'A', 'B'): REN += [r for r in json.load(open(j(WORK, 'views', 'raw', 'render-report-%s.json' % t), encoding='utf-8'))['renders'] if r['file'] in WANT]
assert sorted(r['file'] for r in REN) == WANT, sorted(r['file'] for r in REN)
json.dump({'renders': REN, 'note': 'r4_build_bl.py render mode, prefix M1_; now = candidate-canopy-inner-frame-a data/pieces.npz unchanged, A / B = data/pieces_<tag>.npz (the new faces flagged isNew; the straps and latch pins '
           'carry the preview part name SM_TL26_ProbeStrap, B levers SM_TL26_ProbeLeverF / R). look = material preview with the Xiyuan swatches, grey = one clay material; obl shots pose data/placements.json '
           'states taken_off / taken_off_B and draw a person capsule at the standing point. Blender Cycles CPU, 64 samples, AgX, P0 preview lights, 1280 x 720, exposure 0; author renders, not client captures.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['pr_layout.py', 'pr_check.py', 'pr_figs.py', 'pr_package.py', 'cf_ras.py', 'b2_kit.py', 'r4_build_bl.py', 'runjob_t3.py']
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
SH = json.load(open(j(WORK, 'pr_shots.json'), encoding='utf-8'))['shots']; LO = json.load(open(j(WORK, 'data', 'layout.json'), encoding='utf-8')); PL = json.load(open(j(WORK, 'data', 'placements.json'), encoding='utf-8'))
V = CK['versions']; KEYS = ('newTris', 'pieces', 'joinsWithShip', 'unintendedJoins', 'joinsInside', 'restContactsCm', 'knucklesCm', 'turretRule', 'probeSweep', 'strapSweep', 'leverThrow', 'takeOffPath', 'routes', 'standingCapsule', 'reach', 'sight', 'minCross2', 'coplanar', 'criteria', 'passed')
LO = {k: v for k, v in LO.items() if k != 'base'}
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 probe service position: A rest seat and fixed side / B operator-side unlock and take-off, as previews for the choice; no formal mesh yet', 'author': 'Claude',
     'request': {'userMessage': '2026-12-04: probe service position study for TL-26. Start from the latest cumulative assembly, reuse the B2_01_service_reach standing point and the stowed pose. From the platform the player '
                 'must read where the stowed head rests, from which side it unlocks and which piece comes off. Use what the existing rest, wrist, cartridge and sample exterior A already explain. Two versions: A on the rest '
                 'seat and the fixed side, B on the operator-side unlock and take-off. Each: now / proposal full frame from the same standing point, plus one oblique grey model showing hand reach, contacts and take-off '
                 'direction. Existing lighting and true scale. Check the probe arm range and the standing clearance; state what is fixed and what rides along. If the original camera already suffices, say where and close. '
                 'Figures first, the formal piece after the choice.', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': BS,
     'editingBase': {'scene': 'candidate-canopy-inner-frame-a data/pieces.npz (whole current ship)', 'fbx': 'unchanged in this preview; the formal step reissues SM_TL26_ProbeMount and SM_TL26_Probe_Head and splits the straps (B: levers) per the chosen version'},
     'fixedAndMoving': {'fixedWithShip': ['SM_TL26_ProbeMount beam and pedestal (existing)', 'A: pr_a_post, pr_a_bar, pr_a_riser, pr_a_pad, pr_a_pad_rubber, pr_a_stop_back, pr_a_lug_front', 'B: pr_b_foot, pr_b_riser, pr_b_pad, pr_b_pad_rubber, pr_b_stop'],
                        'ridesOnTheHead': ['carrier_saddle, carrier, wrist_sleeve_rnd (existing)', 'pr_<a|b>_knuckle (A also pr_a_knuckle_pin)', 'SM_TL26_ProbeStrap: carrier_strap + carrier_latch, swing about the head hinge', 'B: SM_TL26_ProbeLeverF / R on the latch pins, then with the straps'],
                        'ridesOnTheForearm': ['wrist pin and wrist_pin_grip (existing): the whole head detaches there'], 'comesOff': ['SM_TL26_SampleCartridge with SM_TL26_CoreCarrier inside: -X out of the half-round saddle cut towards the player, then up']},
     'layout': LO, 'placements': PL, 'cameras': [{k: s_[k] for k in ('name', 'kind', 'eye', 'target', 'hfov', 'state', 'xf', 'people', 'exposure', 'tags', 'note') if k in s_} for s_ in SH],
     'checks': {'allPassed': CK['allPassed'], 'sightNow': CK['sightNow'], 'A': {k: V['A'][k] for k in KEYS if k in V['A']}, 'B': {k: V['B'][k] for k in KEYS if k in V['B']}},
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'figures': ['views/' + f for f in FIGS]},
     'engineering': ['nothing to import: previews only.',
                     'After the choice: SM_TL26_ProbeMount reissued with the fixed pieces (graphite + gasket zones), SM_TL26_Probe_Head with the hinge knuckles; the straps (and B levers) become their own parts with the hinge / throw in the mechanism table;',
                     'the collision proposal gets per-element boxes for the fixed pieces (A post, bar, riser, pad; B riser) at the formal step; nothing closes the R4 route (margin 6.3-7.3 cm to the capsule).']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float); print('PR_PACKAGE_OK', S256, len(rows) + 1)
