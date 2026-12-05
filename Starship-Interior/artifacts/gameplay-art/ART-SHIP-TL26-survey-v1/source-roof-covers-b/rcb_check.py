# TL26 roof covers B, formal (Claude): checks of the formal build.
#   study  the study rules (rc_check.py, run on this work dir first with tag B: <work>/check.json) must give the chosen B result of preview-roof-covers
#   fbx    SM_TL26_Hull_Crew against candidate-drive-radiators-a (the current Hull_Crew file): base polygons kept by per-corner signature (position, normal, UV0, UV1);
#          the removed polygons are exactly the four roof_unit pieces of the base scene (matched by position at 0.01 cm); added = the rc_b_* faces; slot / UV layers / node meta;
#          shading of the added polygons: flat, except the 12-gon hinge knuckles which may be smooth (listed)
#   coll   collision against the candidate-probe-service-b proposal (245 boxes): boxes named for the roof units listed; new-piece bounds and overlaps listed
#   frames formal frames against the study's B frames (same cameras, script, samples): per-channel max difference, share of pixels off by more than 8 (< 0.5 % for every frame)
# Usage: python -B rcb_check.py <work dir> <preview-roof-covers dir> <candidate-drive-radiators-a dir> <candidate-probe-service-b dir>
import sys, os, json, hashlib, collections
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W, PRE, BASE, PSB = sys.argv[1:5]; j = os.path.join
HC = 'SM_TL26_Hull_Crew'; OLD = ('roof_unit_drive', 'roof_unit_drive_lid', 'roof_unit_aft', 'roof_unit_aft_lid')
SP = K.jl(j(W, 'data', 'split.json')); CS = K.jl(j(W, 'check.json')); CP = K.jl(j(PRE, 'data', 'check.json')); BR = K.jl(j(W, 'data', 'build-report.json'))['files']; sha = K.sha
# ---------------------------------------------------------------- study rules: the formal scene must give the study's B result
a, p = CS['versions']['B'], CP['versions']['B']
canon = lambda x: json.loads(json.dumps(x, sort_keys=True, ensure_ascii=False))
same = {k: canon(a.get(k)) == canon(p.get(k)) for k in sorted(set(a) | set(p))}
st = {'verdict': CS['verdict']['B'], 'equalToStudyB': same, 'differingKeys': sorted(k for k, v in same.items() if not v), 'pilotSightNow': CS['pilotSightNow'], 'studyPilotSightNow': CP['pilotSightNow'], 'envelope': {k: a['envelope'][k] for k in ('x', 'y', 'maxOverSkin', 'minOverSkin', 'withinOldY')},
      'crossingsWithExisting': a['crossingsWithExisting'], 'neighboursWithin60Cm': a['neighboursWithin60Cm'], 'radiatorsNozzlesUnchanged': a['radiatorsNozzlesUnchanged'], 'pilotSight': a['pilotSight'], 'minCross2': a['minCross2Cm4New'], 'coplanar': a['coplanar']}
okSt = bool(CS['verdict']['B']['pass'] and not st['differingKeys'] and CS['pilotSightNow'] == CP['pilotSightNow'] and a['pilotSight']['lostAgainstNow'] == 0 and not a['coplanar']['pairsAbove1mm2'] and a['minCross2Cm4New'] >= 1e-8
            and list(a['crossingsWithExisting']) == [HC + '/shell'] and a['radiatorsNozzlesUnchanged'])
# ---------------------------------------------------------------- fbx: Hull_Crew over candidate-drive-radiators-a
S = K.Pieces(j(W, 'data', 'pieces.npz')); tri = lambda part: int(sum(S.n[f] - 2 for f in np.flatnonzero(S.part == part)))
RV = {HC: {'droppedPieces': ', '.join(OLD) + ' (the P0 roof unit boxes and lids)', 'droppedFaces': SP['droppedFaces'], 'newFaces': SP['newFaces'], 'triangles': tri(HC)}}
FB, okF = K.fbx_checks(S, RV, W, lambda part: BASE)
okF &= FB[HC]['polygonsRemoved'] == SP['droppedFaces'] == 20 and FB[HC]['polygonsAdded'] == SP['newFaces'] == 254 and FB[HC]['polygonsEqualToBase'] == FB[HC]['base']['polygons'] - 20
okF &= FB[HC]['slot'] == 'MI_TL26_Surface' and FB[HC]['uvLayers'] == ['UVMap', 'UV1'] and FB[HC]['candidate']['triangles'] == tri(HC) == BR[HC]['triangles']
D0 = np.load(j(BASE, 'data', 'pieces.npz')); part0, piece0, n0 = D0['part'].astype(str), D0['piece'].astype(str), D0['n']; off0 = np.r_[0, np.cumsum(n0)]
pa, ma, Va = K.read_fbx(j(BASE, 'fbx', HC + '.fbx')); pc_, mc_, Vc_ = K.read_fbx(j(W, 'fbx', HC + '.fbx')); removed = collections.Counter(K.sig(q) for q in pa) - collections.Counter(K.sig(q) for q in pc_); added = collections.Counter(K.sig(q) for q in pc_) - collections.Counter(K.sig(q) for q in pa)
old_pts = [D0['pts'][off0[i]:off0[i + 1]] for i in np.flatnonzero((part0 == HC) & np.isin(piece0, OLD))]
r2 = lambda P: tuple(sorted(map(tuple, (np.round(np.asarray(P, float), 2) + 0.0).tolist())))
pos_removed = collections.Counter(r2([c[:3] for c in q]) for q in removed.elements()); pos_old = collections.Counter(r2(P * [1, -1, 1]) for P in old_pts)
new_idx = np.flatnonzero(S.new); new_pts = [S.pts[S.off[i]:S.off[i + 1]] for i in new_idx]; pos_added = collections.Counter(r2([c[:3] for c in q]) for q in added.elements()); pos_new = collections.Counter(r2(P * [1, -1, 1]) for P in new_pts)
FB[HC]['removedAreTheRoofUnits'] = {'removedPolygons': int(sum(removed.values())), 'roofUnitFacesInBaseScene': len(old_pts), 'matchedByPosition': int(sum((pos_removed & pos_old).values()))}
FB[HC]['addedAreTheNewFaces'] = {'addedPolygons': int(sum(added.values())), 'newFacesInScene': len(new_pts), 'matchedByPosition': int(sum((pos_added & pos_new).values()))}
okF &= FB[HC]['removedAreTheRoofUnits']['matchedByPosition'] == 20 and FB[HC]['addedAreTheNewFaces']['matchedByPosition'] == 254
# shading of the new pieces in the file: flat for every added polygon except the hinge knuckles (12-gon tubes), which are matched by position
knuckle = {r2(S.pts[S.off[i]:S.off[i + 1]] * [1, -1, 1]) for i in new_idx if 'knuckle' in S.piece[i]}
flat = 0; nflat = 0; nflat_other = 0
for q in added.elements():
    P = np.array([c[:3] for c in q]); N = np.array([c[3:6] for c in q]); fn = np.zeros(3)
    for i in range(len(P)): fn += np.cross(P[i], P[(i + 1) % len(P)])
    fn /= max(np.linalg.norm(fn), 1e-12)
    if np.abs(N @ fn - 1).max() < 1e-3: flat += 1
    else:
        nflat += 1
        if r2(P) not in knuckle: nflat_other += 1
FB[HC]['newPolygonsFlatShaded'] = {'flat': flat, 'notFlat': nflat, 'notFlatOutsideKnuckles': nflat_other, 'knucklePolygons': len(knuckle)}; okF &= nflat_other == 0
# ---------------------------------------------------------------- collision: boxes of the roof units in the proposal
CB = K.jl(j(PSB, 'data', 'collision-proposal.json')); CATS = ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving')
V = np.concatenate(new_pts); lo, hi = [round(float(v), 2) for v in V.min(0)], [round(float(v), 2) for v in V.max(0)]
NEWP = [{'part': HC, 'pieces': sorted(set(S.piece[S.new])), 'min': lo, 'max': hi, 'box': 'none proposed: the ridge stands at most 11.2 cm over the drive-section crown (z 263..295 over ground -205); nothing walks or drives there'}]
ovl = lambda m, b_: all(min(m['max'][k], b_['max'][k]) - max(m['min'][k], b_['min'][k]) > 1e-6 for k in range(3))
OV = ['%s/%s' % (c, x['name']) for c in CATS for x in CB[c] if ovl(NEWP[0], x)]
ROOFBOX = ['%s/%s' % (c, x['name']) for c in CATS for x in CB[c] if 'roof' in x['name'].lower()]
CD = {'schema': 'tl26-collision-diff/1', 'base': 'candidate-probe-service-b/data/collision-proposal.json', 'baseSha256': sha(j(PSB, 'data', 'collision-proposal.json')), 'baseCounts': CB['counts'], 'counts': CB['counts'], 'removed': [], 'added': [], 'addedMoving': [], 'changed': [],
      'newPiecesWithoutBox': NEWP, 'overlapsWithBaseBoxes': OV, 'roofBoxesInBase': ROOFBOX,
      'note': 'no change to the proposal: the roof units had no box of their own in the P0 proposal (roofBoxesInBase lists any box with "roof" in its name) and the low ridge gets none; the crew hull box under it stands.'}
json.dump(CD, open(j(W, 'data', 'collision-diff.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
okC = CB['counts']['total'] == 245 and ROOFBOX == []
# ---------------------------------------------------------------- frames vs the study's B frames
md5 = lambda q: hashlib.md5(open(q, 'rb').read()).hexdigest(); FR = {}
for nm, kind in (('rear_port', 'look'), ('roof_close', 'look'), ('roof_side', 'grey')):
    q0, q1 = j(PRE, 'views', 'raw', 'M1_%s_%s_B.png' % (nm, kind)), j(W, 'views', 'raw', 'M1_%s_%s_F.png' % (nm, kind))
    x0 = np.asarray(Image.open(q0).convert('RGB')).astype(int); x1 = np.asarray(Image.open(q1).convert('RGB')).astype(int); dd = np.abs(x0 - x1).max(2); ys, xs = np.nonzero(dd > 8)
    FR[nm] = {'study': 'preview-roof-covers/views/raw/M1_%s_%s_B.png' % (nm, kind), 'formal': 'views/raw/M1_%s_%s_F.png' % (nm, kind), 'maxDiffPerChannel': np.abs(x0 - x1).reshape(-1, 3).max(0).tolist(),
              'pixelsOver8Percent': round(float((dd > 8).mean() * 100), 4), 'over8Box': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None, 'md5Study': md5(q0), 'md5Formal': md5(q1), 'pixelsIdentical': bool(np.abs(x0 - x1).max() == 0),
              'criterion': '< 0.5 % over 8'}
okFr = all(FR[k]['pixelsOver8Percent'] < 0.5 for k in FR)
EXP = sorted(os.listdir(j(W, 'fbx'))); BL = sorted(os.listdir(j(W, 'blend')))
RES = {'study': st, 'studyOk': okSt, 'split': SP, 'fbx': FB, 'fbxOk': bool(okF), 'exported': EXP, 'blend': BL, 'buildReport': BR, 'collision': CD, 'collisionOk': bool(okC), 'frameCompare': FR, 'framesOk': bool(okFr)}
RES['allPassed'] = bool(okSt and okF and okC and okFr and EXP == [HC + '.fbx'] and BL == ['TL26_roof_covers_b.blend'])
json.dump(RES, open(j(W, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('RCB_CHECK', RES['allPassed'], 'study', okSt, st['differingKeys'], 'fbx', okF, 'coll', okC, OV, ROOFBOX, 'frames', okFr, EXP, BL)
print(HC, json.dumps({k: v for k, v in FB[HC].items() if k != 'metaEqual'})); print('meta', FB[HC]['metaEqual']); print('frames', json.dumps(FR))
