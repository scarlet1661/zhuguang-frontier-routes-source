# TL26 machinery starboard cabinet study (Claude): freeze preview-machinery-starboard once (<name>.building -> SHA256SUMS -> rename): views/ (four sheets + plan) + views/raw/
# (12 frames, render report), data/ (check, layout, placements, pieces now / A / B, shots), source/ and README.md; writes the sibling source directory and the handoff.
# No FBX: a study for the choice. Usage: python -B ms_package.py <scratch dir (tl26b5)> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO, README = 'preview-machinery-starboard', 'source-machinery-starboard', 'handoff-machinery-starboard.json', 'README-machinery-starboard.md'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen preview, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
BASE = 'candidate-machinery-module-b'; P = j(ART, BASE); S256B = sha(j(P, 'SHA256SUMS.txt')); assert S256B.startswith('8a25ea0c'), S256B
bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, bad
assert sha(j(P, 'data', 'pieces.npz')) == sha(j(WORK, 'data', 'pieces_base.npz')), 'base pieces differ'
CK = json.load(open(j(WORK, 'check.json'), encoding='utf-8')); assert CK['verdict']['A']['pass'] and CK['verdict']['B']['pass']
SHOTS = {'now': (('door', 'look'), ('oblique', 'look')), 'A': (('door', 'look'), ('oblique', 'look'), ('close_off', 'grey'), ('close_on', 'grey'), ('stand', 'look')), 'B': (('door', 'look'), ('oblique', 'look'), ('close_off', 'grey'), ('close_on', 'grey'), ('stand', 'look'))}
RAW = sorted('M1_%s_%s_%s.png' % (n, k, t) for t, ns in SHOTS.items() for n, k in ns); RWD = j(WORK, 'views', 'raw')
missing = [f for f in RAW if not os.path.exists(j(RWD, f))]; assert not missing, missing
for f in RAW: shutil.copy2(j(RWD, f), j(BLD, 'views', 'raw', f))
REN = []
for t, ns in SHOTS.items():
    rr = json.load(open(j(RWD, 'render-report-%s.json' % t), encoding='utf-8'))['renders']; rr = [r for r in rr if r['file'] in RAW]; assert len(rr) == len(ns), (t, [r['file'] for r in rr]); REN += rr
json.dump({'renders': REN, 'note': 'r4_build_bl.py render mode, prefix M1_; now = data/pieces_now.npz (candidate-machinery-module-b data/pieces.npz as is), A = data/pieces_A.npz, B = data/pieces_B.npz (isolator OFF as authored; close_on poses placements state "on", stand poses state "pulled" of the port module). '
           'Material preview with the Xiyuan swatches, preview room point lights + sun + grey world, Blender Cycles CPU, 64 samples, AgX, 1280 x 720, exposure 0, machinery door open (door_machinery t1); grey close-ups one clay grey with the moving parts in the person orange; author renders, not client captures.'},
          open(j(BLD, 'views', 'raw', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
FIGS = ['MS_door.png', 'MS_oblique.png', 'MS_close.png', 'MS_stand.png', 'MS_plan.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
shutil.copy2(j(WORK, 'check.json'), j(BLD, 'data', 'check.json'))
for f in ('layout.json', 'placements.json', 'pieces_A.npz', 'pieces_B.npz', 'pieces_now.npz'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(WORK, 'ms_shots.json'), j(BLD, 'data', 'ms_shots.json'))
SCRIPTS = ['mq_probe.py', 'ms_layout.py', 'ms_check.py', 'ms_plan.py', 'ms_figs.py', 'ms_package.py', 'b2_kit.py', 'cf_ras.py', 'r4_build_bl.py', 'runjob_t3.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for f in ('run_ms.ps1', 'cams0.json', 'cams1.json'): shutil.copy2(j(WORK, f), j(BLD, 'source', f)); shutil.copy2(j(WORK, f), j(SRCD, f))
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
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 machinery-room starboard cabinet: a power isolation station for the port pump group on the aisle-side face (y -195) of the starboard machine block (SM_TL26_Interior_Crew piece machine_starboard), seen from the door station and from the aisle turned to operate. '
     'A = flush isolation panel (folded sheet in a shallow recess; shaft boss + lever, coupler link in front of the hubs to a pointer over a ceramic quadrant: a parallelogram, the pointer turns with the lever); B = recessed operating niche (one folded plate carrying the isolator with lever in a guard ring, the conduit elbow and the harness clamp; the harness enters the cabinet through a gland nut in the plate). For the user to choose; the formal part follows the choice', 'author': 'Claude',
     'request': {'userMessage': '2026-12-04: 做汐原「听澜」TL-26 机务舱右舷机柜的两版选稿。以 candidate-machinery-module-b（57de9824）为累计基线，读取 data/layout.json、placements.json、collision-proposal.json，定位 machine_starboard。先从机务舱门口和实际过道站位看一遍，找出玩家进门看得见、站稳后手够得到的操作面。把右柜设计成左侧泵组的电源隔离位。'
                 'A 做齐平隔离面板，手柄、轴座、机械位置指针有明确连接，从斜侧能看出扳动手柄怎样带动指针。B 做内凹操作龛，把隔离柄、护圈、接线弯头和线束固定夹装在同一块折板上，能看清线束从哪里进入柜体。沿用汐原配色，把板厚、折边和安装关系做进模型。先交现状、A、B 的同机位门口原幅，再交从过道转身操作时的斜视，各附一张灰模近景。另用左泵抽到止挡的姿态确认人还能站在哪里。CPU 图标明来源。左泵和既有机构沿用已交版本。等我选定再出正式件。', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'base': {BASE: S256B, 'readOnly': True, 'interiorCrew': '39f04ec5 (candidate-machinery-module-b) as carried in the base pieces; port service module + hooks, radiators A, roof covers B, canopy inner frame A unchanged'},
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'fbx': 'none (study)', 'figures': ['views/' + f for f in FIGS], 'frames': ['views/raw/' + f for f in RAW]},
     'inventory': {'room': LO['room'], 'now': LO['now'], 'stations': LO['stations'], 'operatingFace': 'the aisle-side face y -195 of machine_starboard, x -335..-265 / z 90..150: seen from the door (the jamb hides x > -240), faced from the aisle at 55-60 cm, hand height 104-118'},
     'changedPart': {'part': 'SM_TL26_Interior_Crew', 'piece': 'machine_starboard', 'what': 'its -Y (aisle-side) face replaced by a face sheet with the opening; the other four faces kept; everything in the recess / niche is new', 'A': LO['A'], 'B': LO['B']},
     'versions': {'A': {'newTriangles': V['A']['newTriangles'], 'byPart': V['A']['byPart'], 'mechanism': V['A']['mechanism'], 'movingParts': ['SM_TL26_PV_IsoHandle', 'SM_TL26_PV_IsoLink', 'SM_TL26_PV_IsoPointer']},
                  'B': {'newTriangles': V['B']['newTriangles'], 'byPart': V['B']['byPart'], 'mechanism': V['B']['mechanism'], 'movingParts': ['SM_TL26_PV_IsoHandleB']}},
     'service': {'standing': LO['service'], 'A': V['A']['stand'], 'B': V['B']['stand']},
     'checks': {t: {k: V[t][k] for k in V[t] if k not in ('mechanism', 'stand')} for t in V}, 'verdict': CK['verdict'],
     'cameras': [{k: s_[k] for k in ('name', 'kind', 'eye', 'target', 'hfov', 'state', 'xf', 'people', 'tint', 'exposure', 'tags', 'note') if k in s_} for s_ in json.load(open(j(WORK, 'ms_shots.json'), encoding='utf-8'))['shots']],
     'knownLimits': ['preview only: 8 / 10 / 12-gon cylinders and boxes, no labels or engraving on the scale, no cable to the port pump: the isolator is the station, the circuit is implied',
                     'the hubs are let 0.1 cm into their shaft bosses and the crank pins pass through the link: the joints as modelled; the formal moving parts would carry the shaft as one piece',
                     'the room is lit by the P0 preview point light only (no client light fit); the face is graphite (sRGB 0.13) and may read darker in the client',
                     'the standing check is geometric (capsule r 32 at the operating point against the pulled module and the face): no animation'],
     'engineering': ['nothing to import: a study for the choice', 'after the choice: SM_TL26_Interior_Crew reissued over 39f04ec5 with the machine_starboard face replaced and the chosen version added; the handle (A: handle + link + pointer, B: handle) as formal moving parts with placements states off / on (+90 deg about +Y through (x -315, z 118)); collision proposal: machine_starboard split round the opening, lever / knob / ring boxes, a moving box for the handle']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float); print('MS_PACKAGE_OK', S256, len(rows) + 1)
