# -*- coding: utf-8 -*-
# TL26 机务舱 A 检修车: 操作者 + 机构合成, 在旧第 160 帧后给静止机构加帧, 重做右脚 "脚撑踏板下 -> 锁钩脚踏" 这一段 (Claude, ZG-TL26-CART-OPERATOR-RETIME.1)
# Read only: candidate-cart-dock-full-cycle (mechanism), candidate-cart-operator-cycle (operator), wheel package pieces, engineer package.
#   geometry:  <blender python> -B retime.py <ART-SHIP-TL26-survey-v1 dir> <out dir> <engineer dump .npz> geometry [N]
#   one frame: blender --background --factory-startup --python retime.py -- <art> <out> <dump> r<new frame> [samples]
#   movies:    blender ... -- <art> <out> <dump> movies
# Author-side geometry (numpy) and Cycles CPU grey frames; not a client run.
import sys, os, json, math, hashlib, shutil
sys.dont_write_bytecode = True
import numpy as np
try:
    import bpy; IN_BL = True
except Exception: IN_BL = False
AV = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
ART, OUT, DUMP = (os.path.abspath(a) for a in AV[:3]); MODE = AV[3] if len(AV) > 3 else 'geometry'; ARG = AV[4] if len(AV) > 4 else None
CYC = os.path.join(ART, 'candidate-cart-dock-full-cycle'); OPC = os.path.join(ART, 'candidate-cart-operator-cycle'); WH = os.path.join(ART, 'candidate-cart-wheel-handoff'); CAND = os.path.join(ART, 'candidate-machinery-cart-return-a'); ENG = os.path.join(os.path.dirname(ART), 'ART-GP-006-NPC-engineer-v1', 'staging-p1-r3')
P0 = os.path.join(ART, 'staging-p0'); R4 = os.path.join(CAND, 'source', 'r4_build_bl.py'); NPZ = os.path.join(WH, 'pieces_roll.npz'); TAG = 'rt'; OLD0, OLD1 = 160, 163
if os.path.basename(OUT) != 'candidate-cart-operator-retime' or os.path.dirname(OUT) != ART: raise SystemExit('output must be <art>/candidate-cart-operator-retime')
for d in ('data', 'side', 'work'): os.makedirs(os.path.join(OUT, d), exist_ok=True)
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
G = np.diag([-1.0, -1.0, 1.0]); down = lambda deg: Ry(-deg) @ G
def frame(d, h): x = nz(d); y = nz(h - (h @ x) * x); return np.stack([x, y, np.cross(x, y)], 1)

def geometry():
    D = np.load(DUMP, allow_pickle=False); NB = [str(b) for b in D['bones']]; S3 = np.array([1.0, -1.0, 1.0]); V0 = D['v2'].astype(float) * S3; TRI = D['tri2'].astype(int); W = D['w2'].astype(float); W = W / W.sum(1, keepdims=True)
    H = {b: D['restM'][i][:3, 3] * S3 for i, b in enumerate(NB)}; TLs = {b: D['restTail'][i] * S3 for i, b in enumerate(NB)}; a0 = {b: nz(TLs[b] - H[b]) for b in NB}
    C = jl(os.path.join(CYC, 'data', 'cycle.json')); O = jl(os.path.join(OPC, 'data', 'operator_cycle.json')); RR = jl(os.path.join(OPC, 'data', 'reach-report.json')); assert O['skeleton']['bones'] == NB and O['mechanism']['sha256'] == sha(os.path.join(CYC, 'data', 'cycle.json'))
    PARTS = C['parts']; FPS = float(C['fps']); MF = np.array(C['frames'], float); OF = np.array(O['frames'], float); NOLD = len(MF); assert len(OF) == NOLD; bi = NB.index; RL = ['thigh_r', 'calf_r', 'foot_r', 'ball_r']; oth = [i for i, b in enumerate(NB) if b not in RL]
    assert all(np.array_equal(MF[k], MF[OLD0]) for k in range(OLD0, OLD1 + 1)) and all(np.array_equal(OF[k][oth], OF[OLD0][oth]) for k in range(OLD0, OLD1 + 1))
    hp = lambda M, p: M[:3, :3] @ p + M[:3, 3]; LL = (np.linalg.norm(H['calf_r'] - H['thigh_r']), np.linalg.norm(H['foot_r'] - H['calf_r'])); HIP = hp(OF[OLD0][bi('thigh_r')], H['thigh_r'])
    QU, QP = OF[OLD0][bi('foot_r')][:3, :3], OF[OLD1][bi('foot_r')][:3, :3]; aU, aP = hp(OF[OLD0][bi('foot_r')], H['foot_r']), hp(OF[OLD1][bi('foot_r')], H['foot_r']); PU, PP_ = -14.0, 22.0; assert np.allclose(QU, down(PU), atol=1e-5) and np.allclose(QP, down(PP_), atol=1e-5)
    def two_bone(root, target, L1, L2, pole, b1, b2, f0):
        v = target - root; d = np.linalg.norm(v); assert d < 0.999 * (L1 + L2); u = v / d; a = (L1 * L1 - L2 * L2 + d * d) / (2 * d); h = math.sqrt(max(L1 * L1 - a * a, 0.0)); p = nz(pole - (pole @ u) * u); mid = root + u * a + p * h; d1, d2 = mid - root, target - mid; hg = nz(np.cross(d1, d2))
        return frame(d1, hg) @ frame(a0[b1], np.cross(a0[b1], f0)).T, frame(d2, hg) @ frame(a0[b2], np.cross(a0[b2], f0)).T, mid, d / (L1 + L2), math.degrees(math.acos(np.clip(nz(d1) @ nz(d2), -1, 1)))
    # ---- the new path of the right ankle: back out from under the plate, lift and cross, set down on the pedal
    # the path is laid out for the toe tip: back out behind the outer edges of the plate and the pedal, cross and lift there, come down onto the pedal from behind and above
    TOE = np.array([19.69, 10.3, 1.0]) - H['foot_r']; RAD = 1.5; EDGE = -352.6; CLEAR = 1.5; LIFT = 2.0; RAMP = 0.25                      # toe tip relative to the ankle (model); outer edge of the latch pedal (the plate ends at -353.4)
    W0, W3 = aU + QU @ TOE, aP + QP @ TOE; W1 = W0 + np.array([max(2.8, EDGE + CLEAR - W0[0]), 0, -0.2]); W2 = np.array([W1[0], W3[1], W3[2] + LIFT])
    def rounded(Ws, rad, n=60):
        P = [Ws[0]]
        for i in range(1, len(Ws) - 1):
            a, b, c = Ws[i - 1], Ws[i], Ws[i + 1]; r = min(rad, 0.45 * np.linalg.norm(b - a), 0.45 * np.linalg.norm(c - b)); p1 = b + nz(a - b) * r; p2 = b + nz(c - b) * r; t = np.linspace(0, 1, n)[:, None]; P += [p1] + list(((1 - t) ** 2 * p1 + 2 * (1 - t) * t * b + t ** 2 * p2)[1:])
        P.append(Ws[-1]); out = [P[0]]
        for a, b in zip(P[:-1], P[1:]):
            m = max(1, int(math.ceil(np.linalg.norm(b - a) / 0.02))); out += [a + (b - a) * j / m for j in range(1, m + 1)]
        return np.array(out)
    PATH = rounded([W0, W1, W2, W3], RAD); ARC = np.r_[0, np.cumsum(np.linalg.norm(np.diff(PATH, axis=0), axis=1))]; TLEN = ARC[-1]; q1 = np.linalg.norm(W1 - W0) + 0.3; q2 = TLEN - np.linalg.norm(W3 - W2) - 0.3
    SIG = np.linspace(0, 1, 4001) * TLEN; DT = np.stack([np.interp(SIG, ARC, PATH[:, c]) for c in range(3)], 1); DP = np.array([PU + (PP_ - PU) * ease(min(max((s - q1) / (q2 - q1), 0.0), 1.0)) for s in SIG]); DA = np.array([t - down(p) @ TOE for t, p in zip(DT, DP)])
    AARC = np.r_[0, np.cumsum(np.linalg.norm(np.diff(DA, axis=0), axis=1))]; LEN = AARC[-1]
    def prof(u):                                                                                         # share of the ankle path done at time share u: cosine ramps of RAMP at both ends, steady in between
        a = RAMP; vm = 1.0 / (1.0 - a); f = lambda x: vm * (x / 2 - a * math.sin(math.pi * x / a) / (2 * math.pi)); return f(u) if u < a else (1.0 - f(1.0 - u) if u > 1 - a else vm * (a / 2 + (u - a)))
    def foot_at(tau):
        sa = prof(min(max(tau, 0.0), 1.0)) * LEN; s = float(np.interp(sa, AARC, SIG)); p = PU + (PP_ - PU) * ease(min(max((s - q1) / (q2 - q1), 0.0), 1.0)); t = np.array([np.interp(s, ARC, PATH[:, c]) for c in range(3)])
        return t - down(p) @ TOE, p, sa
    old_ank = np.array([hp(OF[k][bi('foot_r')], H['foot_r']) for k in range(NOLD)]); old_toe = np.array([OF[k][bi('foot_r')][:3, :3] @ (H['foot_r'] + TOE) + OF[k][bi('foot_r')][:3, 3] for k in range(NOLD)])
    spd = lambda P: np.r_[0, np.linalg.norm(np.diff(P, axis=0), axis=1) * FPS]; so = spd(old_ank); ENTRY = [52, 61]; ENTRY_PEAK = float(so[ENTRY[0]:ENTRY[1] + 1].max()); ENTRY_PATH = float(np.linalg.norm(np.diff(old_ank[ENTRY[0]:ENTRY[1] + 1], axis=0), axis=1).sum())
    SCAN = []
    for N in range(6, 19):
        T = OLD1 - OLD0 + N; A = np.array([foot_at(j / T)[0] for j in range(T + 1)]); SCAN.append({'addedFrames': N, 'windowFrames': T, 'windowSeconds': r3(T / FPS), 'peakAnkleCmPerS': r1(spd(A).max())})
    NADD = int(ARG) if ARG else next(s['addedFrames'] for s in SCAN if s['peakAnkleCmPerS'] <= ENTRY_PEAK); T = OLD1 - OLD0 + NADD; N0, N1 = OLD0, OLD1 + NADD; NNEW = NOLD + NADD
    mo = lambda n: n if n <= OLD0 else (OLD0 if n <= OLD0 + NADD else n - NADD)                           # mechanism: old frame shown at new frame n
    MN = np.array([MF[mo(n)] for n in range(NNEW)]); ON = np.zeros((NNEW, len(NB), 4, 4)); OPOLD = []; LEG = []
    for n in range(NNEW):
        if n <= N0: ON[n] = OF[n]; OPOLD.append(n); continue
        if n >= N1: ON[n] = OF[n - NADD]; OPOLD.append(n - NADD); continue
        ON[n] = OF[OLD0]; OPOLD.append(None); ank, pitch, s = foot_at((n - N0) / T); Qf = down(pitch); q1_, q2_, knee, ratio, bend = two_bone(HIP, ank, LL[0], LL[1], np.array([-1, -0.12, 0.1]), 'thigh_r', 'calf_r', np.array([-1.0, 0, 0]))
        for b, Q, p in (('thigh_r', q1_, HIP), ('calf_r', q2_, knee), ('foot_r', Qf, ank), ('ball_r', Qf, ank + Qf @ (H['ball_r'] - H['foot_r']))): M = np.eye(4); M[:3, :3] = Q; M[:3, 3] = p - Q @ H[b]; ON[n][bi(b)] = M
        cu = nz(knee - ank); LEG.append({'frame': n, 'pitchDeg(+ = toe down)': r3(pitch), 'alongPathCm': r3(s), 'reach': r3(ratio), 'kneeBendDeg': r3(bend), 'ankleDorsiflexDeg': r3(math.degrees(math.asin(np.clip(cu @ (Qf @ np.array([1.0, 0, 0])), -1, 1))))})
    assert np.array_equal(ON[N0], OF[OLD0]) and np.array_equal(ON[N1], OF[OLD1]) and np.allclose(foot_at(0)[0], aU) and np.allclose(foot_at(1)[0], aP)
    new_ank = np.array([hp(ON[n][bi('foot_r')], H['foot_r']) for n in range(NNEW)]); new_toe = np.array([ON[n][bi('foot_r')][:3, :3] @ (H['foot_r'] + TOE) + ON[n][bi('foot_r')][:3, 3] for n in range(NNEW)]); sn, stn, sto = spd(new_ank), spd(new_toe), spd(old_toe)
    # ---- skinning and checks around the change, before and after
    def skin(DM):
        out = np.zeros_like(V0)
        for i in range(len(NB)):
            if W[:, i].any(): out += W[:, i:i + 1] * (V0 @ DM[i][:3, :3].T + DM[i][:3, 3])
        return out
    SKN = np.array([skin(ON[n]) for n in range(NNEW)]); np.savez_compressed(os.path.join(OUT, 'work', 'figure_frames.npz'), v=SKN.astype(np.float32), tri=TRI[:, ::-1].astype(np.int32))
    Z = np.load(NPZ, allow_pickle=False); n_ = Z['n'].astype(np.int64); off = np.r_[0, np.cumsum(n_)]; pts = Z['pts'].astype(float); part = Z['part'].astype(str); piece = Z['piece'].astype(str)
    import time; T0 = time.time(); tp = lambda s: print('T', s, round(time.time() - T0, 1), file=sys.stderr, flush=True); tp('skin')
    def tris(mask):
        Tt = []
        for f in np.flatnonzero(mask):
            Pp = pts[off[f]:off[f + 1]]
            for q in range(1, len(Pp) - 1): Tt.append([Pp[0], Pp[q], Pp[q + 1]])
        return np.array(Tt, float).reshape(-1, 3, 3)
    def psamples(Tt, step):
        out = []
        for t in Tt:
            e = max(np.linalg.norm(t[0] - t[1]), np.linalg.norm(t[1] - t[2]), np.linalg.norm(t[2] - t[0])); q = max(1, int(math.ceil(e / step))); i, j = np.meshgrid(np.arange(q + 1), np.arange(q + 1), indexing='ij'); m = (i + j) <= q; out.append(np.stack([1 - (i[m] + j[m]) / q, i[m] / q, j[m] / q], 1) @ t)
        return np.concatenate(out)
    SCN = {}
    for p in PARTS:
        for pc in sorted(set(piece[part == p])): SCN[p.replace('SM_TL26_', '') + '/' + pc] = (p, tris((part == p) & (piece == pc)))
    tp('scn parts')
    lo, hi = np.array([-403.0, -330.0, -2.0]), np.array([-225.0, -205.0, 200.0]); fx = ~np.isin(part, PARTS) & ~np.char.startswith(part, 'PV_')
    for p in sorted(set(part[fx])):
        for pc in sorted(set(piece[fx & (part == p)])):
            Tt = tris(fx & (part == p) & (piece == pc)); keep = (Tt.max(1) >= lo).all(1) & (Tt.min(1) <= hi).all(1)
            if keep.any(): SCN[p.replace('SM_TL26_', '') + '/' + pc] = (None, Tt[keep])
    def seg_hits(E0, E1, Tt):
        v0 = Tt[:, 0]; e1 = Tt[:, 1] - v0; e2 = Tt[:, 2] - v0; d = (E1 - E0)[:, None, :]; p = np.cross(d, e2[None]); det = (e1[None] * p).sum(-1); ok = np.abs(det) > 1e-10; inv = 1.0 / np.where(ok, det, 1.0); tv = E0[:, None, :] - v0[None]
        u = (tv * p).sum(-1) * inv; q = np.cross(tv, e1[None]); v = (d * q).sum(-1) * inv; t = (e2[None] * q).sum(-1) * inv; eps = 1e-6
        return ok & (u > eps) & (v > eps) & (u + v < 1 - eps) & (t > eps) & (t < 1 - eps)
    def crossing(A, B): return int(seg_hits(A[:, [0, 1, 2]].reshape(-1, 3), A[:, [1, 2, 0]].reshape(-1, 3), B).sum() + seg_hits(B[:, [0, 1, 2]].reshape(-1, 3), B[:, [1, 2, 0]].reshape(-1, 3), A).sum())
    dom = np.argmax(W[TRI].sum(1), 1); LEGT = np.flatnonzero(np.isin(dom, [bi(b) for b in RL])); BOOTT = np.flatnonzero(np.isin(dom, [bi('foot_r'), bi('ball_r')])); WATCH = {'guide (ServiceCart/mr_a_lock_body)': 'ServiceCart/mr_a_lock_body', 'floor-lock plate': 'CartFloorLock/mr_a_lock_plate', 'floor-lock rod': 'CartFloorLock/mr_a_lock_rod', 'latch pedal': 'CartLatch/mh_b_pedal', 'latch bar': 'CartLatch/mh_b_latch', 'end beam': 'ServiceCart/mh_b_beam_end'}
    tp('scn fixed %d' % len(SCN))
    PS = {kk: psamples(SCN[kk][1], 0.25) for kk in WATCH.values()}
    def check(Vk, Mk):
        Tk = Vk[TRI]; A = Tk[LEGT]; amin, amax = A.min((0, 1)), A.max((0, 1)); cross = []
        for kk, (p, Tt) in SCN.items():
            B = Tt if p is None else Tt @ Mk[PARTS.index(p)][:3, :3].T + Mk[PARTS.index(p)][:3, 3]; sel = (B.max(1) >= amin).all(1) & (B.min(1) <= amax).all(1)
            if not sel.any(): continue
            B = B[sel]; bmin, bmax = B.min((0, 1)), B.max((0, 1)); As = A[(A.max(1) >= bmin).all(1) & (A.min(1) <= bmax).all(1)]
            if len(As) and crossing(As, B): cross.append(kk)
        tp('cross'); bs = psamples(Tk[BOOTT], 0.4); bs = bs[np.unique(np.round(bs / 0.3).astype(np.int64), axis=0, return_index=True)[1]]; tp('bs %d' % len(bs)); g = {}
        for nm, kk in WATCH.items():
            p = SCN[kk][0]; M = Mk[PARTS.index(p)]; q = PS[kk] @ M[:3, :3].T + M[:3, 3]; bl, bh = bs.min(0), bs.max(0); R = 4.0; q = q[((q >= bl - R) & (q <= bh + R)).all(1)]         # gaps above 4 cm are reported as 99
            b2 = bs[((bs >= q.min(0) - R) & (bs <= q.max(0) + R)).all(1)] if len(q) else bs[:0]; g[nm] = 99.0 if not len(q) or not len(b2) else min(float(np.sqrt(((b2[s:s + 200, None, :] - q[None]) ** 2).sum(-1).min())) for s in range(0, len(b2), 200))
        return cross, g
    def table(frames, Dm, Mm, ank, toe, sa, st, label):
        rows = []
        for k in frames:
            cross, g = check(skin(Dm[k]), Mm[k]); tp('row %s %d' % (label, k)); rows.append({'frame': k, 'seconds': r3(k / FPS), 'ankle': [r3(v) for v in ank[k]], 'ankleCmPerS': r1(sa[k]), 'toeTipCmPerS': r1(st[k]), 'gapCm': {a: r3(b) for a, b in g.items()}, 'crossing': cross,
                                                             'state': 'toe under the plate' if g['floor-lock plate'] < 0.3 else ('toe on the pedal' if g['latch pedal'] < 0.3 else 'in the air')})
        return rows
    tp('ps')
    BEFORE = table(range(OLD0 - 2, OLD1 + 3), OF, MF, old_ank, old_toe, so, sto, 'before'); AFTER = table(range(N0 - 2, N1 + 3), ON, MN, new_ank, new_toe, sn, stn, 'after')
    def summ(rows, a, b):
        w = [r for r in rows if a <= r['frame'] <= b]; air = [r['frame'] for r in w if r['state'] == 'in the air']; gm = min(w, key=lambda r: r['gapCm']['guide (ServiceCart/mr_a_lock_body)']); ga = [r for r in w if r['state'] == 'in the air']
        return {'frames': [a, b], 'seconds': r3((b - a) / FPS), 'anklePathCm': r3(sum(r['ankleCmPerS'] for r in w[1:]) / FPS), 'peakAnkleCmPerS': max(r['ankleCmPerS'] for r in w), 'peakToeTipCmPerS': max(r['toeTipCmPerS'] for r in w), 'lastFrameUnderThePlate': max([r['frame'] for r in w if r['state'] == 'toe under the plate'], default=None),
                'firstFrameOnThePedal': min([r['frame'] for r in w if r['state'] == 'toe on the pedal'], default=None), 'framesInTheAir': len(air), 'toeToGuideMinCm': gm['gapCm']['guide (ServiceCart/mr_a_lock_body)'], 'toeToGuideMinAtFrame': gm['frame'],
                'toeToGuideMinInTheAirCm': min((r['gapCm']['guide (ServiceCart/mr_a_lock_body)'] for r in ga), default=None), 'minGapInTheAirCm': {nm: min((r['gapCm'][nm] for r in ga), default=None) for nm in WATCH}, 'crossings': sorted({c for r in w for c in r['crossing']}),
                'landingSpeedCmPerS(last moving frame)': w[-1]['ankleCmPerS'], 'leavingSpeedCmPerS(first moving frame)': w[1]['ankleCmPerS']}
    SB, SA = summ(BEFORE, OLD0, OLD1), summ(AFTER, N0, N1)
    # ---- frame map, events, combined file
    FM = [{'new': n, 'seconds': r3(n / FPS), 'mechanismOld': mo(n), 'operatorOld': OPOLD[n], 'kind': ('reused' if OPOLD[n] is not None and (n <= N0 or n >= N1) and not (OLD0 < n <= OLD0 + NADD) else 'mechanism held at old %d, right leg re-posed' % OLD0)} for n in range(NNEW)]
    for f in FM:
        if N0 < f['new'] < N1: f['kind'] = 'mechanism held at old %d, right leg re-posed' % OLD0
    o2n = lambda k: k if k <= OLD0 else (k + NADD if k >= OLD1 else None)
    OLDMAP = [{'old': k, 'oldSeconds': r3(k / FPS), 'new': o2n(k), 'newSeconds': None if o2n(k) is None else r3(o2n(k) / FPS), 'note': None if o2n(k) is not None else 'pose dropped (old fast foot change); the mechanism of this frame equals new %d..%d' % (N0, OLD0 + NADD)} for k in range(NOLD)]
    EV = [{'frame': o2n(e['frame']), 'seconds': r3(o2n(e['frame']) / FPS), 'oldFrame': e['frame'], 'who': 'mechanism', 'action': e['action']} for e in C['events']] + [{'frame': o2n(e['frame']), 'seconds': r3(o2n(e['frame']) / FPS), 'oldFrame': e['frame'], 'who': 'operator', 'action': e['action']} for e in O['events']]
    la, ld = SA['lastFrameUnderThePlate'], SA['firstFrameOnThePedal']
    EV += [{'frame': N0 + 1, 'seconds': r3((N0 + 1) / FPS), 'oldFrame': None, 'who': 'operator', 'action': 'right toe starts to back out from under the floor-lock plate (mechanism held for %d added frames)' % NADD}, {'frame': ld, 'seconds': r3(ld / FPS), 'oldFrame': None, 'who': 'operator', 'action': 'right toe set on the latch pedal'}]
    EV.sort(key=lambda e: (e['frame'], e['who']))
    jd({'schema': 'tl26-cart-operator-retime/1', 'fps': FPS, 'frameCount': NNEW, 'seconds': r3((NNEW - 1) / FPS), 'clock': 'one clock for the cart, the lock parts and the operator: frame n is at n / fps seconds; mechanism.frames[n] and operator.frames[n] belong together',
        'retime': {'insertedAfterOldFrame': OLD0, 'addedFrames': NADD, 'newFramesAdded': [OLD0 + 1, OLD0 + NADD], 'oldFramesFrom': OLD1, 'shiftedBy': NADD, 'footChange': {'old': [OLD0, OLD1], 'new': [N0, N1]}, 'operatorFramesRePosed': [N0 + 1, N1 - 1], 'bonesRePosed': RL},
        'frameMap': FM, 'oldToNew': OLDMAP, 'events': EV,
        'mechanism': {'source': 'candidate-cart-dock-full-cycle/data/cycle.json', 'sha256': sha(os.path.join(CYC, 'data', 'cycle.json')), 'parts': PARTS, 'matrix': C['matrix'], 'frames': np.round(MN, 6).tolist()},
        'operator': {'source': 'candidate-cart-operator-cycle/data/operator_cycle.json', 'sha256': sha(os.path.join(OPC, 'data', 'operator_cycle.json')), 'skeleton': O['skeleton'], 'matrix': O['matrix'], 'frames': np.round(ON, 6).tolist()}}, 'data/cycle_retimed.json', indent=None)
    chk = {'reusedMechanismFramesEqualOld': bool(all(np.array_equal(MN[n], MF[mo(n)]) for n in range(NNEW))), 'reusedOperatorFramesEqualOld': bool(all(np.array_equal(ON[n], OF[OPOLD[n]]) for n in range(NNEW) if OPOLD[n] is not None and not (N0 < n < N1))),
           'bonesOtherThanRightLegInTheWindowEqualOld160': bool(all(np.array_equal(ON[n][oth], OF[OLD0][oth]) for n in range(N0, N1 + 1))), 'mechanismStaticInTheWindow': bool(all(np.array_equal(MN[n], MN[N0]) for n in range(N0, N1 + 1))),
           'largestAnkleStepCm': {'new window': r3(np.linalg.norm(np.diff(new_ank[N0:N1 + 1], axis=0), axis=1).max()), 'old window': r3(np.linalg.norm(np.diff(old_ank[OLD0:OLD1 + 1], axis=0), axis=1).max())}}
    jd({'workOrder': 'ZG-TL26-CART-OPERATOR-RETIME', 'installed': False, 'unrealVerified': False, 'gpuVerified': False, 'native': False, 'fps': FPS, 'oldFrames': NOLD, 'newFrames': NNEW, 'addedFrames': NADD,
        'reference': {'what': 'the same operator changing from the latch pedal to the floor-lock plate on the way in (old and new frames %d..%d), ankle of the right foot' % tuple(ENTRY), 'seconds': r3((ENTRY[1] - ENTRY[0]) / FPS), 'anklePathCm': r3(ENTRY_PATH), 'peakAnkleCmPerS': r1(ENTRY_PEAK)},
        'choiceOfAddedFrames': {'rule': 'smallest number (at least 6) whose peak ankle speed is not above the way-in change', 'scan': SCAN, 'chosen': NADD},
        'path': {'waypointsToeTip': [[r3(v) for v in w] for w in (W0, W1, W2, W3)], 'what': ['toe under the plate (old 160)', 'backed out %.1f cm: toe tip %.1f cm behind the outer edge of the latch pedal' % (W1[0] - W0[0], W1[0] - EDGE), 'same distance back, at the pedal, %.1f cm above the set-down height' % LIFT, 'toe on the pedal (old 163)'],
                 'cornerRadiusCm': RAD, 'toeTipLengthCm': r3(TLEN), 'ankleLengthCm': r3(LEN), 'timing': 'speed of the ankle along its path: cosine ramps over the first and last %d %% of the time, steady in between; zero speed at both ends' % round(RAMP * 100),
                 'pitch': 'toe up 14 deg while backing out, eased to toe down 22 deg while crossing behind the two parts, toe down 22 deg for the way onto the pedal'},
        'before': SB, 'after': SA, 'beforeFrames': BEFORE, 'afterFrames': AFTER, 'rightLegInTheWindow': LEG, 'checks': chk,
        'method': 'crossings: right-leg triangles against every moving part and the fixed room near the station, exact; gaps: boot surface samples (<= 0.4 cm) against piece samples (<= 0.25 cm), +-0.3 cm; state: under the plate / on the pedal = gap below 0.3 cm',
        'inputs': {'cycle.json': sha(os.path.join(CYC, 'data', 'cycle.json')), 'operator_cycle.json': sha(os.path.join(OPC, 'data', 'operator_cycle.json')), 'full-cycle SHA256SUMS.txt': sha(os.path.join(CYC, 'SHA256SUMS.txt')), 'operator-cycle SHA256SUMS.txt': sha(os.path.join(OPC, 'SHA256SUMS.txt')), 'engineer SHA256SUMS.txt': sha(os.path.join(ENG, 'SHA256SUMS.txt')), 'pieces_roll.npz': sha(NPZ)}}, 'data/retime-report.json')
    S0 = next(s for s in jl(os.path.join(OPC, 'data', 'shots.json'))['shots'] if s['name'] == 's160'); DET = jl(os.path.join(OPC, 'data', 'shots.json'))['details']; SH = []
    for n in range(N0 + 1, N1):
        s = dict(S0); s['name'] = 'r%03d' % n; s['frame'] = n; s['tags'] = [TAG]; s['xf'] = {p: np.round(MN[n][i], 6).tolist() for i, p in enumerate(PARTS)}; s['note'] = 'whole body from the side, the camera of the operator-cycle package, retimed frame %d' % n; SH.append(s)
    jd({'placements': {}, 'details': DET, 'follow': {}, 'shots': SH}, 'data/shots.json', indent=None)
    jd({'addedFrames': NADD, 'window': [N0, N1], 'oldWindow': [OLD0, OLD1], 'render': [s['name'] for s in SH], 'reuse': {'r%03d' % N0: 'candidate-cart-operator-cycle/side/s160.png', 'r%03d' % N1: 'candidate-cart-operator-cycle/side/s163.png'},
        'before': ['candidate-cart-operator-cycle/side/s%03d.png' % k for k in range(OLD0, OLD1 + 1)], 'sparseReuse': {('%03d' % o2n(int(f[1:4]))): 'candidate-cart-operator-cycle/side/' + f for f in sorted(os.listdir(os.path.join(OPC, 'side'))) if f.endswith('.png') and o2n(int(f[1:4])) is not None}}, 'data/render-plan.json')
    print('RT', json.dumps({'entry': [ENTRY_PATH, ENTRY_PEAK], 'scan': SCAN, 'N': NADD, 'len': LEN, 'before': SB, 'after': SA, 'checks': chk, 'leg': [LEG[0], LEG[len(LEG) // 2], LEG[-1]], 'legmax': {'knee': max(l['kneeBendDeg'] for l in LEG), 'dorsi': [min(l['ankleDorsiflexDeg'] for l in LEG), max(l['ankleDorsiflexDeg'] for l in LEG)], 'reach': [min(l['reach'] for l in LEG), max(l['reach'] for l in LEG)]},
                            'after_rows': [(r['frame'], r['state'], r['ankleCmPerS'], r['toeTipCmPerS'], r['gapCm']['guide (ServiceCart/mr_a_lock_body)'], r['gapCm']['floor-lock plate'], r['gapCm']['latch pedal'], r['crossing']) for r in AFTER]}, default=str), flush=True)

def render(names):
    shp = os.path.join(OUT, 'data', 'shots.json'); SHS = {s['name']: s for s in jl(shp)['shots']}; F = np.load(os.path.join(OUT, 'work', 'figure_frames.npz')); Z = np.load(NPZ, allow_pickle=False); zone0 = str(Z['zone'][np.flatnonzero(Z['part'].astype(str) == 'SM_TL26_ServiceCart')[0]])
    for nm in names:
        k = SHS[nm]['frame']; T = F['v'][k][F['tri']].astype(float); stage = [np.array([[-405, -520, -0.03], [-405, -60, -0.03], [-150, -60, -0.03], [-150, -520, -0.03]], float), np.array([[-400.4, -520, 0], [-400.4, -520, 230], [-400.4, -60, 230], [-400.4, -60, 0]], float)]
        keep = ~np.char.startswith(Z['part'].astype(str), 'PV_'); idx = np.flatnonzero(keep); n0 = Z['n'].astype(np.int64); off = np.r_[0, np.cumsum(n0)]; base = np.concatenate([Z['pts'][off[f]:off[f + 1]] for f in idx]); tmp = os.path.join(OUT, 'work', 'scene_%s.npz' % nm)
        np.savez(tmp, n=np.r_[n0[idx], np.full(len(T), 3), [4, 4]], pts=np.concatenate([base, T.reshape(-1, 3)] + stage), part=np.r_[Z['part'].astype(str)[idx], np.full(len(T), 'PV_Operator'), ['PV_Stage', 'PV_Stage']], piece=np.r_[Z['piece'].astype(str)[idx], np.full(len(T), 'op_body_rnd'), ['op_deck', 'op_wall']],
                 zone=np.r_[Z['zone'].astype(str)[idx], np.full(len(T) + 2, zone0)], isNew=np.r_[Z['isNew'][idx], np.zeros(len(T) + 2, bool)])
        argv0 = sys.argv; sys.argv = [argv0[0], '--', P0, tmp, OUT, TAG, 'render:%d:%s' % (int(ARG) if ARG else 24, nm), shp]
        try: exec(compile(open(R4, encoding='utf-8').read(), R4, 'exec'), {'__name__': '__main__', '__file__': R4})
        finally: sys.argv = argv0
        shutil.copyfile(os.path.join(OUT, 'views', 'raw', 'M1_%s_grey_%s.png' % (nm, TAG)), os.path.join(OUT, 'side', nm + '.png')); print('RT_FRAME', nm, flush=True)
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
    PL = jl(os.path.join(OUT, 'data', 'render-plan.json')); N0, N1 = PL['window']; O0, O1 = PL['oldWindow']; mf = os.path.join(OUT, 'work', 'mf'); os.makedirs(mf, exist_ok=True)
    def src(n): nm = 'r%03d' % n; return os.path.join(ART, PL['reuse'][nm]) if nm in PL['reuse'] else os.path.join(OUT, 'side', nm + '.png')
    crop = lambda a: a[0:400, 440:1080]; NEW = [crop(load(src(n))) for n in range(N0, N1 + 1)]; OLD = [crop(load(os.path.join(ART, f))) for f in PL['before']]; HOLD = 15
    seq = [0] * HOLD + list(range(len(NEW))) + [len(NEW) - 1] * HOLD; fa, fb = [], []
    for i, j in enumerate(seq):
        p = os.path.join(mf, 'a%04d.png' % i); save(NEW[j], p); fa.append(p); t = i - HOLD; jo = min(max(t, 0), len(OLD) - 1); p = os.path.join(mf, 'b%04d.png' % i); save(np.concatenate([OLD[jo], NEW[j]], 1), p); fb.append(p)       # left: before, same clock, held on its last frame
    movie(fa, os.path.join(OUT, 'foot_change_after_30fps.mp4'), 30, 640, 400); movie(fb, os.path.join(OUT, 'foot_change_before_after_30fps.mp4'), 30, 1280, 400)
    slow = [f for f in fb[HOLD - 2:HOLD + len(NEW) + 2] for _ in range(5)]; movie(slow, os.path.join(OUT, 'foot_change_before_after_slow5x.mp4'), 30, 1280, 400)
    pick = sorted(set(np.linspace(0, len(NEW) - 1, 6).round().astype(int).tolist())); save(np.concatenate([np.concatenate([NEW[j][:, 30:430] for j in pick], 1), np.concatenate([OLD[min(j, len(OLD) - 1)][:, 30:430] for j in range(len(OLD))] + [np.ones_like(NEW[0][:, 30:430])] * (len(pick) - len(OLD)), 1)], 0), os.path.join(OUT, 'foot_change_before_after.png'))
    full = []; sp = dict(PL['sparseReuse']); allf = {int(k): os.path.join(ART, v) for k, v in sp.items()}
    for n in range(N0, N1 + 1): allf[n] = src(n)
    for i, n in enumerate(sorted(allf)): p = os.path.join(mf, 'c%04d.png' % i); save(load(allf[n]), p); full.append(p)
    movie(full, os.path.join(OUT, 'side_full_retimed.mp4'), 6, 1280, 720); jd({'side_full_retimed.mp4': {'fps': 6, 'framesShown': sorted(allf), 'note': 'not evenly spaced: the reused sparse frames plus every frame of the foot change'}, 'foot_change_after_30fps.mp4': {'fps': 30, 'frames': [N0, N1], 'holdFramesAtEachEnd': HOLD},
        'foot_change_before_after_30fps.mp4': {'fps': 30, 'left': 'before: old frames %d..%d, then held' % (O0, O1), 'right': 'after: new frames %d..%d' % (N0, N1), 'holdFramesAtEachEnd': HOLD}, 'foot_change_before_after_slow5x.mp4': 'the same, every frame shown 5 times',
        'foot_change_before_after.png': {'bottomRow': 'after, new frames %s' % [N0 + j for j in pick], 'topRow': 'before, old frames %d..%d' % (O0, O1)}}, 'data/media-index.json'); print('RT_MOVIES', len(NEW), len(full), flush=True)

if MODE == 'geometry': geometry()
elif MODE == 'movies': movies()
else: render(MODE.split(','))
print('RT_DONE', MODE, flush=True)
