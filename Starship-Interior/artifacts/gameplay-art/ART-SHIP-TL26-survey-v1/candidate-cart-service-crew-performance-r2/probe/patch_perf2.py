import sys, io
p = sys.argv[1]; t = io.open(p, encoding='utf-8').read()
def rep(a, b, n=1):
    global t
    assert t.count(a) == n, (a[:70], t.count(a)); t = t.replace(a, b)
rep("            for (pa, Ma, _), (pb, Mb, arc) in zip(pts[:-1], pts[1:]):                           # a contact run between two stations is not overwritten by the blend of the stations\n                pass\n", "")
rep("(64, REST, 0), ('c', 64, 83, lambda m_: REST), (87, shift(preL(PL['liftpush'](18), 5.0), (0.0, 2.0, 3.0)), 5.0), (90,", "(64, REST, 0), ('c', 64, 80, lambda m_: REST), (80, REST, 0), (88, shift(preL(PL['liftpush'](18), 4.0), (0.0, 1.0, 2.0)), 5.0), (90,")
rep("goes to rest on the push bar (there by q 83 = frame 355)", "goes to rest on the push bar (leaves the wing at frame 348, on the bar by q 80 = frame 358)")
io.open(p, 'w', encoding='utf-8', newline='\n').write(t)
p = sys.argv[2]; t = io.open(p, encoding='utf-8').read()
rep("TOUCH = {'unlock'", "TOUCH = {'rest': ('mr_a_pushbar',), 'unlock'")
rep("    return 'liftpush' if 90 <= q <= 115 else ('steady' if q >= 134 else None)", "    return 'liftpush' if 90 <= q <= 115 else ('steady' if q >= 134 else ('rest' if closing and 64 <= q <= 80 else None))")
io.open(p, 'w', encoding='utf-8', newline='\n').write(t); print('patched')