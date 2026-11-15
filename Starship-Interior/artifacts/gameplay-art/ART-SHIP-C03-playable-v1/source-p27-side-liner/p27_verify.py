# ART-SHIP-C03 candidate-p27-side-liner (Claude, MAIN527; copied from p26_verify.py): sightline guard - compare the first hit of every ray (640 x
# 360; approach, seated, seated +/- 30 deg, stairs) without and with SM_C03_StarboardLiner (P24 and the delivered P26 in both; P26 = 'p26Liner'). Cavity = the hull skin seen from inside (culled in the
# game: the hangar shows through). Allowed changes: cavity -> liner. Any other change of a ray to glass / screens / supports / console / seat / liner /
# reveal / frame / deck / closure / hull outside is a blocked protected sightline. Sampled guard, not a volume proof.
# Usage: python p27_verify.py <rays without> <rays with> <out json>
import sys, json
import numpy as np
A, B = (json.load(open(p, encoding='utf-8')) for p in sys.argv[1:3]); OUT = sys.argv[3]
def cls(r):
    o, piece, slot, back, x, z = r[5], r[7], r[8], r[9], r[10], r[12]
    if o == 'nothing': return 'nothing'
    if o == 'Closure': return 'closure'
    if o == 'FwdLiner': return 'p26Liner'
    if o == 'Liner': return 'starboardLiner' if not back else 'starboardLinerBack'
    if o == 'Hull': return 'frame' if (830 <= x <= 1000 and z > 135 and slot == 'mat_0000') else ('cavity' if back else 'hullOutside')
    if o == 'Interior':
        if back: return 'interiorBackFace'                                                   # single-sided: culled in the game, like the hull cavity
        if slot == 'mat_0003': return 'screens'
        if piece in ('pilot_seat_base', 'pilot_seat_back'): return 'seat'
        if piece == 'instrument_console': return 'console'
        if piece.endswith('_support'): return 'supports'
        return {'inner_liner': 'liner', 'windshield_reveal': 'reveal'}.get(piece, 'interiorOther')
    return o.lower()
REP = {'method': 'sampled first-hit rays, 640 x 360 per view; installed + P24 + delivered P26 vs + P27 starboard liner; not a volume proof', 'views': {}}
for vn in A:
    ca = np.array([cls(r) for r in A[vn]['rows']]); cb = np.array([cls(r) for r in B[vn]['rows']]); ch = ca != cb; tr = {}
    for a, b in zip(ca[ch], cb[ch]): tr['%s -> %s' % (a, b)] = tr.get('%s -> %s' % (a, b), 0) + 1
    bad = {k: v for k, v in tr.items() if k not in ('cavity -> starboardLiner', 'interiorBackFace -> starboardLiner')}
    res = [r for r, c in zip(B[vn]['rows'], cb) if c == 'cavity']; P = np.array([[r[10], r[11], r[12]] for r in res]) if res else np.zeros((0, 3)); ij = np.array([[r[0], r[1]] for r in res]) if res else np.zeros((0, 2))
    inb = (P[:, 0] >= 925) & (P[:, 0] <= 965) & (P[:, 1] >= 245) & (P[:, 1] <= 285) & (P[:, 2] >= 128) & (P[:, 2] <= 162) if len(P) else np.zeros(0, bool)
    box = lambda Q: {'x': np.round([Q[:, 0].min(), Q[:, 0].max()], 1).tolist(), 'y': np.round([Q[:, 1].min(), Q[:, 1].max()], 1).tolist(), 'z': np.round([Q[:, 2].min(), Q[:, 2].max()], 1).tolist()} if len(Q) else None
    REP['views'][vn] = {'rays': int(len(ca)), 'cavityBefore': int((ca == 'cavity').sum()), 'cavityAfter': int((cb == 'cavity').sum()), 'linerFrontHits': int((cb == 'starboardLiner').sum()), 'linerBackHits': int((cb == 'starboardLinerBack').sum()),
                        'transitions': tr, 'protectedRaysChanged': int(sum(bad.values())), 'protectedChanges': bad,
                        'residualInBounds': box(P[inb]) if len(P) else None, 'residualInBoundsRays': int(inb.sum()), 'residualOutOfBounds': box(P[~inb]) if len(P) else None, 'residualOutOfBoundsRays': int((~inb).sum()),
                        'residualScreenBoxPx720': [int(ij[:, 0].min() * 2), int(ij[:, 1].min() * 2), int(ij[:, 0].max() * 2 + 1), int(ij[:, 1].max() * 2 + 1)] if len(ij) else None}
json.dump(REP, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for vn, v in REP['views'].items(): print('P27_VERIFY', vn, json.dumps({k: v[k] for k in ('cavityBefore', 'cavityAfter', 'linerFrontHits', 'linerBackHits', 'protectedRaysChanged', 'protectedChanges', 'residualInBoundsRays', 'residualInBounds', 'residualOutOfBoundsRays', 'residualOutOfBounds')}))
