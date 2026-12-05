# TL26 loaded-cart route study (Claude): probe of the base (candidate-machinery-handover-b, read only): fixed things in the machinery room, the loaded cart's pieces, the door leaf.
# Usage: python -B mr_probe.py <candidate-machinery-handover-b dir>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
BASE = sys.argv[1]; j = os.path.join; S = K.Pieces(j(BASE, 'data', 'pieces.npz')); PL = K.jl(j(BASE, 'data', 'placements.json')); CB = K.jl(j(BASE, 'data', 'collision-proposal.json'))
r1 = lambda v: [round(float(q), 2) for q in v]
print('parts', sorted(set(S.part)))
print('-- fixed collision boxes near the room')
for c in ('bulkheads', 'furniture', 'hull', 'exterior'):
    for x in CB[c]:
        a, b = x['min'], x['max']
        if b[0] > -410 and a[0] < -190 and b[1] > -390 and a[1] < -150 and b[2] > 0.5: print(c, x['name'], a, b)
print('-- moving boxes near the room (not cart / module)')
for x in CB['moving']:
    if x.get('mechanism') in ('service_cart', 'service_module'): continue
    a, b = x['min'], x['max']
    if b[0] > -410 and a[0] < -190 and b[1] > -390 and a[1] < -150: print(x['name'], x.get('mechanism'), json.dumps(x.get('states', {})))
print('-- Interior_Crew pieces with vertices inside the open aisle volume')
IC = 'SM_TL26_Interior_Crew'; LO, HI = np.array([-399.9, -344.9, 0.3]), np.array([-204.1, -195.1, 229.0]); acc = {}
for f in np.flatnonzero(S.part == IC):
    P = S.pts[S.off[f]:S.off[f + 1]]; m = ((P > LO) & (P < HI)).all(1)
    if m.any(): acc.setdefault(S.piece[f], []).append(P)
for pc, L in sorted(acc.items()): P = np.concatenate(L); print(pc, len(L), r1(P.min(0)), r1(P.max(0)))
print('-- other parts in the room')
for p in sorted(set(S.part)):
    if p == IC: continue
    P = np.concatenate([S.pts[S.off[f]:S.off[f + 1]] for f in np.flatnonzero(S.part == p)])
    if P[:, 0].max() > -410 and P[:, 0].min() < -190 and P[:, 1].max() > -390 and P[:, 1].min() < -150:
        print(p, r1(P.min(0)), r1(P.max(0)))
        for pc in sorted(set(S.piece[S.part == p])):
            Q = np.concatenate([S.pts[S.off[f]:S.off[f + 1]] for f in np.flatnonzero((S.part == p) & (S.piece == pc))]); print('   ', pc, int(((S.part == p) & (S.piece == pc)).sum()), r1(Q.min(0)), r1(Q.max(0)))
print('-- states'); print({k: sorted(q.replace('SM_TL26_', '') for q in v) for k, v in PL['states'].items()})
for m in PL['mechanisms']:
    if 'door' in m['id'] or 'hook' in m['id']: print(json.dumps({k: v for k, v in m.items() if k != 'states'}, ensure_ascii=False)[:500])
print('follow', PL['follow']); print('landed MOD', PL['states']['cart_landed']['SM_TL26_ServiceModule'])
