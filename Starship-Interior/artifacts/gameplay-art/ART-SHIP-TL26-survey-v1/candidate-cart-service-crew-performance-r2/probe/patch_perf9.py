import sys, io
p = sys.argv[1]; t = io.open(p, encoding='utf-8').read()
def rep(a, b, n=1):
    global t
    assert t.count(a) == n, (a[:70], t.count(a)); t = t.replace(a, b)
rep("(10.0, 0.0, 0.0), (-377.6, -258.0, 113.0)); Pl_ = HS['l'][0]", "(10.0, 0.0, 0.0), (-385.0, -261.0, 114.0)); Pl_ = HS['l'][0]")
rep("(58, shift(REST, (6.0, 2.0, 9.0)), 0), (64, REST, 0), ('c', 64, 76, lambda m_: REST), (88,", "(58, shift(REST, (8.0, 2.0, 9.0)), 0), (64, REST, 0), ('c', 64, 75, lambda m_: REST), (79, shift(REST, (3.0, 0.0, 6.0)), 0), (88,")
io.open(p, 'w', encoding='utf-8', newline='\n').write(t)
p = sys.argv[2]; t = io.open(p, encoding='utf-8').read()
rep("('rest' if closing and 64 <= q <= 76 else None)", "('rest' if closing and 64 <= q <= 75 else None)")
io.open(p, 'w', encoding='utf-8', newline='\n').write(t); print('patched')