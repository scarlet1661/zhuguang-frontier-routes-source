# TL26 sample module exterior A, formal (Claude): freeze the candidate once (<name>.building -> SHA256SUMS -> rename, retried on a transient lock): fbx/SM_TL26_Hull_Sample.fbx, blend/,
# views/ (before / after, eye-1 detail) + views/raw/ (now and formal material frames, formal grey frames), data/ (check, study rules on the formal pieces, split, build report, pieces,
# collision diff (no box change), frame comparison, the study layout, formal shots, render report), source/ and README.md; writes the sibling source directory and the handoff.
# Usage: python -B sxa_package.py <scratch dir (tl26b5)> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO, README = 'candidate-sample-exterior-a', 'source-sample-exterior-a', 'handoff-sample-exterior-a.json', 'README-sample-exterior-a.md'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
STUDY = j(ART, 'preview-sample-exterior'); HS = 'SM_TL26_Hull_Sample'; BLEND = 'TL26_sample_exterior_a.blend'
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen candidate, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'blend', 'views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SUMS = {}
for nm, pre in (('preview-sample-exterior', 'cd78bf6d'), ('candidate-helm-door-b', '541b0452'), ('candidate-b2-g3-exterior-works', None)):
    P = j(ART, nm); s = sha(j(P, 'SHA256SUMS.txt')); SUMS[nm] = s; assert pre is None or s.startswith(pre), (nm, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, (nm, bad)
CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
p = j(WORK, 'fbx', HS + '.fbx'); assert sha(p) == CK['fbx'][HS]['candidate']['sha256']; shutil.copy2(p, j(BLD, 'fbx', HS + '.fbx'))
assert sorted(os.listdir(j(WORK, 'blend'))) == [BLEND]; shutil.copy2(j(WORK, 'blend', BLEND), j(BLD, 'blend', BLEND))
SHOTS = ['eye1_whole', 'eye2_platform', 'aux_platform_deliver', 'aux_above']
RAW = sorted(['M1_%s_look_%s.png' % (s_, t) for s_ in SHOTS for t in ('now', 'cand')] + ['M1_eye1_wholeG_grey_cand.png', 'M1_eye2_platformG_grey_cand.png'])
assert sorted(f for f in os.listdir(j(WORK, 'views', 'raw')) if f.endswith('.png')) == RAW, sorted(os.listdir(j(WORK, 'views', 'raw')))
for f in RAW: shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
FIGS = ['SXA_before_after.png', 'SXA_eye1_detail.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('check.json', 'check-study-rules.json', 'split.json', 'build-report.json', 'pieces.npz', 'collision-diff.json', 'frame-compare.json', 'layout.json'):
    shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(WORK, 'sxa_shots.json'), j(BLD, 'data', 'sxa_shots.json'))
REN = []
for t in ('now', 'cand'): REN += [r for r in json.load(open(j(WORK, 'views', 'raw', 'render-report-%s.json' % t), encoding='utf-8'))['renders'] if r['file'] in RAW]
assert sorted(r['file'] for r in REN) == RAW, sorted(r['file'] for r in REN)
json.dump({'renders': REN, 'note': 'r4_build_bl.py render mode; now = the work copy pieces_now.npz written by sxa_layout.py = candidate-helm-door-b data/pieces.npz face for face (isNew cleared), cand = data/pieces.npz (formal). look = material preview with the Xiyuan swatches, grey = the study clay '
           '(for data/frame-compare.json). Blender Cycles CPU, 64 samples, AgX, P0 preview lights, exposure 0, 1280 x 720; author renders, not client captures. aux_platform_deliver poses port_cover t1 '
           'and probe deliver, SM_TL26_SampleCartridge follows SM_TL26_Probe_Head.'}, open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['sx_geo.py', 'sx_layout.py', 'sx_check.py', 'sx_figs.py', 'sx_package.py', 'b2_kit.py', 'k6_fbxio.py', 'r4_build_bl.py', 'runjob_t3.py', 'sxa_layout.py', 'sxa_check.py', 'sxa_figs.py', 'sxa_package.py']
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
FB = CK['fbx'][HS]; SP = json.load(open(j(WORK, 'data', 'split.json'), encoding='utf-8')); CO = CK['collision']
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 sample module exterior: A longitudinal carrier (chosen) as the formal asset (SM_TL26_Hull_Sample reissued)', 'author': 'Claude',
     'request': {'userMessage': '2026-12-03: "选 A" after preview-sample-exterior (brief: from the starboard whole-ship view the big round module reads as the sampling work module; on the service platform the hull shows '
                                'where the probe hands over the sample; A a body-hugging longitudinal carrier from the neck root along the module, landing at both ends, folding into the receiving port outer frame, '
                                'skins tucked into its edges; keep the round outline and the Xiyuan paint; keep port cover opening, full probe sweep, platform passage and the pilot sampling sight; formal mesh after the choice)', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': SUMS,
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'editable': 'blend/' + BLEND,
                 'replace': {'fbx/SM_TL26_Hull_Sample.fbx': 'replaces candidate-b2-g3-exterior-works/fbx/SM_TL26_Hull_Sample.fbx (d291e272...): %d -> %d triangles; all %d base polygons kept corner for corner, %d added (xa_spine, xa_flange, xa_knee, xa_frame, xa_bolt), none removed; same node, slot MI_TL26_Surface, UV layers and settings'
                             % (FB['base']['triangles'], FB['candidate']['triangles'], FB['polygonsEqualToBase'], FB['polygonsAdded'])},
                 'collision': {'diff': 'data/collision-diff.json', 'summary': 'no box added, removed or changed (candidate-helm-door-b proposal, %d boxes, stays): the outside of the sample hull has no box; a capsule anywhere on the service platform keeps >= %.1f cm from the new pieces' % (CO['counts']['total'], CO['reach']['minMarginCm'])},
                 'figures': ['views/' + f for f in FIGS]},
     'materials': {'slot': 'MI_TL26_Surface', 'zoneMap': SP['zoneMap'], 'newZones': SP['newZones'], 'newTexture': False},
     'geometry': {'layoutA': SP['layoutA'], 'sampling': SP['sampling'], 'deviationToStudy': SP['deviationToStudy'], 'trianglesStudy': SP['studyNewTriangles'], 'trianglesFormal': SP['newTriangles']},
     'checks': {'study': CK['study'], 'fbx': {k: FB[k] for k in FB if k != 'metaEqual'}, 'metaEqual': FB['metaEqual'], 'collision': CO, 'exported': CK['exported'], 'frameCompare': 'data/frame-compare.json'},
     'cameras': [{k: s_[k] for k in ('name', 'kind', 'eye', 'target', 'hfov', 'state', 'exposure', 'tags', 'note') if k in s_} for s_ in json.load(open(j(WORK, 'sxa_shots.json'), encoding='utf-8'))['shots']],
     'knownLimits': ['no LOD', 'the carrier is graphics only: no box (nobody reaches it); engineering may add one if a camera or tool needs it',
                     'from the whole-ship view the cylinder stretch of the spine runs close to the silhouette; the dome stretch and the face frame carry the read'],
     'engineering': ['import fbx/SM_TL26_Hull_Sample.fbx over d291e272 (normals imported, same slot MI_TL26_Surface, no new texture or material; zones graphite / ring / alloy already on the part)',
                     'collision: keep the current proposal (no change); data/collision-diff.json records why',
                     'suggested native check: a Shipping capture from the P0 exterior_front_starboard camera and one standing at the R4 end of the service platform looking at the receiving port; open the port cover and run the probe to deliver once',
                     'rollback: candidate-b2-g3-exterior-works/fbx/SM_TL26_Hull_Sample.fbx']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float); print('SXA_PACKAGE_OK', S256, len(rows) + 1)
