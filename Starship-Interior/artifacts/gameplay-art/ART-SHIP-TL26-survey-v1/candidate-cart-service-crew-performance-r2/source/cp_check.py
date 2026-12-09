# -*- coding: utf-8 -*-
# TL26 机务舱检修车: 轮机员检修表演 —— 逐帧核对与数据导出 (Claude, ZG-TL26-CART-SERVICE-CREW-PERFORMANCE.1; rework R2: eye curve, what the eye sees of the part in hand, the locking step)
#   <blender python> -B cp_check.py <ART dir> [fix]   -> data/check.json, data/eye_curve.json, work/figure_<variant>.npz
# Every frame: mitten surface against every box of the real parts (contact where meant, crossing anywhere), the whole skinned figure against the cart and the pump, wrists and elbows, trunk over the push bar, feet and balance.
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cp_core import *
from cp_grips import setup, HOLD, M1, LID, LATCH, PLUG, GRIP
from cp_perf import SEG, MID, NF, mech_of
EYE = np.array([-371.928, -282.0, 148.622]); EYE_SRC = 'candidate-cart-relay-exchange/data/keys.json camera (service stance of its survey)'
TOUCH = {'rest': ('mq_m_discharge_elbow', 'mq_m_discharge_run', 'mq_m_socket_return'), 'unlock': ('mq_r_wing',), 'lock': ('mq_r_wing',), 'liftpush': ('mq_r_wing', 'mq_r_tongue'), 'carry': ('mq_t_lid', 'mq_t_lid_lip'), 'steady': ('mq_t_lid', 'mq_t_lid_lip'), 'raise': ('mq_g_lip', 'mq_g_plate'), 'fold': ('mq_g_lip', 'mq_g_plate'), 'pull': ('mq_g_plate', 'mq_g_lip')}
def contact_name(k, q, closing):
    # which placement the hand is in at first-half frame q
    if k == 'r': return ('lock' if closing else 'unlock') if 68 <= q <= 80 else ('carry' if 109 <= q <= 138 else (('fold' if closing else 'raise') if 147 <= q <= 156 else ('pull' if q >= 170 else None)))
    return 'liftpush' if 90 <= q <= 113 else ('steady' if q >= 134 else ('rest' if closing and 64 <= q <= 75 else None))
LOOK = np.array([-378.2, -282.0, 86.0]); HFOV = 46.0                                    # R2: the first-person camera looks at the middle of the box from the eye of the figure (data/eye_curve.json)
SEE = {'unlock': ((LATCH, 'mq_r_wing'),), 'lock': ((LATCH, 'mq_r_wing'),), 'liftpush': ((LATCH, 'mq_r_wing'), (LID, 'mq_t_lid')), 'carry': ((LID, 'mq_t_lid'), (LID, 'mq_t_lid_lip')), 'steady': ((LID, 'mq_t_lid'), (LID, 'mq_t_lid_lip')),
       'raise': ((GRIP, 'mq_g_plate'), (GRIP, 'mq_g_lip')), 'fold': ((GRIP, 'mq_g_plate'), (GRIP, 'mq_g_lip')), 'pull': ((GRIP, 'mq_g_plate'), (GRIP, 'mq_g_lip'), (PLUG, 'mq_p_body'), (PLUG, 'mq_p_key_lug'), (PLUG, 'mq_p_blade'))}
def box_surface(lo, hi, st=0.5):
    out = []
    for a in range(3):
        b, c = [x for x in range(3) if x != a]; nb, nc = [max(2, int(round((hi[x] - lo[x]) / st)) + 1) for x in (b, c)]; gb, gc = np.meshgrid(np.linspace(lo[b], hi[b], nb), np.linspace(lo[c], hi[c], nc), indexing='ij')
        for v in (lo[a], hi[a]): P = np.zeros((gb.size, 3)); P[:, a] = v; P[:, b] = gb.ravel(); P[:, c] = gc.ravel(); out.append(P)
    return np.concatenate(out)
def seen_share(eye, T, TRI):
    # share of the points T the eye reaches without crossing a triangle of TRI (n, 3, 3); Moeller-Trumbore, strict inside the segment
    if not len(TRI): return np.ones(len(T), bool)
    d = T - eye; v0 = TRI[:, 0]; e1 = TRI[:, 1] - v0; e2 = TRI[:, 2] - v0; hid = np.zeros(len(T), bool)
    for s in range(0, len(T), 64):
        dd = d[s:s + 64][:, None, :]; pv = np.cross(dd, e2[None]); det = (e1[None] * pv).sum(-1); ok = np.abs(det) > 1e-9; inv = 1.0 / np.where(ok, det, 1.0); tv = (eye - v0)[None]; u = (tv * pv).sum(-1) * inv; qv = np.cross(tv, e1[None]); v = (dd * qv).sum(-1) * inv; tt = (e2[None] * qv).sum(-1) * inv
        hid[s:s + 64] = (ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (tt > 0.02) & (tt < 0.995)).any(1)
    return ~hid
MASS = {'trunk': 0.497, 'head': 0.081, 'upperarm': 0.028, 'lowerarm': 0.016, 'hand': 0.006, 'thigh': 0.100, 'calf': 0.0465, 'foot': 0.0145}
def run(art, var):
    out, rig, sc, HS = setup(art, var); NB = rig.NB; bi = rig.bi; H = rig.H; Z = np.load(os.path.join(out, 'work', 'perf_%s.npz' % var)); DM = Z['DM']; MECH = Z['MECH']; HT = {'l': Z['HL'], 'r': Z['HR']}; MEAS = json.loads(str(Z['meas'])); INFO = json.loads(str(Z['info']))
    body_idx = np.flatnonzero(~np.isin(rig.DOM, [bi('hand_l'), bi('hand_r')])); dom = rig.DOM[body_idx]; grp = lambda j: NB[j]
    SK = np.zeros((NF, len(rig.V0), 3), np.float32); rows = []; pen_hand = {}; pen_body = {}; contact = {}; eye_d = []; bar = []; hands_apart = []; sup = []; deck = []
    trunk_b = [bi(b) for b in ('pelvis', 'spine_01', 'spine_02', 'thigh_l', 'thigh_r')]; tr_idx = np.flatnonzero(np.isin(rig.DOM, trunk_b)); bar_boxes = [i for i in range(len(sc.boxes)) if sc.boxes[i]['piece'] in ('mr_a_pushbar',)]
    sole = np.flatnonzero((rig.V0[:, 2] < 2.6) & np.isin(rig.DOM, [bi(b) for b in ('foot_l', 'ball_l', 'foot_r', 'ball_r')]))
    for p in range(NF):
        m = int(MECH[p]); q = p if p <= MID else 2 * MID - p; V = rig.skin(DM[p]); SK[p] = V; row = {'p': p, 'mech': m}
        for k in 'lr':
            P, reg, _ = HS[k]; Pw = hp(HT[k][p], P); idx = sc.near(m, Pw.min(0) - 1.5, Pw.max(0) + 1.5); D = sc.sd(Pw, m, idx) if idx else np.zeros((len(Pw), 0)); cn = contact_name(k, q, p > MID); names = [sc.boxes[i]['piece'] for i in idx]
            for j, i in enumerate(idx):
                d = float(D[:, j].min())
                if d < -0.02: r = pen_hand.setdefault((k, sc.name(i)), {'frames': 0, 'deepestCm': 0.0, 'first': p, 'last': p, 'at': []}); r['frames'] += 1; r['at'].append(p); r['deepestCm'] = min(r['deepestCm'], d); r['last'] = p
            if cn:
                t = [j for j, x in enumerate(names) if x in TOUCH[cn]]; g = float(D[:, t].min()) if t else 9.0; near_ = (D[:, t].min(1) < 0.15) if t else np.zeros(len(Pw), bool)
                c = contact.setdefault((k, cn, p > MID), {'frames': [p, p], 'gapMin': 9.0, 'gapMax': -9.0, 'samplesMin': 10 ** 6, 'regions': set(), 'thumbGapMax': -9.0}); c['frames'][1] = p; c['gapMin'] = min(c['gapMin'], g); c['gapMax'] = max(c['gapMax'], g); c['samplesMin'] = min(c['samplesMin'], int(near_.sum())); c['regions'] |= set(reg[near_].tolist())
                if cn == 'pull' and t: c['thumbGapMax'] = max(c['thumbGapMax'], float(D[reg == 'thumb'][:, t].min())); c.setdefault('edgeGapMax', -9.0); c['edgeGapMax'] = max(c['edgeGapMax'], float(D[reg == 'edge'][:, t].min()))
                row['on_' + k] = cn; row['gap_' + k] = r3(g)
        Vb = V[body_idx]; idx = sc.near(m, Vb.min(0) - 1, Vb.max(0) + 1);
        if idx:
            D = sc.sd(Vb, m, idx)
            for j, i in enumerate(idx):
                bad = D[:, j] < -0.15
                if bad.any():
                    for bn in set(dom[bad].tolist()): r = pen_body.setdefault((grp(bn), sc.name(i)), {'frames': 0, 'deepestCm': 0.0, 'first': p, 'last': p, 'at': []}); r['frames'] += 1; r['at'].append(p); r['deepestCm'] = min(r['deepestCm'], float(D[bad & (dom == bn), j].min())); r['last'] = p
        bar.append(float(sc.sd(V[tr_idx], m, bar_boxes).min())); deck.append(float(V[:, 2].min()))
        A_, B_ = hp(HT['l'][p], HS['l'][0][::7]), hp(HT['r'][p], HS['r'][0][::7]); hands_apart.append(float(np.sqrt(((A_[:, None] - B_[None]) ** 2).sum(-1)).min()))
        eye = hp(DM[p][bi('head')], H['head'] + np.array([8.5, 0.0, 8.0])); eye_d.append(eye)
        J = lambda b: hp(DM[p][bi(b)], H[b]); T = lambda b: hp(DM[p][bi(b)], rig.TL[b]); com = MASS['trunk'] * (0.6 * J('pelvis') + 0.4 * J('neck_01')) + MASS['head'] * T('head') * 0.5 + MASS['head'] * J('head') * 0.5
        for k in 'lr': com = com + MASS['upperarm'] * (J('upperarm_' + k) + J('lowerarm_' + k)) / 2 + MASS['lowerarm'] * (J('lowerarm_' + k) + J('hand_' + k)) / 2 + MASS['hand'] * T('hand_' + k) + MASS['thigh'] * (J('thigh_' + k) + J('calf_' + k)) / 2 + MASS['calf'] * (J('calf_' + k) + J('foot_' + k)) / 2 + MASS['foot'] * J('ball_' + k)
        com = com / (MASS['trunk'] + MASS['head'] + 2 * (MASS['upperarm'] + MASS['lowerarm'] + MASS['hand'] + MASS['thigh'] + MASS['calf'] + MASS['foot'])); S = V[sole]; onf = S[S[:, 2] < 0.6] if (S[:, 2] < 0.6).any() else S
        sup.append([float(com[0]), float(com[1]), float(onf[:, 0].min()), float(onf[:, 0].max()), float(onf[:, 1].min()), float(onf[:, 1].max()), float(min(com[0] - onf[:, 0].min(), onf[:, 0].max() - com[0], com[1] - onf[:, 1].min(), onf[:, 1].max() - com[1]))])
        rows.append(row)
    np.savez_compressed(os.path.join(out, 'work', 'figure_%s.npz' % var), V=SK, mech=MECH); work_ = slice(62, NF - 62)
    # ---- R2: the eye of the figure as a camera path, and what it sees of the part in hand
    E = np.array(eye_d); Es = E.copy()
    for _ in range(3): Es = np.apply_along_axis(lambda v: np.convolve(np.r_[v[0], v[0], v, v[-1], v[-1]], [1 / 16, 4 / 16, 6 / 16, 4 / 16, 1 / 16], 'valid'), 0, Es)
    Es[0], Es[-1] = E[0], E[-1]; fw = np.array([nz(LOOK - e) for e in Es]); rt = np.array([nz(np.cross(f, [0, 0, 1.0])) for f in fw]); up = np.cross(rt, fw)
    json.dump({'schema': 'tl26-cart-service-eye-curve/1', 'workOrder': 'ZG-TL26-CART-SERVICE-CREW-PERFORMANCE-R2', 'fps': 30, 'frameCount': NF, 'hfovDeg': HFOV, 'aspect': '16:9', 'units': 'ship cm, UE axes (the same frame as the bone matrices)',
               'what': 'eye position of this performance, one row per service frame: the eye point of the head (8.5 cm ahead of and 8 cm above the head joint, in the head frame), smoothed over +-6 frames; frames 0 and %d are the unsmoothed eye of the parent hold pose. The camera looks at lookAt (the middle of the relay box, fixed). forward / up are given for convenience (right = forward x world up).' % (NF - 1),
               'why': 'the figure leans further over the box than the block dummy of the survey did: its eye is %.1f..%.1f cm from the survey eye %s while working. A first-person camera kept at the survey eye sits behind and above the head, with the shoulders and upper arms against the lens (R1 previews). The posture was not raised to the survey eye: that takes about 12 deg less lean and puts the wrists at the end of their reach over the far side of the box.' % (float(np.linalg.norm(E[work_] - EYE, axis=1).min()), float(np.linalg.norm(E[work_] - EYE, axis=1).max()), EYE.tolist()),
               'head': 'the head mesh (material zones 8, 9 of the engineer) is not drawn for this camera in the author previews', 'lookAt': LOOK.tolist(), 'smoothingMaxShiftCm': r3(np.linalg.norm(Es - E, axis=1).max()), 'whileWorking(frames 62..376)': {'eyeMin': [r1(v) for v in Es[work_].min(0)], 'eyeMax': [r1(v) for v in Es[work_].max(0)]},
               'eye': np.round(Es, 3).tolist(), 'forward': np.round(fw, 5).tolist(), 'up': np.round(up, 5).tolist(), 'notVerified': 'author-side; not loaded in the engine'}, open(os.path.join(out, 'data', 'eye_curve.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=None, separators=(',', ':'))
    fig_tri = rig.TRI[~np.isin(rig.DOM[rig.TRI], [bi('head')]).any(1)]; hand_dom = {k: np.isin(rig.DOM[rig.TRI], [bi('hand_' + k)]).all(1) for k in 'lr'}; vis = {}; vis_rows = {}
    for row in rows:
        p = row['p']; m = row['mech']; q = p if p <= MID else 2 * MID - p
        for k in 'lr':
            cn = row.get('on_' + k)
            if cn not in SEE: continue
            V = SK[p].astype(float); TR = V[fig_tri]; lo_, hi_ = None, None; per = {}; tot = [0, 0]; allT = []
            for part_, pc_ in SEE[cn]:
                bx = [b for b in sc.boxes if b['part'] == part_ and b['piece'] == pc_]
                if not bx: continue
                Tw = np.concatenate([hp(sc.M(b['key'], m), box_surface(b['lo'], b['hi'])) for b in bx]); lo_ = np.minimum(Tw.min(0), Es[p]) - 0.5; hi_ = np.maximum(Tw.max(0), Es[p]) + 0.5; near = TR[(TR.max(1) >= lo_).all(1) & (TR.min(1) <= hi_).all(1)]; s_ = seen_share(Es[p], Tw, near); allT.append(Tw); per[pc_] = float(s_.mean()); tot[0] += int(s_.sum()); tot[1] += len(s_)
            share = tot[0] / float(max(tot[1], 1)); key = (k, cn, p > MID); v_ = vis.setdefault(key, {'frames': [p, p], 'min': 2.0, 'at': p, 'sum': 0.0, 'n': 0, 'pieceMin': {}}); v_['frames'][1] = p; v_['sum'] += share; v_['n'] += 1
            if share < v_['min']: v_['min'] = share; v_['at'] = p; v_['T'] = np.concatenate(allT)
            for pc_, s_ in per.items(): v_['pieceMin'][pc_] = min(v_['pieceMin'].get(pc_, 2.0), s_)
            row['seen_' + k] = r3(share)
    grp = {'right mitten': ['hand_r'], 'right forearm': ['lowerarm_r'], 'right upper arm': ['upperarm_r'], 'left mitten': ['hand_l'], 'left forearm': ['lowerarm_l'], 'left upper arm': ['upperarm_l']}; dom_t = rig.DOM[fig_tri]
    for v_ in vis.values():
        TRp = SK[v_['at']].astype(float)[fig_tri]; v_['by'] = {}
        for gn, bs_ in grp.items():
            mk = np.isin(dom_t, [bi(b) for b in bs_]).any(1); h_ = 1.0 - float(seen_share(Es[v_['at']], v_['T'], TRp[mk]).mean())
            if h_ > 0.004: v_['by'][gn] = r3(h_)
    json.dump([[r_['p'], r_.get('on_l'), r_.get('seen_l'), r_.get('on_r'), r_.get('seen_r')] for r_ in rows], open(os.path.join(out, 'work', 'seen_%s.json' % var), 'w'))
    eye_d = np.array(eye_d); sup = np.array(sup); work = slice(62, NF - 62); A = lambda k, x: np.array([mm['arm_' + k][x] for mm in MEAS])
    def rng(k, x, sl=slice(None)): v = A(k, x)[sl]; return [r1(v.min()), r1(v.max())]
    lim = rig.LIM; over = {}
    for k in 'lr':
        bend = A(k, 'elbow')
        for x in ('ext', 'side', 'pron'):
            v = A(k, x); ok = bend > 15 if x == 'pron' else np.ones(NF, bool); bad = np.flatnonzero(ok & ((v < lim[x][0]) | (v > lim[x][1])))
            if len(bad): over['%s %s' % (k, x)] = {'frames': int(len(bad)), 'first': int(bad[0]), 'last': int(bad[-1]), 'worstDeg': r1(v[bad][np.argmax(np.abs(v[bad]))]), 'limitDeg': lim[x]}
    step = {NB[j]: [r3(np.linalg.norm(np.diff(np.array([hp(DM[p][j], H[NB[j]]) for p in range(NF)]), axis=0), axis=1).max() * 30.0), int(np.argmax(np.linalg.norm(np.diff(np.array([hp(DM[p][j], H[NB[j]]) for p in range(NF)]), axis=0), axis=1)))] for j in range(len(NB)) if NB[j] in ('pelvis', 'head', 'hand_l', 'hand_r', 'lowerarm_l', 'lowerarm_r', 'foot_l', 'foot_r')}
    LK = range(358, 371); fa_el = [math.degrees(math.asin(np.clip(nz(np.array(MEAS[p]['arm_r']['elbowPos']) - hp(DM[p][bi('hand_r')], H['hand_r']))[2], -1, 1))) for p in LK]; plan = [nz((np.array(MEAS[p]['arm_r']['elbowPos']) - hp(DM[p][bi('hand_r')], H['hand_r']))[:2]) for p in LK]
    lock_block = {'rightWrist(deg; min, max over 358..370)': {x: [r1(min(MEAS[p]['arm_r'][x] for p in LK)), r1(max(MEAS[p]['arm_r'][x] for p in LK))] for x in ('ext', 'side', 'pron')}, 'rightForearmAboveHorizontalDeg(wrist to elbow; min, max)': [r1(min(fa_el)), r1(max(fa_el))],
                  'rightForearmInPlan(wrist to elbow, unit x y; +x = toward the operator, -y = to the operator right)': [[r3(v) for v in plan[0]], [r3(v) for v in plan[-1]]], 'handsApartCm(min over 348..376)': r3(min(hands_apart[348:377])), 'handsApartAtFrame': int(348 + np.argmin(hands_apart[348:377])),
                  'leftHand': 'lets the lid down by the wing end to frame 348, lifts off, rests on %s from frame 363 to 374 (contact row: rest), then goes back with the right hand' % str(Z['restOn']), 'rightHandFastestCmPerS(frames 329..376)': r1(max(np.linalg.norm(hp(DM[p + 1][bi('hand_r')], H['hand_r']) - hp(DM[p][bi('hand_r')], H['hand_r'])) for p in range(329, 376)) * 30.0)}
    FEET = [bi(b) for b in ('foot_l', 'ball_l', 'foot_r', 'ball_r')]; BCF = np.array(jl(os.path.join(art, 'candidate-cart-operator-body-contact', 'data', 'operator_body_contact.json'))['frames'][HOLD], float)
    planted = [p for p in range(NF) if all(np.array_equal(DM[p][j], DM[60][j]) for j in FEET)]
    chk = {'schema': 'tl26-cart-service-crew-performance-check/1', 'variant': var, 'method': 'numpy on the skinned LOD0 engineer (linear blend, %d vertices; mitten surfaces sampled every 0.3 cm) against every piece of the cart, pump module and box as boxes in the frame of its part (%d boxes; rounded pieces by their bounds, which is on the safe side); author-side, not a client run' % (len(rig.V0), len(sc.boxes)),
           'frames': NF, 'fps': 30, 'seconds': r3((NF - 1) / 30.0),
           'entryAndExit': {'frame0EqualsParentHoldFrame': bool(np.array_equal(DM[0], BCF)), 'lastFrameEqualsParentHoldFrame': bool(np.array_equal(DM[-1], BCF)), 'parentHoldFrame': HOLD, 'parentStillFrames(same pose value for value)': [INFO['parentStillFrames'][0], INFO['parentStillFrames'][-1]], 'fastestCmPerS': step},
           'contacts': [{'hand': k, 'placement': cn, 'half': 'closing' if cl else 'opening', 'frames': c['frames'], 'gapToPartCm(min, max)': [r3(c['gapMin']), r3(c['gapMax'])], 'mittenSamplesWithin0.15Cm(min)': c['samplesMin'], 'mittenRegions': sorted(c['regions']), **({'thumbToPlateMaxGapCm': r3(c['thumbGapMax']), 'forefingerEdgeToPlateMaxGapCm': r3(c['edgeGapMax'])} if cn == 'pull' else {})} for (k, cn, cl), c in sorted(contact.items(), key=lambda kv: kv[1]['frames'][0])],
           'mittenCrossings(deeper than 0.02 cm)': [{'hand': k, 'piece': nm, **{a: (r3(b) if isinstance(b, float) else b) for a, b in r.items()}} for (k, nm), r in sorted(pen_hand.items(), key=lambda kv: kv[1]['deepestCm'])],
           'bodyCrossings(deeper than 0.15 cm, arms, trunk, legs)': [{'bodyPart': b, 'piece': nm, **{a: (r3(c_) if isinstance(c_, float) else c_) for a, c_ in r.items()}} for (b, nm), r in sorted(pen_body.items(), key=lambda kv: kv[1]['deepestCm'])],
           'wrists(deg; whole performance / while working, frames 62..376)': {k: {'extension(+)/flexion(-)': [rng(k, 'ext'), rng(k, 'ext', work)], 'ulnar(+)/radial(-)': [rng(k, 'side'), rng(k, 'side', work)], 'pronation(+)/supination(-)': [rng(k, 'pron'), rng(k, 'pron', work)], 'elbowBend': rng(k, 'elbow'), 'reach(1 = straight)': rng(k, 'reach')} for k in 'lr'}, 'limitsUsedDeg': lim, 'beyondLimits': over,
           'leftHandOnTheOpenLid': {'frames': [134, NF - 1 - 134], 'seconds': r3((NF - 1 - 2 * 134) / 30.0), 'note': 'the lid rests over centre on its hinge knuckles at 100 deg (relay-exchange constraints); the left fingertips keep it there while the right hand works'},
           'bothHandsOnTheLid(hand-overs)': [[109, 113], [134, 138], [NF - 1 - 138, NF - 1 - 134], [NF - 1 - 113, NF - 1 - 109]], 'handsApartMinCm': r3(min(hands_apart)), 'handsApartAtFrame': int(np.argmin(hands_apart)),
           'trunkOverThePushBar': {'minGapCm': r3(min(bar)), 'atFrame': int(np.argmin(bar)), 'note': 'pelvis, spine and thighs of the skinned figure to the bar (bar by its bounds)'},
           'feet': {'steps': 'left foot frames 8..24, right foot 24..40 on the way in; right 398..414, left 414..430 on the way out; flat-footed, 3 cm lift', 'bothFeetPlantedFrames': [planted[0], planted[-1]] if planted else None, 'lowestPointCm(deck = 0)': r3(min(deck)), 'footBonesAtFrame0EqualParent': bool(all(np.array_equal(DM[0][j], BCF[j]) for j in FEET))},
           'balance': {'method': 'centre of mass from segment shares (trunk 0.497, head 0.081, upper arm 0.028, forearm 0.016, hand 0.006, thigh 0.100, shank 0.0465, foot 0.0145) over the bounds of the soles on the deck', 'marginInsideTheSolesCm(min while working)': r3(sup[work, 6].min()), 'atFrame': int(62 + np.argmin(sup[work, 6])), 'comAheadOfAnklesCm(while working)': r3(float(np.mean(sup[work, 3] - sup[work, 0])) and float(np.mean(hp(DM[100][bi('foot_l')], H['foot_l'])[0] - sup[work, 0])))},
           'whatTheEyeSeesOfThePartInHand': {'method': 'every contact frame: points every 0.5 cm on the faces of the part being worked, straight lines from the eye of data/eye_curve.json at that frame, hidden when the line crosses the skinned figure (arms, mittens, trunk; head not drawn). Other parts are not counted as cover here. Share of points seen; 0 would mean the figure hides the part completely.',
                                             'contacts': [{'hand': k, 'placement': cn, 'half': 'closing' if cl else 'opening', 'frames': v_['frames'], 'seenShare(min, mean)': [r3(v_['min']), r3(v_['sum'] / v_['n'])], 'minAtFrame': v_['at'], 'hiddenAtThatFrameBy(share of the points, each limb alone)': v_['by'], 'perPieceMin': {a: r3(b) for a, b in v_['pieceMin'].items()}} for (k, cn, cl), v_ in sorted(vis.items(), key=lambda kv: kv[1]['frames'][0])],
                                             'leastSeenShare': r3(min(v_['min'] for v_ in vis.values())), 'everyContactFrameShowsPartOfThePart': bool(min(v_['min'] for v_ in vis.values()) > 0.0)},
           'lockingStep(frames 348..376)': lock_block,
           'eye': {'chosen': 'the camera follows the eye of the figure: data/eye_curve.json (the posture was not raised to the survey eye)', 'surveyEye': EYE.tolist(), 'from': EYE_SRC, 'headEyeWhileWorking': [r1(v) for v in eye_d[150]], 'distanceCm(min, max, frames 62..376)': [r1(np.linalg.norm(eye_d[work] - EYE, axis=1).min()), r1(np.linalg.norm(eye_d[work] - EYE, axis=1).max())], 'note': 'eye point taken 8.5 cm ahead of and 8 cm above the head joint'}}
    json.dump(chk, open(os.path.join(out, 'data', 'check.json' if var == 'fix' else 'check_%s.json' % var), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
    print('CHECK', json.dumps({k: chk[k] for k in ('entryAndExit', 'contacts', 'mittenCrossings(deeper than 0.02 cm)', 'bodyCrossings(deeper than 0.15 cm, arms, trunk, legs)', 'beyondLimits', 'handsApartMinCm', 'handsApartAtFrame', 'trunkOverThePushBar', 'feet', 'balance', 'eye')}, ensure_ascii=False)[:9000], flush=True)
if __name__ == '__main__': run(os.path.abspath(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else 'fix')
