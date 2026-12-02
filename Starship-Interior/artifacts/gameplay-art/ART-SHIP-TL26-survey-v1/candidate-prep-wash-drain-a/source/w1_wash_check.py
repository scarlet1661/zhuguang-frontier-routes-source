# TL26 prep wash station drain surface (Claude): checks of versions A and B.
#   static     crossings of the new Interior_Sample faces with every other face of the ship; nearest distance per neighbouring piece
#   internal   crossings between new pieces of one version, named intended (a lip / rib / stop let into its board or sheet) or not
#   core       the temporary core against the ship and the new faces: crossings 0, its support gap (nearest distance)
#   drain      the water path falls towards the basin: A saddle / groove floor heights at the far end and at the spill edge; B deck top at the upstand and at the rim
#   closure    vertical rays every 1 cm over the whole bench top stop on the top, the board / sheet or in the basin (no hole into the bench body)
#   box        every new point inside the prep_wash collision box of the proposal (x 520..640, y 482..539, z -0.6..108)
#   mesh       degenerate limit and coplanar overlap (> 1 mm2) of the new triangles against the ship
# Usage: python w1_wash_check.py <work dir>
import sys, os, json, itertools
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W = sys.argv[1]; LAY = K.jl(os.path.join(W, 'layout.json')); CORE = 'SM_TL26_DemoCore'
INTENDED = {('prep_wash_drainboard', 'prep_wash_drainboard_lip'), ('prep_wash_fold_deck', 'prep_wash_fold_rib'), ('prep_wash_fold_deck', 'prep_wash_fold_stop')}
BOX = (np.array([520.0, 482.0, -0.6]), np.array([640.0, 539.0, 108.0])); OUT = {}; OKALL = True
for ver in ('A', 'B'):
    S = K.Pieces(os.path.join(W, ver, 'data', 'pieces.npz')); core = S.part == CORE; new = S.new & ~core; R = {}
    TN, ON = S.tris(new); others = ~S.new & (S.part != 'SM_TL26_Glass'); TO, OO = S.tris(others)
    lo, hi = TN.reshape(-1, 3).min(0) - 3, TN.reshape(-1, 3).max(0) + 3; nr = ((TO.min(1) <= hi) & (TO.max(1) >= lo)).all(1); TO, OO = TO[nr], OO[nr]
    R['static'] = {'crossings': int(K.crossings(TN, TO)), 'nearestCm': {pc: round(float(K.tri_dist(TN, TO[S.piece[OO] == pc])), 3) for pc in sorted(set(S.piece[OO].tolist()))}}
    internal = {}
    for a, b in itertools.combinations(sorted(set(S.piece[ON].tolist())), 2):
        c = int(K.crossings(TN[S.piece[ON] == a], TN[S.piece[ON] == b]))
        if c: internal['%s | %s' % (a, b)] = {'crossings': c, 'intended': (a, b) in INTENDED or (b, a) in INTENDED}
    R['internal'] = internal
    TC, OC = S.tris(core); TA = np.concatenate([TO, TN]); R['core'] = {'crossings': int(K.crossings(TC, TA)), 'supportGapCm': round(float(K.tri_dist(TC, TA)), 3),
                                                                       'nearestPerPiece': {pc: round(float(K.tri_dist(TC, TN[S.piece[ON] == pc])), 3) for pc in sorted(set(S.piece[ON].tolist()))}}
    P = TN.reshape(-1, 3); R['box'] = {'inside': bool(((P >= BOX[0] - 1e-6) & (P <= BOX[1] + 1e-6)).all()), 'bboxNew': [P.min(0).round(3).tolist(), P.max(0).round(3).tolist()]}
    if ver == 'A':
        B_ = TN[S.piece[ON] == 'prep_wash_drainboard'].reshape(-1, 3); far = B_[np.abs(B_[:, 0] - 524.65) < 1e-6]; spill = B_[np.abs(B_[:, 0] - 567.6) < 1e-6]
        sel = lambda Q, y0, y1: float(Q[(Q[:, 1] > y0) & (Q[:, 1] < y1), 2].min())
        R['drain'] = {'saddleFloorZ': [round(sel(far, 505, 516), 3), round(sel(spill, 505, 516), 3)], 'grooveFloorZ': [round(sel(far, 493, 495), 3), round(sel(spill, 493, 495), 3)], 'spillsOver': 'the board end at x 567.6, over the basin (rim x 566)'}
        dr_ok = R['drain']['saddleFloorZ'][1] < R['drain']['saddleFloorZ'][0] and R['drain']['grooveFloorZ'][1] < R['drain']['grooveFloorZ'][0]
    else:
        TD = TN[S.piece[ON] == 'prep_wash_fold_deck']; top = lambda x: 100.0 - K.ray_first(np.array([x, 512.7, 100.0]), np.array([0.0, 0.0, -1.0]), TD)[0]      # deck top under a ray (between two ribs)
        R['drain'] = {'deckTopZ': {'x 530': round(top(530.0), 3), 'x 545': round(top(545.0), 3), 'x 560': round(top(560.0), 3)}, 'gapsInStopCm': 2.0, 'spillsOver': 'the rim bend at x 566 into the basin'}
        dr_ok = top(530.0) > top(545.0) > top(560.0)
    TI, OI = S.tris(S.part == 'SM_TL26_Interior_Sample'); TI = TI[((TI.min(1) <= [640, 539, 120]) & (TI.max(1) >= [520, 482, 60])).all(1)]; leak = []      # closure: vertical rays over the whole bench top
    for gx in np.arange(521.75, 638.5, 1.0):
        for gy in np.arange(483.75, 537.5, 1.0):
            h, k = K.ray_first(np.array([gx, gy, 120.0]), np.array([0.0, 0.0, -1.0]), TI)
            if h is None or 120.0 - h < 73.9: leak.append([round(gx, 2), round(gy, 2)])
    R['closure'] = {'raysPerCm2': 1, 'leaks': len(leak), 'first': leak[:5]}
    dm, co = K.mesh_checks(S); R['mesh'] = {'minCross2': dm, 'coplanar': co}
    ok = not leak and R['static']['crossings'] == 0 and all(v['intended'] for v in internal.values()) and R['core']['crossings'] == 0 and R['box']['inside'] and dr_ok and dm >= 1e-6 and not co['pairsAbove1mm2']
    R['drainOk'] = bool(dr_ok); R['ok'] = bool(ok); OKALL &= ok; OUT[ver] = R
    print(ver, 'ok', ok, json.dumps(R['static']), json.dumps(internal), json.dumps(R['core']), json.dumps(R['drain']), json.dumps(R['box']), 'mesh', dm, co['maxOverlapMm2'], co['where'])
OUT['allPassed'] = bool(OKALL); json.dump(OUT, open(os.path.join(W, 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o)); print('ALL', OKALL)
