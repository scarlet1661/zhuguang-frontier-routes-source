# TL26 prep cold store (Claude): checks of versions A and B (and of the current door for the swing).
#   static    crossings of the new faces with every other face of the ship (glass excluded); nearest distance per neighbouring piece
#   internal  crossings between new pieces of one version, named intended (leaves, straps, plates, lips let in) or not
#   box       every new point inside the prep_cold_store collision box (x 411.3..470, y 474.4..539, z -0.6..200) -> aisle and collision kept
#   swing     each door turned about its hinge axis in 5 degree steps to 100 degrees (latch side towards -Y): first angle at which it crosses anything fixed
#   mesh      degenerate limit and coplanar overlap (> 1 mm2) of the new triangles against the ship
# Usage: python c1_cold_check.py <work dir> <base pieces.npz>
import sys, os, json, itertools, math
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W, BASE = sys.argv[1:3]
INTENDED = {frozenset(p) for p in (('prep_cold_hinge', 'prep_cold_hinge_arm'), ('prep_cold_hinge_arm', 'prep_cold_hinge_strap'), ('prep_cold_hinge', 'prep_cold_frame'),
                                     ('prep_cold_door', 'prep_cold_hinge_strap'), ('prep_cold_door', 'prep_cold_latch_base'), ('prep_cold_latch_base', 'prep_cold_latch_boss'),
                                     ('prep_cold_latch_boss', 'prep_cold_latch_lever'), ('prep_cold_latch_lever', 'prep_cold_latch_tongue'), ('prep_cold_frame', 'prep_cold_latch_keeper'),
                                     ('prep_cold_door_lower', 'prep_cold_hinge'), ('prep_cold_door_upper', 'prep_cold_hinge'), ('prep_cold_door_lower', 'prep_cold_lip_lower'),
                                     ('prep_cold_door_upper', 'prep_cold_lip_upper'), ('prep_cold_door_lower', 'prep_cold_gasket'), ('prep_cold_door_upper', 'prep_cold_gasket'))}
BOX = (np.array([411.3, 474.4, -0.6]), np.array([470.0, 539.0, 200.0]))
SWING = {'now': [((412.6, 479.2), ('prep_cold_door', 'prep_cold_grip', 'prep_cold_grip_post', 'prep_cold_display'))],
         'A': [((412.9, 476.4), ('prep_cold_door', 'prep_cold_hinge_arm', 'prep_cold_hinge_strap', 'prep_cold_latch_base', 'prep_cold_latch_lever', 'prep_cold_latch_boss', 'prep_cold_latch_tongue', 'prep_cold_display'))],
         'B': [((412.6, 479.2), ('prep_cold_door_lower', 'prep_cold_lip_lower')), ((412.6, 479.2), ('prep_cold_door_upper', 'prep_cold_lip_upper', 'prep_cold_display'))]}
SWING_IGNORE = {'prep_cold_hinge'}                                                   # the barrel sits on the axis and is let into the door corner (as the old hinges)
def swing(S, axis, moving):
    near = ((S.pts.min(0) * 0).astype(bool))
    mv = np.isin(S.piece, moving) & (S.part == 'SM_TL26_Interior_Sample'); fx = ~mv & ~np.isin(S.piece, list(SWING_IGNORE)) & (S.part != 'SM_TL26_Glass')
    TM, _ = S.tris(mv); TF, OF = S.tris(fx); keep = ((TF.min(1) <= [480, 600, 210]) & (TF.max(1) >= [330, 400, -5])).all(1); TF, OF = TF[keep], OF[keep]
    first = None; hit = None
    for deg in range(5, 101, 5):
        a = math.radians(-deg); c, s = math.cos(a), math.sin(a); R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]]); p = np.array([axis[0], axis[1], 0.0])
        T = (TM - p) @ R.T + p
        lo, hi = T.reshape(-1, 3).min(0) - 1, T.reshape(-1, 3).max(0) + 1; nr = ((TF.min(1) <= hi) & (TF.max(1) >= lo)).all(1)
        if nr.any() and K.crossings(T, TF[nr]):
            first = deg; hit = sorted(set((S.part[OF[nr]] + ':' + S.piece[OF[nr]]).tolist()))[:6]; break
    return {'axis': list(axis), 'moving': list(moving), 'freeTo': (first - 5) if first else 100, 'firstContactDeg': first, 'contactNear': hit}
OUT = {}; OKALL = True
SB = K.Pieces(BASE); OUT['now'] = {'swing': [swing(SB, ax, mv) for ax, mv in SWING['now']]}; print('now', json.dumps(OUT['now']))
for ver in ('A', 'B'):
    S = K.Pieces(os.path.join(W, ver, 'data', 'pieces.npz')); new = S.new; R = {}
    TN, ON = S.tris(new); others = ~S.new & (S.part != 'SM_TL26_Glass'); TO, OO = S.tris(others)
    lo, hi = TN.reshape(-1, 3).min(0) - 3, TN.reshape(-1, 3).max(0) + 3; nr = ((TO.min(1) <= hi) & (TO.max(1) >= lo)).all(1); TO, OO = TO[nr], OO[nr]
    R['static'] = {'crossings': int(K.crossings(TN, TO)), 'nearestCm': {pc: round(float(K.tri_dist(TN, TO[S.piece[OO] == pc])), 3) for pc in sorted(set(S.piece[OO].tolist()))}}
    if R['static']['crossings']:
        R['static']['byPiece'] = {pn: int(K.crossings(TN[S.piece[ON] == pn], TO)) for pn in sorted(set(S.piece[ON].tolist())) if K.crossings(TN[S.piece[ON] == pn], TO)}
        R['static']['withOld'] = {po: int(K.crossings(TN, TO[S.piece[OO] == po])) for po in sorted(set(S.piece[OO].tolist())) if K.crossings(TN, TO[S.piece[OO] == po])}
    internal = {}
    for a, b in itertools.combinations(sorted(set(S.piece[ON].tolist())), 2):
        c = int(K.crossings(TN[S.piece[ON] == a], TN[S.piece[ON] == b]))
        if c: internal['%s | %s' % (a, b)] = {'crossings': c, 'intended': frozenset((a, b)) in INTENDED}
    R['internal'] = internal
    P = TN.reshape(-1, 3); R['box'] = {'inside': bool(((P >= BOX[0] - 1e-6) & (P <= BOX[1] + 1e-6)).all()), 'bboxNew': [P.min(0).round(3).tolist(), P.max(0).round(3).tolist()],
                                     'aisleR1': 'route R1 runs along y 405: nearest new point y %.2f -> %.1f cm' % (P[:, 1].min(), P[:, 1].min() - 405.0)}
    R['swing'] = [swing(S, ax, mv) for ax, mv in SWING[ver]]
    dm, co = K.mesh_checks(S); R['mesh'] = {'minCross2': dm, 'coplanar': co}
    ok = R['static']['crossings'] == 0 and all(v['intended'] for v in internal.values()) and R['box']['inside'] and all(s['freeTo'] >= 90 for s in R['swing']) and dm >= 1e-6 and not co['pairsAbove1mm2']
    R['ok'] = bool(ok); OKALL &= ok; OUT[ver] = R
    print(ver, 'ok', ok, json.dumps(R['static']), json.dumps(internal), json.dumps(R['box']), json.dumps(R['swing']), 'mesh', dm, co['maxOverlapMm2'], co['where'], co['pairsAbove1mm2'])
OUT['allPassed'] = bool(OKALL); json.dump(OUT, open(os.path.join(W, 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o)); print('ALL', OKALL)
