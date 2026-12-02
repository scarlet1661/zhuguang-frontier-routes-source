# TL26 prep glovebox glove ports, formal A (Claude): freeze the candidate once (<name>.building -> SHA256SUMS -> rename): fbx/ (SM_TL26_Interior_Sample.fbx), views/ (three
# before | after figures) + views/raw/ (eight frames), data/ (layout, check, build report, render report, pieces, shots), source/ and README.md; writes the sibling source
# directory and the handoff file.
# Usage: python -B g2_package.py <scratch dir> <work dir>
import sys, os, json, hashlib, shutil
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO = 'candidate-glovebox-glove-ports-a', 'source-glovebox-glove-ports-a', 'handoff-glovebox-glove-ports-a.json'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen candidate, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('fbx', 'views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SUMS = {}
for nm, pre in (('preview-glovebox-glove-ports', 'c9e8f9ce'), ('candidate-archive-cassette-faces-b', 'f9f940fa')):
    P = j(ART, nm); s = sha(j(P, 'SHA256SUMS.txt')); SUMS[nm] = s; assert s.startswith(pre), (nm, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, (nm, bad)
assert sha(j(WORK, 'data', 'pieces.npz')) == sha(j(ART, 'preview-glovebox-glove-ports', 'data', 'pieces_A.npz')), 'pieces differ from the chosen study A'
CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8')); assert CK['allPassed']
shutil.copy2(j(WORK, 'fbx', 'SM_TL26_Interior_Sample.fbx'), j(BLD, 'fbx', 'SM_TL26_Interior_Sample.fbx'))
RAW = j(WORK, 'views', 'raw'); REN = []
for f in sorted(os.listdir(RAW)):
    if f.startswith('render-report-'): REN += json.load(open(j(RAW, f), encoding='utf-8'))['renders']
    elif f.startswith('M1_') and f.endswith('.png'): shutil.copy2(j(RAW, f), j(BLD, 'views', 'raw', f))
assert len(os.listdir(j(BLD, 'views', 'raw'))) == 8 and len(REN) == 8, (os.listdir(j(BLD, 'views', 'raw')), len(REN))
for f in ('G2_gloves_before_after.png', 'G2_work_before_after.png', 'G2_grey_before_after.png'): shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('check.json', 'build-report.json', 'pieces.npz'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(S, 'wG', 'layout.json'), j(BLD, 'data', 'layout.json')); shutil.copy2(j(S, 'g2_shots.json'), j(BLD, 'data', 'g2_shots.json'))
json.dump({'renders': REN, 'note': 'Blender Cycles CPU, 4 threads, 64 samples, AgX; the two work cameras with the batch 03 preview lights, exposure 0, 1280 x 720; the grey views with a studio key and fill, one mid grey. Author renders, not client captures.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
SCRIPTS = ['g1_layout.py', 'g1_check.py', 'g2_check.py', 'g1_shots.py', 'g2_shots.py', 'm1_build_bl.py', 't2_build_bl.py', 'runjob_t3.py', 'g2_figs.py', 'g2_package.py', 'b2_kit.py', 'k6_fbxio.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-glove-ports-a.md'), j(SRCD, 'README-glove-ports-a.md')): shutil.copy2(j(S, 'README-glove-ports-a.md'), dst)
assert not any('__pycache__' in dp for dp, dn, fn in os.walk(BLD))
rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn: p = j(dp, f); rows.append((os.path.relpath(p, BLD).replace('\\', '/'), sha(p)))
rows.sort(); open(j(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows)); os.rename(BLD, PKG); S256 = sha(j(PKG, 'SHA256SUMS.txt'))
FB = CK['fbx']['SM_TL26_Interior_Sample']
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 prep glovebox: glove ports A (folded press ring, chosen) as the formal asset', 'author': 'Claude',
     'request': {'userMessage': '2026-12-01: "选 A" after preview-glovebox-glove-ports; that brief: formal asset after the choice; keep rack faces B, the bore, the glove pose and the work tray clearance; original materials and lighting', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': SUMS,
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC,
                 'replace': {'fbx/SM_TL26_Interior_Sample.fbx': 'replaces candidate-archive-cassette-faces-b/fbx/SM_TL26_Interior_Sample.fbx (cde74bbb...): %d -> %d triangles, %d polygons equal to the base, slot MI_TL26_Surface unchanged' % (FB['base']['triangles'], FB['candidate']['triangles'], FB['polygonsEqualToBase'])},
                 'figures': ['views/G2_gloves_before_after.png', 'views/G2_work_before_after.png', 'views/G2_grey_before_after.png']},
     'checks': {'ports': {k: CK['ports'][k] for k in ('static', 'bore', 'movable')}, 'fbx': {k: FB[k] for k in ('polygonsEqualToBase', 'polygonsRemoved', 'polygonsAdded', 'metaEqual', 'boundsDeviationCm')}},
     'collision': 'unchanged (the ports stay inside the prep_glovebox box of the collision proposal; nothing moves)',
     'engineering': ['import fbx/SM_TL26_Interior_Sample.fbx over the rack-faces-B file (normals imported, same slot MI_TL26_Surface, no new texture or material); capture B3_07_prep_gloves and B2_04_prep_work',
                     'rollback: candidate-archive-cassette-faces-b/fbx/SM_TL26_Interior_Sample.fbx (keeps the rack faces B)']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('G2_PACKAGE_OK', S256, len(rows) + 1)
