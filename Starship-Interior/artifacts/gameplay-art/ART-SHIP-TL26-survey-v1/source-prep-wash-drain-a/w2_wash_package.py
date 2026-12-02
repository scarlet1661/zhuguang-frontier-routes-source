# TL26 prep wash station drain board A, formal (Claude): freeze the candidate once (<name>.building -> SHA256SUMS -> rename): fbx/ (SM_TL26_Interior_Sample.fbx), views/ (three
# before | after figures) + views/raw/ (six frames), data/ (layout, check, build report, render report, pieces, shots), source/ and README.md; writes the sibling source
# directory and the handoff file.
# Usage: python -B w2_wash_package.py <scratch dir> <work dir>
import sys, os, json, hashlib, shutil
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO = 'candidate-prep-wash-drain-a', 'source-prep-wash-drain-a', 'handoff-prep-wash-drain-a.json'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen candidate, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SUMS = {}
for nm, pre in (('preview-prep-wash-drain', '8d77b1f4'), ('candidate-glovebox-glove-ports-a', '5548dc2f')):
    P = j(ART, nm); s = sha(j(P, 'SHA256SUMS.txt')); SUMS[nm] = s; assert s.startswith(pre), (nm, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, (nm, bad)
assert sha(j(WORK, 'data', 'pieces.npz')) == sha(j(ART, 'preview-prep-wash-drain', 'data', 'pieces_A.npz')), 'pieces differ from the chosen study A'
for f in os.listdir(j(WORK, 'views', 'raw')):
    assert sha(j(WORK, 'views', 'raw', f)) == sha(j(ART, 'preview-prep-wash-drain', 'views', 'raw', f)), f            # the frames are the study's own
CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
shutil.copy2(j(WORK, 'fbx', 'SM_TL26_Interior_Sample.fbx'), j(BLD, 'fbx', 'SM_TL26_Interior_Sample.fbx'))
for f in sorted(os.listdir(j(WORK, 'views', 'raw'))): shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
assert len(os.listdir(j(BLD, 'views', 'raw'))) == 6
for f in ('W2_starboard_before_after.png', 'W2_close_top_before_after.png', 'W2_close_rim_before_after.png'): shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('check.json', 'build-report.json', 'pieces.npz'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(S, 'wW', 'layout.json'), j(BLD, 'data', 'layout.json')); shutil.copy2(j(S, 'w1_wash_shots.json'), j(BLD, 'data', 'w1_wash_shots.json'))
REN = json.load(open(j(WORK, 'data', 'render-study.json'), encoding='utf-8'))['renders']
json.dump({'renders': REN, 'note': 'The now / A frames of preview-prep-wash-drain (same files, SHA256 equal): this asset is the study A point for point. Blender Cycles CPU, 64 samples, AgX, batch 03 preview lights, exposure 0; author renders, not client captures. The demo core is shown for scale only.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['w1_wash_layout.py', 'w1_wash_check.py', 'w2_wash_check.py', 'w1_wash_shots.py', 'm1_build_bl.py', 't2_build_bl.py', 'runjob_t3.py', 'w2_wash_figs.py', 'w2_wash_package.py', 'b2_kit.py', 'k6_fbxio.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-prep-wash-a.md'), j(SRCD, 'README-prep-wash-a.md')): shutil.copy2(j(S, 'README-prep-wash-a.md'), dst)
assert not any('__pycache__' in dp for dp, dn, fn in os.walk(BLD))
rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn: p = j(dp, f); rows.append((os.path.relpath(p, BLD).replace('\\', '/'), sha(p)))
rows.sort(); open(j(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows)); os.rename(BLD, PKG); S256 = sha(j(PKG, 'SHA256SUMS.txt'))
FB = CK['fbx']['SM_TL26_Interior_Sample']
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 prep wash station: drain board A (chosen) as the formal asset', 'author': 'Claude',
     'request': {'userMessage': '2026-12-01: "选 A" after preview-prep-wash-drain; that brief: formal asset after the choice; cold store, glove ports, archive rack, aisle and collision kept', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': SUMS,
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC,
                 'replace': {'fbx/SM_TL26_Interior_Sample.fbx': 'replaces candidate-glovebox-glove-ports-a/fbx/SM_TL26_Interior_Sample.fbx (6e0c0990...): %d -> %d triangles, %d polygons equal to the base, slot MI_TL26_Surface unchanged' % (FB['base']['triangles'], FB['candidate']['triangles'], FB['polygonsEqualToBase'])},
                 'figures': ['views/W2_starboard_before_after.png', 'views/W2_close_top_before_after.png', 'views/W2_close_rim_before_after.png']},
     'checks': {'wash': {k: CK['wash'][k] for k in ('static', 'closure', 'drain', 'box')}, 'fbx': {k: FB[k] for k in ('polygonsEqualToBase', 'polygonsRemoved', 'polygonsAdded', 'metaEqual', 'boundsDeviationCm')}, 'demoCoreExported': CK['demoCoreExported']},
     'collision': 'unchanged (inside the prep_wash box of the collision proposal); the drain board is part of the bench mesh, no own collision',
     'engineering': ['import fbx/SM_TL26_Interior_Sample.fbx over the glove-ports-A file (normals imported, same slot MI_TL26_Surface, no new texture or material); capture B2_05_prep_starboard',
                     'rollback: candidate-glovebox-glove-ports-a/fbx/SM_TL26_Interior_Sample.fbx (keeps rack faces B and glove ports A)']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('W2_PACKAGE_OK', S256, len(rows) + 1)
