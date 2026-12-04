# TL26 canopy inner frame A, formal (Claude): freeze the candidate once (<name>.building -> SHA256SUMS -> rename, retried on a transient lock): fbx/SM_TL26_Interior_Crew.fbx, blend/,
# views/ (before / after, collar detail) + views/raw/ (formal frames, the now frames, the preview frames compared), data/ (check, study rules on the formal build, split, build report,
# pieces, collision diff, layout, shots, render report), source/ and README.md; writes the sibling source directory and the handoff.
# Usage: python -B cfa_package.py <scratch dir (tl26b5)> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO, README = 'candidate-canopy-inner-frame-a', 'source-canopy-inner-frame-a', 'handoff-canopy-inner-frame-a.json', 'README-canopy-inner-frame-a.md'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
PRE = j(ART, 'preview-canopy-inner-frame'); IC = 'SM_TL26_Interior_Crew'; BLEND = 'TL26_canopy_inner_frame_a.blend'
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen candidate, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'blend', 'views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SUMS = {}
for nm, pre in (('preview-canopy-inner-frame', '9264bb47'), ('candidate-sample-exterior-a', 'ffcea659'), ('candidate-helm-door-b', '541b0452')):
    P = j(ART, nm); s = sha(j(P, 'SHA256SUMS.txt')); SUMS[nm] = s; assert s.startswith(pre), (nm, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, (nm, bad)
CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
p = j(WORK, 'fbx', IC + '.fbx'); assert sha(p) == CK['fbx'][IC]['candidate']['sha256']; shutil.copy2(p, j(BLD, 'fbx', IC + '.fbx'))
assert sorted(os.listdir(j(WORK, 'blend'))) == [BLEND]; shutil.copy2(j(WORK, 'blend', BLEND), j(BLD, 'blend', BLEND))
RAW = sorted(['M1_fwd_look_cand.png', 'M1_joint_look_cand.png', 'M1_jointG_grey_cand.png', 'M1_walkin_look_cand.png', 'M1_walkin_look_now.png'])
assert sorted(f for f in os.listdir(j(WORK, 'views', 'raw')) if f.endswith('.png')) == RAW, sorted(os.listdir(j(WORK, 'views', 'raw')))
for f in RAW: shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
PRAW = ['M1_fwd_look_now.png', 'M1_joint_look_now.png']                     # the preview's now frames used in the before / after sheet (same base, cameras, script, samples)
for f in PRAW: shutil.copy2(j(PRE, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['CFA_before_after.png', 'CFA_collar.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('check.json', 'check-study-rules.json', 'split.json', 'build-report.json', 'pieces.npz', 'collision-diff.json', 'layout.json'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(WORK, 'cfa_shots.json'), j(BLD, 'data', 'cfa_shots.json'))
REN = []
for t in ('now', 'cand'): REN += [r for r in json.load(open(j(WORK, 'views', 'raw', 'render-report-%s.json' % t), encoding='utf-8'))['renders'] if r['file'] in RAW]
assert sorted(r['file'] for r in REN) == RAW, sorted(r['file'] for r in REN)
PR = [r for t in ('now',) for r in json.load(open(j(PRE, 'views', 'raw', 'render-report-now.json'), encoding='utf-8'))['renders'] if r['file'] in PRAW] if os.path.exists(j(PRE, 'views', 'raw', 'render-report-now.json')) else []
PR = PR or [r for r in json.load(open(j(PRE, 'data', 'render-report.json'), encoding='utf-8'))['renders'] if r['file'] in PRAW]
assert sorted(r['file'] for r in PR) == PRAW, PR
for r in PR: r['source'] = 'preview-canopy-inner-frame/views/raw/' + r['file'] + ' (copied; sha256 ' + sha(j(PRE, 'views', 'raw', r['file'])) + ')'
json.dump({'renders': REN + PR, 'note': 'r4_build_bl.py render mode; now = candidate-sample-exterior-a data/pieces.npz unchanged (pieces_now.npz, isNew cleared), cand = data/pieces.npz (formal). look = material preview '
           'with the Xiyuan swatches, grey = one clay material (compared with the preview grey frame in data/check.json frameCompare). Blender Cycles CPU, 64 samples, AgX, P0 preview lights, exposure 0, '
           '1280 x 720; author renders, not client captures. Default mechanism states (helm seat forward, helm door closed).'}, open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['cf_layout.py', 'cf_check.py', 'cf_ras.py', 'cf_figs.py', 'cf_package.py', 'cfa_split.py', 'cfa_check.py', 'cfa_figs.py', 'cfa_package.py', 'b2_kit.py', 'k6_fbxio.py', 'r4_build_bl.py', 'runjob_t3.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', README), j(SRCD, README)): shutil.copy2(j(S, README), dst)
assert not any('__pycache__' in dp for dp, dn, fn in os.walk(BLD))
rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn: q = j(dp, f); rows.append((os.path.relpath(q, BLD).replace('\\', '/'), sha(q)))
rows.sort(); open(j(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows))
for k in range(10):
    try: os.rename(BLD, PKG); break
    except PermissionError:
        if k == 9: raise
        time.sleep(3)
S256 = sha(j(PKG, 'SHA256SUMS.txt'))
FB = CK['fbx'][IC]; SP = CK['split']; LO = json.load(open(j(WORK, 'data', 'layout.json'), encoding='utf-8'))
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 cockpit windshield inner frame: A one-piece shallow-fold mullions (chosen) as the formal asset (SM_TL26_Interior_Crew reissued)', 'author': 'Claude',
     'request': {'userMessage': '2026-12-04: "A" after preview-canopy-inner-frame (the user first wrote "选 B", interrupted it and answered "A"); brief: A one-piece shallow-fold mullions whose sections widen '
                                'into the joint and turn into the sill, the glass seated on a narrow seal lip; keep the Xiyuan materials, the pilot eye and the glass openings; formal mesh after the choice', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': SUMS,
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'editable': 'blend/' + BLEND,
                 'replace': {'fbx/SM_TL26_Interior_Crew.fbx': 'replaces candidate-helm-door-b/fbx/SM_TL26_Interior_Crew.fbx (1d676198...): %d -> %d triangles; all %d base polygons kept corner for corner, %d added '
                             '(cf_a_frame_port / top / starboard, cf_a_mullion_stbd_top / top_port, cf_a_collar, cf_a_sill_apron), none removed; same node, slot MI_TL26_Surface, UV layers and settings'
                             % (FB['base']['triangles'], FB['candidate']['triangles'], FB['polygonsEqualToBase'], FB['polygonsAdded'])},
                 'collision': {'diff': 'data/collision-diff.json', 'summary': 'no box added, removed or changed (candidate-helm-door-b proposal, 241 boxes, stays): no box reaches the canopy liner or the nose cap liner the frame sits on'},
                 'figures': ['views/' + f for f in FIGS]},
     'materials': {'slot': 'MI_TL26_Surface', 'newZones': SP['newZones'], 'newTexture': False, 'zonesAlreadyOnPart': True},
     'geometry': {'A': LO['A'], 'collarRimV': LO['overrides'], 'changeToPreview': SP['changeToStudy'], 'triangles': SP['newTriangles']},
     'checks': {'study': CK['study'], 'fbx': {k: FB[k] for k in FB if k != 'metaEqual'}, 'metaEqual': FB['metaEqual'], 'collision': CK['collision'], 'exported': CK['exported'], 'frameCompare': CK['frameCompare']},
     'cameras': [{k: s_[k] for k in ('name', 'kind', 'eye', 'target', 'hfov', 'state', 'exposure', 'tags', 'note') if k in s_} for s_ in json.load(open(j(WORK, 'cfa_shots.json'), encoding='utf-8'))['shots']],
     'knownLimits': ['no LOD', 'graphics only: no collision box (the canopy has none)', 'screw-free one-piece frame: no seam to service the glass from inside (the user chose A over the removable B)'],
     'engineering': ['import fbx/SM_TL26_Interior_Crew.fbx over 1d676198 (normals imported, same slot MI_TL26_Surface, no new texture or material; zones bulkhead / gasket already on the part)',
                     'collision: keep the current proposal (no change); data/collision-diff.json records why',
                     'suggested native check: a Shipping capture from the r2-helm-forward camera (seated pilot eye (1012, -230, 120) -> (1400, -230, 130), hfov 76) at 720p, and the helm seat swivelled 80 deg to the sampling zone',
                     'rollback: candidate-helm-door-b/fbx/SM_TL26_Interior_Crew.fbx']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float); print('CFA_PACKAGE_OK', S256, len(rows) + 1)
