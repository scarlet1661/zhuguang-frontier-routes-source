import sys, io
p = sys.argv[1]; t = io.open(p, encoding='utf-8').read()
def rep(a, b, n=1):
    global t
    assert t.count(a) == n, (a[:70], t.count(a)); t = t.replace(a, b)
a = t.index("    # ---------------- R2: where the left hand goes while the right hand locks"); b = t.index("    REST_ON = ")
t = t[:a] + '''    # ---------------- R2: where the left hand goes while the right hand locks: palm on top of the discharge elbow of the pump, 10 cm left of the box and 20 cm above the lid (let down until 0.03 cm above the first piece it meets).
    # Tried first and dropped: the push bar (wrist behind the shoulder, the elbow swings back round it at 378 cm/s) and the front bar of the pump frame (wrist bent back 54 deg, and the way out crosses the push bar).
    REST = hand_M(rig, 'l', (-0.93, -0.15, -0.33), (-0.33, 0.0, -0.94), (10.0, 0.0, 0.0), (-377.6, -258.0, 113.0)); Pl_ = HS['l'][0]
    for _ in range(80):
        Pw_ = hp(REST, Pl_); ix_ = sc.near(0, Pw_.min(0) - 3, Pw_.max(0) + 3); D_ = sc.sd(Pw_, 0, ix_); g_ = float(D_.min())
        if abs(g_ - 0.03) < 0.003: break
        REST[2, 3] -= (g_ - 0.03) * 0.9
''' + t[b:]
rep("'beta': [(0, 2.0), (36, 4.0), (62, 44.0), (174, 44.0), (190, 49.0), (MID, 49.0)]", "'beta': [(0, 2.0), (36, 4.0), (62, 44.0), (MID, 44.0)]")
rep("'twist': [(0, 0.0), (170, 0.0), (190, TWIST), (MID, TWIST)]", "'twist': [(0, 0.0), (180, 0.0), (198, TWIST), (MID, TWIST)]")
rep("(160, turned(pre(Rz_(60), 6.0), roll=-8.0), 0), (164, turned(shift(PL['pull'](60), (0.0, -5.0, 8.0)), yaw=-6.0), 0), (167, turned(shift(PL['pull'](60), (0.0, -5.0, 0.0)), yaw=-6.0), 0),", "(160, turned(pre(Rz_(60), 6.0), roll=0.0 if closing else -8.0), 0), (164, shift(PL['pull'](60), (0.0, -5.0, 8.0)), 0), (167, shift(PL['pull'](60), (0.0, -5.0, 0.0)), 0),", 2)
rep("        def turned(M, roll=0.0, yaw=0.0):                                                        # a station turned about the line of the hand (roll) or about the palm normal (yaw), wrist joint kept\n            Q_ = M[:3, :3]; c_ = hp(M, H['hand_r']); Q_ = Rot(Q_ @ rig.HA['r'][0], roll) @ Rot(Q_ @ rig.HA['r'][1], yaw) @ Q_; return M4(Q_, c_ - Q_ @ H['hand_r'])\n",
    "        def turned(M, roll=0.0, yaw=0.0, k_='r'):                                                # a station turned about the line of the hand (roll) or about the palm normal (yaw), wrist joint kept\n            Q_ = M[:3, :3]; c_ = hp(M, H['hand_' + k_]); Q_ = Rot(Q_ @ rig.HA[k_][0], roll) @ Rot(Q_ @ rig.HA[k_][1], yaw) @ Q_; return M4(Q_, c_ - Q_ @ H['hand_' + k_])\n        MIDL = turned(lerpM(preL(PL['liftpush'](M1), 7.0), preL(PL['steady'](42), 7.0), 0.5, 0.0, H['hand_l']), yaw=-14.0, k_='l')                # half way from the wing end to the left end of the lid, turned 14 deg toward the forearm\n")
rep("(121, preL(PL['liftpush'](M1), 7.0), 0), (128, preL(PL['steady'](42), 7.0), 0),", "(121, preL(PL['liftpush'](M1), 7.0), 0), (124.5, MIDL, 0), (128, preL(PL['steady'](42), 7.0), 0),", 2)
rep("for p in range(pa, pb + 1): T[p] = lerpM(Ma, Mb, ease((p - pa) / max(pb - pa, 1)), arc, H['hand_' + k])", "for p in range(int(math.ceil(pa)), int(math.floor(pb)) + 1): T[p] = lerpM(Ma, Mb, ease((p - pa) / max(pb - pa, 1)), arc, H['hand_' + k])")
io.open(p, 'w', encoding='utf-8', newline='\n').write(t)
p = sys.argv[2]; t = io.open(p, encoding='utf-8').read()
rep("TOUCH = {'rest': ('mq_m_front_bar', 'mq_m_handle', 'mq_m_handle_post'),", "TOUCH = {'rest': ('mq_m_discharge_elbow', 'mq_m_discharge_run', 'mq_m_socket_return'),")
io.open(p, 'w', encoding='utf-8', newline='\n').write(t); print('patched')