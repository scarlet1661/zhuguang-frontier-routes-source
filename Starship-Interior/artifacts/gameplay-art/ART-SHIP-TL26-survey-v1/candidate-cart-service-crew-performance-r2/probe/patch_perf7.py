import sys, io
p = sys.argv[1]; t = io.open(p, encoding='utf-8').read()
def rep(a, b, n=1):
    global t
    assert t.count(a) == n, (a[:70], t.count(a)); t = t.replace(a, b)
# A. rest of the left hand: on the front bar of the pump frame, left of the box
a = t.index("    # ---------------- R2: where the left hand goes while the right hand locks"); b = t.index("    # ---------------- hand tracks of one half.")
t = t[:a] + '''    # ---------------- R2: where the left hand goes while the right hand locks: palm on the front bar of the pump frame, 12 cm left of the box (let down until 0.03 cm above the first piece it meets).
    # (The push bar was tried first: the wrist then lies behind the shoulder and the elbow has to swing back round it, 378 cm/s.)
    REST = hand_M(rig, 'l', (-0.90, -0.10, -0.42), (-0.42, 0.0, -0.90), (9.0, 0.0, 0.0), (-367.6, -262.0, 101.0)); Pl_ = HS['l'][0]
    for _ in range(80):
        Pw_ = hp(REST, Pl_); ix_ = sc.near(0, Pw_.min(0) - 3, Pw_.max(0) + 3); D_ = sc.sd(Pw_, 0, ix_); g_ = float(D_.min())
        if abs(g_ - 0.03) < 0.003: break
        REST[2, 3] -= (g_ - 0.03) * 0.9
    REST_ON = sc.boxes[ix_[int(np.argmin(D_.min(0)))]]['piece']; print('REST on', REST_ON, 'gap', r3(g_), 'wrist', [r1(v) for v in hp(REST, H['hand_l'])], 'tip', [r1(v) for v in hp(REST, rig.TL['hand_l'])], flush=True)
''' + t[b:]
rep("np.savez_compressed(os.path.join(out, 'work', 'perf_%s.npz' % var), DM=DM,", "np.savez_compressed(os.path.join(out, 'work', 'perf_%s.npz' % var), restOn=np.array(REST_ON), DM=DM,")
rep("(58, shift(REST, (5.0, 0.0, 7.0)), 0), (64, REST, 0),", "(58, shift(REST, (6.0, 2.0, 9.0)), 0), (64, REST, 0),")
# B. lean while the plug is turned over; limits with a margin in the elbow search
rep("'beta': [(0, 2.0), (36, 4.0), (62, 44.0), (MID, 44.0)]", "'beta': [(0, 2.0), (36, 4.0), (62, 44.0), (174, 44.0), (190, 49.0), (MID, 49.0)]")
rep("cost = rig.wrist_cost(c) + 40.0 * rig.wrist_cost(c, rig.LIM)", "cost = rig.wrist_cost(c) + 40.0 * rig.wrist_cost(c, LIMC)")
rep("    def arm_cost(c, k, mch):", "    LIMC = {x: (v[0] + 3.0, v[1] - 3.0) for x, v in rig.LIM.items()}                          # R2: the elbow is searched against the limits drawn in by 3 deg\n    def arm_cost(c, k, mch):")
# C. stations rolled / yawed a few degrees where the travel pose ran past a limit
rep("        if closing:\n", "        def turned(M, roll=0.0, yaw=0.0):                                                        # a station turned about the line of the hand (roll) or about the palm normal (yaw), wrist joint kept\n            Q_ = M[:3, :3]; c_ = hp(M, H['hand_r']); Q_ = Rot(Q_ @ rig.HA['r'][0], roll) @ Rot(Q_ @ rig.HA['r'][1], yaw) @ Q_; return M4(Q_, c_ - Q_ @ H['hand_r'])\n        if closing:\n")
rep("(145, pre(Rz_(51), 5.0), 0),", "(145, turned(pre(Rz_(51), 5.0), roll=-10.0), 0),", 2)
rep("(160, pre(Rz_(60), 6.0), 0), (164, shift(PL['pull'](60), (0.0, -5.0, 8.0)), 0), (167, shift(PL['pull'](60), (0.0, -5.0, 0.0)), 0),", "(160, turned(pre(Rz_(60), 6.0), roll=-8.0), 0), (164, turned(shift(PL['pull'](60), (0.0, -5.0, 8.0)), yaw=-6.0), 0), (167, turned(shift(PL['pull'](60), (0.0, -5.0, 0.0)), yaw=-6.0), 0),", 2)
rep("if (g_ >= 0.5 and h_ >= 2.0) or s_ <= SOFT0[k][p] + 1e-9: break", "if (g_ >= 0.5 and h_ >= 1.5) or s_ <= SOFT0[k][p] + 1e-9: break")
rep("0.5 cm off every part and 2 cm off the other hand", "0.5 cm off every part and 1.5 cm off the other hand")
io.open(p, 'w', encoding='utf-8', newline='\n').write(t)
p = sys.argv[2]; t = io.open(p, encoding='utf-8').read()
rep("TOUCH = {'rest': ('mr_a_pushbar',),", "TOUCH = {'rest': ('mq_m_front_bar', 'mq_m_handle', 'mq_m_handle_post'),")
io.open(p, 'w', encoding='utf-8', newline='\n').write(t); print('patched')