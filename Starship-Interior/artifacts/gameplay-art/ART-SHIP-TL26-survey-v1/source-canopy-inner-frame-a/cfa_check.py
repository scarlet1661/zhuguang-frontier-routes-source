# TL26 canopy inner frame A, formal (Claude): checks of the reissued SM_TL26_Interior_Crew.
#   study  the preview's own checks (cf_check.py, run on the formal build into data/check-study-rules.json) for A: passed, the same joins with the ship, glass 0, sight 78/81 same points,
#          forward glass pixels equal to the preview A (the collar rim is not seen against glass), coplanar 0
#   fbx    Interior_Crew against candidate-helm-door-b (1d676198): every base polygon kept by per-corner signature, the 963 A faces added, none removed; meta, triangles, bounds
#   coll   no box of the current proposal (candidate-helm-door-b, 241) overlaps the bounding box of the new pieces: the canopy liner and nose cap they sit on have none, so none is added
#   frames formal frames against the preview A frames (same cameras): per-channel max difference, share of pixels off by more than 8, MD5 (the collar rim differs on purpose)
# Usage: python -B cfa_check.py <work dir> <preview-canopy-inner-frame dir> <candidate-helm-door-b dir>
import sys, os, json, hashlib
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W, PRE, HDB = sys.argv[1:4]; j = os.path.join; IC = 'SM_TL26_Interior_Crew'
SP = K.jl(j(W, 'data', 'split.json')); CS = K.jl(j(W, 'data', 'check-study-rules.json')); CP = K.jl(j(PRE, 'data', 'check.json'))
a, p = CS['versions']['A'], CP['versions']['A']
st = {'passed': a['passed'], 'joinsWithShip': a['joinsWithShip'], 'joinsWithShipPreview': p['joinsWithShip'], 'unintendedJoins': a['unintendedJoins'], 'crossingsWithGlass': a['crossingsWithGlass'],
      'minDistToGlassCm': a['minDistToGlassCm'], 'forwardGlassPx': a['forwardGlassPx'], 'forwardGlassPxPreview': p['forwardGlassPx'], 'forwardGlassPxNow': CS['forwardGlassPxNow'], 'sight': a['sight'],
      'minCross2': a['minCross2'], 'coplanarMaxOverlapMm2': a['coplanar']['maxOverlapMm2'], 'nearestOtherPiecesCm': a['nearestOtherPiecesCm'], 'joinsInside': a['joinsInside']}
okSt = (a['passed'] and not a['unintendedJoins'] and list(a['joinsWithShip']) == list(p['joinsWithShip']) and a['crossingsWithGlass'] == 0 and a['forwardGlassPx'] == p['forwardGlassPx']
        and a['sight']['samePointsAsNow'] and a['sight']['newlyBlocked'] == 0 and a['sight']['visible'] == 78 and a['coplanar']['maxOverlapMm2'] == 0.0 and a['minCross2'] >= 1e-8)
S = K.Pieces(j(W, 'data', 'pieces.npz'))
tri = int(sum(S.n[f] - 2 for f in np.flatnonzero(S.part == IC))); assert tri == SP['interiorCrewTriangles']
FB, okF = K.fbx_checks(S, {IC: {'droppedPieces': 'none', 'droppedFaces': 0, 'newFaces': SP['newFaces'], 'triangles': tri}}, W, lambda part: HDB)
fb = FB[IC]; okF &= fb['base']['sha256'].startswith('1d676198') and fb['polygonsRemoved'] == 0 and fb['polygonsAdded'] == SP['newFaces'] and fb['polygonsEqualToBase'] == fb['base']['polygons'] and fb['slot'] == 'MI_TL26_Surface'
# collision
CB = K.jl(j(HDB, 'data', 'collision-proposal.json')); new = S.new; V = np.concatenate([S.pts[S.off[f]:S.off[f + 1]] for f in np.flatnonzero(new)]); lo, hi = V.min(0), V.max(0)
CATS = ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving')
hit = ['%s/%s' % (c, b['name']) for c in CATS for b in CB[c] if all(min(b['max'][k], hi[k]) - max(b['min'][k], lo[k]) > 0 for k in range(3))]
host = np.isin(S.piece, ('liner', 'nose_cap_liner')) & (S.part == IC)                       # the canopy part of the liner: faces wholly in the nose dome (x >= 1150, d0)
host &= np.array([S.pts[S.off[f]:S.off[f + 1]][:, 0].min() >= 1150.0 - 1e-6 for f in range(len(S.n))]); H = np.concatenate([S.pts[S.off[f]:S.off[f + 1]] for f in np.flatnonzero(host)])
hostHit = ['%s/%s' % (c, b['name']) for c in CATS for b in CB[c] if np.any(np.all((H >= np.array(b['min']) - 1e-6) & (H <= np.array(b['max']) + 1e-6), 1))]
CD = {'schema': 'tl26-collision-diff/1', 'base': 'candidate-helm-door-b/data/collision-proposal.json', 'baseCounts': CB['counts'], 'counts': CB['counts'], 'removed': [], 'added': [], 'addedMoving': [], 'changed': [],
      'newPiecesBoundsCm': {'min': [round(float(v), 2) for v in lo], 'max': [round(float(v), 2) for v in hi]}, 'boxesOverlappingNewPieces': hit, 'boxesTouchingCanopyLinerOrNoseCap': hostHit,
      'note': 'the boxes listed under boxesTouchingCanopyLinerOrNoseCap meet the dome liner only at its aft rim (x 1150: crew walls, ceiling, crew_deck) and at the floor under it (crew_deck_nose, '
              'z <= 0); the dome surface itself and the nose cap have no box, and no box overlaps the bounding box of the new pieces. The new frame stands at most ~6 cm proud of the liner '
              '(graphics only, above the helm console), so no box is added and the proposal (241 boxes) stays as it is; engineering may add thin shell boxes for the whole canopy if a camera or tool needs them'}
json.dump(CD, open(j(W, 'data', 'collision-diff.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
okC = not hit
# frames
md5 = lambda q: hashlib.md5(open(q, 'rb').read()).hexdigest(); FR = {}
for nm, kind in (('fwd', 'look'), ('joint', 'look'), ('jointG', 'grey')):
    q0, q1 = j(PRE, 'views', 'raw', 'M1_%s_%s_A.png' % (nm, kind)), j(W, 'views', 'raw', 'M1_%s_%s_cand.png' % (nm, kind))
    x0 = np.asarray(Image.open(q0).convert('RGB')).astype(int); x1 = np.asarray(Image.open(q1).convert('RGB')).astype(int); dd = np.abs(x0 - x1).max(2); ys, xs = np.nonzero(dd > 8)
    FR[nm] = {'preview': 'preview-canopy-inner-frame/views/raw/M1_%s_%s_A.png' % (nm, kind), 'formal': 'views/raw/M1_%s_%s_cand.png' % (nm, kind), 'maxDiffPerChannel': np.abs(x0 - x1).reshape(-1, 3).max(0).tolist(),
              'pixelsOver8Percent': round(float((dd > 8).mean() * 100), 4), 'over8Box': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None, 'md5Preview': md5(q0), 'md5Formal': md5(q1)}
EXP = sorted(os.listdir(j(W, 'fbx')))
RES = {'study': st, 'studyOk': bool(okSt), 'split': SP, 'fbx': FB, 'fbxOk': bool(okF), 'exported': EXP, 'collision': CD, 'collisionOk': bool(okC), 'frameCompare': FR}
RES['allPassed'] = bool(okSt and okF and okC and EXP == [IC + '.fbx'])
json.dump(RES, open(j(W, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('CFA_CHECK', RES['allPassed'], 'study', okSt, 'fbx', okF, 'coll', okC, EXP); print(json.dumps({k: v for k, v in fb.items() if k != 'metaEqual'})); print(json.dumps(FR))
