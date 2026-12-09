import sys, io
p = sys.argv[1]; t = io.open(p, encoding='utf-8').read()
def rep(a, b, n=1):
    global t
    assert t.count(a) == n, (a[:70], t.count(a)); t = t.replace(a, b)
rep("('c', 90, 115, PL['liftpush']), (118, shift(PL['liftpush'](M1), LEAVE), 0), (121, preL(PL['liftpush'](M1), 7.0), 0),", "('c', 90, 113, PL['liftpush']), (116, preL(PL['liftpush'](M1), 7.0), 0), (121, preL(PL['liftpush'](M1), 7.0), 0),", 2)
rep("        LEAVE = (3.0, 1.0, -1.0)                                                                # R2: the left fingertips come off the wing end toward the operator and down, out of the way of the lid going over\n",
    "        # R2: the open lid goes over with its top face leading, toward the left fingers on the wing end. R1 took them away in one frame (7 cm, 212 cm/s). Now the right hand is under the lip from 109 (R1: 111), the left hand is off by 113 and clear by 116, before the lid moves at 115.\n")
rep("(104, pre(PL['carry'](M1), 8.0), 2.0), (111, PL['carry'](M1), 0), ('c', 111, 138, PL['carry'])", "(102, pre(PL['carry'](M1), 8.0), 2.0), (109, PL['carry'](M1), 0), ('c', 109, 138, PL['carry'])", 2)
rep("(86, WAIT, 0), (100, WAIT, 0),", "(86, WAIT, 0), (98, WAIT, 0),")
io.open(p, 'w', encoding='utf-8', newline='\n').write(t)
p = sys.argv[2]; t = io.open(p, encoding='utf-8').read()
rep("('carry' if 111 <= q <= 138 else", "('carry' if 109 <= q <= 138 else")
rep("return 'liftpush' if 90 <= q <= 115 else", "return 'liftpush' if 90 <= q <= 113 else")
rep("[[111, 115], [134, 138], [NF - 1 - 138, NF - 1 - 134], [NF - 1 - 115, NF - 1 - 111]]", "[[109, 113], [134, 138], [NF - 1 - 138, NF - 1 - 134], [NF - 1 - 113, NF - 1 - 109]]")
io.open(p, 'w', encoding='utf-8', newline='\n').write(t); print('patched')