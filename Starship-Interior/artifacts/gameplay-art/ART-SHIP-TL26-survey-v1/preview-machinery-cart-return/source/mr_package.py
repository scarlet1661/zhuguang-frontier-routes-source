# TL26 machinery-room loaded-cart return study (Claude): freeze preview-machinery-cart-return once (<name>.building -> SHA256SUMS -> rename): views/ (A / B sheet + route plan)
# + views/raw/ (6 grey frames, render report), data/ (route, route_closed, check, views, layout, placements, pieces now / A / B, shots), source/ and README.md; writes the sibling
# source directory and the handoff. No FBX: a study for the choice. Usage: python -B mr_package.py <scratch dir (tl26b5)> <work dir (wMR)>
import sys, os, json, hashlib, shutil, time
sys.dont_write_bytecode = True
S, WORK = sys.argv[1:3]; j = os.path.join; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
ART = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-SHIP-TL26-survey-v1'; REL = 'Starship-Interior/artifacts/gameplay-art/ART-SHIP-TL26-survey-v1/'
NAME, SRC, HO, README = 'preview-machinery-cart-return', 'source-machinery-cart-return', 'handoff-machinery-cart-return.json', 'README-machinery-cart-return.md'; PKG = j(ART, NAME); BLD = PKG + '.building'; SRCD = j(ART, SRC); HOFF = j(ART, HO)
assert not os.path.exists(PKG) and not os.path.exists(SRCD) and not os.path.exists(HOFF), 'frozen preview, source or handoff exists'
BASES = {}
for base, pre in (('candidate-machinery-handover-b', '10387b62'),):
    P = j(ART, base); s = sha(j(P, 'SHA256SUMS.txt')); assert s.startswith(pre), (base, s)
    bad = [f for h, f in (l.rstrip('\n').split('  ', 1) for l in open(j(P, 'SHA256SUMS.txt'), encoding='utf-8')) if sha(j(P, *f.split('/'))) != h]; assert not bad, bad
    BASES[base] = s
CK = json.load(open(j(WORK, 'data', 'check.json'), encoding='utf-8')); assert CK['verdict']['A']['pass'] and CK['verdict']['B']['pass'] and not CK['replayOfAcceptedStates']['mismatch']
RT = json.load(open(j(WORK, 'data', 'route.json'), encoding='utf-8')); RC = json.load(open(j(WORK, 'data', 'route_closed.json'), encoding='utf-8')); LO = json.load(open(j(WORK, 'data', 'layout.json'), encoding='utf-8'))
for t in ('A', 'B'): assert RT['versions'][t]['presented'] == 'simplePivot' and RT['versions'][t]['simplePivot']['narrowest']['clearanceCm'] > 0 and CK['versions'][t]['routePoses']['boxAnalysis']['narrowestCm'] == RT['versions'][t]['simplePivot']['narrowest']['clearanceCm'], t
if os.path.exists(BLD): shutil.rmtree(BLD)
for d in ('views', 'views/raw', 'data', 'source'): os.makedirs(j(BLD, *d.split('/')))
SHOTS = {'A': ('door_turn_a', 'door_park_a', 'hand_a'), 'B': ('door_turn_b', 'door_park_b', 'hand_b')}
RAW = sorted('M1_%s_grey_%s.png' % (n, t) for t, ns in SHOTS.items() for n in ns); RWD = j(WORK, 'views', 'raw')
missing = [f for f in RAW if not os.path.exists(j(RWD, f))]; assert not missing, missing
SHJ = json.load(open(j(WORK, 'mr_shots.json'), encoding='utf-8'))['shots']; VW = json.load(open(j(WORK, 'data', 'views.json'), encoding='utf-8')); assert sorted(VW) == sorted(s_['name'] for s_ in SHJ), 'views.json is not the final shot list'
for f in RAW: shutil.copy2(j(RWD, f), j(BLD, 'views', 'raw', f))
REN = []
for t, ns in SHOTS.items():
    rr = json.load(open(j(RWD, 'render-report-%s.json' % t), encoding='utf-8'))['renders']; rr = [r for r in rr if r['file'] in RAW]; assert len(rr) == len(ns), (t, [r['file'] for r in rr])
    for r in rr:
        s_ = next(x for x in SHJ if 'M1_%s_%s_%s.png' % (x['name'], x['kind'], t) == r['file']); assert r['eyeUECm'] == s_['eye'] and r['targetUECm'] == s_['target'] and r['hfov'] == s_['hfov'] and r['placement'] == s_['xf'], r['file']
    REN += rr
json.dump({'renders': REN, 'note': 'r4_build_bl.py render mode, prefix M1_; A = data/pieces_A.npz, B = data/pieces_B.npz (candidate-machinery-handover-b data/pieces.npz + the preview parts); every frame poses one placements state (data/placements.json). '
           'Grey frames: one clay grey with the new preview parts in the person orange, preview room point lights + sun + grey world, Blender Cycles CPU, 64 samples, AgX, 1280 x 720, exposure 0, machinery door open (door_machinery t1); '
           'no operator capsule in the frames (its positions are in data/route.json and on views/MR_route.png); author renders, not client captures.'},
          open(j(BLD, 'views', 'raw', 'render-report.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
FIGS = ['MR_ab.png', 'MR_route.png']
for f in FIGS: shutil.copy2(j(WORK, 'views', f), j(BLD, 'views', f))
for f in ('route.json', 'route_closed.json', 'check.json', 'views.json', 'layout.json', 'placements.json', 'pieces_A.npz', 'pieces_B.npz', 'pieces_now.npz'): shutil.copy2(j(WORK, 'data', f), j(BLD, 'data', f))
shutil.copy2(j(WORK, 'mr_shots.json'), j(BLD, 'data', 'mr_shots.json'))
SCRIPTS = ['mr_probe.py', 'mr_probe2.py', 'mr_probe8.py', 'mr_layout.py', 'mr_route.py', 'mr_check.py', 'mr_shots.py', 'mh_views.py', 'mr_plan.py', 'mr_figs.py', 'mr_package.py', 'b2_kit.py', 'cf_ras.py', 'r4_build_bl.py', 'runjob_t3.py']
os.makedirs(SRCD)
for f in SCRIPTS: shutil.copy2(j(S, f), j(BLD, 'source', f)); shutil.copy2(j(S, f), j(SRCD, f))
for f in ('run_mr.ps1', 'run_mr2.ps1'): shutil.copy2(j(WORK, f), j(BLD, 'source', f)); shutil.copy2(j(WORK, f), j(SRCD, f))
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
S256 = sha(j(PKG, 'SHA256SUMS.txt')); V = CK['versions']; RV = RT['versions']['A']; slim = lambda d, drop: {k: v for k, v in d.items() if k not in drop}
H = {'schema': 'tl26-handoff/1', 'task': 'TL-26 machinery room: one person secures the pump on the service cart, pushes it from the pump bay back to the end wall and locks the cart. First the route of the loaded cart in the existing room '
     '(existing cart, pump, bulkheads, operator capsule; lowered lever, widest part of the pump and the standing place included), then two fixing options in grey for the user to choose: '
     'A = a lift-up yoke on the pedal end (forks under the pump handle, push bar on the cart frame, floor lock); B = two hold-down arms over the tray with pull pins, hands on the pump handle, a prop under the latch pedal. The refined model follows the choice', 'author': 'Claude',
     'request': {'userMessage': '2026-12-05: 继续汐原「听澜」TL-26，以 candidate-machinery-handover-b（d72f6963）为只读底本。这批负责一件完整的事：让玩家看懂，一个人怎样把检修车上的泵固定好，从泵柜推回端墙并锁车。'
                 '先用现有车、泵、舱壁和人物胶囊走一遍载泵路线。把放下的手柄、泵上最宽处以及操作人的站位算进去，指出最窄处和转向方法。在机舱门口原机位和操作人手边各给一张灰模，用 A/B 两种方案说明泵怎样束紧、人的手推在哪里、停车怎样锁住；等我选定再细化模型。'
                 '如果原舱内确实转不过去，直接给最先相碰的部件、姿态和差多少厘米，不要缩小泵或人物硬凑。选定后交可编辑源、私有改件、安装与回退清单，以及一段连续的取车、接泵、固定、推回、锁车演示。让人看清扣具两端、手柄受力点和脚轮转向。'
                 '复用此前两端对接与升降的验收，只验新增行程和改件。预览注明为作者渲染，正式工程和冻结包只读。', 'contract': 'none'},
     'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}, 'bases': dict(BASES, readOnly=True),
     'base': {'commit': 'd72f6963', 'interiorCrew': '104cc680 as carried in the base pieces', 'reused': 'both docks, the latch, the lift and the 32.3 cm transfer of candidate-machinery-handover-b are replayed as delivered (data/check.json replayOfAcceptedStates), not re-verified'},
     'deliver': {'package': REL + NAME, 'sha256sums': S256, 'files': len(rows) + 1, 'source': REL + SRC, 'fbx': 'none (study)', 'figures': ['views/' + f for f in FIGS], 'frames': ['views/raw/' + f for f in RAW]},
     'route': {'answer': 'the loaded cart turns in the existing room', 'method': slim(RV['simplePivot'], ('poses', 'bestByOperatorOffset')), 'widestPath': slim(RV['widestPath'], ('poses',)), 'body': RV['body'], 'operator': RT['operator'],
               'doorClosed': {'method': slim(RC['versions']['A']['simplePivot'], ('poses', 'bestByOperatorOffset', 'keyPoses')), 'widestBottleneckCm': RC['versions']['A']['widestPath']['searchBottleneckHullCm']},
               'castors': {'base': RV['body']['wheelsNote'], 'needed': 'four swivel castors (both options); the route figures are for a cart that can turn about any floor point',
                           'twoFixedCastors': {k: slim(v, ('scan',)) for k, v in RV['twoFixedCastors'].items()}}, 'sameForB': RT['versions']['B']['simplePivot']['narrowest'], 'note': RT['note'], 'files': ['data/route.json', 'data/route_closed.json']},
     'versions': {t: {'design': LO[t], 'parts': LO['parts'][t], 'newTriangles': V[t]['newTriangles'], 'byPart': V[t]['byPart'], 'pieces': LO['rep'][t]['pieces'], 'hold': V[t]['hold'], 'routePoses': V[t]['routePoses'],
                      'sweep': {'clean': V[t]['sweep']['clean'], 'bearingsExcepted': V[t]['sweep']['bearingsExcepted'], 'phases': {k: {'clean': p['clean'], 'steps': len(p['steps'])} for k, p in V[t]['sweep']['phases'].items()}},
                      'joins': V[t]['crossingsWithExisting'], 'coplanar': V[t]['coplanar'], 'minCross2Cm4New': V[t]['minCross2Cm4New'], 'ownMotions': LO['own'][t]} for t in ('A', 'B')},
     'states': {'file': 'data/placements.json', 'new': ['a_open', 'a_secured', 'a_landed', 'a_empty_docked', 'a_turn', 'a_mid', 'b_open', 'b_secured', 'b_landed', 'b_empty_docked', 'b_turn', 'b_mid'], 'notes': json.load(open(j(WORK, 'data', 'placements.json'), encoding='utf-8')).get('study')},
     'verdict': CK['verdict'], 'views': VW, 'cameras': [{k: s_[k] for k in ('name', 'kind', 'eye', 'target', 'hfov', 'state', 'xf', 'operatorNotDrawn', 'tint', 'exposure', 'tags', 'note') if k in s_} for s_ in SHJ],
     'knownLimits': ['the base cart has four plain fixed wheels: it cannot be turned as built; both options need four swivel castors as a private change of SM_TL26_ServiceCart (not modelled in this study; castor swivel offset not in the route figures)',
                     'route clearances are plan distances between part boxes that overlap in height, 1 cm / 1 deg search re-measured at 0.5 cm / 0.5 deg; operator = capsule r 32 at one fixed place behind the pedal end; no mass, friction, floor slope or hand forces',
                     'with the door open the operator backs 13 cm into the door opening at the end of the turn; with the door shut a pivot closer to the operator still works (8.2 cm)',
                     'A carries the top of the pump (handle + front bar) and gives a push bar on the cart; it does not hold the tray down. B holds the tray down and hooks its rear edge; it does not carry the top of the pump and the hands push the pump handle',
                     'B: the pull pins are loose when pulled (no lanyard); the prop only guards the latch pedal: away from the two docks B has no brake. A: the floor lock works anywhere, its pad stops 0.2 cm above the deck in the model',
                     'no mass is defined anywhere in the source: nothing here is a strength or tip check', 'preview only: boxes, 8 / 10 / 12-gon cylinders; pins, plunger and pivots are modelled joints; preview room light, not a client light fit; the frames carry no operator capsule'],
     'engineering': ['nothing to import: a study for the choice',
                     'after the choice: editable source, the private changed parts (SM_TL26_ServiceCart with swivel castors + the chosen fixing as formal parts), an install and rollback list, and one continuous demonstration: fetch the cart, receive the pump, secure, push back, lock; both ends of the fastener, the force point of the handle and the castor steering shown',
                     'to be decided by the user with the choice: four swivel castors or two fixed at the pedal end + two swivel (4.0 cm instead of 8.8 cm); whether the lowered lift lever should fold inside the cart outline (it is the nearest part of the cart on the route)']}
json.dump(H, open(HOFF, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float); print('MR_PACKAGE_OK', S256, len(rows) + 1)
