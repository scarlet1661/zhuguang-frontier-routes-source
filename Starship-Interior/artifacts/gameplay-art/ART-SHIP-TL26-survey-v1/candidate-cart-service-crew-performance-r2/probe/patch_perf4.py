import sys, io
p = sys.argv[1]; t = io.open(p, encoding='utf-8').read()
def rep(a, b, n=1):
    global t
    assert t.count(a) == n, (a[:70], t.count(a)); t = t.replace(a, b)
rep("    TWIST = 30.0 ", "    TWIST = 20.0; CLAV = (15.0, 12.0)                                                         # (left collar bone drawn forward against the turn, so the left hand keeps the lid without a straight arm; right collar bone forward with it)\n    TWIST_ = 0.0 ")
rep("    TWIST_ = 0.0                                                                              # R2:", "    # R2:")
rep("Q['clavicle_l'] = Q['clavicle_r'] = Q['spine_02']", "Q['clavicle_l'] = body(0.1 * yaw + tw - CLAV[0] * tw / TWIST, 0, 0, beta); Q['clavicle_r'] = body(0.1 * yaw + tw + CLAV[1] * tw / TWIST, 0, 0, beta)")
rep("cost = rig.wrist_cost(c) + 6.0 * rig.wrist_cost(c, rig.LIM)", "cost = rig.wrist_cost(c) + 40.0 * rig.wrist_cost(c, rig.LIM)")
a = t.index("    for k in 'lr':\n        con = np.flatnonzero(ONC[k] == 1)"); b = t.index("    DM = np.zeros((NF, len(NB), 4, 4)); MEAS = []\n")
t = t[:a] + '''    SOFT0 = {k: SOFT[k].copy() for k in 'lr'}
    for k in 'lr':
        con = np.flatnonzero(ONC[k] == 1); dist = np.array([np.abs(con - p).min() if len(con) else 99 for p in range(NF)]); gate = np.clip((dist - 1) / 4.0, 0, 1); v = np.array([NEEDS[k][max(0, p - 3):p + 4].max() for p in range(NF)])
        for _ in range(2): v = np.convolve(np.r_[v[0], v[0], v, v[-1], v[-1]], [1 / 16, 4 / 16, 6 / 16, 4 / 16, 1 / 16], 'valid')
        SOFT[k] = np.maximum(SOFT0[k], np.minimum(v, 1.0) * gate)
    # the eased hand must stay 0.5 cm off every part and 2 cm off the other hand: where it would not, it is eased less (down to what R1 had)
    ALLOW = {k: np.ones(NF) for k in 'lr'}; Ps = {k: HS[k][0][::3] for k in 'lr'}
    for p in range(NF):
        if all(SOFT[k][p] <= SOFT0[k][p] + 1e-9 for k in 'lr'): continue
        _, _, _, cand, _ = frame_pose(p, {k: POLE[k][p] for k in 'lr'}); mch = int(MECH[p])
        for k in 'lr':
            if SOFT[k][p] <= SOFT0[k][p] + 1e-9: continue
            c = cand[k][0]; Mh0 = c.get('hard', c['Mh']); o = 'l' if k == 'r' else 'r'; Po = hp(cand[o][0]['Mh'], Ps[o][::2]); s_ = SOFT[k][p]
            while True:
                Qs = slerp(Mh0[:3, :3], c['q2'], float(s_)); Pw = hp(M4(Qs, c['wr'] - Qs @ H['hand_' + k]), Ps[k]); idx = sc.near(mch, Pw.min(0) - 1, Pw.max(0) + 1); g_ = float(sc.sd(Pw, mch, idx).min()) if idx else 9.0; h_ = float(np.sqrt(((Pw[::2, None] - Po[None]) ** 2).sum(-1)).min())
                if (g_ >= 0.5 and h_ >= 2.0) or s_ <= SOFT0[k][p] + 1e-9: break
                s_ = max(SOFT0[k][p], s_ - 0.05)
            ALLOW[k][p] = s_
    for k in 'lr':
        a_ = np.array([ALLOW[k][max(0, p - 2):p + 3].min() for p in range(NF)]); v = np.minimum(SOFT[k], a_); v = np.convolve(np.r_[v[0], v, v[-1]], [0.25, 0.5, 0.25], 'valid'); SOFT[k] = np.maximum(SOFT0[k], np.minimum(v, ALLOW[k]))
        print('EASE', k, 'frames wanting ease', int((NEEDS[k] > 0).sum()), 'held back by a part or the other hand', [int(x) for x in np.flatnonzero(ALLOW[k] < 1.0)[:80]], flush=True)
''' + t[b:]
io.open(p, 'w', encoding='utf-8', newline='\n').write(t); print('patched')