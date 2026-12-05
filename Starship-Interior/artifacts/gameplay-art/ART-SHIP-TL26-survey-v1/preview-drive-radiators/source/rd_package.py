# TL26 drive radiator study (Claude): freeze preview-drive-radiators once (<name>.building -> SHA256SUMS -> rename): views/ (two sheets) + views/raw/ (9 frames, render report),
# data/ (check, layout, pieces now / A / B, shots), source/ and README.md; writes the sibling source directory and the handoff. No FBX: a study for the choice, nothing exported.
# Usage: python -B rd_package.py <scratch dir (tl26b5)> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO, README = 'preview-drive-radiators', 'source-drive-radiators', 'handoff-drive-radiators.json', 'README-drive-radiators.md'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen preview, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
BASE = 'candidate-probe-latch-b'; P = j(ART, BASE); S256B = sha(j(P, 'SHA256SUMS.txt')); assert S256B.startswith('f02bf06b'), S256B
bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, bad
CK = json.load(open(j(WORK, 'check.json'), encoding='utf-8')); assert CK['verdict']['A']['pass'] and CK['verdict']['B']['pass']
TAGS = ('now', 'A', 'B'); RAW = sorted(['M1_%s_%s_%s.png' % (n, k, t) for t in TAGS for n, k in (('front_sb', 'look'), ('rear_port', 'look'), ('root', 'grey'), ('root_below', 'grey'))])
RWD = j(WORK, 'views', 'raw')
assert sorted(f for f in os.listdir(RWD) if f.endswith('.png')) == RAW, sorted(os.listdir(RWD))
for f in RAW: shutil.copy2(j(RWD, f), j(BLD, 'views', 'raw', f))
REN = []
for t in TAGS:
    rr = json.load(open(j(RWD, 'render-report-%s.json' % t), encoding='utf-8'))['renders']; rr = [r for r in rr if r['file'] in RAW]; assert len(rr) == 4, t; REN += rr
json.dump({'renders': REN, 'note': 'r4_build_bl.py render mode, prefix M1_; now = data/pieces_now.npz (candidate-probe-latch-b data/pieces.npz as is), A = data/pieces_A.npz, B = data/pieces_B.npz (the eight radiator pieces of SM_TL26_Hull_Crew replaced). '
           'look = material preview with the Xiyuan swatches at the two staging-p0 exterior cameras (same light, state and figure as the P0 previews); grey = one mid grey (linear 0.24, roughness 0.5) at the root camera (along the gap from aft and above) and the supplementary root_below camera (from below, ground hidden, exposure +0.7). Blender Cycles CPU, 64 samples, AgX, '
           '1280 x 720, exposure 0; author renders, not client captures.'}, open(j(BLD, 'views', 'raw', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
FIGS = ['RD_whole.png', 'RD_root.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
shutil.copy2(j(WORK, 'check.json'), j(BLD, 'data', 'check.json'))
for f in ('layout.json', 'pieces_A.npz', 'pieces_B.npz', 'pieces_now.npz'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(WORK, 'rd_shots.json'), j(BLD, 'data', 'rd_shots.json'))
SCRIPTS = ['rd_layout.py', 'rd_check.py', 'rd_cam.py', 'rd_figs.py', 'rd_package.py', 'b2_kit.py', 'cf_ras.py', 'r4_build_bl.py', 'runjob_t3.py']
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
LO = json.load(open(j(WORK, 'data', 'layout.json'), encoding='utf-8')); V = CK['versions']
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 drive-section side radiators (SM_TL26_Hull_Crew radiator_port / starboard with ribs, struts, feet) redesigned as one piece of equipment per side: A thin-wall pressed panel with a root header, B replaceable fins on a load-bearing spine. '
     'Whole-ship frames at the two staging-p0 exterior cameras and a root oblique in one grey, now / A / B. For the user to choose; the formal piece follows the choice', 'author': 'Claude',
     'request': {'userMessage': '2026-12-04: 下一批做 TL-26 两舷外置散热板，先交 A/B 同机位预览，选定后再出正式件；从 candidate-probe-latch-b 的累计装配起步；把板身、收边、撑杆和船体安装脚当成一件完整设备设计，让人看懂热从哪边送进板、板靠什么撑住；A 薄壁散热板（完整大面、根部集管、板内浅压流道、两端连续折边）；B 可换片式（少量宽片插进承力脊梁，斜看见片厚、片间空隙、脊梁怎样落到原支座）；沿用外轮廓、安装位置、配色和固定姿态，精度用在板根和接头；staging-p0 两原机位同光照交现状/A/B 整船原幅 + 同尺度板根斜视灰模；标明 CPU 预览，本轮到选图为止', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'base': {BASE: S256B, 'readOnly': True},
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'fbx': 'none (study)', 'figures': ['views/' + f for f in FIGS], 'frames': ['views/raw/' + f for f in RAW]},
     'now': {'what': LO['outline'], 'stations': LO['stations'], 'dropped': LO['dropped']},
     'versions': {'A': {'what': LO['A'], 'pieces': V['A']['pieces'], 'newTriangles': V['A']['newTriangles']}, 'B': {'what': LO['B'], 'pieces': V['B']['pieces'], 'newTriangles': V['B']['newTriangles']}},
     'checks': {t: {k: V[t][k] for k in V[t] if k not in ('pieces',)} for t in V}, 'verdict': CK['verdict'], 'pilotSightNow': CK['pilotSightNow'], 'outlineNow': CK['outlineNow'],
     'cameras': [{k: s_[k] for k in ('name', 'kind', 'grey', 'eye', 'target', 'hfov', 'state', 'people', 'exposure', 'noGround', 'tags', 'note') if k in s_} for s_ in json.load(open(j(WORK, 'rd_shots.json'), encoding='utf-8'))['shots']],
     'knownLimits': ['preview only: boxes, trapezoid pressings and 12 / 16-gon tubes, no chamfer, no weld or bolt detail; the pressed channels of A stand 2.5 cm proud of the current outer face, the B collars 1 cm',
                     'the drive-section skin is a facetted cylinder (44 cm facets at the equator): the 18 x 18 feet are let 1.2 cm in on a mean plane (facet deviation up to 0.65 cm) so they read as seated on every facet',
                     'the radiator pieces have no collision boxes in the P0 proposal and none are proposed here; nothing is exported until the choice', 'starboard is the mirror of port about y -270 with reversed winding'],
     'engineering': ['nothing to import: a study for the choice', 'after the choice: SM_TL26_Hull_Crew reissued over candidate-probe-latch-b with the eight radiator pieces replaced by the chosen version (both sides), FBX with the Hull_Crew export settings; the hull shell, nozzles, thrusters, reveals and roof units unchanged',
                     'collision: none for the radiators now; the formal piece should say whether the panel outline gets one thin box per side']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float); print('RD_PACKAGE_OK', S256, len(rows) + 1)
