# -*- coding: utf-8 -*-
# TL26 机务舱 A 升降叉架检修车: 四只万向脚轮的连续滚动 / 回转候选 (Claude, ZG-TL26-CART-ROLL.1)
#   几何:  python -B cart_roll.py <candidate-machinery-cart-return-a> <out> [fps=30 speed=18 turn=18 seed=4 clip=0 samples=64]
#   出图:  blender --background --factory-startup --python cart_roll.py -- <cand> <out> k01      (一次一张; 名字见 shots.json)
#   导出:  blender ... -- <cand> <out> export        拼图: python -B cart_roll.py <cand> <out> sheet
# 只读: <cand>/data/{pieces.npz,layout.json,route.json,demo.json,placements.json}, <cand>/source/r4_build_bl.py, <cand>/../staging-p0
# 输出: roll_frames.json roll_states.json roll_frames.npz roll_report.json split.json pieces_roll.npz shots.json  k*.png contact.png [roll.gif] [fbx/]
# 作者侧 CPU 运动学与 Cycles CPU 灰模; 不是客户端实走 / 实拍。
import sys, os, json, math, hashlib, shutil
sys.dont_write_bytecode = True
import numpy as np
try:
    import bpy; IN_BL = True
except Exception: IN_BL = False
AV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
if len(AV) < 2: raise SystemExit('args: <candidate-machinery-cart-return-a dir> <output dir> [key=value ...] [sheet | export | <shot name>]')
CAND, OUT = os.path.abspath(AV[0]), os.path.abspath(AV[1]); OPT = dict(a.split('=', 1) for a in AV[2:] if '=' in a); WORDS = [a for a in AV[2:] if '=' not in a]
FPS = float(OPT.get('fps', 30)); V_LIN = float(OPT.get('speed', 18.0)); V_TURN = float(OPT.get('turn', 18.0)); SEED = float(OPT.get('seed', 4.0)); CLIP = int(OPT.get('clip', 0)); SAMPLES = int(OPT.get('samples', 64))
P0 = os.path.join(os.path.dirname(CAND), 'staging-p0'); R4 = os.path.join(CAND, 'source', 'r4_build_bl.py'); NPZ = os.path.join(CAND, 'data', 'pieces.npz'); NPZ2 = os.path.join(OUT, 'pieces_roll.npz'); TAG = 'roll'
for d in (CAND, P0):
    if os.path.commonpath([d, OUT]) == d: raise SystemExit('output dir must be outside the inputs: ' + d)
os.makedirs(OUT, exist_ok=True); ROUTE_SHA = '823700613e9990dabe7d02e1c405bb12c079900261f3b35599f9090568a154b5'; I4 = np.eye(4)
jl = lambda p: json.load(open(p, encoding='utf-8'))
def jd(o, name, indent=1):
    json.dump(o, open(os.path.join(OUT, name), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=indent, separators=None if indent else (',', ':'), default=lambda v: v.tolist() if hasattr(v, 'tolist') else str(v))
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
def rot_about(pivot, axis, deg):                                                    # as b2_kit.rot_about (right-handed)
    a = np.asarray(axis, float); a = a / np.linalg.norm(a); t = math.radians(deg); c, s = math.cos(t), math.sin(t); x, y, z = a
    R = np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s], [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s], [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])
    M = np.eye(4); M[:3, :3] = R; M[:3, 3] = np.asarray(pivot, float) - R @ np.asarray(pivot, float); return M
rot_z = lambda deg, cx, cy: rot_about((cx, cy, 0.0), (0, 0, 1), deg); rot_x = lambda deg, cy, cz: rot_about((0.0, cy, cz), (1, 0, 0), deg)
def tr(dx, dy, dz): M = np.eye(4); M[:3, 3] = (dx, dy, dz); return M
ease = lambda u: u * u * (3.0 - 2.0 * u); r3 = lambda v: round(float(v), 3) + 0.0; wrap = lambda a: (a + 180.0) % 360.0 - 180.0

def geometry():
    F_IN = {k: os.path.join(CAND, 'data', k) for k in ('pieces.npz', 'layout.json', 'route.json', 'demo.json', 'placements.json')}; F_IN['staging-p0/mechanisms.json'] = os.path.join(P0, 'data', 'mechanisms.json')
    LO, RT, DM, PL = (jl(F_IN[k]) for k in ('layout.json', 'route.json', 'demo.json', 'placements.json')); MECH = {m['id']: m for m in jl(F_IN['staging-p0/mechanisms.json'])['mechanisms']}
    FP = LO['formalParts']; CART, YOKE, FLOCK, CAS = FP['cart'], FP['yoke'], FP['floorLock'], list(FP['castors']); GROUP = LO['cart']['group']; LAT = LO['cart']['latch']; MOD = LO['module']['part']; HK = LO['module']['hooks']
    PP = np.array(LO['cart']['parkTransform'], float); PI = np.linalg.inv(PP); cs_ = LO['castor']; AXB = {c: [float(v) for v in cs_['axisBay'][c]] for c in CAS}; TRAIL, WR, WZ, WHW = float(cs_['trail']), float(cs_['wheelR']), float(cs_['wheelCentreZ']), float(cs_['wheelWidth']) / 2
    FLD = float(LO['floorLock']['drop']); LP = LO['cart']['B']['dock']['latch']['pivot']; LR = float(LO['cart']['B']['dock']['latch']['release'])
    # ---- route exactly as the package: centre C0 (bay point), heading 0 = docked at the bay, 90 = docked on the end wall
    va = RT['versions']['A']; sp = va[va.get('presented', 'simplePivot')]; C0 = np.array(RT['cartCentreBay'], float); DBK = float(sp['backOffCm']); CW = np.array(sp['pivotWorld'], float); G = np.array(va['goal']['pose'][:2], float)
    def rot2(th): c, s = math.cos(math.radians(th)), math.sin(math.radians(th)); return np.array([[c, s], [-s, c]])
    def pose(X, Y, th): R = rot2(th); M = np.eye(4); M[:2, :2] = R; M[:2, 3] = np.array([X, Y]) - R @ C0; return M
    CS = C0 + np.array([0.0, DBK]); CC = CW + rot2(90.0) @ (CS - CW); PK = (PP @ np.array([C0[0], C0[1], 0.0, 1.0]))[:2]
    if not (np.allclose(pose(PK[0], PK[1], 90.0), PP, atol=1e-6) and np.allclose(CC, sp['afterTurnCentre'], atol=0.02) and np.allclose(G - CC, sp['finalStraightVector'], atol=0.02)): raise SystemExit('route.json does not rebuild the package route')
    SEGLEN = [DBK, 90.0, float(np.linalg.norm(G - CC)), float(np.linalg.norm(PK - G))]; SEGNAME = ['back off (straight)', 'quarter turn about the floor point', 'straight to the end wall', 'docking stroke']
    def Tq(q):                                                                      # q = segment index + progress, 0..4
        k = min(int(q), 3); u = q - k
        if k == 0: p = C0 + (CS - C0) * u; return pose(p[0], p[1], 0.0)
        if k == 1: p = CW + rot2(90.0 * u) @ (CS - CW); return pose(p[0], p[1], 90.0 * u)
        p = CC + (G - CC) * u if k == 2 else G + (PK - G) * u; return pose(p[0], p[1], 90.0)
    # ---- the package's own states: cart transforms must be met; one loaded turning frame gives every riding part's own pose
    ST = {k: {p: np.array(M, float) for p, M in v.items()} for k, v in PL['states'].items()}; LD = [f for f in DM['frames'] if f.get('loaded') and f.get('yoke') == 'raised']; Tf = {f['state']: ST[f['state']].get(CART, I4) @ PP for f in LD}; AT = {}
    for q in (0.0, 1.0, 1.0 + 1 / 3, 1.0 + 2 / 3, 2.0, 3.0, 4.0):
        hit = [s for s, T in Tf.items() if np.allclose(T, Tq(q), atol=1e-5)]
        if not hit: raise SystemExit('no loaded demo state has the cart at route progress %.3f' % q)
        AT[q] = hit
    fr = next(f for f in LD if f.get('motion') and str(f['motion'].get('kind', '')).startswith('turn')); TREF = Tf[fr['state']]; XR = ST[fr['state']]
    RID = sorted(set(GROUP + list(FP['ride']) + [MOD] + list(HK))); OWN = {p: np.linalg.inv(TREF) @ XR.get(p, I4) for p in RID}                       # own motion x park-inverse
    for c in CAS:
        if not np.allclose(TREF @ rot_z(fr['castorOwnDeg'][c], *AXB[c]) @ PI, XR.get(c, I4), atol=1e-4): raise SystemExit('castor swivel convention does not reproduce state %s for %s' % (fr['state'], c))
    if not np.allclose(OWN[FLOCK], tr(0, 0, FLD) @ PI, atol=1e-5): raise SystemExit('floor lock is not released in ' + fr['state'])
    f13 = next((f for f in LD if f['state'] in AT[1.0] and abs(f.get('latchDeg', 0.0) - LR) < 1e-6), None); latch_ok = None if f13 is None else bool(np.allclose(Tq(1.0) @ rot_x(LR, LP[0], LP[1]) @ PI, ST[f13['state']].get(LAT, I4), atol=1e-5))
    if latch_ok is False: raise SystemExit('latch convention does not reproduce ' + f13['state'])
    # ---- pieces: split each castor into fork (keeps the name) + wheel (<name>Wheel); preview-only lug so the spin can be seen
    D = np.load(NPZ, allow_pickle=False); n = D['n']; off = np.r_[0, np.cumsum(n)].astype(np.int64); pts = D['pts']; part = D['part'].astype(str); piece = D['piece'].astype(str); zone = D['zone'].astype(str); isnew = D['isNew'].astype(bool)
    WP = {c: c + 'Wheel' for c in CAS}; MK = {c: 'PV_RollMark_' + c.replace('SM_TL26_CartCastor', '') for c in CAS}; part2 = part.tolist(); SPLIT = {}; VW = {}; add = []
    for c in CAS:
        m = (part == c) & (piece == 'mrf_c_wheel_rnd'); idx = np.flatnonzero(m)
        if not len(idx): raise SystemExit('no mrf_c_wheel_rnd faces in ' + c)
        for f in idx: part2[f] = WP[c]
        V = np.concatenate([pts[off[f]:off[f + 1]] for f in idx]).astype(float); VW[c] = np.unique(np.round(V, 5), axis=0); ax, ay = AXB[c]; cen = (PP @ np.array([ax, ay + TRAIL, WZ, 1.0]))[:3]; axd = PP[:3, :3] @ np.array([1.0, 0.0, 0.0]); rel = VW[c] - cen; rad = np.linalg.norm(rel - np.outer(rel @ axd, axd), axis=1)
        SPLIT[c] = {'fork': c, 'wheel': WP[c], 'forkFaces': int(((part == c) & ~m).sum()), 'wheelFaces': int(len(idx)), 'wheelTriangles': int((n[idx] - 2).sum()), 'kingPinAuthoredUECm': [r3(v) for v in (PP @ np.array([ax, ay, 0.0, 1.0]))[:3]], 'kingPinAxis': [0.0, 0.0, 1.0],
                    'axleCentreAuthoredUECm': [r3(v) for v in cen], 'axleDirAuthored': [r3(v) for v in axd], 'measuredWheelCentreAuthored': [r3(v) for v in VW[c].mean(0)], 'measuredCentreErrorCm': r3(np.linalg.norm(VW[c].mean(0) - cen)),
                    'measuredRadiusCm': [r3(rad.min()), r3(rad.max())], 'layoutSays': {'trail': TRAIL, 'wheelR': WR, 'wheelCentreZ': WZ}, 'previewMark': MK[c]}
        if SPLIT[c]['measuredCentreErrorCm'] > 0.02: raise SystemExit('wheel centre of %s is not where layout.json says' % c)
        lo = (ax - WHW - 0.12, ay + TRAIL - 0.5, WZ + 2.0); hi = (ax + WHW + 0.12, ay + TRAIL + 0.5, WZ + WR - 0.02); X = [(lo[0], lo[1], lo[2]), (hi[0], lo[1], lo[2]), (hi[0], hi[1], lo[2]), (lo[0], hi[1], lo[2]), (lo[0], lo[1], hi[2]), (hi[0], lo[1], hi[2]), (hi[0], hi[1], hi[2]), (lo[0], hi[1], hi[2])]
        for q4 in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)): add.append((MK[c], np.array([X[i] for i in q4], float) @ PP[:3, :3].T + PP[:3, 3], zone[idx[0]]))
    n2 = np.r_[n, [4] * len(add)].astype(n.dtype); pts2 = np.concatenate([pts] + [a[1] for a in add]).astype(pts.dtype); part2 = np.array(part2 + [a[0] for a in add]); piece2 = np.array(piece.tolist() + ['pv_roll_mark'] * len(add)); zone2 = np.array(zone.tolist() + [a[2] for a in add])
    np.savez_compressed(NPZ2, n=n2, pts=pts2, part=part2, piece=piece2, zone=zone2, isNew=np.r_[isnew, np.ones(len(add), bool)]); off2 = np.r_[0, np.cumsum(n2)].astype(np.int64)
    # ---- timeline (seconds): every segment eases from rest to rest
    dur = [max(SEGLEN[0] / V_LIN, 1.0), 90.0 / V_TURN, SEGLEN[2] / V_LIN, max(SEGLEN[3] / V_LIN, 1.0)]
    TL = [('hold', 0.5, 'latch pedal down'), ('seg', dur[0], SEGNAME[0]), ('hold', 0.4, 'stop: latch back, change of direction'), ('seg', dur[1], SEGNAME[1]), ('hold', 0.4, 'stop'), ('seg', dur[2], SEGNAME[2]), ('hold', 0.2, 'stop'),
          ('seg', dur[3], SEGNAME[3]), ('hold', 0.5, 'stopped in the dock'), ('hold', 0.5, 'floor lock set'), ('hold', 0.5, 'end')]
    STARTS = np.r_[0.0, np.cumsum([d for _, d, _ in TL])]; TOTAL = float(STARTS[-1]); NF = int(round(TOTAL * FPS)) + 1
    def at(t):
        q = 0.0
        for i, (kind, d, lab) in enumerate(TL):
            if t <= STARTS[i + 1] + 1e-9 or i == len(TL) - 1:
                u = min(max((t - STARTS[i]) / d, 0.0), 1.0); latch = LR * ease(u) if i == 0 else (LR if i == 1 else (LR * (1 - ease(u)) if i == 2 else 0.0)); lock = FLD if i < 9 else (FLD * (1 - ease(u)) if i == 9 else 0.0)
                return (q + ease(u) if kind == 'seg' else q), latch, lock, lab, i
            q += 1.0 if kind == 'seg' else 0.0
    # ---- castor kinematics: the tread never slides sideways. King pin P moves by dP; trail direction t (pin -> wheel centre), n = perp(t):
    #      d(phi) = -(dP . n) / trail,  rolled distance along t = dP . t,  wheel spin about its axle = -rolled / r
    A4 = {c: np.array([AXB[c][0], AXB[c][1], 0.0, 1.0]) for c in CAS}; T0 = Tq(0.0); phi, roll, trav, slip, path, sgn = {}, {}, {}, {}, {}, {}
    for c in CAS: t = T0[:2, :2] @ np.array([0.0, 1.0]); phi[c] = math.atan2(t[1], t[0]); roll[c] = trav[c] = slip[c] = path[c] = 0.0; sgn[c] = 1.0 if AXB[c][0] > C0[0] else -1.0
    def advance(qa, qb):
        if qb <= qa: return
        Ta, Tb = Tq(qa), Tq(qb); prev = {c: (Ta @ A4[c])[:2] for c in CAS}; ns = max(1, int(math.ceil(max(np.linalg.norm((Tb @ A4[c])[:2] - prev[c]) for c in CAS) / 0.02)))
        for j in range(1, ns + 1):
            T = Tq(qa + (qb - qa) * j / ns)
            for c in CAS:
                P = (T @ A4[c])[:2]; dP = P - prev[c]; prev[c] = P; f = phi[c]; dl = float(np.linalg.norm(dP)); k1 = -(dP[0] * -math.sin(f) + dP[1] * math.cos(f)) / TRAIL; fm = f + k1 / 2
                df = -(dP[0] * -math.sin(fm) + dP[1] * math.cos(fm)) / TRAIL
                if SEED and qb <= 1.0 and trav[c] < 1.0: df += sgn[c] * math.radians(SEED) * min(dl, 1.0 - trav[c])       # the only assumption: a small disturbance on the first cm, else a castor that is pushed backwards never swings
                roll[c] += dP[0] * math.cos(fm) + dP[1] * math.sin(fm); f2 = f + df; dC = dP + TRAIL * np.array([math.cos(f2) - math.cos(f), math.sin(f2) - math.sin(f)]); fh = f + df / 2
                slip[c] += abs(dC[0] * -math.sin(fh) + dC[1] * math.cos(fh)); path[c] += float(np.linalg.norm(dC)); phi[c] = f2; trav[c] += dl
    FR, XFS = [], []; own_prev = {c: 0.0 for c in CAS}; qprev = 0.0
    for i in range(NF):
        t = min(i / FPS, TOTAL); q, latch, lock, lab, item = at(t); advance(qprev, q); T = Tq(q); X = {p: T @ OWN[p] for p in RID}; X[CART] = T @ PI; X[LAT] = T @ rot_x(latch, LP[0], LP[1]) @ PI; X[FLOCK] = T @ tr(0, 0, lock) @ PI; cd = {}
        for c in CAS:
            tw = np.array([math.cos(phi[c]), math.sin(phi[c])]); tb = T[:2, :2].T @ tw; own = math.degrees(math.atan2(-tb[0], tb[1])); own += 360.0 * round((own_prev[c] - own) / 360.0); own_prev[c] = own; spin = -math.degrees(roll[c] / WR)
            X[c] = T @ rot_z(own, *AXB[c]) @ PI; X[WP[c]] = T @ rot_z(own, *AXB[c]) @ rot_x(spin, AXB[c][1] + TRAIL, WZ) @ PI; X[MK[c]] = X[WP[c]]; Wv = VW[c] @ X[WP[c]][:3, :3].T + X[WP[c]][:3, 3]; P = (T @ A4[c])[:2]; cen = Wv.mean(0)
            cd[c] = {'swivelDeg': r3(own), 'spinDeg': r3(spin), 'rolledCm': r3(roll[c]), 'kingPinWorld': [r3(P[0]), r3(P[1])], 'trailDirWorld': [r3(tw[0]), r3(tw[1])], 'wheelCentreMeasured': [r3(v) for v in cen], 'lowestTreadZMeasured': r3(Wv[:, 2].min()),
                     'centreVsModelCm': r3(np.linalg.norm(cen - np.array([P[0] + TRAIL * tw[0], P[1] + TRAIL * tw[1], WZ]))), 'kingPinTravelCm': r3(trav[c])}
        c0 = (T @ np.array([C0[0], C0[1], 0.0, 1.0]))[:2]; FR.append({'i': i, 't': r3(t), 'item': item, 'phase': lab, 'q': round(q, 6), 'cartPose': [r3(c0[0]), r3(c0[1]), r3(math.degrees(math.atan2(T[0, 1], T[0, 0])))], 'latchDeg': r3(latch), 'floorLockUpCm': r3(lock), 'castors': cd})
        XFS.append(X); qprev = q
    PARTS = sorted(XFS[0]); EXPORT = [p for p in PARTS if not p.startswith('PV_')]
    jd({'schema': 'as data/placements.json states: 4x4 UE-cm ship-frame matrices applied to the parts as authored (cart parked)', 'fps': FPS, 'parts': EXPORT, 'previewOnlyParts': sorted(MK.values()),
        'states': {'roll_%04d' % i: {p: np.round(X[p], 6).tolist() for p in PARTS} for i, X in enumerate(XFS)}}, 'roll_states.json', indent=None)
    np.savez_compressed(os.path.join(OUT, 'roll_frames.npz'), parts=np.array(PARTS), M=np.array([[X[p] for p in PARTS] for X in XFS]), t=np.array([f['t'] for f in FR]), q=np.array([f['q'] for f in FR]))
    jd({'fps': FPS, 'frames': FR, 'hierarchy': 'cart -> fork (swivelDeg about the king pin, +Z) -> wheel (spinDeg about the axle, cart-local +X before the swivel); bay coordinates, see split.json for the authored axes'}, 'roll_frames.json', indent=None)
    jd({'note': 'isolated replacement of the four castors only: fork keeps the part name minus the wheel faces, wheel = the mrf_c_wheel_rnd faces unchanged. PV_RollMark_* is a preview lug for the grey frames, not an asset', 'npz': 'pieces_roll.npz', 'castors': SPLIT}, 'split.json')
    # ---- measurements
    def ends(item): return int(min(NF - 1, round(STARTS[item + 1] * FPS)))
    SEG_ITEM = [1, 3, 5, 7]; still = [i for i in range(1, NF) if FR[i]['q'] == FR[i - 1]['q']]; CP = [p for c in CAS for p in (c, WP[c])]
    jit = max([float(np.abs(XFS[i][p] - XFS[i - 1][p]).max()) for i in still for p in CP] or [0.0]); meas = {}
    for c in CAS:
        sw = np.array([f['castors'][c]['swivelDeg'] for f in FR]); tv = np.array([f['castors'][c]['kingPinTravelCm'] for f in FR]); lz = np.array([f['castors'][c]['lowestTreadZMeasured'] for f in FR]); cz = np.array([f['castors'][c]['wheelCentreMeasured'][2] for f in FR]); segs = []
        for k, it in enumerate(SEG_ITEM):
            a, b = int(round(STARTS[it] * FPS)), ends(it); far = np.flatnonzero(np.abs(sw[a:b + 1] - sw[b]) > 5.0); pk = AT[float(k + 1)][0]; pkd = next(f for f in LD if f['state'] == pk)['castorOwnDeg'][c]
            segs.append({'segment': SEGNAME[k], 'swivelBeforeDeg': r3(sw[a]), 'swivelAfterDeg': r3(sw[b]), 'trailWorldBefore': FR[a]['castors'][c]['trailDirWorld'], 'trailWorldAfter': FR[b]['castors'][c]['trailDirWorld'], 'swungDeg': r3(sw[b] - sw[a]),
                         'within5DegAfterKingPinTravelCm': r3(tv[a + far[-1] + 1] - tv[a]) if len(far) and a + far[-1] + 1 <= b else 0.0, 'peakSwivelRateDegPerS': r3(np.abs(np.diff(sw[a:b + 1])).max() * FPS) if b > a else 0.0,
                         'packageSteadyDeg': {'state': pk, 'deg': pkd, 'thisMinusPackageDeg': r3(wrap(sw[b] - pkd))}})
        meas[c] = {'wheelCentreZMeasuredRange': [r3(cz.min()), r3(cz.max())], 'lowestTreadZMeasuredRange': [r3(lz.min()), r3(lz.max())], 'centreVsModelMaxCm': max(f['castors'][c]['centreVsModelCm'] for f in FR),
                   'rolledCmSigned': r3(roll[c]), 'contactPathCm': r3(path[c]), 'rollMinusPathCm': r3(abs(roll[c]) - path[c]), 'sidewaysSlipSumCm': round(slip[c], 5), 'spinTotalDeg': FR[-1]['castors'][c]['spinDeg'], 'segments': segs}
    # ---- low camera that rides with the cart: pick the stand that shows a near and a far wheel best over the key frames
    KEYS = [(0, 0.0), (1, 0.2), (1, 0.45), (2, 0.5), (3, 0.06), (3, 0.3), (3, 0.6), (4, 0.5), (5, 0.06), (5, 0.5), (8, 0.5), (10, 0.9)]; KF = [int(min(NF - 1, round((STARTS[it] + fq * TL[it][1]) * FPS))) for it, fq in KEYS]
    MOVp = set(PARTS); DT = {p: np.array(v['t1'], float) for p, v in MECH['door_machinery']['partTransforms'].items() if 't1' in v}
    def tris_of(mask, xf):
        T_, own_ = [], []; idx = np.flatnonzero(mask)
        for k in np.unique(n2[idx]):
            if k < 3: continue
            f = idx[n2[idx] == k]; P = pts2[off2[f][:, None] + np.arange(k)[None, :]].astype(float)
            for p in np.unique(part2[f]):
                M = xf.get(str(p))
                if M is not None: s_ = part2[f] == p; P[s_] = P[s_] @ M[:3, :3].T + M[:3, 3]
            for i in range(1, k - 1): T_.append(np.stack([P[:, 0], P[:, i], P[:, i + 1]], 1)); own_.append(f)
        return (np.concatenate(T_), np.concatenate(own_)) if T_ else (np.zeros((0, 3, 3)), np.zeros(0, int))
    BLO, BHI = np.array([-430.0, -390.0, -5.0]), np.array([-170.0, -160.0, 130.0]); ism = np.isin(part2, sorted(MOVp)); TFx, OFx = tris_of(~ism, DT); kk = (TFx.max(1) >= BLO).all(1) & (TFx.min(1) <= BHI).all(1); TFx, OFx = TFx[kk], OFx[kk]
    def first_block(E, Q, TR):
        v0 = TR[:, 0]; e1 = TR[:, 1] - v0; e2 = TR[:, 2] - v0; tv = E - v0; qv = np.cross(tv, e1); out = []
        for q_ in Q:
            d = q_ - E; p = np.cross(d, e2); det = (e1 * p).sum(1); ok = np.abs(det) > 1e-9; inv = 1.0 / np.where(ok, det, 1.0); u = (tv * p).sum(1) * inv; v = (qv @ d) * inv; t_ = (e2 * qv).sum(1) * inv
            h = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t_ > 1e-3) & (t_ < 0.99); out.append(int(np.flatnonzero(h)[np.argmin(t_[h])]) if h.any() else -1)
        return np.array(out)
    HF = 46.0; th = math.tan(math.radians(HF / 2)); SCN = []
    for fi in KF: Tm, Om = tris_of(ism, XFS[fi]); SCN.append((np.concatenate([TFx, Tm]), np.concatenate([OFx, Om])))
    def look_at(side, o, b, h):
        xs = -250.0 if side > 0 else -350.0; xs = max(v[0] for v in AXB.values()) if side > 0 else min(v[0] for v in AXB.values()); cc = [c for c in CAS if abs(AXB[c][0] - xs) < 1e-6]; near = max(cc, key=lambda c: AXB[c][1]); far = min(cc, key=lambda c: AXB[c][1])
        return np.array([xs + side * o, AXB[near][1] + b, h, 1.0]), np.array([xs, (AXB[near][1] + AXB[far][1]) / 2 + TRAIL, WZ, 1.0]), near, far
    def score(cand, detail=False):
        eb, tb_, near, far = look_at(*cand); rows = []; tot = 0.0
        for (TR, OW), fi in zip(SCN, KF):
            T = Tq(FR[fi]['q']); E = (T @ eb)[:3]; Tg = (T @ tb_)[:3]; f = (Tg - E) / np.linalg.norm(Tg - E); r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r); u = np.cross(r, f); row = {'frame': fi, 'eye': [r3(v) for v in E], 'target': [r3(v) for v in Tg]}
            for nm, c in (('near', near), ('far', far)):
                X = XFS[fi][WP[c]]; Q = (VW[c] @ X[:3, :3].T + X[:3, 3])[::2]; rel = Q - E; dep = rel @ f; inf = (dep > 2.0) & (np.abs(rel @ r) <= dep * th) & (np.abs(rel @ u) <= dep * th * 9 / 16); keep = ~np.isin(part2[OW], (WP[c], MK[c])); hb = first_block(E, Q, TR[keep]); vis = inf & (hb < 0)
                row[nm] = {'wheel': WP[c], 'visibleFraction': r3(vis.mean()), 'inFrameFraction': r3(inf.mean())}
                if detail and (hb >= 0).any(): ow = OW[keep][hb[hb >= 0]]; nmz, cnt = np.unique(np.char.add(np.char.add(part2[ow], '/'), piece2[ow]), return_counts=True); row[nm]['firstOccluder'] = str(nmz[cnt.argmax()])
            tot += min(row['near']['visibleFraction'], row['far']['visibleFraction']); rows.append(row)
        return tot / len(KF), rows, near, far
    CANDS = [(s, o, b, h) for s in (1.0, -1.0) for o in (8.0, 16.0, 26.0) for b in (38.0, 55.0) for h in (10.0, 18.0)]; SCO = [(score(cd_)[0], cd_) for cd_ in CANDS]; best = max(SCO, key=lambda v: v[0])[1]; bs, rows, near, far = score(best, True); eb, tb_, _, _ = look_at(*best)
    def shot(name, fi, note):
        T = Tq(FR[fi]['q']); return {'name': name, 'kind': 'grey', 'eye': [r3(v) for v in (T @ eb)[:3]], 'target': [r3(v) for v in (T @ tb_)[:3]], 'hfov': HF, 'tags': [TAG], 'state': {'door_machinery': 't1'}, 'xf': {p: np.round(XFS[fi][p], 6).tolist() for p in PARTS},
                         'tint': sorted(MK.values()), 'exposure': 0.0, 'frame': fi, 't': FR[fi]['t'], 'phase': FR[fi]['phase'], 'note': note}
    SH = [shot('k%02d' % (j + 1), fi, 'contact frame %d: %s; low camera riding with the cart; orange = preview lug on each wheel' % (j + 1, FR[fi]['phase'])) for j, fi in enumerate(KF)]
    if CLIP > 0: SH += [shot('c%04d' % fi, fi, 'clip frame') for fi in range(0, NF, CLIP)]
    jd({'placements': {}, 'details': {}, 'follow': {}, 'shots': SH}, 'shots.json', indent=None)
    jd({'workOrder': 'ZG-TL26-CART-ROLL', 'authorStep': 'ZG-TL26-CART-ROLL.1', 'native': False, 'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'package': 'candidate-machinery-cart-return-a (read only)',
        'routeJsonSha256': sha(F_IN['route.json']), 'routeJsonMatchesOrder': sha(F_IN['route.json']) == ROUTE_SHA,
        'route': {'presented': va.get('presented'), 'cartCentreBay': C0, 'segments': [{'name': SEGNAME[k], 'length': SEGLEN[k], 'unit': 'deg' if k == 1 else 'cm', 'seconds': r3(dur[k])} for k in range(4)], 'pivotWorld': CW, 'packageStatesMet': {('%.3f' % k): v for k, v in AT.items()},
                  'ridersFrom': fr['state'], 'latchConventionChecked': latch_ok},
        'timeline': {'fps': FPS, 'frames': NF, 'seconds': r3(TOTAL), 'items': [{'kind': k_, 'seconds': r3(d_), 'what': l_, 'startFrame': int(round(STARTS[i] * FPS))} for i, (k_, d_, l_) in enumerate(TL)], 'meanSpeed': {'cmPerS': V_LIN, 'degPerS': V_TURN}, 'ease': 'smoothstep, rest to rest in every segment'},
        'model': {'rule': 'no sideways slip of the tread: d(phi) = -(dP . n) / trail; rolled = dP . t; spin = -rolled / r', 'trailCm': TRAIL, 'wheelRCm': WR, 'substepCm': 0.02,
                  'assumedDisturbance': {'deg': SEED, 'overFirstCm': 1.0, 'sign': {c: sgn[c] for c in CAS}, 'why': 'the castors stand exactly trailing away from the bay when the cart is pulled back; without any disturbance an ideal castor stays there. Size and sense are an assumption (seed=0 switches it off)'}},
        'castors': meas, 'whileCartStands': {'frames': len(still), 'maxMatrixChangeOfForksAndWheels': jit, 'afterFinalStopFrames': NF - 1 - ends(7)},
        'meshNote': 'the package wheel is a 14-sided prism (corner radius = wheelR): the measured lowest tread point moves between the flat and the corner height as it spins; the wheel centre height does not change. The mesh is not altered',
        'camera': {'rides': 'with the cart (bay coordinates)', 'eyeBay': eb[:3], 'targetBay': tb_[:3], 'hfovDeg': HF, 'nearWheel': WP[near], 'farWheel': WP[far], 'meanOfMinVisibleFraction': r3(bs), 'perKeyFrame': rows, 'candidatesTried': [{'side': s_[0], 'out': s_[1], 'back': s_[2], 'height': s_[3], 'score': r3(v)} for v, s_ in SCO],
                   'check': 'rays from the eye to every second wheel corner against the posed scene (door open); not a render'},
        'notConfirmed': ['没有在客户端或 Unreal 中播放；逐帧矩阵只在作者侧生成。', '起步时的初始扰动（大小、方向）是假设；真实脚轮先向哪边甩取决于地面和受力。', '轮宽 2 cm 的原地搓动、轮与地面的摩擦、车体惯性都没有建模；轮心严格按无侧滑运动学走。',
                         '速度曲线（均速、停顿时长）是作者取值，route.json 里没有速度大小。', '锁钩只在起步前后按包内 -12° 抬放；入端墙坞时锁钩越过挡杆的动作包内没有，这里也没有加。', 'PV_RollMark_* 橙色凸块只为灰模里看见自转，不是资产，不进 FBX。',
                         'FBX 导出走包内 r4_build_bl.py 的 export 模式，未在此核对逐面一致。'],
        'inputs': {k: sha(v) for k, v in F_IN.items()}}, 'roll_report.json')
    print('CART_ROLL', json.dumps({'frames': NF, 'seconds': r3(TOTAL), 'stillJitter': jit, 'camera': {'eyeBay': eb[:3].tolist(), 'score': r3(bs)}, 'castors': {c: {k: meas[c][k] for k in ('lowestTreadZMeasuredRange', 'rolledCmSigned', 'sidewaysSlipSumCm')} for c in CAS}}, ensure_ascii=False), flush=True)

def run_r4(mode, extra):
    argv0 = sys.argv; sys.argv = [argv0[0], '--', P0, NPZ2, OUT, TAG, mode] + extra
    try: exec(compile(open(R4, encoding='utf-8').read(), R4, 'exec'), {'__name__': '__main__', '__file__': R4})          # the package's own builder / Cycles CPU grey render / FBX export, unchanged
    finally: sys.argv = argv0
def render(names):
    shp = os.path.join(OUT, 'shots.json'); have = [s['name'] for s in jl(shp)['shots']]
    for nm in names:
        if nm not in have: raise SystemExit('no such shot in shots.json: ' + nm)
    run_r4('render:%d:%s' % (SAMPLES, ','.join(names)), [shp])
    for nm in names: shutil.copyfile(os.path.join(OUT, 'views', 'raw', 'M1_%s_grey_%s.png' % (nm, TAG)), os.path.join(OUT, nm + '.png')); print('CART_ROLL_FRAME', nm, flush=True)
def export():
    sp = jl(os.path.join(OUT, 'split.json'))['castors']; run_r4('export:%s:TL26_cart_castor_roll' % ','.join(p for c in sp.values() for p in (c['fork'], c['wheel'])), [])
def sheet():
    from PIL import Image, ImageDraw
    SH = jl(os.path.join(OUT, 'shots.json'))['shots']; ks = [s for s in SH if s['name'].startswith('k') and os.path.exists(os.path.join(OUT, s['name'] + '.png'))]; cs = [s for s in SH if s['name'].startswith('c') and os.path.exists(os.path.join(OUT, s['name'] + '.png'))]
    if not ks and not cs: raise SystemExit('no rendered frames yet')
    if ks:
        W, H, C = 640, 360, 4; R = (len(ks) + C - 1) // C; im = Image.new('RGB', (W * C, (H + 22) * R), (24, 24, 24)); dr = ImageDraw.Draw(im)
        for j, s in enumerate(ks):
            x, y = (j % C) * W, (j // C) * (H + 22); im.paste(Image.open(os.path.join(OUT, s['name'] + '.png')).convert('RGB').resize((W, H), Image.LANCZOS), (x, y)); dr.text((x + 6, y + H + 5), '%s  frame %d  t %.2f s  %s' % (s['name'], s['frame'], s['t'], s['phase']), fill=(230, 230, 230))
        im.save(os.path.join(OUT, 'contact.png')); print('CART_ROLL_SHEET', len(ks), 'of', sum(1 for s in SH if s['name'].startswith('k')), flush=True)
    seq = cs if len(cs) >= 2 else ks
    if len(seq) >= 2:
        fr_ = [Image.open(os.path.join(OUT, s['name'] + '.png')).convert('RGB').resize((640, 360), Image.LANCZOS).quantize(64) for s in seq]; dt = [max(20, int(round(1000 * (b['t'] - a['t'])))) for a, b in zip(seq, seq[1:])] + [800]
        fr_[0].save(os.path.join(OUT, 'roll.gif'), save_all=True, append_images=fr_[1:], duration=dt if cs is seq else 700, loop=0)

DONE = all(os.path.exists(os.path.join(OUT, f)) for f in ('roll_report.json', 'shots.json', 'split.json', 'pieces_roll.npz'))
if WORDS[:1] == ['sheet']: sheet()
elif IN_BL and WORDS:
    if not DONE: geometry()
    export() if WORDS[0] == 'export' else render(WORDS[0].split(','))
else: geometry()
with open(os.path.join(OUT, 'SHA256SUMS.txt'), 'w', encoding='utf-8', newline='\n') as f:
    for d_, pat in (('', None), ('fbx', '.fbx')):
        dd = os.path.join(OUT, d_) if d_ else OUT
        for fn in sorted(os.listdir(dd)) if os.path.isdir(dd) else []:
            p = os.path.join(dd, fn)
            if os.path.isfile(p) and fn != 'SHA256SUMS.txt' and (pat is None or fn.endswith(pat)): f.write('%s  %s\n' % (sha(p), (d_ + '/' if d_ else '') + fn))
print('CART_ROLL_DONE', flush=True)