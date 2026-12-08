# -*- coding: utf-8 -*-
# TL26 机务舱 A 检修车: 操作者整段姿态 (Claude, ZG-TL26-CART-OPERATOR-CYCLE.1)
# The 221-frame mechanism of candidate-cart-dock-full-cycle is read as it is; only the operator is new.
# Figure: the frozen engineer of ART-GP-006-NPC-engineer-v1/staging-p1-r3 (22 bones, LOD2), dumped read-only by that package's own g006_r3dump.py.
#   geometry:  <blender python> -B operator_cycle.py <ART-SHIP-TL26-survey-v1 dir> <out dir> <engineer dump .npz>
#   one frame: blender --background --factory-startup --python operator_cycle.py -- <art> <out> <dump> <shot name> [samples]
#   sheets:    blender ... -- <art> <out> <dump> sheets
# Author-side geometry (numpy) and Cycles CPU grey frames; not a client run.
import sys, os, json, math, hashlib, shutil
sys.dont_write_bytecode = True
import numpy as np
try:
    import bpy; IN_BL = True
except Exception: IN_BL = False
AV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
ART, OUT, DUMP = (os.path.abspath(a) for a in AV[:3]); MODE = AV[3] if len(AV) > 3 else 'geometry'; SAMPLES = int(AV[4]) if len(AV) > 4 else 64
CYC = os.path.join(ART, 'candidate-cart-dock-full-cycle'); WH = os.path.join(ART, 'candidate-cart-wheel-handoff'); CAND = os.path.join(ART, 'candidate-machinery-cart-return-a'); ENG = os.path.join(os.path.dirname(ART), 'ART-GP-006-NPC-engineer-v1', 'staging-p1-r3')
P0 = os.path.join(ART, 'staging-p0'); R4 = os.path.join(CAND, 'source', 'r4_build_bl.py'); NPZ = os.path.join(WH, 'pieces_roll.npz'); TAG = 'op'
if os.path.basename(OUT) != 'candidate-cart-operator-cycle' or os.path.dirname(OUT) != ART: raise SystemExit('output must be <art>/candidate-cart-operator-cycle')
for d in ('data', 'side', 'contact', 'work'): os.makedirs(os.path.join(OUT, d), exist_ok=True)
jl = lambda p: json.load(open(p, encoding='utf-8'))
def jd(o, rel, indent=1):
    json.dump(o, open(os.path.join(OUT, rel), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=indent, separators=None if indent else (',', ':'), default=lambda v: v.tolist() if hasattr(v, 'tolist') else str(v))
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
r3 = lambda v: round(float(v), 3) + 0.0; r1 = lambda v: round(float(v), 1) + 0.0; ease = lambda u: u * u * (3.0 - 2.0 * u); nz = lambda v: v / np.linalg.norm(v)
def Ry(deg): t = math.radians(deg); c, s = math.cos(t), math.sin(t); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
G = np.diag([-1.0, -1.0, 1.0])                                     # figure faces world -X (the end wall): forward +X -> -X, right +Y -> -Y
down = lambda deg: Ry(-deg) @ G                                   # pitched forward / toe down by deg
def frame(d, h): x = nz(d); y = nz(h - (h @ x) * x); return np.stack([x, y, np.cross(x, y)], 1)

def geometry():
    D = np.load(DUMP, allow_pickle=False); NB = [str(b) for b in D['bones']]; ix = NB.index; S3 = np.array([1.0, -1.0, 1.0]); S4 = np.diag([1.0, -1.0, 1.0, 1.0]); assert float(D['cmPerUnit']) == 1.0 and np.allclose(D['armWorld'], np.eye(4)) and np.allclose(D['objWorld2'], np.eye(4))
    V0 = D['v2'].astype(float) * S3; TRI = D['tri2'].astype(int); W = D['w2'].astype(float); W = W / W.sum(1, keepdims=True); H = {b: D['restM'][i][:3, 3] * S3 for i, b in enumerate(NB)}; TL_ = {b: D['restTail'][i] * S3 for i, b in enumerate(NB)}
    BIND = {b: S4 @ D['restM'][i].astype(float) @ S4 for i, b in enumerate(NB)}; PAR = {b: (NB[int(p)] if p >= 0 else None) for b, p in zip(NB, D['boneParent'])}; a0 = {b: nz(TL_[b] - H[b]) for b in NB}
    C = jl(os.path.join(CYC, 'data', 'cycle.json')); JC = jl(os.path.join(CYC, 'data', 'joint-check.json')); TLN = JC['timeline']; PARTS = C['parts']; NF = len(C['frames']); FPS = float(C['fps']); MX = [{p: np.array(M, float) for p, M in zip(PARTS, fr)} for fr in C['frames']]
    CART, LAT, FLK, YOK = 'SM_TL26_ServiceCart', 'SM_TL26_CartLatch', 'SM_TL26_CartFloorLock', 'SM_TL26_CartYoke'; U = [float(MX[k][CART][0, 3]) for k in range(NF)]; assert abs(U[0] - 15.0) < 1e-6 and abs(U[TLN['dwell'][0]]) < 1e-6
    Z = np.load(NPZ, allow_pickle=False); n = Z['n'].astype(np.int64); off = np.r_[0, np.cumsum(n)]; pts = Z['pts'].astype(float); part = Z['part'].astype(str); piece = Z['piece'].astype(str)
    def fp(p, pc): return np.concatenate([pts[off[f]:off[f + 1]] for f in np.flatnonzero((part == p) & (piece == pc))])
    bb = lambda P: (P.min(0), P.max(0)); PED = bb(fp(LAT, 'mh_b_pedal')); PLT = bb(fp(FLK, 'mr_a_lock_plate')); LBD = bb(fp(CART, 'mr_a_lock_body')); BEAM = bb(fp(CART, 'mh_b_beam_end')); BAR = bb(fp(YOK, 'mr_a_pushbar'))
    BARX, BARZ, BARR = (BAR[0][0] + BAR[1][0]) / 2, (BAR[0][2] + BAR[1][2]) / 2, (BAR[1][0] - BAR[0][0]) / 2
    # ---- figure pieces
    def tri_samples(T, step=0.4):
        out = []
        for t in T:
            e = max(np.linalg.norm(t[0] - t[1]), np.linalg.norm(t[1] - t[2]), np.linalg.norm(t[2] - t[0])); q = max(1, int(math.ceil(e / step))); i, j = np.meshgrid(np.arange(q + 1), np.arange(q + 1), indexing='ij'); m = (i + j) <= q
            out.append(np.stack([1 - (i[m] + j[m]) / q, i[m] / q, j[m] / q], 1) @ t)
        return np.concatenate(out)
    wsum = lambda bs: W[:, [ix(b) for b in bs]].sum(1); BOOT = tri_samples(V0[TRI[(wsum(['foot_r', 'ball_r'])[TRI] > 0.5).all(1)]]); HAND = {s: tri_samples(V0[TRI[(wsum(['hand_' + s])[TRI] > 0.5).all(1)]]) for s in 'lr'}
    TOE_X = BOOT[:, 0].max(); BOOT_YC = (BOOT[BOOT[:, 0] > TOE_X - 3][:, 1].min() + BOOT[BOOT[:, 0] > TOE_X - 3][:, 1].max()) / 2; TOE_H = BOOT[BOOT[:, 0] > TOE_X - 2.5][:, 2].max()
    LL = (np.linalg.norm(H['calf_r'] - H['thigh_r']), np.linalg.norm(H['foot_r'] - H['calf_r'])); LA = (np.linalg.norm(H['lowerarm_r'] - H['upperarm_r']), np.linalg.norm(H['hand_r'] - H['lowerarm_r']))
    # ---- placement constants (world, UE cm)
    SY, WY, PY0 = -256.0, -276.0, -266.0                           # stance (left) ankle y, working (right) ankle y at rest, pelvis y on two feet
    STANCE = np.array([-288.0, SY, H['foot_l'][2]]); REST = np.array([-292.0, WY, H['foot_r'][2]]); PELV_BEHIND_BAR = 52.0; HAND_HALF = 20.0; TOUCH = 0.05; TOE_OFF = 0.4
    PED_YC, PLT_YC = -269.0, -281.5; PITCH = {'P': 22.0, 'PL': 22.0, 'U': -14.0, 'UP': -14.0, 'R': 0.0}
    def pin(kind, k):
        if kind == 'R': return G, REST - G @ H['foot_r'], {}
        Q = down(PITCH[kind]); R = BOOT @ Q.T; u = U[k]; t = np.zeros(3)
        if kind == 'P': M, lo, hi, zt, xref, yc, sgn = MX[k][LAT], PED[0], PED[1], PED[1][2], BEAM[1][0] + u, PED_YC, 1
        elif kind == 'PL': M, lo, hi, zt, xref, yc, sgn = MX[k][FLK], PLT[0], PLT[1], PLT[1][2], BEAM[1][0] + u, PLT_YC, 1
        else: M, lo, hi, zt, xref, yc, sgn = MX[k][FLK], np.array([LBD[1][0], PLT[0][1], 0]), PLT[1], PLT[0][2], LBD[1][0] + u, PLT_YC, -1
        t[0] = xref + TOE_OFF - R[:, 0].min() + (4.0 if kind == 'UP' else 0.0); t[1] = yc - (R[R[:, 0] < R[:, 0].min() + 3][:, 1].min() + R[R[:, 0] < R[:, 0].min() + 3][:, 1].max()) / 2; t[2] = 40.0 if sgn > 0 else -20.0; info = {}
        tx = t[0] - (4.0 if kind == 'UP' else 0.0)
        for _ in range(8):
            P = R + np.array([tx, t[1], t[2]]); loc = (P - M[:3, 3]) @ M[:3, :3]; ins = (loc[:, 0] >= lo[0]) & (loc[:, 0] <= hi[0]) & (loc[:, 1] >= lo[1]) & (loc[:, 1] <= hi[1])
            if not ins.any(): info['noOverlap'] = True; break
            h = (loc[ins, 2] - zt) * sgn; t[2] -= sgn * (h.min() - (TOUCH if sgn > 0 else 0.12)) / M[2, 2]
        P = R + np.array([tx, t[1], t[2]]); loc = (P - M[:3, 3]) @ M[:3, :3]; ins = (loc[:, 0] >= lo[0]) & (loc[:, 0] <= hi[0]) & (loc[:, 1] >= lo[1]) & (loc[:, 1] <= hi[1]); near = ins & (np.abs((loc[:, 2] - zt) * sgn - TOUCH) < 0.3)
        if near.any(): info.update(patchAlongCm=r3(np.ptp(loc[near, 0])), patchAcrossCm=r3(np.ptp(loc[near, 1])), bootOverPartAlongCm=r3(hi[0] - loc[ins, 0].min()), partFreeLengthCm=r3(hi[0] - (xref - u)), toeTipToStopCm=TOE_OFF)
        return Q, t, info
    T0 = TLN; e16 = T0['lockDown'][1] + 14
    SEG = [(0, T0['pedalUp1'][1], 'P', 'P', 0, 0), (T0['pedalUp1'][1], T0['lockDown'][0], 'P', 'PL', 2.5, 1.5), (T0['lockDown'][0], T0['lockDown'][1], 'PL', 'PL', 0, 0), (T0['lockDown'][1], e16, 'PL', 'R', 3.0, 0), (e16, T0['hold'], 'R', 'R', 0, 0),
           (T0['hold'], T0['lockUp'][0] - 2, 'R', 'UP', 4.0, 0), (T0['lockUp'][0] - 2, T0['lockUp'][0], 'UP', 'U', 0, 0), (T0['lockUp'][0], T0['lockUp'][1], 'U', 'U', 0, 0), (T0['lockUp'][1], T0['pedalDown2'][0], 'U', 'P', 2.0, 4.0),
           (T0['pedalDown2'][0], T0['pedalUp2'][1], 'P', 'P', 0, 0), (T0['pedalUp2'][1], T0['pedalUp2'][1] + 14, 'P', 'R', 4.0, 0), (T0['pedalUp2'][1] + 14, NF - 1, 'R', 'R', 0, 0)]
    GR = [(0, e16, 1, 1), (e16, e16 + 20, 1, 0), (e16 + 20, T0['hold'] - 22, 0, 0), (T0['hold'] - 22, T0['hold'], 0, 1), (T0['hold'], NF - 1, 1, 1)]
    def seg_at(k, L):
        for s in L:
            if s[0] <= k <= s[1]: return s
    def work_foot(k):
        k0, k1, A, B, lift, back = seg_at(k, SEG)
        if A == B: Q, t, info = pin(A, k); return Q, Q @ H['foot_r'] + t, A, info, (1.0 if A == 'R' else 0.0)
        s = ease((k - k0) / (k1 - k0)); QA, tA, _ = pin(A, k); QB, tB, _ = pin(B, k); aA, aB = QA @ H['foot_r'] + tA, QB @ H['foot_r'] + tB; Q = down(PITCH[A] + (PITCH[B] - PITCH[A]) * s); b = math.sin(math.pi * (k - k0) / (k1 - k0))
        return Q, aA + (aB - aA) * s + np.array([back * b, 0, lift * b]), A + '>' + B, {}, (s if B == 'R' else (1 - s if A == 'R' else 0.0))
    def two_bone(root, target, L1, L2, pole, b1, b2, f0):
        v = target - root; d = np.linalg.norm(v); short = max(0.0, d - (L1 + L2)); dm = 0.999 * (L1 + L2)
        if d > dm: target = root + v / d * dm; d = dm
        u = v / np.linalg.norm(v); a = (L1 * L1 - L2 * L2 + d * d) / (2 * d); h = math.sqrt(max(L1 * L1 - a * a, 0.0)); p = nz(pole - (pole @ u) * u); mid = root + u * a + p * h; d1, d2 = mid - root, target - mid; hg = nz(np.cross(d1, d2))
        return frame(d1, hg) @ frame(a0[b1], np.cross(a0[b1], f0)).T, frame(d2, hg) @ frame(a0[b2], np.cross(a0[b2], f0)).T, mid, target, d / (L1 + L2), short, math.degrees(math.acos(np.clip(nz(d1) @ nz(d2), -1, 1)))
    PHI = 15.0; AG = np.array([-math.cos(math.radians(PHI)), 0, -math.sin(math.radians(PHI))]); NG = np.array([math.sin(math.radians(PHI)), 0, -math.cos(math.radians(PHI))])
    HREST = {'l': (nz(TL_['hand_l'] - H['hand_l']), np.array([0, .70710678, -.70710678])), 'r': (nz(TL_['hand_r'] - H['hand_r']), np.array([0, -.70710678, -.70710678]))}
    def hand_q(s, a1, n1): a, nn = HREST[s]; return frame(a1, n1) @ frame(a, nn).T
    def grip(s, k, py):
        Q = hand_q(s, AG, NG); R = HAND[s] @ Q.T; My = MX[k][YOK]; ax = My[:3, :3] @ np.array([BARX, 0, BARZ]) + My[:3, 3]; yh = py + (HAND_HALF if s == 'l' else -HAND_HALF); c = Q @ (H['hand_' + s] + 8.0 * HREST[s][0]); t = np.array([ax[0] - c[0], yh - c[1], ax[2] + 6.0 - c[2]])
        for _ in range(8):
            P = R + t; g = np.hypot(P[:, 0] - ax[0], P[:, 2] - ax[2]) - BARR; t[2] -= g.min() - TOUCH
        P = R + t; g = np.hypot(P[:, 0] - ax[0], P[:, 2] - ax[2]) - BARR; return Q, Q @ H['hand_' + s] + t, {'minGapCm': r3(g.min()), 'samplesWithin0.3Cm': int((g < 0.3 + TOUCH).sum()), 'handSpanOverBarCm': r3(np.ptp(P[g < 0.3 + TOUCH][:, 1])) if (g < 0.3 + TOUCH).any() else 0.0}
    FR = []; MET = []
    for k in range(NF):
        Qf, ankle_w, wk, winfo, rest = work_foot(k); gs = seg_at(k, GR); g = gs[2] + (gs[3] - gs[2]) * ease((k - gs[0]) / max(gs[1] - gs[0], 1)); beta = 2.0 + 9.0 * g; py = PY0 + 3.0 * (1 - rest); px = BARX + PELV_BEHIND_BAR + U[k] + 5.0 * (1 - g)
        Q = {'root': G, 'pelvis': down(0.3 * beta), 'spine_01': down(0.65 * beta), 'spine_02': down(beta), 'neck_01': down(0.5 * beta + 6), 'head': down(0.5 * beta + 14)}; Q['clavicle_l'] = Q['clavicle_r'] = Q['spine_02']; pz = 92.5
        while True:
            P = {'pelvis': np.array([px, py, pz])}
            for b in ('spine_01', 'spine_02', 'neck_01', 'head', 'clavicle_l', 'clavicle_r', 'thigh_l', 'thigh_r'): P[b] = P[PAR[b]] + Q[PAR[b]] @ (H[b] - H[PAR[b]])
            if (max(np.linalg.norm(STANCE - P['thigh_l']), np.linalg.norm(ankle_w - P['thigh_r'])) <= 0.985 * sum(LL)) or pz < 60: break
            pz -= 0.25
        P['root'] = np.array([px, py, 0.0]); m = {'i': k, 'workFoot': wk, 'grip': r3(g), 'pelvis': [r3(px), r3(py), r3(pz)], 'leanDeg': r3(beta)}
        for s, ank, pole, Qfoot in (('l', STANCE, np.array([-1, 0.12, 0.1]), G), ('r', ankle_w, np.array([-1, -0.12, 0.1]), Qf)):
            q1, q2, knee, tgt, ratio, short, bend = two_bone(P['thigh_' + s], ank, LL[0], LL[1], pole, 'thigh_' + s, 'calf_' + s, np.array([-1.0, 0, 0])); Q['thigh_' + s], Q['calf_' + s], Q['foot_' + s], Q['ball_' + s] = q1, q2, Qfoot, Qfoot; P['calf_' + s] = knee; P['foot_' + s] = ank
            P['ball_' + s] = ank + Qfoot @ (H['ball_' + s] - H['foot_' + s]); cu = nz(knee - tgt); ff = Qfoot @ np.array([1.0, 0, 0]); m['leg_' + s] = {'reach': r3(ratio), 'shortCm': r3(short), 'kneeBendDeg': r3(bend), 'ankleDorsiflexDeg': r3(math.degrees(math.asin(np.clip(cu @ ff, -1, 1)))), 'hipFlexDeg': r3(math.degrees(math.acos(np.clip(nz(knee - P['thigh_' + s]) @ (Q['pelvis'] @ np.array([0, 0, -1.0])), -1, 1)))), 'ankle': [r3(v) for v in ank]}
        for s, pole in (('l', np.array([0.3, 0.4, -1.0])), ('r', np.array([0.3, -0.4, -1.0]))):
            sh = P['clavicle_' + s] + Q['clavicle_' + s] @ (H['upperarm_' + s] - H['clavicle_' + s]); out = 1.0 if s == 'l' else -1.0; Qg, wg, ginfo = grip(s, k, py); Qh0 = hand_q(s, np.array([0, 0, -1.0]), np.array([0, -out, 0.0])); wh = sh + np.array([-3.0, 5.0 * out, -sum(LA) + 1.5])
            if g >= 1: Qh, wr = Qg, wg
            elif g <= 0: Qh, wr = Qh0, wh
            else:
                a_, n_ = HREST[s]; gp = ease(min(g / 0.7, 1.0)); a1 = nz((Qh0 @ a_) * (1 - gp) + (Qg @ a_) * gp); n1 = (Qh0 @ n_) * (1 - gp) + (Qg @ n_) * gp; Qh = hand_q(s, a1, n1); hov = wg + np.array([0, 0, 6.0])      # turn the hand while it travels, then set it down on the bar from 6 cm above
                wr = (wh + (hov - wh) * gp + np.array([5.0, 0, 3.0]) * math.sin(math.pi * min(g / 0.7, 1.0))) if g < 0.7 else (hov + (wg - hov) * ((g - 0.7) / 0.3))
            q1, q2, elbow, tgt, ratio, short, bend = two_bone(sh, wr, LA[0], LA[1], pole, 'upperarm_' + s, 'lowerarm_' + s, np.array([1.0, 0, 0])); Q['upperarm_' + s], Q['lowerarm_' + s], Q['hand_' + s] = q1, q2, Qh; P['upperarm_' + s], P['lowerarm_' + s], P['hand_' + s] = sh, elbow, wr
            m['arm_' + s] = {'reach': r3(ratio), 'shortCm': r3(short), 'elbowBendDeg': r3(bend), 'wrist': [r3(v) for v in wr], 'onBar': bool(g >= 1), 'bar': ginfo if g >= 1 else None}
        m['workFootContact'] = winfo; Dm = {}
        for b in NB: M = np.eye(4); M[:3, :3] = Q[b]; M[:3, 3] = P[b] - Q[b] @ H[b]; Dm[b] = M
        FR.append(Dm); MET.append(m)
    SK = np.zeros((NF, len(V0), 3))
    for k in range(NF):
        for i, b in enumerate(NB):
            if W[:, i].any(): SK[k] += W[:, i:i + 1] * (V0 @ FR[k][b][:3, :3].T + FR[k][b][:3, 3])
    np.savez_compressed(os.path.join(OUT, 'work', 'figure_frames.npz'), v=SK.astype(np.float32), tri=TRI[:, ::-1].astype(np.int32))
    # ---- scene pieces for the checks
    def tris(mask):
        T = []
        for f in np.flatnonzero(mask):
            Pp = pts[off[f]:off[f + 1]]
            for q in range(1, len(Pp) - 1): T.append([Pp[0], Pp[q], Pp[q + 1]])
        return np.array(T, float).reshape(-1, 3, 3)
    at = lambda T, M: T @ M[:3, :3].T + M[:3, 3]; SCN = {}
    for p in PARTS:
        for pc in sorted(set(piece[part == p])): SCN[p.replace('SM_TL26_', '') + '/' + pc] = {'part': p, 'T': tris((part == p) & (piece == pc)), 'fixed': False}
    lo, hi = np.array([-403.0, -330.0, -2.0]), np.array([-225.0, -205.0, 200.0]); fx = ~np.isin(part, PARTS) & ~np.char.startswith(part, 'PV_')
    for p in sorted(set(part[fx])):
        for pc in sorted(set(piece[fx & (part == p)])):
            T = tris(fx & (part == p) & (piece == pc)); keep = (T.max(1) >= lo).all(1) & (T.min(1) <= hi).all(1)
            if keep.any(): SCN[p.replace('SM_TL26_', '') + '/' + pc] = {'part': p, 'T': T[keep], 'fixed': True}
    def seg_hits(E0, E1, T):
        v0 = T[:, 0]; e1 = T[:, 1] - v0; e2 = T[:, 2] - v0; d = (E1 - E0)[:, None, :]; p = np.cross(d, e2[None]); det = (e1[None] * p).sum(-1); ok = np.abs(det) > 1e-10; inv = 1.0 / np.where(ok, det, 1.0); tv = E0[:, None, :] - v0[None]
        u = (tv * p).sum(-1) * inv; q = np.cross(tv, e1[None]); v = (d * q).sum(-1) * inv; t = (e2[None] * q).sum(-1) * inv; eps = 1e-6
        return ok & (u > eps) & (v > eps) & (u + v < 1 - eps) & (t > eps) & (t < 1 - eps)
    def crossing(A, B): return int(seg_hits(A[:, [0, 1, 2]].reshape(-1, 3), A[:, [1, 2, 0]].reshape(-1, 3), B).sum() + seg_hits(B[:, [0, 1, 2]].reshape(-1, 3), B[:, [1, 2, 0]].reshape(-1, 3), A).sum())
    def psamples(T, step=0.5, cap=1500):
        while True:
            e = np.linalg.norm(T - np.roll(T, -1, 1), axis=2).max(1); q = np.maximum(1, np.ceil(e / step).astype(int)); tot = int(((q + 1) * (q + 2) // 2).sum())
            if tot <= cap: break
            step *= 1.25
        out = []
        for qq in np.unique(q):
            i, j = np.meshgrid(np.arange(qq + 1), np.arange(qq + 1), indexing='ij'); mm = (i + j) <= qq; Wb = np.stack([1 - (i[mm] + j[mm]) / qq, i[mm] / qq, j[mm] / qq], 1); out.append(np.einsum('mw,nwd->nmd', Wb, T[q == qq]).reshape(-1, 3))
        return np.concatenate(out)
    dom = np.argmax(W[TRI].sum(1), 1); FG = {NB[i]: np.flatnonzero(dom == i) for i in sorted(set(dom.tolist()))}; SCS = {kk: psamples(sg['T'], 0.5, 6000) for kk, sg in SCN.items()}; fbar = {}
    for b, idx in FG.items():                                           # samples of each figure group as barycentric rows, so they can be re-posed per frame
        T = V0[TRI[idx]]; e = np.linalg.norm(T - np.roll(T, -1, 1), axis=2).max(1); rows = []
        for ti, ee in enumerate(e):
            q = max(1, int(math.ceil(ee / 0.8))); i, j = np.meshgrid(np.arange(q + 1), np.arange(q + 1), indexing='ij'); mm = (i + j) <= q
            for w in np.stack([1 - (i[mm] + j[mm]) / q, i[mm] / q, j[mm] / q], 1): rows.append((idx[ti], w))
        fbar[b] = (np.array([r[0] for r in rows]), np.array([r[1] for r in rows]))
    DES = [(('foot_r', 'ball_r'), 'CartLatch/mh_b_pedal', 'sole of the toe on the latch pedal'), (('foot_r', 'ball_r'), 'CartFloorLock/mr_a_lock_plate', 'toe on / under the floor-lock foot plate'), (('hand_l', 'hand_r'), 'CartYoke/mr_a_pushbar', 'palm on the push bar')]
    res = {}; statS = {}
    for k in range(NF):
        Vk = SK[k]; Tk = Vk[TRI]; Wd = {}
        for kk, sg in SCN.items():
            Wd[kk] = sg['T'] if sg['fixed'] else at(sg['T'], MX[k][sg['part']])
        if k and np.array_equal(SK[k], SK[k - 1]) and all(np.array_equal(MX[k][p], MX[k - 1][p]) for p in PARTS): continue
        Sd = {kk: (SCS[kk] if sg['fixed'] else SCS[kk] @ MX[k][sg['part']][:3, :3].T + MX[k][sg['part']][:3, 3]) for kk, sg in SCN.items()}; names = list(Wd); bmin = np.array([Wd[kk].min((0, 1)) for kk in names]); bmax = np.array([Wd[kk].max((0, 1)) for kk in names])
        for b, idx in FG.items():
            A = Tk[idx]; amin, amax = A.min((0, 1)), A.max((0, 1)); As = None
            for ci in np.flatnonzero((bmax >= amin - 6.0).all(1) & (bmin <= amax + 6.0).all(1)):
                kk = names[ci]; B = Wd[kk]; selx = (B.max(1) >= amin).all(1) & (B.min(1) <= amax).all(1); asel = (A.max(1) >= bmin[ci]).all(1) & (A.min(1) <= bmax[ci]).all(1)
                x = crossing(A[asel], B[selx]) if (selx.any() and asel.any()) else 0; r = res.setdefault((b, kk), {'cross': [], 'gap': 1e9, 'gapFrame': None})
                if x: r['cross'].append(k); continue
                if As is None: ti, wb = fbar[b]; As = np.einsum('mw,mwd->md', wb, Tk[ti])
                ps = Sd[kk]; ps = ps[((ps >= amin - 6.0) & (ps <= amax + 6.0)).all(1)]; aa = As[((As >= bmin[ci] - 6.0) & (As <= bmax[ci] + 6.0)).all(1)]
                if not len(ps) or not len(aa): continue
                gmin = min(float(np.sqrt(((aa[s:s + 300, None, :] - ps[None]) ** 2).sum(-1).min())) for s in range(0, len(aa), 300))
                if gmin < r['gap']: r['gap'], r['gapFrame'] = gmin, k
    def cls(b, kk):
        for bs, pc, why in DES:
            if b in bs and kk == pc: return why
        return None
    ROWS = []
    for (b, kk), r in sorted(res.items(), key=lambda q: (not q[1]['cross'], q[1]['gap'])):
        why = cls(b, kk); deck = r['gap'] < 0.2 and b in ('foot_l', 'ball_l', 'foot_r', 'ball_r') and SCN[kk]['fixed']
        ROWS.append({'figure': b, 'piece': kk, 'crossFrames': len(r['cross']), 'firstCrossFrame': r['cross'][0] if r['cross'] else None, 'lastCrossFrame': r['cross'][-1] if r['cross'] else None, 'minGapCm': None if r['gap'] > 1e8 else r3(r['gap']), 'atFrame': r['gapFrame'],
                     'class': ('PENETRATION' if r['cross'] else ('design contact: ' + why if why else ('standing on the deck' if deck else 'clear')))})
    PEN = [r for r in ROWS if r['crossFrames']]
    # ---- summaries
    ank = np.array([m['leg_r']['ankle'] for m in MET]); spd = np.r_[0, np.linalg.norm(np.diff(ank, axis=0), axis=1) * FPS]; wr = {s: np.array([m['arm_' + s]['wrist'] for m in MET]) for s in 'lr'}; hs = {s: np.r_[0, np.linalg.norm(np.diff(wr[s], axis=0), axis=1) * FPS] for s in 'lr'}; pv = np.array([m['pelvis'] for m in MET])
    def rng(f): v = [f(m) for m in MET]; return [r3(min(v)), r3(max(v))]
    contacts = {}
    for name, kind, fr in (('pedal, start of the push in', 'P', T0['push'][0]), ('pedal, home', 'P', T0['push'][1]), ('floor-lock plate, set', 'PL', T0['lockDown'][1]), ('under the floor-lock plate, lifted', 'U', T0['lockUp'][1]), ('pedal, start of the pull out', 'P', T0['pull'][0]), ('pedal, nose past the bar', 'P', T0['pedalUp2'][0])):
        contacts[name] = dict(MET[fr]['workFootContact'], frame=fr, kind=kind)
    one_foot = [k for k in range(NF) if MET[k]['workFoot'] != 'R']; grip_all = all(MET[k]['grip'] >= 1 for k in one_foot)
    SUM = {'figure': {'asset': 'ART-GP-006-NPC-engineer-v1 staging-p1-r3, SK_Engineer_LOD2 (2192 vertices), 22 bones', 'statureCm': r1(V0[:, 2].max()), 'shoulderHeightCm': r1(H['upperarm_r'][2]), 'hipHeightCm': r1(H['thigh_r'][2]), 'legCm': [r1(LL[0]), r1(LL[1])], 'armCm': [r1(LA[0]), r1(LA[1])], 'handLengthCm': r1(HAND['r'][:, 1].max() - H['hand_r'][1]) if False else 16.7,
                       'bootToeTipAheadOfAnkleCm': r1(TOE_X - H['foot_r'][0]), 'bootToeHeightCm': r1(TOE_H), 'bootToeWidthCm': r1(np.ptp(BOOT[BOOT[:, 0] > TOE_X - 3][:, 1]))},
           'station': {'facing': 'world -X (the end wall)', 'stanceFoot': 'left, ankle fixed at %s for all 221 frames' % [r1(v) for v in STANCE], 'workingFoot': 'right; rest ankle %s' % [r1(v) for v in REST], 'pelvisBehindBarCm': PELV_BEHIND_BAR, 'handsOnBarY': 'pelvis y +- %.0f' % HAND_HALF,
                       'pelvisXRange': [r3(pv[:, 0].min()), r3(pv[:, 0].max())], 'pelvisZRange': [r3(pv[:, 2].min()), r3(pv[:, 2].max())]},
           'reach': {'armReachRatio(1 = straight)': {s: rng(lambda m, s=s: m['arm_' + s]['reach']) for s in 'lr'}, 'elbowBendDeg': {s: rng(lambda m, s=s: m['arm_' + s]['elbowBendDeg']) for s in 'lr'}, 'legReachRatio': {s: rng(lambda m, s=s: m['leg_' + s]['reach']) for s in 'lr'}, 'kneeBendDeg': {s: rng(lambda m, s=s: m['leg_' + s]['kneeBendDeg']) for s in 'lr'},
                     'ankleDorsiflexDeg(+ = toes up)': {s: rng(lambda m, s=s: m['leg_' + s]['ankleDorsiflexDeg']) for s in 'lr'}, 'hipFlexDeg': {s: rng(lambda m, s=s: m['leg_' + s]['hipFlexDeg']) for s in 'lr'}, 'anyTargetOutOfReachCm': r3(max(max(m['arm_l']['shortCm'], m['arm_r']['shortCm'], m['leg_l']['shortCm'], m['leg_r']['shortCm']) for m in MET))},
           'contacts': contacts, 'hands': {'entry start': dict(frame=T0['push'][0], l=MET[T0['push'][0]]['arm_l']['bar'], r=MET[T0['push'][0]]['arm_r']['bar']), 'exit end': dict(frame=T0['pull'][1], l=MET[T0['pull'][1]]['arm_l']['bar'], r=MET[T0['pull'][1]]['arm_r']['bar'])},
           'timing': {'workingFootPeakSpeedCmPerS': r1(spd.max()), 'atFrame': int(spd.argmax()), 'footMovesBetweenControls': {'pedal to floor-lock plate': {'frames': [T0['pedalUp1'][1], T0['lockDown'][0]], 'seconds': r3((T0['lockDown'][0] - T0['pedalUp1'][1]) / FPS), 'peakCmPerS': r1(spd[T0['pedalUp1'][1]:T0['lockDown'][0] + 1].max())},
                      'under the plate to the pedal': {'frames': [T0['lockUp'][1], T0['pedalDown2'][0]], 'seconds': r3((T0['pedalDown2'][0] - T0['lockUp'][1]) / FPS), 'peakCmPerS': r1(spd[T0['lockUp'][1]:T0['pedalDown2'][0] + 1].max())}}, 'handPeakSpeedCmPerS': r1(max(hs['l'].max(), hs['r'].max()))},
           'support': {'framesOnOneFoot': len(one_foot), 'handsOnTheBarInAllOfThem': bool(grip_all), 'note': 'no balance or force model: with the working foot on a control the weight is on the left foot and the two hands on the bar'},
           'penetrations': PEN, 'closest': [r for r in ROWS if not r['crossFrames']][:40]}
    jd({'workOrder': 'ZG-TL26-CART-OPERATOR-CYCLE', 'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'native': False, 'fps': FPS, 'frames': NF, 'summary': SUM, 'pairs': ROWS, 'perFrame': MET,
        'method': 'figure LOD2 skinned with the pose matrices (linear blend, numpy); crossings: triangle edges against triangles, every frame, figure against the 19 moving parts and the fixed room near the station; gaps: figure surface samples (<= 0.8 cm) against piece samples (<= 0.5 cm), +-0.5 cm, only listed below 6 cm',
        'inputs': {'cycle.json': sha(os.path.join(CYC, 'data', 'cycle.json')), 'cycle SHA256SUMS.txt': sha(os.path.join(CYC, 'SHA256SUMS.txt')), 'pieces_roll.npz': sha(NPZ), 'engineer SHA256SUMS.txt': sha(os.path.join(ENG, 'SHA256SUMS.txt')), 'Engineer_source.blend': sha(os.path.join(ENG, 'source', 'Engineer_source.blend')), 'SK_Engineer_LOD2.fbx': sha(os.path.join(ENG, 'fbx', 'SK_Engineer_LOD2.fbx'))}}, 'data/reach-report.json')
    EV = [(0, 'both hands on the push bar, left foot planted, right toe resting on the latch pedal'), (T0['pedalDown1'][0], 'right foot presses the latch pedal'), (T0['push'][0], 'pushes the last 15 cm, right foot rides on the pedal'), (T0['push'][1], 'home'), (T0['pedalUp1'][0], 'eases the pedal up'),
          (T0['pedalUp1'][1], 'right foot moves to the floor-lock plate'), (T0['lockDown'][0], 'steps the floor lock down'), (T0['lockDown'][1], 'floor lock set; right foot back to the deck'), (e16, 'lets go of the bar'), (T0['hold'] - 22, 'reaches for the bar'), (T0['hold'], 'both hands on the bar; right foot goes under the floor-lock plate'),
          (T0['lockUp'][0], 'lifts the plate with the toe'), (T0['lockUp'][1], 'floor lock up; right foot swings to the latch pedal'), (T0['pedalDown2'][0], 'presses the latch pedal'), (T0['pull'][0], 'pulls back, right foot rides on the pedal'), (T0['pedalUp2'][0], 'eases the pedal up'), (T0['pedalUp2'][1], 'right foot back to the deck'), (T0['pull'][1], 'cart 15 cm out, stopped'), (NF - 1, 'end: both feet on the deck, both hands on the bar')]
    jd({'schema': 'tl26-cart-operator-cycle/1', 'fps': FPS, 'frameCount': NF, 'mechanism': {'file': 'candidate-cart-dock-full-cycle/data/cycle.json', 'sha256': sha(os.path.join(CYC, 'data', 'cycle.json')), 'note': 'same frame numbers; nothing of the mechanism is changed'},
        'skeleton': {'asset': 'ART-GP-006-NPC-engineer-v1/staging-p1-r3', 'fbx': 'fbx/SK_Engineer_LOD0.fbx (LOD1, LOD2 share the skeleton)', 'manifestSha256': sha(os.path.join(ENG, 'SHA256SUMS.txt')), 'bones': NB, 'parents': [PAR[b] for b in NB],
                     'bindModel': {b: np.round(BIND[b], 6).tolist() for b in NB}, 'modelFrame': 'UE cm, forward +X, right +Y, up +Z, origin on the ground between the feet (A-pose)'},
        'matrix': 'frames[i][j]: rigid 4x4 of bones[j] in the ship frame (UE cm, rows as in cycle.json), applied to the bind-pose model (skinning matrix). Bone world transform = frames[i][j] @ bindModel[bone]; local = inverse(parent world) @ world. Absolute: do not also place the actor',
        'events': [{'frame': f, 'action': a} for f, a in EV], 'frames': [[np.round(Dm[b], 6).tolist() for b in NB] for Dm in FR]}, 'data/operator_cycle.json', indent=None)
    # ---- shots
    SHOW = PARTS + ['PV_Operator', 'PV_Stage', 'dock']; det = {'dock': {'select': [{'part': 'SM_TL26_Interior_Crew', 'pieces': ['mh_b_park']}]}}
    def shot(name, k, eye, tgt, hfov, note): return {'name': name, 'kind': 'grey', 'eye': [r3(v) for v in eye], 'target': [r3(v) for v in tgt], 'hfov': hfov, 'tags': [TAG], 'state': {}, 'xf': {p: np.round(M, 6).tolist() for p, M in MX[k].items()}, 'tint': ['PV_Operator'], 'show': SHOW, 'exposure': 0.0, 'frame': k, 'note': note}
    SH = [shot('s%03d' % k, k, (-322, -660, 96), (-322, PY0, 90), 46, 'whole body from the side (operator\'s right), fixed camera, frame %d' % k) for k in sorted(set(range(0, NF, 10)) | {161, 162, 163})]
    def fcam(k, side): u = U[k]; return ((BARX + u + 48, PED_YC + 40, 40), (BARX + u - 1.5, PED_YC, 24)) if side > 0 else ((BARX + u + 8, PLT_YC - 34.5, 30), (BARX + u - 1, PLT_YC, 24.5))      # plate: straight from the side, inside the upright
    for nm, k, side, what in (('c_pedal_in', T0['push'][0], 1, 'toe on the latch pedal at the start of the push in (not rendered)'), ('c_pedal_home', T0['push'][1], 1, 'toe on the pressed pedal at home'), ('c_plate_set', T0['lockDown'][1], -1, 'toe on the floor-lock plate, set'),
                              ('c_plate_lift', T0['lockUp'][1], -1, 'toe under the floor-lock plate, lifted'), ('c_pedal_out', T0['pull'][0], 1, 'toe on the pressed pedal at the start of the pull out'), ('c_pedal_past', T0['pedalUp2'][0], 1, 'toe on the pedal as the nose clears the bar')):
        e, t = fcam(k, side); SH.append(shot(nm, k, e, t, 34, 'foot contact, frame %d: %s' % (k, what)))
    for nm, k, what in (('c_hands_in', T0['push'][0], 'hands on the push bar at the start of the push in'), ('c_hands_out', T0['pull'][1], 'hands on the push bar at the end of the pull out')):
        SH.append(shot(nm, k, (BARX + U[k] - 40, PY0 + 3, 185), (BARX + U[k] + 2, PY0 + 3, BARZ), 55, 'hand contact, frame %d: %s' % (k, what)))
    jd({'placements': {}, 'details': det, 'follow': {}, 'shots': SH}, 'data/shots.json', indent=None)
    print('OPC', json.dumps({'frames': NF, 'figure': SUM['figure'], 'reach': SUM['reach'], 'contacts': contacts, 'hands': SUM['hands'], 'timing': SUM['timing'], 'support': SUM['support'], 'pen': PEN[:30], 'npen': len(PEN), 'closest': [(r['figure'], r['piece'], r['minGapCm'], r['atFrame'], r['class'][:14]) for r in SUM['closest'][:28]]}, default=str), flush=True)

def render(names):
    shp = os.path.join(OUT, 'data', 'shots.json'); SHS = {s['name']: s for s in jl(shp)['shots']}; F = np.load(os.path.join(OUT, 'work', 'figure_frames.npz')); Z = np.load(NPZ, allow_pickle=False); zone0 = str(Z['zone'][np.flatnonzero(Z['part'].astype(str) == 'SM_TL26_ServiceCart')[0]])
    for nm in names:
        k = SHS[nm]['frame']; T = F['v'][k][F['tri']].astype(float); stage = [np.array([[-405, -520, -0.03], [-405, -60, -0.03], [-150, -60, -0.03], [-150, -520, -0.03]], float), np.array([[-400.4, -520, 0], [-400.4, -520, 230], [-400.4, -60, 230], [-400.4, -60, 0]], float)]
        keep = ~np.char.startswith(Z['part'].astype(str), 'PV_'); idx = np.flatnonzero(keep); n0 = Z['n'].astype(np.int64); off = np.r_[0, np.cumsum(n0)]; base = np.concatenate([Z['pts'][off[f]:off[f + 1]] for f in idx]) if not keep.all() else Z['pts']
        tmp = os.path.join(OUT, 'work', 'scene_%s.npz' % nm)
        np.savez(tmp, n=np.r_[n0[idx], np.full(len(T), 3), [4, 4]], pts=np.concatenate([base, T.reshape(-1, 3)] + stage), part=np.r_[Z['part'].astype(str)[idx], np.full(len(T), 'PV_Operator'), ['PV_Stage', 'PV_Stage']], piece=np.r_[Z['piece'].astype(str)[idx], np.full(len(T), 'op_body_rnd'), ['op_deck', 'op_wall']],
                 zone=np.r_[Z['zone'].astype(str)[idx], np.full(len(T) + 2, zone0)], isNew=np.r_[Z['isNew'][idx], np.zeros(len(T) + 2, bool)])
        argv0 = sys.argv; sys.argv = [argv0[0], '--', P0, tmp, OUT, TAG, 'render:%d:%s' % (SAMPLES, nm), shp]
        try: exec(compile(open(R4, encoding='utf-8').read(), R4, 'exec'), {'__name__': '__main__', '__file__': R4})
        finally: sys.argv = argv0
        shutil.copyfile(os.path.join(OUT, 'views', 'raw', 'M1_%s_grey_%s.png' % (nm, TAG)), os.path.join(OUT, 'side' if nm[1:].isdigit() else 'contact', nm + '.png')); print('OPC_FRAME', nm, flush=True)
def load(p):
    im = bpy.data.images.load(p); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(h, w, 4)
def save(S, p):
    o = bpy.data.images.new('s', S.shape[1], S.shape[0], alpha=False); o.pixels.foreach_set(np.ascontiguousarray(S, np.float32).ravel()); o.filepath_raw = p; o.file_format = 'PNG'; o.save(); bpy.data.images.remove(o)
def sheets():
    names = ['c_pedal_home', 'c_plate_set', 'c_hands_in', 'c_pedal_past', 'c_plate_lift', 'c_hands_out']; T = [load(os.path.join(OUT, 'contact', nm + '.png'))[::2, ::2] for nm in names]
    save(np.concatenate([np.concatenate(T[3:], 1), np.concatenate(T[:3], 1)], 0), os.path.join(OUT, 'contact_keyframes.png'))
    sw = [load(os.path.join(OUT, 'side', 's%03d.png' % k))[0:400, 620:1020] for k in (160, 161, 162, 163)]; save(np.concatenate(sw, 1), os.path.join(OUT, 'foot_change_160_163.png'))                                   # image rows are bottom-up: rows 0..400 = the lower part of the frame
    jd({'order': [{'n': i + 1, 'frame': int(f[1:4]), 'file': 'side/' + f} for i, f in enumerate(sorted(f for f in os.listdir(os.path.join(OUT, 'side')) if f.endswith('.png')))], 'note': 'side_full_body.mp4 and side_contact.png show these frames in this order; the spacing is not even'}, 'data/side-index.json')                 # rows are stored bottom-up: entry row on top
    fs = sorted(f for f in os.listdir(os.path.join(OUT, 'side')) if f.endswith('.png')); T = [load(os.path.join(OUT, 'side', f))[::2, 440:1000:2] for f in fs]; Cn = 8; Rn = (len(T) + Cn - 1) // Cn; blank = np.zeros_like(T[0]); blank[..., 3] = 1
    T += [blank] * (Rn * Cn - len(T)); save(np.concatenate([np.concatenate(T[r * Cn:(r + 1) * Cn], 1) for r in range(Rn)][::-1], 0), os.path.join(OUT, 'side_contact.png')); print('OPC_SHEETS', len(fs), flush=True)
    try:
        sc = bpy.context.scene; se = sc.sequence_editor_create(); col = se.strips if hasattr(se, 'strips') else se.sequences; st = col.new_image('prev', os.path.join(OUT, 'side', fs[0]), 1, 1)
        for f in fs[1:]: st.elements.append(f)
        st.frame_final_duration = len(fs); sc.frame_start, sc.frame_end = 1, len(fs); sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 1280, 720, 100; sc.render.fps = 3; sc.render.fps_base = 1.0
        try: sc.render.image_settings.media_type = 'VIDEO'
        except Exception: pass
        sc.render.image_settings.file_format = 'FFMPEG'; sc.render.ffmpeg.format = 'MPEG4'; sc.render.ffmpeg.codec = 'H264'; sc.render.ffmpeg.constant_rate_factor = 'HIGH'; sc.view_settings.view_transform = 'Standard'
        sc.render.filepath = os.path.join(OUT, 'side_full_body.mp4'); sc.render.use_file_extension = False; bpy.ops.render.render(animation=True); print('OPC_MOVIE ok', flush=True)
    except Exception as e: print('OPC_MOVIE failed', repr(e), flush=True)

if MODE == 'geometry': geometry()
elif MODE == 'sheets': sheets()
else: render(MODE.split(','))
print('OPC_DONE', MODE, flush=True)
