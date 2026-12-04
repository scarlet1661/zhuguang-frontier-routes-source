# TL26 sample-module exterior study (Claude): freeze preview-sample-exterior once (<name>.building -> SHA256SUMS -> rename, retried on a transient lock):
# views/ (four sheets) + views/raw/ (12 frames), data/ (layout, check, shots, render report, pieces_A / pieces_B), source/ and README.md; writes the sibling
# source directory and the handoff file. No FBX.
# Usage: python -B sx_package.py <scratch dir (tl26b5)> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO, README = 'preview-sample-exterior', 'source-sample-exterior', 'handoff-sample-exterior.json', 'README-sample-exterior.md'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
BASE = j(ART, 'candidate-helm-door-b')
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen preview, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
s = sha(j(BASE, 'SHA256SUMS.txt')); assert s.startswith('541b0452'), s; BS = {'candidate-helm-door-b': s}
bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(BASE, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(BASE, *f.split('/'))) != h]; assert not bad, bad
# the "now" scene is the base pieces unchanged
import numpy as np
d0, d1 = np.load(j(BASE, 'data', 'pieces.npz')), np.load(j(WORK, 'data', 'pieces_now.npz'))
assert all(np.array_equal(d0[k], d1[k]) for k in ('n', 'pts', 'part', 'piece', 'zone')), 'now differs from the base'
CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8')); assert CK['passed'] == CK['total'] == 14, (CK['passed'], CK['total'])
SHOTS = ['eye1_whole', 'eye2_platform', 'aux_platform_deliver', 'aux_above']; TAGS = ['now', 'A', 'B']
WANT = sorted('M1_%s_grey_%s.png' % (sh, t) for sh in SHOTS for t in TAGS)
for f in WANT: shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['SX_%s.png' % sh for sh in SHOTS]
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('layout.json', 'check.json'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(WORK, 'sx_final_shots.json'), j(BLD, 'data', 'sx_shots.json'))
for t in ('A', 'B'): shutil.copy2(j(WORK, 'data', 'pieces_%s.npz' % t), j(BLD, 'data', 'pieces_%s.npz' % t))
REN = []
for t in TAGS: REN += [r for r in json.load(open(j(WORK, 'views', 'raw', 'render-report-%s.json' % t), encoding='utf-8'))['renders'] if r['file'] in WANT]
assert sorted(r['file'] for r in REN) == WANT, sorted(r['file'] for r in REN)
json.dump({'renders': REN, 'note': 'r4_build_bl.py render mode, kind grey (one clay material), prefix M1_; now = candidate-helm-door-b data/pieces.npz unchanged, A / B = data/pieces_<tag>.npz '
           '(the new triangles flagged isNew, part SM_TL26_Hull_Sample, pieces xa_* / xb_*). Blender Cycles CPU, 64 samples, AgX, P0 preview lights, 1280 x 720, exposure 0 for every tag; '
           'author renders, not client captures. aux_platform_deliver poses port_cover t1 and probe deliver, SM_TL26_SampleCartridge follows SM_TL26_Probe_Head.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['sx_geo.py', 'sx_layout.py', 'sx_check.py', 'sx_figs.py', 'sx_package.py', 'b2_kit.py', 'k6_fbxio.py', 'r4_build_bl.py', 'runjob_t3.py']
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
SH = json.load(open(j(WORK, 'sx_final_shots.json'), encoding='utf-8'))['shots']; LO = json.load(open(j(WORK, 'data', 'layout.json'), encoding='utf-8'))
V = CK['versions']
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 sample module exterior: A longitudinal carrier / B local embrace as grey previews for the choice; no formal mesh yet', 'author': 'Claude',
     'request': {'userMessage': '2026-12-03: next TL-26 art item. From the starboard whole-ship view the big round starboard module should read as the sampling work module; on the service platform '
                 'the hull structure should show where the probe hands over the sample. Establish the real current assembly (sample hull, neck, receiving port, probe, platform); keep the big round '
                 'outline and the Xiyuan paint; two lightweight grey versions with real thickness and readable assembly. A longitudinal carrier from the neck root along the module, landing at both '
                 'ends, folding into the receiving port outer frame, skins tucked into its edges. B two body-hugging arc ribs on the receiving-port segment from the module back toward the work side, '
                 'ends in platform-side supports, a removable arc inspection cover between them, enough continuous skin, rib ends not like hoops on a can. Two fixed eyes (original whole-ship exterior '
                 'view; player on the service platform looking at the port), now / A / B side by side, same light and focal length, labelled grey previews. Keep port cover opening, full probe sweep, '
                 'platform passage and the pilot sampling sight; reuse probe, platform, neck doors and helm door. Images first; formal mesh after the choice.', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': BS,
     'editingBase': {'scene': 'candidate-helm-door-b data/pieces.npz (whole current ship)', 'hullSampleFbx': 'unchanged in this preview; the formal step reissues SM_TL26_Hull_Sample over the current file'},
     'hull': LO['hull'], 'versions': {'A': {k: v for k, v in LO['A'].items()}, 'B': {k: v for k, v in LO['B'].items()}},
     'cameras': [{k: s_[k] for k in ('name', 'kind', 'eye', 'target', 'hfov', 'state', 'exposure', 'tags', 'note') if k in s_} for s_ in SH],
     'checks': {'passed': CK['passed'], 'total': CK['total'], 'list': CK['checks'], 'pilotSightNow': CK['pilotSightNow'],
                'A': {k: V['A'][k] for k in ('crossingsWithExisting', 'coverSweep', 'probeSweep', 'platformDistanceCm', 'routes', 'pilotSight', 'firstHits', 'coplanar')},
                'B': {k: V['B'][k] for k in ('crossingsWithExisting', 'coverSweep', 'probeSweep', 'platformDistanceCm', 'routes', 'pilotSight', 'firstHits', 'coplanar')}},
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'figures': ['views/' + f for f in FIGS]},
     'engineering': ['nothing to import: previews only.',
                     'After the choice: SM_TL26_Hull_Sample reissued with the chosen pieces (A: xa_spine / xa_flange / xa_knee / xa_frame / xa_bolt; B: xb_rib / xb_doubler / xb_support / xb_pin / '
                     'xb_cover / xb_cover_bolt / xb_cover_lug) in the existing Xiyuan zones, per-element collision proposals; the port cover, probe, platform, neck doors and helm door are unchanged.',
                     'Intended joins: new pieces are let 0.25-0.5 cm into the sample hull skin and bow face; A also lands its knee in the neck sample-side end ring (SM_TL26_Neck tube) and its frame '
                     'is pierced by the probe mount beam (SM_TL26_ProbeMount beam).']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float); print('SX_PACKAGE_OK', S256, len(rows) + 1)
