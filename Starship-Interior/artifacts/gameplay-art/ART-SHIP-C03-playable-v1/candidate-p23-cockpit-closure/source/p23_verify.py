# ART-SHIP-C03 candidate-p23-cockpit-closure (Claude, MAIN517): ray protection report. Compares the first hit of every camera ray (640 x 360, both
# contract cameras) without and with the closure: every ray that now hits the closure must have hit the open cavity (hull skin from behind) before;
# no ray to glass, screens, supports, console, seat, liner, reveal or frame may change. Residual = cavity rays left, with their location.
# Usage: python p23_verify.py <rays before> <rays after> <out json>
import sys, json
import numpy as np
B, A, OUT = (json.load(open(p, encoding='utf-8')) for p in sys.argv[1:3]), None, sys.argv[3]
B, A = list(B)
def cls(r):
    o, piece, slot, back, x, z = r[2], r[4], r[5], r[6], r[7], r[9]
    if o == 'nothing': return 'nothing'
    if o == 'Closure': return 'closure'
    if o == 'Hull': return 'frame' if (x is not None and 830 <= x <= 1000 and z > 135 and slot == 'mat_0000') else ('cavity' if back else 'hullOutside')
    if o == 'Interior':
        if slot == 'mat_0003': return 'screens'
        if piece in ('pilot_seat_base', 'pilot_seat_back'): return 'seat'
        if piece == 'instrument_console': return 'console'
        if piece.endswith('_support'): return 'supports'
        return {'inner_liner': 'liner', 'windshield_reveal': 'reveal'}.get(piece, 'interiorOther')
    return o.lower()
REP = {'method': 'first hit per ray, 640 x 360 per camera, without / with SM_C03_CockpitClosure; cameras = P22 data/views.json, FOV 76', 'views': {}}
for vn in B:
    rb, ra = B[vn]['rows'], A[vn]['rows']; assert len(rb) == len(ra)
    cb = np.array([cls(r) for r in rb]); ca = np.array([cls(r) for r in ra]); n = len(cb); ch = cb != ca
    trans = {}
    for a, b in zip(cb[ch], ca[ch]): trans['%s -> %s' % (a, b)] = trans.get('%s -> %s' % (a, b), 0) + 1
    bad = {k: v for k, v in trans.items() if not k.startswith('cavity -> ')}
    res = [r for r, c in zip(ra, ca) if c == 'cavity']; P = np.array([[r[7], r[8], r[9]] for r in res]) if res else np.zeros((0, 3))
    ij = np.array([[r[0], r[1]] for r in res]) if res else np.zeros((0, 2))
    REP['views'][vn] = {'rays': n, 'before': {k: int((cb == k).sum()) for k in sorted(set(cb))}, 'after': {k: int((ca == k).sum()) for k in sorted(set(ca))}, 'changed': int(ch.sum()), 'transitions': trans,
                        'protectedRaysChanged': int(sum(bad.values())), 'cavityBefore': int((cb == 'cavity').sum()), 'cavityAfter': int(len(res)), 'cavityClosedShare': round(1 - len(res) / max(1, (cb == 'cavity').sum()), 4),
                        'cavityShareOfFrame': [round(float((cb == 'cavity').mean()), 4), round(float(len(res) / n), 4)],
                        'residualHitBoxUECm': {'x': [round(float(P[:, 0].min()), 1), round(float(P[:, 0].max()), 1)], 'y': [round(float(P[:, 1].min()), 1), round(float(P[:, 1].max()), 1)], 'z': [round(float(P[:, 2].min()), 1), round(float(P[:, 2].max()), 1)]} if len(P) else None,
                        'residualScreenBoxPx720': [int(ij[:, 0].min() * 2), int(ij[:, 1].min() * 2), int(ij[:, 0].max() * 2 + 1), int(ij[:, 1].max() * 2 + 1)] if len(ij) else None}
    # where do the residual rays cross the closure plane: above its top (would need a higher wall = glass sight conflict) or below Z 100 (deck slot)
    cr = np.array([[r[10], r[11]] for r in res if r[10] is not None]) if res else np.zeros((0, 2))
    if len(cr): REP['views'][vn]['residualCrossingsAtPlane'] = {'n': len(cr), 'belowZ100': int((cr[:, 1] < 100).sum()), 'aboveWall': int((cr[:, 1] >= 100).sum()),
                                                               'belowZ100Box': [[round(float(cr[cr[:, 1] < 100][:, k].min()), 1), round(float(cr[cr[:, 1] < 100][:, k].max()), 1)] for k in (0, 1)] if (cr[:, 1] < 100).any() else None,
                                                               'aboveWallBox': [[round(float(cr[cr[:, 1] >= 100][:, k].min()), 1), round(float(cr[cr[:, 1] >= 100][:, k].max()), 1)] for k in (0, 1)] if (cr[:, 1] >= 100).any() else None}
json.dump(REP, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('P23_VERIFY', json.dumps({vn: {k: v[k] for k in ('changed', 'transitions', 'protectedRaysChanged', 'cavityBefore', 'cavityAfter', 'cavityClosedShare', 'cavityShareOfFrame', 'residualCrossingsAtPlane') if k in v} for vn, v in REP['views'].items()}))
