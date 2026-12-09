import sys, io
p = sys.argv[1]; t = io.open(p, encoding='utf-8').read()
def rep(a, b, n=1):
    global t
    assert t.count(a) == n, (a[:70], t.count(a)); t = t.replace(a, b)
rep("ZG-TL26-CART-SERVICE-CREW-PERFORMANCE.1)", "ZG-TL26-CART-SERVICE-CREW-PERFORMANCE.1; rework R2: ZG-TL26-CART-SERVICE-CREW-PERFORMANCE-R2.1)")
rep("from cp_grips import setup, HOLD, M1, LID, LATCH, PLUG, GRIP\n", "from cp_grips import setup, hand_M, HOLD, M1, LID, LATCH, PLUG, GRIP\n")
# closing half: own tracks (R2)
old_R = t[t.index("        R = [(56, shift(A(6), (5.0, 0.0, 14.0)), 0)"):t.index("        tr = {}\n")]
new = '''        if closing:
            # R2. Time runs backward in this list (performance frame = 438 - q). The left hand lets the lid down by the wing end (q 115..90), lifts off and goes to rest on the push bar (there by q 83 = frame 355)
            # before the right hand comes in from its waiting place on the right (q 86..80 = frames 352..358), pushes the wing round from the side (q 80..68) and draws back along its own line.
            WAIT = shift(pre(A(18), 8.0), (2.0, -8.0, 5.0))
            R = [(56, shift(pre(A(6), 10.0), (3.0, -4.0, 8.0)), 0), (62, pre(A(6), 6.0), 0), (68, A(6), 0), ('c', 68, 80, A), (86, WAIT, 0), (100, WAIT, 0), (104, pre(PL['carry'](M1), 8.0), 2.0), (111, PL['carry'](M1), 0), ('c', 111, 138, PL['carry']),
                 (142, pre(PL['carry'](42), 6.0), 0), (145, pre(Rz_(51), 5.0), 0), (147, Rz_(51), 0), ('c', 147, 156, Rz_), (160, pre(Rz_(60), 6.0), 0), (164, shift(PL['pull'](60), (0.0, -5.0, 8.0)), 0), (167, shift(PL['pull'](60), (0.0, -5.0, 0.0)), 0), (170, PL['pull'](60), 0), ('c', 170, MID, PL['pull'])]
            L = [(58, shift(REST, (5.0, 0.0, 7.0)), 0), (64, REST, 0), ('c', 64, 83, lambda m_: REST), (87, shift(preL(PL['liftpush'](18), 5.0), (0.0, 2.0, 3.0)), 5.0), (90, PL['liftpush'](18), 0), ('c', 90, 115, PL['liftpush']), (121, preL(PL['liftpush'](M1), 7.0), 0), (128, preL(PL['steady'](42), 7.0), 0),
                 (134, PL['steady'](42), 0), ('c', 134, MID, PL['steady'])]
        else:
            R = [(56, shift(A(6), (5.0, 0.0, 14.0)), 0), (62, shift(A(6), (-0.6, 0.0, 7.0)), 0), (68, A(6), 0), ('c', 68, 80, A), (86, pre(A(18), 9.0), 0), (104, pre(PL['carry'](M1), 8.0), 2.0), (111, PL['carry'](M1), 0), ('c', 111, 138, PL['carry']),
                 (142, pre(PL['carry'](42), 6.0), 0), (145, pre(Rz_(51), 5.0), 0), (147, Rz_(51), 0), ('c', 147, 156, Rz_), (160, pre(Rz_(60), 6.0), 0), (164, shift(PL['pull'](60), (0.0, -5.0, 8.0)), 0), (167, shift(PL['pull'](60), (0.0, -5.0, 0.0)), 0), (170, PL['pull'](60), 0), ('c', 170, MID, PL['pull'])]
            L = [(58, shift(preL(PL['liftpush'](18), 14.0), (0.0, 5.0, 3.0)), 0), (84, preL(PL['liftpush'](18)), 0), (90, PL['liftpush'](18), 0), ('c', 90, 115, PL['liftpush']), (121, preL(PL['liftpush'](M1), 7.0), 0), (128, preL(PL['steady'](42), 7.0), 0),
                 (134, PL['steady'](42), 0), ('c', 134, MID, PL['steady'])]
'''
t = t.replace(old_R, new)
rep("                    for p in range(s[1], s[2] + 1): T[p] = s[3](mech_first(p)); on[p] = 1\n", "                    for p in range(s[1], s[2] + 1): T[p] = s[3](mech_first(p)); on[p] = 1\n            for (pa, Ma, _), (pb, Mb, arc) in zip(pts[:-1], pts[1:]):                           # a contact run between two stations is not overwritten by the blend of the stations\n                pass\n")
# rest pose of the left hand on the push bar
rep("    # ---------------- hand tracks of one half.", '''    # ---------------- R2: where the left hand goes while the right hand locks: palm flat on the push bar, left of the trunk (seated 0.03 cm above the bar)
    bar = [i for i in range(len(sc.boxes)) if sc.boxes[i]['piece'] == 'mr_a_pushbar']; REST = hand_M(rig, 'l', (-0.95, -0.31, -0.05), (0, 0, -1.0), (8.0, 0.0, 0.0), (-354.0, -254.0, 108.5)); Pl_ = HS['l'][0]
    for _ in range(60):
        g_ = float(sc.sd(hp(REST, Pl_), 0, bar).min())
        if abs(g_ - 0.03) < 0.003: break
        REST[2, 3] -= (g_ - 0.03) * 0.9
    print('REST gap to the push bar', r3(g_), 'wrist', [r1(v) for v in hp(REST, H['hand_l'])], flush=True)
    # ---------------- hand tracks of one half.''')
io.open(p, 'w', encoding='utf-8', newline='\n').write(t); print('patched')