# TL26 machinery-room starboard cabinet B (recessed operating niche), formal (Claude): checks of the two exported parts.
#   study  the study's own rules (ms_check.py, tag B, run on the formal scene -> <work>/check.json, moved to data/check-study-rules.json) must equal the chosen study's B result
#          (preview-machinery-starboard data/check.json) apart from the part name and run time: same geometry, same verdict
#   fbx    SM_TL26_Interior_Crew against candidate-machinery-module-b (39f04ec5): base polygons kept by per-corner signature (position, normal, UV0, UV1); 1 removed (the -Y face of
#          machine_starboard, matched by position), 421 added (ms_face / niche / ms_b_*); SM_TL26_IsoHandle new with the Interior_Crew node / slot / UV / export settings;
#          triangles = scene = build report; bounds = scene
#   coll   candidate-machinery-module-b proposal (260): the machine_starboard box is replaced by five boxes round the niche (same volume minus the niche); the handle gets a moving box
#          with states t0 (OFF) / t1 (ON); the lip, plate, switch body, guard ring, harness and fittings inside the niche are graphics without box -> data/collision-proposal.json + diff
#   frames formal frames against the study's B frames (same cameras, script, samples): per-channel max difference, share of pixels off by more than 8, MD5
# Usage: python -B msb_check.py <work dir> <preview-machinery-starboard dir> <candidate-machinery-module-b dir>
import sys, os, json, hashlib, collections, shutil, copy
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W, PRE, BMB = sys.argv[1:4]; j = os.path.join
IC, HAND = 'SM_TL26_Interior_Crew', 'SM_TL26_IsoHandle'; PARTS = [IC, HAND]; PV = {'SM_TL26_PV_IsoHandleB': HAND}
if os.path.exists(j(W, 'check.json')): shutil.move(j(W, 'check.json'), j(W, 'data', 'check-study-rules.json'))
SP = K.jl(j(W, 'data', 'split.json')); CS = K.jl(j(W, 'data', 'check-study-rules.json')); CP = K.jl(j(PRE, 'data', 'check.json')); BR = K.jl(j(W, 'data', 'build-report.json'))['files']; LO = K.jl(j(W, 'data', 'layout.json')); PL = K.jl(j(W, 'data', 'placements.json'))
sha = K.sha; XH, ZH = LO['B']['shaft']; ON_DEG = 90.0
# ---------------------------------------------------------------- study rules: the formal scene must give the chosen study's B result
b, p = CS['versions']['B'], CP['versions']['B']
def canon(x):
    s = json.dumps(x, sort_keys=True, ensure_ascii=False)
    for a, c in PV.items(): s = s.replace(a, c)
    return json.loads(s)
same = {k: canon(b.get(k)) == canon(p.get(k)) for k in sorted(set(b) | set(p))}
st = {'passed': CS['verdict']['B']['pass'], 'studyPassed': CP['verdict']['B']['pass'], 'equalToStudyB': same, 'differingKeys': sorted(k for k, v in same.items() if not v), 'allowedJoins': CS['verdict']['B']['allowedJoins'], 'unexpectedJoins': CS['verdict']['B']['unexpectedJoins'],
      'crossingsWithExisting': b['crossingsWithExisting'], 'minCross2': b['minCross2Cm4New'], 'coplanar': b['coplanar'], 'proudOfFace': b['proudOfFace'], 'mechanism': {k: v for k, v in b['mechanism'].items() if k != 'sweep'}, 'sweepClean': b['mechanism']['sweep']['clean'],
      'readability': b['readability'], 'stand': b['stand'], 'newTriangles': b['newTriangles'], 'byPart': b['byPart']}
m = b['mechanism']
okSt = bool(CS['verdict']['B']['pass'] and not st['differingKeys'] and not st['unexpectedJoins'] and not b['coplanar']['pairsAbove1mm2'] and b['minCross2Cm4New'] > 1e-8 and st['sweepClean'] and m['guardRing']['knobBehindRingPlane']
            and m['guardRing']['handleMaxRadius'] < m['guardRing']['ringInnerRadius'] and max(b['proudOfFace']['cm'].values()) <= 1.0 and b['stand']['toPulledModule'] > 0)
# ---------------------------------------------------------------- fbx: Interior_Crew over candidate-machinery-module-b
S = K.Pieces(j(W, 'data', 'pieces.npz')); tri = lambda part: int(sum(S.n[f] - 2 for f in np.flatnonzero(S.part == part)))
RV = {IC: {'droppedPieces': 'machine_starboard: its -Y (aisle-side) face only', 'droppedFaces': 1, 'newFaces': SP['parts'][IC]['newFaces'], 'triangles': tri(IC)}}
FB, okF = K.fbx_checks(S, RV, W, lambda part: BMB)
fb = FB[IC]; okF &= fb['base']['sha256'].startswith('39f04ec5') and fb['polygonsRemoved'] == 1 and fb['polygonsAdded'] == RV[IC]['newFaces'] == 421 and fb['polygonsEqualToBase'] == fb['base']['polygons'] - 1 and fb['slot'] == 'MI_TL26_Surface' and fb['uvLayers'] == ['UVMap', 'UV1']
pa, ma, Va = K.read_fbx(j(BMB, 'fbx', IC + '.fbx')); pc_, mc_, Vc_ = K.read_fbx(j(W, 'fbx', IC + '.fbx')); removed = collections.Counter(K.sig(q) for q in pa) - collections.Counter(K.sig(q) for q in pc_)
r2 = lambda P: tuple(sorted(map(tuple, (np.round(np.asarray(P, float), 2) + 0.0).tolist())))
DV = np.array(SP['droppedFace']['corners'], float); pos_removed = collections.Counter(r2([c[:3] for c in q]) for q in removed.elements()); want = r2(DV * [1, -1, 1])
fb['removedIsMachineStarboardFace'] = {'removedPolygons': int(sum(removed.values())), 'matchedByPosition': int(pos_removed[want]), 'faceCornersUECm': SP['droppedFace']['corners']}; okF &= pos_removed[want] == 1 == sum(removed.values())
ZN = np.load(j(PRE, 'data', 'pieces_now.npz')); ZB = set(ZN['zone'].astype(str)[ZN['part'].astype(str) == IC]); fb['newZonesNotOnBasePart'] = sorted(set(S.zone[S.new & (S.part == IC)]) - ZB)
NP = {}
for part in [HAND]:
    fc = j(W, 'fbx', part + '.fbx'); pc, mc, Vc = K.read_fbx(fc); idx = np.flatnonzero(S.part == part); Q = np.concatenate([S.pts[S.off[i]:S.off[i + 1]] for i in idx]); ue = Vc * [1, -1, 1]
    dev = float(max(np.abs(ue.min(0) - Q.min(0)).max(), np.abs(ue.max(0) - Q.max(0)).max())); meta = {k: ma[k] == mc[k] for k in ma if k != 'modelName'}
    NP[part] = {'candidate': {'sha256': sha(fc), 'polygons': len(pc), 'triangles': int(sum(len(q) - 2 for q in pc)), 'vertices': int(len(Vc))}, 'scene': {'faces': int(len(idx)), 'triangles': tri(part)}, 'node': mc['modelName'].split(b'\x00')[0].decode(),
                'slot': mc['materialName'].split(b'\x00')[0].decode(), 'uvLayers': mc['uvLayers'], 'metaEqualToInteriorCrewBase': meta, 'boundsDeviationCm': round(dev, 5), 'boundsUECm': [[round(float(v), 2) for v in Q.min(0)], [round(float(v), 2) for v in Q.max(0)]],
                'buildReportTriangles': BR[part]['triangles'], 'zones': sorted(set(S.zone[idx])), 'pieces': sorted(set(S.piece[idx]))}
    ok_p = all(meta.values()) and NP[part]['node'] == part and NP[part]['slot'] == 'MI_TL26_Surface' and mc['uvLayers'] == ['UVMap', 'UV1'] and NP[part]['candidate']['triangles'] == tri(part) == BR[part]['triangles'] and dev < 0.01 and len(pc) == len(idx)
    NP[part]['ok'] = bool(ok_p); okF &= ok_p
okF &= all(BR[q]['triangles'] == tri(q) for q in PARTS) and sorted(BR) == sorted(PARTS)
SM = ('shell', 'liner', 'nozzle', 'port_tube', 'port_collar', 'pad_', 'pedestal', 'cover', 'door', 'sampler', 'canister', 'hub', 'lab_stool', 'helm_seat_pedestal', 'mess_table_leg', 'outer_skin', 'leaf', '_rnd')
NP['smoothKeyPieces'] = sorted({pcn for pcn in set(S.piece[S.new]) if any(pcn.startswith(s) or s in pcn for s in SM)})
# ---------------------------------------------------------------- collision: machine_starboard box split round the niche; handle moving box
CB = K.jl(j(BMB, 'data', 'collision-proposal.json')); CATS = ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving'); R2 = lambda v: round(float(v), 2)
old = [x for x in CB['furniture'] if x['name'] == 'machine_starboard']; assert len(old) == 1; old = old[0]; o0, o1 = old['min'], old['max']
NX0, NX1, NZ0, NZ1 = LO['B']['niche']; FY = -195.0; NYB = FY + float(LO['B']['depth'])
assert o0 == [-390.0, -195.0, -0.6] and o1 == [-215.0, -115.0, 170.0], old
FIX = [('machine_starboard_rear', [o0[0], NYB, o0[2]], [o1[0], o1[1], o1[2]], 'the block behind the niche back wall (y -175..-115), full length and height'),
       ('machine_starboard_end_aft', [o0[0], o0[1], o0[2]], [NX0, NYB, o1[2]], 'the block beside the niche on the end-wall side (x -390..-335)'),
       ('machine_starboard_end_fore', [NX1, o0[1], o0[2]], [o1[0], NYB, o1[2]], 'the block beside the niche on the door side (x -265..-215)'),
       ('machine_starboard_sill', [NX0, o0[1], o0[2]], [NX1, NYB, NZ0], 'the block under the niche floor (z -0.6..88)'),
       ('machine_starboard_head', [NX0, o0[1], NZ1], [NX1, NYB, o1[2]], 'the block over the niche ceiling (z 150..170)')]
vol = lambda a, c: float(np.prod(np.array(c) - np.array(a))); assert abs(sum(vol(a, c) for _, a, c, _ in FIX) - (vol(o0, o1) - (NX1 - NX0) * (NYB - FY) * (NZ1 - NZ0))) < 1e-6
ADD = [{'name': n, 'min': a, 'max': c, 'note': w} for n, a, c, w in FIX]
TH, _ = S.tris(S.part == HAND); PH = TH.reshape(-1, 3); RY = K.rot_about((XH, 0.0, ZH), (0, 1, 0), ON_DEG); PH1 = (PH @ RY[:3, :3].T) + RY[:3, 3]
MOVE = [{'name': 'iso_handle', 'min': [R2(v) for v in PH.min(0)], 'max': [R2(v) for v in PH.max(0)], 'part': HAND, 'mechanism': 'iso_handle',
         'states': {'t0': {'min': [R2(v) for v in PH.min(0)], 'max': [R2(v) for v in PH.max(0)]}, 't1': {'min': [R2(v) for v in PH1.min(0)], 'max': [R2(v) for v in PH1.max(0)]}}, 'note': 'hub + lever + knob of the isolator (inside the niche, behind the face plane in both poses)'}]
NOBOX = []
for pcs, note in ((['ms_b_lip'], 'alloy lip round the niche opening, 1 cm proud of the face'), (['ms_b_plate_back', 'ms_b_plate_hood', 'ms_b_plate_shelf', 'ms_b_plate_flange', 'ms_b_spacer', 'ms_b_screw'], 'folded plate, spacers and screws inside the niche'),
                  (['ms_b_body', 'ms_b_boss'], 'switch body and shaft boss on the plate'), (['ms_b_guard_ring', 'ms_b_guard_post'], 'guard ring and posts in front of the knob'),
                  (['ms_b_gland', 'ms_b_harness', 'ms_b_clamp', 'ms_b_clamp_screw', 'ms_b_elbow', 'ms_b_gland_nut'], 'harness, saddle clamp, conduit elbow and gland nut on the plate')):
    V = np.concatenate([S.pts[S.off[f]:S.off[f + 1]] for f in np.flatnonzero(S.new & (S.part == IC) & np.isin(S.piece, pcs))]); NOBOX.append({'part': IC, 'pieces': pcs, 'min': [R2(v) for v in V.min(0)], 'max': [R2(v) for v in V.max(0)], 'note': note, 'box': 'none (graphics)'})
NEWC = copy.deepcopy(CB); NEWC['furniture'] = [x for x in NEWC['furniture'] if x['name'] != 'machine_starboard'] + ADD; NEWC['moving'] = NEWC['moving'] + MOVE
NEWC['counts'] = {c: len(NEWC[c]) for c in CATS}; NEWC['counts']['total'] = sum(NEWC['counts'].values())
NEWC['revision'] = 'candidate-machinery-starboard-b over candidate-machinery-module-b: furniture machine_starboard replaced by five boxes round the operating niche (same volume minus the niche); moving: SM_TL26_IsoHandle (mechanism iso_handle, t0 OFF / t1 ON +90 deg about +Y); the lip and the fittings inside the niche are graphics without box'
json.dump(NEWC, open(j(W, 'data', 'collision-proposal.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
ovl = lambda a, b_: all(min(a['max'][k], b_['max'][k]) - max(a['min'][k], b_['min'][k]) > 1e-6 for k in range(3))
NICHE = {'min': [NX0, FY, NZ0], 'max': [NX1, NYB, NZ1]}; DOORB = {'min': [-204.0, -315.0, 0.0], 'max': [-196.0, -225.0, 230.0]}; T1 = {'min': MOVE[0]['states']['t1']['min'], 'max': MOVE[0]['states']['t1']['max']}
inside = lambda x, box: all(x['min'][k] >= box['min'][k] - 1e-6 and x['max'][k] <= box['max'][k] + 1e-6 for k in range(3))
rules = {'fixedBoxesInsideOldBlock': all(inside(x, {'min': o0, 'max': o1}) for x in ADD), 'nicheFreeOfFixedBoxes': not any(ovl(x, NICHE) for x in ADD), 'handleBoxInsideNicheT0': inside(MOVE[0], NICHE), 'handleBoxInsideNicheT1': inside(T1, NICHE),
         'handleBehindFacePlane': max(MOVE[0]['max'][1], T1['max'][1]) < 0 and min(MOVE[0]['min'][1], T1['min'][1]) > FY, 'noBoxInDoorOpening': not any(ovl(x, DOORB) for x in ADD + MOVE + [T1]),
         'fixedAndMovingDisjointT0': not any(ovl(a, MOVE[0]) for a in ADD), 'fixedAndMovingDisjointT1': not any(ovl(a, T1) for a in ADD), 'aisleUnchanged': all(x['min'][1] >= FY - 1e-6 for x in ADD + MOVE + [T1])}
okC = all(v is True for v in rules.values()) and NEWC['counts']['total'] == CB['counts']['total'] - 1 + len(ADD) + len(MOVE)
CD = {'schema': 'tl26-collision-diff/1', 'base': 'candidate-machinery-module-b/data/collision-proposal.json', 'baseSha256': sha(j(BMB, 'data', 'collision-proposal.json')), 'baseCounts': CB['counts'], 'counts': NEWC['counts'],
      'removed': [old], 'added': ADD, 'addedMoving': MOVE, 'changed': [], 'newPiecesWithoutBox': NOBOX, 'rules': rules,
      'note': 'the starboard machine block keeps its collision everywhere except the niche volume (x -335..-265, y -195..-175, z 88..150), which the player reaches into with the hands only; the lip (1 proud), the folded plate, the switch body, the guard ring and the harness fittings are graphics. '
              'The handle is a moving part with one box that turns with it (states t0 / t1 of mechanism iso_handle); both poses stay inside the niche. No box reaches the aisle or closes a doorway.'}
json.dump(CD, open(j(W, 'data', 'collision-diff.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
# ---------------------------------------------------------------- frames vs the study's B frames
md5 = lambda q: hashlib.md5(open(q, 'rb').read()).hexdigest(); FR = {}
for nm, kind in (('door', 'look'), ('oblique', 'look'), ('close_off', 'grey'), ('close_on', 'grey')):
    q0, q1 = j(PRE, 'views', 'raw', 'M1_%s_%s_B.png' % (nm, kind)), j(W, 'views', 'raw', 'M1_%s_%s_cand.png' % (nm, kind))
    x0 = np.asarray(Image.open(q0).convert('RGB')).astype(int); x1 = np.asarray(Image.open(q1).convert('RGB')).astype(int); dd = np.abs(x0 - x1).max(2); ys, xs = np.nonzero(dd > 8)
    FR[nm] = {'study': 'preview-machinery-starboard/views/raw/M1_%s_%s_B.png' % (nm, kind), 'formal': 'views/raw/M1_%s_%s_cand.png' % (nm, kind), 'maxDiffPerChannel': np.abs(x0 - x1).reshape(-1, 3).max(0).tolist(),
              'pixelsOver8Percent': round(float((dd > 8).mean() * 100), 4), 'over8Box': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None, 'md5Study': md5(q0), 'md5Formal': md5(q1), 'pixelsIdentical': bool(np.abs(x0 - x1).max() == 0), 'fileIdentical': md5(q0) == md5(q1)}
okFr = all(v['pixelsOver8Percent'] < 0.5 for v in FR.values())
EXP = sorted(os.listdir(j(W, 'fbx'))); BL = sorted(os.listdir(j(W, 'blend')))
RES = {'study': st, 'studyOk': okSt, 'split': SP, 'fbx': FB, 'newParts': NP, 'fbxOk': bool(okF), 'exported': EXP, 'blend': BL, 'buildReport': BR, 'collision': CD, 'collisionOk': bool(okC), 'frameCompare': FR, 'framesOk': bool(okFr),
       'placementsOn': PL['states']['on']}
RES['allPassed'] = bool(okSt and okF and okC and okFr and EXP == sorted(q + '.fbx' for q in PARTS) and BL == ['TL26_machinery_starboard_b.blend'])
json.dump(RES, open(j(W, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('MSB_CHECK', RES['allPassed'], 'study', okSt, st['differingKeys'], 'fbx', okF, 'coll', okC, 'frames', okFr, EXP, BL)
print(IC, json.dumps({k: v for k, v in fb.items() if k != 'metaEqual'}))
print(HAND, json.dumps({k: v for k, v in NP[HAND].items() if k not in ('metaEqualToInteriorCrewBase', 'pieces')}), 'meta', all(NP[HAND]['metaEqualToInteriorCrewBase'].values()))
print('smooth', NP['smoothKeyPieces']); print('coll', json.dumps(rules), NEWC['counts'], 'handle box', MOVE[0]['states']); print('frames', json.dumps(FR))
