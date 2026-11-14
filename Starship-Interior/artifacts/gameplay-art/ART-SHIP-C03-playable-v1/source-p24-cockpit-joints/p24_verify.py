# ART-SHIP-C03 candidate-p24-cockpit-joints (Claude, MAIN519): sightline guard - compare the first hit of every ray (640 x 360, approach / seated /
# seated +/- 30 deg) with the installed P23 closure and with the P24 candidate. A ray to glass / screens / supports / console / seat / liner / reveal /
# frame / deck that changes is a blocked protected sightline. Cavity = the hull skin seen from inside (culled in the game: the hangar shows through).
# This is a sampled guard, not a volume proof. Usage: python p24_verify.py <rays p23> <rays p24> <out json>
import sys, json
import numpy as np
A, B = (json.load(open(p, encoding='utf-8')) for p in sys.argv[1:3]); OUT = sys.argv[3]
def cls(r):
    o, piece, slot, back, x, z = r[5], r[7], r[8], r[9], r[10], r[12]
    if o == 'nothing': return 'nothing'
    if o == 'Closure': return 'closure'
    if o == 'Hull': return 'frame' if (830 <= x <= 1000 and z > 135 and slot == 'mat_0000') else ('cavity' if back else 'hullOutside')
    if o == 'Interior':
        if slot == 'mat_0003': return 'screens'
        if piece in ('pilot_seat_base', 'pilot_seat_back'): return 'seat'
        if piece == 'instrument_console': return 'console'
        if piece.endswith('_support'): return 'supports'
        return {'inner_liner': 'liner', 'windshield_reveal': 'reveal'}.get(piece, 'interiorOther')
    return o.lower()
REP = {'method': 'sampled first-hit rays, 640 x 360 per view; P23 installed vs P24 candidate; not a volume proof', 'views': {}}
for vn in A:
    ca = np.array([cls(r) for r in A[vn]['rows']]); cb = np.array([cls(r) for r in B[vn]['rows']]); n = len(ca); ch = ca != cb
    tr = {}
    for a, b in zip(ca[ch], cb[ch]): tr['%s -> %s' % (a, b)] = tr.get('%s -> %s' % (a, b), 0) + 1
    bad = {k: v for k, v in tr.items() if not (k.startswith('cavity -> ') or k.startswith('closure -> closure') or k == 'closure -> cavity')}
    res = [r for r, c in zip(B[vn]['rows'], cb) if c == 'cavity']; P = np.array([[r[10], r[11], r[12]] for r in res]) if res else np.zeros((0, 3)); ij = np.array([[r[0], r[1]] for r in res]) if res else np.zeros((0, 2))
    REP['views'][vn] = {'rays': n, 'cavityP23': int((ca == 'cavity').sum()), 'cavityP24': int((cb == 'cavity').sum()), 'cavityShareP23': round(float((ca == 'cavity').mean()), 4), 'cavityShareP24': round(float((cb == 'cavity').mean()), 4),
                        'closureToCavity': tr.get('closure -> cavity', 0), 'transitions': tr, 'protectedRaysChanged': int(sum(bad.values())), 'protectedChanges': bad,
                        'residualHitBox': {'x': [round(float(P[:, 0].min()), 1), round(float(P[:, 0].max()), 1)], 'y': [round(float(P[:, 1].min()), 1), round(float(P[:, 1].max()), 1)], 'z': [round(float(P[:, 2].min()), 1), round(float(P[:, 2].max()), 1)]} if len(P) else None,
                        'residualScreenBoxPx720': [int(ij[:, 0].min() * 2), int(ij[:, 1].min() * 2), int(ij[:, 0].max() * 2 + 1), int(ij[:, 1].max() * 2 + 1)] if len(ij) else None}
json.dump(REP, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('P24_VERIFY', json.dumps({vn: {k: v[k] for k in ('cavityP23', 'cavityP24', 'closureToCavity', 'protectedRaysChanged', 'protectedChanges')} for vn, v in REP['views'].items()}))
