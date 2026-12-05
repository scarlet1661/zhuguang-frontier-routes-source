# TL26 roof covers study (Claude): freeze preview-roof-covers once (<name>.building -> SHA256SUMS -> rename): views/ (two sheets) + views/raw/ (9 frames, render report),
# data/ (check, layout, pieces now / A / B, shots), source/ and README.md; writes the sibling source directory and the handoff. No FBX: a study for the choice, nothing exported.
# Usage: python -B rc_package.py <scratch dir (tl26b5)> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO, README = 'preview-roof-covers', 'source-roof-covers', 'handoff-roof-covers.json', 'README-roof-covers.md'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen preview, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
BASE = 'candidate-drive-radiators-a'; P = j(ART, BASE); S256B = sha(j(P, 'SHA256SUMS.txt')); assert S256B.startswith('fbd21f40'), S256B
bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, bad
CK = json.load(open(j(WORK, 'check.json'), encoding='utf-8')); assert CK['verdict']['A']['pass'] and CK['verdict']['B']['pass']
TAGS = ('now', 'A', 'B'); RAW = sorted(['M1_%s_%s_%s.png' % (n, k, t) for t in TAGS for n, k in (('rear_port', 'look'), ('roof_close', 'look'), ('roof_side', 'grey'))])
RWD = j(WORK, 'views', 'raw')
missing = [f for f in RAW if not os.path.exists(j(RWD, f))]; assert not missing, missing      # the work dir also holds older frames of another stage: only the nine named frames are packed
for f in RAW: shutil.copy2(j(RWD, f), j(BLD, 'views', 'raw', f))
REN = []
for t in TAGS:
    rr = json.load(open(j(RWD, 'render-report-%s.json' % t), encoding='utf-8'))['renders']; rr = [r for r in rr if r['file'] in RAW]; assert len(rr) == 3, t; REN += rr
json.dump({'renders': REN, 'note': 'r4_build_bl.py render mode, prefix M1_; now = data/pieces_now.npz (candidate-drive-radiators-a data/pieces.npz as is), A = data/pieces_A.npz, B = data/pieces_B.npz (the four roof_unit pieces of SM_TL26_Hull_Crew replaced). '
           'look = material preview with the Xiyuan swatches at the staging-p0 exterior_rear_port camera (same light, state and figure as the P0 preview) and at the roof_close oblique; grey = one mid grey (linear 0.24, roughness 0.5) at the roof_side elevation. Blender Cycles CPU, 64 samples, AgX, '
           '1280 x 720, exposure 0; author renders, not client captures.'}, open(j(BLD, 'views', 'raw', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
FIGS = ['RC_whole.png', 'RC_close.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
shutil.copy2(j(WORK, 'check.json'), j(BLD, 'data', 'check.json'))
for f in ('layout.json', 'pieces_A.npz', 'pieces_B.npz', 'pieces_now.npz'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(WORK, 'rc_shots.json'), j(BLD, 'data', 'rc_shots.json'))
SCRIPTS = ['rc_probe.py', 'rc_layout.py', 'rc_check.py', 'rc_cam.py', 'rc_figs.py', 'rc_package.py', 'b2_kit.py', 'cf_ras.py', 'r4_build_bl.py', 'runjob_t3.py']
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
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 drive-section roof service covers (SM_TL26_Hull_Crew roof_unit_drive / roof_unit_aft with lids, x -520 / -820) redone as low service covers: A two independent low covers (hull-fitted plinth, down-folded lid skirt, flush pulls), '
     'B one short back ridge carrying two inset lids with their own seams. Whole-ship frame at the staging-p0 exterior_rear_port camera, an oblique close-up and a side elevation in one grey, now / A / B. For the user to choose; the formal FBX follows the choice', 'author': 'Claude',
     'request': {'userMessage': '2026-12-04: 做汐原「听澜」TL-26 动力舱顶两处检修盖的 A/B 选稿。底本用刚交付的 candidate-drive-radiators-a（07409d0f）里的累计 SM_TL26_Hull_Crew。用 views/raw/M1_rear_port_look_F.png 做现状对照。目标是 roof_unit_drive 和 roof_unit_aft，船体 X 约 −520、−820 cm。先查两处下面对应什么设备，再决定盖板大小、起盖方向和拉扣位置。如果源件只定义了设备罩，就把拟定用途标为设计建议。'
                 'A：两只独立的低矮检修盖。盖座顺圆壳贴合，盖面边缘向下折，齐平拉扣放在手能操作的一侧。日常检查的小盖和拆换用的大盖，从轮廓就能分开。B：用一段短背脊承托两块盖面。底座两端沿圆壳自然收平，大、小盖各有自己的分缝和拆卸方向。后斜看是一套设备，走近能看懂各自怎么打开。'
                 '交现状/A/B 后左舷 720p 同机位整船对照，再交同尺度斜上近景和盖座贴壳的侧面灰模。细节优先用在板厚、支承和收边。保留最新两舷散热板、双喷口和原船轮廓。本轮先交选图，等我选定再出正式 FBX。', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'base': {BASE: S256B, 'readOnly': True, 'referenceFrame': BASE + '/views/raw/M1_rear_port_look_F.png (pixel-identical camera, light and state to views/raw/M1_rear_port_look_now.png here)'},
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'fbx': 'none (study)', 'figures': ['views/' + f for f in FIGS], 'frames': ['views/raw/' + f for f in RAW]},
     'now': {'units': CK['oldUnits'], 'dropped': LO['dropped'], 'hull': LO['hull'], 'equipmentBelow': 'none defined: the P0 source (tl_layout.py) builds each roof unit as an alloy box + ceramic lid only; README rooms give the drive section no interior and the concept text names no equipment there', 'useSuggested': LO['useSuggested']},
     'versions': {'A': {'what': LO['A'], 'pieces': V['A']['pieces'], 'newTriangles': V['A']['newTriangles']}, 'B': {'what': LO['B'], 'pieces': V['B']['pieces'], 'newTriangles': V['B']['newTriangles']}},
     'checks': {t: {k: V[t][k] for k in V[t] if k not in ('pieces',)} for t in V}, 'verdict': CK['verdict'], 'pilotSightNow': CK['pilotSightNow'],
     'cameras': [{k: s_[k] for k in ('name', 'kind', 'grey', 'eye', 'target', 'hfov', 'state', 'people', 'exposure', 'noGround', 'tags', 'note') if k in s_} for s_ in json.load(open(j(WORK, 'rc_shots.json'), encoding='utf-8'))['shots']],
     'knownLimits': ['preview only: boxes over the hull surface (every cell planar, split at the crown ridge y -270 and the facet stations x -760 / -480) and 12-gon hinge knuckles; no chamfer on the lids, no bolt or label detail',
                     'the suggested uses (drive = change-out cover, aft = inspection cover) are design suggestions: nothing in the P0 source sits under the units',
                     'the roof units have no collision boxes in the P0 proposal and none are proposed here; nothing is exported until the choice', 'the covers are symmetric about the crown ridge y -270; the ridge rises about 2.7 deg towards the bow and the covers follow it'],
     'engineering': ['nothing to import: a study for the choice', 'after the choice: SM_TL26_Hull_Crew reissued over candidate-drive-radiators-a with the four roof_unit pieces replaced by the chosen version, FBX with the Hull_Crew export settings; the hull shell, radiators, nozzles, thrusters and reveals unchanged',
                     'collision: none for the roof units now; the formal piece should say whether the covers get one low box each']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float); print('RC_PACKAGE_OK', S256, len(rows) + 1)
