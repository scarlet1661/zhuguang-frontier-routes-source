# TL26 archive rack cassette face study (Claude): checks of versions A and B (new faces of the chosen slot; the glove proxy is left out).
#   static     crossings with every other face of the ship (exact tri-tri) and the nearest distance per neighbouring piece (rack frame, dividers, runners, stop lip, neighbour cassettes)
#   movable    nearest distance and crossings against the movable archive cassette, its slides, bars and cores in every archive state of placements.json
#   aisle      front-most point against the rack face plane (y 498): nothing of the new face reaches into the aisle
#   sight      first hit from the two B2 eyes (archive_turn, archive_near) towards the yellow release: is it the release itself
#   glove      the opening the gloved fingers use (from layout.json) and a crossing test of the glove proxy against the cassette face (fingers fit without touching)
#   mesh       degenerate limit and coplanar overlap (> 1 mm2) of the new triangles against the ship
# Usage: python m1_check.py <staging-p0> <work dir (A/, B/, layout.json)> <placements.json>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
P0, W, PLJ = sys.argv[1:4]; jl = K.jl; MECH = {m['id']: m for m in jl(os.path.join(P0, 'data', 'mechanisms.json'))['mechanisms']}; PL = jl(PLJ)['states']; LAY = jl(os.path.join(W, 'layout.json'))
EYES = {'archive_turn': (296.0, 196.0, 162.0), 'archive_near': (265.0, 420.0, 162.0)}; MOV = ['SM_TL26_ArchiveCassette', 'SM_TL26_ArchiveSlide', 'SM_TL26_CassetteBarMain', 'SM_TL26_CassetteBarControl', 'SM_TL26_SampleMain', 'SM_TL26_SampleControl']
OUT = {}; OKALL = True
for ver in ('A', 'B'):
    S = K.Pieces(os.path.join(W, ver, 'data', 'pieces.npz')); new = S.new & (S.part == 'SM_TL26_Interior_Sample'); glove = S.part == 'SM_TL26_GloveProxy'; R = {}
    TN, ON = S.tris(new); others = ~S.new & ~np.isin(S.part, MOV + ['SM_TL26_Glass']); TO, OO = S.tris(others)
    lo, hi = TN.reshape(-1, 3).min(0) - 3.0, TN.reshape(-1, 3).max(0) + 3.0; near = ((TO.min(1) <= hi) & (TO.max(1) >= lo)).all(1); TO, OO = TO[near], OO[near]
    cr = K.crossings(TN, TO); R['static'] = {'crossings': int(np.sum(cr)) if not isinstance(cr, (int, float)) else int(cr)}
    dist = {}
    for pcn in sorted(set(S.piece[OO].tolist())):
        m = S.piece[OO] == pcn; d = K.tri_dist(TN, TO[m]); dist[pcn] = round(float(np.min(d)), 3)
    R['static']['nearestCm'] = dist
    mv = {}
    for st, xf in PL.items():
        if not st.startswith('archive'): continue
        TM, OM = S.tris(np.isin(S.part, MOV), xf); c2 = K.crossings(TN, TM); d = K.tri_dist(TN, TM); mv[st] = {'crossings': int(np.sum(c2)), 'nearestCm': round(float(np.min(d)), 3)}
    TM, OM = S.tris(np.isin(S.part, MOV)); d = K.tri_dist(TN, TM); mv['asAuthored (16 cm out)'] = {'crossings': int(np.sum(K.crossings(TN, TM))), 'nearestCm': round(float(np.min(d)), 3)}
    R['movable'] = mv
    R['aisle'] = {'frontMostY': round(float(TN[..., 1].min()), 3), 'rackFaceY': 498.0, 'clearOfAisle': bool(TN[..., 1].min() >= 498.0)}
    rel = S.piece == 'archive_face_%s_release' % ver; RP = np.concatenate([S.pts[S.off[f]:S.off[f + 1]] for f in np.flatnonzero(rel)]); tgt = RP.mean(0) + np.array([0.0, -0.21, 0.0]); tgt[2] = RP[:, 2].min() + 0.3
    R['sight'] = {}
    for nm, eye in EYES.items():
        hp, gap = K.hit_piece(S, MECH, {}, eye, tgt, skip_parts=('SM_TL26_Glass', 'SM_TL26_GloveProxy')); R['sight'][nm] = {'target': tgt.round(2).tolist(), 'firstHit': hp, 'missCm': gap}
    TG, OG = S.tris(glove); TNb = TN[~np.isin(S.piece[ON], ['archive_face_%s_release' % ver])]; cg = K.crossings(TG, TNb); R['glove'] = {'layout': LAY[ver], 'gloveCrossingsWithFace': int(np.sum(cg)), 'gloveNearestCm': round(float(np.min(K.tri_dist(TG, TNb))), 3), 'note': 'against the face without the release, which the fingers push to unlock'}
    S2 = K.Pieces(os.path.join(W, ver, 'data', 'pieces.npz')); S2.new = S2.new & (S2.part == 'SM_TL26_Interior_Sample'); dm, co = K.mesh_checks(S2); R['mesh'] = {'minCross2': dm, 'coplanar': co}
    ok = R['static']['crossings'] == 0 and all(v['crossings'] == 0 for v in mv.values()) and R['aisle']['clearOfAisle'] and all(v['firstHit'] == 'archive_face_%s_release' % ver for v in R['sight'].values()) and dm >= 1e-6 and not co['pairsAbove1mm2'] and R['glove']['gloveCrossingsWithFace'] == 0
    R['ok'] = bool(ok); OKALL &= ok; OUT[ver] = R
    print(ver, 'ok', ok, json.dumps({k: R[k] for k in ('static', 'aisle', 'sight')}), json.dumps(R['movable']), 'glove', R['glove']['gloveCrossingsWithFace'], R['glove']['gloveNearestCm'], 'mesh', dm, co['maxOverlapMm2'])
OUT['allPassed'] = bool(OKALL); json.dump(OUT, open(os.path.join(W, 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o)); print('ALL', OKALL)
