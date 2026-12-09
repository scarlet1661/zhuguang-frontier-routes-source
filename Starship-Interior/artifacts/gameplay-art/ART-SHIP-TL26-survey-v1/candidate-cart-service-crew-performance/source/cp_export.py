# -*- coding: utf-8 -*-
# TL26 机务舱检修车: 轮机员检修表演 —— 工程可读数据导出 (Claude, ZG-TL26-CART-SERVICE-CREW-PERFORMANCE.1)
#   <blender python> -B cp_export.py <ART dir>   -> data/crew_performance.json, data/performance_clock.json, data/mechanism_fix.json, data/hand_placements.json, data/asbuilt_blocker.json
# Needs work/perf_fix.npz (cp_perf.py) and work/tune_*.json (cp_tune.py). Author-side numpy; not a client run. Frozen packages are only read.
import sys, os, json, math, hashlib
sys.dont_write_bytecode = True
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cp_core import *
from cp_grips import setup, HOLD, M1, LID, LATCH, PLUG, GRIP
from cp_perf import SEG, MID, NF, mech_of
from cp_tune import CASES
QKEY = 'q(roll, pitch, yaw deg; hand anchor shift along, to palm, to thumb cm; world shift cm)'
def sha(p):
    h = hashlib.sha256(); h.update(open(p, 'rb').read()); return h.hexdigest()
def dump(o, p, indent=1):
    json.dump(o, open(p, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=indent, separators=None if indent else (',', ':'))
def grid(lo, hi, st=0.2):
    ax = [np.linspace(a, b, max(2, int(round((b - a) / st)) + 1)) for a, b in zip(lo, hi)]; return np.stack(np.meshgrid(*ax, indexing='ij'), -1).reshape(-1, 3)
def run(art):
    out, rig, sc, HS = setup(art, 'fix'); NB = rig.NB; bi = rig.bi; H = rig.H; Z = np.load(os.path.join(out, 'work', 'perf_fix.npz')); DM = Z['DM']; MECH = Z['MECH']; INFO = json.loads(str(Z['info'])); rel = lambda *a: '/'.join(a)
    BCp = os.path.join(art, 'candidate-cart-operator-body-contact', 'data', 'operator_body_contact.json'); RTp = os.path.join(art, 'candidate-cart-operator-retime', 'data', 'cycle_retimed.json'); RXp = os.path.join(art, 'candidate-cart-relay-exchange', 'data', 'relay_exchange.json'); CNp = os.path.join(art, 'candidate-cart-relay-exchange', 'data', 'constraints.json')
    BC = jl(BCp); H0 = np.array(BC['frames'][HOLD], float); assert np.array_equal(DM[0], H0) and np.array_equal(DM[-1], H0)
    SRC = {'operator238': {'file': 'candidate-cart-operator-body-contact/data/operator_body_contact.json', 'sha256': sha(BCp), 'use': 'frames[n] for every frame of the 238 clock, value for value'},
           'clock238AndCartParts': {'file': 'candidate-cart-operator-retime/data/cycle_retimed.json', 'sha256': sha(RTp), 'use': 'mechanism.frames[n] (cart, castors, floor lock, hooks, module) and the skeleton, value for value'},
           'boxParts201': {'file': 'candidate-cart-relay-exchange/data/relay_exchange.json', 'sha256': sha(RXp), 'use': 'frames[m].local of the lid, the latch and the plug, value for value; the grip plate only under the proposed change (data/mechanism_fix.json)'},
           'interlocks': {'file': 'candidate-cart-relay-exchange/data/constraints.json', 'sha256': sha(CNp)}}
    # ---- bone matrices
    dump({'schema': 'tl26-cart-service-crew-performance/1', 'workOrder': 'ZG-TL26-CART-SERVICE-CREW-PERFORMANCE', 'matrix': BC['matrix'], 'fps': 30.0, 'frameCount': NF, 'seconds': r3((NF - 1) / 30.0), 'bones': NB,
          'clock': 'performance frame p at p / fps seconds after the 238 clock has stopped on frame %d; see data/performance_clock.json. frames[0] and frames[%d] are frame %d of %s, value for value' % (HOLD, NF - 1, HOLD, SRC['operator238']['file']),
          'skeleton': 'unchanged: bones, parents and bind matrices of ' + SRC['clock238AndCartParts']['file'] + ' (operator.skeleton); no bone added, the mittens have no finger bones', 'mechanismFrame': [int(m) for m in MECH],
          'frames': np.round(DM, 6).tolist()}, os.path.join(out, 'data', 'crew_performance.json'), 0)
    # ---- where the two halves show the same pose (turning back is allowed there)
    KEYB = [b for b in NB if b != 'root']; pos = lambda p: np.array([hp(DM[p][bi(b)], H[b]) for b in KEYB] + [hp(DM[p][bi('hand_' + k)], rig.TL['hand_' + k]) for k in 'lr'])
    dif = np.array([np.linalg.norm(pos(p) - pos(NF - 1 - p), axis=1).max() for p in range(MID + 1)]); same = dif <= 1.0; TRIG = 210
    def nxt(p):
        q = p
        while q < MID and not same[q]: q += 1
        return q
    runs = []; a = None
    for p in range(MID + 1):
        if same[p] and a is None: a = p
        if (not same[p] or p == MID) and a is not None: runs.append([a, p if same[p] else p - 1]); a = None
    seg_of = lambda p: next(n for n, s, e in SEG if s <= p <= e)
    clock = {'schema': 'tl26-cart-service-crew-clock/1', 'workOrder': 'ZG-TL26-CART-SERVICE-CREW-PERFORMANCE', 'fps': 30.0, 'sources': SRC,
             'why': 'the 238 clock keeps the floor lock down over frames 76..145 (2.3 s) and the service takes %.2f s here (the mechanism alone 6.67 s); the 238 clock is therefore stopped on a still frame while the service runs, and no frame of it is changed or re-timed' % ((NF - 1) / 30.0),
             'hold': {'parentFrame': HOLD, 'parentStillFrames': [INFO['parentStillFrames'][0], INFO['parentStillFrames'][-1]], 'note': 'operator frames %d..%d of the 238 clock are one pose, value for value (hands off the bar since frame 90, next reach for the bar from 114); the floor lock has been set since frame 76 and is lifted at 145; every cart part keeps its frame-%d matrix during the hold' % (INFO['parentStillFrames'][0], INFO['parentStillFrames'][-1], HOLD)},
             'combinedTimeline(normal speed)': [{'frames': [0, HOLD], 'plays': 'parent', 'parentFrames': [0, HOLD], 'count': HOLD + 1}, {'frames': [HOLD + 1, HOLD + NF - 1], 'plays': 'service', 'parentFrame': HOLD, 'serviceFrames': [1, NF - 1], 'count': NF - 1}, {'frames': [HOLD + NF, HOLD + NF + 237 - HOLD - 1], 'plays': 'parent', 'parentFrames': [HOLD + 1, 237], 'count': 237 - HOLD}],
             'combinedFrameCount': 238 + NF - 1, 'combinedSeconds': r3((238 + NF - 2) / 30.0),
             'map': 'combined frame c: c <= %d -> parent c; %d < c <= %d -> parent %d with service frame c - %d; c > %d -> parent c - %d. Without a service the parent plays 0..237 as before.' % (HOLD, HOLD, HOLD + NF - 1, HOLD, HOLD, HOLD + NF - 1, NF - 1),
             'service': {'frameCount': NF, 'seconds': r3((NF - 1) / 30.0), 'operator': 'data/crew_performance.json frames[p]', 'boxParts': 'relay_exchange.json frames[mechanismFrame[p]].local; world = module matrix of parent frame %d x local' % HOLD, 'mirror': 'service frames p and %d - p show the same state of the box parts' % (NF - 1),
                         'segments(first half; the second half is the mirror in time, with fold for raise and lock for unlock)': [{'name': n, 'frames': [s, e], 'seconds': [r3(s / 30.0), r3(e / 30.0)], 'mechanismFrames': [mech_of(s), mech_of(e)]} for n, s, e in SEG],
                         'segments(second half)': [{'name': n, 'frames': [s, e], 'mechanismFrames': [mech_of(s), mech_of(e)]} for n, s, e in (('hold: look', 219, 235), ('turn the plug back, key lug over the key slot', 235, 250), ('push the plug home', 250, 268), ('right hand lets go of the grip', 268, 282), ('push the grip over', 282, 291), ('right hand to the lip of the lid', 291, 300), ('left hand from the lid to the wing end (both hands on)', 300, 313), ('right hand lets the lid down onto the left', 313, 323), ('right hand leaves; left lowers the lid by the wing end', 323, 348), ('left hand leaves', 348, 358), ('lock: push the wing back a quarter turn', 358, 370), ('hands back, straighten up', 370, 398), ('step out: right foot', 398, 414), ('step out: left foot', 414, 430), ('stand', 430, 438))],
                         'mechanismFrame': [int(m) for m in MECH]},
             'exchange': {'serviceFrame': TRIG, 'mechanismFrame': mech_of(TRIG), 'what': 'trigger only: the plug is out, turned over, key lug and blades toward the eye; the engine swaps the old unit for the new one on the same mesh at this frame. There is no second part, no put-down and no hand-over of an old unit in this animation, and nothing is taken from or put into any store.', 'firesOnce': 'on the forward pass only; a service that was turned back before frame %d has exchanged nothing' % TRIG},
             'lettingGoOrTurningBack': {'rule': 'at service frame p < %d: play forward to r = the next frame listed in sameAsMirror (r = p when p is listed), jump to frame %d - r and play forward to %d. The two frames show the same box state and the same body pose within the stated distance; blend the jump over 4 frames.' % (TRIG, NF - 1, NF - 1),
                                         'fromFrame210On': 'the exchange has fired: always play forward to the end',
                                         'secondHalf': 'no turning back (re-opening) inside the second half: it always runs to frame %d; a new service starts again from frame 0' % (NF - 1),
                                         'sameAsMirror(frame ranges of the first half)': runs, 'tolerance': 'largest distance between the same joint (or fingertip) at p and at %d - p: 1.0 cm or less inside the ranges' % (NF - 1), 'largestWaitFrames': int(max(nxt(p) - p for p in range(TRIG))), 'largestDifferenceCmPerFrame': [r3(v) for v in dif],
                                         'whyNotEverywhere': 'unlocking pushes the far end of the wing, locking pushes the other end; tipping the grip up and pushing it over use different sides of the plate. Inside those moves the hand first finishes the push it has begun (the part comes to its stop), then goes back by the mirror.',
                                         'whereTheHandsAre': [{'frames': [0, 62], 'state': 'nothing touched: step back out by the mirror at once'}, {'frames': [62, 80], 'state': 'wing being pushed: finish to the release stop, then the mirror pushes it back to locked'}, {'frames': [80, 138], 'state': 'lid in the left or right fingertips: the mirror lowers it the way it came up, always one hand under it'}, {'frames': [138, 170], 'state': 'left fingertips keep the lid; right hand at the grip plate'}, {'frames': [170, TRIG], 'state': 'plug wedged in the web of the right thumb: the mirror turns it back and seats it'}]},
             'resume': {'condition': 'service frame %d reached: knob 0 (locked), lid 0, grip 0, plug lift 0, operator pose = parent frame %d value for value; only then does the 238 clock go on to frame %d' % (NF - 1, HOLD, HOLD + 1), 'heldBy': 'procedure (engine latch)'},
             'procedureLatches(engine must hold these; no part does)': [
                 'start of the service only while the 238 clock stands on frame %d (floor lock set since 76, both hands off the bar)' % HOLD, 'the 238 clock stays on frame %d while the service frame is not 0 or %d' % (HOLD, NF - 1), 'the 238 clock leaves the parked window only with knob 0, lid 0, grip 0, plug lift 0 (relay-exchange constraints, parking rule 2: an open lid would not hit the room, so nothing physical stops the cart)',
                 'the plug is lifted only by the standing grip (constraints step 4)', 'the exchange trigger fires once, at service frame %d, forward pass' % TRIG, 'no detent holds the knob at 0 or -90 and nothing holds the lid shut but the tongue: the engine keeps the parts on their frame between services'],
             'hardwareStops(modelled parts; tested in candidate-cart-relay-exchange/data/check.json, sweeps 7..13)': [
                 'lid cannot rise with the knob locked: tongue under the keeper hood (meets it at lid 2.25 deg)', 'knob range: keeper cheek 2 deg past locked, release stop post 1 deg past released', 'lid open stop at 100 deg on its hinge knuckles (rests over centre; no stay)', 'lid cannot shut on a standing grip, on a plug that is not home (stops at 6 deg on a plug 1 cm high) or with the tongue in the locked direction (lands on the hood at 13 deg)',
                 'plug turned end for end does not seat: key lug lands on the plain guide 2.2 cm high', 'plug seat: blades 0.5 cm deep in the socket slots'],
             'notVerified': 'author-side data; not loaded or played in the engine'}
    dump(clock, os.path.join(out, 'data', 'performance_clock.json'))
    # ---- the proposed change of the grip plate, and what it does to the old interlocks
    gi = [i for i in range(len(sc.boxes)) if sc.boxes[i]['part'] != GRIP and sc.boxes[i]['piece'] != 'mq_p_grip_ear']; P_loc = np.concatenate([grid(lo, hi) for _, lo, hi in sc.FIX_GRIP]); sweep = {}
    for m in range(0, 201):
        Pw = hp(sc.M(GRIP, m), P_loc); idx = [i for i in sc.near(m, Pw.min(0) - 1, Pw.max(0) + 1) if i in set(gi)]
        if not idx: continue
        D = sc.sd(Pw, m, idx)
        for j, i in enumerate(idx): nm = sc.name(i); d = float(D[:, j].min()); r = sweep.setdefault(nm, [9.0, m]); sweep[nm] = [d, m] if d < r[0] else r
    stand = hp(sc.M(GRIP, 60), P_loc); li = [i for i in range(len(sc.boxes)) if sc.boxes[i]['part'] == LID]; stop = None
    for m in range(42, 17, -1):
        if sc.sd(stand, m, li).min() < 0: stop = m; break
    asb = {'plate': 'mq_g_plate 2.8 cm tall when standing, hinge line on the middle of the plug (module y -355.5, z 84.8), folds toward the operator; old ear mq_p_grip_lug', 'source': 'candidate-cart-relay-exchange/data/pieces_relay.npz, part ' + GRIP}
    fix = {'schema': 'tl26-cart-service-grip-change/1', 'workOrder': 'ZG-TL26-CART-SERVICE-CREW-PERFORMANCE', 'status': 'PROPOSED by the art author; the as-built plate cannot be held by the real mitten (data/asbuilt_blocker.json). Not built as an asset, not in the engine.',
           'unchanged': 'cart, module, box, lid, latch, plug body, blades, key lug, seat and every matrix of the lid, the latch and the plug in relay_exchange.json', 'asBuilt': asb,
           'change(module frame, cm)': {'hingeLine': {'point': sc.FIX_HINGE.tolist(), 'axis': [1, 0, 0]}, 'folds': 'away from the operator (gripDeg 0 lying on the plug, 90 standing at the operator-side edge of the plug)', 'plateStandingHeightCm': 4.0,
                                       'pieces(folded, boxes lo..hi)': [{'part': GRIP, 'piece': pc, 'lo': list(lo), 'hi': list(hi)} for pc, lo, hi in sc.FIX_GRIP] + [{'part': PLUG, 'piece': pc, 'lo': list(lo), 'hi': list(hi), 'replaces': 'mq_p_grip_lug'} for pc, lo, hi in sc.FIX_EARS],
                                       'geometryFile': 'data/pieces_fix.npz (pieces_relay.npz with these boxes in place of the old plate and ear; author preview geometry, same materials zone)'},
           'gripLocalMatrix': 'local[grip](m) = local[plug](m) x rotation about the hinge line by -gripDeg(m); gripDeg(m) as in relay_exchange.json frames[m].state.grip', 'gripLocal(201 frames)': [np.round(sc.LOC[m][GRIP], 6).tolist() for m in range(201)],
           'check(author numpy, plate sampled every 0.2 cm against every other box, all 201 frames)': {'closestOtherPieces(cm, at mechanism frame)': {k: [r3(v[0]), v[1]] for k, v in sorted(sweep.items(), key=lambda kv: kv[1][0])[:8]},
                                                                                           'lidOnAStandingPlate': {'lidStopsAtMechanismFrame': stop, 'lidDeg': None if stop is None else r1(sc.STATE[stop]['lid']), 'asBuiltWas': 'lid stops at 24 deg (sweep 10)'}},
           'notVerified': ['no FBX of the changed plate', 'the seven sweeps of relay-exchange check.json were not re-run on the changed plate except the two above', 'engine']}
    dump(fix, os.path.join(out, 'data', 'mechanism_fix.json'))
    # ---- placements
    T = {nm: jl(os.path.join(out, 'work', 'tune_fix_%s.json' % nm)) for nm in ('unlock', 'liftpush', 'carry', 'steady', 'raise', 'pull', 'fold', 'lock')}
    WHAT = {'unlock': 'right fingertip pads on the operator-side face of the far end of the wing: push away, the wing turns a quarter', 'lock': 'right fingertip pads on the other end of the wing: push it back', 'liftpush': 'left fingertips in the corner under the operator end of the released wing: push up and over, the lid comes up on the wing',
            'carry': 'right fingertips under the lip of the half-open lid from the operator side: push it over to its stop (the hand turns on its pads as the lid goes over)', 'steady': 'left fingertips on the lip of the open lid, left end: keep it against its stop while the right hand works', 'raise': 'right fingertip under the lip of the folded plate: tip it upright',
            'fold': 'right fingertips on the operator side of the standing plate: push it over', 'pull': 'standing plate wedged in the web between thumb lobe and forefinger edge of the right mitten, palm down, thumb on the operator side: pull up, turn the forearm to show the underside, turn back, push home'}
    dump({'schema': 'tl26-cart-service-placements/1', 'method': 'each placement is a rigid pose of the hand bone given relative to a part (ride: fixed to the part; follow: slides with the part and is re-seated 0.03 cm off its surface every frame), found by random search for no crossing; source/cp_tune.py', 'handFrame': 'hand-local (along the mitten, toward the palm, toward the thumb), cm',
          'mitten': {'lengthCm': 16.7, 'widthCm': 8.65, 'thicknessCm(forefinger edge, centre, heel, tip)': [2.8, 3.8, 4.6, 1.6], 'thumbLobe': 'about 3 cm, splayed in the plane of the palm, web opening about 45 deg; no finger or thumb bones: the mitten is rigid on the hand bone'},
          'placements': [{'name': nm, 'hand': CASES[nm]['k'], 'ridesOrFollows': CASES[nm]['part'], 'mode': CASES[nm]['mode'], 'mechanismFrames': [min(CASES[nm]['frames']), max(CASES[nm]['frames'])], 'what': WHAT[nm], 'touches': list(CASES[nm]['touch']), QKEY: T[nm][QKEY], 'searchScore(0 = ideal)': T[nm]['score(0 = no crossing, contact within 0.12 cm)']} for nm in T]}, os.path.join(out, 'data', 'hand_placements.json'))
    # ---- as-built blocker
    ab = jl(os.path.join(out, 'work', 'tune_asbuilt_pull.json')); o2, r2, s2, HS2 = setup(art, 'asbuilt'); bx = lambda sc_, part, pc: [b for b in sc_.boxes if b['part'] == part and b['piece'] == pc]
    dump({'schema': 'tl26-cart-service-asbuilt-blocker/1', 'question': 'can the real mitten (rigid, no finger bones) hold the as-built grip plate of the plug and turn the plug over?', 'answer': 'no pose found without crossing a part',
          'measured(cm)': {'plateStandingAboveTheBoxRim': 2.0, 'plateTall': 2.8, 'wellInsideTheBox(wide x deep)': [12.0, 10.0], 'plateToTheOpenLid': 4.8, 'mittenWidth': 8.65, 'mittenThicknessAtTheThumbWeb': 3.8, 'thumbLobeLength': 3.0, 'webOpeningDeg': 45},
          'whatBlocks': ['only 2 cm of plate stand above the rim: the web of the thumb reaches it only with the forefinger edge or the thumb lobe inside the box, against rim and walls', 'turning the plug toward the eye needs the thumb on the operator side, which puts the body of the mitten on the far side: 4.8 cm to the open lid, less than the mitten needs',
                         'lifting the lid by wedging the latch wing in the web is blocked as well: forearm into the front bar (3.8 cm), fingertips into the rear bar (1.0 cm)'],
          'search': {'tries': ab['tries'], 'bestScore(0 = no crossing and in contact)': ab['score(0 = no crossing, contact within 0.12 cm)'], 'bestPose': ab[QKEY], 'closestPiecesOfTheBestPose': ab['gaps'][:6], 'note': 'score = 40 x deepest crossing (cm) + 3 x contact miss + wrist miss; the best pose still sits in the lid / lid lip and misses the plate lip'},
          'oneMinimalChange': 'data/mechanism_fix.json: the same plate hung at the operator-side edge of the plug, 4.0 cm instead of 2.8, folding away from the operator. Everything else stays.', 'pictures': 'sheets/asbuilt_blocker.png'}, os.path.join(out, 'data', 'asbuilt_blocker.json'))
    print('EXPORT ok', 'same ranges', runs, 'wait', clock['lettingGoOrTurningBack']['largestWaitFrames'], 'lid stop', stop, None if stop is None else sc.STATE[stop]['lid'], 'closest', sorted(sweep.items(), key=lambda kv: kv[1][0])[:5], flush=True)
if __name__ == '__main__': run(os.path.abspath(sys.argv[1]))
