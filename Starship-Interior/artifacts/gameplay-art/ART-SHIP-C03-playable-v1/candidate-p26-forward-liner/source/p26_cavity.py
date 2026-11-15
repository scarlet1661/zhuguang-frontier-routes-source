# ART-SHIP-C03 candidate-p26-forward-liner (Claude, MAIN526): where the installed P24 cockpit still shows the hull from inside (the culled skin; the
# game shows the hangar). Classes as p24_verify.py. For every cavity ray: the hit point, whether it lies inside the MAIN526 bounds, and where the ray
# crosses the X 984 plane. Usage: python p26_cavity.py <rays json> <out json>
import sys, json
import numpy as np
R = json.load(open(sys.argv[1], encoding='utf-8')); OUT = sys.argv[2]
def cls(r):
    o, piece, slot, back, x, z = r[5], r[7], r[8], r[9], r[10], r[12]
    if o == 'nothing': return 'nothing'
    if o in ('Closure', 'Liner'): return o.lower()
    if o == 'Hull': return 'frame' if (830 <= x <= 1000 and z > 135 and slot == 'mat_0000') else ('cavity' if back else 'hullOutside')
    if o == 'Interior':
        if slot == 'mat_0003': return 'screens'
        if piece in ('pilot_seat_base', 'pilot_seat_back'): return 'seat'
        if piece == 'instrument_console': return 'console'
        if piece.endswith('_support'): return 'supports'
        return {'inner_liner': 'liner', 'windshield_reveal': 'reveal'}.get(piece, 'interiorOther')
    return o.lower()
REP = {}
for vn, v in R.items():
    E = np.array(v['eye'], float); C = [r for r in v['rows'] if cls(r) == 'cavity']; P = np.array([[r[10], r[11], r[12]] for r in C]) if C else np.zeros((0, 3)); D = np.array([[r[2], r[3], r[4]] for r in C]) if C else np.zeros((0, 3))
    inb = (P[:, 0] >= 983.5) & (P[:, 0] <= 1065) & (np.abs(P[:, 1]) <= 285) & (P[:, 2] >= 90) & (P[:, 2] <= 225) if len(P) else np.zeros(0, bool)
    t = (984.0 - E[0]) / np.where(np.abs(D[:, 0]) > 1e-9, D[:, 0], 1e-9) if len(P) else np.zeros(0); cr = E + t[:, None] * D if len(P) else np.zeros((0, 3))
    fwd = P[:, 0] > 984.0 if len(P) else np.zeros(0, bool)
    box = lambda Q: {'x': np.round([Q[:, 0].min(), Q[:, 0].max()], 1).tolist(), 'y': np.round([Q[:, 1].min(), Q[:, 1].max()], 1).tolist(), 'z': np.round([Q[:, 2].min(), Q[:, 2].max()], 1).tolist()} if len(Q) else None
    REP[vn] = {'rays': len(v['rows']), 'classes': {c: int(n) for c, n in zip(*np.unique([cls(r) for r in v['rows']], return_counts=True))}, 'cavity': len(C), 'cavityInBounds': int(inb.sum()), 'cavityForwardOfX984': int(fwd.sum()),
               'hitBoxAll': box(P), 'hitBoxOutOfBounds': box(P[~inb]) if len(P) else None, 'crossingX984OfForwardHits': box(cr[fwd]) if len(P) else None,
               'outOfBoundsSamples': np.round(P[~inb][:8], 1).tolist() if len(P) else []}
    print(vn, json.dumps({k: REP[vn][k] for k in ('cavity', 'cavityInBounds', 'cavityForwardOfX984', 'hitBoxAll', 'hitBoxOutOfBounds', 'crossingX984OfForwardHits')}))
json.dump(REP, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1)
