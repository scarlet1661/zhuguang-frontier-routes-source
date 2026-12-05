# TL26 drive radiators A, formal (Claude): checks of the formal build.
#   study  the study rules (rd_check.py, run on this work dir first: <work>/check.json) must give the chosen A result of preview-drive-radiators (pad piece renamed saddle)
#   fbx    SM_TL26_Hull_Crew against candidate-b2-g3-exterior-works (the current Hull_Crew file): base polygons kept by per-corner signature (position, normal, UV0, UV1);
#          the removed polygons are exactly the eight radiator pieces of the base scene (matched by position at 0.01 cm); added = the rad_a_* faces; slot / UV layers / node meta
#   coll   collision unchanged (candidate-probe-service-b proposal, 245 boxes): the radiators had no box and get none; new-piece bounds and overlaps listed
#   frames formal frames against the study's A frames (same cameras, script, samples): per-channel max difference, share of pixels off by more than 8; the whole-ship pair must
#          be near identical (< 0.5 %), the root pair differs by design at the saddle pads (flat shading now) and is reported
# Usage: python -B rd2_check.py <work dir> <preview-drive-radiators dir> <candidate-probe-latch-b dir> <candidate-b2-g3-exterior-works dir> <candidate-probe-service-b dir>
import sys, os, json, hashlib, collections
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W, PRE, BASE, G3, PSB = sys.argv[1:6]; j = os.path.join
HC = 'SM_TL26_Hull_Crew'; OLD = tuple('radiator_%s%s' % (p, s) for p in ('', 'rib_', 'strut_', 'foot_') for s in ('port', 'starboard')); REN = {'rad_a_pad_port': 'rad_a_saddle_port', 'rad_a_pad_starboard': 'rad_a_saddle_starboard'}
SP = K.jl(j(W, 'data', 'split.json')); CS = K.jl(j(W, 'check.json')); CP = K.jl(j(PRE, 'data', 'check.json')); BR = K.jl(j(W, 'data', 'build-report.json'))['files']; sha = K.sha
# ---------------------------------------------------------------- study rules: the formal scene must give the study's A result
a, p = CS['versions']['A'], CP['versions']['A']
def canon(x):
    s = json.dumps(x, sort_keys=True, ensure_ascii=False)
    for q, c in REN.items(): s = s.replace(q, c)
    return json.loads(s)
same = {k: canon(a.get(k)) == canon(p.get(k)) for k in sorted(set(a) | set(p))}
st = {'verdict': CS['verdict']['A'], 'equalToStudyA': same, 'differingKeys': sorted(k for k, v in same.items() if not v), 'pilotSightNow': CS['pilotSightNow'], 'studyPilotSightNow': CP['pilotSightNow'], 'outlinePort': a['outlinePort'], 'crossingsWithExisting': a['crossingsWithExisting'],
      'neighboursWithin60Cm': a['neighboursWithin60Cm'], 'pilotSight': a['pilotSight'], 'minCross2': a['minCross2Cm4New'], 'coplanar': a['coplanar']}
okSt = bool(CS['verdict']['A']['pass'] and not st['differingKeys'] and CS['pilotSightNow'] == CP['pilotSightNow'] and a['pilotSight']['lostAgainstNow'] == 0 and not a['coplanar']['pairsAbove1mm2'] and a['minCross2Cm4New'] >= 1e-8
            and list(a['crossingsWithExisting']) == [HC + '/shell'])
# ---------------------------------------------------------------- fbx: Hull_Crew over candidate-b2-g3-exterior-works
S = K.Pieces(j(W, 'data', 'pieces.npz')); tri = lambda part: int(sum(S.n[f] - 2 for f in np.flatnonzero(S.part == part)))
RV = {HC: {'droppedPieces': ', '.join(OLD) + ' (the P0 / B2-g3 radiators: slab, ribs, struts, feet)', 'droppedFaces': SP['droppedFaces'], 'newFaces': SP['newFaces'], 'triangles': tri(HC)}}
FB, okF = K.fbx_checks(S, RV, W, lambda part: G3)
okF &= FB[HC]['polygonsRemoved'] == SP['droppedFaces'] == 292 and FB[HC]['polygonsAdded'] == SP['newFaces'] == 496 and FB[HC]['polygonsEqualToBase'] == FB[HC]['base']['polygons'] - 292
okF &= FB[HC]['slot'] == 'MI_TL26_Surface' and FB[HC]['uvLayers'] == ['UVMap', 'UV1'] and FB[HC]['candidate']['triangles'] == tri(HC) == BR[HC]['triangles']
# the removed polygons are exactly the base scene's radiator faces (positions through float32 and the y mirror: sorted corner positions at 0.01 cm)
D0 = np.load(j(BASE, 'data', 'pieces.npz')); part0, piece0, n0 = D0['part'].astype(str), D0['piece'].astype(str), D0['n']; off0 = np.r_[0, np.cumsum(n0)]
pa, ma, Va = K.read_fbx(j(G3, 'fbx', HC + '.fbx')); pc_, mc_, Vc_ = K.read_fbx(j(W, 'fbx', HC + '.fbx')); removed = collections.Counter(K.sig(q) for q in pa) - collections.Counter(K.sig(q) for q in pc_); added = collections.Counter(K.sig(q) for q in pc_) - collections.Counter(K.sig(q) for q in pa)
rad_pts = [D0['pts'][off0[i]:off0[i + 1]] for i in np.flatnonzero((part0 == HC) & np.isin(piece0, OLD))]
r2 = lambda P: tuple(sorted(map(tuple, (np.round(np.asarray(P, float), 2) + 0.0).tolist())))
pos_removed = collections.Counter(r2([c[:3] for c in q]) for q in removed.elements()); pos_rad = collections.Counter(r2(P * [1, -1, 1]) for P in rad_pts)
new_pts = [S.pts[S.off[i]:S.off[i + 1]] for i in np.flatnonzero(S.new)]; pos_added = collections.Counter(r2([c[:3] for c in q]) for q in added.elements()); pos_new = collections.Counter(r2(P * [1, -1, 1]) for P in new_pts)
FB[HC]['removedAreTheRadiators'] = {'removedPolygons': int(sum(removed.values())), 'radiatorFacesInBaseScene': len(rad_pts), 'matchedByPosition': int(sum((pos_removed & pos_rad).values()))}
FB[HC]['addedAreTheNewFaces'] = {'addedPolygons': int(sum(added.values())), 'newFacesInScene': len(new_pts), 'matchedByPosition': int(sum((pos_added & pos_new).values()))}
okF &= FB[HC]['removedAreTheRadiators']['matchedByPosition'] == 292 and FB[HC]['addedAreTheNewFaces']['matchedByPosition'] == 496
# shading of the new pieces in the file: flat (every corner normal of a polygon equal to its face normal) for all rad_a_* polygons
flat = 0; nflat = 0
for q in added.elements():
    P = np.array([c[:3] for c in q]); N = np.array([c[3:6] for c in q]); fn = np.zeros(3)
    for i in range(len(P)): fn += np.cross(P[i], P[(i + 1) % len(P)])
    fn /= max(np.linalg.norm(fn), 1e-12)
    if np.abs(N @ fn - 1).max() < 1e-3: flat += 1
    else: nflat += 1
FB[HC]['newPolygonsFlatShaded'] = {'flat': flat, 'notFlat': nflat}; okF &= nflat == 0
# ---------------------------------------------------------------- collision: unchanged (no box for the radiators before or now)
CB = K.jl(j(PSB, 'data', 'collision-proposal.json')); CATS = ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving')
def bounds(pieces):
    V = np.concatenate([S.pts[S.off[f]:S.off[f + 1]] for f in np.flatnonzero(S.new & np.isin(S.piece, pieces))]); return [round(float(v), 2) for v in V.min(0)], [round(float(v), 2) for v in V.max(0)]
NEWP = []
for side in ('port', 'starboard'):
    pcs = sorted(set(S.piece[S.new & np.char.endswith(S.piece.astype(str), side)])); lo, hi = bounds(pcs)
    NEWP.append({'part': HC, 'side': side, 'pieces': pcs, 'min': lo, 'max': hi, 'box': 'none (as the P0 / B2-g3 radiators: z 23..147 over ground -205, 14 cm off the drive-section hull; nothing walks or drives there)'})
ovl = lambda m, b_: all(min(m['max'][k], b_['max'][k]) - max(m['min'][k], b_['min'][k]) > 1e-6 for k in range(3))
OV = {m['side']: ['%s/%s' % (c, x['name']) for c in CATS for x in CB[c] if ovl(m, x)] for m in NEWP}
RADBOX = [x['name'] for c in CATS for x in CB[c] if 'radiator' in x['name'].lower()]
CD = {'schema': 'tl26-collision-diff/1', 'base': 'candidate-probe-service-b/data/collision-proposal.json', 'baseSha256': sha(j(PSB, 'data', 'collision-proposal.json')), 'baseCounts': CB['counts'], 'counts': CB['counts'], 'removed': [], 'added': [], 'addedMoving': [], 'changed': [],
      'newPiecesWithoutBox': NEWP, 'overlapsWithBaseBoxes': OV, 'radiatorBoxesInBase': RADBOX,
      'note': 'no change to the proposal: the radiators had no box in P0 / B2-g3 and get none. The panels stand 14 cm off the drive-section hull at z 23..147 (ground -205): no walkable deck, route or vehicle reaches them; the crew hull box behind them stands.'}
json.dump(CD, open(j(W, 'data', 'collision-diff.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
okC = CB['counts']['total'] == 245 and RADBOX == []
# ---------------------------------------------------------------- frames vs the study's A frames
md5 = lambda q: hashlib.md5(open(q, 'rb').read()).hexdigest(); FR = {}
for nm, kind in (('front_sb', 'look'), ('rear_port', 'look'), ('root', 'grey'), ('root_below', 'grey')):
    q0, q1 = j(PRE, 'views', 'raw', 'M1_%s_%s_A.png' % (nm, kind)), j(W, 'views', 'raw', 'M1_%s_%s_F.png' % (nm, kind))
    x0 = np.asarray(Image.open(q0).convert('RGB')).astype(int); x1 = np.asarray(Image.open(q1).convert('RGB')).astype(int); dd = np.abs(x0 - x1).max(2); ys, xs = np.nonzero(dd > 8)
    FR[nm] = {'study': 'preview-drive-radiators/views/raw/M1_%s_%s_A.png' % (nm, kind), 'formal': 'views/raw/M1_%s_%s_F.png' % (nm, kind), 'maxDiffPerChannel': np.abs(x0 - x1).reshape(-1, 3).max(0).tolist(),
              'pixelsOver8Percent': round(float((dd > 8).mean() * 100), 4), 'over8Box': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None, 'md5Study': md5(q0), 'md5Formal': md5(q1), 'pixelsIdentical': bool(np.abs(x0 - x1).max() == 0),
              'criterion': '< 0.5 % over 8' if kind == 'look' else 'reported (saddle pads flat now)'}
okFr = all(FR[k]['pixelsOver8Percent'] < 0.5 for k in ('front_sb', 'rear_port'))
EXP = sorted(os.listdir(j(W, 'fbx'))); BL = sorted(os.listdir(j(W, 'blend')))
RES = {'study': st, 'studyOk': okSt, 'split': SP, 'fbx': FB, 'fbxOk': bool(okF), 'exported': EXP, 'blend': BL, 'buildReport': BR, 'collision': CD, 'collisionOk': bool(okC), 'frameCompare': FR, 'framesOk': bool(okFr)}
RES['allPassed'] = bool(okSt and okF and okC and okFr and EXP == [HC + '.fbx'] and BL == ['TL26_drive_radiators_a.blend'])
json.dump(RES, open(j(W, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('RD2_CHECK', RES['allPassed'], 'study', okSt, st['differingKeys'], 'fbx', okF, 'coll', okC, OV, 'frames', okFr, EXP, BL)
print(HC, json.dumps({k: v for k, v in FB[HC].items() if k != 'metaEqual'})); print('meta', FB[HC]['metaEqual']); print('frames', json.dumps(FR))
