# TL26 archive rack cassette faces B rolled out (Claude): checks of the 14 new faces (piece names archive_face_*).
#   static     crossings with every other face of the ship (exact tri-tri), nearest distance per neighbouring piece
#   movable    crossings and nearest distance against the movable archive cassette, slides, bars and cores in every archive state of placements.json and as authored
#   aisle      front-most point against the rack face plane (y 498); the archive_racks collision box (y 483.6..539) holds every new point
#   sight      per slot: first hit from the two B2 eyes towards the slot's yellow release (the release itself, or what hides it)
#   mesh       degenerate limit and coplanar overlap (> 1 mm2) of the new triangles against the ship
#   fbx        the reissued SM_TL26_Interior_Sample.fbx against the current file (candidate-b3-g2-glovebox-a): kept polygons equal by per-corner signature, dropped / added counts
# Usage: python m2_check.py <staging-p0> <work dir> <placements.json> <b3-g2 package>
import sys, os, json, collections
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
P0, W, PLJ, G2 = sys.argv[1:5]; jl = K.jl; MECH = {m['id']: m for m in jl(os.path.join(P0, 'data', 'mechanisms.json'))['mechanisms']}; PL = jl(PLJ)['states']; LAY = jl(os.path.join(W, 'data', 'layout.json'))
EYES = {'archive_turn': (296.0, 196.0, 162.0), 'archive_near': (265.0, 420.0, 162.0)}; MOV = ['SM_TL26_ArchiveCassette', 'SM_TL26_ArchiveSlide', 'SM_TL26_CassetteBarMain', 'SM_TL26_CassetteBarControl', 'SM_TL26_SampleMain', 'SM_TL26_SampleControl']
S = K.Pieces(os.path.join(W, 'data', 'pieces.npz')); new = S.new.copy(); R = {}
TN, ON = S.tris(new); others = ~S.new & ~np.isin(S.part, MOV + ['SM_TL26_Glass']); TO, OO = S.tris(others)
lo, hi = TN.reshape(-1, 3).min(0) - 3.0, TN.reshape(-1, 3).max(0) + 3.0; near = ((TO.min(1) <= hi) & (TO.max(1) >= lo)).all(1); TO, OO = TO[near], OO[near]
R['static'] = {'crossings': int(K.crossings(TN, TO)), 'nearestCm': {pc: round(float(K.tri_dist(TN, TO[S.piece[OO] == pc])), 3) for pc in sorted(set(S.piece[OO].tolist()))}}
mv = {}
for st, xf in list(PL.items()) + [('asAuthored', None)]:
    if xf is not None and not st.startswith('archive'): continue
    TM, OM = S.tris(np.isin(S.part, MOV), xf); mv[st] = {'crossings': int(K.crossings(TN, TM)), 'nearestCm': round(float(K.tri_dist(TN, TM)), 3)}
R['movable'] = mv
BOX = (np.array([200.0, 483.6, -0.6]), np.array([330.0, 539.0, 200.0])); P = TN.reshape(-1, 3)
R['aisle'] = {'frontMostY': round(float(P[:, 1].min()), 3), 'rackFaceY': 498.0, 'clearOfAisle': bool(P[:, 1].min() >= 498.0), 'insideCollisionBox': bool(((P >= BOX[0] - 1e-6) & (P <= BOX[1] + 1e-6)).all())}
SG = {}
for k, v in LAY['slots'].items():
    xm = v['xCentre']; z0 = v['barZ'][0]; tgt = np.array([xm, 498.6 + 0.29, z0 - 1.4])
    SG[k] = {}
    for nm, eye in EYES.items():
        hp, gap = K.hit_piece(S, MECH, {}, eye, tgt, skip_parts=('SM_TL26_Glass',))
        rel = [f for f in np.flatnonzero(S.piece == 'archive_face_release') if abs(S.pts[S.off[f]:S.off[f + 1]].mean(0)[0] - xm) < 1 and abs(S.pts[S.off[f]:S.off[f + 1]].mean(0)[2] - (z0 - 0.8)) < 2]
        SG[k][nm] = hp if hp != 'archive_face_release' else 'release'
R['sight'] = {'perSlot': SG, 'releaseFirstHit': {nm: sum(1 for k in SG if SG[k][nm] == 'release') for nm in EYES}, 'slots': len(SG)}
S2 = K.Pieces(os.path.join(W, 'data', 'pieces.npz')); dm, co = K.mesh_checks(S2); R['mesh'] = {'minCross2': dm, 'coplanar': co}
if os.path.isdir(os.path.join(W, 'fbx')):
    tri = int(sum(S.n[f] - 2 for f in np.flatnonzero(S.part == 'SM_TL26_Interior_Sample')))
    FB, okF = K.fbx_checks(S, {'SM_TL26_Interior_Sample': {'droppedPieces': ['archive_cassette', 'archive_cassette_grip'], 'droppedFaces': LAY['droppedFaces'], 'newFaces': LAY['newFaces'], 'triangles': tri}}, W, lambda part: G2)
    R['fbx'] = FB; R['fbxOk'] = bool(okF)
ok = R['static']['crossings'] == 0 and all(v['crossings'] == 0 for v in mv.values()) and R['aisle']['clearOfAisle'] and R['aisle']['insideCollisionBox'] and dm >= 1e-6 and not co['pairsAbove1mm2'] and R.get('fbxOk', True)
R['allPassed'] = bool(ok)
json.dump(R, open(os.path.join(W, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('ALL', ok); print(json.dumps({k: R[k] for k in ('static', 'aisle')})); print(json.dumps(mv)); print(json.dumps(R['sight']['releaseFirstHit']), json.dumps({k: v for k, v in SG.items() if 'release' not in v.values() or any(x != 'release' for x in v.values())}))
print('mesh', dm, co['maxOverlapMm2'], co['pairsAbove1mm2']); print('fbx', json.dumps(R.get('fbx'))[:900] if 'fbx' in R else 'no fbx yet')
