# -*- coding: utf-8 -*-
# TL26 机务舱检修车: 轮机员检修表演 —— 时钟、手轨、全身反解 (Claude, ZG-TL26-CART-SERVICE-CREW-PERFORMANCE.1; rework R2: ZG-TL26-CART-SERVICE-CREW-PERFORMANCE-R2.1)
#   <blender python> -B cp_perf.py <ART-SHIP-TL26-survey-v1 dir> [fix|asbuilt]   -> work/perf_<variant>.npz (bone matrices, clock, per-frame measures), printed summary
# Author-side geometry with numpy; not a client run. Reads the frozen packages only.
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cp_core import *
from cp_grips import setup, hand_M, HOLD, M1, LID, LATCH, PLUG, GRIP
from cp_tune import placement, CASES
QKEY = 'q(roll, pitch, yaw deg; hand anchor shift along, to palm, to thumb cm; world shift cm)'
MID = 219; NF = 2 * MID + 1                                                               # performance frames 0..438 at 30 fps; frame p and frame 438 - p show the same mechanism state
SEG = [('stand', 0, 8), ('step in: left foot', 8, 24), ('step in: right foot', 24, 40), ('lean over the bar, hands up', 40, 62), ('right fingertips to the wing', 62, 68), ('unlock: push the wing a quarter turn', 68, 80), ('left fingertips to the wing end', 80, 90), ('lift the lid by the wing end', 90, 104),
       ('right fingertips under the lip of the lid (both hands on)', 104, 115), ('right hand pushes the lid over to its stop', 115, 125), ('left fingertips to the open lid (both hands on)', 125, 138), ('right hand to the grip', 138, 147), ('tip the grip upright', 147, 156), ('right hand takes the grip', 156, 170),
       ('pull the plug', 170, 188), ('turn it over to the eye', 188, 203), ('hold: look', 203, 219)]
def mech_first(p):
    for a, b, m0, run in ((0, 62, 0, 0), (62, 80, 0, 1), (80, 90, 18, 0), (90, 104, 18, 1), (104, 115, M1, 0), (115, 125, M1, 1), (125, 138, 42, 0), (138, 156, 42, 1), (156, 170, 60, 0), (170, 210, 60, 1), (210, 220, 100, 0)):
        if a <= p <= b: return m0 + (p - a) * run
def mech_of(p): return mech_first(p) if p <= MID else 200 - mech_first(2 * MID - p)
def shift(M, d): X = M.copy(); X[:3, 3] += np.array(d, float); return X
def lerpM(A, B, u, arc=0.0, c=None):
    # blend of two bone matrices about the point c of the bone (its head): the point goes straight (plus an arc upward), the bone turns evenly
    if u <= 0 and arc == 0: return A.copy()
    if u >= 1 and arc == 0: return B.copy()
    c = np.zeros(3) if c is None else c; X = np.eye(4); X[:3, :3] = slerp(A[:3, :3], B[:3, :3], u); pos = hp(A, c) * (1 - u) + hp(B, c) * u + np.array([0, 0, arc * math.sin(math.pi * u)]); X[:3, 3] = pos - X[:3, :3] @ c; return X

def solve(art, var):
    out, rig, sc, HS = setup(art, var); NB = rig.NB; bi = rig.bi; H = rig.H
    Qt = {nm: jl(os.path.join(out, 'work', 'tune_%s_%s.json' % (var, nm))) for nm in ('unlock', 'liftpush', 'carry', 'steady', 'raise', 'pull', 'fold', 'lock')}; PL = {nm: placement(rig, sc, nm, Qt[nm][QKEY], HS)[1] for nm in Qt}
    BC = jl(os.path.join(art, 'candidate-cart-operator-body-contact', 'data', 'operator_body_contact.json')); RT = jl(os.path.join(art, 'candidate-cart-operator-retime', 'data', 'cycle_retimed.json')); assert BC['bones'] == NB
    ON = np.array(BC['frames'], float); H0 = ON[HOLD]; same = bool(np.array_equal(np.array(RT['operator']['frames'][HOLD], float), H0)); still = [n for n in range(len(ON)) if np.array_equal(ON[n], H0)]
    pos0 = {b: hp(H0[bi(b)], H[b]) for b in NB}; home = {k: H0[bi('hand_' + k)] for k in 'lr'}
    # ---------------- R2: where the left hand goes while the right hand locks: palm on top of the discharge elbow of the pump, 10 cm left of the box and 20 cm above the lid (let down until 0.03 cm above the first piece it meets).
    # Tried first and dropped: the push bar (wrist behind the shoulder, the elbow swings back round it at 378 cm/s) and the front bar of the pump frame (wrist bent back 54 deg, and the way out crosses the push bar).
    REST = hand_M(rig, 'l', (-0.80, -0.50, -0.33), (-0.30, -0.14, -0.94), (10.0, 0.0, 0.0), (-385.0, -262.0, 114.0)); Pl_ = HS['l'][0]
    for _ in range(80):
        Pw_ = hp(REST, Pl_); ix_ = sc.near(0, Pw_.min(0) - 3, Pw_.max(0) + 3); D_ = sc.sd(Pw_, 0, ix_); g_ = float(D_.min())
        if abs(g_ - 0.03) < 0.003: break
        REST[2, 3] -= (g_ - 0.03) * 0.9
    REST_ON = sc.boxes[ix_[int(np.argmin(D_.min(0)))]]['piece']; print('REST on', REST_ON, 'gap', r3(g_), 'wrist', [r1(v) for v in hp(REST, H['hand_l'])], 'tip', [r1(v) for v in hp(REST, rig.TL['hand_l'])], flush=True)
    # ---------------- hand tracks of one half. opening: unlock / raise; closing (played backward): lock / fold
    RETIME = {'r': [(138, 147), (156, 170)], 'l': []}
    def half(closing):
        A = PL['lock' if closing else 'unlock']; Rz_ = PL['fold' if closing else 'raise']; pre = lambda M, d=7.0: shift(M, -d * (M[:3, :3] @ rig.HA['r'][0]) + np.array([0, 0, 1.0])); preL = lambda M, d=7.0: shift(M, -d * (M[:3, :3] @ rig.HA['l'][0]) + np.array([0, 0, 1.0]))          # drawn back along the line of the hand
        # R2: the open lid goes over with its top face leading, toward the left fingers on the wing end. R1 took them away in one frame (7 cm, 212 cm/s). Now the right hand is under the lip from 109 (R1: 111), the left hand is off by 113 and clear by 116, before the lid moves at 115.
        def turned(M, roll=0.0, yaw=0.0, k_='r'):                                                # a station turned about the line of the hand (roll) or about the palm normal (yaw), wrist joint kept
            Q_ = M[:3, :3]; c_ = hp(M, H['hand_' + k_]); Q_ = Rot(Q_ @ rig.HA[k_][0], roll) @ Rot(Q_ @ rig.HA[k_][1], yaw) @ Q_; return M4(Q_, c_ - Q_ @ H['hand_' + k_])
        MIDL = turned(lerpM(preL(PL['liftpush'](M1), 7.0), preL(PL['steady'](42), 7.0), 0.5, 0.0, H['hand_l']), yaw=-32.0, k_='l')                # half way from the wing end to the left end of the lid, turned 32 deg toward the forearm
        if closing:
            # R2. Time runs backward in this list (performance frame = 438 - q). The left hand lets the lid down by the wing end (q 115..90), lifts off and goes to rest on the push bar (leaves the wing at frame 348, on the bar by q 76 = frame 362)
            # before the right hand comes in from its waiting place on the right (q 86..80 = frames 352..358), pushes the wing round from the side (q 80..68) and draws back along its own line.
            WAIT = shift(pre(A(18), 8.0), (2.0, -8.0, 5.0))
            R = [(56, shift(pre(A(6), 10.0), (3.0, -4.0, 8.0)), 0), (62, pre(A(6), 6.0), 0), (68, A(6), 0), ('c', 68, 80, A), (86, WAIT, 0), (98, WAIT, 0), (102, pre(PL['carry'](M1), 8.0), 2.0), (109, PL['carry'](M1), 0), ('c', 109, 138, PL['carry']),
                 (142, pre(PL['carry'](42), 6.0), 0), (145, turned(pre(Rz_(51), 5.0), roll=-10.0), 0), (147, Rz_(51), 0), ('c', 147, 156, Rz_), (160, turned(pre(Rz_(60), 6.0), roll=0.0 if closing else -8.0), 0), (164, shift(PL['pull'](60), (0.0, -5.0, 8.0)), 0), (167, shift(PL['pull'](60), (0.0, -5.0, 0.0)), 0), (170, PL['pull'](60), 0), ('c', 170, MID, PL['pull'])]
            L = [(58, shift(REST, (8.0, 2.0, 9.0)), 0), (64, REST, 0), ('c', 64, 75, lambda m_: REST), (79, shift(REST, (3.0, 0.0, 6.0)), 0), (88, shift(preL(PL['liftpush'](18), 4.0), (0.0, 1.0, 2.0)), 5.0), (90, PL['liftpush'](18), 0), ('c', 90, 113, PL['liftpush']), (116, preL(PL['liftpush'](M1), 7.0), 0), (121, preL(PL['liftpush'](M1), 7.0), 0), (124.5, MIDL, 0), (128, preL(PL['steady'](42), 7.0), 0),
                 (134, PL['steady'](42), 0), ('c', 134, MID, PL['steady'])]
        else:
            R = [(56, shift(A(6), (5.0, 0.0, 14.0)), 0), (62, shift(A(6), (-0.6, 0.0, 7.0)), 0), (68, A(6), 0), ('c', 68, 80, A), (86, pre(A(18), 9.0), 0), (102, pre(PL['carry'](M1), 8.0), 2.0), (109, PL['carry'](M1), 0), ('c', 109, 138, PL['carry']),
                 (142, pre(PL['carry'](42), 6.0), 0), (145, shift(pre(Rz_(51), 5.0), (0.0, -2.5, 1.5)), 0), (147, Rz_(51), 0), ('c', 147, 156, Rz_), (160, turned(pre(Rz_(60), 6.0), roll=0.0 if closing else -8.0), 0), (164, shift(PL['pull'](60), (0.0, -5.0, 8.0)), 0), (167, shift(PL['pull'](60), (0.0, -5.0, 0.0)), 0), (170, PL['pull'](60), 0), ('c', 170, MID, PL['pull'])]
            L = [(58, shift(preL(PL['liftpush'](18), 14.0), (0.0, 5.0, 3.0)), 0), (84, preL(PL['liftpush'](18)), 0), (90, PL['liftpush'](18), 0), ('c', 90, 113, PL['liftpush']), (116, preL(PL['liftpush'](M1), 7.0), 0), (121, preL(PL['liftpush'](M1), 7.0), 0), (124.5, MIDL, 0), (128, preL(PL['steady'](42), 7.0), 0),
                 (134, PL['steady'](42), 0), ('c', 134, MID, PL['steady'])]
        tr = {}
        for k, S in (('r', R), ('l', L)):
            T = np.zeros((MID + 1, 4, 4)); on = np.zeros(MID + 1, int); pts = []
            for s in S:                                                                     # R2: every contact run is a station at both of its ends (R1 blended past the end of a run from its first pose: a small jump on leaving each contact)
                if s[0] == 'c': pts += [(e, s[3](mech_first(e)), 0) for e in (s[1], s[2]) if not any(x[0] == e for x in pts)]
                else: pts.append(s)
            for (pa, Ma, _), (pb, Mb, arc) in zip(pts[:-1], pts[1:]):
                for p in range(int(math.ceil(pa)), int(math.floor(pb)) + 1): T[p] = lerpM(Ma, Mb, ease((p - pa) / max(pb - pa, 1)), arc, H['hand_' + k])
            for s in S:
                if s[0] == 'c':
                    for p in range(s[1], s[2] + 1): T[p] = s[3](mech_first(p)); on[p] = 1
            for a_, b_ in (RETIME[k]):                                                            # R2: one even run along the same path between two contacts instead of a stop at every station (no part moves in these spans)
                fr = list(range(a_, b_ + 1)); W_ = np.array([hp(T[p], H['hand_' + k]) for p in fr]); s_ = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(W_, axis=0), axis=1))]; T0 = T[a_:b_ + 1].copy()
                for i_, p in enumerate(fr):
                    want = s_[-1] * ease(i_ / float(len(fr) - 1)); j_ = int(np.clip(np.searchsorted(s_, want) - 1, 0, len(fr) - 2)); u_ = (want - s_[j_]) / max(s_[j_ + 1] - s_[j_], 1e-9); T[p] = lerpM(T0[j_], T0[j_ + 1], float(np.clip(u_, 0, 1)), 0.0, H['hand_' + k])
            on[:pts[0][0]] = -1; tr[k] = (T, on, pts[0][0])
        return tr
    op, cl = half(False), half(True); HT = {k: np.concatenate([op[k][0], cl[k][0][::-1][1:]]) for k in 'lr'}; ONC = {k: np.concatenate([op[k][1], cl[k][1][::-1][1:]]) for k in 'lr'}; MECH = np.array([mech_of(p) for p in range(NF)]); READY = {k: op[k][2] for k in 'lr'}
    SOFT = {k: np.array([0.6 * ease(float(np.clip((READY[k] - min(p, NF - 1 - p)) / 8.0, 0, 1))) for p in range(NF)]) for k in 'lr'}      # while the hands come up from the sides (and go back) the hand eases toward the line of the forearm, up to 0.6 of the way; the placed pose from the first station above the box on
    # ---------------- body keys (first half), mirrored in time
    TWIST = 20.0; CLAV = (20.0, 12.0)                                                         # (left collar bone drawn forward against the turn, so the left hand keeps the lid without a straight arm; right collar bone forward with it)
    # R2: upper trunk turned, right shoulder forward, while the plug is turned over and shown: takes the supination of the right forearm inside 90 deg
    def kf(keys, p):
        for (a, va), (b, vb) in zip(keys[:-1], keys[1:]):
            if a <= p <= b: return va + (vb - va) * ease((p - a) / max(b - a, 1e-9))
        return keys[-1][1] if p > keys[-1][0] else keys[0][1]
    PX0, PY0, PZ0 = pos0['pelvis']; FOOT = {'l': (np.array([-39.0, -15.0]), 8, 24), 'r': (np.array([-35.0, -17.0]), 24, 40)}
    KEY = {'px': [(0, PX0), (8, PX0), (24, PX0 - 18.0), (40, PX0 - 33.0), (62, PX0 - 32.0), (MID, PX0 - 32.0)], 'py': [(0, PY0), (8, PY0), (16, PY0 - 5.0), (24, PY0 - 6.0), (32, PY0 - 9.0), (40, -282.0), (MID, -282.0)], 'pz': [(0, 92.5), (40, 92.5), (62, 89.0), (MID, 89.0)],
           'beta': [(0, 2.0), (36, 4.0), (62, 44.0), (MID, 44.0)], 'twist': [(0, 0.0), (180, 0.0), (198, TWIST), (MID, TWIST)], 'look': [(0, 0.0), (40, 6.0), (62, 26.0), (188, 26.0), (203, 20.0), (MID, 20.0)], 'yaw': [(0, 0.0), (16, 5.0), (24, 0.0), (32, -5.0), (40, 0.0), (MID, 0.0)]}
    AR = np.linspace(0, 2 * math.pi, 24, endpoint=False)
    def frame_pose(p, pole=None, hard=False):
        q = p if p <= MID else 2 * MID - p; beta, look, yaw, tw = kf(KEY['beta'], q), kf(KEY['look'], q), kf(KEY['yaw'], q), kf(KEY['twist'], q); px, py, pz = kf(KEY['px'], q), kf(KEY['py'], q), kf(KEY['pz'], q)
        Q = {'root': G, 'pelvis': body(yaw, 0, 0, 0.3 * beta), 'spine_01': body(0.5 * yaw + 0.4 * tw, 0, 0, 0.65 * beta), 'spine_02': body(0.1 * yaw + tw, 0, 0, beta), 'neck_01': body(0, 0, 0, 0.5 * beta + 6 + 0.4 * look), 'head': body(0, 0, 0, 0.5 * beta + 14 + look)}; Q['clavicle_l'] = body(0.1 * yaw + tw - CLAV[0] * tw / TWIST, 0, 0, beta); Q['clavicle_r'] = body(0.1 * yaw + tw + CLAV[1] * tw / TWIST, 0, 0, beta)
        FM = {}
        for k in 'lr':
            d, a, b = FOOT[k]; u = float(np.clip((q - a) / (b - a), 0, 1)); o = np.array([d[0] * ease(u), d[1] * ease(u), 3.0 * math.sin(math.pi * u)])
            for bn in ('foot_' + k, 'ball_' + k): FM[bn] = shift(H0[bi(bn)], o); Q[bn] = FM[bn][:3, :3]
        ank = {k: hp(FM['foot_' + k], H['foot_' + k]) for k in 'lr'}
        while True:
            P = {'pelvis': np.array([px, py, pz])}
            for b in ('spine_01', 'spine_02', 'neck_01', 'head', 'clavicle_l', 'clavicle_r', 'thigh_l', 'thigh_r'): P[b] = P[rig.PAR[b]] + Q[rig.PAR[b]] @ (H[b] - H[rig.PAR[b]])
            if max(np.linalg.norm(ank['l'] - P['thigh_l']), np.linalg.norm(ank['r'] - P['thigh_r'])) <= 0.985 * sum(rig.LL) or pz < 60: break
            pz -= 0.25
        P['root'] = np.array([px, py, 0.0]); m = {'pelvis': [px, py, pz], 'beta': beta}
        for k, pl in (('l', np.array([-1, 0.12, 0.1])), ('r', np.array([-1, -0.12, 0.1]))):
            q1, q2, knee, ratio, short, bend = rig.two_bone(P['thigh_' + k], ank[k], rig.LL[0], rig.LL[1], pl, 'thigh_' + k, 'calf_' + k, np.array([-1.0, 0, 0])); Q['thigh_' + k], Q['calf_' + k] = q1, q2; P['calf_' + k] = knee; m['knee_' + k] = bend; m['leg_' + k] = ratio
        cand = {}
        for k in 'lr':
            sh = P['clavicle_' + k] + Q['clavicle_' + k] @ (H['upperarm_' + k] - H['clavicle_' + k]); Mh = HT[k][p]
            if q < READY[k]:
                o_ = 1.0 if k == 'l' else -1.0; Qh0 = rig.hand_q(k, (0, 0, -1.0), (0, -o_, 0.0)); Mg = M4(Qh0, sh + np.array([-3.0, 5.0 * o_, -sum(rig.LA) + 1.5]) - Qh0 @ H['hand_' + k]); Mr = HT[k][READY[k] if p <= MID else NF - 1 - READY[k]]; Mv = shift(Mr, np.array([-338.0, sh[1] + 3.0 * o_, 117.0]) - hp(Mr, H['hand_' + k])); Mv[:3, :3] = rig.hand_q(k, (-0.7, 0.0, -0.7), (0.0, -0.5 * o_, -0.85)); Mv[:3, 3] = np.array([-338.0, sh[1] + 3.0 * o_, 117.0]) - Mv[:3, :3] @ H['hand_' + k]
                Mh = Mg if q <= 28 else (lerpM(Mg, Mv, ease((q - 28) / 16.0), 0.0, H['hand_' + k]) if q <= 44 else lerpM(Mv, Mr, ease((q - 44) / (READY[k] - 44)), 7.0, H['hand_' + k]))      # up on the operator side of the push bar first, then over it
            Qh = Mh[:3, :3]; wr = hp(Mh, H['hand_' + k]); u = nz(wr - sh); e1 = np.cross(u, [0, 0, 1.0]); e1 = nz(e1 if np.linalg.norm(e1) > 0.05 else np.cross(u, [1.0, 0, 0])); e2 = np.cross(u, e1); rows = []
            pv0 = np.array([0.3, 0.4 * (1.0 if k == 'l' else -1.0), -1.0]); wq = ease(float(np.clip((q - 44) / 16.0, 0, 1)))                # the elbow of the parent pose until the stance is taken, then the searched one
            for a in (AR if pole is None else [None]):
                pv = (math.cos(a) * e1 + math.sin(a) * e2) if pole is None else (nz(pole[k]) if hard else nz(pv0) * (1 - wq) + nz(pole[k]) * wq)
                w = rig.arm(k, sh, Mh, pv)
                if pole is not None and not hard and SOFT[k][p] > 0: Qs = slerp(Mh[:3, :3], w['q2'], SOFT[k][p]); w = rig.arm(k, sh, M4(Qs, wr - Qs @ H['hand_' + k]), pv); w['hard'] = Mh
                w['share'] = 0.6 * wq; rows.append(w)
            cand[k] = rows
        return Q, P, FM, cand, m
    LIMC = {x: (v[0] + 3.0, v[1] - 3.0) for x, v in rig.LIM.items()}                          # R2: the elbow is searched against the limits drawn in by 3 deg
    def arm_cost(c, k, mch):
        out_ = 1.0 if k == 'l' else -1.0; e = c['elbow']; cost = rig.wrist_cost(c) + 40.0 * rig.wrist_cost(c, LIMC) + 0.004 * (c['ext'] ** 2 + c['side'] ** 2 + c['pron'] ** 2)
        cost += 4.0 * max(0.0, (e[1] - c['sh'][1]) * -out_ + 2.0) ** 2 + 0.6 * max(0.0, e[2] - c['sh'][2] + 4.0) ** 2                       # elbow not across the body, not above the shoulder
        S = np.concatenate([e[None] + np.outer(np.linspace(0.15, 0.85, 5), c['wr'] - e), c['sh'][None] + np.outer(np.linspace(0.3, 1.0, 4), e - c['sh'])]); idx = sc.near(mch, S.min(0) - 6, S.max(0) + 6)
        if idx: cost += 400.0 * max(0.0, 4.6 - sc.sd(S, mch, idx).min()) ** 2
        return cost
    # pole of each elbow: least cost every 3rd frame, then smoothed in time
    POLE = {k: np.zeros((NF, 3)) for k in 'lr'}; ks = list(range(NF))
    CST = {k: np.zeros((NF, len(AR))) for k in 'lr'}; PV = {k: np.zeros((NF, len(AR), 3)) for k in 'lr'}
    for p in ks:
        _, _, _, cand, _ = frame_pose(p)
        for k in 'lr': CST[k][p] = [arm_cost(c, k, MECH[p]) for c in cand[k]]; PV[k][p] = [nz(c['pole']) for c in cand[k]]
    for k in 'lr':                                                                            # least total cost over the whole performance with a price on the elbow swinging round between frames (dynamic programme)
        acc = CST[k][0].copy(); back = np.zeros((NF, len(AR)), int)
        for p in range(1, NF):
            tr = acc[:, None] + 15.0 * ((PV[k][p - 1][:, None, :] - PV[k][p][None, :, :]) ** 2).sum(-1); back[p] = tr.argmin(0); acc = tr.min(0) + CST[k][p]
        a = int(acc.argmin())
        for p in range(NF - 1, -1, -1): POLE[k][p] = PV[k][p, a]; a = int(back[p, a])
    for p in range(NF):                                                                       # R2: the chosen elbow is then moved within +-10 deg of swivel to the least cost of its own frame (the 24 directions of the search are 15 deg apart)
        _, _, _, cand0, _ = frame_pose(p, {k: POLE[k][p] for k in 'lr'}, hard=True)
        for k in 'lr':
            c0 = cand0[k][0]; u_ = nz(c0['wr'] - c0['sh']); best_ = (arm_cost(c0, k, MECH[p]), POLE[k][p])
            for d_ in (-10.0, -7.5, -5.0, -2.5, 2.5, 5.0, 7.5, 10.0):
                pv_ = Rot(u_, d_) @ POLE[k][p]; c_ = rig.arm(k, c0['sh'], c0['Mh'], pv_); v_ = arm_cost(c_, k, MECH[p])
                if v_ < best_[0] - 1e-6: best_ = (v_, pv_)
            POLE[k][p] = best_[1]
    for k in 'lr':
        for a, b in zip(ks[:-1], ks[1:]):
            for p in range(a + 1, b): POLE[k][p] = POLE[k][a] + (POLE[k][b] - POLE[k][a]) * (p - a) / (b - a)
        for _ in range(4): POLE[k] = np.apply_along_axis(lambda v: np.convolve(np.r_[v[0], v[0], v, v[-1], v[-1]], [1 / 16, 4 / 16, 6 / 16, 4 / 16, 1 / 16], 'valid'), 0, POLE[k])
    # R2: in travel (no contact) the hand eases toward the line of the forearm as far as it takes to bring side bend and extension inside the band below; nothing is eased within a frame of a contact, full easing from 5 frames off
    BAND = {'side': (-17.0, 31.0), 'ext': (-68.0, 63.0)}; inb = lambda w_: all(BAND[x][0] <= w_[x] <= BAND[x][1] for x in BAND); NEEDS = {k: np.zeros(NF) for k in 'lr'}
    for p in range(NF):
        _, _, _, cand, _ = frame_pose(p, {k: POLE[k][p] for k in 'lr'})
        for k in 'lr':
            c = cand[k][0]
            if ONC[k][p] == 1 or inb(c): continue
            Mh0 = c.get('hard', c['Mh'])
            for s_ in np.arange(SOFT[k][p] + 0.05, 1.001, 0.05):
                Qs = slerp(Mh0[:3, :3], c['q2'], float(min(s_, 1.0))); w_ = rig.arm(k, c['sh'], M4(Qs, c['wr'] - Qs @ H['hand_' + k]), c['pole'])
                if inb(w_): break
            NEEDS[k][p] = float(min(s_, 1.0))
    SOFT0 = {k: SOFT[k].copy() for k in 'lr'}
    for k in 'lr':
        con = np.flatnonzero(ONC[k] == 1); dist = np.array([np.abs(con - p).min() if len(con) else 99 for p in range(NF)]); gate = np.clip((dist - 1) / 4.0, 0, 1); v = np.array([NEEDS[k][max(0, p - 3):p + 4].max() for p in range(NF)])
        for _ in range(2): v = np.convolve(np.r_[v[0], v[0], v, v[-1], v[-1]], [1 / 16, 4 / 16, 6 / 16, 4 / 16, 1 / 16], 'valid')
        SOFT[k] = np.maximum(SOFT0[k], np.minimum(v, 1.0) * gate)
    # the eased hand must stay 0.5 cm off every part and 1.5 cm off the other hand: where it would not, it is eased less (down to what R1 had)
    ALLOW = {k: np.ones(NF) for k in 'lr'}; Ps = {k: HS[k][0][::3] for k in 'lr'}
    for p in range(NF):
        if all(SOFT[k][p] <= SOFT0[k][p] + 1e-9 for k in 'lr'): continue
        _, _, _, cand, _ = frame_pose(p, {k: POLE[k][p] for k in 'lr'}); mch = int(MECH[p])
        for k in 'lr':
            if SOFT[k][p] <= SOFT0[k][p] + 1e-9: continue
            c = cand[k][0]; Mh0 = c.get('hard', c['Mh']); o = 'l' if k == 'r' else 'r'; Po = hp(cand[o][0]['Mh'], Ps[o][::2]); s_ = SOFT[k][p]
            while True:
                Qs = slerp(Mh0[:3, :3], c['q2'], float(s_)); Pw = hp(M4(Qs, c['wr'] - Qs @ H['hand_' + k]), Ps[k]); idx = sc.near(mch, Pw.min(0) - 1, Pw.max(0) + 1); g_ = float(sc.sd(Pw, mch, idx).min()) if idx else 9.0; h_ = float(np.sqrt(((Pw[::2, None] - Po[None]) ** 2).sum(-1)).min())
                if (g_ >= 0.5 and h_ >= 1.5) or s_ <= SOFT0[k][p] + 1e-9: break
                s_ = max(SOFT0[k][p], s_ - 0.05)
            ALLOW[k][p] = s_
    for k in 'lr':
        a_ = np.array([ALLOW[k][max(0, p - 2):p + 3].min() for p in range(NF)]); v = np.minimum(SOFT[k], a_); v = np.convolve(np.r_[v[0], v, v[-1]], [0.25, 0.5, 0.25], 'valid'); SOFT[k] = np.maximum(SOFT0[k], np.minimum(v, ALLOW[k]))
        print('EASE', k, 'frames wanting ease', int((NEEDS[k] > 0).sum()), 'held back by a part or the other hand', [int(x) for x in np.flatnonzero(ALLOW[k] < 1.0)[:80]], flush=True)
    DM = np.zeros((NF, len(NB), 4, 4)); MEAS = []
    for p in range(NF):
        Q, P, FM, cand, m = frame_pose(p, {k: POLE[k][p] for k in 'lr'})
        for k in 'lr':
            c = cand[k][0]; HT[k][p] = c['Mh']; Qh = c['Mh'][:3, :3]; q2 = c['q2'] @ Rot(rig.a0['lowerarm_' + k], c['share'] * c['twist']); Q['upperarm_' + k], Q['lowerarm_' + k], Q['hand_' + k] = c['q1'], q2, Qh; P['upperarm_' + k], P['lowerarm_' + k], P['hand_' + k] = c['sh'], c['elbow'], c['wr']
            m['arm_' + k] = {'reach': c['reach'], 'short': c['short'], 'elbow': c['bend'], 'ext': c['ext'], 'side': c['side'], 'pron': c['pron'], 'elbowPos': c['elbow'].tolist(), 'shoulder': c['sh'].tolist()}
        for b in NB:
            if b in FM: DM[p, bi(b)] = FM[b]
            elif b.startswith('hand_'): DM[p, bi(b)] = HT[b[-1]][p]
            else: DM[p, bi(b)] = M4(Q[b], P[b] - Q[b] @ H[b])
        MEAS.append(m)
    # the first and last 8 frames are blended into the parent pose so that frames 0 and 438 are the parent frame itself, value for value
    dev0 = float(np.abs(DM[0] - H0).max()); print('DEV0', {b: r3(np.abs(DM[0, bi(b)] - H0[bi(b)]).max()) for b in NB if np.abs(DM[0, bi(b)] - H0[bi(b)]).max() > 0.01}, flush=True)
    for p in list(range(0, 9)) + list(range(NF - 9, NF)):
        u = ease(min(p, NF - 1 - p) / 8.0)
        for j in range(len(NB)): DM[p, j] = lerpM(H0[j], DM[p, j], u, 0.0, H[NB[j]])
    bad = np.argwhere(~np.isfinite(DM).all(axis=(2, 3))); print('NAN', [(int(a), NB[int(b)]) for a, b in bad[:12]], len(bad), 'd0', float(np.abs(DM[0] - H0).max()), [NB[j] for j in range(len(NB)) if not np.array_equal(DM[0, j], H0[j])], flush=True)
    assert np.array_equal(DM[0], H0) and np.array_equal(DM[-1], H0)
    np.savez_compressed(os.path.join(out, 'work', 'perf_%s.npz' % var), restOn=np.array(REST_ON), DM=DM, MECH=MECH, onL=ONC['l'], onR=ONC['r'], HL=HT['l'], HR=HT['r'], meas=np.array(json.dumps(MEAS, default=float)), info=np.array(json.dumps({'holdFrame': HOLD, 'parentStillFrames': still, 'retimeEqualsBodyContactAtHold': same, 'solverVsParentAtFrame0MaxAbs': dev0, 'tune': {k: v[QKEY] for k, v in Qt.items()}})))
    W = lambda k, f: [r1(f([abs(m['arm_' + k][x]) for m in MEAS])) for x in ('ext', 'side', 'pron')]
    print('PERF', var, 'frames', NF, 'still', still[:3], still[-1], 'same', same, 'dev0', r3(dev0), 'reach max', {k: r3(max(m['arm_' + k]['reach'] for m in MEAS)) for k in 'lr'}, 'short', {k: r3(max(m['arm_' + k]['short'] for m in MEAS)) for k in 'lr'}, 'wrist max |ext| |side| |pron|', {k: W(k, max) for k in 'lr'}, 'knee', r1(max(m['knee_l'] for m in MEAS)), 'leg', r3(max(max(m['leg_l'], m['leg_r']) for m in MEAS)), flush=True)
    for p in (20, 62, 68, 80, 90, 104, 115, 125, 138, 147, 156, 170, 188, 203, 219): print(' p', p, 'mech', MECH[p], {k: [r1(MEAS[p]['arm_' + k][x]) for x in ('reach', 'elbow', 'ext', 'side', 'pron')] for k in 'lr'}, flush=True)
if __name__ == '__main__': solve(os.path.abspath(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else 'fix')
