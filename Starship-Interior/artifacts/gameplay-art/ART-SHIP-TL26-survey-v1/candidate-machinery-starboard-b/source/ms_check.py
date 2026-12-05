# TL26 machinery-room starboard cabinet study (Claude): checks of A (flush isolation panel) / B (recessed operating niche) against the current ship (candidate-machinery-module-b assembly).
#  joins      crossings between a new triangle and an existing piece, grouped (the opening is cut into machine_starboard: only that block's kept faces may touch)
#  mesh       UE degenerate limit of the new triangles, coplanar overlap > 1 mm2 between a new triangle and any triangle nearby (new ones included)
#  proud      how far the new pieces stand out of the face plane y -195 into the aisle (A: lever / knob / link; B: the lip only)
#  mechanism  handle sweep OFF..ON (0..90 deg about +Y) in 5 deg steps: moving parts against the fixed pieces and against each other (A: lever / link / pointer)
#  read       pixel share of the station and of the handle at the door and oblique stations (cf_ras, 1280 x 720, door open), OFF and ON
#  stand      the operating point with the port module pulled to its stops: capsule (r 32) distance to the pulled module / hooks, to the starboard face and to the knob
# Usage: python -B ms_check.py <work dir> [tags, default A,B]
import sys, os, json, math, collections, time
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
from cf_ras import raster
WORK = sys.argv[1]; TAGS = sys.argv[2].split(',') if len(sys.argv) > 2 else ['A', 'B']
LO = json.load(open(os.path.join(WORK, 'data', 'layout.json'), encoding='utf-8')); PL = json.load(open(os.path.join(WORK, 'data', 'placements.json'), encoding='utf-8'))
IC = 'SM_TL26_Interior_Crew'; DOOR = 'SM_TL26_DoorMachinery'; DOOR_OPEN = {DOOR: [[1, 0, 0, 0], [0, 1, 0, -93.0], [0, 0, 1, 0], [0, 0, 0, 1]]}
MOVING = {'A': ('SM_TL26_PV_IsoHandle', 'SM_TL26_PV_IsoLink', 'SM_TL26_PV_IsoPointer'), 'B': ('SM_TL26_PV_IsoHandleB',)}
MOD, HOOKS = 'SM_TL26_ServiceModule', ('SM_TL26_ServiceHookL', 'SM_TL26_ServiceHookR')
FP = LO.get('formalParts')                                                       # the formal scene (msb_split.py) names the handle part in layout.json
if FP: MOVING['B'] = (FP['handle'],)
FY = -195.0; STAND = (-300.0, -250.0); CAP_R = 32.0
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
def rot_y(deg, cx, cz):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    return np.array([[c, 0, s, cx - c * cx - s * cz], [0, 1, 0, 0], [-s, 0, c, cz + s * cx - c * cz], [0, 0, 0, 1]])
def tr(dx, dy, dz): return np.array([[1, 0, 0, dx], [0, 1, 0, dy], [0, 0, 1, dz], [0, 0, 0, 1]], float)
def cap_dist(T, cx, cy, r, z0=0.0, z1=178.0):
    """distance from a vertical capsule-ish cylinder (r, z0..z1) to triangles: min over triangle vertices and edge samples of horizontal distance minus r, within the z band"""
    P = T.reshape(-1, 3); best = 1e9
    for a, b in ((T[:, 0], T[:, 1]), (T[:, 1], T[:, 2]), (T[:, 2], T[:, 0])):
        for s in np.linspace(0, 1, 9):
            Q = a + (b - a) * s; m = (Q[:, 2] > z0) & (Q[:, 2] < z1)
            if m.any(): best = min(best, float(np.hypot(Q[m, 0] - cx, Q[m, 1] - cy).min()) - r)
    return best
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
    # ---- envelope / proud of the face
    PN = TN.reshape(-1, 3); env = {}
    for pcn in sorted(set(C.piece[ON])):
        P = TN[C.piece[ON] == pcn].reshape(-1, 3); env[pcn] = [[round(float(P[:, k].min()), 1), round(float(P[:, k].max()), 1)] for k in range(3)]
    out['envelope'] = {'x': [round(float(PN[:, 0].min()), 1), round(float(PN[:, 0].max()), 1)], 'y': [round(float(PN[:, 1].min()), 1), round(float(PN[:, 1].max()), 1)], 'z': [round(float(PN[:, 2].min()), 1), round(float(PN[:, 2].max()), 1)], 'pieces': env}
    out['proudOfFace'] = {'faceY': FY, 'cm': {pcn: round(FY - v[1][0], 2) for pcn, v in env.items() if v[1][0] < FY - 0.05}}
    # ---- mechanism sweep
    mv = MOVING[tag]; XH, ZH = LO[tag]['shaft']; BOSSES = ('ms_a_boss', 'ms_a_ptr_boss', 'ms_b_boss'); PINS = ('ms_a_crank_pin', 'ms_a_ptr_pin')
    fixed = ~np.isin(C.part, mv) & ~np.isin(C.piece, BOSSES); TF, OF = C.tris(fixed); sweep = {}; pairs = {}
    XP, ZP = LO[tag].get('pointer', (None, None)); CR = LO[tag].get('crankRadius', 0.0)
    # the bearings: each hub is let 0.1 cm into its shaft boss (the intended joint); reported apart from the sweep
    TBo, _ = C.tris(np.isin(C.piece, BOSSES)); THu, _ = C.tris(np.isin(C.part, mv) & np.isin(C.piece, ('ms_a_hub', 'ms_a_ptr_hub', 'ms_b_hub'))); bearing = {'hubIntoBossCm': 0.1, 'hubBossCrossings': cross_local(THu, TBo)}
    def xf_at(deg):
        d = {p: rot_y(deg, XH, ZH) for p in mv if 'Handle' in p}
        if 'SM_TL26_PV_IsoPointer' in mv: d['SM_TL26_PV_IsoPointer'] = rot_y(deg, XP, ZP); d['SM_TL26_PV_IsoLink'] = tr(-CR * math.sin(math.radians(deg)), 0.0, CR * (1 - math.cos(math.radians(deg))))
        return d
    for deg in np.arange(0.0, 90.01, 5.0):
        xf = xf_at(float(deg)); Tm, Om = C.tris(np.isin(C.part, mv), xf); sweep[round(float(deg), 1)] = cross_local(Tm, TF)
        if len(mv) > 1:
            pp = {}
            for i in range(len(mv)):
                for j in range(i + 1, len(mv)):
                    Ta, _ = C.tris((C.part == mv[i]) & ~np.isin(C.piece, PINS), xf); Tb, _ = C.tris((C.part == mv[j]) & ~np.isin(C.piece, PINS), xf); pp['%s|%s' % (mv[i].split('_')[-1], mv[j].split('_')[-1])] = cross_local(Ta, Tb)
            pairs[round(float(deg), 1)] = pp
    mech = {'axis': '+Y through (x %.1f, z %.1f)' % (XH, ZH), 'bearing': bearing, 'sweep': {'degrees': 'crossings of the moving parts with fixed pieces (shaft bosses excepted: the bearings) per step', 'steps': sweep, 'clean': all(v == 0 for v in sweep.values())}}
    if pairs:
        mech['movingPairs'] = {'note': 'crossings between moving parts per step, crank pins excepted (they pass through the link: the joints)', 'steps': pairs, 'clean': all(v == 0 for pp in pairs.values() for v in pp.values())}
        TPn, _ = C.tris(np.isin(C.piece, PINS)); TLk, _ = C.tris(C.part == 'SM_TL26_PV_IsoLink'); mech['pinsThroughLink'] = {'crossingsAtOff': cross_local(TPn, TLk), 'pinR': 0.7, 'linkSection': [0.8, 1.8]}
    # clearance of the moving parts to the fixed pieces at OFF, 45, ON (nearest distance)
    mech['clearanceToFixed'] = {str(d): round(float(dist_local(C.tris(np.isin(C.part, mv) & ~np.isin(C.piece, ('ms_a_hub', 'ms_a_ptr_hub', 'ms_b_hub')), xf_at(d))[0], TF, 5.0)), 3) for d in (0.0, 45.0, 90.0)}
    if tag == 'A':
        # crank pins stay inside the link at both ends (pin axis vs link bounds)
        TL_, _ = C.tris(C.part == 'SM_TL26_PV_IsoLink'); L = TL_.reshape(-1, 3)
        mech['link'] = {'lengthX': round(float(L[:, 0].max() - L[:, 0].min()), 2), 'pivotDistance': round(abs(XP - XH), 2), 'yBand': [round(float(L[:, 1].min()), 2), round(float(L[:, 1].max()), 2)], 'inFrontOfHubs': bool(L[:, 1].max() < FY - 4.0)}
        TNd, _ = C.tris(C.new & (C.piece == 'ms_a_needle'), xf_at(90.0)); Nd = TNd.reshape(-1, 3); mech['needleAtOn'] = {'x': [round(float(Nd[:, 0].min()), 1), round(float(Nd[:, 0].max()), 1)], 'z': [round(float(Nd[:, 2].min()), 1), round(float(Nd[:, 2].max()), 1)], 'pointsDown': bool(Nd[:, 2].min() < ZP - 8.0)}
        TNo, _ = C.tris(C.new & (C.piece == 'ms_a_needle')); No = TNo.reshape(-1, 3); mech['needleAtOff'] = {'x': [round(float(No[:, 0].min()), 1), round(float(No[:, 0].max()), 1)], 'pointsToDoor': bool(No[:, 0].max() > XP + 8.0)}
        TLo, _ = C.tris(C.part == 'SM_TL26_PV_IsoLink', xf_at(90.0)); mech['needleToLinkAtOn'] = round(float(dist_local(TNd, TLo, 10.0)), 2); mech['needleToLinkAtOff'] = round(float(dist_local(TNo, TL_, 10.0)), 2)
    if tag == 'B':
        TR_, _ = C.tris(C.new & (C.piece == 'ms_b_guard_ring')); Tk, _ = C.tris(C.part == mv[0]); K = Tk.reshape(-1, 3)
        mech['guardRing'] = {'y': [round(float(TR_.reshape(-1, 3)[:, 1].min()), 2), round(float(TR_.reshape(-1, 3)[:, 1].max()), 2)], 'knobFrontY': round(float(K[:, 1].min()), 2), 'knobBehindRingPlane': bool(K[:, 1].min() > TR_.reshape(-1, 3)[:, 1].min()), 'handleMaxRadius': round(float(np.hypot(K[:, 0] - XH, K[:, 2] - ZH).max()), 2), 'ringInnerRadius': LO['B']['guardRing']['radius'] - 0.7}
    out['mechanism'] = mech; print(tag, 'mech', json.dumps({k: v for k, v in mech.items() if k not in ('sweep', 'movingPairs')}), 'sweep clean', mech['sweep']['clean'], 'pairs clean', mech.get('movingPairs', {}).get('clean'), round(time.time() - t0, 1), flush=True)
    # ---- readability at the two stations, OFF and ON
    P = os.path.join(WORK, 'data', 'pieces_%s.npz' % tag); rd = {}
    for nm, eye, tgt, hf in (('door', (-150, -270, 162), (-340, -210, 95), 76), ('oblique', (-245, -255, 162), (-305, -195, 118), 60)):
        for st in ('off', 'on'):
            xf = dict(DOOR_OPEN); xf.update({p: np.array(M) for p, M in PL['states'][st].items()} if st == 'on' else {})
            r = raster(P, eye, tgt, hf, 1280, 720, xf=xf); FB = r['FB']; vis = FB >= 0; key = np.where(vis, r['piece'][np.maximum(FB, 0)], ''); prt = np.where(vis, r['part'][np.maximum(FB, 0)], '')
            newmask = np.zeros(FB.shape, bool)
            for k in np.unique(key[vis]):
                if k.startswith('ms_'): newmask |= key == k
            station = newmask & ~np.isin(key, ('ms_face',)); handle = np.isin(prt, mv); lever = np.isin(key, ('ms_a_lever', 'ms_a_knob', 'ms_b_lever', 'ms_b_knob')); ptr = np.isin(key, ('ms_a_needle', 'ms_a_scale', 'ms_a_mark_off', 'ms_a_mark_on'))
            ys, xs = np.nonzero(station)
            rd[nm + '_' + st] = {'changedPx': int(newmask.sum()), 'stationPx': int(station.sum()), 'movingPartsPx': int(handle.sum()), 'leverKnobPx': int(lever.sum()), 'pointerScalePx': int(ptr.sum()), 'stationBboxPx': [int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())] if len(xs) else None, 'of': 1280 * 720}
    out['readability'] = rd
    # ---- standing check with the port module pulled
    sx, sy = STAND; pulled = {p: np.array(M) for p, M in PL['states']['pulled'].items()}
    TMp, _ = C.tris(np.isin(C.part, (MOD,) + HOOKS), pulled); TS_, _ = C.tris((C.part == IC) & (C.piece == 'machine_starboard')); Tk, _ = C.tris(np.isin(C.part, mv)); TNew, _ = C.tris(C.new & (C.part == IC))
    stand = {'standing': [sx, sy], 'facing': '+Y (the starboard face)', 'capsuleR': CAP_R, 'capsuleY': [sy - CAP_R, sy + CAP_R], 'toPulledModule': round(cap_dist(TMp, sx, sy, CAP_R), 1), 'moduleFrontPulledY': round(float(TMp.reshape(-1, 3)[:, 1].max()), 1),
             'toStarboardFacePlane': round(FY - (sy + CAP_R), 1), 'toHandleOff': round(cap_dist(Tk, sx, sy, CAP_R), 1), 'toNewFixedPieces': round(cap_dist(TNew, sx, sy, CAP_R), 1), 'aisleLeftBesideCapsulePulled': round(float((sy - CAP_R) - TMp.reshape(-1, 3)[:, 1].max()), 1)}
    reach = {}
    for k, p in LO[tag]['reach'].items(): reach[k] = {'at': p, 'horizontal': round(math.hypot(p[0] - sx, p[1] - sy), 1), 'height': p[2]}
    stand['reach'] = reach; out['stand'] = stand
    REP['versions'][tag] = out; print(tag, 'proud', out['proudOfFace'], 'read', rd, 'stand', stand, round(time.time() - t0, 1), flush=True)
ALLOW = {IC + '/machine_starboard', IC + '/deck'}; WHY = {IC + '/machine_starboard': 'the opening is cut into this block: the new face sheet shares the block edges, the recess / niche walls run inside it', IC + '/deck': 'the new face sheet runs 0.6 cm below the deck plane exactly like the P0 face it replaces (all P0 furniture stands at z -0.6)'}
verdict = {}
for tag in TAGS:
    o = REP['versions'][tag]; bad = [g for g in o['crossingsWithExisting'] if g not in ALLOW]; m = o['mechanism']
    ok = (not bad) and not o['coplanar']['pairsAbove1mm2'] and o['minCross2Cm4New'] > 1e-8 and m['sweep']['clean'] and m.get('movingPairs', {}).get('clean', True) and o['stand']['toPulledModule'] > 0 and o['stand']['toHandleOff'] > 0
    if tag == 'A': ok = ok and m['link']['inFrontOfHubs'] and m['needleAtOn']['pointsDown'] and m['needleAtOff']['pointsToDoor']
    if tag == 'B': ok = ok and m['guardRing']['knobBehindRingPlane'] and m['guardRing']['handleMaxRadius'] < m['guardRing']['ringInnerRadius'] and max(o['proudOfFace']['cm'].values(), default=0.0) <= 1.0
    verdict[tag] = {'pass': bool(ok), 'unexpectedJoins': bad, 'allowedJoins': {g: WHY[g] for g in o['crossingsWithExisting'] if g in ALLOW}}
REP['verdict'] = verdict
json.dump(REP, open(os.path.join(WORK, 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=float)
print('VERDICT', json.dumps(verdict))
