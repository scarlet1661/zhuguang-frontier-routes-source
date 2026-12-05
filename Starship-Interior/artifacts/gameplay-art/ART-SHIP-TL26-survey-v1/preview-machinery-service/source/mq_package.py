# TL26 machinery service study (Claude): freeze preview-machinery-service once (<name>.building -> SHA256SUMS -> rename): views/ (two sheets + plan) + views/raw/
# (9 frames, render report), data/ (check, layout, placements, pieces now / A / B / Bp, shots), source/ and README.md; writes the sibling source directory and the handoff.
# No FBX: a study for the choice. Usage: python -B mq_package.py <scratch dir (tl26b5)> <work dir>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO, README = 'preview-machinery-service', 'source-machinery-service', 'handoff-machinery-service.json', 'README-machinery-service.md'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen preview, source or handoff exists'
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
BASE = 'candidate-roof-covers-b'; P = j(ART, BASE); S256B = sha(j(P, 'SHA256SUMS.txt')); assert S256B.startswith('8bbc2969'), S256B
bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, bad
CK = json.load(open(j(WORK, 'check.json'), encoding='utf-8')); assert CK['verdict']['A']['pass'] and CK['verdict']['B']['pass']
SHOTS = {'now': ('door', 'inside'), 'A': ('door', 'inside', 'close'), 'B': ('door', 'inside', 'close', 'close_pulled')}
RAW = sorted('M1_%s_look_%s.png' % (n, t) for t, ns in SHOTS.items() for n in ns); RWD = j(WORK, 'views', 'raw')
missing = [f for f in RAW if not os.path.exists(j(RWD, f))]; assert not missing, missing
for f in RAW: shutil.copy2(j(RWD, f), j(BLD, 'views', 'raw', f))
REN = []
for t, ns in SHOTS.items():
    rr = json.load(open(j(RWD, 'render-report-%s.json' % t), encoding='utf-8'))['renders']; rr = [r for r in rr if r['file'] in RAW]; assert len(rr) == len(ns), (t, [r['file'] for r in rr]); REN += rr
json.dump({'renders': REN, 'note': 'r4_build_bl.py render mode, prefix M1_; now = data/pieces_now.npz (candidate-roof-covers-b data/pieces.npz as is), A = data/pieces_A.npz, B = data/pieces_B.npz (module latched; close_pulled poses it with placements state "pulled"). '
           'Material preview with the Xiyuan swatches, preview room point lights + sun + grey world, Blender Cycles CPU, 64 samples, AgX, 1280 x 720, exposure 0, machinery door open (door_machinery t1); author renders, not client captures.'},
          open(j(BLD, 'views', 'raw', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
FIGS = ['MQ_stations.png', 'MQ_close.png', 'MQ_plan.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
shutil.copy2(j(WORK, 'check.json'), j(BLD, 'data', 'check.json'))
for f in ('layout.json', 'placements.json', 'pieces_A.npz', 'pieces_B.npz', 'pieces_Bp.npz', 'pieces_now.npz'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(WORK, 'mq_shots.json'), j(BLD, 'data', 'mq_shots.json'))
SCRIPTS = ['mq_probe.py', 'mq_layout.py', 'mq_check.py', 'mq_plan.py', 'mq_figs.py', 'mq_package.py', 'b2_kit.py', 'cf_ras.py', 'r4_build_bl.py', 'runjob_t3.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for f in ('run_mq.ps1', 'run_mq_ab.ps1'): shutil.copy2(j(WORK, f), j(BLD, 'source', f)); shutil.copy2(j(WORK, f), j(SRCD, f))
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
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 machinery-room service equipment: a coolant pump group in a service bay cut into the inboard face of the port machine block (SM_TL26_Interior_Crew piece machine_port), seen from the door station and the inside station. '
     'A = fixed pump with a readable flow path (supply main -> handwheel valve -> axial suction eye; volute top outlet -> riser -> return run with lever valve + gauge towards the door side); B = pull-out service module on floor rails with a rear manifold / spigot seat, two keeper-pin hooks, +Y travel. For the user to choose; the formal part follows the choice', 'author': 'Claude',
     'request': {'userMessage': '2026-12-04: 做汐原「听澜」TL-26 机务舱的检修设备。先从玩家走到机务舱门口和进入舱内的两个正常站位看，盘点眼前已有的泵、阀、管路和可触及空间。挑一组在门口就能认出、走近又值得看清的设备。若门口只能看见端墙，就选实际可见的端墙设备，不把机构藏在墙后。'
                 '先交现状、A、B 的同机位原幅和一张近景。A 让人看懂液体从哪根主管进、经过哪个泵壳、从哪侧回去；B 采用可抽出的维修模块，把固定座、管接头、解锁和抽出方向设计完整。两版都按汐原原有配色和实际可用空间做，区别落实在模型结构上。列出视觉改动落在哪个现装分件，以及人站在哪里维修。等我选定再出正式件。驾驶椅、散热器、屋顶短背脊沿用已交版本。', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'base': {BASE: S256B, 'readOnly': True, 'interiorCrew': 'f6a1257a (candidate-canopy-inner-frame-a) as carried in the base pieces; helm seat, radiators A, roof ridge B unchanged'},
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'fbx': 'none (study)', 'figures': ['views/' + f for f in FIGS], 'frames': ['views/raw/' + f for f in RAW]},
     'inventory': {'room': LO['room'], 'now': LO['now'], 'stations': {'door': 'eye (-150, -270, 162) -> (-370, -300, 90) hfov 76, door open: end wall 35 %, machine_port inboard face 25 %, machine_starboard face 20 %', 'inside': 'eye (-290, -240, 162) -> (-300, -345, 95) hfov 76, 105 cm from the face'},
                   'choice': 'the inboard face (y -345) of machine_port: visible from the door, faced from the aisle; the end wall is not needed', 'useSuggested': LO['bay']['useSuggested']},
     'changedPart': {'part': 'SM_TL26_Interior_Crew', 'piece': 'machine_port', 'what': 'its +Y (inboard) face replaced by a face sheet with the bay opening; the other four faces kept; everything in the bay is new', 'bay': LO['bay']},
     'versions': {'A': {'what': LO['A'], 'newTriangles': V['A']['newTriangles'], 'byPart': V['A']['byPart'], 'service': LO['service']['A']}, 'B': {'what': LO['B'], 'newTriangles': V['B']['newTriangles'], 'byPart': V['B']['byPart'], 'service': LO['service']['B'], 'mechanism': V['B']['mechanism']}},
     'checks': {t: {k: V[t][k] for k in V[t] if k not in ('mechanism',)} for t in V}, 'verdict': CK['verdict'],
     'cameras': [{k: s_[k] for k in ('name', 'kind', 'eye', 'target', 'hfov', 'state', 'xf', 'exposure', 'tags', 'note') if k in s_} for s_ in json.load(open(j(WORK, 'mq_shots.json'), encoding='utf-8'))['shots']],
     'knownLimits': ['preview only: 12 / 16-gon cylinders and boxes, no bolts on the casing split, no labels, no hose / cable to the motor; the pump size (casing r 11, motor r 9.5) is a stand-in',
                     'the coolant-loop use is a design suggestion: nothing is defined in the P0 source for this room',
                     'B: the module is guided only by the two flat rails (no side guides); hooks are preview parts; the lift-off after the pull is stated, not posed',
                     'the room is lit by the P0 preview point light only (no client light fit); the face is graphite (sRGB 0.13) and may read darker in the client'],
     'engineering': ['nothing to import: a study for the choice', 'after the choice: SM_TL26_Interior_Crew reissued over f6a1257a with the machine_port face replaced and the chosen version added; B also needs SM_TL26_PV_ServiceModule -> a formal moving part + the two hooks with the placements states; per-element collision proposal (bay walls inside the block, lip / handle / module boxes)']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float); print('MQ_PACKAGE_OK', S256, len(rows) + 1)
