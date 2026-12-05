# TL26 machinery-room pump-group handover study (Claude): freeze preview-machinery-handover once (<name>.building -> SHA256SUMS -> rename): views/ (three sheets + plan + section)
# + views/raw/ (13 frames, render report), data/ (check, views, layout, placements, pieces now / A / B, shots), source/ and README.md; writes the sibling source directory and the handoff.
# No FBX: a study for the choice. Usage: python -B mh_package.py <scratch dir (tl26b5)> <work dir (wMH)> <base work dir (wMSB)>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK, BWORK = sys.argv[1:4]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO, README = 'preview-machinery-handover', 'source-machinery-handover', 'handoff-machinery-handover.json', 'README-machinery-handover.md'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen preview, source or handoff exists'
BASES = {}
for base, pre in (('candidate-machinery-starboard-b', 'abe48add'), ('candidate-machinery-module-b', '8a25ea0c')):
    P = j(ART, base); s = sha(j(P, 'SHA256SUMS.txt')); assert s.startswith(pre), (base, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, bad
    BASES[base] = s
BASE = 'candidate-machinery-starboard-b'; assert sha(j(ART, BASE, 'data', 'pieces.npz')) == sha(j(BWORK, 'data', 'pieces.npz')), 'base pieces differ'
assert sha(j(ART, BASE, 'data', 'placements.json')) == sha(j(BWORK, 'data', 'placements.json')), 'base placements differ'
CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8')); assert CK['verdict']['A']['pass'] and CK['verdict']['B']['pass']
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SHOTS = {'now': (('door_now', 'look'), ('aisle_now', 'look')), 'A': (('door_a', 'look'), ('aisle_a', 'look'), ('door_a_stowed', 'look'), ('side_a', 'grey'), ('stand_a', 'look')),
         'B': (('door_b', 'look'), ('aisle_b', 'look'), ('door_b_parked', 'look'), ('door_b_landed', 'look'), ('side_b', 'grey'), ('stand_b', 'look'))}
RAW = sorted('M1_%s_%s_%s.png' % (n, k, t) for t, ns in SHOTS.items() for n, k in ns); RWD = j(WORK, 'views', 'raw')
missing = [f for f in RAW if not os.path.exists(j(RWD, f))]; assert not missing, missing
SHJ = json.load(open(j(WORK, 'mh_shots.json'), encoding='utf-8'))['shots']; VW = json.load(open(j(WORK, 'data', 'views.json'), encoding='utf-8')); assert sorted(VW) == sorted(s_['name'] for s_ in SHJ), 'views.json is not the final shot list'
for f in RAW: shutil.copy2(j(RWD, f), j(BLD, 'views', 'raw', f))
REN = []
for t, ns in SHOTS.items():
    rr = json.load(open(j(RWD, 'render-report-%s.json' % t), encoding='utf-8'))['renders']; rr = [r for r in rr if r['file'] in RAW]; assert len(rr) == len(ns), (t, [r['file'] for r in rr])
    for r in rr:
        s_ = next(x for x in SHJ if 'M1_%s_%s_%s.png' % (x['name'], x['kind'], t) == r['file']); assert r['eyeUECm'] == s_['eye'] and r['targetUECm'] == s_['target'] and r['hfov'] == s_['hfov'] and r['placement'] == s_['xf'], r['file']
    REN += rr
json.dump({'renders': REN, 'note': 'r4_build_bl.py render mode, prefix M1_; now = data/pieces_now.npz (candidate-machinery-starboard-b data/pieces.npz as is), A = data/pieces_A.npz, B = data/pieces_B.npz; every frame poses one placements state (data/placements.json). '
           'Material preview with the Xiyuan swatches, preview room point lights + sun + grey world, Blender Cycles CPU, 64 samples, AgX, 1280 x 720, exposure 0, machinery door open (door_machinery t1); grey side obliques one clay grey with the lift parts in the person orange; author renders, not client captures.'},
          open(j(BLD, 'views', 'raw', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
FIGS = ['MH_compare.png', 'MH_bearing.png', 'MH_space.png', 'MH_plan.png', 'MH_section.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('check.json', 'views.json', 'layout.json', 'placements.json', 'pieces_A.npz', 'pieces_B.npz', 'pieces_now.npz'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(WORK, 'mh_shots.json'), j(BLD, 'data', 'mh_shots.json'))
SCRIPTS = ['mh_probe.py', 'mh_layout.py', 'mh_check.py', 'mh_negtest.py', 'mh_views.py', 'mh_plan.py', 'mh_figs.py', 'mh_package.py', 'b2_kit.py', 'cf_ras.py', 'r4_build_bl.py', 'runjob_t3.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for f in ('run_mh.ps1', 'run_mh2.ps1'): shutil.copy2(j(WORK, f), j(BLD, 'source', f)); shutil.copy2(j(WORK, f), j(SRCD, f))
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
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 machinery room: the complete handover of the port pump group from the rail stop to removal for service. Start: module pulled 18.3 cm to its stops, connectors free (accepted state "pulled"). '
     'A = a support frame folding out of the cabinet (hinged on the face under the bay sill, two legs to the deck); B = a low service cart at sill height that docks to the cabinet (two cones in sockets + a foot-released latch) and has a second dock on the end wall. '
     'Both use the same lift: strips continuing the rails on two cam shafts, one lever, 3 cm lift over the stop blocks, slide to a travel tab, lower, the stop lugs seat between keeper tabs. For the user to choose; the formal parts follow the choice', 'author': 'Claude',
     'request': {'userMessage': '2026-12-05: 继续汐原「听澜」TL-26。下一批做机务舱泵组从导轨止挡到卸下检修的完整交接，先交 A/B 选稿。从 candidate-machinery-starboard-b（c6e857e1）的累计舱体起步，泵组及压钩沿用 candidate-machinery-module-b。目前模块抽出 18.3 cm 到止挡，接头已脱开。请从这一刻开始设计：谁接住重量、模块怎么脱离导轨、最后落在哪里、人员能否退回过道。'
                 'A 试随柜折出的承托架，B 试与柜口同高、能定位锁住的矮检修车。先用实际尺寸筛通道和落脚空间；某案放不下就写明卡在哪里，不硬塞。用同一过道站姿给出两案原大对照，每案补一张侧斜灰模，看清模块离轨时的两个承重点。比较时把右舷隔离手柄和退路带进画面。复用已过的开关、压钩和抽出行程，只验新增的交接动作。等我选定再出正式件。', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': dict(BASES, readOnly=True), 'base': {'interiorCrew': '280154ab (candidate-machinery-starboard-b) as carried in the base pieces; SM_TL26_ServiceModule / ServiceHookL / R from candidate-machinery-module-b; isolator, hooks and the 18.3 cm pull reused, not re-verified'},
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'fbx': 'none (study)', 'figures': ['views/' + f for f in FIGS], 'frames': ['views/raw/' + f for f in RAW]},
     'start': {'room': LO['room'], 'accepted': LO['accepted'], 'module': LO['module'], 'atStop': V['A']['load']['atStop'], 'centroid': {'latched': V['A']['load']['volumeCentroidLatched'], 'note': V['A']['load']['centroidNote']}},
     'lift': dict(LO['lift'], A=V['A']['load']['lift'], B=V['B']['load']['lift']),
     'versions': {t: {'design': LO[t], 'parts': LO['parts'][t], 'newTriangles': V[t]['newTriangles'], 'byPart': V[t]['byPart'], 'seat': V[t]['load']['seat'], 'loadPath': V[t]['load']['path'], 'space': V[t]['space'], 'clearances': V[t]['clearances'],
                      'sweep': {'clean': V[t]['sweep']['clean'], 'bearingsExcepted': V[t]['sweep']['bearingsExcepted'], 'phases': {k: {'clean': p['clean'], 'steps': len(p['steps'])} for k, p in V[t]['sweep']['phases'].items()}},
                      'joins': V[t]['crossingsWithExisting'], 'coplanar': V[t]['coplanar'], 'minCross2Cm4New': V[t]['minCross2Cm4New']} for t in ('A', 'B')},
     'states': {'file': 'data/placements.json', 'names': ['pulled', 'latched', 'a_stowed', 'a_ready', 'a_stop', 'a_lifted', 'a_out', 'a_seated', 'b_parked', 'b_ready', 'b_stop', 'b_lifted', 'b_out', 'b_seated', 'b_rolled', 'b_landed']},
     'verdict': CK['verdict'], 'views': VW,
     'cameras': [{k: s_[k] for k in ('name', 'kind', 'eye', 'target', 'hfov', 'state', 'xf', 'people', 'tint', 'exposure', 'tags', 'note') if k in s_} for s_ in SHJ],
     'knownLimits': ['no mass is defined anywhere in the source: the centroid is the equal-density volume centroid of the module solids; load shares and tip angles are geometry, not a strength check',
                     'A: the sill is 35 cm above the deck, so the stowed frame is at most about 30 cm long: the module comes 12 cm beyond the stop, its rear stays 6 cm in front of the lip; the rear of the module and the bay cannot be reached; the frame cannot leave the cabinet',
                     'B: the cart is 47 cm deep (first grab of the handle 78 cm by the capsule rule, 59 with the shins against the cart); turning the loaded cart needs a 137 cm circle in a 147.5 cm aisle; lateral tip angle about 13 deg; no hold-down strap, push handle or wheel brakes; the parked cart takes 47 cm of the aisle at the end wall',
                     'from the aisle standing station the starboard isolator is behind the person: no frame of 90 deg or less holds the port support, the starboard handle and the door together; the door station frames (the comparison frames and the retreat frames with the person capsule) carry all three',
                     'preview only: boxes, 8 / 12-gon cylinders; the cam shafts run through the inner beam walls and the latch pin through the latch arm as modelled joints; preview room light, not a client light fit'],
     'engineering': ['nothing to import: a study for the choice', 'after the choice: SM_TL26_Interior_Crew reissued over 280154ab with the fixed parts of the chosen version (A hinge brackets; B dock sockets, keeper bar, end-wall dock); the support as formal moving parts (A frame + two legs; B cart + latch) and the three lift parts; mechanisms and states into placements; per-element collision proposal for each resting state',
                     'to be decided by the user before the formal parts: module mass, hold-down, cart push handle and wheel brakes']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float); print('MH_PACKAGE_OK', S256, len(rows) + 1)
