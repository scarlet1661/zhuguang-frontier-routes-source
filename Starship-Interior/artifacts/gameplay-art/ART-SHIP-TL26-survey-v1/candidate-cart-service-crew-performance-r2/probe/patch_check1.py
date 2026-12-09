import sys, io
p = sys.argv[1]; t = io.open(p, encoding='utf-8').read()
def rep(a, b, n=1):
    global t
    assert t.count(a) == n, (a[:70], t.count(a)); t = t.replace(a, b)
rep("ZG-TL26-CART-SERVICE-CREW-PERFORMANCE.1)", "ZG-TL26-CART-SERVICE-CREW-PERFORMANCE.1; rework R2: eye curve, what the eye sees of the part in hand, the locking step)")
rep("#   <blender python> -B cp_check.py <ART dir> [fix]   -> data/check.json, data/crew_performance.json, data/performance_clock.json, data/mechanism_fix.json, work/figure_<variant>.npz", "#   <blender python> -B cp_check.py <ART dir> [fix]   -> data/check.json, data/eye_curve.json, work/figure_<variant>.npz")
rep("MASS = {", '''LOOK = np.array([-378.2, -282.0, 86.0]); HFOV = 46.0                                    # R2: the first-person camera looks at the middle of the box from the eye of the figure (data/eye_curve.json)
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
MASS = {''')
# eye and visibility inside the frame loop
rep("        eye = hp(DM[p][bi('head')], H['head'] + np.array([8.5, 0.0, 8.0])); eye_d.append(eye)\n", "        eye = hp(DM[p][bi('head')], H['head'] + np.array([8.5, 0.0, 8.0])); eye_d.append(eye)\n")
rep("    np.savez_compressed(os.path.join(out, 'work', 'figure_%s.npz' % var), V=SK, mech=MECH)\n", '''    np.savez_compressed(os.path.join(out, 'work', 'figure_%s.npz' % var), V=SK, mech=MECH)
    # ---- R2: the eye of the figure as a camera path, and what it sees of the part in hand
    E = np.array(eye_d); Es = E.copy()
    for _ in range(3): Es = np.apply_along_axis(lambda v: np.convolve(np.r_[v[0], v[0], v, v[-1], v[-1]], [1 / 16, 4 / 16, 6 / 16, 4 / 16, 1 / 16], 'valid'), 0, Es)
    Es[0], Es[-1] = E[0], E[-1]; fw = np.array([nz(LOOK - e) for e in Es]); rt = np.array([nz(np.cross(f, [0, 0, 1.0])) for f in fw]); up = np.cross(rt, fw)
    json.dump({'schema': 'tl26-cart-service-eye-curve/1', 'workOrder': 'ZG-TL26-CART-SERVICE-CREW-PERFORMANCE-R2', 'fps': 30, 'frameCount': NF, 'hfovDeg': HFOV, 'aspect': '16:9', 'units': 'ship cm, UE axes (the same frame as the bone matrices)',
               'what': 'eye position of this performance, one row per service frame: the eye point of the head (8.5 cm ahead of and 8 cm above the head joint, in the head frame), smoothed over +-6 frames; frames 0 and %d are the unsmoothed eye of the parent hold pose. The camera looks at lookAt (the middle of the relay box, fixed). forward / up are given for convenience (right = forward x world up).' % (NF - 1),
               'why': 'the figure leans further over the box than the block dummy of the survey did: its eye is %.1f..%.1f cm from the survey eye %s while working. A first-person camera kept at the survey eye sits behind and above the head, with the shoulders and upper arms against the lens (R1 previews). The posture was not raised to the survey eye: that takes about 12 deg less lean and puts the wrists at the end of their reach over the far side of the box.' % (float(np.linalg.norm(E[work_] - EYE, axis=1).min()), float(np.linalg.norm(E[work_] - EYE, axis=1).max()), EYE.tolist()),
               'head': 'the head mesh (material zones 8, 9 of the engineer) is not drawn for this camera in the author previews', 'lookAt': LOOK.tolist(), 'smoothingMaxShiftCm': r3(np.linalg.norm(Es - E, axis=1).max()), 'whileWorking(frames 62..376)': {'eyeMin': [r1(v) for v in Es[work_].min(0)], 'eyeMax': [r1(v) for v in Es[work_].max(0)]},
               'eye': np.round(Es, 3).tolist(), 'forward': np.round(fw, 5).tolist(), 'up': np.round(up, 5).tolist(), 'notVerified': 'author-side; not loaded in the engine'}, open(os.path.join(out, 'data', 'eye_curve.json'), 'w', encoding='utf-8', newline='\\n'), ensure_ascii=False, indent=None, separators=(',', ':'))
    fig_tri = rig.TRI[~np.isin(rig.DOM[rig.TRI], [bi('head')]).any(1)]; hand_dom = {k: np.isin(rig.DOM[rig.TRI], [bi('hand_' + k)]).all(1) for k in 'lr'}; vis = {}; vis_rows = {}
    for row in rows:
        p = row['p']; m = row['mech']; q = p if p <= MID else 2 * MID - p
        for k in 'lr':
            cn = row.get('on_' + k)
            if cn not in SEE: continue
            V = SK[p].astype(float); TR = V[fig_tri]; lo_, hi_ = None, None; per = {}; tot = [0, 0]
            for part_, pc_ in SEE[cn]:
                bx = [b for b in sc.boxes if b['part'] == part_ and b['piece'] == pc_]
                if not bx: continue
                Tw = np.concatenate([hp(sc.M(b['key'], m), box_surface(b['lo'], b['hi'])) for b in bx]); lo_ = np.minimum(Tw.min(0), Es[p]) - 0.5; hi_ = np.maximum(Tw.max(0), Es[p]) + 0.5; near = TR[(TR.max(1) >= lo_).all(1) & (TR.min(1) <= hi_).all(1)]; s_ = seen_share(Es[p], Tw, near); per[pc_] = float(s_.mean()); tot[0] += int(s_.sum()); tot[1] += len(s_)
            share = tot[0] / float(max(tot[1], 1)); key = (k, cn, p > MID); v_ = vis.setdefault(key, {'frames': [p, p], 'min': 2.0, 'at': p, 'sum': 0.0, 'n': 0, 'pieceMin': {}}); v_['frames'][1] = p; v_['sum'] += share; v_['n'] += 1
            if share < v_['min']: v_['min'] = share; v_['at'] = p
            for pc_, s_ in per.items(): v_['pieceMin'][pc_] = min(v_['pieceMin'].get(pc_, 2.0), s_)
            row['seen_' + k] = r3(share)
''')
rep("    eye_d = np.array(eye_d); sup = np.array(sup); work = slice(62, NF - 62);", "    eye_d = np.array(eye_d); sup = np.array(sup); work = slice(62, NF - 62);")
# work_ must exist before the eye block: define right after the loop
rep("    np.savez_compressed(os.path.join(out, 'work', 'figure_%s.npz' % var), V=SK, mech=MECH)\n    # ---- R2: the eye of the figure", "    np.savez_compressed(os.path.join(out, 'work', 'figure_%s.npz' % var), V=SK, mech=MECH); work_ = slice(62, NF - 62)\n    # ---- R2: the eye of the figure")
# report
rep("           'eye': {'surveyEye': EYE.tolist(),", '''           'whatTheEyeSeesOfThePartInHand': {'method': 'every contact frame: points every 0.5 cm on the faces of the part being worked, straight lines from the eye of data/eye_curve.json at that frame, hidden when the line crosses the skinned figure (arms, mittens, trunk; head not drawn). Other parts are not counted as cover here. Share of points seen; 0 would mean the figure hides the part completely.',
                                             'contacts': [{'hand': k, 'placement': cn, 'half': 'closing' if cl else 'opening', 'frames': v_['frames'], 'seenShare(min, mean)': [r3(v_['min']), r3(v_['sum'] / v_['n'])], 'minAtFrame': v_['at'], 'perPieceMin': {a: r3(b) for a, b in v_['pieceMin'].items()}} for (k, cn, cl), v_ in sorted(vis.items(), key=lambda kv: kv[1]['frames'][0])],
                                             'leastSeenShare': r3(min(v_['min'] for v_ in vis.values())), 'everyContactFrameShowsPartOfThePart': bool(min(v_['min'] for v_ in vis.values()) > 0.0)},
           'lockingStep(frames 348..376)': lock_block,
           'eye': {'chosen': 'the camera follows the eye of the figure: data/eye_curve.json (the posture was not raised to the survey eye)', 'surveyEye': EYE.tolist(),''')
rep("    FEET = [bi(b) for b in ('foot_l', 'ball_l', 'foot_r', 'ball_r')];", '''    LK = range(358, 371); fa_el = [math.degrees(math.asin(np.clip(nz(np.array(MEAS[p]['arm_r']['elbowPos']) - hp(DM[p][bi('hand_r')], H['hand_r']))[2], -1, 1))) for p in LK]; plan = [nz((np.array(MEAS[p]['arm_r']['elbowPos']) - hp(DM[p][bi('hand_r')], H['hand_r']))[:2]) for p in LK]
    lock_block = {'rightWrist(deg; min, max over 358..370)': {x: [r1(min(MEAS[p]['arm_r'][x] for p in LK)), r1(max(MEAS[p]['arm_r'][x] for p in LK))] for x in ('ext', 'side', 'pron')}, 'rightForearmAboveHorizontalDeg(wrist to elbow; min, max)': [r1(min(fa_el)), r1(max(fa_el))],
                  'rightForearmInPlan(wrist to elbow, unit x y; +x = toward the operator, -y = to the operator right)': [[r3(v) for v in plan[0]], [r3(v) for v in plan[-1]]], 'handsApartCm(min over 348..376)': r3(min(hands_apart[348:377])), 'handsApartAtFrame': int(348 + np.argmin(hands_apart[348:377])),
                  'leftHand': 'lets the lid down by the wing end to frame 348, lifts off, rests on %s from frame 363 to 374 (contact row: rest), then goes back with the right hand' % str(Z['restOn']), 'rightHandFastestCmPerS(frames 329..376)': r1(max(np.linalg.norm(hp(DM[p + 1][bi('hand_r')], H['hand_r']) - hp(DM[p][bi('hand_r')], H['hand_r'])) for p in range(329, 376)) * 30.0)}
    FEET = [bi(b) for b in ('foot_l', 'ball_l', 'foot_r', 'ball_r')];''')
rep("'leftHandOnTheOpenLid': {'frames': [134, NF - 1 - 134],", "'leftHandOnTheOpenLid': {'frames': [134, NF - 1 - 134],")
io.open(p, 'w', encoding='utf-8', newline='\n').write(t); print('patched')