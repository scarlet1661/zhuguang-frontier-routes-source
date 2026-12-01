# TL26 archive cores (Claude): freeze the preview directory once (<name>.building -> SHA256SUMS -> rename): views/ (two figures), views/raw/ (nine unannotated frames),
# data/ (core spec, preview meshes, layer stacks, shots, render report), source/ and README.md; writes the sibling source directory and the handoff file. No FBX.
# Usage: python -B k1_package.py <scratch dir> <work dir>
import sys, os, json, hashlib, shutil
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO = 'preview-b9-archive-cores', 'source-b9-archive-cores', 'handoff-b9-archive-cores.json'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen preview, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('views', 'views/raw', 'data', 'data/cores', 'source'): os.makedirs(j(BLD, *d.split('/')))
G3 = j(ART, 'candidate-b3-g3-read-and-archive'); g3sum = sha(j(G3, 'SHA256SUMS.txt')); assert g3sum.startswith('591d7cd0'), g3sum
B8 = j(ART, 'candidate-b8-helm-seat-grey'); b8sum = sha(j(B8, 'SHA256SUMS.txt')); assert b8sum.startswith('46e24361'), b8sum
for P in (G3, B8):
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, bad
assert sha(j(WORK, 'data', 'placements.json')) == sha(j(G3, 'data', 'placements.json'))
RAW = j(WORK, 'views', 'raw'); REN = []
for f in sorted(os.listdir(RAW)):
    if f.startswith('render-report-'): REN += json.load(open(j(RAW, f), encoding='utf-8'))['renders']
    elif f.startswith('K1_') and f.endswith('.png'): shutil.copy2(j(RAW, f), j(BLD, 'views', 'raw', f))
assert len(REN) == 9 and len(os.listdir(j(BLD, 'views', 'raw'))) == 9, (len(REN), os.listdir(j(BLD, 'views', 'raw')))
for f in ('K1_near_now_A_B.png', 'K1_fracture_now_A_B.png'): shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
CD = j(WORK, 'cores')
for f in sorted(os.listdir(CD)): shutil.copy2(j(CD, f), j(BLD, 'data', 'cores', f))
SH = json.load(open(j(S, 'k1_shots.json'), encoding='utf-8')); SH['cores']['spec'] = 'data/cores/cores.json'; json.dump(SH, open(j(BLD, 'data', 'k1_shots.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
json.dump({'renders': REN, 'note': 'Blender Cycles CPU, 4 threads, 64 samples, AgX, the batch 03 preview lights, exposure 0; author previews, not client captures. now / A / B frames of one shot share camera, state, light, exposure and size; only the two cores differ.'},
          open(j(BLD, 'data', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
MC = json.load(open(j(CD, 'meshcheck.json'), encoding='utf-8')); assert all(v['ok'] for v in MC.values()), MC
SCRIPTS = ['k1_cores.py', 'k1_meshcheck.py', 'k1_shots.py', 'k1_build_bl.py', 'runjob_t3.py', 'k1_figs.py', 'k1_package.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for dst in (j(BLD, 'README.md'), j(BLD, 'source', 'README-archive-cores.md'), j(SRCD, 'README-archive-cores.md')): shutil.copy2(j(S, 'README-archive-cores.md'), dst)
assert not any('__pycache__' in dp for dp, dn, fn in os.walk(BLD))
rows = []
for dp, dn, fn in os.walk(BLD):
    for f in fn: p = j(dp, f); rows.append((os.path.relpath(p, BLD).replace('\\', '/'), sha(p)))
rows.sort(); open(j(BLD, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n').write(''.join('%s  %s\n' % (h, r) for r, h in rows)); os.rename(BLD, PKG); S256 = sha(j(PKG, 'SHA256SUMS.txt'))
H = {'schema': 'tl26-handoff/1', 'task': 'TL26-B9 archive cassette: master sample and control core, two material and shape previews (A / B) to choose from; no formal asset yet', 'author': 'Claude',
     'request': {'userMessage': '2026-12-01: read the assembly and samples of candidate-b3-g3-read-and-archive; camera B2_06_archive_near, cassette fully drawn, bars open; the current state and two versions at the same camera: A light laminated core whose side laminae continue on the fresh fracture, B dark fine-grained core with a light vein through the broken end; recognisably one stratum, told apart by the fracture; keep the drilled cylinder, refine the exposed fracture, chipped edges and real roughness; keep insert, bars, cassette and the original light; deliver the normal sampling distance and one fracture close view; private material and needed mesh only after the choice', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False},
     'base': {'assembly': REL + 'candidate-b3-g3-read-and-archive (SHA256SUMS ' + g3sum[:8] + '..., placements.json archive_full_bars_open)', 'ship': REL + 'candidate-b8-helm-seat-grey/data/pieces.npz (the current ship composite, SHA256SUMS ' + b8sum[:8] + '...)', 'samples': 'SM_TL26_SampleMain / SM_TL26_SampleControl of candidate-b3-g1-core-and-cradle (unchanged; replaced in the A / B frames only)'},
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'figures': ['views/K1_near_now_A_B.png', 'views/K1_fracture_now_A_B.png']},
     'engineering': ['nothing to import: previews only. After the choice: the two sample FBX reissued with the chosen core (game-level triangle count), a private rock material with its textures; insert, bars, cassette and placements stay']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1); print('K1_PACKAGE_OK', S256, len(rows) + 1)
