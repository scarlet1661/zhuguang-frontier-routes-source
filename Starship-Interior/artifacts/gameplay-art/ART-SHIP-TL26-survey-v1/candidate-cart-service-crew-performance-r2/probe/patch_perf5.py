import sys, io
p = sys.argv[1]; t = io.open(p, encoding='utf-8').read()
def rep(a, b, n=1):
    global t
    assert t.count(a) == n, (a[:70], t.count(a)); t = t.replace(a, b)
rep("TWIST = 20.0; CLAV = (15.0, 12.0)", "TWIST = 20.0; CLAV = (20.0, 12.0)")
rep("'twist': [(0, 0.0), (182, 0.0), (200, TWIST), (MID, TWIST)]", "'twist': [(0, 0.0), (170, 0.0), (190, TWIST), (MID, TWIST)]")
rep("('c', 90, 115, PL['liftpush']), (121, preL(PL['liftpush'](M1), 7.0), 0),", "('c', 90, 115, PL['liftpush']), (118, shift(PL['liftpush'](M1), LEAVE), 0), (121, preL(PL['liftpush'](M1), 7.0), 0),", 2)
rep("        if closing:\n", "        LEAVE = (3.0, 1.0, -1.0)                                                                # R2: the left fingertips come off the wing end toward the operator and down, out of the way of the lid going over\n        if closing:\n")
io.open(p, 'w', encoding='utf-8', newline='\n').write(t); print('patched')