import sys, io
p = sys.argv[1]; t = io.open(p, encoding='utf-8').read()
def rep(a, b, n=1):
    global t
    assert t.count(a) == n, (a[:70], t.count(a)); t = t.replace(a, b)
rep("return (-288.0, -356.3, 85.45) if fix", "return (-286.3, -356.3, 85.45) if fix")
rep("'raise': (-288.0, -355.5, 85.25) if fix", "'raise': (-286.3, -355.5, 85.25) if fix", 2)
rep("'fold': (-289.8, -355.0, 85.0) if fix", "'fold': (-286.2, -355.0, 85.0) if fix", 2)
rep("'tune_%s_%s.json' % (var, nm)), 'w'", "'tune_%s_%s%s.json' % (var, nm, os.environ.get('CP_TAG', ''))), 'w'")
rep("    out, rig, sc, HS = setup(art, var); c = dict(CASES[nm]);", "    if os.environ.get('CP_AN'): CASES[nm].update(json.loads(os.environ['CP_AN']))              # trial of another base direction (probe only)\n    out, rig, sc, HS = setup(art, var); c = dict(CASES[nm]);")
io.open(p, 'w', encoding='utf-8', newline='\n').write(t); print('patched')