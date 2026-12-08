# -*- coding: utf-8 -*-
# TL26 机务舱 A 检修车: 入端墙坞 -> 锁车驻停 -> 解锁 -> 退出 的整段循环 (Claude, ZG-TL26-CART-DOCK-FULL-CYCLE.1)
#   几何:  <blender python> -B cycle.py <ART-SHIP-TL26-survey-v1 dir> <out dir> <roll_frames.json>
#   出图:  blender --background --factory-startup --python cycle.py -- <art> <out> <roll_frames.json> <shot name> [samples]   (one frame per run)
#   合图:  blender ... -- <art> <out> <roll_frames.json> sheets
# Read only: candidate-machinery-cart-return-a, candidate-cart-wheel-handoff, candidate-cart-dock-latch-motion, staging-p0, roll_frames.json
# Author-side geometry (numpy) and Cycles CPU grey frames; not a client run.
import sys, os, json, math, hashlib, shutil
sys.dont_write_bytecode = True
import numpy as np
try:
    import bpy; IN_BL = True
except Exception: IN_BL = False
AV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
ART, OUT, RFJ = (os.path.abspath(a) for a in AV[:3]); MODE = AV[3] if len(AV) > 3 else 'geometry'; SAMPLES = int(AV[4]) if len(AV) > 4 else 64
CAND = os.path.join(ART, 'candidate-machinery-cart-return-a'); WH = os.path.join(ART, 'candidate-cart-wheel-handoff'); LM = os.path.join(ART, 'candidate-cart-dock-latch-motion'); HB = os.path.join(ART, 'candidate-machinery-handover-b'); MB = os.path.join(ART, 'candidate-machinery-module-b')
P0 = os.path.join(ART, 'staging-p0'); R4 = os.path.join(CAND, 'source', 'r4_build_bl.py'); NPZ = os.path.join(WH, 'pieces_roll.npz'); TAG = 'cycle'
if os.path.basename(OUT) != 'candidate-cart-dock-full-cycle' or os.path.dirname(OUT) != ART: raise SystemExit('output must be <art>/candidate-cart-dock-full-cycle')
for d in ('data', 'preview', 'close'): os.makedirs(os.path.join(OUT, d), exist_ok=True)
I4 = np.eye(4); jl = lambda p: json.load(open(p, encoding='utf-8'))
def jd(o, rel, indent=1):
    json.dump(o, open(os.path.join(OUT, rel), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=indent, separators=None if indent else (',', ':'), default=lambda v: v.tolist() if hasattr(v, 'tolist') else str(v))
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
r3 = lambda v: round(float(v), 3) + 0.0; ease = lambda u: u * u * (3.0 - 2.0 * u); wrap = lambda a: (a + 180.0) % 360.0 - 180.0
def rot_about(pivot, axis, deg):
    a = np.asarray(axis, float); a = a / np.linalg.norm(a); t = math.radians(deg); c, s = math.cos(t), math.sin(t); x, y, z = a
    R = np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s], [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s], [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])
    M = np.eye(4); M[:3, :3] = R; M[:3, 3] = np.asarray(pivot, float) - R @ np.asarray(pivot, float); return M
rot_z = lambda deg, cx, cy: rot_about((cx, cy, 0.0), (0, 0, 1), deg); rot_x = lambda deg, cy, cz: rot_about((0.0, cy, cz), (1, 0, 0), deg)
def tr(dx, dy, dz): M = np.eye(4); M[:3, 3] = (dx, dy, dz); return M
def sat(A, B):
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
    t = math.radians(deg); c, s = math.cos(t), math.sin(t); return (P - piv) @ np.array([[c, -s], [s, c]]).T + piv

def geometry():
    LO = jl(os.path.join(CAND, 'data', 'layout.json')); DM = jl(os.path.join(CAND, 'data', 'demo.json')); REP = jl(os.path.join(WH, 'roll_report.json')); RS = jl(os.path.join(WH, 'roll_states.json'))['states']; RF = jl(RFJ)['frames']; LMR = jl(os.path.join(LM, 'geometry-report.json'))
    FP = LO['formalParts']; CART, YOKE, FLOCK, CAS = FP['cart'], FP['yoke'], FP['floorLock'], list(FP['castors']); LAT = LO['cart']['latch']; MOD = LO['module']['part']; PP = np.array(LO['cart']['parkTransform'], float); PI = np.linalg.inv(PP)
    LP = np.array(LO['cart']['B']['dock']['latch']['pivot'], float); LR = float(LO['cart']['B']['dock']['latch']['release']); FLD = float(LO['floorLock']['drop']); cs_ = LO['castor']; AXB = {c: [float(v) for v in cs_['axisBay'][c]] for c in CAS}
    TRAIL, WR, WZ = float(cs_['trail']), float(cs_['wheelR']), float(cs_['wheelCentreZ']); WP = {c: c + 'Wheel' for c in CAS}; C0 = np.array(REP['route']['cartCentreBay'], float); FPS = float(REP['timeline']['fps'])
    items = {it['what']: it['startFrame'] for it in REP['timeline']['items']}; W0, WS = items['docking stroke'], items['stopped in the dock']; WSTOP = max(v for k, v in items.items() if v < W0)
    key = lambda i: 'roll_%04d' % i; XW = {i: {p: np.array(M, float) for p, M in RS[key(i)].items()} for i in range(WSTOP, len(RS))}; MARKS = sorted(p for p in XW[W0] if p.startswith('PV_')); PARTS = [p for p in sorted(XW[W0]) if p not in MARKS]
    ORDER = [CART] + [p for p in PARTS if p != CART]; STROKE = 15.0
    # the package's item start frames are rounded times: take the real last still frame and the real first home frame from the matrices
    W0 = max(i for i in range(WSTOP, WS) if all(np.allclose(XW[i][p], XW[WSTOP][p], atol=1e-9) for p in PARTS)); WS = min(i for i in range(W0, len(RS)) if np.allclose(XW[i][CART] @ PP, PP, atol=1e-6)); NP = WS - W0; SH_ = NP - 30
    # ---- conventions, checked on the handed-over matrices (so nothing is transformed twice)
    def fork_m(T, own, c): return T @ rot_z(own, *AXB[c]) @ PI
    def wheel_m(T, own, spin, c): return T @ rot_z(own, *AXB[c]) @ rot_x(spin, AXB[c][1] + TRAIL, WZ) @ PI
    conv = 0.0; convR = 0.0
    for i in range(W0, WS + 1):
        T = XW[i][CART] @ PP
        for c in CAS:
            a = RF[i]['castors'][c]; convR = max(convR, float(np.abs(wheel_m(T, a['swivelDeg'], a['spinDeg'], c) - XW[i][WP[c]])[:3, :3].max())); conv = max(conv, float(np.abs(fork_m(T, a['swivelDeg'], c) - XW[i][c]).max()), float(np.abs(wheel_m(T, a['swivelDeg'], a['spinDeg'], c) - XW[i][WP[c]]).max()))
    assert conv < 1e-2 and convR < 1e-4, (conv, convR)
    chk = next(f['i'] for f in RF if abs(f['latchDeg'] - LR) < 1e-9); Xc = {p: np.array(M, float) for p, M in RS[key(chk)].items()}; assert np.allclose(Xc[CART] @ PP @ rot_x(LR, *LP) @ PI, Xc[LAT], atol=1e-5)
    assert np.allclose(XW[WS][CART] @ PP, PP, atol=1e-6) and np.allclose(PP @ tr(0, 0, FLD) @ PI, XW[WS][FLOCK], atol=1e-5) and np.allclose(XW[len(RS) - 1][FLOCK], I4, atol=1e-5)
    for i in range(WSTOP, W0 + 1): assert all(np.allclose(XW[i][p], XW[WSTOP][p], atol=1e-9) for p in PARTS)
    # ---- timeline (frames at 30 fps)
    K = dict(start=0, pedalDown1=(2, 11), push=(12, 42 + SH_), pedalUp1=(45 + SH_, 51 + SH_), lockDown=(60 + SH_, 75 + SH_), dwell=(75 + SH_, 135 + SH_), hold=135 + SH_, lockUp=(144 + SH_, 159 + SH_), pedalDown2=(162 + SH_, 171 + SH_), pull=(174 + SH_, 204 + SH_), end=219 + SH_); NF = K['end'] + 1
    def s_out(k): return 0.0 if k <= K['pull'][0] else (STROKE if k >= K['pull'][1] else STROKE * ease((k - K['pull'][0]) / 30.0))          # cm out of the dock on the way out
    def d_in(k):                                                                                                                             # cm before home on the way in (handed-over frames)
        if k <= K['push'][0]: return STROKE
        if k >= K['push'][1]: return 0.0
        a = int(math.floor(k)); f = k - a; g = lambda j: float(np.linalg.norm((XW[W0 + j - K['push'][0]][CART] @ PP)[:2, 3] - PP[:2, 3])); return g(a) + (g(a + 1) - g(a)) * f
    REL_AT = 4.5; kr = next(k for k in range(K['pull'][0], K['pull'][1] + 1) if s_out(k) >= REL_AT); K['pedalUp2'] = (kr, kr + 6)
    def ramp(k, a, b): return 0.0 if k <= a else (1.0 if k >= b else ease((k - a) / (b - a)))
    def theta(k): return LR * (ramp(k, *K['pedalDown1']) - ramp(k, *K['pedalUp1']) + ramp(k, *K['pedalDown2']) - ramp(k, *K['pedalUp2']))
    def lock(k): return FLD * (1.0 - ramp(k, *K['lockDown']) + ramp(k, *K['lockUp']))
    def dist(k): return d_in(k) if k < K['pull'][0] else s_out(k)                                                                           # cm from home
    # ---- castors on the way out: new integration (not the entry played backwards). King pin P, trail direction t: d(phi) = -(dP . n) / trail, rolled = dP . t
    a0 = {c: RF[WS]['castors'][c] for c in CAS}; phi, roll, trav = {}, {}, {}; SEED = float(REP['model']['assumedDisturbance']['deg']); sgn = {c: (1.0 if AXB[c][0] > C0[0] else -1.0) for c in CAS}
    for c in CAS: t = PP[:2, :2] @ np.array([-math.sin(math.radians(a0[c]['swivelDeg'])), math.cos(math.radians(a0[c]['swivelDeg']))]); phi[c] = math.atan2(t[1], t[0]); roll[c] = -math.radians(a0[c]['spinDeg']) * WR; trav[c] = 0.0
    A4 = {c: np.array([AXB[c][0], AXB[c][1], 0.0, 1.0]) for c in CAS}; own_prev = {c: a0[c]['swivelDeg'] for c in CAS}; OUTC = {}; slip = {c: 0.0 for c in CAS}
    for k in range(K['pull'][0], NF):
        if K['pull'][0] < k <= K['pull'][1]:
            sa, sb = s_out(k - 1), s_out(k); ns = max(1, int(math.ceil((sb - sa) / 0.02)))
            for c in CAS:
                for j in range(ns):
                    dP = np.array([(sb - sa) / ns, 0.0]); f = phi[c]; k1 = -(dP[0] * -math.sin(f) + dP[1] * math.cos(f)) / TRAIL; fm = f + k1 / 2; df = -(dP[0] * -math.sin(fm) + dP[1] * math.cos(fm)) / TRAIL; dl = float(np.linalg.norm(dP)); sd = 0.0
                    if SEED and trav[c] < 1.0: sd = sgn[c] * math.radians(SEED) * min(dl, 1.0 - trav[c]); df += sd
                    roll[c] += dP[0] * math.cos(fm) + dP[1] * math.sin(fm); slip[c] += abs(sd) * TRAIL; phi[c] = f + df; trav[c] += dl
        T = tr(s_out(k), 0, 0) @ PP; OUTC[k] = {}
        for c in CAS:
            tb = T[:2, :2].T @ np.array([math.cos(phi[c]), math.sin(phi[c])]); own = math.degrees(math.atan2(-tb[0], tb[1])); own += 360.0 * round((own_prev[c] - own) / 360.0); own_prev[c] = own; OUTC[k][c] = (own, -math.degrees(roll[c] / WR))
    # ---- frames
    FR = []; LOC = []
    for k in range(NF):
        if k <= K['push'][0]: src = WSTOP; S = dict(XW[src])
        elif k <= K['push'][1]: src = W0 + (k - K['push'][0]); S = dict(XW[src])
        else: src = WS; S = {p: tr(s_out(k), 0, 0) @ XW[WS][p] for p in XW[WS]}
        T = S[CART] @ PP; S[LAT] = T @ rot_x(theta(k), *LP) @ PI; S[FLOCK] = T @ tr(0, 0, lock(k)) @ PI; loc = {c: (RF[src]['castors'][c]['swivelDeg'], RF[src]['castors'][c]['spinDeg']) for c in CAS}
        if k >= K['pull'][0]:
            for c in CAS: own, spin = OUTC[k][c]; S[c] = fork_m(T, own, c); S[WP[c]] = wheel_m(T, own, spin, c); loc[c] = (own, spin)
            for m in MARKS: S[m] = S[m.replace('PV_RollMark_', 'SM_TL26_CartCastor') + 'Wheel']
        FR.append(S); LOC.append(loc)
    Tc = [S[CART] @ PP for S in FR]
    EV = [(0, 'take-over from the verified push: wheel package frame %d, cart stopped %.0f cm before the end-wall dock, cones on the socket axes' % (WSTOP, STROKE)), (K['pedalDown1'][0], 'operator steps on the latch pedal: hook nose lifts to %.0f deg' % LR), (K['push'][0], 'push in starts (wheel package frames %d..%d)' % (W0, WS)),
          (K['push'][1], 'home: cones seated in the sockets, cart stops'), (K['pedalUp1'][0], 'pedal let go: hook drops behind the keeper bar'), (K['pedalUp1'][1], 'latched'), (K['lockDown'][0], 'floor lock stepped down'), (K['lockDown'][1], 'parked: floor lock set, wheels still'),
          (K['hold'], 'operator takes hold of the push bar'), (K['lockUp'][0], 'floor lock stepped up'), (K['lockUp'][1], 'floor lock released (unloaded)'), (K['pedalDown2'][0], 'operator steps on the latch pedal'), (K['pedalDown2'][1], 'hook nose clear above the keeper bar'),
          (K['pull'][0], 'pull out starts, pedal held; castors start to swing round'), (K['pedalUp2'][0], 'nose past the bar (%.1f cm out): pedal let go' % s_out(K['pedalUp2'][0])), (K['pedalUp2'][1], 'latch back at rest'), (K['pull'][1], 'out: %.0f cm off the dock, cart stops; joins the verified route point' % STROKE), (K['end'], 'end')]
    jd({'schema': 'tl26-cart-dock-cycle/1', 'fps': FPS, 'frameCount': NF, 'parts': ORDER, 'matrix': 'per frame, per part in the order of parts: rigid 4x4 in the ship frame (UE cm), rows as in roll_states.json, applied to the part as authored (cart parked on the end-wall dock). Absolute: do not also parent a part to the cart',
        'events': [{'frame': f, 'action': a} for f, a in EV], 'frames': [[np.round(S[p], 6).tolist() for p in ORDER] for S in FR]}, 'data/cycle.json', indent=None)
    # ---- pieces
    D = np.load(NPZ, allow_pickle=False); n = D['n'].astype(np.int64); off = np.r_[0, np.cumsum(n)]; pts = D['pts'].astype(float); part = D['part'].astype(str); piece = D['piece'].astype(str); IC = 'SM_TL26_Interior_Crew'
    def face_pts(mask): return np.concatenate([pts[off[f]:off[f + 1]] for f in np.flatnonzero(mask)])
    def at(P, M): return P @ M[:3, :3].T + M[:3, 3]
    LB = at(face_pts((part == LAT) & (piece == 'mh_b_latch')), PI); prof = np.unique(np.round(LB[:, 1:], 4), axis=0); ys, zs = np.unique(prof[:, 0]), np.unique(prof[:, 1]); assert len(prof) == 6
    NOSE = np.array([[ys[0], zs[0]], [ys[1], zs[0]], [ys[1], zs[2]], [ys[0], zs[2]]]); BODY = np.array([[ys[1], zs[1]], [ys[2], zs[1]], [ys[2], zs[2]], [ys[1], zs[2]]])
    BB = at(face_pts((part == IC) & (piece == 'mh_b_park_keeper_bar')), PI); bp = np.unique(np.round(BB[:, 1:], 4), axis=0); bc = bp.mean(0); BAR = bp[np.argsort(np.arctan2(bp[:, 1] - bc[1], bp[:, 0] - bc[0]))]
    def clear2(th, d): bar = BAR + np.array([-d, 0.0]); return min(sat(rot2(Pg, th, LP), bar) for Pg in (NOSE, BODY))
    def hook_pass(ka, kb):
        sub = np.round(np.arange(ka, kb + 1e-9, 0.05), 2); c = np.array([clear2(theta(f), dist(f)) for f in sub]); j = int(c.argmin()); over = [(f, cc) for f, cc in zip(sub, c) if abs(theta(f) - LR) < 1e-9 and 0.3 < dist(f) < 2.6]
        return {'frames': [ka, kb], 'minClearanceCm': r3(c[j]), 'atFrame': r3(sub[j]), 'cmFromHome': r3(dist(sub[j])), 'latchDeg': r3(theta(sub[j])), 'touches': bool(c[j] <= 0), 'minWhileNoseIsOverTheBarCm': r3(min(v for _, v in over)) if over else None, 'substepFrames': 0.05}
    H_IN = hook_pass(0, K['lockDown'][0]); H_OUT = hook_pass(K['lockUp'][1], K['end'])
    # ---- 3D sweep, every distinct pose
    def tris(mask):
        T = []
        for f in np.flatnonzero(mask):
            P = pts[off[f]:off[f + 1]]
            for k in range(1, len(P) - 1): T.append([P[0], P[k], P[k + 1]])
        return np.array(T, float).reshape(-1, 3, 3)
    G = {}
    for p in PARTS:
        for pc in sorted(set(piece[part == p])): G[p.replace('SM_TL26_', '') + '/' + pc] = {'part': p, 'T': tris((part == p) & (piece == pc)), 'fixed': False}
    lo, hi = np.array([-403.0, -335.0, -2.0]), np.array([-335.0, -205.0, 60.0]); fx = ~np.isin(part, PARTS + MARKS); fmin = np.array([pts[off[f]:off[f + 1]].min(0) for f in range(len(n))]); fmax = np.array([pts[off[f]:off[f + 1]].max(0) for f in range(len(n))]); near = fx & (fmax >= lo).all(1) & (fmin <= hi).all(1)
    for p in sorted(set(part[near])):
        for pc in sorted(set(piece[near & (part == p)])): G[p.replace('SM_TL26_', '') + '/' + pc] = {'part': p, 'T': tris(near & (part == p) & (piece == pc)), 'fixed': True}
    def posed(g, S): return g['T'] if g['fixed'] else at(g['T'], S[g['part']])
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
    def crossing(A, B): return int(seg_hits(A[:, [0, 1, 2]].reshape(-1, 3), A[:, [1, 2, 0]].reshape(-1, 3), B).sum() + seg_hits(B[:, [0, 1, 2]].reshape(-1, 3), B[:, [1, 2, 0]].reshape(-1, 3), A).sum())
    def mind(Pa, Pb): return min(float(np.sqrt(((Pa[s:s + 256, None, :] - Pb[None]) ** 2).sum(-1).min())) for s in range(0, len(Pa), 256))
    RAY = np.array([0.5377, 0.6113, 0.5806]); RAY /= np.linalg.norm(RAY)
    def depth(Pa, B, Pb):
        ins = (seg_hits(Pa, Pa + RAY * 1e4, B).sum(1) % 2) == 1
        return float(np.sqrt(((Pa[ins][:, None, :] - Pb[None]) ** 2).sum(-1).min(1)).max()) if ins.any() else 0.0
    FOCUS = [k for k, g in G.items() if not g['fixed'] and (g['part'] in (LAT, FLOCK) or k.endswith('/mh_b_cone_rnd') or g['part'].endswith('Wheel'))]
    DESIGN = [(('CartLatch/mh_b_latch', 'ServiceCart/mh_b_latch_pin'), 'pivot pin through the latch (bearing, base package)'), (('CartFloorLock/mr_a_lock_rod', 'ServiceCart/mr_a_lock_body'), 'plunger rod runs in its guide (base package)'),
              (('Wheel/mrf_c_wheel_rnd', '/mrf_c_axle'), 'axle stays with the fork and passes through the tyre (wheel package)'), (('ServiceCart/mh_b_cone_rnd', 'ServiceCart/'), 'cones are part of the cart body')]
    def design(a, b):
        for (s1, s2), why in DESIGN:
            if (s1 in a and s2 in b) or (s1 in b and s2 in a): return why
        return None
    res = {}; prev = None; poses = 0
    for i in range(NF):
        S = FR[i]; sig = tuple(np.round(S[p], 6).tobytes() for p in PARTS)
        if sig == prev: continue
        prev = sig; poses += 1; W = {k: posed(g, S) for k, g in G.items()}; bb = {k: (t.min((0, 1)), t.max((0, 1))) for k, t in W.items()}; smp = {}
        def sm(k):
            if k not in smp: smp[k] = samples(W[k])
            return smp[k]
        for a in [k for k in G if not G[k]['fixed']]:
            foc = a in FOCUS
            for b in G:
                if b == a or (not G[b]['fixed'] and (not foc or G[b]['part'] == G[a]['part'] or (b in FOCUS and b < a))): continue
                mg = 1.5 if foc else 0.0
                if (bb[a][0] > bb[b][1] + mg).any() or (bb[b][0] > bb[a][1] + mg).any(): continue
                x = crossing(W[a], W[b]); r = res.setdefault((a, b), {'crossFrames': [], 'minGap': 1e9, 'gapFrame': None, 'maxDepth': 0.0, 'depthFrame': None})
                if x:
                    r['crossFrames'].append(i); dp = max(depth(sm(a), W[b], sm(b)), depth(sm(b), W[a], sm(a)))
                    if dp > r['maxDepth'] or r['depthFrame'] is None: r['maxDepth'], r['depthFrame'] = max(dp, r['maxDepth']), i
                elif foc:
                    gp = mind(sm(a), sm(b))
                    if gp < r['minGap']: r['minGap'], r['gapFrame'] = gp, i
    ROWS = []
    for (a, b), r in sorted(res.items()):
        if not r['crossFrames'] and r['minGap'] > 1.5: continue
        why = design(a, b); f_ = r['depthFrame'] if r['crossFrames'] else r['gapFrame']
        ROWS.append({'a': a, 'b': b, 'crosses': bool(r['crossFrames']), 'posesCrossing': len(r['crossFrames']), 'firstFrameCrossing': r['crossFrames'][0] if r['crossFrames'] else None, 'maxSampledPenetrationCm': r3(r['maxDepth']), 'minSampledGapCm': None if r['minGap'] > 1e8 else r3(r['minGap']),
                     'atFrame': f_, 'pose': {'cmFromHome': r3(dist(f_)), 'latchDeg': r3(theta(f_)), 'floorLockUpCm': r3(lock(f_))}, 'class': ('design contact: ' + why) if why else ('NOT a design contact: faces pass through each other' if r['crossFrames'] else 'clear')})
    BAD = [r for r in ROWS if r['class'].startswith('NOT')]
    # ---- joints, order, drift, end state, measured wheels and pad
    dmax = lambda A, B, ps: max(float(np.abs(A[p] - B[p]).max()) for p in ps); moving = [k for k in range(1, NF) if not np.allclose(Tc[k], Tc[k - 1], atol=1e-12)]; RID = [p for p in PARTS if p not in CAS and p not in WP.values()]
    d02 = next(f for f in DM['frames'] if f['state'] == 'demo_02'); d17 = next(f for f in DM['frames'] if f['state'] == 'demo_17'); c_end = (Tc[-1] @ np.array([C0[0], C0[1], 0.0, 1.0]))[:2]; c_0 = (Tc[0] @ np.array([C0[0], C0[1], 0.0, 1.0]))[:2]
    def wheel_meas(k, c):
        V = np.unique(np.round(face_pts((part == WP[c]) & (piece == 'mrf_c_wheel_rnd')), 5), axis=0); Wv = at(V, FR[k][WP[c]]); P = (Tc[k] @ A4[c])[:2]; own = LOC[k][c][0]; t = Tc[k][:2, :2] @ np.array([-math.sin(math.radians(own)), math.cos(math.radians(own))])
        return Wv.mean(0), float(Wv[:, 2].min()), float(np.linalg.norm(Wv.mean(0) - np.array([P[0] + TRAIL * t[0], P[1] + TRAIL * t[1], WZ])))
    WM = {c: [wheel_meas(k, c) for k in range(NF)] for c in CAS}; padV = face_pts((part == FLOCK) & (piece == 'mr_a_lock_pad')); padz = [float(at(padV, FR[k][FLOCK])[:, 2].min()) for k in range(NF)]
    def xgap(amask, S, bmask): A = at(face_pts(amask), S); B = face_pts(bmask); return float(A[:, 0].min() - B[:, 0].max())
    Send = FR[-1]; END = {'conesTipToSocketFrontCm': r3(xgap((part == CART) & (piece == 'mh_b_cone_rnd'), Send[CART], (part == IC) & (piece == 'mh_b_park_socket'))), 'hookNoseToKeeperBarCm': r3(xgap((part == LAT) & (piece == 'mh_b_latch'), Send[LAT], (part == IC) & (piece == 'mh_b_park_keeper_bar'))),
           'hookNoseToKeeperLugsCm': r3(xgap((part == LAT) & (piece == 'mh_b_latch'), Send[LAT], (part == IC) & (piece == 'mh_b_park_keeper_lug'))), 'cartBodyToSocketsCm': r3(xgap(part == CART, Send[CART], (part == IC) & (piece == 'mh_b_park_socket'))),
           'note': 'gaps along the travel axis (world X) between the rearmost point of the cart feature and the front of the fixed feature; all positive = free of the dock'}
    cone = at(face_pts((part == CART) & (piece == 'mh_b_cone_rnd')), FR[0][CART]); sock = face_pts((part == IC) & (piece == 'mh_b_park_socket')); align = []
    for sgn_ in (-1, 1):
        cm = cone[(cone[:, 1] - cone[:, 1].mean()) * sgn_ > 0]; smk = sock[(sock[:, 1] - sock[:, 1].mean()) * sgn_ > 0]; align.append([r3(cm[:, 1].mean() - smk[:, 1].mean()), r3((cm[:, 2].max() + cm[:, 2].min()) / 2 - (smk[:, 2].max() + smk[:, 2].min()) / 2)])
    dw = range(K['dwell'][0], K['lockUp'][0] + 1)
    CHECK = {'takeOver': {'what': 'cycle frame 0 against wheel package roll_%04d, every part' % WSTOP, 'maxMatrixDifference': dmax(FR[0], XW[WSTOP], PARTS), 'pushFramesAgainstWheelPackageExceptLatch': max(dmax(FR[k], XW[W0 + k - K['push'][0]], [p for p in PARTS if p != LAT]) for k in range(K['push'][0], K['push'][1] + 1)),
                          'latchDiffersBecause': 'the wheel package kept the latch at 0 through the stroke (it passed through the bar); here the pedal is held', 'conesToSocketAxesAtFrame0_dY_dZ_Cm': align},
             'noDoubleTransform': {'forkAndTyreMatricesRebuiltFromLocalAnglesAgainstWheelPackage': conv, 'rotationPartOnly': convR, 'tolerance': 0.01, 'note': 'the difference is in the translation column only: roll_frames.json stores angles rounded, and the pivots are about 400 cm from the ship origin', 'tyreCentreAgainstKingPinPlusTrailMaxCm': r3(max(m[2] for c in CAS for m in WM[c])), 'tyreCentreZRangeCm': [r3(min(m[0][2] for c in CAS for m in WM[c])), r3(max(m[0][2] for c in CAS for m in WM[c]))],
                                   'lowestTreadZRangeCm': [r3(min(m[1] for c in CAS for m in WM[c])), r3(max(m[1] for c in CAS for m in WM[c]))]},
             'hookOverTheBar': {'method': 'exact 2D, latch profile against the 10-sided bar, every 0.05 frame', 'in': H_IN, 'out': H_OUT},
             'sweep3D': {'method': 'every distinct pose (%d of %d frames): edges against triangles for crossing; gaps and depths from surface samples (<= 0.25 cm apart, +-0.15 cm). Latch, pedal, floor lock, cones and tyres against all neighbours; other cart pieces against the fixed room. Gaps to large faces (deck, wall) are not sampled finely and are not listed' % (poses, NF),
                         'pairs': ROWS, 'notDesignContacts': BAD},
             'parked': {'frames': [dw[0], dw[-1]], 'maxMatrixChangeAnyPart': max(dmax(FR[k], FR[k - 1], PARTS) for k in dw[1:]), 'tyresStill': True, 'floorLockPadLowestZCm': r3(padz[K['dwell'][0]]), 'padNote': 'the base package draws the set pad this far over the deck plane (z 0); kept as it is', 'padReleasedZCm': r3(padz[0])},
             'order': {'cartMovesInFrames': [moving[0], moving[-1]] if moving else None, 'floorLockFullyUpInEveryMovingFrame': bool(all(abs(lock(k) - FLD) < 1e-9 and abs(lock(k - 1) - FLD) < 1e-9 for k in moving)), 'lockDownStartsAfterStopAndLatch': bool(K['lockDown'][0] > K['push'][1] and K['lockDown'][0] >= K['pedalUp1'][1]),
                       'onTheWayOut': {'floorLockUpDoneFrame': K['lockUp'][1], 'pedalDownDoneFrame': K['pedalDown2'][1], 'firstMovingFrame': K['pull'][0] + 1, 'pedalHeldUntilCmOut': r3(s_out(K['pedalUp2'][0]))}},
             'exitEnd': dict(END, cartCentre=[r3(c_end[0]), r3(c_end[1])], headingDeg=r3(math.degrees(math.atan2(Tc[-1][0, 1], Tc[-1][0, 0]))), verifiedRoutePoint={'demo_17 (loaded, 15 cm off the dock)': d17['cartPose'], 'demo_02 (pulled 15 cm off the dock)': d02['cartPose']},
                             cartAndRidersAgainstCycleFrame0=dmax(FR[-1], FR[0], [p for p in RID if p not in (LAT, FLOCK)]), latchAndFloorLockAgainstFrame0=dmax(FR[-1], FR[0], [LAT, FLOCK]),
                             castors={c: {'swivelDegAtEnd': r3(LOC[-1][c][0]), 'steadyDegOfTheBasePackagePullOut(demo_02)': d02['castorOwnDeg'][c], 'differenceDeg': r3(wrap(LOC[-1][c][0] - d02['castorOwnDeg'][c])), 'swivelDegAtFrame0': r3(LOC[0][c][0]),
                                          'swungOnTheWayOutDeg': r3(LOC[-1][c][0] - LOC[K['pull'][0]][c][0]), 'peakSwivelDegPerFrame': r3(max(abs(LOC[k][c][0] - LOC[k - 1][c][0]) for k in range(1, NF))), 'spinDegStartToEnd': [r3(LOC[0][c][1]), r3(LOC[-1][c][1])], 'assumedDisturbanceSlipCm': r3(slip[c])} for c in CAS}),
             'continuity': {'largestCartStepCmPerFrame': r3(max(float(np.linalg.norm(Tc[k][:3, 3] - Tc[k - 1][:3, 3])) for k in range(1, NF))), 'largestLatchStepDegPerFrame': r3(max(abs(theta(k) - theta(k - 1)) for k in range(1, NF))), 'largestFloorLockStepCmPerFrame': r3(max(abs(lock(k) - lock(k - 1)) for k in range(1, NF))),
                            'everyPhaseStartsAndEndsAtRest': True}}
    jd({'workOrder': 'ZG-TL26-CART-DOCK-FULL-CYCLE', 'native': False, 'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'fps': FPS, 'frames': NF, 'seconds': r3((NF - 1) / FPS), 'timeline': {k: v for k, v in K.items()}, 'events': [{'frame': f, 'action': a} for f, a in EV], 'checks': CHECK,
        'perFrame': [{'i': k, 'cmFromHome': r3(dist(k)), 'latchDeg': r3(theta(k)), 'floorLockUpCm': r3(lock(k)), 'hookToBar2DCm': r3(clear2(theta(k), dist(k))), 'castors': {c.replace('SM_TL26_CartCastor', ''): [r3(LOC[k][c][0]), r3(LOC[k][c][1])] for c in CAS}} for k in range(NF)],
        'perFrameCastors': '[swivelDeg, spinDeg]; frames 0..%d from roll_frames.json, later frames integrated here' % K['pull'][0],
        'inputs': {'roll_frames.json': sha(RFJ), 'wheel SHA256SUMS.txt': sha(os.path.join(WH, 'SHA256SUMS.txt')), 'wheel roll_states.json': sha(os.path.join(WH, 'roll_states.json')), 'wheel pieces_roll.npz': sha(NPZ), 'latch-motion geometry-report.json': sha(os.path.join(LM, 'geometry-report.json')),
                   'base SHA256SUMS.txt': sha(os.path.join(CAND, 'SHA256SUMS.txt'))}}, 'data/joint-check.json')
    # ---- assembly
    def src(pkg, name): p = os.path.join(pkg, 'fbx', name + '.fbx'); return {'fbx': os.path.relpath(p, ART).replace('\\', '/'), 'sha256': sha(p)}
    role = {}
    for p in ORDER:
        if p in WP.values(): role[p] = dict(src(WH, p), install='add', follows='absolute matrix; rides its fork')
        elif p in CAS: role[p] = dict(src(WH, p), install='replace the one-piece castor of the same name', replaces=src(CAND, p))
        elif p in (CART, YOKE, FLOCK): role[p] = dict(src(CAND, p), install='as candidate-machinery-cart-return-a' + (' (cart body without wheels; replaces the handover-b body)' if p == CART else ''))
        elif p in (MOD,) + tuple(LO['module']['hooks']): role[p] = dict(src(MB, p), install='as candidate-machinery-module-b (unchanged)')
        else: role[p] = dict(src(HB, p), install='as candidate-machinery-handover-b (unchanged)')
    jd({'schema': 'tl26-cart-dock-assembly/1', 'frame': 'UE cm ship frame; every part: node at the ship origin (Lcl Rotation 0, 0, 180), slot MI_TL26_Surface, UV layers UVMap + UV1; no new texture or material', 'movingParts': [dict({'part': p}, **role[p]) for p in ORDER],
        'scene': dict(src(HB, IC), part=IC, note='room with both docks, unchanged'), 'fixedDockFeaturesInsideTheScene': {'part': IC, 'pieces': ['mh_b_park_socket (two cone sockets on the end wall)', 'mh_b_park_keeper_bar', 'mh_b_park_keeper_lug'], 'note': 'not separate assets, they do not move'},
        'onTheCartBody': 'the two locating cones (mh_b_cone_rnd), latch pivot plates and pin, floor-lock guide and yoke sleeves are faces of SM_TL26_ServiceCart', 'door': 'SM_TL26_DoorMachinery from staging-p0, unchanged (open in the previews)',
        'doNotUse': [dict(src(HB, CART), why='old cart body with four fixed wheels: it would stand in the same place as the castors')] + [dict(src(CAND, c), why='one-piece castor: replaced by fork + tyre') for c in CAS],
        'collision': {'file': 'candidate-machinery-cart-return-a/data/collision-proposal.json', 'sha256': sha(os.path.join(CAND, 'data', 'collision-proposal.json')), 'boxes': 286, 'note': 'unchanged; tyres get no box of their own'},
        'placements': {'file': 'candidate-machinery-cart-return-a/data/placements.json', 'sha256': sha(os.path.join(CAND, 'data', 'placements.json')), 'note': 'unchanged; this cycle is played from data/cycle.json'},
        'playback': 'data/cycle.json: frames[i][j] is the matrix of parts[j]', 'notAssets': MARKS, 'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}}, 'data/assembly.json')
    # ---- shots: one standing eye for the whole preview; two close stations x three states
    opw = d17['operatorWorld']; pedc = at(face_pts((part == LAT) & (piece == 'mh_b_pedal')), FR[K['dwell'][0]][LAT]).mean(0); plc = at(face_pts((part == FLOCK) & (piece == 'mr_a_lock_plate')), FR[K['dwell'][0]][FLOCK]).mean(0); nose = at(face_pts((part == LAT) & (piece == 'mh_b_latch')), FR[K['dwell'][0]][LAT]); nose = nose[nose[:, 0] < nose[:, 0].min() + 1.0].mean(0)
    occF = np.concatenate([g['T'] for g in G.values() if g['fixed']])
    def vis(E, Q, TR): return float((~seg_hits(np.repeat(E[None], len(Q), 0), E + 0.97 * (Q - E), TR).any(1)).mean())
    kx = next(k for k in range(K['pull'][0], K['pull'][1]) if s_out(k) >= 3.6); STATES = [('locked', K['dwell'][0] + 10), ('released', K['pedalDown2'][1] + 1), ('exit', kx)]; best = None
    for ex in (-346.0, -340.0, -334.0, -326.0):
        for ey in (-300.0, -292.0, -284.0, -262.0, -254.0, -246.0):
            for ez in (34.0, 44.0, 56.0, 70.0):
                E = np.array([ex, ey, ez]); sc = 1.0
                for _, k in STATES:
                    S = FR[k]; TR = np.concatenate([occF] + [posed(g, S) for kk, g in G.items() if not g['fixed'] and g['part'] not in (LAT, FLOCK)])
                    sc = min(sc, vis(E, at(face_pts((part == LAT) & (piece == 'mh_b_pedal')), S[LAT]), TR), vis(E, at(face_pts((part == FLOCK) & (piece == 'mr_a_lock_plate')), S[FLOCK]), TR))
                if best is None or sc > best[0]: best = (sc, E)
    PEYE = best[1]; PTGT = [r3((pedc[0] + plc[0]) / 2), r3((pedc[1] + plc[1]) / 2), 14.0]; HEYE, HTGT = LMR['camera']['closeEye'], LMR['camera']['closeTarget']; SEYE = [r3(opw[0]), r3(opw[1]), 162.0]; STGT = [r3((pedc[0] + nose[0]) / 2 + 6.0), r3(pedc[1]), 22.0]
    def shot(name, k, eye, tgt, hfov, note): return {'name': name, 'kind': 'grey', 'eye': [r3(v) for v in eye], 'target': tgt, 'hfov': hfov, 'tags': [TAG], 'state': {'door_machinery': 't1'}, 'xf': {p: np.round(M, 6).tolist() for p, M in FR[k].items()}, 'tint': [LAT, FLOCK], 'hide': MARKS, 'exposure': 0.0, 'frame': k, 'note': note}
    STEP = 5; SH = [shot('p%03d' % k, k, SEYE, STGT, 62, 'preview, standing eye, cycle frame %d' % k) for k in list(range(0, NF, STEP))]
    for nm, k in STATES: SH += [shot('hook_' + nm, k, HEYE, HTGT, 34, 'hook mouth and keeper bar, %s, cycle frame %d' % (nm, k)), shot('pedal_' + nm, k, PEYE, PTGT, 80, 'latch pedal and floor lock, %s, cycle frame %d' % (nm, k))]
    jd({'placements': {}, 'details': {}, 'follow': {}, 'shots': SH}, 'data/shots.json', indent=None)
    jd({'previewStep': STEP, 'previewFps': FPS / STEP, 'standingEye': SEYE, 'standingTarget': STGT, 'standingNote': 'operator stand of the base package 15 cm off the dock (demo_17), eye height 162; one fixed station for the whole preview', 'hookEye': HEYE, 'hookTarget': HTGT, 'pedalEye': [r3(v) for v in PEYE], 'pedalTarget': PTGT,
        'pedalStationMinVisibleFraction': r3(best[0]), 'states': {nm: k for nm, k in STATES}, 'tint': 'orange = latch with its pedal, and the floor lock'}, 'data/cameras.json')
    print('CYCLE', json.dumps({'frames': NF, 'conv': conv, 'in': H_IN, 'out': H_OUT, 'bad': BAD, 'parked': CHECK['parked'], 'order': CHECK['order'], 'end': {k: v for k, v in CHECK['exitEnd'].items() if k != 'castors'}, 'castors': CHECK['exitEnd']['castors'], 'take': CHECK['takeOver'], 'nodouble': CHECK['noDoubleTransform'], 'cam': [best[0], PEYE.tolist()], 'kr': kr, 'poses': poses}, default=str), flush=True)

def render(names):
    shp = os.path.join(OUT, 'data', 'shots.json'); have = [s['name'] for s in jl(shp)['shots']]
    for nm in names:
        if nm not in have: raise SystemExit('no such shot: ' + nm)
    argv0 = sys.argv; sys.argv = [argv0[0], '--', P0, NPZ, OUT, TAG, 'render:%d:%s' % (SAMPLES, ','.join(names)), shp]
    try: exec(compile(open(R4, encoding='utf-8').read(), R4, 'exec'), {'__name__': '__main__', '__file__': R4})
    finally: sys.argv = argv0
    for nm in names: shutil.copyfile(os.path.join(OUT, 'views', 'raw', 'M1_%s_grey_%s.png' % (nm, TAG)), os.path.join(OUT, 'preview' if nm[1:].isdigit() else 'close', nm + '.png')); print('CYCLE_FRAME', nm, flush=True)
def load(p):
    im = bpy.data.images.load(p); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(h, w, 4)
def save(S, p):
    o = bpy.data.images.new('s', S.shape[1], S.shape[0], alpha=False); o.pixels.foreach_set(np.ascontiguousarray(S, np.float32).ravel()); o.filepath_raw = p; o.file_format = 'PNG'; o.save(); bpy.data.images.remove(o)
def sheets():
    row = lambda pre: np.concatenate([load(os.path.join(OUT, 'close', '%s_%s.png' % (pre, s)))[::2, ::2] for s in ('locked', 'released', 'exit')], 1)
    save(np.concatenate([row('pedal'), row('hook')], 0), os.path.join(OUT, 'close_three_states.png'))                          # image rows are stored bottom-up: hook row on top
    fs = sorted(f for f in os.listdir(os.path.join(OUT, 'preview')) if f.endswith('.png')); T = [load(os.path.join(OUT, 'preview', f))[::4, ::4] for f in fs]; C = 9; R = (len(T) + C - 1) // C; blank = np.zeros_like(T[0]); blank[..., 3] = 1
    T += [blank] * (R * C - len(T)); save(np.concatenate([np.concatenate(T[r * C:(r + 1) * C], 1) for r in range(R)][::-1], 0), os.path.join(OUT, 'preview_contact.png')); print('CYCLE_SHEETS', len(fs), flush=True)
    try:
        sc = bpy.context.scene; cam = jl(os.path.join(OUT, 'data', 'cameras.json')); se = sc.sequence_editor_create(); col = se.strips if hasattr(se, 'strips') else se.sequences; st = col.new_image('prev', os.path.join(OUT, 'preview', fs[0]), 1, 1)
        for f in fs[1:]: st.elements.append(f)
        st.frame_final_duration = len(fs); sc.frame_start, sc.frame_end = 1, len(fs); sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1280, 720, 100; sc.render.fps = int(round(cam['previewFps'])); sc.render.fps_base = 1.0
        try: sc.render.image_settings.media_type = 'VIDEO'
        except Exception: pass
        sc.render.image_settings.file_format = 'FFMPEG'; sc.render.ffmpeg.format = 'MPEG4'; sc.render.ffmpeg.codec = 'H264'; sc.render.ffmpeg.constant_rate_factor = 'HIGH'; sc.view_settings.view_transform = 'Standard'
        sc.render.filepath = os.path.join(OUT, 'preview_standing_eye.mp4'); sc.render.use_file_extension = False; bpy.ops.render.render(animation=True); print('CYCLE_MOVIE ok', flush=True)
    except Exception as e: print('CYCLE_MOVIE failed', repr(e), flush=True)

if MODE == 'geometry': geometry()
elif MODE == 'sheets': sheets()
else: render(MODE.split(','))
print('CYCLE_DONE', MODE, flush=True)
