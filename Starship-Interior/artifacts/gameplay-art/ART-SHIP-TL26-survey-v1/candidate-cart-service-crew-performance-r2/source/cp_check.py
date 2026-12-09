# -*- coding: utf-8 -*-
# TL26 机务舱检修车: 轮机员检修表演 —— 逐帧核对与数据导出 (Claude, ZG-TL26-CART-SERVICE-CREW-PERFORMANCE.1)
#   <blender python> -B cp_check.py <ART dir> [fix]   -> data/check.json, data/crew_performance.json, data/performance_clock.json, data/mechanism_fix.json, work/figure_<variant>.npz
# Every frame: mitten surface against every box of the real parts (contact where meant, crossing anywhere), the whole skinned figure against the cart and the pump, wrists and elbows, trunk over the push bar, feet and balance.
import sys, os, json, math
sys.dont_write_bytecode = True
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cp_core import *
from cp_grips import setup, HOLD, M1, LID, LATCH, PLUG, GRIP
from cp_perf import SEG, MID, NF, mech_of
EYE = np.array([-371.928, -282.0, 148.622]); EYE_SRC = 'candidate-cart-relay-exchange/data/keys.json camera (service stance of its survey)'
TOUCH = {'rest': ('mr_a_pushbar',), 'unlock': ('mq_r_wing',), 'lock': ('mq_r_wing',), 'liftpush': ('mq_r_wing', 'mq_r_tongue'), 'carry': ('mq_t_lid', 'mq_t_lid_lip'), 'steady': ('mq_t_lid', 'mq_t_lid_lip'), 'raise': ('mq_g_lip', 'mq_g_plate'), 'fold': ('mq_g_lip', 'mq_g_plate'), 'pull': ('mq_g_plate', 'mq_g_lip')}
def contact_name(k, q, closing):
    # which placement the hand is in at first-half frame q
    if k == 'r': return ('lock' if closing else 'unlock') if 68 <= q <= 80 else ('carry' if 111 <= q <= 138 else (('fold' if closing else 'raise') if 147 <= q <= 156 else ('pull' if q >= 170 else None)))
    return 'liftpush' if 90 <= q <= 115 else ('steady' if q >= 134 else ('rest' if closing and 64 <= q <= 76 else None))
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
    np.savez_compressed(os.path.join(out, 'work', 'figure_%s.npz' % var), V=SK, mech=MECH)
    eye_d = np.array(eye_d); sup = np.array(sup); work = slice(62, NF - 62); A = lambda k, x: np.array([mm['arm_' + k][x] for mm in MEAS])
    def rng(k, x, sl=slice(None)): v = A(k, x)[sl]; return [r1(v.min()), r1(v.max())]
    lim = rig.LIM; over = {}
    for k in 'lr':
        bend = A(k, 'elbow')
        for x in ('ext', 'side', 'pron'):
            v = A(k, x); ok = bend > 15 if x == 'pron' else np.ones(NF, bool); bad = np.flatnonzero(ok & ((v < lim[x][0]) | (v > lim[x][1])))
            if len(bad): over['%s %s' % (k, x)] = {'frames': int(len(bad)), 'first': int(bad[0]), 'last': int(bad[-1]), 'worstDeg': r1(v[bad][np.argmax(np.abs(v[bad]))]), 'limitDeg': lim[x]}
    step = {NB[j]: [r3(np.linalg.norm(np.diff(np.array([hp(DM[p][j], H[NB[j]]) for p in range(NF)]), axis=0), axis=1).max() * 30.0), int(np.argmax(np.linalg.norm(np.diff(np.array([hp(DM[p][j], H[NB[j]]) for p in range(NF)]), axis=0), axis=1)))] for j in range(len(NB)) if NB[j] in ('pelvis', 'head', 'hand_l', 'hand_r', 'lowerarm_l', 'lowerarm_r', 'foot_l', 'foot_r')}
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
           'bothHandsOnTheLid(hand-overs)': [[111, 115], [134, 138], [NF - 1 - 138, NF - 1 - 134], [NF - 1 - 115, NF - 1 - 111]], 'handsApartMinCm': r3(min(hands_apart)), 'handsApartAtFrame': int(np.argmin(hands_apart)),
           'trunkOverThePushBar': {'minGapCm': r3(min(bar)), 'atFrame': int(np.argmin(bar)), 'note': 'pelvis, spine and thighs of the skinned figure to the bar (bar by its bounds)'},
           'feet': {'steps': 'left foot frames 8..24, right foot 24..40 on the way in; right 398..414, left 414..430 on the way out; flat-footed, 3 cm lift', 'bothFeetPlantedFrames': [planted[0], planted[-1]] if planted else None, 'lowestPointCm(deck = 0)': r3(min(deck)), 'footBonesAtFrame0EqualParent': bool(all(np.array_equal(DM[0][j], BCF[j]) for j in FEET))},
           'balance': {'method': 'centre of mass from segment shares (trunk 0.497, head 0.081, upper arm 0.028, forearm 0.016, hand 0.006, thigh 0.100, shank 0.0465, foot 0.0145) over the bounds of the soles on the deck', 'marginInsideTheSolesCm(min while working)': r3(sup[work, 6].min()), 'atFrame': int(62 + np.argmin(sup[work, 6])), 'comAheadOfAnklesCm(while working)': r3(float(np.mean(sup[work, 3] - sup[work, 0])) and float(np.mean(hp(DM[100][bi('foot_l')], H['foot_l'])[0] - sup[work, 0])))},
           'eye': {'surveyEye': EYE.tolist(), 'from': EYE_SRC, 'headEyeWhileWorking': [r1(v) for v in eye_d[150]], 'distanceCm(min, max, frames 62..376)': [r1(np.linalg.norm(eye_d[work] - EYE, axis=1).min()), r1(np.linalg.norm(eye_d[work] - EYE, axis=1).max())], 'note': 'eye point taken 8.5 cm ahead of and 8 cm above the head joint'}}
    json.dump(chk, open(os.path.join(out, 'data', 'check.json' if var == 'fix' else 'check_%s.json' % var), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
    print('CHECK', json.dumps({k: chk[k] for k in ('entryAndExit', 'contacts', 'mittenCrossings(deeper than 0.02 cm)', 'bodyCrossings(deeper than 0.15 cm, arms, trunk, legs)', 'beyondLimits', 'handsApartMinCm', 'handsApartAtFrame', 'trunkOverThePushBar', 'feet', 'balance', 'eye')}, ensure_ascii=False)[:9000], flush=True)
if __name__ == '__main__': run(os.path.abspath(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else 'fix')
