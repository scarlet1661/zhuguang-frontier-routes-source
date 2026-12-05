# TL26 machinery service study (Claude): checks of A (fixed pump) / B (pull-out module) against the current ship (candidate-roof-covers-b assembly).
#  joins      crossings between a new triangle and an existing piece, grouped (the bay is cut into machine_port: only that block's kept faces may touch)
#  mesh       UE degenerate limit of the new triangles, coplanar overlap > 1 mm2 between a new triangle and any triangle nearby (new ones included)
#  aisle      clear width of the machinery aisle (y -345..-115) left by the new pieces (B: latched and pulled)
#  B          hook / keeper trap (nose behind the pin, clearances), release sweep 0..55 deg, pull-out sweep 0..18.5 cm, coupling clearance / parting, tray over rails
#  read       pixel share of the equipment and of the grip fittings at the door and inside stations (cf_ras, 1280 x 720, door open)
#  reach      hand targets from the service standing point
# Usage: python -B mq_check.py <work dir> [tags, default A,B]
import sys, os, json, math, collections, time
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
from cf_ras import raster
WORK = sys.argv[1]; TAGS = sys.argv[2].split(',') if len(sys.argv) > 2 else ['A', 'B']
LO = json.load(open(os.path.join(WORK, 'data', 'layout.json'), encoding='utf-8')); PL = json.load(open(os.path.join(WORK, 'data', 'placements.json'), encoding='utf-8'))
IC = 'SM_TL26_Interior_Crew'; MOD = 'SM_TL26_PV_ServiceModule'; HOOKS = ('SM_TL26_PV_ModuleHookL', 'SM_TL26_PV_ModuleHookR'); DOOR = 'SM_TL26_DoorMachinery'
FP = LO.get('formalParts'); MOD, HOOKS = (FP['module'], tuple(FP['hooks'])) if FP else (MOD, HOOKS)     # the formal scene (mqb_split.py) names the module and hook parts in layout.json
DOOR_OPEN = {DOOR: [[1, 0, 0, 0], [0, 1, 0, -93.0], [0, 0, 1, 0], [0, 0, 0, 1]]}
MB = LO['B']['module']; TRAVEL, HDEG = float(MB['travel']), float(MB['hookRelease']); PY, PZ = MB['hookPivot']; PINY, PINZ, PINR = MB['keeperPin']
AISLE_Y1 = -115.0; STAND = {'A': (-305.0, -300.0), 'B': (-300.0, -300.0)}
grp = lambda S, o: S.part[o] + '/' + S.piece[o]
def box_sel(T, lo, hi, pad): return ((T.max(1) >= lo - pad) & (T.min(1) <= hi + pad)).all(1)
def cross_local(A, Bt):
    n = 0
    for s0 in range(0, len(A), 1500):
        ch = A[s0:s0 + 1500]; mm = box_sel(Bt, ch.reshape(-1, 3).min(0), ch.reshape(-1, 3).max(0), 1e-6)
        if mm.any(): n += B.crossings(ch, Bt[mm])
    return n
def dist_local(A, Bt, pad=40.0):
    if not len(A) or not len(Bt): return None
    m = box_sel(Bt, A.reshape(-1, 3).min(0), A.reshape(-1, 3).max(0), pad)
    if not m.any(): return 1e9
    B2 = Bt[m]; m2 = box_sel(A, B2.reshape(-1, 3).min(0), B2.reshape(-1, 3).max(0), pad); A2 = A[m2]; best = 1e9
    for s0 in range(0, len(A2), 1500):
        ch = A2[s0:s0 + 1500]; mm = box_sel(B2, ch.reshape(-1, 3).min(0), ch.reshape(-1, 3).max(0), min(best, pad))
        if mm.any():
            d = B.tri_dist(ch, B2[mm]); best = min(best, d)
            if best == 0.0: return 0.0
    return best
def rot_x(deg, cy, cz):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[1, 0, 0, 0], [0, c, -s, cy - c * cy + s * cz], [0, s, c, cz - s * cy - c * cz], [0, 0, 0, 1]])
def ty(t): return np.array([[1, 0, 0, 0], [0, 1, 0, t], [0, 0, 1, 0], [0, 0, 0, 1]], float)
REP = {'note': 'CPU preview checks (numpy, exact tri-tri tests); flags installed / unrealVerified / gpuVerified false', 'base': LO['base'], 'now': LO['now'], 'versions': {}}
for tag in TAGS:
    t0 = time.time(); C = B.Pieces(os.path.join(WORK, 'data', 'pieces_%s.npz' % tag)); TN, ON = C.tris(C.new); TE, OE = C.tris(~C.new)
    out = collections.OrderedDict(); out['newTriangles'] = int(len(TN)); out['byPart'] = {p: int((C.part[ON] == p).sum()) for p in sorted(set(C.part[ON]))}
    # ---- joins with existing pieces
    near = box_sel(TE, TN.reshape(-1, 3).min(0), TN.reshape(-1, 3).max(0), 1.0); groups = {}
    for g in sorted({grp(C, o) for o in OE[near]}):
        m = near & np.array([grp(C, o) == g for o in OE]); c = cross_local(TN, TE[m])
        if c: groups[g] = {pcn: cross_local(TN[C.piece[ON] == pcn], TE[m]) for pcn in sorted(set(C.piece[ON]))}; groups[g] = {k: v for k, v in groups[g].items() if v}
    out['crossingsWithExisting'] = groups; print(tag, 'joins', groups, round(time.time() - t0, 1), flush=True)
    # ---- mesh (new + nearby existing)
    keep = C.new | np.isin(np.arange(len(C.n)), OE[near])
    class Sub: pass
    S2 = Sub(); idx = np.flatnonzero(keep); S2.n = C.n[idx]; S2.off = np.r_[0, np.cumsum(S2.n)]; S2.pts = np.concatenate([C.pts[C.off[f]:C.off[f + 1]] for f in idx]); S2.part = C.part[idx]; S2.piece = C.piece[idx]; S2.new = C.new[idx]
    S2.tris = lambda mask, xf=None, S2=S2: B.Pieces.tris(S2, mask, xf)
    mc, cop = B.mesh_checks(S2); out['minCross2Cm4New'] = mc; out['coplanar'] = cop; print(tag, 'mesh', mc, cop, round(time.time() - t0, 1), flush=True)
    # ---- envelope / aisle
    PN = TN.reshape(-1, 3); env = {}
    for pcn in sorted(set(C.piece[ON])):
        P = TN[C.piece[ON] == pcn].reshape(-1, 3); env[pcn] = [[round(float(P[:, k].min()), 1), round(float(P[:, k].max()), 1)] for k in range(3)]
    ymax = float(PN[:, 1].max()); out['envelope'] = {'x': [round(float(PN[:, 0].min()), 1), round(float(PN[:, 0].max()), 1)], 'y': [round(float(PN[:, 1].min()), 1), round(ymax, 1)], 'z': [round(float(PN[:, 2].min()), 1), round(float(PN[:, 2].max()), 1)], 'pieces': env}
    proud = {pcn: round(v[1][1] + 345.0, 1) for pcn, v in env.items() if v[1][1] > -345.0}
    out['aisle'] = {'faceY': -345.0, 'proudOfFace': proud, 'clearWidthNow': 230.0, 'clearWidth': round(AISLE_Y1 - ymax, 1)}
    if tag == 'B':
        TM, OM = C.tris(np.isin(C.part, (MOD,) + HOOKS), {MOD: ty(TRAVEL), HOOKS[0]: ty(TRAVEL) @ rot_x(HDEG, PY, PZ), HOOKS[1]: ty(TRAVEL) @ rot_x(HDEG, PY, PZ)})
        out['aisle']['clearWidthPulled'] = round(AISLE_Y1 - float(TM.reshape(-1, 3)[:, 1].max()), 1); out['aisle']['moduleFrontPulled'] = round(float(TM.reshape(-1, 3)[:, 1].max()) + 345.0, 1)
    # ---- B mechanism
    if tag == 'B':
        mech = {}
        fixed = ~np.isin(C.part, (MOD,) + HOOKS)                                   # everything that does not move: ship + bay + seat
        TF, OF = C.tris(fixed); hooks = np.isin(C.part, HOOKS); plate = hooks & (C.piece != 'mq_h_pin'); pins = C.new & (C.piece == 'mq_b_keeper_pin')
        TP, _ = C.tris(plate); TK, _ = C.tris(pins)
        # trap: the nose faces (+y side of the plate's nose) sit behind the pin: pin centre y -350 > nose max y; nose z range covers the pin
        # the nose = plate points behind the pin (y < pin y) and below the arm (z < pin z + 3): its +y face must sit behind the pin's rear surface
        PP = TP.reshape(-1, 3); nose = PP[(PP[:, 1] < PINY) & (PP[:, 2] < PINZ + 3.0)]; nose_y = float(nose[:, 1].max())
        mech['latched'] = {'noseFrontY': round(nose_y, 2), 'noseZ': [round(float(nose[:, 2].min()), 1), round(float(nose[:, 2].max()), 1)], 'pin': [PINY, PINZ, PINR], 'noseToPinRear': round(PINY - PINR - nose_y, 2), 'hookPinClearance': round(float(dist_local(TP, TK, 10.0)), 3),
                           'hookPinCrossings': cross_local(TP, TK), 'trapped': bool(nose_y < PINY - PINR and nose[:, 2].min() < PINZ + PINR and nose[:, 2].max() > PINZ - PINR)}
        # release sweep: plate + grip about +X through the pivot, against fixed pieces and the module's own cheeks / bars
        TMod, OMod = C.tris(C.part == MOD); rel = {}; sgn = 1.0 if HDEG > 0 else -1.0
        for deg in np.arange(0.0, abs(HDEG) + 0.01, 5.0):
            Tq, _ = C.tris(plate, {HOOKS[0]: rot_x(sgn * deg, PY, PZ), HOOKS[1]: rot_x(sgn * deg, PY, PZ)}); rel[round(float(sgn * deg), 1)] = [cross_local(Tq, TF), cross_local(Tq, TMod)]
        mech['releaseSweep'] = {'degrees': 'crossings [fixed, module] per step', 'steps': rel, 'clean': all(v == [0, 0] for v in rel.values())}
        TqR, _ = C.tris(plate, {HOOKS[0]: rot_x(HDEG, PY, PZ), HOOKS[1]: rot_x(HDEG, PY, PZ)}); PR = TqR.reshape(-1, 3)
        mech['releasedPlateMinZ'] = round(float(PR[:, 2].min()), 2); mech['releasedLowestOverPinBand'] = round(float(PR[(PR[:, 1] > PINY - PINR - 1.0) & (PR[:, 1] < PINY + PINR + 1.0)][:, 2].min()), 2) if ((PR[:, 1] > PINY - PINR - 1.0) & (PR[:, 1] < PINY + PINR + 1.0)).any() else None
        mech['pinTopZ'] = PINZ + PINR; mech['releasedGripY'] = round(float(C.tris(hooks & (C.piece == 'mq_h_grip'), {HOOKS[0]: rot_x(HDEG, PY, PZ), HOOKS[1]: rot_x(HDEG, PY, PZ)})[0].reshape(-1, 3)[:, 1].max()), 1)
        # pull-out sweep: module + hooks released, +Y 0..TRAVEL-0.1 in 0.4 steps, against fixed; the stop lug meets the stop block at TRAVEL (reported as the contact)
        pull = {}; moving = np.isin(C.part, (MOD,) + HOOKS)
        for t in list(np.arange(0.0, TRAVEL - 0.1, 0.4)) + [TRAVEL - 0.1]:
            xf = {MOD: ty(t), HOOKS[0]: ty(t) @ rot_x(HDEG, PY, PZ), HOOKS[1]: ty(t) @ rot_x(HDEG, PY, PZ)}; Tq, _ = C.tris(moving, xf); pull[round(float(t), 1)] = cross_local(Tq, TF)
        mech['pullSweep'] = {'cm': 'crossings with fixed pieces per step (hooks released)', 'steps': pull, 'clean': all(v == 0 for v in pull.values())}
        lug = C.new & (C.piece == 'mq_m_stop_lug'); blk = C.new & (C.piece == 'mq_b_stop_block'); TL_, _ = C.tris(lug, {MOD: ty(TRAVEL)}); TB_, _ = C.tris(blk)
        mech['stop'] = {'travel': TRAVEL, 'lugToBlockAtTravel': round(float(dist_local(TL_, TB_, 5.0)), 3), 'lugToBlockAt0': round(float(dist_local(C.tris(lug)[0], TB_, 30.0)), 2)}
        # couplings: spigot inside the socket when latched; parted when pulled
        cpl = {}
        for sp, so in (('mq_b_spigot_supply', 'mq_m_socket_supply'), ('mq_b_spigot_return', 'mq_m_socket_return')):
            TS_, _ = C.tris(C.new & (C.piece == sp)); TSo, _ = C.tris(C.new & (C.piece == so)); TSp, _ = C.tris(C.new & (C.piece == so), {MOD: ty(TRAVEL)})
            cpl[sp] = {'latchedClearance': round(float(dist_local(TS_, TSo, 10.0)), 3), 'latchedCrossings': cross_local(TS_, TSo), 'spigotTipY': round(float(TS_.reshape(-1, 3)[:, 1].max()), 1),
                       'socketBackYPulled': round(float(TSp.reshape(-1, 3)[:, 1].min()), 1), 'parted': bool(TSp.reshape(-1, 3)[:, 1].min() > TS_.reshape(-1, 3)[:, 1].max())}
        mech['couplings'] = cpl
        TT, _ = C.tris(C.new & (C.piece == 'mq_m_tray')); TR, _ = C.tris(C.new & (C.piece == 'mq_b_rail')); mech['trayOverRails'] = round(float(dist_local(TT, TR, 5.0)), 3)
        out['mechanism'] = mech; print(tag, 'mech', json.dumps({k: v for k, v in mech.items() if k not in ('releaseSweep', 'pullSweep')}), 'release clean', mech['releaseSweep']['clean'], 'pull clean', mech['pullSweep']['clean'], round(time.time() - t0, 1), flush=True)
    # ---- readability at the two stations
    P = os.path.join(WORK, 'data', 'pieces_%s.npz' % tag); rd = {}
    for nm, eye, tgt, hf in (('door', (-150, -270, 162), (-370, -300, 90), 76), ('inside', (-290, -240, 162), (-300, -345, 95), 76)):
        r = raster(P, eye, tgt, hf, 1280, 720, xf=DOOR_OPEN); FB = r['FB']; vis = FB >= 0; key = np.where(vis, r['piece'][np.maximum(FB, 0)], '')
        isnew = np.where(vis, r['part'][np.maximum(FB, 0)], '') != ''; newmask = np.zeros(FB.shape, bool)
        for k in np.unique(key[vis]):
            if k.startswith('mq_'): newmask |= key == k
        equip = newmask & ~np.isin(key, ('mq_face', 'mq_bay_back', 'mq_bay_floor', 'mq_bay_ceiling', 'mq_bay_side', 'mq_lip')); grip = np.isin(key, ('mq_a_handwheel', 'mq_a_lever', 'mq_m_handle', 'mq_h_plate', 'mq_h_grip', 'mq_a_drain_cock'))
        ys, xs = np.nonzero(equip)
        rd[nm] = {'changedPx': int(newmask.sum()), 'equipmentPx': int(equip.sum()), 'gripPx': int(grip.sum()), 'equipmentBboxPx': [int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())] if len(xs) else None, 'of': 1280 * 720}
    out['readability'] = rd
    # ---- reach from the service standing point
    sx, sy = STAND[tag]; reach = {}
    for k, p in LO[tag]['reach'].items(): reach[k] = {'at': p, 'horizontal': round(math.hypot(p[0] - sx, p[1] - sy), 1), 'height': p[2]}
    out['reach'] = {'standing': [sx, sy], 'facing': '-Y', 'targets': reach}
    REP['versions'][tag] = out; print(tag, 'aisle', out['aisle'], 'read', rd, round(time.time() - t0, 1), flush=True)
ALLOW = {IC + '/machine_port', IC + '/deck'}; WHY = {IC + '/machine_port': 'the bay is cut into this block: the new face sheet shares the block edges, the bay walls run inside it', IC + '/deck': 'the new face sheet runs 0.6 cm below the deck plane exactly like the P0 face it replaces (all P0 furniture stands at z -0.6)'}
verdict = {}
for tag in TAGS:
    o = REP['versions'][tag]; bad = [g for g in o['crossingsWithExisting'] if g not in ALLOW]
    ok = (not bad) and not o['coplanar']['pairsAbove1mm2'] and o['minCross2Cm4New'] > 1e-8 and o['aisle']['clearWidth'] >= 150.0
    if tag == 'B':
        m = o['mechanism']; ok = ok and m['latched']['trapped'] and m['latched']['hookPinCrossings'] == 0 and m['releaseSweep']['clean'] and m['pullSweep']['clean'] and all(c['parted'] and c['latchedCrossings'] == 0 for c in m['couplings'].values()) and (m['releasedLowestOverPinBand'] is None or m['releasedLowestOverPinBand'] > m['pinTopZ']) and o['aisle']['clearWidthPulled'] >= 150.0
    verdict[tag] = {'pass': bool(ok), 'unexpectedJoins': bad, 'allowedJoins': {g: WHY[g] for g in o['crossingsWithExisting'] if g in ALLOW}}
REP['verdict'] = verdict
json.dump(REP, open(os.path.join(WORK, 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float)
print('VERDICT', json.dumps(verdict))
