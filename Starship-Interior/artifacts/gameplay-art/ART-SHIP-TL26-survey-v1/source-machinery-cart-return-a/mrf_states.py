# TL26 machinery-room loaded-cart return, A lift-up yoke, formal (Claude): placements (the base's mechanisms + cart_yoke, cart_floor_lock, four castor swivels, the route) and the
# continuous demonstration: fetch the empty cart from the end-wall dock, dock at the bay, take the pump over (accepted transfer), raise the yoke, push back, dock, set the floor lock.
# Every demo frame is one placements state (4x4 ship-frame matrices on the parts as authored = cart parked, yoke lowered, lock set, castors trailing away from the end wall).
# Castor headings: each castor trails opposite to the velocity of its own swivel axis in the motion that is under way (steady state; the flip after a reversal is not modelled).
# Route = <work>/route/data/route.json (mr_route.py on the formal body with the castor swivel circles), simple-pivot manoeuvre; the fetch run uses the same poses backwards.
# Writes <work>/data/placements.json and <work>/data/demo.json.   Usage: python -B mrf_states.py <work dir (wMRF)>
import sys, os, json, math
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
W = sys.argv[1]; j = os.path.join; LO = B.jl(j(W, 'data', 'layout.json')); BASE = LO['base']; BP = B.jl(j(BASE, 'data', 'placements.json')); RT = B.jl(j(W, 'route', 'data', 'route.json')); RC = B.jl(j(W, 'route', 'data', 'route_closed.json'))
FP = LO['formalParts']; CART, YOKE, FLOCK, CAS, RIDE = FP['cart'], FP['yoke'], FP['floorLock'], FP['castors'], FP['ride']; GROUP = LO['cart']['group']; LAT = LO['cart']['latch']; MOD = LO['module']['part']; HKL, HKR = LO['module']['hooks']
STR, SHF, SHR, LNK = 'SM_TL26_CartLiftStrips', 'SM_TL26_CartLiftShaftF', 'SM_TL26_CartLiftShaftR', 'SM_TL26_CartLiftLink'
PP = np.array(LO['cart']['parkTransform'], float); PI = np.linalg.inv(PP); V = LO['cart']['B']; LF = LO['cart']['lift']; ACC = LO['accepted']; I4 = np.eye(4)
TRAVEL = ACC['travel']; ZS = LF['shaftZ']; CAM_L, CAM_T = LF['camHalf']; YC1 = LF['rearShaftY']; YC2 = V['camShafts']['frontY']; SL = V['slide']; LP = V['dock']['latch']['pivot']; LR = V['dock']['latch']['release']
YST = LO['yoke']['stroke']; FLD = LO['floorLock']['drop']; AXB = LO['castor']['axisBay']
BST = {k: {p: np.array(M, float) for p, M in v.items()} for k, v in BP['states'].items()}; REL = np.linalg.inv(BST['cart_stop'][MOD]) @ BST['cart_stop'][HKL]
def tr(dx, dy, dz): M = np.eye(4); M[:3, 3] = (dx, dy, dz); return M
def rot_x(deg, cy, cz): return B.rot_about((0.0, cy, cz), (1, 0, 0), deg)
def rot_z(deg, cx, cy): return B.rot_about((cx, cy, 0.0), (0, 0, 1), deg)
rnd = lambda M: [[round(float(v), 9) + 0.0 for v in r] for r in np.asarray(M, float)]; r2 = lambda v: round(float(v), 2) + 0.0
# ------------------------------------------------------------------ route (bay point C0 = cart centre; heading 0 = docked at the bay, 90 = docked on the end wall)
va = RT['versions']['A']; assert va['presented'] == 'simplePivot', va['presented']; sp = va['simplePivot']; C0 = np.array(RT['cartCentreBay'], float); U = sp['operatorOffsetCm']; DBK = sp['backOffCm']; CW = np.array(sp['pivotWorld'], float)
GX, GY = va['goal']['pose'][:2]; OPB = np.array([va['body']['operatorBay'][0] + U, va['body']['operatorBay'][1]]); OFF = 15.0
def rot(th): c, s = math.cos(math.radians(th)), math.sin(math.radians(th)); return np.array([[c, s], [-s, c]])
def pose(X, Y, th): R = rot(th); M = np.eye(4); M[:2, :2] = R; M[:2, 3] = np.array([X, Y]) - R @ C0; return M
CS = np.array([C0[0], C0[1] + DBK]); turn = lambda ph: CW + rot(ph) @ (CS - CW); CC = turn(90.0)
assert np.allclose(pose(GX - OFF, GY, 90.0), PP, atol=1e-9) and np.allclose(pose(C0[0], C0[1], 0.0), I4)
assert np.allclose(CC, sp['afterTurnCentre'], atol=0.02) and np.allclose([GX - CC[0], GY - CC[1]], sp['finalStraightVector'], atol=0.02)
# ------------------------------------------------------------------ one frame -> state
def castor_deg(T, motion):
    """own swivel angle of each castor (deg about +Z, 0 = as authored: trailing bay +Y) for a motion: None, ('move', (vx, vy)) or ('turn', +1 loaded sense / -1 back)"""
    out = {}
    for c in CAS:
        ax = np.array(AXB[c], float); pw = (T @ np.array([ax[0], ax[1], 0.0, 1.0]))[:2]
        if motion is None: out[c] = 0.0; continue
        if motion[0] == 'move': v = np.array(motion[1], float)
        else: q = pw - CW; v = motion[1] * np.array([q[1], -q[0]])                       # heading grows = clockwise about the floor point
        t = -v / np.linalg.norm(v); tb = T[:2, :2].T @ t; out[c] = round(math.degrees(math.atan2(-tb[0], tb[1])), 3) + 0.0
    return out
def state(T=PP, theta=0.0, latch=0.0, mod=None, yoke=0.0, lock=0.0, cas=None):
    """T bay -> world of the cart; theta lift lever 0..90; latch 0..LR; mod None (latched in the bay) or (dy beyond the stop, hooks released); yoke 0..28 raised; lock 0 set .. FLD released"""
    off = CAM_L * math.sin(math.radians(theta)) + CAM_T * math.cos(math.radians(theta)) - CAM_T; own = {p: I4 for p in GROUP + RIDE}
    own[STR] = tr(0, 0, off); own[SHF] = rot_x(-theta, YC2, ZS); own[SHR] = rot_x(-theta, YC1, ZS); own[LNK] = tr(0, -3.0 * math.sin(math.radians(theta)), 3.0 * (1 - math.cos(math.radians(theta)))); own[LAT] = rot_x(latch, LP[0], LP[1])
    own[YOKE] = tr(0, 0, yoke); own[FLOCK] = tr(0, 0, lock)
    for c, a in (cas or {}).items(): own[c] = rot_z(a, *AXB[c])
    st = {}
    for p, M in own.items():
        X = T @ M @ PI
        if not np.allclose(X, I4, atol=1e-9): st[p] = X
    if mod is not None:
        M = T @ tr(0, TRAVEL + mod[0], off); st[MOD] = M; st[HKL] = st[HKR] = (M @ REL if mod[1] else M)
    return st
def same(a, b, parts): return all(np.allclose(a.get(p, I4), b.get(p, I4), atol=1e-6) for p in parts)
OLD = GROUP + [MOD, HKL, HKR]
assert state() == {} and same(state(I4), BST['cart_docked'], OLD) and same(state(I4, mod=(0.0, True)), BST['cart_stop'], OLD) and same(state(I4, 90.0, mod=(0.0, True)), BST['cart_lifted'], OLD)
assert same(state(I4, 90.0, mod=(SL, True)), BST['cart_out'], OLD) and same(state(I4, mod=(SL, False)), BST['cart_seated'], OLD) and same(state(PP, mod=(SL, False)), BST['cart_landed'], OLD)
assert same(state(pose(C0[0], C0[1] + 30.0, 0.0), mod=(SL, False)), BST['cart_rolled'], OLD)                         # the accepted cart_rolled keeps the latch at 0 (its note says released)
# ------------------------------------------------------------------ the demonstration
T_BAY, T_BK, T_G = I4, pose(CS[0], CS[1], 0.0), pose(GX, GY, 90.0); Tt = lambda ph: pose(*turn(ph), ph); fwd = np.array([GX - CC[0], GY - CC[1]]); LOADED = (SL, False)
F = [  # phase, caption, T, kwargs, motion, pose (X, Y, heading)
 ('取车', '空车停在端墙坞位：锁钩扣住，驻车脚撑顶着甲板，叉架放下', PP, {}, None),
 ('取车', '踩起脚撑、踩脚踏松开锁钩，把车从端墙直拉出 %.0f cm' % OFF, T_G, {'latch': LR, 'lock': FLD}, ('move', (1.0, 0.0))),
 ('取车', '继续直拉 %.0f cm 到转向点' % np.hypot(*fwd), Tt(90.0), {'lock': FLD}, ('move', tuple(-fwd))),
 ('取车', '原地回转：四只脚轮各自沿切线方向', Tt(60.0), {'lock': FLD}, ('turn', -1.0)),
 ('取车', '继续回转', Tt(30.0), {'lock': FLD}, ('turn', -1.0)),
 ('取车', '车头对正泵柜，离柜口坞 %.0f cm' % DBK, T_BK, {'lock': FLD}, ('turn', -1.0)),
 ('取车', '直推 %.0f cm 入柜口坞：两只定位锥进座，锁钩自己落下' % DBK, T_BAY, {'lock': FLD}, ('move', (0.0, -1.0))),
 ('接泵', '松开压钩，把泵抽到止挡（%.1f cm）' % TRAVEL, T_BAY, {'lock': FLD, 'mod': (0.0, True)}, None),
 ('接泵', '扳起黄色扳杆：承托条把泵抬高 3 cm，越过止挡', T_BAY, {'lock': FLD, 'theta': 90.0, 'mod': (0.0, True)}, None),
 ('接泵', '沿抬起的承托条再滑 %.0f cm 到行程挡片' % SL, T_BAY, {'lock': FLD, 'theta': 90.0, 'mod': (SL, True)}, None),
 ('接泵', '放倒扳杆：泵落座在车上，压钩放回', T_BAY, {'lock': FLD, 'mod': LOADED}, None),
 ('固定', '提起叉架 %.0f cm：两只叉口托住泵拉手、卡住前杆，弹簧销锁住' % YST, T_BAY, {'lock': FLD, 'mod': LOADED, 'yoke': YST}, None),
 ('推回', '踩脚踏松开锁钩，双手握叉架顶杆直退 %.0f cm' % DBK, T_BK, {'lock': FLD, 'latch': LR, 'mod': LOADED, 'yoke': YST}, ('move', (0.0, 1.0))),
 ('推回', '原地转向：人跟着踏板端走圆弧', Tt(30.0), {'lock': FLD, 'mod': LOADED, 'yoke': YST}, ('turn', 1.0)),
 ('推回', '继续转向', Tt(60.0), {'lock': FLD, 'mod': LOADED, 'yoke': YST}, ('turn', 1.0)),
 ('推回', '转满 90°，车头对正端墙', Tt(90.0), {'lock': FLD, 'mod': LOADED, 'yoke': YST}, ('turn', 1.0)),
 ('推回', '朝端墙直推 %.0f cm 到坞前 %.0f cm' % (np.hypot(*fwd), OFF), T_G, {'lock': FLD, 'mod': LOADED, 'yoke': YST}, ('move', tuple(fwd))),
 ('锁车', '再推 %.0f cm 入端墙坞：定位锥进座，锁钩落下' % OFF, PP, {'lock': FLD, 'mod': LOADED, 'yoke': YST}, ('move', (-1.0, 0.0))),
 ('锁车', '踩下驻车脚撑：脚垫顶住甲板，载泵车锁在端墙', PP, {'mod': LOADED, 'yoke': YST}, ('move', (-1.0, 0.0)))]
DEMO, ST = [], {}
for i, (ph, cap, T, kw, mot) in enumerate(F, 1):
    cd = castor_deg(T, mot); st = state(T, cas=cd, **kw); nm = 'demo_%02d' % i; ST[nm] = st; c0 = (T @ np.array([C0[0], C0[1], 0.0, 1.0]))[:2]; hd = math.degrees(math.atan2(T[0, 1], T[0, 0]))
    opw = (T @ np.array([OPB[0], OPB[1], 0.0, 1.0]))[:2]; tw = {c: [r2(v) for v in (T[:2, :2] @ np.array([-math.sin(math.radians(a)), math.cos(math.radians(a))]))] for c, a in cd.items()}
    DEMO.append({'i': i, 'state': nm, 'phase': ph, 'caption': cap, 'cartPose': [r2(c0[0]), r2(c0[1]), r2(hd)], 'operatorWorld': [r2(opw[0]), r2(opw[1])], 'loaded': 'mod' in kw and kw['mod'] == LOADED, 'moduleOnCart': kw.get('mod'),
                 'yoke': 'raised' if kw.get('yoke') else 'lowered', 'floorLock': 'released' if kw.get('lock') else 'set', 'latchDeg': kw.get('latch', 0.0), 'leverDeg': kw.get('theta', 0.0),
                 'motion': None if mot is None else ({'kind': 'straight', 'directionWorld': [r2(v) for v in np.array(mot[1]) / np.linalg.norm(mot[1])]} if mot[0] == 'move' else {'kind': 'turn about the floor point', 'pivotWorld': CW.tolist(), 'sense': 'heading grows (bay -> end wall)' if mot[1] > 0 else 'heading falls (end wall -> bay)'}),
                 'castorOwnDeg': cd, 'castorTrailWorld': tw})
assert ST['demo_01'] == {} and same(ST['demo_07'], BST['cart_docked'], OLD) and same(ST['demo_08'], BST['cart_stop'], OLD) and same(ST['demo_09'], BST['cart_lifted'], OLD) and same(ST['demo_10'], BST['cart_out'], OLD)
assert same(ST['demo_11'], BST['cart_seated'], OLD) and same(ST['demo_19'], BST['cart_landed'], OLD) and set(ST['demo_19']) == {MOD, HKL, HKR, YOKE}
# ------------------------------------------------------------------ states: the accepted names carry the new riding parts; new names for the secured cart
flip = {c: 180.0 for c in CAS}
NAMED = {'cart_docked': state(I4, lock=FLD), 'cart_stop': state(I4, mod=(0.0, True), lock=FLD), 'cart_lifted': state(I4, 90.0, mod=(0.0, True), lock=FLD), 'cart_out': state(I4, 90.0, mod=(SL, True), lock=FLD), 'cart_seated': state(I4, mod=LOADED, lock=FLD),
         'cart_secured': state(I4, mod=LOADED, lock=FLD, yoke=YST), 'cart_rolled': state(pose(C0[0], C0[1] + 30.0, 0.0), mod=LOADED, lock=FLD, yoke=YST, cas=flip), 'cart_turning': ST['demo_14'],
         'cart_landed': state(PP, mod=LOADED, yoke=YST), 'cart_landed_unlocked': state(PP, mod=LOADED, yoke=YST, lock=FLD)}
for k in ('cart_docked', 'cart_stop', 'cart_lifted', 'cart_out', 'cart_seated', 'cart_rolled', 'cart_landed'): assert same(NAMED[k], BST[k], OLD), k
STATES = {k: dict(v) for k, v in BST.items() if k not in NAMED}; STATES.update(NAMED); STATES.update(ST); STATES = {k: {p: rnd(M) for p, M in v.items()} for k, v in STATES.items()}
# ------------------------------------------------------------------ mechanisms
pt = lambda p: [round(float(v), 4) + 0.0 for v in (PP @ np.array([*p, 1.0]))[:3]]; conj = lambda M: PP @ M @ PI; nar = sp['narrowest']; nc = RC['versions']['A']['simplePivot']
MECH = json.loads(json.dumps(BP['mechanisms']))
for m in MECH:
    if m['id'] == 'service_cart':
        m['carries'] = m['carries'] + RIDE
        m['sense'] = ('rolls on four SWIVEL castors between the two docks (the delivered cart had fixed wheels and could only roll along the dock axis). ' + m['sense'].split('. t1 =')[0].replace('free rolling on four castors between the two docks: ', '') + '. t1 = the parked pose taken back through the park transform (x, y) -> (-y - 570, x + 55)')
        m['route'] = {'frame': 'pose = world (x, y) of the cart centre (bay point %s) and heading in deg: 0 = docked at the bay, 90 = docked on the end wall; world = R(heading) x (bay - centre) + (x, y), R = [[cos, sin], [-sin, cos]]' % C0.tolist(),
                      'loaded': [{'step': 'undock at the bay', 'from': [float(C0[0]), float(C0[1]), 0.0], 'to': [float(CS[0]), float(CS[1]), 0.0], 'straightCm': DBK}, {'step': 'quarter turn about a point that stays put on the floor', 'pivotWorld': CW.tolist(), 'headingDeg': [0.0, 90.0],
                                  'pivotFromCartCentreCm': sp['pivotFromCartCentreCm'], 'operatorRadiusCm': sp['pivotFromOperatorCm']}, {'step': 'straight towards the end wall', 'from': [r2(CC[0]), r2(CC[1]), 90.0], 'to': [GX, GY, 90.0], 'vectorCm': sp['finalStraightVector'], 'straightCm': sp['finalStraightCm']},
                                 {'step': 'docking stroke (accepted)', 'to': [GX - OFF, GY, 90.0], 'straightCm': OFF}],
                      'empty': 'the same poses in reverse order (fetching the cart from the end-wall dock)', 'operator': {'capsuleR': 32.0, 'at': 'pedal end, 2 cm behind it', 'bayPoint': OPB.tolist(), 'sideOffsetCm': U},
                      'narrowestCm': {'doorOpen': nar['clearanceCm'], 'is': nar['is'], 'pose': nar['pose'], 'cart': nar['cart'], 'operator': nar['operator'], 'doorClosed': {'cm': nc['narrowest']['clearanceCm'], 'backOffCm': nc['backOffCm'], 'pivotWorld': nc['pivotWorld'], 'finalStraightCm': nc['finalStraightCm']}},
                      'analysis': 'route/route.json (door open) and route/route_closed.json: plan boxes with height ranges, every castor as the square round its swivel circle (r %.2f)' % LO['castor']['sweptRadius']}
NEWM = [{'id': 'cart_yoke', 'part': YOKE, 'type': 'translate', 'pathUECm': [[0.0, 0.0, 0.0], [0.0, 0.0, YST]], 'states': {'t0': rnd(I4), 't1': rnd(tr(0, 0, YST))}, 'ridesOn': CART,
         'sense': 'two uprights slide in the sleeves on the pedal-end posts. t0 lowered (as authored; push bar at z %.0f, forks below the pump handle: the pump can slide on to the cart); t1 raised %.0f cm: the two forks cradle the pump pull handle and its front bar, the spring pins on the sleeves (z %.0f) hold the height. Raised, the top bar is the push bar (z %.0f)'
                  % (LO['yoke']['pushBar']['zLowered'], YST, LO['yoke']['pinZ'], LO['yoke']['pushBar']['zRaised']), 'needs': 'service_module_handover t1 (pump seated) before t1 with a pump; t0 before the pump is slid on or off'},
        {'id': 'cart_floor_lock', 'part': FLOCK, 'type': 'translate', 'pathUECm': [[0.0, 0.0, 0.0], [0.0, 0.0, FLD]], 'states': {'t0': rnd(I4), 't1': rnd(tr(0, 0, FLD))}, 'ridesOn': CART,
         'sense': 'foot-set plunger in the guide on the pedal-end base tube. t0 set (as authored: the pad stands 0.2 cm over the deck plane in the model, i.e. pressed on the deck); t1 released (+%.1f cm). Set it after docking, release it before stepping on the latch pedal' % FLD}]
for c in CAS:
    NEWM.append({'id': 'cart_castor_' + c.replace('SM_TL26_CartCastor', '').lower(), 'part': c, 'type': 'hinge', 'axisPointUECm': pt((AXB[c][0], AXB[c][1], 0.0)), 'axis': [0.0, 0.0, 1.0], 'rangeDeg': [-180.0, 180.0], 'free': True, 'ridesOn': CART,
                 'states': {'t0': rnd(I4), 't1': rnd(conj(rot_z(180.0, *AXB[c])))}, 'sense': 'free swivel about the king pin; the wheel centre trails %.1f cm behind the axis, opposite to the way the axis moves. t0 as authored (trailing away from the end wall, as after pushing the cart home); t1 = turned half round (pulling the cart off the dock). '
                 'The wheel corner describes a circle of r %.2f about the axis; the wheel does not spin in the mesh' % (LO['castor']['trail'], LO['castor']['sweptRadius'])})
PL = {'schema': 'tl26-placements/1', 'frame': 'UE cm ship frame', 'convention': BP['convention'] + '; the yoke is authored lowered, the floor lock set, the castors trailing away from the end wall',
      'follow': {**BP['follow'], YOKE: CART, FLOCK: CART, **{c: CART for c in CAS}, 'noteCartReturn': 'yoke, floor lock and castors ride on the cart: a state matrix of one of them is cart transform x its own motion'},
      'order': BP['order'] + ['cart_floor_lock -> t1, cart_latch -> t1 (pedal), then the cart leaves a dock; cart_floor_lock -> t0 after it is docked and latched again',
                              'cart_yoke -> t1 only with the pump seated (service_module_handover t1); cart_yoke -> t0 before the pump is slid back into the bay',
                              'the loaded cart leaves the bay only with cart_yoke at t1; route: service_cart.route (back off, one quarter turn about the floor point, straight, docking stroke)'],
      'mechanisms': MECH + NEWM, 'states': STATES,
      'stateNotes': {**BP.get('stateNotes', {}), 'cart_docked / cart_stop / cart_lifted / cart_out / cart_seated': 'the accepted states at the bay; they now also place the yoke (lowered), the floor lock (released) and the castors',
                     'cart_secured': 'cart_seated with the yoke raised: forks under the pump handle', 'cart_rolled': 'loaded cart 30 cm off the bay dock (old parts exactly as accepted: latch arm at 0), yoke raised, castors turned half round', 'cart_turning': 'the loaded cart 30 deg into the quarter turn (= demo_14)',
                     'cart_landed': 'loaded cart parked and latched on the end-wall dock, yoke raised, floor lock set', 'cart_landed_unlocked': 'the same before the floor lock is set', 'demo_01..demo_%02d' % len(DEMO): 'the continuous demonstration, see data/demo.json'},
      'aliases': BP.get('aliases', {})}
json.dump(PL, open(j(W, 'data', 'placements.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
json.dump({'note': 'continuous demonstration; every frame is the placements state of the same name. Castor headings are the steady trailing direction of the motion under way. The operator (capsule r 32) stands at the pedal end; it is not drawn in the renders',
           'route': {'backOffCm': DBK, 'pivotWorld': CW.tolist(), 'afterTurnCentre': [r2(CC[0]), r2(CC[1])], 'finalStraightVector': [r2(v) for v in fwd], 'goal15': [GX, GY], 'operatorOffsetCm': U, 'operatorBay': OPB.tolist(), 'cartCentreBay': C0.tolist(), 'narrowest': nar},
           'frames': DEMO}, open(j(W, 'data', 'demo.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float)
print('MRF_STATES', len(DEMO), 'frames; route back', DBK, 'pivot', CW.tolist(), 'straight', [r2(v) for v in fwd], 'offset', U, 'narrowest', nar['clearanceCm'], nar['is'], '| closed', nc['narrowest']['clearanceCm'])
for d in DEMO: print(' %2d %s  pose %s  op %s  castors %s' % (d['i'], d['phase'], d['cartPose'], d['operatorWorld'], [round(v) for v in d['castorOwnDeg'].values()]))
print('states', sorted(STATES)); print('mechanisms', [m['id'] for m in PL['mechanisms']])
