# -*- coding: utf-8 -*-
# TL26 机务舱 A 检修车: 端墙坞最后 15 cm 推入 -> 锁钩越过挡杆 -> 落扣 -> 踩下驻车脚撑 (Claude, ZG-TL26-CART-DOCK-LATCH-MOTION.1)
#   几何:  <blender python> -B dock_latch.py <ART-SHIP-TL26-survey-v1 dir> <out dir> <roll_frames.json>
#   出图:  blender --background --factory-startup --python dock_latch.py -- <art dir> <out dir> <roll_frames.json> <shot name>     (one frame per run)
#   合图:  blender ... -- <art dir> <out dir> <roll_frames.json> sheet
# 只读: candidate-machinery-cart-return-a (layout, demo, source/r4_build_bl.py), candidate-cart-wheel-handoff (pieces_roll.npz, roll_states.json, roll_report.json), staging-p0, roll_frames.json
# Author-side geometry (numpy) and Cycles CPU grey frames; not a client run.
import sys, os, json, math, hashlib, shutil
sys.dont_write_bytecode = True
import numpy as np
try:
    import bpy; IN_BL = True
except Exception: IN_BL = False
AV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
ART, OUT, RFJ = (os.path.abspath(a) for a in AV[:3]); MODE = AV[3] if len(AV) > 3 else 'geometry'
CAND = os.path.join(ART, 'candidate-machinery-cart-return-a'); WH = os.path.join(ART, 'candidate-cart-wheel-handoff'); P0 = os.path.join(ART, 'staging-p0'); R4 = os.path.join(CAND, 'source', 'r4_build_bl.py'); NPZ = os.path.join(WH, 'pieces_roll.npz'); TAG = 'latch'
if os.path.basename(OUT) != 'candidate-cart-dock-latch-motion' or os.path.dirname(OUT) != ART: raise SystemExit('output must be <art>/candidate-cart-dock-latch-motion')
os.makedirs(os.path.join(OUT, 'motion'), exist_ok=True); I4 = np.eye(4)
jl = lambda p: json.load(open(p, encoding='utf-8'))
def jd(o, rel, indent=1):
    json.dump(o, open(os.path.join(OUT, rel), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=indent, separators=None if indent else (',', ':'), default=lambda v: v.tolist() if hasattr(v, 'tolist') else str(v))
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
r3 = lambda v: round(float(v), 3) + 0.0; ease = lambda u: u * u * (3.0 - 2.0 * u)
def rot_x(deg, cy, cz):
    t = math.radians(deg); c, s = math.cos(t), math.sin(t); M = np.eye(4); M[1:3, 1:3] = [[c, -s], [s, c]]; p = np.array([0.0, cy, cz]); M[:3, 3] = p - M[:3, :3] @ p; return M

# ---------------------------------------------------------------- 2D: latch profile against the keeper bar (both are prisms along the same axis)
def sat(A, B):
    """convex polygons (ccw or cw): > 0 exact distance, <= 0 minus the smallest push that separates them"""
    best = -1e9
    for P, Q in ((A, B), (B, A)):
        c = P.mean(0)
        for i in range(len(P)):
            e = P[(i + 1) % len(P)] - P[i]; nrm = np.array([e[1], -e[0]]); L = np.linalg.norm(nrm)
            if L < 1e-12: continue
            nrm = nrm / L
            if (c - P[i]) @ nrm > 0: nrm = -nrm
            best = max(best, float((Q @ nrm).min() - (P @ nrm).max()))
    if best <= 0: return best
    d = 1e9
    for P, Q in ((A, B), (B, A)):
        for i in range(len(P)):
            a, b = P[i], P[(i + 1) % len(P)]; ab = b - a; t = np.clip(((Q - a) @ ab) / (ab @ ab), 0, 1); d = min(d, float(np.linalg.norm(Q - (a + t[:, None] * ab), axis=1).min()))
    return d
def rot2(P, deg, piv):
    t = math.radians(deg); c, s = math.cos(t), math.sin(t); R = np.array([[c, -s], [s, c]]); return (P - piv) @ R.T + piv

def geometry():
    LO = jl(os.path.join(CAND, 'data', 'layout.json')); DM = jl(os.path.join(CAND, 'data', 'demo.json')); REP = jl(os.path.join(WH, 'roll_report.json')); RS = jl(os.path.join(WH, 'roll_states.json'))['states']; RF = jl(RFJ)['frames']
    FP = LO['formalParts']; CART, FLOCK = FP['cart'], FP['floorLock']; LAT = LO['cart']['latch']; PP = np.array(LO['cart']['parkTransform'], float); PI = np.linalg.inv(PP)
    LP = np.array(LO['cart']['B']['dock']['latch']['pivot'], float); LR = float(LO['cart']['B']['dock']['latch']['release']); FLD = float(LO['floorLock']['drop'])
    items = {it['what']: it['startFrame'] for it in REP['timeline']['items']}; F0, FS, FL, FE = items['docking stroke'], items['stopped in the dock'], items['floor lock set'], items['end']; F1 = int(REP['timeline']['frames']) - 1; FPS = float(REP['timeline']['fps'])
    key = lambda i: 'roll_%04d' % i; X = {i: {p: np.array(M, float) for p, M in RS[key(i)].items()} for i in range(F0, F1 + 1)}; PARTS = sorted(X[F0]); MARKS = [p for p in PARTS if p.startswith('PV_')]
    Tc = {i: X[i][CART] @ PP for i in X}; dd = {i: float(np.linalg.norm(Tc[i][:2, 3] - PP[:2, 3])) for i in X}
    for i in X: assert np.allclose(Tc[i][:3, :3], PP[:3, :3], atol=1e-6), 'the cart turns in the docking stroke'
    assert abs(dd[F0] - 15.0) < 0.01 and dd[FS] < 1e-6, (dd[F0], dd[FS])
    # convention of the latch matrix, on a frame of the handed-over motion where the pedal is down
    chk = next(f['i'] for f in RF if abs(f['latchDeg'] - LR) < 1e-9); Xc = {p: np.array(M, float) for p, M in RS[key(chk)].items()}
    assert np.allclose(Xc[CART] @ PP @ rot_x(LR, *LP) @ PI, Xc[LAT], atol=1e-5), 'latch convention'
    for i in X: assert abs(RF[i]['latchDeg']) < 1e-9 and np.allclose(Tc[i] @ PI, X[i][LAT], atol=1e-5), 'handed-over latch is not at 0 in the stroke'
    # ---- pieces
    D = np.load(NPZ, allow_pickle=False); n = D['n'].astype(np.int64); off = np.r_[0, np.cumsum(n)]; pts = D['pts'].astype(float); part = D['part'].astype(str); piece = D['piece'].astype(str)
    def face_pts(mask): return np.concatenate([pts[off[f]:off[f + 1]] for f in np.flatnonzero(mask)])
    def bay(P): return P @ PI[:3, :3].T + PI[:3, 3]
    LB = bay(face_pts((part == LAT) & (piece == 'mh_b_latch'))); prof = np.unique(np.round(LB[:, 1:], 4), axis=0); ys, zs = np.unique(prof[:, 0]), np.unique(prof[:, 1]); assert len(prof) == 6 and len(ys) == 3 and len(zs) == 3, prof
    NOSE = np.array([[ys[0], zs[0]], [ys[1], zs[0]], [ys[1], zs[2]], [ys[0], zs[2]]]); BODY = np.array([[ys[1], zs[1]], [ys[2], zs[1]], [ys[2], zs[2]], [ys[1], zs[2]]]); latx = [float(LB[:, 0].min()), float(LB[:, 0].max())]
    BB = bay(face_pts((part == 'SM_TL26_Interior_Crew') & (piece == 'mh_b_park_keeper_bar'))); bp = np.unique(np.round(BB[:, 1:], 4), axis=0); bc = bp.mean(0); BAR = bp[np.argsort(np.arctan2(bp[:, 1] - bc[1], bp[:, 0] - bc[0]))]; barx = [float(BB[:, 0].min()), float(BB[:, 0].max())]
    assert barx[0] < latx[0] and latx[1] < barx[1]
    def clear(parts2d, th, d): bar = BAR + np.array([-d, 0.0]); return min(sat(rot2(Pg, th, LP), bar) for Pg in parts2d)
    ORIG = [NOSE, BODY]
    # proposal B: lead-in ramp on the nose (0.5 longer towards the wall, tip 0.5 wide); the retaining face and everything else stay
    EXT, TIP, RTOP = 0.5, 0.5, 23.0
    NOSE_B = np.array([[ys[0] - EXT, RTOP], [ys[1] - TIP, zs[0]], [ys[1], zs[0]], [ys[1], zs[2]], [ys[0] - EXT, zs[2]]]); PROP = [NOSE_B, BODY]; ramp_deg = math.degrees(math.atan2(RTOP - zs[0], (ys[1] - TIP) - (ys[0] - EXT)))
    DS = np.round(np.arange(15.0, -1e-9, -0.01), 2)
    def required(parts2d, margin=0.0):
        out = []
        for d in DS:
            th = 0.0
            while clear(parts2d, th, d) <= margin and th > -30.0: th -= 0.05
            out.append(th)
        return np.array(out)
    def summary(parts2d, label):
        c0 = np.array([clear(parts2d, 0.0, d) for d in DS]); hit = np.flatnonzero(c0 <= 0); req = required(parts2d); jump = np.abs(np.diff(req)); j = int(jump.argmax()); k = int(req.argmin())
        return {'profile': label, 'latchHeldAt0': {'firstContactAtCmBeforeHome': r3(DS[hit[0]]) if len(hit) else None, 'lastContactAtCmBeforeHome': r3(DS[hit[-1]]) if len(hit) else None, 'maxPenetrationCm': r3(-c0.min()) if len(hit) else 0.0, 'atCmBeforeHome': r3(DS[int(c0.argmin())]),
                                                'atHomeClearanceCm': r3(c0[-1])},
                'liftNeededToPass': {'maxDeg': r3(req[k]), 'atCmBeforeHome': r3(DS[k]), 'withinMechanismRange': bool(req[k] >= LR - 1e-9), 'mechanismRangeDeg': [0.0, LR], 'largestStepDegPer0.01cm': r3(jump[j]), 'stepAtCmBeforeHome': r3(DS[j + 1]),
                                     'backTo0AtCmBeforeHome': r3(DS[np.flatnonzero(req < 0)[-1] + 1]) if (req < 0).any() and np.flatnonzero(req < 0)[-1] + 1 < len(DS) else None}}, req
    S_ORIG, req_o = summary(ORIG, 'frozen SM_TL26_CartLatch / mh_b_latch'); S_PROP, req_p = summary(PROP, 'proposal B (ramped nose, not built)')
    # ---- the pedal-held motion on the frozen parts: frames F0..F1
    PRESS, HOLD, DROP = 8, 3, 6
    def theta(fr):                                                     # fr may be fractional
        if fr <= F0: return 0.0
        if fr < F0 + PRESS: return LR * ease((fr - F0) / PRESS)
        if fr <= FS + HOLD: return LR
        if fr < FS + HOLD + DROP: return LR * (1.0 - ease((fr - FS - HOLD) / DROP))
        return 0.0
    assert FS + HOLD + DROP <= FL
    def d_at(fr): a = int(math.floor(fr)); b = min(a + 1, F1); return dd[a] + (dd[b] - dd[a]) * (fr - a)
    sub = np.round(np.arange(F0, FS + HOLD + DROP + 1e-9, 0.05), 2); cp = np.array([clear(ORIG, theta(f), d_at(f)) for f in sub]); kmin = int(cp.argmin())
    PED = {'minClearanceLatchToBarCm': r3(cp[kmin]), 'atFrame': r3(sub[kmin]), 'atCmBeforeHome': r3(d_at(sub[kmin])), 'latchDeg': r3(theta(sub[kmin])), 'contact': bool(cp[kmin] <= 0), 'substepFrames': 0.05,
           'schedule': {'pressFrames': [F0, F0 + PRESS], 'heldUntilFrame': FS + HOLD, 'dropFrames': [FS + HOLD, FS + HOLD + DROP], 'floorLockFrames': [FL, FE], 'deg': LR}}
    NEW = {}
    for i in X:
        S = dict(X[i]); S[LAT] = Tc[i] @ rot_x(theta(i), *LP) @ PI; NEW[i] = S
    # ---- 3D check of every frame: real triangles, pieces as closed solids
    def tris(mask):
        T = []
        for f in np.flatnonzero(mask):
            P = pts[off[f]:off[f + 1]]
            for k in range(1, len(P) - 1): T.append([P[0], P[k], P[k + 1]])
        return np.array(T, float).reshape(-1, 3, 3)
    MOV = [p for p in PARTS if p not in MARKS]; G = {}
    for p in MOV:
        for pc in sorted(set(piece[part == p])): G[p.replace('SM_TL26_', '') + '/' + pc] = {'part': p, 'T': tris((part == p) & (piece == pc)), 'fixed': False}
    lo, hi = np.array([-403.0, -335.0, -2.0]), np.array([-335.0, -205.0, 60.0]); fx = ~np.isin(part, PARTS)
    fmin = np.array([pts[off[f]:off[f + 1]].min(0) for f in range(len(n))]); fmax = np.array([pts[off[f]:off[f + 1]].max(0) for f in range(len(n))]); near = fx & (fmax >= lo).all(1) & (fmin <= hi).all(1)
    for p in sorted(set(part[near])):
        for pc in sorted(set(piece[near & (part == p)])): G[p.replace('SM_TL26_', '') + '/' + pc] = {'part': p, 'T': tris(near & (part == p) & (piece == pc)), 'fixed': True}
    def posed(g, S): M = S.get(g['part']); return g['T'] if (g['fixed'] or M is None) else g['T'] @ M[:3, :3].T + M[:3, 3]
    def samples(T, step=0.25, cap=700):
        while True:
            e = np.linalg.norm(T - np.roll(T, -1, 1), axis=2).max(1); k = np.maximum(1, np.ceil(e / step).astype(int)); tot = int(((k + 1) * (k + 2) // 2).sum())
            if tot <= cap: break
            step *= 1.25
        out = []
        for q in np.unique(k):
            i, j = np.meshgrid(np.arange(q + 1), np.arange(q + 1), indexing='ij'); m = (i + j) <= q; W = np.stack([1 - (i[m] + j[m]) / q, i[m] / q, j[m] / q], 1); out.append(np.einsum('mw,nwd->nmd', W, T[k == q]).reshape(-1, 3))
        return np.concatenate(out)
    def seg_hits(E0, E1, T):
        v0 = T[:, 0]; e1 = T[:, 1] - v0; e2 = T[:, 2] - v0; d = (E1 - E0)[:, None, :]; p = np.cross(d, e2[None]); det = (e1[None] * p).sum(-1); ok = np.abs(det) > 1e-10; inv = 1.0 / np.where(ok, det, 1.0); tv = E0[:, None, :] - v0[None]
        u = (tv * p).sum(-1) * inv; q = np.cross(tv, e1[None]); v = (d * q).sum(-1) * inv; t = (e2[None] * q).sum(-1) * inv; eps = 1e-6
        return ok & (u > eps) & (v > eps) & (u + v < 1 - eps) & (t > eps) & (t < 1 - eps)
    def crossing(A, B):
        ea = A[:, [0, 1, 2]].reshape(-1, 3), A[:, [1, 2, 0]].reshape(-1, 3); eb = B[:, [0, 1, 2]].reshape(-1, 3), B[:, [1, 2, 0]].reshape(-1, 3); return int(seg_hits(ea[0], ea[1], B).sum() + seg_hits(eb[0], eb[1], A).sum())
    def mind(Pa, Pb):
        best = 1e9
        for s in range(0, len(Pa), 256): best = min(best, float(np.sqrt(((Pa[s:s + 256, None, :] - Pb[None]) ** 2).sum(-1).min())))
        return best
    RAY = np.array([0.5377, 0.6113, 0.5806]); RAY /= np.linalg.norm(RAY)
    def depth(Pa, B, Pb):
        ins = (seg_hits(Pa, Pa + RAY * 1e4, B).sum(1) % 2) == 1
        if not ins.any(): return 0.0
        Q = Pa[ins]; return float(np.sqrt(((Q[:, None, :] - Pb[None]) ** 2).sum(-1).min(1)).max())
    FOCUS = [k for k, g in G.items() if not g['fixed'] and (g['part'] in (LAT, FLOCK) or k.endswith('/mh_b_cone_rnd') or g['part'].endswith('Wheel'))]
    DESIGN = [(('CartLatch/mh_b_latch', 'ServiceCart/mh_b_latch_pin'), 'pivot pin through the latch (bearing, base package)'), (('CartFloorLock/mr_a_lock_rod', 'ServiceCart/mr_a_lock_body'), 'plunger rod runs in its guide (base package)'),
              (('Wheel/mrf_c_wheel_rnd', '/mrf_c_axle'), 'axle stays with the fork and passes through the tyre (wheel package)'), (('ServiceCart/mh_b_cone_rnd', 'ServiceCart/'), 'cones are part of the cart body')]
    def design(a, b):
        for (s1, s2), why in DESIGN:
            if (s1 in a and s2 in b) or (s1 in b and s2 in a): return why
        return None
    def run(states, frames):
        res = {}; prev = None; cache = None
        for i in frames:
            S = states[i]; sig = tuple(np.round(S[p], 6).tobytes() for p in MOV)
            if sig == prev: continue
            prev = sig; W = {k: posed(g, S) for k, g in G.items()}; bb = {k: (t.min((0, 1)), t.max((0, 1))) for k, t in W.items()}; smp = {}
            def sm(k):
                if k not in smp: smp[k] = samples(W[k])
                return smp[k]
            for a in [k for k in G if not G[k]['fixed']]:
                foc = a in FOCUS
                for b in G:
                    if b == a or (not G[b]['fixed'] and (not foc or G[b]['part'] == G[a]['part'] or (b in FOCUS and b < a))): continue
                    mg = 1.5 if foc else 0.0
                    if (bb[a][0] > bb[b][1] + mg).any() or (bb[b][0] > bb[a][1] + mg).any(): continue
                    x = crossing(W[a], W[b]); r = res.setdefault((a, b), {'crossFrames': 0, 'maxCross': 0, 'crossFrame': None, 'minGap': 1e9, 'gapFrame': None, 'maxDepth': 0.0, 'depthFrame': None})
                    if x:
                        r['crossFrames'] += 1; dp = max(depth(sm(a), W[b], sm(b)), depth(sm(b), W[a], sm(a)))
                        if x > r['maxCross']: r['maxCross'], r['crossFrame'] = x, i
                        if dp > r['maxDepth'] or r['depthFrame'] is None: r['maxDepth'], r['depthFrame'] = max(dp, r['maxDepth']), i
                    elif foc:
                        gp = mind(sm(a), sm(b))
                        if gp < r['minGap']: r['minGap'], r['gapFrame'] = gp, i
        rows = []
        for (a, b), r in sorted(res.items()):
            if not r['maxCross'] and r['minGap'] > 1.5: continue
            why = design(a, b); fr_ = r['depthFrame'] if r['maxCross'] else r['gapFrame']
            rows.append({'a': a, 'b': b, 'crosses': bool(r['maxCross']), 'framesCrossing': r['crossFrames'], 'maxSampledPenetrationCm': r3(r['maxDepth']) if r['maxCross'] else 0.0, 'minSampledGapCm': None if r['minGap'] > 1e8 else r3(r['minGap']), 'atFrame': fr_,
                         'pose': None if fr_ is None else {'cmBeforeHome': r3(dd[fr_]), 'latchDeg': r3(math.degrees(math.atan2(-(np.linalg.inv(Tc[fr_]) @ states[fr_][LAT] @ PP)[1, 2], (np.linalg.inv(Tc[fr_]) @ states[fr_][LAT] @ PP)[1, 1]))), 'floorLockUpCm': RF[fr_]['floorLockUpCm']},
                         'class': ('design contact: ' + why) if why else ('NOT a design contact: faces pass through each other' if r['maxCross'] else 'clear')})
        return rows
    FRS = list(range(F0, F1 + 1)); ROWS_NEW = run(NEW, FRS); ROWS_OLD = [r for r in run(X, FRS) if 'CartLatch' in r['a'] or 'CartLatch' in r['b']]
    bad = [r for r in ROWS_NEW if r['class'].startswith('NOT')]
    # ---- frames file (the animation): same state convention as the wheel package, same frame numbers
    jd({'schema': 'as candidate-cart-wheel-handoff/roll_states.json: 4x4 UE-cm ship-frame matrices on the parts as authored', 'fps': FPS, 'frames': [F0, F1], 'changedPart': LAT, 'everyOtherPart': 'matrix for matrix the wheel package (cart, four forks, four tyres, floor lock, yoke, lift parts, pump, hooks)',
        'notAssets': MARKS, 'states': {key(i): {p: np.round(M, 6).tolist() for p, M in NEW[i].items()} for i in FRS}}, 'motion/dock_latch_states.json', indent=None)
    jd({'fps': FPS, 'frames': [{'i': i, 't': RF[i]['t'], 'phase': ('push in, pedal going down' if i < F0 + PRESS else 'push in, pedal held' if i < FS else 'home, pedal held' if i <= FS + HOLD else 'pedal let go: latch drops' if i < FS + HOLD + DROP else 'latched' if i < FL else 'floor lock going down' if i < FE else 'locked'),
                                    'cmBeforeHome': r3(dd[i]), 'latchDeg': r3(theta(i)), 'latchDegInWheelPackage': RF[i]['latchDeg'], 'floorLockUpCm': RF[i]['floorLockUpCm'], 'latchToBarClearanceCm': r3(clear(ORIG, theta(i), dd[i])),
                                    'castors': {c: {k: v[k] for k in ('swivelDeg', 'spinDeg')} for c, v in RF[i]['castors'].items()}} for i in FRS],
        'localAnglesFrom': 'roll_frames.json (engineering evidence copy), unchanged'}, 'motion/dock_latch_frames.json', indent=None)
    # ---- shots: one close station that sees hook mouth and bar, three poses + the clash of the handed-over motion; one standing eye
    fa = min(FRS[:FS - F0], key=lambda i: abs(dd[i] - 3.4)); fb = min(FRS[:FS - F0], key=lambda i: abs(dd[i] - (1.6))); fc = FS + HOLD + DROP; dcl = S_ORIG['latchHeldAt0']['atCmBeforeHome']; fx_ = min(FRS[:FS - F0 + 1], key=lambda i: abs(dd[i] - dcl))
    barW = face_pts((part == 'SM_TL26_Interior_Crew') & (piece == 'mh_b_park_keeper_bar')); bcen = barW.mean(0); ring = np.unique(np.round(barW[barW[:, 1] < bcen[1]], 4), axis=0); bsel = np.concatenate([ring * [1, 0, 1] + [0, bcen[1] + o_, 0] for o_ in (-3.2, -2.4, -1.6, 1.6, 2.4, 3.2)])
    occF = np.concatenate([g['T'] for g in G.values() if g['fixed']]); noseA = face_pts((part == LAT) & (piece == 'mh_b_latch')); noseA = noseA[(noseA @ PI[:3, :3].T + PI[:3, 3])[:, 1] <= ys[1] + 1e-6]
    def vis(E, Q, TR):
        return float((~seg_hits(np.repeat(E[None], len(Q), 0), E + 0.97 * (Q - E), TR).any(1)).mean())
    best = None
    for ex in (-398.5, -396.0, -393.0, -390.0, -387.0, -383.0, -379.0, -374.0):
        for dy in (-30.0, -22.0, -16.0, -11.0, -7.0, -4.0, 4.0, 7.0, 11.0, 16.0, 22.0, 30.0):
            for ez in (14.0, 18.0, 22.0, 26.0, 30.0, 36.0, 44.0):
                E = np.array([ex, bcen[1] + dy, ez]); sc = 1.0
                for i in (fa, fb, fc):
                    S = NEW[i]; TR = np.concatenate([occF] + [posed(g, S) for k, g in G.items() if not g['fixed'] and g['part'] != LAT]); M = S[LAT]; sc = min(sc, vis(E, bsel, TR), vis(E, noseA @ M[:3, :3].T + M[:3, 3], TR))
                if best is None or sc > best[0]: best = (sc, E)
    EYE = best[1]; TGT = [r3(bcen[0] + 1.5), r3(bcen[1]), r3(bcen[2] + 0.8)]
    def shot(name, S, eye, tgt, hfov, note, **kw): return dict({'name': name, 'kind': 'grey', 'eye': [r3(v) for v in eye], 'target': tgt, 'hfov': hfov, 'tags': [TAG], 'state': {'door_machinery': 't1'}, 'xf': {p: np.round(M, 6).tolist() for p, M in S.items()}, 'tint': [LAT], 'hide': MARKS, 'exposure': 0.0, 'note': note}, **kw)
    op = next(f for f in DM['frames'] if f['state'] == 'demo_18')['operatorWorld']; pedW = face_pts((part == LAT) & (piece == 'mh_b_pedal')); Mb = NEW[fb][LAT]; pedc = (pedW @ Mb[:3, :3].T + Mb[:3, 3]).mean(0)
    SH = [shot('close_a', NEW[fa], EYE, TGT, 34, 'pedal held, nose lifted, %.2f cm before home' % dd[fa], frame=fa), shot('close_b', NEW[fb], EYE, TGT, 34, 'pedal held, nose over the bar, %.2f cm before home' % dd[fb], frame=fb),
          shot('close_c', NEW[fc], EYE, TGT, 34, 'home, pedal let go, hook behind the bar', frame=fc), shot('close_clash', X[fx_], EYE, TGT, 34, 'the handed-over motion (latch kept at 0): nose inside the bar, %.2f cm before home' % dd[fx_], frame=fx_),
          shot('stand', NEW[fb], [op[0] + (dd[fb]), op[1], 162.0], [r3(v) for v in pedc], 76, 'standing eye at the operator stand of the base package (moved with the cart), looking at the latch pedal held down; frame %d' % fb, frame=fb)]
    jd({'placements': {}, 'details': {}, 'follow': {}, 'shots': SH}, 'shots.json', indent=None)
    jd({'workOrder': 'ZG-TL26-CART-DOCK-LATCH-MOTION', 'native': False, 'installed': False, 'unrealVerified': False, 'gpuVerified': False,
        'segment': {'frames': [F0, F1], 'fps': FPS, 'strokeCm': 15.0, 'strokeFrames': [F0, FS], 'direction': 'world -X, heading 90, no turn', 'cartAndWheels': 'matrices of candidate-cart-wheel-handoff/roll_states.json, unchanged'},
        'geometry': {'latchProfileBayYZ': prof, 'latchXBay': latx, 'pivotBayYZ': LP, 'mechanismRangeDeg': [0.0, LR], 'barPolygonBayYZ': BAR, 'barXBay': barx, 'noseLeadingFace': 'vertical, y %.1f, z %.1f..%.1f; bar spans z %.2f..%.2f' % (ys[0], zs[0], zs[2], BAR[:, 1].min(), BAR[:, 1].max())},
        'finding': 'With the latch left free at 0 the vertical leading face of the nose runs into the keeper bar %.2f cm before home and would have to pass through it (deepest %.2f cm). The face has no lead-in: the bar cannot lift it. The frozen parts latch only if the pedal is held down for the last part of the stroke and let go at home.'
                   % (S_ORIG['latchHeldAt0']['firstContactAtCmBeforeHome'], S_ORIG['latchHeldAt0']['maxPenetrationCm']),
        'exact2D': {'method': 'latch profile (two rectangles from the mesh) against the 10-sided bar from the mesh, separating-axis depth / exact polygon distance, every 0.01 cm of the stroke', 'frozenLatch': S_ORIG, 'pedalHeldMotion': PED},
        'sweep3D': {'method': 'every frame %d..%d: edges against triangles for crossing; gaps and penetration from surface samples (<= 0.25 cm apart, so +-0.15 cm); moving latch, pedal, floor lock, cones and tyres against all neighbours, every other cart piece against the fixed room' % (F0, F1),
                    'pedalHeldMotion': ROWS_NEW, 'notDesignContacts': bad, 'handedOverMotionLatchAt0': ROWS_OLD},
        'options': {'A': {'title': 'no part changes: hold the latch pedal down while pushing in, let go at home', 'changes': 'operation and captions only (the base package says the latch drops by itself on entering a dock); the same holds at the bay dock, which has the same bar and nose',
                          'evidence': 'this package: motion/dock_latch_states.json, close_a/b/c, exact2D.pedalHeldMotion', 'cost': 'one foot on the pedal during the last %.1f cm at least; the floor lock stays up until the pedal is let go' % S_ORIG['latchHeldAt0']['firstContactAtCmBeforeHome']},
                    'B': {'title': 'one part changes (SM_TL26_CartLatch): lead-in ramp on the nose so the bar lifts the latch by itself', 'profileBayYZ': np.round(np.array([NOSE_B[0], NOSE_B[1], NOSE_B[2], [ys[1], zs[1]], [ys[2], zs[1]], [ys[2], zs[2]], [ys[0] - EXT, zs[2]]]), 3),
                          'what': 'nose %.1f cm longer towards the wall, front face cut back from z %.1f to a %.1f cm wide tip at z %.1f; retaining face, pivot, pedal and bar unchanged' % (EXT, RTOP, TIP, zs[0]), 'rampDegFromHorizontal': r3(ramp_deg),
                          'kinematics2D': S_PROP, 'notBuilt': 'no mesh, no FBX, no 3D sweep: 2D profile check only', 'risks': ['the ramp is steep (%.0f deg): it self-locks if friction is above about %.2f' % (ramp_deg, math.tan(math.radians(90 - ramp_deg))),
                                                                                                                 'reissues one part of the frozen package; both docks use the same latch', 'nose stands %.1f cm closer to the wall face' % EXT]}},
        'notConfirmed': ['no client or Unreal playback', 'friction, spring or weight that returns the latch: not modelled; the drop is an eased rotation', 'whether the operator can keep a foot on the pedal while pushing: not judged', 'bay dock entry: same parts, not swept here'],
        'inputs': {'roll_frames.json': sha(RFJ), 'wheel roll_states.json': sha(os.path.join(WH, 'roll_states.json')), 'wheel pieces_roll.npz': sha(NPZ), 'base layout.json': sha(os.path.join(CAND, 'data', 'layout.json'))},
        'camera': {'closeEye': [r3(v) for v in EYE], 'closeTarget': TGT, 'closeHfov': 34, 'minVisibleFractionOfBarAndNose': r3(best[0]), 'poses': {'close_a': fa, 'close_b': fb, 'close_c': fc, 'close_clash': fx_, 'stand': fb}}}, 'geometry-report.json')
    print('DOCK_LATCH', json.dumps({'frozen': S_ORIG, 'pedal': PED, 'propB': S_PROP, 'bad': bad, 'cam': [best[0], EYE.tolist()], 'poses': [fa, fb, fc, fx_]}, default=str), flush=True)

def render(name):
    shp = os.path.join(OUT, 'shots.json')
    if name not in [s['name'] for s in jl(shp)['shots']]: raise SystemExit('no such shot: ' + name)
    argv0 = sys.argv; sys.argv = [argv0[0], '--', P0, NPZ, OUT, TAG, 'render:64:' + name, shp]
    try: exec(compile(open(R4, encoding='utf-8').read(), R4, 'exec'), {'__name__': '__main__', '__file__': R4})
    finally: sys.argv = argv0
    shutil.copyfile(os.path.join(OUT, 'views', 'raw', 'M1_%s_grey_%s.png' % (name, TAG)), os.path.join(OUT, name + '.png')); print('DOCK_LATCH_FRAME', name, flush=True)
def sheet():
    A = []
    for nm in ('close_a', 'close_b', 'close_c'):
        im = bpy.data.images.load(os.path.join(OUT, nm + '.png')); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); A.append(a.reshape(h, w, 4)[:, w // 6: w - w // 6]); bpy.data.images.remove(im)
    S = np.concatenate([np.concatenate([a, np.zeros((a.shape[0], 6, 4), np.float32) + [0, 0, 0, 1]], 1) for a in A], 1)[:, :-6]; o = bpy.data.images.new('sheet', S.shape[1], S.shape[0], alpha=False); o.pixels.foreach_set(np.ascontiguousarray(S, np.float32).ravel()); o.filepath_raw = os.path.join(OUT, 'latch_three_poses.png'); o.file_format = 'PNG'; o.save()
    print('DOCK_LATCH_SHEET', S.shape, flush=True)

if MODE == 'geometry': geometry()
elif MODE == 'sheet': sheet()
else: render(MODE)
print('DOCK_LATCH_DONE', MODE, flush=True)
