# TL26 machinery handover study (Claude): negative controls for mh_check.py - the sweep must report a hit when the handover is done wrong.
# Usage: python -B mh_negtest.py <work dir>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
WORK = sys.argv[1]; LO = json.load(open(os.path.join(WORK, 'data', 'layout.json'), encoding='utf-8')); MOD = LO['module']['part']; TRAVEL = LO['accepted']['travel']
def tr(dx, dy, dz): return np.array([[1, 0, 0, dx], [0, 1, 0, dy], [0, 0, 1, dz], [0, 0, 0, 1]], float)
out = {}
for tag in ('A', 'B'):
    C = B.Pieces(os.path.join(WORK, 'data', 'pieces_%s.npz' % tag)); P = LO['parts'][tag]; sup = tuple(P['group']) + tuple(P.get('legs', ()))
    fixed, _ = C.tris(~np.isin(C.part, sup + (MOD,) + tuple(LO['module']['hooks']))); m = (fixed.reshape(len(fixed), -1, 3).max(1) >= [-402, -445, -5]).all(1) & (fixed.reshape(len(fixed), -1, 3).min(1) <= [-190, -100, 240]).all(1); fixed = fixed[m]
    Ts, _ = C.tris(np.isin(C.part, sup)); r = {}
    up = {P['strips']: tr(0, 0, 3.0)}
    for nm, xf in (('slide 1 cm past the stop WITHOUT the lift', {MOD: tr(0, TRAVEL + 1.0, 0)}), ('lift only 1.5 cm then slide 1 cm', {MOD: tr(0, TRAVEL + 1.0, 1.5)}), ('seat 2 cm short of the keeper tabs, lowered', {MOD: tr(0, TRAVEL + LO[tag]['slide'] - 2.0, 0)}),
                   ('slide 1.5 cm past the seat on the raised strips', dict(up, **{MOD: tr(0, TRAVEL + LO[tag]['slide'] + 1.5, 3.0)}))):
        Tm, _ = C.tris(C.part == MOD, xf); Tsx, _ = C.tris(np.isin(C.part, sup), xf); r[nm] = {'x fixed': int(B.crossings(Tm, fixed)), 'x support': int(B.crossings(Tm, Tsx))}
    if tag == 'B':
        Tc, _ = C.tris(np.isin(C.part, sup), {p: tr(3.0, 0, 0) for p in sup}); r['cart docked 3 cm off to +X'] = {'x fixed': int(B.crossings(Tc, fixed))}
    out[tag] = r
print(json.dumps(out, indent=1))
