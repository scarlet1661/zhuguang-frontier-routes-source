# -*- coding: utf-8 -*-
# TL26 机务舱检修车: 轮机员检修表演 —— 骨架、零件盒、手位与反解 (Claude, ZG-TL26-CART-SERVICE-CREW-PERFORMANCE.1)
# Read only: engineer rig dump (ART-GP-006 staging-p1-r3, LOD0), candidate-cart-relay-exchange (201 mechanism frames, pieces),
# candidate-cart-operator-retime / candidate-cart-operator-body-contact (238-frame parent clock). Nothing here writes outside the package.
import os, json, math
import numpy as np
jl = lambda p: json.load(open(p, encoding='utf-8'))
nz = lambda v: v / np.linalg.norm(v); ease = lambda u: u * u * (3.0 - 2.0 * u); r3 = lambda v: round(float(v), 3) + 0.0; r1 = lambda v: round(float(v), 1) + 0.0
def Rx(d): t = math.radians(d); c, s = math.cos(t), math.sin(t); return np.array([[1.0, 0, 0], [0, c, -s], [0, s, c]])
def Ry(d): t = math.radians(d); c, s = math.cos(t), math.sin(t); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def Rz(d): t = math.radians(d); c, s = math.cos(t), math.sin(t); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])
def Rot(a, d): a = nz(a); t = math.radians(d); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K
G = np.diag([-1.0, -1.0, 1.0]); down = lambda d: Ry(-d) @ G
def body(yaw, roll, lean, pitch): return Rz(-yaw) @ Rx(-roll + lean) @ down(pitch)
def frame(d, h): x = nz(d); y = nz(h - (h @ x) * x); return np.stack([x, y, np.cross(x, y)], 1)
def M4(R, t): M = np.eye(4); M[:3, :3] = R; M[:3, 3] = t; return M
def inv4(M): R = M[:3, :3].T; return M4(R, -R @ M[:3, 3])
hp = lambda M, p: p @ M[:3, :3].T + M[:3, 3]
def twist_deg(R, a):
    w = math.sqrt(max(0.0, 1 + R[0, 0] + R[1, 1] + R[2, 2])) / 2; v = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / (4 * max(w, 1e-9)); return math.degrees(2 * math.atan2(v @ a, w))
def slerp(Ra, Rb, u):
    D = Ra.T @ Rb; c = np.clip((np.trace(D) - 1) / 2, -1, 1); th = math.acos(c)
    if th < 1e-6: return Ra.copy()
    ax = np.array([D[2, 1] - D[1, 2], D[0, 2] - D[2, 0], D[1, 0] - D[0, 1]])
    if np.linalg.norm(ax) < 1e-7: return Ra.copy() if u < 1 else Rb.copy()
    return (Ra.copy() if u <= 0 else (Rb.copy() if u >= 1 else Ra @ Rot(ax, math.degrees(th) * u)))

class Rig:
    def __init__(s, dump, lod=0):
        D = np.load(dump, allow_pickle=False); s.NB = [str(b) for b in D['bones']]; s.bi = s.NB.index; S3 = np.array([1.0, -1.0, 1.0]); s.lod = lod
        s.V0 = D['v%d' % lod].astype(float) * S3; s.TRI = D['tri%d' % lod].astype(int); W = D['w%d' % lod].astype(float); s.W = W / W.sum(1, keepdims=True)
        s.H = {b: D['restM'][i][:3, 3] * S3 for i, b in enumerate(s.NB)}; s.TL = {b: D['restTail'][i] * S3 for i, b in enumerate(s.NB)}; s.PAR = {b: (s.NB[int(p)] if p >= 0 else None) for b, p in zip(s.NB, D['boneParent'])}; s.a0 = {b: nz(s.TL[b] - s.H[b]) for b in s.NB}
        s.uv = D['uv%d' % lod].astype(float); s.loopV = D['loopV%d' % lod].astype(int); s.polyStart = D['polyStart%d' % lod].astype(int); s.zone = D['zone%d' % lod].astype(int)
        s.LL = (np.linalg.norm(s.H['calf_r'] - s.H['thigh_r']), np.linalg.norm(s.H['foot_r'] - s.H['calf_r'])); s.LA = (np.linalg.norm(s.H['lowerarm_r'] - s.H['upperarm_r']), np.linalg.norm(s.H['hand_r'] - s.H['lowerarm_r']))
        s.HA = {}; s.DOM = s.W.argmax(1)
        for k, sg in (('l', 1.0), ('r', -1.0)):
            a = nz(s.TL['hand_' + k] - s.H['hand_' + k]); nn = nz(np.array([0, sg * .70710678, -.70710678])); nn = nz(nn - (nn @ a) * a); lat = np.cross(a, nn); s.HA[k] = (a, nn, lat * sg)          # axis, palm normal, thumbward
        s.bones_of = lambda names: [s.bi(b) for b in names]
        s.wb = [np.flatnonzero(s.W[:, i] > 0) for i in range(len(s.NB))]
    def hand_q(s, k, A, N): a, nn, _ = s.HA[k]; return frame(A, N) @ frame(a, nn).T
    def hl(s, k, g): a, nn, th = s.HA[k]; return a * g[0] + nn * g[1] + th * g[2]                         # hand-local (along, toward palm, toward thumb) -> offset in the bind pose
    def skin(s, DM, idx=None):
        V = s.V0 if idx is None else s.V0[idx]; Wt = s.W if idx is None else s.W[idx]; out = np.zeros_like(V)
        for i in range(len(s.NB)):
            if Wt[:, i].any(): out += Wt[:, i:i + 1] * (V @ DM[i][:3, :3].T + DM[i][:3, 3])
        return out
    def two_bone(s, root, target, L1, L2, pole, b1, b2, f0):
        v = target - root; d = np.linalg.norm(v); short = max(0.0, d - (L1 + L2)); dm = 0.999 * (L1 + L2)
        if d > dm: target = root + v / d * dm; d = dm
        u = v / np.linalg.norm(v); a = (L1 * L1 - L2 * L2 + d * d) / (2 * d); h = math.sqrt(max(L1 * L1 - a * a, 0.0)); p = nz(pole - (pole @ u) * u); mid = root + u * a + p * h; d1, d2 = mid - root, target - mid; hg = nz(np.cross(d1, d2)); s.last_hg = hg
        return frame(d1, hg) @ frame(s.a0[b1], np.cross(s.a0[b1], f0)).T, frame(d2, hg) @ frame(s.a0[b2], np.cross(s.a0[b2], f0)).T, mid, d / (L1 + L2), short, math.degrees(math.acos(np.clip(nz(d1) @ nz(d2), -1, 1)))
    # comfortable and limiting ranges used everywhere (degrees): extension + / flexion -, ulnar + / radial -, pronation + / supination - (0 = palm along the elbow axis, thumb up with the elbow bent)
    LIM = {'ext': (-75.0, 70.0), 'side': (-20.0, 35.0), 'pron': (-90.0, 85.0)}; EASY = {'ext': (-45.0, 45.0), 'side': (-12.0, 25.0), 'pron': (-70.0, 75.0)}
    def arm(s, k, sh, Mh, pole):
        Qh = Mh[:3, :3]; wr = hp(Mh, s.H['hand_' + k]); q1, q2, elbow, ratio, short, bend = s.two_bone(sh, wr, s.LA[0], s.LA[1], pole, 'upperarm_' + k, 'lowerarm_' + k, np.array([1.0, 0, 0])); hg = s.last_hg; w = s.wrist(q2, Qh, k)
        f = nz(wr - elbow); N = Qh @ s.HA[k][1]; eh = hg if k == 'r' else -hg; w['pron'] = math.degrees(math.atan2(N @ np.cross(f, hg), N @ eh)); w.update(q1=q1, q2=q2, elbow=elbow, sh=sh, wr=wr, reach=ratio, short=short, bend=bend, Mh=Mh, pole=pole); return w
    def wrist_cost(s, w, R=None):
        R = R or s.EASY; c = 0.0
        for x in ('ext', 'side', 'pron'): c += max(0.0, R[x][0] - w[x], w[x] - R[x][1]) ** 2
        return c
    def arm_best(s, k, sh, Mh, n=16, extra=None):
        # least wrist strain over the swivel of the elbow (elbow kept on its own side and below the shoulder)
        wr = hp(Mh, s.H['hand_' + k]); u = nz(wr - sh); e1 = np.cross(u, [0, 0, 1.0]); e1 = nz(e1 if np.linalg.norm(e1) > 0.05 else np.cross(u, [1.0, 0, 0])); e2 = np.cross(u, e1); o = 1.0 if k == 'l' else -1.0; best = None
        for a in np.linspace(0, 2 * math.pi, n, endpoint=False):
            w = s.arm(k, sh, Mh, math.cos(a) * e1 + math.sin(a) * e2); c = s.wrist_cost(w) + 4.0 * max(0.0, (w['elbow'][1] - sh[1]) * -o + 2.0) ** 2 + 0.6 * max(0.0, w['elbow'][2] - sh[2] + 4.0) ** 2 + 400.0 * w['short'] ** 2 + (extra(w) if extra else 0.0); w['cost'] = c
            if best is None or c < best['cost']: best = w
        return best
    def wrist(s, Qla, Qh, k):
        a, nn, th = s.HA[k]; fd = Qla @ s.a0['lowerarm_' + k]; hd = Qh @ a; nw = Qh @ nn
        return {'ext': math.degrees(math.asin(np.clip(fd @ nw, -1, 1))), 'side': math.degrees(math.asin(np.clip(fd @ (Qh @ th), -1, 1))), 'twist': twist_deg(Qla.T @ Qh, s.a0['lowerarm_' + k])}

def split_boxes(P_list):
    # faces (point arrays) of one piece -> axis-aligned boxes; faces are grouped when their bounds overlap along y, then along x (posts and prongs standing apart become separate boxes)
    B = np.array([[p.min(0), p.max(0)] for p in P_list]); groups = [list(range(len(B)))]
    for ax in (1, 0, 2):
        out = []
        for g in groups:
            o = sorted(g, key=lambda i: B[i, 0, ax]); cur = [o[0]]; hi = B[o[0], 1, ax]
            for i in o[1:]:
                if B[i, 0, ax] > hi + 0.05: out.append(cur); cur = [i]; hi = B[i, 1, ax]
                else: cur.append(i); hi = max(hi, B[i, 1, ax])
            out.append(cur)
        groups = out
    return [(B[g, 0].min(0), B[g, 1].max(0)) for g in groups]

class Scene:
    # every piece near the work as boxes in the authored frame of its part; frame key: 'mod' (module, fixed), a moving part name (module x local), or 'w:<part>' (cart part at the held parent frame)
    MOVING = ('SM_TL26_PumpBoxLid', 'SM_TL26_PumpBoxLatch', 'SM_TL26_PumpRelayPlug', 'SM_TL26_PumpRelayPlugGrip')
    def __init__(s, art, hold_frame, variant='asbuilt'):
        RX = os.path.join(art, 'candidate-cart-relay-exchange'); s.R = jl(os.path.join(RX, 'data', 'relay_exchange.json')); s.Mm = np.array(s.R['moduleAtParkedFrame'], float); s.LOC = [{p: np.array(f['local'][p], float) for p in s.MOVING} for f in s.R['frames']]; s.STATE = [f['state'] for f in s.R['frames']]
        C = jl(os.path.join(art, 'candidate-cart-operator-retime', 'data', 'cycle_retimed.json')); s.PARTS = C['mechanism']['parts']; s.MP = {p: np.array(C['mechanism']['frames'][hold_frame][i], float) for i, p in enumerate(s.PARTS)}; assert np.allclose(s.MP['SM_TL26_ServiceModule'], s.Mm, atol=1e-6)
        Z = np.load(os.path.join(RX, 'data', 'pieces_relay.npz'), allow_pickle=False); n = Z['n'].astype(np.int64); off = np.r_[0, np.cumsum(n)]; pts = Z['pts'].astype(float); part = Z['part'].astype(str); piece = Z['piece'].astype(str); s.boxes = []
        def add(key, p, pc, lo, hi): s.boxes.append({'key': key, 'part': p, 'piece': pc, 'lo': np.array(lo, float), 'hi': np.array(hi, float)})
        for p in sorted(set(part)):
            if p.startswith('PV_'): continue
            key = p if p in s.MOVING else ('mod' if p in ('SM_TL26_ServiceModule', 'SM_TL26_PumpRelaySeat') else ('w:' + p if p in s.MP else None))
            if key is None: continue
            for pc in sorted(set(piece[part == p])):
                F = [pts[off[f]:off[f + 1]] for f in np.flatnonzero((part == p) & (piece == pc))]
                if p == 'SM_TL26_ServiceModule' and pc in ('mq_m_tbox_body', 'mq_m_tbox_well', 'mq_m_tbox_rim'):
                    if pc == 'mq_m_tbox_body':
                        for nm, lo, hi in (('wall_left', (-294, -360.5, 80), (-293.4, -350.5, 85.6)), ('wall_right', (-282.6, -360.5, 80), (-282, -350.5, 85.6)), ('wall_far', (-294, -360.5, 80), (-282, -359.9, 85.6)), ('wall_near', (-294, -351.1, 80), (-282, -350.5, 85.6)), ('floor', (-294, -360.5, 80), (-282, -350.5, 81.7))): add(key, p, 'mq_m_tbox_' + nm, lo, hi)
                    continue
                for lo, hi in split_boxes(F): add(key, p, pc, lo, hi)
        s.deck = 0.0; s.variant = variant
        if variant == 'fix': s.apply_fix(add)
    # ---- the one proposed change (see README): the grip plate hangs on two ears at the operator-side edge of the plug, is 4.0 cm long instead of 2.8 and folds away from the operator
    FIX_HINGE = np.array([0.0, -351.5, 84.8])
    FIX_GRIP = (('mq_g_plate', (-290.2, -355.5, 84.6), (-285.8, -351.5, 85.0)), ('mq_g_lip', (-289.2, -355.5, 85.0), (-286.8, -355.2, 85.5)))
    FIX_EARS = (('mq_p_grip_ear', (-290.7, -353.0, 83.8), (-290.25, -351.3, 85.0)), ('mq_p_grip_ear', (-285.75, -353.0, 83.8), (-285.3, -351.3, 85.0)))
    def apply_fix(s, add):
        G_, P_ = s.MOVING[3], s.MOVING[2]; s.boxes = [b for b in s.boxes if b['part'] != G_ and b['piece'] != 'mq_p_grip_lug']
        for pc, lo, hi in s.FIX_GRIP: add(G_, G_, pc, lo, hi)
        for pc, lo, hi in s.FIX_EARS: add(P_, P_, pc, lo, hi)
        for m in range(len(s.LOC)): R = Rx(-s.STATE[m]['grip']); s.LOC[m][G_] = s.LOC[m][P_] @ M4(R, s.FIX_HINGE - R @ s.FIX_HINGE)
    def M(s, key, m): return s.Mm if key == 'mod' else (s.MP[key[2:]] if key.startswith('w:') else s.Mm @ s.LOC[m][key])
    def near(s, m, lo, hi):
        out = []
        for i, b in enumerate(s.boxes):
            Mw = s.M(b['key'], m); c = np.array([[x, y, z] for x in (b['lo'][0], b['hi'][0]) for y in (b['lo'][1], b['hi'][1]) for z in (b['lo'][2], b['hi'][2])]); w = hp(Mw, c)
            if (w.max(0) >= lo).all() and (w.min(0) <= hi).all(): out.append(i)
        return out
    def sd(s, P, m, idx):
        # signed distance of world points to each listed box at mechanism frame m (negative inside); returns (len(P), len(idx))
        out = np.zeros((len(P), len(idx)))
        for j, i in enumerate(idx):
            b = s.boxes[i]; L = hp(inv4(s.M(b['key'], m)), P); c = (b['lo'] + b['hi']) / 2; h = (b['hi'] - b['lo']) / 2; q = np.abs(L - c) - h; out[:, j] = np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0)
        return out
    def name(s, i): b = s.boxes[i]; return b['part'].replace('SM_TL26_', '') + '/' + b['piece']

def tri_samples(T, step):
    out = []
    for t in T:
        e = max(np.linalg.norm(t[0] - t[1]), np.linalg.norm(t[1] - t[2]), np.linalg.norm(t[2] - t[0])); q = max(1, int(math.ceil(e / step))); i, j = np.meshgrid(np.arange(q + 1), np.arange(q + 1), indexing='ij'); m = (i + j) <= q; out.append(np.stack([1 - (i[m] + j[m]) / q, i[m] / q, j[m] / q], 1) @ t)
    P = np.concatenate(out); return P[np.unique(np.round(P / (0.6 * step)).astype(np.int64), axis=0, return_index=True)[1]]
