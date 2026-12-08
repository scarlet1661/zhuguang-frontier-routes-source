# -*- coding: utf-8 -*-
# TL26 机务舱 A 检修车: 操作者的握把、换脚时的肩髋、踩踏时的移重 (Claude, ZG-TL26-CART-BODY-CONTACT.1)
# Read only: candidate-cart-operator-retime (238 frames: mechanism and operator), candidate-cart-dock-full-cycle (timeline), wheel package pieces, engineer package.
# The mechanism matrices and the four foot bones (foot_l, ball_l, foot_r, ball_r) are taken over unchanged; pelvis, spine, neck, head, arms, hands, thighs and calves are solved again.
#   geometry: <blender python> -B body_contact.py <ART-SHIP-TL26-survey-v1 dir> <out dir> <engineer dump .npz> geometry
#   plan:     <blender python> -B body_contact.py <art> <out> <dump> plan
#   render:   blender --background --factory-startup --python body_contact.py -- <art> <out> <dump> batch:<name> [samples]
#   movies:   blender ... -- <art> <out> <dump> movies
# Author-side geometry (numpy) and Cycles CPU grey frames; not a client run.
import sys, os, json, math, hashlib, shutil, time
sys.dont_write_bytecode = True
import numpy as np
try:
    import bpy; IN_BL = True
except Exception: IN_BL = False
AV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
ART, OUT, DUMP = (os.path.abspath(a) for a in AV[:3]); MODE = AV[3] if len(AV) > 3 else 'geometry'; ARG = AV[4] if len(AV) > 4 else None
CYC = os.path.join(ART, 'candidate-cart-dock-full-cycle'); RET = os.path.join(ART, 'candidate-cart-operator-retime'); WH = os.path.join(ART, 'candidate-cart-wheel-handoff'); CAND = os.path.join(ART, 'candidate-machinery-cart-return-a'); ENG = os.path.join(os.path.dirname(ART), 'ART-GP-006-NPC-engineer-v1', 'staging-p1-r3')
P0 = os.path.join(ART, 'staging-p0'); R4 = os.path.join(CAND, 'source', 'r4_build_bl.py'); NPZ = os.path.join(WH, 'pieces_roll.npz'); TAG = 'bc'
if os.path.basename(OUT) != 'candidate-cart-operator-body-contact' or os.path.dirname(OUT) != ART: raise SystemExit('output must be <art>/candidate-cart-operator-body-contact')
for d in ('data', 'door', 'near', 'work', 'logs'): os.makedirs(os.path.join(OUT, d), exist_ok=True)
jl = lambda p: json.load(open(p, encoding='utf-8'))
def jd(o, rel, indent=1):
    json.dump(o, open(os.path.join(OUT, rel), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=indent, separators=None if indent else (',', ':'), default=lambda v: v.tolist() if hasattr(v, 'tolist') else str(v))
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
r3 = lambda v: round(float(v), 3) + 0.0; r1 = lambda v: round(float(v), 1) + 0.0; ease = lambda u: u * u * (3.0 - 2.0 * u); nz = lambda v: v / np.linalg.norm(v); T0_ = time.time(); tp = lambda s: print('T', s, round(time.time() - T0_, 1), file=sys.stderr, flush=True)
def Ry(deg): t = math.radians(deg); c, s = math.cos(t), math.sin(t); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def Rz(deg): t = math.radians(deg); c, s = math.cos(t), math.sin(t); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
def Rx(deg): t = math.radians(deg); c, s = math.cos(t), math.sin(t); return np.array([[1.0, 0, 0], [0, c, -s], [0, s, c]])
def Rot(a, deg): a = nz(a); t = math.radians(deg); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K
G = np.diag([-1.0, -1.0, 1.0]); down = lambda deg: Ry(-deg) @ G
def frame(d, h): x = nz(d); y = nz(h - (h @ x) * x); return np.stack([x, y, np.cross(x, y)], 1)
def body(yaw, roll, lean, pitch): return Rz(-yaw) @ Rx(-roll + lean) @ down(pitch)       # yaw + = right hip forward, roll + = right side up, lean + = top towards the right (-Y), pitch + = forward
def kf(keys, n):
    for (a, va), (b, vb) in zip(keys[:-1], keys[1:]):
        if a <= n <= b: return va + (vb - va) * ease((n - a) / max(b - a, 1e-9))
    return keys[-1][1] if n > keys[-1][0] else keys[0][1]
def twist_deg(R, a):                                                                    # rotation about the unit axis a contained in R (swing-twist), degrees
    w = math.sqrt(max(0.0, 1 + R[0, 0] + R[1, 1] + R[2, 2])) / 2; v = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / (4 * max(w, 1e-9)); return math.degrees(2 * math.atan2(v @ a, w))
DOOR = {'eye': [-150.0, -270.0, 162.0], 'target': [-330.0, -272.0, 72.0], 'hfov': 76, 'from': 'candidate-machinery-cart-return-a/data/mrf_shots.json door_01..door_19 (door station)'}
NEAR = {'eye': [-325.0, -520.0, 64.0], 'target': [-330.0, -272.0, 62.0], 'hfov': 50, 'note': 'operator\'s right side, hands on the bar down to the feet (deck to 128 cm)'}

def geometry():
    D = np.load(DUMP, allow_pickle=False); NB = [str(b) for b in D['bones']]; bi = NB.index; S3 = np.array([1.0, -1.0, 1.0]); V0 = D['v2'].astype(float) * S3; TRI = D['tri2'].astype(int); W = D['w2'].astype(float); W = W / W.sum(1, keepdims=True)
    H = {b: D['restM'][i][:3, 3] * S3 for i, b in enumerate(NB)}; TL_ = {b: D['restTail'][i] * S3 for i, b in enumerate(NB)}; PAR = {b: (NB[int(p)] if p >= 0 else None) for b, p in zip(NB, D['boneParent'])}; a0 = {b: nz(TL_[b] - H[b]) for b in NB}
    C = jl(os.path.join(RET, 'data', 'cycle_retimed.json')); assert C['operator']['skeleton']['bones'] == NB; PARTS = C['mechanism']['parts']; FPS = float(C['fps']); MN = np.array(C['mechanism']['frames'], float); ON = np.array(C['operator']['frames'], float); NN = len(MN); NADD = int(C['retime']['addedFrames']); FM = C['frameMap']
    TLN = jl(os.path.join(CYC, 'data', 'joint-check.json'))['timeline']; o2n = lambda k: k if k <= 160 else k + NADD; E = {k: ([o2n(v[0]), o2n(v[1])] if isinstance(v, list) else o2n(v)) for k, v in TLN.items() if isinstance(v, (list, int))}; E['pedalDown2'] = [o2n(163), o2n(172)]
    CART, YOK = 'SM_TL26_ServiceCart', 'SM_TL26_CartYoke'; pi_ = PARTS.index; U = MN[:, pi_(CART), 0, 3]; hp = lambda M, p: M[:3, :3] @ p + M[:3, 3]
    Z = np.load(NPZ, allow_pickle=False); n_ = Z['n'].astype(np.int64); off = np.r_[0, np.cumsum(n_)]; pts = Z['pts'].astype(float); part = Z['part'].astype(str); piece = Z['piece'].astype(str)
    BARP = np.concatenate([pts[off[f]:off[f + 1]] for f in np.flatnonzero((part == YOK) & (piece == 'mr_a_pushbar'))]); BARX, BARZ, BARR = (BARP[:, 0].min() + BARP[:, 0].max()) / 2, (BARP[:, 2].min() + BARP[:, 2].max()) / 2, (BARP[:, 0].max() - BARP[:, 0].min()) / 2
    def tri_samples(T, step):
        out = []
        for t in T:
            e = max(np.linalg.norm(t[0] - t[1]), np.linalg.norm(t[1] - t[2]), np.linalg.norm(t[2] - t[0])); q = max(1, int(math.ceil(e / step))); i, j = np.meshgrid(np.arange(q + 1), np.arange(q + 1), indexing='ij'); m = (i + j) <= q; out.append(np.stack([1 - (i[m] + j[m]) / q, i[m] / q, j[m] / q], 1) @ t)
        P = np.concatenate(out); return P[np.unique(np.round(P / (0.6 * step)).astype(np.int64), axis=0, return_index=True)[1]]
    wsum = lambda bs: W[:, [bi(b) for b in bs]].sum(1); HAND = {s: tri_samples(V0[TRI[(wsum(['hand_' + s])[TRI] > 0.5).all(1)]], 0.4) for s in 'lr'}
    LL = (np.linalg.norm(H['calf_r'] - H['thigh_r']), np.linalg.norm(H['foot_r'] - H['calf_r'])); LA = (np.linalg.norm(H['lowerarm_r'] - H['upperarm_r']), np.linalg.norm(H['hand_r'] - H['lowerarm_r']))
    PY0, HAND_HALF, TOUCH, PELV_BEHIND_BAR = -266.0, 20.0, 0.05, 52.0; STANCE = hp(ON[0][bi('foot_l')], H['foot_l']); assert all(np.array_equal(ON[n][bi('foot_l')], ON[0][bi('foot_l')]) for n in range(NN))
    ANK = np.array([hp(ON[n][bi('foot_r')], H['foot_r']) for n in range(NN)]); OLDP = {b: np.array([hp(ON[n][bi(b)], H[b]) for n in range(NN)]) for b in NB}
    # ---- what the old pose did at every frame (grip share, working foot on the deck)
    e16 = E['lockDown'][1] + 14; GR = [(0, e16, 1, 1), (e16, e16 + 20, 1, 0), (e16 + 20, E['hold'] - 22, 0, 0), (E['hold'] - 22, E['hold'], 0, 1), (E['hold'], NN - 1, 1, 1)]
    def grip_share(n):
        for a, b, v0, v1 in GR:
            if a <= n <= b: return v0 + (v1 - v0) * ease((n - a) / max(b - a, 1))
    restk = [(0, 0), (E['lockDown'][1], 0), (e16, 1), (E['hold'], 1), (E['lockUp'][0] - 2, 0), (E['pedalUp2'][1], 0), (E['pedalUp2'][1] + 14, 1), (NN - 1, 1)]
    GS = np.array([grip_share(n) for n in range(NN)]); REST = np.array([kf(restk, n) for n in range(NN)]); assert np.allclose(OLDP['pelvis'][:, 1], PY0 + 3.0 * (1 - REST), atol=2e-3) and np.allclose(OLDP['pelvis'][:, 0], BARX + PELV_BEHIND_BAR + U + 5.0 * (1 - GS), atol=2e-3)
    # ---- new signals on the same clock
    pd1, pu1, ld, lu, pd2, pu2, push, pull = E['pedalDown1'], E['pedalUp1'], E['lockDown'], E['lockUp'], E['pedalDown2'], E['pedalUp2'], E['push'], E['pull']
    PRESSK = [(0, .2), (pd1[0], .2), (pd1[1] - 2, 1.0), (pd1[1] + 3, .55), (pu1[0], .55), (pu1[1], .1), (ld[0], .1), (ld[0] + 8, 1.0), (ld[1], .6), (ld[1] + 8, 0), (pd2[0] - 4, 0), (pd2[0], .1), (pd2[1] - 2, 1.0), (pd2[1] + 3, .55), (pu2[0], .55), (pu2[1], .1), (pu2[1] + 14, 0), (NN - 1, 0)]
    LIFTK = [(0, 0), (lu[0] - 4, 0), (lu[0] + 2, .5), (lu[0] + 10, 1), (lu[1], .9), (lu[1] + 6, 0), (NN - 1, 0)]; PUSHK = [(0, 0), (push[0] - 3, 0), (push[0] + 2, 1), (push[1] - 3, 1), (push[1] + 3, 0), (NN - 1, 0)]; PULLK = [(0, 0), (pull[0] - 5, 0), (pull[0] + 2, 1), (pull[1] - 3, 1), (pull[1] + 4, 0), (NN - 1, 0)]
    PRESS = np.array([kf(PRESSK, n) for n in range(NN)]); LIFT = np.array([kf(LIFTK, n) for n in range(NN)]); PUSHF = np.array([kf(PUSHK, n) for n in range(NN)]); PULLF = np.array([kf(PULLK, n) for n in range(NN)]); SINGLE = 1 - REST
    sw = np.clip(np.r_[0, np.linalg.norm(np.diff(ANK - np.c_[U, 0 * U, 0 * U], axis=0), axis=1) * FPS] / 60.0, 0, 1)
    for _ in range(3): sw = np.convolve(np.r_[sw[0], sw[0], sw, sw[-1], sw[-1]], [1 / 16, 4 / 16, 6 / 16, 4 / 16, 1 / 16], 'valid')
    SWING = sw; YAW = 8.0 * np.clip((STANCE[0] - 4.0 - ANK[:, 0]) / 45.0, 0, 1)
    PARAM = {'pelvisToStanceSideCm': '6.5 on one foot, -2.5 while pressing a control, +1.5 while lifting the plate with the toe, +1.0 while the foot is in the air (old: 3.0 on one foot)', 'pelvisRollDeg(+ = right hip up)': '2.0 on one foot, +2.5 in the air, +1.5 lifting, -4.5 pressing', 'pelvisYawDeg(+ = right hip forward)': '0..8 with the working ankle 4..49 cm ahead of the stance ankle',
             'spine': 'spine_01 takes half of the yaw and 0.3 of the roll, spine_02 a tenth of the yaw and -0.3 of the roll; both lean 2.5 deg back towards the hands on one foot', 'pelvisDropCm': '1.8 pressing, -0.6 lifting, 1.0 pulling', 'pelvisAlongCm': '-2.0 pushing, -1.5 pressing, +2.5 pulling',
             'trunkLeanDeg': '2 + 9 grip (old) + 3.5 pushing - 5 pulling + 1.5 pressing', 'handsOnBarY': 'fixed on the bar at %.1f +- %.0f (old: followed the pelvis)' % (PY0 + 2.0, HAND_HALF), 'gripAngleDeg(0 = palm on top, + = behind the bar)': {'hold': -30, 'push': 12, 'pull': -45, 'old': -15}}
    TH_HOLD, TH_PUSH, TH_PULL = -30.0, 12.0, -45.0; HY = PY0 + 2.0
    HREST = {'l': (nz(TL_['hand_l'] - H['hand_l']), np.array([0, .70710678, -.70710678])), 'r': (nz(TL_['hand_r'] - H['hand_r']), np.array([0, -.70710678, -.70710678]))}
    def hand_q(s, a1, n1): a, nn = HREST[s]; return frame(a1, n1) @ frame(a, nn).T
    def two_bone(root, target, L1, L2, pole, b1, b2, f0):
        v = target - root; d = np.linalg.norm(v); short = max(0.0, d - (L1 + L2)); dm = 0.999 * (L1 + L2)
        if d > dm: target = root + v / d * dm; d = dm
        u = v / np.linalg.norm(v); a = (L1 * L1 - L2 * L2 + d * d) / (2 * d); h = math.sqrt(max(L1 * L1 - a * a, 0.0)); p = nz(pole - (pole @ u) * u); mid = root + u * a + p * h; d1, d2 = mid - root, target - mid; hg = nz(np.cross(d1, d2))
        return frame(d1, hg) @ frame(a0[b1], np.cross(a0[b1], f0)).T, frame(d2, hg) @ frame(a0[b2], np.cross(a0[b2], f0)).T, mid, target, d / (L1 + L2), short, math.degrees(math.acos(np.clip(nz(d1) @ nz(d2), -1, 1)))
    def grip(s, n, th, lc):
        t_ = math.radians(th); rr = np.array([math.sin(t_), 0, math.cos(t_)]); Q = hand_q(s, np.array([-math.cos(t_), 0, math.sin(t_)]), -rr); R = HAND[s] @ Q.T; My = MN[n][pi_(YOK)]; ax = My[:3, :3] @ np.array([BARX, 0, BARZ]) + My[:3, 3]; yh = HY + (HAND_HALF if s == 'l' else -HAND_HALF)
        c = Q @ (H['hand_' + s] + lc * HREST[s][0]); t = np.array([ax[0] + rr[0] * (BARR + 4.0) - c[0], yh - c[1], ax[2] + rr[2] * (BARR + 4.0) - c[2]])
        for _ in range(14): P = R + t; g = np.hypot(P[:, 0] - ax[0], P[:, 2] - ax[2]) - BARR; t = t - (g.min() - TOUCH) * rr
        P = R + t; g = np.hypot(P[:, 0] - ax[0], P[:, 2] - ax[2]) - BARR; near = g < 0.3 + TOUCH; ang = np.degrees(np.arctan2(P[near, 0] - ax[0], P[near, 2] - ax[2])) if near.any() else np.array([0.0])
        return Q, Q @ H['hand_' + s] + t, {'minGapCm': r3(g.min()), 'samplesWithin0.3Cm': int(near.sum()), 'handSpanAlongBarCm': r3(np.ptp(P[near][:, 1])) if near.any() else 0.0, 'contactAroundBarDeg(0 = top, + = behind)': [r1(ang.min()), r1(ang.max())]}
    def wrist(Qla, Qh, s):
        fd = Qla @ a0['lowerarm_' + s]; hd = Qh @ HREST[s][0]; nw = Qh @ HREST[s][1]; return {'extensionDeg(+ = bent back)': r1(math.degrees(math.asin(np.clip(fd @ nw, -1, 1)))), 'sideDeg': r1(abs(math.degrees(math.asin(np.clip(fd @ np.cross(hd, nw), -1, 1))))), 'twistDeg': r1(twist_deg(Qla.T @ Qh, a0['lowerarm_' + s]))}
    HSV = {}                                                                              # every triangle with any hand weight, sampled, so the wrist blend is checked against the bar as it is skinned
    for s in 'lr':
        ti_ = np.flatnonzero((W[TRI][:, :, bi('hand_' + s)] > 0.02).any(1)); rows = []
        for t_ in ti_:
            T = V0[TRI[t_]]; e = max(np.linalg.norm(T[0] - T[1]), np.linalg.norm(T[1] - T[2]), np.linalg.norm(T[2] - T[0])); q = max(1, int(math.ceil(e / 0.4))); i, j = np.meshgrid(np.arange(q + 1), np.arange(q + 1), indexing='ij'); mm = (i + j) <= q
            for w in np.stack([1 - (i[mm] + j[mm]) / q, i[mm] / q, j[mm] / q], 1): rows.append((t_, w))
        tsel = np.array([r[0] for r in rows]); uv, inv = np.unique(TRI[tsel].ravel(), return_inverse=True); HSV[s] = (np.array([r[1] for r in rows]), uv, inv.reshape(-1, 3), [i for i in range(len(NB)) if W[uv, i].any()])
    def hand_pts(Dm, s):
        wb, uv, inv, bones = HSV[s]; Vw = np.zeros((len(uv), 3))
        for i in bones: Vw += W[uv, i:i + 1] * (V0[uv] @ Dm[i][:3, :3].T + Dm[i][:3, 3])
        return np.einsum('mw,mwd->md', wb, Vw[inv])
    def bar_gap(Dm, s, n):
        My = MN[n][pi_(YOK)]; ax = My[:3, :3] @ np.array([BARX, 0, BARZ]) + My[:3, 3]; dr = My[:3, :3] @ np.array([0, 1.0, 0]); P = hand_pts(Dm, s) - ax; rad = P - np.outer(P @ dr, dr); g = np.linalg.norm(rad, axis=1) - BARR; i = int(np.argmin(g)); return float(g[i]), rad[i] / np.linalg.norm(rad[i])
    def solve(n, pole_out=0.4, roll_share=0.5):
        dx, off, fix = 0.0, {'l': np.zeros(3), 'r': np.zeros(3)}, []
        for it in range(10):
            Dm, m = solve_once(n, pole_out, roll_share, dx, off); ch = False
            if GS[n] >= 1:
                rmax = max(m['arm_l']['reach'], m['arm_r']['reach'])
                if rmax > 0.97: dx += (rmax - 0.97) * sum(LA) * 1.3 + 0.05; ch = True
                for s in 'lr':
                    gm, nrm = bar_gap(Dm, s, n)
                    if gm < TOUCH - 0.002: off[s] = off[s] + nrm * (TOUCH - gm + 0.01); ch = True
            if not ch: break
        if GS[n] >= 1:
            for s in 'lr': gm, _ = bar_gap(Dm, s, n); m['arm_' + s]['skinnedHandToBarMinGapCm'] = r3(gm); m['arm_' + s]['handMovedOffBarCm'] = r3(np.linalg.norm(off[s]))
        m['pelvisTowardBarForReachCm'] = r3(dx); m['correctionRounds'] = it + 1; return Dm, m
    def solve_once(n, pole_out, roll_share, dx, off):
        g = GS[n]; single, press, lift, pushf, pullf, swing = SINGLE[n], PRESS[n], LIFT[n], PUSHF[n] * g, PULLF[n] * g, SWING[n]
        beta = 2.0 + 9.0 * g + 3.5 * pushf - 5.0 * pullf + 1.5 * press * g; py = PY0 + single * (6.5 - 2.5 * press + 1.5 * lift + 1.0 * swing); px = BARX + PELV_BEHIND_BAR + U[n] + 5.0 * (1 - g) - 2.0 * pushf - 1.5 * press * single + 2.5 * pullf - dx
        roll = single * (2.0 + 2.5 * swing + 1.5 * lift - 4.5 * press); yaw = YAW[n] * single; lean = 2.5 * single; pz = 92.5 - 1.8 * press * single + 0.6 * lift - 1.0 * pullf
        Q = {'root': G, 'pelvis': body(yaw, roll, 0, 0.3 * beta), 'spine_01': body(0.5 * yaw, 0.3 * roll, lean, 0.65 * beta), 'spine_02': body(0.1 * yaw, -0.3 * roll, lean, beta), 'neck_01': body(0, 0, 0.5 * lean, 0.5 * beta + 6), 'head': body(0, 0, 0, 0.5 * beta + 14 + 5.0 * swing)}; Q['clavicle_l'] = Q['clavicle_r'] = Q['spine_02']
        for b in ('foot_l', 'ball_l', 'foot_r', 'ball_r'): Q[b] = ON[n][bi(b)][:3, :3]
        while True:
            P = {'pelvis': np.array([px, py, pz])}
            for b in ('spine_01', 'spine_02', 'neck_01', 'head', 'clavicle_l', 'clavicle_r', 'thigh_l', 'thigh_r'): P[b] = P[PAR[b]] + Q[PAR[b]] @ (H[b] - H[PAR[b]])
            if (max(np.linalg.norm(STANCE - P['thigh_l']), np.linalg.norm(ANK[n] - P['thigh_r'])) <= 0.985 * sum(LL)) or pz < 60: break
            pz -= 0.25
        P['root'] = np.array([px, py, 0.0]); m = {'frame': n, 'seconds': r3(n / FPS), 'grip': r3(g), 'pelvis': [r3(px), r3(py), r3(pz)], 'pelvisMovedCm': [r3(v) for v in (P['pelvis'] - OLDP['pelvis'][n])], 'rollDeg': r3(roll), 'yawDeg': r3(yaw), 'trunkLeanDeg': r3(beta), 'signals': {'oneFoot': r3(single), 'press': r3(press), 'toeLift': r3(lift), 'push': r3(pushf), 'pull': r3(pullf), 'footInTheAir': r3(swing)}}
        for s, ank, pole in (('l', STANCE, np.array([-1, 0.12, 0.1])), ('r', ANK[n], np.array([-1, -0.12, 0.1]))):
            q1, q2, knee, tgt, ratio, short, bend = two_bone(P['thigh_' + s], ank, LL[0], LL[1], pole, 'thigh_' + s, 'calf_' + s, np.array([-1.0, 0, 0])); Q['thigh_' + s], Q['calf_' + s] = q1, q2; P['calf_' + s] = knee; cu = nz(knee - tgt); ff = Q['foot_' + s] @ np.array([1.0, 0, 0]); side = Q['foot_' + s] @ np.array([0, 1.0, 0])
            m['leg_' + s] = {'reach': r3(ratio), 'shortCm': r3(short), 'kneeBendDeg': r3(bend), 'ankleDorsiflexDeg': r3(math.degrees(math.asin(np.clip(cu @ ff, -1, 1)))), 'ankleSideDeg': r3(abs(math.degrees(math.asin(np.clip(cu @ side, -1, 1))))), 'hipFlexDeg': r3(math.degrees(math.acos(np.clip(nz(knee - P['thigh_' + s]) @ (Q['pelvis'] @ np.array([0, 0, -1.0])), -1, 1))))}
        th = TH_HOLD + (TH_PUSH - TH_HOLD) * PUSHF[n] + (TH_PULL - TH_HOLD) * PULLF[n]; lc = 8.0 - 2.0 * PUSHF[n] + 1.5 * PULLF[n]
        for s in 'lr':
            out = 1.0 if s == 'l' else -1.0; pole = np.array([0.3, pole_out * out, -1.0]); sh = P['clavicle_' + s] + Q['clavicle_' + s] @ (H['upperarm_' + s] - H['clavicle_' + s]); Qg, wg, ginfo = grip(s, n, th, lc); wg = wg + off[s]; Qh0 = hand_q(s, np.array([0, 0, -1.0]), np.array([0, -out, 0.0])); wh = sh + np.array([-3.0, 5.0 * out, -sum(LA) + 1.5])
            if g >= 1: Qh, wr = Qg, wg
            elif g <= 0: Qh, wr = Qh0, wh
            else:
                a_, nn = HREST[s]; gp = ease(min(g / 0.7, 1.0)); a1 = nz((Qh0 @ a_) * (1 - gp) + (Qg @ a_) * gp); n1 = (Qh0 @ nn) * (1 - gp) + (Qg @ nn) * gp; Qh = hand_q(s, a1, n1); hov = wg + np.array([1.5, 0, 6.0])
                wr = (wh + (hov - wh) * gp + np.array([5.0, 0, 3.0]) * math.sin(math.pi * min(g / 0.7, 1.0))) if g < 0.7 else (hov + (wg - hov) * ((g - 0.7) / 0.3))
            q1, q2, elbow, tgt, ratio, short, bend = two_bone(sh, wr, LA[0], LA[1], pole, 'upperarm_' + s, 'lowerarm_' + s, np.array([1.0, 0, 0])); w0 = wrist(q2, Qh, s); q2 = q2 @ Rot(a0['lowerarm_' + s], roll_share * w0['twistDeg'] * ease(min(g / 0.5, 1.0)))
            Q['upperarm_' + s], Q['lowerarm_' + s], Q['hand_' + s] = q1, q2, Qh; P['upperarm_' + s], P['lowerarm_' + s], P['hand_' + s] = sh, elbow, wr; w1 = wrist(q2, Qh, s)
            m['arm_' + s] = {'reach': r3(ratio), 'shortCm': r3(short), 'elbowBendDeg': r3(bend), 'wrist': dict(w1, twistBeforeForearmRollDeg=w0['twistDeg']), 'gripAngleDeg': r1(th) if g >= 1 else None, 'onBar': bool(g >= 1), 'bar': ginfo if g >= 1 else None}
        Dm = np.zeros((len(NB), 4, 4))
        for b in NB:
            if b in ('foot_l', 'ball_l', 'foot_r', 'ball_r'): Dm[bi(b)] = ON[n][bi(b)]; continue
            M = np.eye(4); M[:3, :3] = Q[b]; M[:3, 3] = P[b] - Q[b] @ H[b]; Dm[bi(b)] = M
        return Dm, m
    # elbow pole: the one with the least wrist twist on the bar that keeps the elbows from flaring past 0.8
    probe = [push[0] + 10, E['hold'] + 4, pull[0] + 10]; POLES = []
    for po in (0.2, 0.4, 0.6, 0.8):
        tw = [abs(solve(n, po, 0.0)[1]['arm_' + s]['wrist']['twistDeg']) for n in probe for s in 'lr']; POLES.append({'poleOut': po, 'meanAbsWristTwistDeg': r1(np.mean(tw)), 'maxAbsWristTwistDeg': r1(max(tw))})
    PO = min(POLES, key=lambda p: p['meanAbsWristTwistDeg'])['poleOut']; tp('poles %s' % PO)
    NEW = np.zeros_like(ON); MET = []
    for n in range(NN): NEW[n], m = solve(n, PO); MET.append(m)
    FEET = [bi(b) for b in ('foot_l', 'ball_l', 'foot_r', 'ball_r')]; assert np.array_equal(NEW[:, FEET], ON[:, FEET])
    def wrist_old(n, s): return wrist(ON[n][bi('lowerarm_' + s)][:3, :3], ON[n][bi('hand_' + s)][:3, :3], s)
    DELTA = np.array([[NEW[n][j] @ np.linalg.inv(ON[n][j]) for j in range(len(NB))] for n in range(NN)])
    def skin(DM):
        out = np.zeros_like(V0)
        for i in range(len(NB)):
            if W[:, i].any(): out += W[:, i:i + 1] * (V0 @ DM[i][:3, :3].T + DM[i][:3, 3])
        return out
    SKA = np.array([skin(NEW[n]) for n in range(NN)]); SKB = np.array([skin(ON[n]) for n in range(NN)]); np.savez_compressed(os.path.join(OUT, 'work', 'figure_frames.npz'), a=SKA.astype(np.float32), b=SKB.astype(np.float32), tri=TRI[:, ::-1].astype(np.int32)); tp('skinned')
    # ---- scene pieces
    def tris(mask):
        T = []
        for f in np.flatnonzero(mask):
            Pp = pts[off[f]:off[f + 1]]
            for q in range(1, len(Pp) - 1): T.append([Pp[0], Pp[q], Pp[q + 1]])
        return np.array(T, float).reshape(-1, 3, 3)
    SCN = {}
    for p in PARTS:
        for pc in sorted(set(piece[part == p])): SCN[p.replace('SM_TL26_', '') + '/' + pc] = {'part': p, 'T': tris((part == p) & (piece == pc)), 'fixed': False}
    lo, hi = np.array([-403.0, -330.0, -2.0]), np.array([-225.0, -205.0, 200.0]); fx = ~np.isin(part, PARTS) & ~np.char.startswith(part, 'PV_'); OCC = []
    for p in sorted(set(part[fx])):
        for pc in sorted(set(piece[fx & (part == p)])):
            T = tris(fx & (part == p) & (piece == pc)); keep = (T.max(1) >= lo).all(1) & (T.min(1) <= hi).all(1)
            if keep.any(): SCN[p.replace('SM_TL26_', '') + '/' + pc] = {'part': p, 'T': T[keep], 'fixed': True}
            k2 = (T.max(1) >= np.array([-403.0, -330.0, 1.0])).all(1) & (T.min(1) <= np.array([-150.0, -205.0, 200.0])).all(1)
            if k2.any() and not (p == 'SM_TL26_DoorMachinery' and pc == 'leaf'): OCC.append(T[k2])              # the door leaf is open at the door station (state t1 of the renders); the pieces file has it closed
    OCC = np.concatenate(OCC); tp('scene %d pieces, %d fixed occluder triangles' % (len(SCN), len(OCC)))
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
    for b, idx in FG.items():
        T = V0[TRI[idx]]; e = np.linalg.norm(T - np.roll(T, -1, 1), axis=2).max(1); rows = []
        for ti, ee in enumerate(e):
            q = max(1, int(math.ceil(ee / 0.8))); i, j = np.meshgrid(np.arange(q + 1), np.arange(q + 1), indexing='ij'); mm = (i + j) <= q
            for w in np.stack([1 - (i[mm] + j[mm]) / q, i[mm] / q, j[mm] / q], 1): rows.append((idx[ti], w))
        fbar[b] = (np.array([r[0] for r in rows]), np.array([r[1] for r in rows]))
    # ---- crossings and gaps, the new pose, every frame; own-body pairs that are not neighbours
    SELF = [(a, b) for a in ('hand_l', 'hand_r', 'lowerarm_l', 'lowerarm_r') for b in ('pelvis', 'spine_01', 'spine_02', 'thigh_l', 'thigh_r', 'calf_l', 'calf_r', 'head')] + [('thigh_r', 'thigh_l'), ('thigh_r', 'calf_l'), ('calf_r', 'thigh_l'), ('calf_r', 'calf_l'), ('foot_r', 'calf_l'), ('ball_r', 'calf_l'), ('foot_r', 'foot_l'), ('ball_r', 'foot_l'), ('ball_r', 'ball_l'), ('foot_r', 'ball_l'), ('upperarm_l', 'spine_01'), ('upperarm_r', 'spine_01'), ('upperarm_l', 'pelvis'), ('upperarm_r', 'pelvis')]
    SELF = [(a, b) for a, b in SELF if a in FG and b in FG]; res = {}; selfres = {}
    for n in range(NN):
        if n and np.array_equal(NEW[n], NEW[n - 1]) and np.array_equal(MN[n], MN[n - 1]): continue
        Tk = SKA[n][TRI]; Wd = {kk: (sg['T'] if sg['fixed'] else sg['T'] @ MN[n][pi_(sg['part'])][:3, :3].T + MN[n][pi_(sg['part'])][:3, 3]) for kk, sg in SCN.items()}
        Sd = {kk: (SCS[kk] if sg['fixed'] else SCS[kk] @ MN[n][pi_(sg['part'])][:3, :3].T + MN[n][pi_(sg['part'])][:3, 3]) for kk, sg in SCN.items()}; names = list(Wd); bmin = np.array([Wd[kk].min((0, 1)) for kk in names]); bmax = np.array([Wd[kk].max((0, 1)) for kk in names])
        for b, idx in FG.items():
            A = Tk[idx]; amin, amax = A.min((0, 1)), A.max((0, 1)); As = None
            for ci in np.flatnonzero((bmax >= amin - 6.0).all(1) & (bmin <= amax + 6.0).all(1)):
                kk = names[ci]; B = Wd[kk]; selx = (B.max(1) >= amin).all(1) & (B.min(1) <= amax).all(1); asel = (A.max(1) >= bmin[ci]).all(1) & (A.min(1) <= bmax[ci]).all(1)
                x = crossing(A[asel], B[selx]) if (selx.any() and asel.any()) else 0; r = res.setdefault((b, kk), {'cross': [], 'gap': 1e9, 'gapFrame': None})
                if x: r['cross'].append(n); continue
                if As is None: ti, wb = fbar[b]; As = np.einsum('mw,mwd->md', wb, Tk[ti])
                ps = Sd[kk]; ps = ps[((ps >= amin - 6.0) & (ps <= amax + 6.0)).all(1)]; aa = As[((As >= bmin[ci] - 6.0) & (As <= bmax[ci] + 6.0)).all(1)]
                if not len(ps) or not len(aa): continue
                gmin = min(float(np.sqrt(((aa[s:s + 300, None, :] - ps[None]) ** 2).sum(-1).min())) for s in range(0, len(aa), 300))
                if gmin < r['gap']: r['gap'], r['gapFrame'] = gmin, n
        for a, b in SELF:
            A, B = Tk[FG[a]], Tk[FG[b]]
            if (A.max((0, 1)) >= B.min((0, 1))).all() and (A.min((0, 1)) <= B.max((0, 1))).all() and crossing(A, B): selfres.setdefault(a + ' x ' + b, []).append(n)
        if n % 40 == 0: tp('checked %d' % n)
    DES = [(('foot_r', 'ball_r'), 'CartLatch/mh_b_pedal', 'sole of the toe on the latch pedal'), (('foot_r', 'ball_r'), 'CartFloorLock/mr_a_lock_plate', 'toe on / under the floor-lock foot plate'), (('hand_l', 'hand_r'), 'CartYoke/mr_a_pushbar', 'palm on the push bar')]
    def cls(b, kk):
        for bs, pc, why in DES:
            if b in bs and kk == pc: return why
    ROWS = []
    for (b, kk), r in sorted(res.items(), key=lambda q: (not q[1]['cross'], q[1]['gap'])):
        why = cls(b, kk); deck = r['gap'] < 0.2 and b in ('foot_l', 'ball_l', 'foot_r', 'ball_r') and SCN[kk]['fixed']
        ROWS.append({'figure': b, 'piece': kk, 'fixedRoom': SCN[kk]['fixed'], 'crossFrames': len(r['cross']), 'firstCrossFrame': r['cross'][0] if r['cross'] else None, 'lastCrossFrame': r['cross'][-1] if r['cross'] else None, 'minGapCm': None if r['gap'] > 1e8 else r3(r['gap']), 'atFrame': r['gapFrame'],
                     'class': ('PENETRATION' if r['cross'] else ('design contact: ' + why if why else ('standing on the deck' if deck else 'clear')))})
    PEN = [r for r in ROWS if r['crossFrames']]; ROOM = [r for r in ROWS if r['fixedRoom'] and r['class'] == 'clear' and r['minGapCm'] is not None]; tp('checks done')
    # ---- what the door station sees: share of each hand and of the right boot not hidden, and how far the body moves on the screen
    eye = np.array(DOOR['eye']); fwd = nz(np.array(DOOR['target']) - eye); rgt = nz(np.cross(fwd, np.array([0, 0, 1.0]))); up = np.cross(rgt, fwd); FOC = 640.0 / math.tan(math.radians(DOOR['hfov'] / 2))
    def proj(p): v = p - eye; return np.array([FOC * (v @ rgt) / (v @ fwd), FOC * (v @ up) / (v @ fwd)])
    VG = {'hand_l': ['hand_l'], 'hand_r': ['hand_r'], 'boot_r': ['foot_r', 'ball_r'], 'boot_l': ['foot_l', 'ball_l'], 'pelvis': ['pelvis'], 'back': ['spine_01', 'spine_02']}; rs = np.random.RandomState(7); VPT = {}
    for gname, bs in VG.items():
        ti = np.concatenate([fbar[b][0] for b in bs if b in fbar]); wb = np.concatenate([fbar[b][1] for b in bs if b in fbar]); sel = rs.choice(len(ti), min(160, len(ti)), replace=False); VPT[gname] = (ti[sel], wb[sel], np.concatenate([FG[b] for b in bs if b in FG]))
    def visible(Vk, n):
        Tk = Vk[TRI]; mov = np.concatenate([sg['T'] @ MN[n][pi_(sg['part'])][:3, :3].T + MN[n][pi_(sg['part'])][:3, 3] for sg in SCN.values() if not sg['fixed']]); out = {}
        for gname, (ti, wb, own) in VPT.items():
            Pp = np.einsum('mw,mwd->md', wb, Tk[ti]); mask = np.ones(len(Tk), bool); mask[own] = False; T = np.concatenate([Tk[mask], mov, OCC]); bl, bh = np.minimum(Pp.min(0), eye), np.maximum(Pp.max(0), eye); T = T[(T.max(1) >= bl).all(1) & (T.min(1) <= bh).all(1)]; hid = np.zeros(len(Pp), bool); E0 = np.repeat(eye[None], len(Pp), 0)
            for c in range(0, len(T), 4000): hid |= seg_hits(E0, Pp, T[c:c + 4000]).any(1)
            xy = np.array([proj(p) for p in Pp]); inside = (np.abs(xy[:, 0]) <= 640) & (np.abs(xy[:, 1]) <= 360); out[gname] = float((~hid & inside).mean())
        return out
    VIS = []
    for n in range(0, NN, 2):
        va, vb = visible(SKA[n], n), visible(SKB[n], n); row = {'frame': n, 'after': {k: r3(v) for k, v in va.items()}, 'before': {k: r3(v) for k, v in vb.items()}}
        for nm, bone in (('pelvis', 'pelvis'), ('chest', 'spine_02'), ('head', 'head')): row[nm + 'ScreenPx'] = {'after': [r1(v) for v in proj(hp(NEW[n][bi(bone)], H[bone]))], 'before': [r1(v) for v in proj(OLDP[bone][n])]}
        VIS.append(row)
        if n % 60 == 0: tp('visible %d' % n)
    def vis_sum(key):
        o = {}
        for gname in VG: v = np.array([r[key][gname] for r in VIS]); o[gname] = {'meanShare': r3(v.mean()), 'maxShare': r3(v.max()), 'framesAbove0.1': int((v > 0.1).sum()), 'of': len(v)}
        return o
    def sway(key, nm): x = np.array([r[nm + 'ScreenPx'][key][0] for r in VIS]); y = np.array([r[nm + 'ScreenPx'][key][1] for r in VIS]); return {'sidewaysRangePx': r1(np.ptp(x)), 'upDownRangePx': r1(np.ptp(y)), 'largestSidewaysChangeIn10FramesPx': r1(np.abs(x[5:] - x[:-5]).max())}
    DOORSEE = {'camera': DOOR, 'image': [1280, 720], 'method': 'share of about 160 surface points of each group reached by a straight line from the eye without meeting the rest of the figure, a moving part or the fixed room between the station and the door; every second frame; geometry only, no pixels',
               'visibleShare': {'before': vis_sum('before'), 'after': vis_sum('after')}, 'bodyOnScreen': {nm: {'before': sway('before', nm), 'after': sway('after', nm)} for nm in ('pelvis', 'chest', 'head')}, 'cmPerPixelAtThePelvis': r3(np.linalg.norm(OLDP['pelvis'][0] - eye) / FOC), 'frames': VIS}
    # ---- summaries
    def rng(f, fr=None): v = [f(m) for m in (MET if fr is None else [MET[k] for k in fr])]; return [r3(min(v)), r3(max(v))]
    onbar = [n for n in range(NN) if MET[n]['arm_l']['onBar']]; wb = {s: [wrist_old(n, s) for n in onbar] for s in 'lr'}
    def wr_rng(rows, key): v = [r[key] for r in rows]; return [r1(min(v)), r1(max(v))]
    WR = {s: {'before': {k: wr_rng(wb[s], k) for k in ('extensionDeg(+ = bent back)', 'sideDeg', 'twistDeg')}, 'after': {k: wr_rng([MET[n]['arm_' + s]['wrist'] for n in onbar], k) for k in ('extensionDeg(+ = bent back)', 'sideDeg', 'twistDeg', 'twistBeforeForearmRollDeg')}} for s in 'lr'}
    hw = {s: np.array([hp(NEW[n][bi('hand_' + s)], H['hand_' + s]) - np.array([U[n], 0, 0]) for n in range(NN)]) for s in 'lr'}; slide = {s: r3(np.ptp(hw[s][onbar], axis=0)[1]) for s in 'lr'}; hwo = {s: np.array([OLDP['hand_' + s][n] - np.array([U[n], 0, 0]) for n in range(NN)]) for s in 'lr'}
    spdmax = lambda P: r1((np.linalg.norm(np.diff(P, axis=0), axis=1) * FPS).max()); newP = {b: np.array([hp(NEW[n][bi(b)], H[b]) for n in range(NN)]) for b in ('pelvis', 'head', 'hand_l', 'hand_r', 'spine_02')}
    keyf = {'push in': push[0] + 10, 'floor lock stepped down': ld[0] + 8, 'parked, hands on': E['hold'] + 2, 'toe lifts the plate': lu[0] + 10, 'foot change': 170, 'pedal pressed, way out': pd2[1] - 2, 'pull out': pull[0] + 10, 'end': NN - 1}
    SUM = {'whatMoved': {'pelvisCm': {'largestMove': r3(max(np.linalg.norm(m['pelvisMovedCm']) for m in MET)), 'sidewaysRange(before, after)': [r3(np.ptp(OLDP['pelvis'][:, 1])), r3(np.ptp(newP['pelvis'][:, 1]))], 'heightRange(before, after)': [r3(np.ptp(OLDP['pelvis'][:, 2])), r3(np.ptp(newP['pelvis'][:, 2]))]},
                         'rollDeg': rng(lambda m: m['rollDeg']), 'yawDeg': rng(lambda m: m['yawDeg']), 'trunkLeanDeg': rng(lambda m: m['trunkLeanDeg']), 'footChange160to180': {'pelvisSidewaysCm': r3(np.ptp(newP['pelvis'][160:181, 1])), 'pelvisHeightCm': r3(np.ptp(newP['pelvis'][160:181, 2])), 'rollDeg': rng(lambda m: m['rollDeg'], range(160, 181)), 'yawDeg': rng(lambda m: m['yawDeg'], range(160, 181)), 'before': 'pelvis, spine, shoulders and arms did not move at all in these frames'}},
           'hands': {'handSlideAlongBarCm(on the bar)': {'before': {s: r3(np.ptp(hwo[s][onbar], axis=0)[1]) for s in 'lr'}, 'after': slide}, 'wristDeg': WR, 'elbowPole': {'scan': POLES, 'chosenOut': PO}, 'forearmRollShare': 0.5,
                     'onBar': {nm: {'frame': n, 'l': MET[n]['arm_l'], 'r': MET[n]['arm_r']} for nm, n in keyf.items() if MET[n]['arm_l']['onBar']}},
           'reach': {'armReach': {s: rng(lambda m, s=s: m['arm_' + s]['reach']) for s in 'lr'}, 'elbowBendDeg': {s: rng(lambda m, s=s: m['arm_' + s]['elbowBendDeg']) for s in 'lr'}, 'legReach': {s: rng(lambda m, s=s: m['leg_' + s]['reach']) for s in 'lr'}, 'kneeBendDeg': {s: rng(lambda m, s=s: m['leg_' + s]['kneeBendDeg']) for s in 'lr'},
                     'ankleDorsiflexDeg(+ = toes up)': {s: rng(lambda m, s=s: m['leg_' + s]['ankleDorsiflexDeg']) for s in 'lr'}, 'ankleSideDeg': {s: rng(lambda m, s=s: m['leg_' + s]['ankleSideDeg']) for s in 'lr'}, 'hipFlexDeg': {s: rng(lambda m, s=s: m['leg_' + s]['hipFlexDeg']) for s in 'lr'},
                     'anyTargetOutOfReachCm': r3(max(max(m['arm_l']['shortCm'], m['arm_r']['shortCm'], m['leg_l']['shortCm'], m['leg_r']['shortCm']) for m in MET))},
           'speedCmPerS': {'pelvisPeak(before, after)': [spdmax(OLDP['pelvis']), spdmax(newP['pelvis'])], 'headPeak(before, after)': [spdmax(OLDP['head']), spdmax(newP['head'])], 'handPeak(before, after)': [max(spdmax(OLDP['hand_l']), spdmax(OLDP['hand_r'])), max(spdmax(newP['hand_l']), spdmax(newP['hand_r']))]},
           'fixed': {'footBonesEqualOld': True, 'mechanismUntouched': True, 'frames': NN},
           'contacts': {'penetrations': PEN, 'ownBodyCrossings': {k: {'frames': len(v), 'first': v[0], 'last': v[-1]} for k, v in selfres.items()}, 'ownBodyPairsChecked': len(SELF), 'handToBar': [r for r in ROWS if r['piece'] == 'CartYoke/mr_a_pushbar' and r['figure'].startswith(('hand', 'lowerarm'))],
                        'bootToPedalAndPlate': [r for r in ROWS if r['figure'] in ('foot_r', 'ball_r') and r['piece'] in ('CartLatch/mh_b_pedal', 'CartFloorLock/mr_a_lock_plate', 'ServiceCart/mr_a_lock_body', 'CartLatch/mh_b_latch')],
                        'toFixedRoom(closest, deck apart)': sorted(ROOM, key=lambda r: r['minGapCm'])[:12], 'closestMovingParts': [r for r in ROWS if not r['crossFrames'] and not r['fixedRoom'] and r['class'] == 'clear'][:16]}}
    jd({'workOrder': 'ZG-TL26-CART-BODY-CONTACT', 'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'native': False, 'fps': FPS, 'frames': NN, 'parameters': PARAM, 'summary': SUM, 'doorStation': {k: v for k, v in DOORSEE.items() if k != 'frames'}, 'pairs': ROWS, 'perFrame': MET,
        'method': 'figure LOD2 skinned with the pose matrices (linear blend, numpy); crossings: triangle edges against triangles, every frame, figure against the 19 moving parts and the fixed room near the station, and listed own-body pairs; gaps: figure surface samples (<= 0.8 cm) against piece samples (<= 0.5 cm), +-0.5 cm, only listed below 6 cm',
        'inputs': {'cycle_retimed.json': sha(os.path.join(RET, 'data', 'cycle_retimed.json')), 'retime SHA256SUMS.txt': sha(os.path.join(RET, 'SHA256SUMS.txt')), 'joint-check.json': sha(os.path.join(CYC, 'data', 'joint-check.json')), 'pieces_roll.npz': sha(NPZ), 'engineer SHA256SUMS.txt': sha(os.path.join(ENG, 'SHA256SUMS.txt'))}}, 'data/contact-report.json')
    jd(DOORSEE, 'data/door-visibility.json')
    common = {'fps': FPS, 'frameCount': NN, 'clock': 'the clock of candidate-cart-operator-retime/data/cycle_retimed.json: frame n at n / fps seconds, same frame numbers', 'base': {'file': 'candidate-cart-operator-retime/data/cycle_retimed.json', 'sha256': sha(os.path.join(RET, 'data', 'cycle_retimed.json'))}, 'bones': NB,
              'bonesUnchanged': ['foot_l', 'ball_l', 'foot_r', 'ball_r'], 'mechanism': 'not in this file and not changed: use mechanism.frames of the base file'}
    jd(dict({'schema': 'tl26-cart-operator-body-delta/1', 'matrix': 'delta[n][j]: rigid 4x4 in the ship frame (UE cm). New skinning matrix of bones[j] at frame n = delta[n][j] @ operator.frames[n][j] of the base file. Identity for the four foot bones', }, **common, delta=np.round(DELTA, 6).tolist()), 'data/body_contact_delta.json', indent=None)
    jd(dict({'schema': 'tl26-cart-operator-body-contact/1', 'matrix': 'frames[n][j]: rigid 4x4 of bones[j] in the ship frame, applied to the bind-pose model (skinning matrix), the same convention as operator.frames of the base file; skeleton (parents, bind matrices) as in the base file', }, **common, frames=np.round(NEW, 6).tolist()), 'data/operator_body_contact.json', indent=None)
    chk = {'footBonesEqualOld': bool(np.array_equal(NEW[:, FEET], ON[:, FEET])), 'deltaTimesOldGivesNew(max abs error)': float(np.abs(np.einsum('njab,njbc->njac', DELTA, ON) - NEW).max()), 'largestStepBetweenFramesCm': {b: r3(np.linalg.norm(np.diff(P, axis=0), axis=1).max()) for b, P in newP.items()}}
    print('BC', json.dumps({'poles': POLES, 'PO': PO, 'moved': SUM['whatMoved'], 'reach': SUM['reach'], 'speed': SUM['speedCmPerS'], 'wrist': WR, 'slide': SUM['hands']['handSlideAlongBarCm(on the bar)'], 'bars': {nm: (v['r']['bar'], v['r']['wrist'], v['r']['reach']) for nm, v in SUM['hands']['onBar'].items()}, 'npen': len(PEN), 'pen': [(r['figure'], r['piece'], r['crossFrames'], r['firstCrossFrame'], r['lastCrossFrame']) for r in PEN[:30]], 'self': SUM['contacts']['ownBodyCrossings'],
                            'hand': [(r['figure'], r['minGapCm'], r['atFrame'], r['class'][:12]) for r in SUM['contacts']['handToBar']], 'boot': [(r['figure'], r['piece'], r['minGapCm'], r['atFrame'], r['class'][:12]) for r in SUM['contacts']['bootToPedalAndPlate']], 'room': [(r['figure'], r['piece'], r['minGapCm'], r['atFrame']) for r in SUM['contacts']['toFixedRoom(closest, deck apart)']],
                            'moving': [(r['figure'], r['piece'], r['minGapCm'], r['atFrame']) for r in SUM['contacts']['closestMovingParts']], 'door': DOORSEE['visibleShare'], 'screen': DOORSEE['bodyOnScreen'], 'cmPerPx': DOORSEE['cmPerPixelAtThePelvis'], 'chk': chk}, default=str), flush=True)

KEYS = [(18, 'push in, pedal held'), (66, 'stepping the floor lock down'), (150, 'toe lifting the floor-lock plate'), (170, 'foot change'), (186, 'pedal pressed, way out'), (210, 'pull out, foot back to the deck')]
CLIP = list(range(0, 82, 3)); SWAP = list(range(160, 182, 3))
def plan():
    C = jl(os.path.join(RET, 'data', 'cycle_retimed.json')); PARTS = C['mechanism']['parts']; MN = C['mechanism']['frames']; det = {'dock': {'select': [{'part': 'SM_TL26_Interior_Crew', 'pieces': ['mh_b_park']}]}}; SH = []
    def shot(name, n, cam, door, note):
        s = {'name': name, 'kind': 'grey', 'eye': cam['eye'], 'target': cam['target'], 'hfov': cam['hfov'], 'tags': [TAG], 'state': {'door_machinery': 't1'}, 'xf': {p: MN[n][i] for i, p in enumerate(PARTS)}, 'tint': ['PV_Operator'], 'exposure': 0.0, 'frame': n, 'note': note}
        if door: s['hide'] = ['PV_Stage']
        else: s['show'] = PARTS + ['PV_Operator', 'PV_Stage', 'dock']
        return s
    order = []                                                                                             # launches in priority order: key frames first (before and after), then the normal-speed clips
    for n, what in KEYS:
        for v in ('a', 'b'): order.append({'variant': v, 'frame': n, 'samples': 24, 'shots': ['d%s%03d' % (v, n)] + (['n%s%03d' % (v, n)] if v == 'a' else []), 'why': 'key frame: ' + what})
    for n in sorted(set(CLIP + SWAP) - {k for k, _ in KEYS}): order.append({'variant': 'a', 'frame': n, 'samples': 16, 'shots': ['da%03d' % n, 'na%03d' % n], 'why': 'clip frame'})
    for o in order:
        for nm in o['shots']: SH.append(shot(nm, o['frame'], DOOR if nm[0] == 'd' else NEAR, nm[0] == 'd', ('door station' if nm[0] == 'd' else 'near side, right of the operator') + (', after' if nm[1] == 'a' else ', before (pose of candidate-cart-operator-retime)') + ', frame %d' % o['frame']))
    jd({'placements': {}, 'details': det, 'follow': {}, 'shots': SH}, 'data/shots.json', indent=None); jd({'cameras': {'door': DOOR, 'near': NEAR}, 'keys': KEYS, 'clip': CLIP, 'footChange': SWAP, 'launches': order}, 'data/render-plan.json'); print('BC_PLAN', len(order), len(SH), flush=True)
def render(tag):
    _, v, n = tag.split(':'); n = int(n); PL = jl(os.path.join(OUT, 'data', 'render-plan.json')); job = next(o for o in PL['launches'] if o['variant'] == v and o['frame'] == n); todo = [nm for nm in job['shots'] if not os.path.exists(os.path.join(OUT, 'door' if nm[0] == 'd' else 'near', nm + '.png'))]
    if not todo: print('BC_SKIP', tag, flush=True); return
    shp = os.path.join(OUT, 'data', 'shots.json'); F = np.load(os.path.join(OUT, 'work', 'figure_frames.npz')); Z = np.load(NPZ, allow_pickle=False); zone0 = str(Z['zone'][np.flatnonzero(Z['part'].astype(str) == 'SM_TL26_ServiceCart')[0]])
    T = F[v][n][F['tri']].astype(float); stage = [np.array([[-405, -520, -0.03], [-405, -60, -0.03], [-150, -60, -0.03], [-150, -520, -0.03]], float), np.array([[-400.4, -520, 0], [-400.4, -520, 230], [-400.4, -60, 230], [-400.4, -60, 0]], float)]
    keep = ~np.char.startswith(Z['part'].astype(str), 'PV_'); idx = np.flatnonzero(keep); n0 = Z['n'].astype(np.int64); off = np.r_[0, np.cumsum(n0)]; base = np.concatenate([Z['pts'][off[f]:off[f + 1]] for f in idx]); tmp = os.path.join(OUT, 'work', 'scene_%s%03d.npz' % (v, n))
    np.savez(tmp, n=np.r_[n0[idx], np.full(len(T), 3), [4, 4]], pts=np.concatenate([base, T.reshape(-1, 3)] + stage), part=np.r_[Z['part'].astype(str)[idx], np.full(len(T), 'PV_Operator'), ['PV_Stage', 'PV_Stage']], piece=np.r_[Z['piece'].astype(str)[idx], np.full(len(T), 'op_body_rnd'), ['op_deck', 'op_wall']],
             zone=np.r_[Z['zone'].astype(str)[idx], np.full(len(T) + 2, zone0)], isNew=np.r_[Z['isNew'][idx], np.zeros(len(T) + 2, bool)])
    argv0 = sys.argv; sys.argv = [argv0[0], '--', P0, tmp, OUT, TAG, 'render:%d:%s' % (int(ARG) if ARG else job['samples'], ','.join(todo)), shp]
    try: exec(compile(open(R4, encoding='utf-8').read(), R4, 'exec'), {'__name__': '__main__', '__file__': R4})
    finally: sys.argv = argv0
    for nm in todo: shutil.copyfile(os.path.join(OUT, 'views', 'raw', 'M1_%s_grey_%s.png' % (nm, TAG)), os.path.join(OUT, 'door' if nm[0] == 'd' else 'near', nm + '.png')); print('BC_FRAME', nm, flush=True)

def load(p):
    im = bpy.data.images.load(p); w, h = im.size; a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); bpy.data.images.remove(im); return a.reshape(h, w, 4)
def save(S, p):
    o = bpy.data.images.new('s', S.shape[1], S.shape[0], alpha=False); o.pixels.foreach_set(np.ascontiguousarray(S, np.float32).ravel()); o.filepath_raw = p; o.file_format = 'PNG'; o.save(); bpy.data.images.remove(o)
def movie(files, path, fps, w, h):
    sc = bpy.context.scene; se = sc.sequence_editor_create(); col = se.strips if hasattr(se, 'strips') else se.sequences
    for st in list(col): col.remove(st)
    for i, f in enumerate(files): st = col.new_image('f%04d' % i, f, 1, i + 1); st.frame_final_duration = 1
    sc.frame_start, sc.frame_end = 1, len(files); sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100; sc.render.fps = fps; sc.render.fps_base = 1.0
    try: sc.render.image_settings.media_type = 'VIDEO'
    except Exception: pass
    sc.render.image_settings.file_format = 'FFMPEG'; sc.render.ffmpeg.format = 'MPEG4'; sc.render.ffmpeg.codec = 'H264'; sc.render.ffmpeg.constant_rate_factor = 'HIGH'; sc.view_settings.view_transform = 'Standard'; sc.render.filepath = path; sc.render.use_file_extension = False; bpy.ops.render.render(animation=True)
def movies():
    mf = os.path.join(OUT, 'work', 'mf'); os.makedirs(mf, exist_ok=True); got = lambda d, nm: os.path.join(OUT, d, nm + '.png'); idx = {}
    def clip(view, frames, name, hold=5):
        fs = [got('door' if view == 'd' else 'near', '%sa%03d' % (view, n)) for n in frames]; fs = [f for f in fs if os.path.exists(f)]
        if len(fs) < 2: return
        seq = [fs[0]] * hold + fs + [fs[-1]] * hold; movie(seq, os.path.join(OUT, name), 10, 1280, 720); idx[name] = {'fps': 10, 'frames': frames, 'shown': len(fs), 'holdAtEachEnd': hold, 'speed': 'normal: every third frame of the 30 fps clock shown at 10 fps'}
    clip('d', CLIP, 'door_push_and_lock_10fps.mp4'); clip('n', CLIP, 'near_push_and_lock_10fps.mp4'); clip('d', SWAP, 'door_foot_change_10fps.mp4'); clip('n', SWAP, 'near_foot_change_10fps.mp4')
    keys = [k for k, _ in KEYS if os.path.exists(got('door', 'da%03d' % k)) and os.path.exists(got('door', 'db%03d' % k))]
    if keys:
        h = lambda p: load(p)[::2, ::2]; A = np.concatenate([h(got('door', 'da%03d' % k)) for k in keys], 1); B = np.concatenate([h(got('door', 'db%03d' % k)) for k in keys], 1); save(np.concatenate([A, B], 0), os.path.join(OUT, 'door_before_after.png'))       # rows are bottom-up: before on top
        idx['door_before_after.png'] = {'topRow': 'before (candidate-cart-operator-retime pose), frames %s' % keys, 'bottomRow': 'after, same frames', 'camera': DOOR}
        seq = []
        for k in keys: seq += [got('door', 'db%03d' % k)] * 8 + [got('door', 'da%03d' % k)] * 8
        movie(seq, os.path.join(OUT, 'door_before_after_toggle.mp4'), 10, 1280, 720); idx['door_before_after_toggle.mp4'] = {'fps': 10, 'what': 'each key frame shown 0.8 s before, then 0.8 s after, same camera', 'frames': keys}
    nk = [k for k, _ in KEYS if os.path.exists(got('near', 'na%03d' % k))]
    if nk: save(np.concatenate([load(got('near', 'na%03d' % k))[::2, ::2] for k in nk], 1), os.path.join(OUT, 'near_keys.png')); idx['near_keys.png'] = {'frames': nk, 'camera': NEAR}
    jd(idx, 'data/media-index.json'); print('BC_MOVIES', json.dumps(sorted(idx)), flush=True)

if MODE == 'geometry': geometry()
elif MODE == 'plan': plan()
elif MODE == 'movies': movies()
elif MODE.startswith('f:'): render(MODE)
print('BC_DONE', MODE, flush=True)
