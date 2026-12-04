# TL26 helm door study (Claude): freeze preview-helm-door once (<name>.building -> SHA256SUMS -> rename, retried on a transient lock): views/ (five sheets)
# + views/raw/ (9 frames), data/ (layout, check, shots, render report, pieces_<tag>), source/ and README.md; writes the sibling source directory and the handoff file. No FBX.
# Usage: python -B dh_package.py <scratch dir (tl26b5)> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO, README = 'preview-helm-door', 'source-helm-door', 'handoff-helm-door.json', 'README-helm-door.md'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
BASE = j(ART, 'candidate-helm-side-locker-a')
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen preview, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
s = sha(j(BASE, 'SHA256SUMS.txt')); assert s.startswith('f97c3c8f'), s; BS = {'candidate-helm-side-locker-a': s}
bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(BASE, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(BASE, *f.split('/'))) != h]; assert not bad, bad
FC = sha(j(BASE, 'fbx', 'SM_TL26_Interior_Crew.fbx')); assert FC.startswith('12f4ad30'), FC
CK = json.load(open(j(WORK, 'check.json'), encoding='utf-8')); A, B, NOW = CK['A'], CK['B'], CK['now']
STOP = {'slideOpen': all(abs(V['slideOpen']['firstValue'] + 95.55) < 1e-6 and all('dh_pocket' in k for k in V['slideOpen']['firstPairs']) for V in (A, B)),
        'slideClose': all(abs(V['slideClose']['firstValue'] - 0.06) < 1e-6 for V in (A, B)),
        'closedClear': all(not V['staticFixedNewVsRest'] and not V['leafClosedVsRest'] for V in (A, B)),
        'width': all(V[k]['clearCm'] == 90.0 for V in (A, B, NOW) for k in ('widthClosed', 'widthOpen')),
        'mesh': all(v['coplanar']['maxOverlapMm2'] == 0.0 and v['minCross2'] > 1e-8 for V in (A, B) for v in V['mesh'].values()),
        'routes': all(r['marginCm'] >= min(NOW[key][k]['marginCm'], 3.0) for V in (A, B) for key in ('routesClosed', 'routesOpen') for k, r in V[key].items()),
        'sightB': B['sightClosed']['0.0']['pilotHead'] == '24 / 36' and A['sightClosed']['0.0']['pilotHead'] == '0 / 36'}
assert all(STOP.values()), STOP
TAGS = {'now': [('dh_r2', 'look')], 'now_half': [('dh_r2', 'look')], 'now_near': [('dh_edge', 'grey')], 'A': [('dh_r2', 'look')], 'A_half': [('dh_r2', 'look')], 'A_near': [('dh_edge', 'grey')],
        'B': [('dh_r2', 'look')], 'B_half': [('dh_r2', 'look')], 'B_near': [('dh_edge', 'grey')]}
WANT = sorted('M1_%s_%s_%s.png' % (sh, k, t) for t, L in TAGS.items() for sh, k in L)
for f in WANT: shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['DH_A.png', 'DH_B.png', 'DH_now.png', 'DH_A_section.png', 'DH_B_section.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('layout.json', 'check.json', 'dh_shots.json'): shutil.copy2(j(WORK, f), j(BLD, 'data', f))
for t in ('A', 'A_half', 'A_near', 'A_open', 'B', 'B_half', 'B_near', 'B_open'): shutil.copy2(j(WORK, t, 'data', 'pieces.npz'), j(BLD, 'data', 'pieces_%s.npz' % t))
REN = []
for t in TAGS: REN += [r for r in json.load(open(j(WORK, 'views', 'raw', 'render-report-%s.json' % t), encoding='utf-8'))['renders'] if r['file'] in WANT]
assert sorted(r['file'] for r in REN) == WANT, sorted(r['file'] for r in REN)
json.dump({'renders': REN, 'note': 'r4_build_bl.py render mode; now = candidate-helm-side-locker-a data/pieces.npz (now_half / now_near = the P0 leaf moved by -46.5 / -10, rebuilt by dh_layout.py), the variants = '
           'data/pieces_<tag>.npz (_half leaf at -46.5, _near at -10, _open at -93). Blender Cycles CPU, 64 samples, AgX, P0 preview lights, 1280 x 720; author renders, not client captures. dh_r2 material preview '
           'exposure 0, dh_edge grey exposure -1.3, the same for every tag.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['dh_layout.py', 'dh_check.py', 'dh_shots.py', 'dh_figs.py', 'dh_package.py', 'b2_kit.py', 'r4_build_bl.py', 'runjob_t3.py']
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
SH = json.load(open(j(WORK, 'dh_shots.json'), encoding='utf-8'))['shots']; LAY = json.load(open(j(WORK, 'layout.json'), encoding='utf-8'))
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 helm sliding door SM_TL26_DoorHelm (vestibule -> cockpit, bulkhead_helm): A / B for the choice; no formal mesh yet', 'author': 'Claude',
     'request': {'userMessage': '2026-12-03: next item the vestibule-to-cockpit sliding door SM_TL26_DoorHelm over the cumulative cockpit of candidate-helm-side-locker-a, player eye from R2_pilot of staging-p0 '
                 'data/layout.json; keep the existing opening, clear width and the 93 cm slide toward -Y. Two same-camera versions first. A a flush folded-skin door: from the vestibule see how the skin folds into '
                 'the leading edge and where it presses the seal when closed. B a door with a narrow vision window: see from the vestibule whether someone is in the cockpit, window frames with thickness on both '
                 'faces, real room in the wall pocket. Both: leaf, receiving frame and pocket mouth with real section thickness. Per version R2 standing closed and half-open full frames and one oblique grey of the '
                 'edge entering the frame; original lights, same exposure. Formal asset after the choice.', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': BS,
     'editingBase': {'SM_TL26_Interior_Crew': {'file': 'candidate-helm-side-locker-a/fbx/SM_TL26_Interior_Crew.fbx', 'sha256': FC}, 'scene': 'candidate-helm-side-locker-a data/pieces.npz'},
     'door': {'opening': [876, -315, 884, -225], 'headZ': 200, 'slide': [0, -93, 0], 'leafY': [-316.5, -223.5], 'leafZ': [0.6, 201.5], 'pocketBackY': -412, 'replaced': {'oldLeaf': LAY['oldLeaf'], 'oldJamb': LAY['oldJamb']}},
     'cameras': [{k: s[k] for k in ('name', 'kind', 'eye', 'target', 'hfov', 'exposure', 'tags', 'note')} for s in SH],
     'layout': {'cfg': LAY['cfg'], 'pull': LAY['pull'], 'window': LAY['window'], 'poses': LAY['poses']}, 'tags': LAY['tags'],
     'checks': {'verdict': STOP, 'A': {k: A[k] for k in ('slideOpen', 'slideClose', 'gapsClosed', 'gapsOpen', 'routesClosed', 'sightClosed')},
                'B': {k: B[k] for k in ('slideOpen', 'slideClose', 'gapsClosed', 'gapsOpen', 'routesClosed', 'sightClosed')}, 'now': {k: NOW[k] for k in ('routesClosed', 'sight')}},
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'figures': ['views/' + f for f in FIGS]},
     'engineering': ['nothing to import: previews only.',
                     'After the choice: SM_TL26_Interior_Crew reissued over candidate-helm-side-locker-a (12f4ad30) with the old leaf / 3 plain jamb returns removed and the jamb lips, wall pocket, head channel, '
                     'track rail, receiving frame, seals, floor guides and trims added; SM_TL26_DoorHelm reissued as the chosen leaf (B with its own moving glass part or zone), hanger trolleys added; mechanism '
                     'proposal keeps door_helm slide [0, -93, 0]; per-element collision proposals.',
                     'The opening, clear width 90 and travel are unchanged; R2_pilot margin 7.8 -> 7.7 (A) / 7.3 (B).']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('DH_PACKAGE_OK', S256, len(rows) + 1)
