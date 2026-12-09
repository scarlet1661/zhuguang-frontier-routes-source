import sys, io
p = sys.argv[1]; t = io.open(p, encoding='utf-8').read()
def rep(a, b, n=1):
    global t
    assert t.count(a) == n, (a[:70], t.count(a)); t = t.replace(a, b)
# stations at both ends of every contact run
rep("T = np.zeros((MID + 1, 4, 4)); on = np.zeros(MID + 1, int); pts = [s for s in S if s[0] != 'c']",
    "T = np.zeros((MID + 1, 4, 4)); on = np.zeros(MID + 1, int); pts = []\n"
    "            for s in S:                                                                     # R2: every contact run is a station at both of its ends (R1 blended past the end of a run from its first pose: a small jump on leaving each contact)\n"
    "                if s[0] == 'c': pts += [(e, s[3](mech_first(e)), 0) for e in (s[1], s[2]) if not any(x[0] == e for x in pts)]\n"
    "                else: pts.append(s)")
rep("(64, REST, 0), ('c', 64, 80, lambda m_: REST), (80, REST, 0), (88,", "(64, REST, 0), ('c', 64, 76, lambda m_: REST), (88,")
rep("on the bar by q 80 = frame 358)", "on the bar by q 76 = frame 362)")
# trunk twist while the plug is turned over and shown; lean kept
rep("'beta': [(0, 2.0), (36, 4.0), (62, 44.0), (188, 44.0), (203, 40.0), (MID, 40.0)]", "'beta': [(0, 2.0), (36, 4.0), (62, 44.0), (MID, 44.0)], 'twist': [(0, 0.0), (182, 0.0), (200, TWIST), (MID, TWIST)]")
rep("    def kf(keys, p):", "    TWIST = 30.0                                                                              # R2: upper trunk turned, right shoulder forward, while the plug is turned over and shown: takes the supination of the right forearm inside 90 deg\n    def kf(keys, p):")
rep("beta, look, yaw = kf(KEY['beta'], q), kf(KEY['look'], q), kf(KEY['yaw'], q);", "beta, look, yaw, tw = kf(KEY['beta'], q), kf(KEY['look'], q), kf(KEY['yaw'], q), kf(KEY['twist'], q);")
rep("'spine_01': body(0.5 * yaw, 0, 0, 0.65 * beta), 'spine_02': body(0.1 * yaw, 0, 0, beta),", "'spine_01': body(0.5 * yaw + 0.4 * tw, 0, 0, 0.65 * beta), 'spine_02': body(0.1 * yaw + tw, 0, 0, beta),")
# travel relaxation
rep("                if pole is not None and SOFT[k][p] > 0: Qs = slerp(Mh[:3, :3], w['q2'], SOFT[k][p]); w = rig.arm(k, sh, M4(Qs, wr - Qs @ H['hand_' + k]), pv)",
    "                if pole is not None and SOFT[k][p] > 0: Qs = slerp(Mh[:3, :3], w['q2'], SOFT[k][p]); w = rig.arm(k, sh, M4(Qs, wr - Qs @ H['hand_' + k]), pv); w['hard'] = Mh")
rep("    DM = np.zeros((NF, len(NB), 4, 4)); MEAS = []\n",
    "    # R2: in travel (no contact) the hand eases toward the line of the forearm as far as it takes to bring side bend and extension inside the band below; nothing is eased within a frame of a contact, full easing from 5 frames off\n"
    "    BAND = {'side': (-17.0, 31.0), 'ext': (-68.0, 63.0)}; inb = lambda w_: all(BAND[x][0] <= w_[x] <= BAND[x][1] for x in BAND); NEEDS = {k: np.zeros(NF) for k in 'lr'}\n"
    "    for p in range(NF):\n"
    "        _, _, _, cand, _ = frame_pose(p, {k: POLE[k][p] for k in 'lr'})\n"
    "        for k in 'lr':\n"
    "            c = cand[k][0]\n"
    "            if ONC[k][p] == 1 or inb(c): continue\n"
    "            Mh0 = c.get('hard', c['Mh'])\n"
    "            for s_ in np.arange(SOFT[k][p] + 0.05, 1.001, 0.05):\n"
    "                Qs = slerp(Mh0[:3, :3], c['q2'], float(min(s_, 1.0))); w_ = rig.arm(k, c['sh'], M4(Qs, c['wr'] - Qs @ H['hand_' + k]), c['pole'])\n"
    "                if inb(w_): break\n"
    "            NEEDS[k][p] = float(min(s_, 1.0))\n"
    "    for k in 'lr':\n"
    "        con = np.flatnonzero(ONC[k] == 1); dist = np.array([np.abs(con - p).min() if len(con) else 99 for p in range(NF)]); gate = np.clip((dist - 1) / 4.0, 0, 1); v = np.array([NEEDS[k][max(0, p - 3):p + 4].max() for p in range(NF)])\n"
    "        for _ in range(2): v = np.convolve(np.r_[v[0], v[0], v, v[-1], v[-1]], [1 / 16, 4 / 16, 6 / 16, 4 / 16, 1 / 16], 'valid')\n"
    "        SOFT[k] = np.maximum(SOFT[k], np.minimum(v, 1.0) * gate); print('EASE', k, 'frames eased', int((NEEDS[k] > 0).sum()), [int(x) for x in np.flatnonzero(NEEDS[k] > 0)[:60]], flush=True)\n"
    "    DM = np.zeros((NF, len(NB), 4, 4)); MEAS = []\n")
io.open(p, 'w', encoding='utf-8', newline='\n').write(t)
p = sys.argv[2]; t = io.open(p, encoding='utf-8').read()
rep("('rest' if closing and 64 <= q <= 80 else None)", "('rest' if closing and 64 <= q <= 76 else None)")
io.open(p, 'w', encoding='utf-8', newline='\n').write(t); print('patched')