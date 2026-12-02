# TL26 prep cold store A, formal (Claude): freeze the candidate once (<name>.building -> SHA256SUMS -> rename): fbx/ (SM_TL26_Interior_Sample.fbx), views/ (two
# before | after figures) + views/raw/ (four frames), data/ (layout, check, build report, render report, pieces, shots), source/ and README.md; writes the sibling source
# directory and the handoff file.
# Usage: python -B c2_cold_package.py <scratch dir> <work dir>
import sys, os, json, hashlib, shutil
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO = 'candidate-prep-cold-store-a', 'source-prep-cold-store-a', 'handoff-prep-cold-store-a.json'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
STUDY = j(ART, 'preview-prep-cold-store')
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen candidate, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SUMS = {}
for nm, pre in (('preview-prep-cold-store', '6003c239'), ('candidate-prep-wash-drain-a', 'a8fd6c08')):
    P = j(ART, nm); s = sha(j(P, 'SHA256SUMS.txt')); SUMS[nm] = s; assert s.startswith(pre), (nm, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, (nm, bad)
assert sha(j(WORK, 'data', 'pieces.npz')) == sha(j(STUDY, 'data', 'pieces_A.npz')), 'pieces differ from the chosen study A'
for f in os.listdir(j(WORK, 'views', 'raw')):
    assert sha(j(WORK, 'views', 'raw', f)) == sha(j(STUDY, 'views', 'raw', f)), f            # the frames are the study's own
CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
shutil.copy2(j(WORK, 'fbx', 'SM_TL26_Interior_Sample.fbx'), j(BLD, 'fbx', 'SM_TL26_Interior_Sample.fbx'))
for f in sorted(os.listdir(j(WORK, 'views', 'raw'))): shutil.copy2(j(WORK, 'views', 'raw', f), j(BLD, 'views', 'raw', f))
assert len(os.listdir(j(BLD, 'views', 'raw'))) == 4
for f in ('C2_starboard_before_after.png', 'C2_close_before_after.png'): shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('check.json', 'build-report.json', 'pieces.npz'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
for f in ('layout.json', 'c1_cold_shots.json'): shutil.copy2(j(STUDY, 'data', f), j(BLD, 'data', f))
RS = json.load(open(j(WORK, 'data', 'render-study.json'), encoding='utf-8'))
REN = [r for r in RS['renders'] if os.path.basename(r['file']) in os.listdir(j(WORK, 'views', 'raw'))]; assert len(REN) == 4, len(REN)
json.dump({'renders': REN, 'baseClientFrame': RS['baseClientFrame'], 'note': 'The now / A frames of preview-prep-cold-store (same files, SHA256 equal): this asset is the study A point for point. Blender Cycles CPU, 64 samples, AgX, batch 03 preview lights, exposure 0, doors closed; author renders, not client captures.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['c1_base.py', 'c1_cold_layout.py', 'c1_cold_check.py', 'c1_cold_shots.py', 'c2_cold_check.py', 'm1_build_bl.py', 't2_build_bl.py', 'runjob_t3.py', 'c2_cold_figs.py', 'c2_cold_package.py', 'b2_kit.py', 'k6_fbxio.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-prep-cold-a.md'), j(SRCD, 'README-prep-cold-a.md')): shutil.copy2(j(S, 'README-prep-cold-a.md'), dst)
assert not any('__pycache__' in dp for dp, dn, fn in os.walk(BLD))
rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn: p = j(dp, f); rows.append((os.path.relpath(p, BLD).replace('\\', '/'), sha(p)))
rows.sort(); open(j(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows)); os.rename(BLD, PKG); S256 = sha(j(PKG, 'SHA256SUMS.txt'))
FB = CK['fbx']['SM_TL26_Interior_Sample']
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 prep cold store: A flush insulated door (chosen) as the formal asset', 'author': 'Claude',
     'request': {'userMessage': '2026-12-01: "选 A" after preview-prep-cold-store; that brief: formal mesh after the choice; aisle, collision and neighbours kept, cabin materials', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': SUMS,
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC,
                 'replace': {'fbx/SM_TL26_Interior_Sample.fbx': 'replaces candidate-prep-wash-drain-a/fbx/SM_TL26_Interior_Sample.fbx (0cf67e37...): %d -> %d triangles, %d polygons equal to the base, slot MI_TL26_Surface unchanged' % (FB['base']['triangles'], FB['candidate']['triangles'], FB['polygonsEqualToBase'])},
                 'figures': ['views/C2_starboard_before_after.png', 'views/C2_close_before_after.png']},
     'checks': {'cold': {k: CK['cold'][k] for k in ('static', 'box', 'swing')}, 'fbx': {k: FB[k] for k in ('polygonsEqualToBase', 'polygonsRemoved', 'polygonsAdded', 'metaEqual', 'boundsDeviationCm')}, 'exported': CK['exported']},
     'collision': 'unchanged (all new points inside the prep_cold_store box of the collision proposal); door swing free to 95 degrees as before',
     'engineering': ['import fbx/SM_TL26_Interior_Sample.fbx over the wash-drain-A file (normals imported, same slot MI_TL26_Surface, no new texture or material); capture B2_05_prep_starboard, base frame Evidence/TL26Batch02/shipping/after/720/B2_05_prep_starboard_mat.png',
                     'this file contains rack faces B, glove ports A, drain board A and cold store A: import it instead of 0cf67e37 (no other Interior_Sample is needed)',
                     'rollback: candidate-prep-wash-drain-a/fbx/SM_TL26_Interior_Sample.fbx (keeps rack faces B, glove ports A and drain board A)']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('C2_PACKAGE_OK', S256, len(rows) + 1)
