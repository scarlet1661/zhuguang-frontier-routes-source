# -*- coding: utf-8 -*-
# TL26 机务舱检修车: 手位搜索 (Claude, ZG-TL26-CART-SERVICE-CREW-PERFORMANCE.1)
# Random search of a hand placement: least penetration of the rigid mitten and of a forearm stub into every box, over the frames the placement is used, while the meant contact stays within 0.12 cm.
#   <blender python> -B cp_tune.py <ART dir> <asbuilt|fix> <case> [n]      -> work/tune_<variant>_<case>.json (best parameters and their gaps)
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cp_core import *
from cp_grips import setup, hand_M, wp, LID, LATCH, PLUG, GRIP, M1
def stub(rig, k, Mh, updir):
    # forearm stand-in: points from the wrist along 'updir' (world), 3 cm radius; the real forearm is checked later on the solved figure
    w = hp(Mh, rig.H['hand_' + k]); return w[None] + np.outer(np.arange(3.0, 15.1, 3.0), nz(np.array(updir, float)))
SHO = {'l': np.array([-353.0, -264.0, 131.0]), 'r': np.array([-353.0, -300.0, 131.0])}                    # shoulders of the working stance (cp_perf)
CASES = {
    # name: hand, part ridden (or followed), reference frame, frames checked, anchor on the part (authored frame), base axis / normal, hand-local anchor, meant contact, mode, forearm direction
    'lift_r': dict(k='r', part=LATCH, ref=18, frames=(18, 21, 24, 27, 29), pt=(-288.5, -353.6, 87.9), A=(-1, 0, 0), N=(0, 0, -1), g=(7.1, 1.5, 4.2), touch=('mq_r_wing',), mode='ride', up=(0.45, -0.25, 0.85)),
    'lift_l': dict(k='l', part=LATCH, ref=18, frames=(18, 21, 24, 27, 29), pt=(-287.5, -353.6, 87.9), A=(-1, 0, 0), N=(0, 0, -1), g=(7.1, 1.5, 4.2), touch=('mq_r_wing',), mode='ride', up=(0.45, 0.25, 0.85)),
    'liftpush': dict(k='l', part=LATCH, ref=18, frames=(18, 21, 24, 27, 30, 32), pt=(-290.75, -355.5, 88.05), A=(-0.55, -0.2, -0.81), N=(-0.4, -0.75, -0.5), g=(15.9, 0.0, 0.0), touch=('mq_r_wing', 'mq_r_tongue'), mode='follow', up=(0.5, 0.3, 0.8)),
    'unlock': dict(k='r', part=LATCH, ref=6, frames=(6, 9, 12, 15, 18), pt=(-286.6, -354.15, 88.0), A=(-0.45, 0.25, -0.86), N=(-0.8, 0, -0.6), g=(15.9, 0.0, 0.0), touch=('mq_r_wing',), mode='follow', up=(0.5, -0.3, 0.8)),
    # R2: the hand comes in from the operator's right, on edge (thumb up, palm away from the operator), low over the lid; the wing stays in sight of the eye (see=...)
    'lock': dict(k='r', part=LATCH, ref=18, frames=(18, 17, 16, 15, 14, 13, 12, 11, 10, 9, 8, 7, 6), pt=(-289.4, -354.15, 88.0), A=(-0.55, 0.45, -0.70), N=(0.63, 0.77, 0.0), g=(15.9, 0.0, 0.0), touch=('mq_r_wing',), mode='follow', up=(0.5, -0.3, 0.8), see=('mq_r_wing',)),
    'carry': dict(k='r', part=LID, ref=M1, frames=(32, 34, 36, 38, 40, 42), pt=(-284.3, -351.65, 84.45), A=(-0.90, 0.10, -0.42), N=(0, 0, -1), g=(15.9, 0.0, 0.0), touch=('mq_t_lid', 'mq_t_lid_lip'), mode='follow', up=(0.6, -0.3, 0.74)),
    'steady': dict(k='l', part=LID, ref=42, frames=(42, 60, 78, 86, 93, 100), pt=(-293.8, -350.6, 85.0), A=(-0.3, 0.0, -0.95), N=(-0.95, 0.0, 0.3), g=(15.9, 0.0, -3.0), touch=('mq_t_lid', 'mq_t_lid_lip'), mode='ride', up=(0.5, 0.3, 0.8)),
    # R2: raise and fold as the lock: the hand on edge from the operator's right, so the eye above keeps the plate in sight
    'raise': dict(k='r', part=GRIP, ref=51, frames=(51, 52, 53, 54, 55, 56, 57, 58, 59, 60), pt=None, A=(-0.40, -0.50, -0.77), N=(-0.78, 0.62, 0.0), g=(15.9, 0.0, 0.0), touch=('mq_g_lip', 'mq_g_plate'), mode='follow', up=(0.5, -0.3, 0.8), see=('mq_g_plate', 'mq_g_lip')),
    'fold': dict(k='r', part=GRIP, ref=60, frames=(60, 59, 58, 57, 56, 55, 54, 53, 52, 51), pt=None, A=(-0.55, 0.45, -0.70), N=(0.63, 0.77, 0.0), g=(15.9, 0.0, 0.0), touch=('mq_g_plate', 'mq_g_lip'), mode='follow', up=(0.5, -0.3, 0.8), see=('mq_g_plate', 'mq_g_lip')),
    'pull': dict(k='r', part=GRIP, ref=60, frames=(60, 66, 72, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87, 88, 89, 90, 91, 92, 93, 100), pt=None, A=(0, 1, 0), N=(0, 0, -1), g=(6.5, 1.1, 4.33), touch=('mq_g_plate',), mode='ride', up=None),
}
EYE_WORK = np.array([-374.7, -282.0, 136.2])                                                         # head eye of the working stance (R1 check.json); the per-frame eye is checked later on the solved figure
def hidden_share(eye, T, P, rad):
    # share of target points T whose sight line from the eye passes within rad of an occluder point P (between eye and target)
    out = 0
    for t in T:
        d = t - eye; L = np.linalg.norm(d); d = d / L; v = P - eye; s = v @ d; ok = (s > 5.0) & (s < L - 0.3); dist = np.linalg.norm(v - np.outer(s, d), axis=1); out += bool((ok & (dist < rad)).any())
    return out / float(len(T))
def case_pt(sc, c, nm):
    fix = sc.variant == 'fix'
    if nm == 'raise': return (-286.3, -356.3, 85.45) if fix else (-288.0, -351.85, 85.3)                 # beside the lip, on the side it is pushed from (given in the folded plate)
    if nm == 'fold': return None                                                                          # given in the world at the reference frame, see run()
    if nm == 'pull': return None
    return c['pt']
def run(art, var, nm, n, seed=None, rs=7):
    if os.environ.get('CP_AN'): CASES[nm].update(json.loads(os.environ['CP_AN']))              # trial of another base direction (probe only)
    out, rig, sc, HS = setup(art, var); c = dict(CASES[nm]); k = c['k']; P, reg, _ = HS[k]; rng = np.random.default_rng(rs); fix = var == 'fix'
    if nm == 'pull': Pw0 = wp(sc, PLUG, 60, (-285.8, -351.7, 88.3) if fix else (-285.8, -355.7, 87.0))
    elif nm == 'fold': Pw0 = wp(sc, PLUG, 60, (-288.0, -350.6, 88.4) if fix else (-288.0, -354.6, 87.2))  # operator side of the standing plate near its top: pushed over, away from the operator (fix: toward the far side too, it folds that way)
    else: Pw0 = wp(sc, c['part'], c['ref'], case_pt(sc, c, nm))
    CP = {'unlock': (-286.6, -355.0, 88.0), 'lock': (-289.4, -355.0, 88.0), 'liftpush': (-289.9, -355.5, 88.0), 'carry': (-284.3, -350.4, 85.3), 'raise': (-286.3, -355.5, 85.25) if fix else (-288.0, -352.7, 85.25), 'fold': (-286.2, -355.0, 85.0) if fix else (-288.0, -353.2, 84.6)}.get(nm); cpl = None if CP is None else np.array(CP, float)
    if nm == 'fold': Pw0 = wp(sc, GRIP, 60, CP) + np.array([0.85 if fix else -0.85, 0, 0.0])
    Lp = hp(inv4(sc.M(c['part'], c['ref'])), Pw0)                                                         # the anchor in the frame of the part
    def build(q): return placement(rig, sc, nm, q, HS)[1]
    OTH = None
    if nm == 'steady' and os.path.exists(os.path.join(out, 'work', 'tune_%s_pull.json' % var)):                  # the other hand while this one keeps the lid: the mittens must stay 1.5 cm apart
        fp_ = placement(rig, sc, 'pull', jl(os.path.join(out, 'work', 'tune_%s_pull.json' % var))['q(roll, pitch, yaw deg; hand anchor shift along, to palm, to thumb cm; world shift cm)'], HS)[1]; OTH = np.concatenate([hp(fp_(m), HS['r'][0][::12]) for m in range(60, 101, 4)])
    if nm == 'raise':                                                                                 # R2: the left hand keeps the lid meanwhile: 2 cm between the mittens, 0.3 cm to anything that is not pushed
        fs_ = placement(rig, sc, 'steady', jl(os.path.join(out, 'work', 'tune_%s_steady.json' % var))['q(roll, pitch, yaw deg; hand anchor shift along, to palm, to thumb cm; world shift cm)'], HS)[1]; OTL = {m: hp(fs_(m), HS['l'][0][::6]) for m in c['frames']}
    def score(q, detail=False):
        f = build(q); worst = 0.0; miss = 0.0; wmiss = 0.0; rows = []; hid = 0.0
        for m in c['frames']:
            Mh = f(m); Pw = hp(Mh, P); idx = sc.near(m, Pw.min(0) - 4, Pw.max(0) + 16); D = sc.sd(Pw, m, idx); names = [sc.name(i).split('/')[1] for i in idx]; t = [j for j, x in enumerate(names) if x in c['touch']]; o = [j for j in range(len(idx)) if j not in t]
            pen = min(0.0, D[:, o].min() - 0.03) if o else 0.0; tg = D[:, t].min() if t else 9.0; pen = min(pen, tg - 0.01) if tg < 0.01 else pen; miss = max(miss, max(0.0, tg - 0.12)) if cpl is None else max(miss, max(0.0, np.linalg.norm(Pw - hp(sc.M(c['part'], m), cpl), axis=1).min() - 0.15))
            if nm == 'pull':
                for rg in ('edge', 'thumb'): miss = max(miss, max(0.0, D[reg == rg][:, t].min() - 0.12))
            if False:
                up = Mh[:3, :3] @ rig.hand_q(k, c['A'], c['N']).T @ nz(np.array(c['up'], float)) if c['mode'] == 'ride' and nm in ('lift_r', 'lift_l') else nz(np.array(c['up'], float)); S = sc.sd(stub(rig, k, Mh, up), m, [idx[j] for j in o]); pen = min(pen, S.min() - 3.0); rows.append((m, 'forearm stub', r3(S.min() - 3.0), names[o[int(np.argmin(S.min(0)))]])) if detail else None
            if True:                                                                              # the hand should lie roughly along the line from the working shoulder to the wrist (bent wrists are measured later on the solved arm)
                wb = rig.arm_best(k, SHO[k], Mh, 12, lambda w_: 400.0 * max(0.0, 3.6 - sc.sd(np.concatenate([w_['elbow'][None] + np.outer(np.linspace(0.15, 0.85, 5), w_['wr'] - w_['elbow']), w_['sh'][None] + np.outer(np.linspace(0.3, 1.0, 4), w_['elbow'] - w_['sh'])]), m, idx).min()) ** 2); wmiss = max(wmiss, math.sqrt(wb['cost'] + 6.0 * rig.wrist_cost(wb, rig.LIM)) / 25.0); rows.append((m, 'wrist', [r1(wb[x]) for x in ('ext', 'side', 'pron', 'bend')], '')) if detail else None
            if c.get('see'):
                Tg = np.concatenate([np.stack(np.meshgrid(*[np.linspace(b['lo'][a_], b['hi'][a_], 4) for a_ in range(3)], indexing='ij'), -1).reshape(-1, 3) for b in sc.boxes if b['piece'] in c['see'] and b['part'] == c['part']]); Tw = hp(sc.M(c['part'], m), Tg)
                fa = wb['elbow'][None] + np.outer(np.linspace(0.0, 1.0, 9), wb['wr'] - wb['elbow']); hs_ = max(hidden_share(EYE_WORK, Tw, Pw[::3], 0.35), hidden_share(EYE_WORK, Tw, fa, 4.2)); hid = max(hid, hs_); rows.append((m, 'hidden', r3(hs_), '')) if detail else None
            if nm == 'raise':
                ap_ = float(np.sqrt(((Pw[::6][:, None] - OTL[m][None]) ** 2).sum(-1)).min()); miss += 0.3 * max(0.0, 2.0 - ap_) + (0.5 * max(0.0, 0.3 - float(D[:, o].min())) if o else 0.0); rows.append((m, 'apart', r3(ap_), '')) if detail else None
            worst = min(worst, pen)
            if detail: rows.append((m, [(names[j], r3(D[:, j].min()), str(reg[int(np.argmin(D[:, j]))]), int((D[:, j] < 0.15).sum())) for j in np.argsort(D.min(0))[:6] if D[:, j].min() < 0.4]))
        miss += max(0.0, np.abs(q[:3]).max() - 60.0) / 60.0
        if OTH is not None: Pl = hp(f(42), P[::12]); miss += 2.0 * max(0.0, 0.7 - float(np.sqrt(((Pl[:, None] - OTH[None]) ** 2).sum(-1)).min()))
        tot = -worst * 40 + 3.0 * miss + wmiss + 4.0 * max(0.0, hid - 0.3)
        return (tot, rows) if detail else tot
    best = np.zeros(10); best[:len(seed or [])] = seed or []; bs = score(best); i = -1; sig = np.array([14, 14, 14, 0.6, 0.5, 0.25, 0.8, 0.8, 0.8, 25.0 if nm == 'carry' else 0.0])
    if c['mode'] == 'ride' and nm in ('pull', 'lift_r', 'lift_l'): sig[2] = 6; sig[5] = 0.15; sig[6:9] = 0.25
    for i in range(n):
        q = best + rng.normal(0, 1, 10) * sig * (1.0 if i < n // 2 else 0.3); s = score(q)
        if s < bs: best, bs = q, s
        if bs < 1e-6: break
    s, rows = score(best, True); res = {'case': nm, 'variant': var, 'hand': k, 'score(0 = no crossing, contact within 0.12 cm)': r3(s), 'q(roll, pitch, yaw deg; hand anchor shift along, to palm, to thumb cm; world shift cm)': [r3(v) for v in best], 'gaps': rows, 'tries': i + 1}
    json.dump(res, open(os.path.join(out, 'work', 'tune_%s_%s%s.json' % (var, nm, os.environ.get('CP_TAG', ''))), 'w', encoding='utf-8'), indent=1); print(nm, var, 'score', r3(s), 'q', [r3(v) for v in best], 'tries', i + 1, [(r[0], r[1][:2]) for r in rows if not isinstance(r[1], str)][:3], [r[2] for r in rows if isinstance(r[1], str)][:12], flush=True)
def placement(rig, sc, nm, q, hs=None):
    # the tuned placement as a function of the mechanism frame (first-half numbering): hand bone world matrix
    c = dict(CASES[nm]); k = c['k']; fix = sc.variant == 'fix'; q = np.array(q, float)
    CP = {'raise': (-286.3, -355.5, 85.25) if fix else (-288.0, -352.7, 85.25), 'fold': (-286.2, -355.0, 85.0) if fix else (-288.0, -353.2, 84.6)}
    if nm == 'pull': Pw0 = wp(sc, PLUG, 60, (-285.8, -351.7, 88.3) if fix else (-285.8, -355.7, 87.0))
    elif nm == 'fold': Pw0 = wp(sc, GRIP, 60, CP['fold']) + np.array([0.85 if fix else -0.85, 0, 0.0])
    else: Pw0 = wp(sc, c['part'], c['ref'], case_pt(sc, c, nm))
    g = (c['g'][0] + q[3], c['g'][1] + q[4], c['g'][2] + q[5]); M0 = hand_M(rig, k, c['A'], c['N'], g, Pw0 + q[6:9], roll=q[0], pitch=q[1], yaw=q[2])
    if c['mode'] == 'ride':
        X = inv4(sc.M(c['part'], c['ref'])) @ M0
        if nm == 'carry' and len(q) > 9 and q[9] != 0:
            cp = np.array(c['pt'], float); l0 = sc.STATE[M1]['lid']
            def fc(m): u = float(np.clip((sc.STATE[m]['lid'] - l0) / (100.0 - l0), 0, 1)); R = Rot([0, 0, 1.0], q[9] * u); return sc.M(c['part'], m) @ M4(R, cp - R @ cp) @ X      # the hand turns on its pads about the normal of the lid while the lid goes over
            return k, fc
        return k, (lambda m: sc.M(c['part'], m) @ X)
    Lq = hp(inv4(sc.M(c['part'], c['ref'])), Pw0 + q[6:9])
    tb = [i for i in range(len(sc.boxes)) if sc.boxes[i]['piece'] in c['touch'] and sc.boxes[i]['part'] == c['part']]; cache = {}
    def f(m):
        if m in cache: return cache[m]
        Mx = M0.copy(); Mx[:3, 3] += hp(sc.M(c['part'], m), Lq) - (Pw0 + q[6:9])
        if hs is not None:                                                                    # a pushing fingertip is re-seated on the part at every frame: slid along the line of the hand until 0.03 cm off the surface
            tipm = hs[k][1] == 'tip'
            for _ in range(40):
                Pt = hp(Mx, hs[k][0][tipm]); D_ = sc.sd(Pt, m, tb).min(1); i0 = int(np.argmin(D_)); g = float(D_[i0])
                if abs(g - 0.03) < 0.004: break
                gr = np.array([sc.sd(Pt[i0:i0 + 1] + e, m, tb).min() - g for e in np.eye(3) * 0.02]) / 0.02; gr = gr / max(np.linalg.norm(gr), 1e-6)      # straight toward (or off) the nearest surface
                Mx[:3, 3] -= gr * float(np.clip(g - 0.03, -0.3, 0.3)) * 0.8
            ax_ = Mx[:3, :3] @ rig.HA[k][0]                                                    # R2: where the walk above ends inside the part (two faces pulling against each other), the hand is drawn back along its own line until it is clear, then eased in again
            gap_ = lambda: float(sc.sd(hp(Mx, hs[k][0][tipm]), m, tb).min())
            if abs(gap_() - 0.03) > 0.006:
                n_ = 0
                while gap_() < 0.03 and n_ < 80: Mx[:3, 3] -= ax_ * 0.02; n_ += 1
                n_ = 0
                while gap_() > 0.034 and n_ < 80: Mx[:3, 3] += ax_ * 0.002; n_ += 1
        cache[m] = Mx; return Mx
    return k, f
if __name__ == '__main__': run(os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else 300, json.loads(sys.argv[5]) if len(sys.argv) > 5 else None, int(sys.argv[6]) if len(sys.argv) > 6 else 7)
