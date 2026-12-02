# TL26 prep glovebox glove ports (Claude): checks of versions A and B (new pieces glove_port_*).
#   static     crossings of the new faces with every other face of the ship (gloves, panel, rack faces B, ...); nearest distance per neighbouring piece
#   internal   crossings between new pieces of one version, each pair named intended (a part let into another: hinge / ears / catch on the clamp band) or not
#   bore       smallest distance of any new vertex from its port axis (the glove's bore r 6.85 must stay free) and of any glove vertex
#   movable    crossings / nearest distance against the glovebox door, latch and work tray in every glovebox state of placements.json
#   mesh       degenerate limit and coplanar overlap (> 1 mm2) of the new triangles against the ship
# Usage: python g1_check.py <work dir> <placements.json (b3-g2)>
import sys, os, json, itertools
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W, PLJ = sys.argv[1:3]; PL = K.jl(PLJ)['states']; MOV = ['SM_TL26_GloveboxDoor', 'SM_TL26_GloveboxLatch', 'SM_TL26_GloveboxTray']; AX = [(363.5, 101.0), (399.5, 101.0)]
INTENDED = {('glove_port_A_bolt', 'glove_port_A_ring'), ('glove_port_B_base', 'glove_port_B_bolt'), ('glove_port_B_clamp', 'glove_port_B_hinge'), ('glove_port_B_clamp', 'glove_port_B_ear'), ('glove_port_B_catch', 'glove_port_B_ear')}
OUT = {}; OKALL = True
for ver in ('A', 'B'):
    S = K.Pieces(os.path.join(W, ver, 'data', 'pieces.npz')); new = S.new; R = {}
    TN, ON = S.tris(new); others = ~new & ~np.isin(S.part, MOV + ['SM_TL26_Glass']); TO, OO = S.tris(others)
    lo, hi = TN.reshape(-1, 3).min(0) - 3, TN.reshape(-1, 3).max(0) + 3; nr = ((TO.min(1) <= hi) & (TO.max(1) >= lo)).all(1); TO, OO = TO[nr], OO[nr]
    R['static'] = {'crossings': int(K.crossings(TN, TO)), 'crossingsPerPiece': {pc: int(K.crossings(TN, TO[S.piece[OO] == pc])) for pc in sorted(set(S.piece[OO].tolist())) if K.tri_dist(TN, TO[S.piece[OO] == pc]) == 0.0}, 'nearestCm': {pc: round(float(K.tri_dist(TN, TO[S.piece[OO] == pc])), 3) for pc in sorted(set(S.piece[OO].tolist()))}}
    pcs = sorted(set(S.piece[ON].tolist())); internal = {}
    for a, b in itertools.combinations(pcs, 2):
        c = int(K.crossings(TN[S.piece[ON] == a], TN[S.piece[ON] == b]))
        if c: internal['%s | %s' % (a, b)] = {'crossings': c, 'intended': (a, b) in INTENDED or (b, a) in INTENDED}
    R['internal'] = internal
    P = TN.reshape(-1, 3); rmin = min(float(np.hypot(P[:, 1] - y, P[:, 2] - z)[np.abs(P[:, 1] - y) < 15].min()) for y, z in AX)
    G = np.concatenate([S.pts[S.off[f]:S.off[f + 1]] for f in np.flatnonzero(S.piece == 'prep_glovebox_glove_in_rnd')]); G = G[G[:, 0] < 600.3]
    gmin = min(float(np.hypot(G[:, 1] - y, G[:, 2] - z)[np.abs(G[:, 1] - y) < 15].min()) for y, z in AX)
    R['bore'] = {'newMinRadiusCm': round(rmin, 3), 'gloveBoreRadiusCm': round(gmin, 3), 'clear': bool(rmin >= gmin - 1e-6)}
    mv = {}
    for st, xf in list(PL.items()) + [('asAuthored', None)]:
        if xf is not None and 'glovebox' not in st: continue
        TM, OM = S.tris(np.isin(S.part, MOV), xf)
        if len(TM): mv[st] = {'crossings': int(K.crossings(TN, TM)), 'nearestCm': round(float(K.tri_dist(TN, TM)), 3)}
    R['movable'] = mv
    dm, co = K.mesh_checks(S); R['mesh'] = {'minCross2': dm, 'coplanar': co}
    ok = R['static']['crossings'] == 0 and all(v['intended'] for v in internal.values()) and R['bore']['clear'] and all(v['crossings'] == 0 for v in mv.values()) and dm >= 1e-6 and not co['pairsAbove1mm2']
    R['ok'] = bool(ok); OKALL &= ok; OUT[ver] = R
    print(ver, 'ok', ok, json.dumps(R['static']), json.dumps(internal), json.dumps(R['bore']), json.dumps(mv), 'mesh', dm, co['maxOverlapMm2'], co['where'])
OUT['allPassed'] = bool(OKALL); json.dump(OUT, open(os.path.join(W, 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o)); print('ALL', OKALL)
