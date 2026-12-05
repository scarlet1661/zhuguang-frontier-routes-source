# TL26 machinery-room pump-group handover B (low service cart), formal (Claude): checks of the seven exported parts.
#   study  the study's own rules (mh_check.py, tag B, re-run on the study scene under the formal names -> <work>/study/data/check.json) must equal the chosen study's B result
#          (preview-machinery-handover data/check.json) apart from the part names; data/states-check.json: every formal state puts every moving face where the study state put it
#   fbx    SM_TL26_Interior_Crew against candidate-machinery-starboard-b (280154ab): every base polygon kept by per-corner signature (position, normal, UV0, UV1), none removed,
#          the fixed dock parts added; six new parts with the Interior_Crew node / slot / UV / export settings; triangles = scene = build report; bounds = scene (cart authored parked)
#   coll   candidate-machinery-starboard-b proposal (265): no fixed box added (sockets, keeper bars and lugs are graphics); the cart gets 15 moving boxes, one per element
#          (2 beams, 4 legs, 4 wheels, 2 base tubes, 3 ties), mechanism service_cart, t0 parked (authored) / t1 docked at the bay; the 8 module boxes keep t0 / t1 and get the
#          handover poses (seated on the docked cart, landed on the end-wall dock) -> data/collision-proposal.json + collision-diff.json
#   frames formal frames against the study's B frames (same cameras, script, samples): per-channel max difference, share of pixels off by more than 8, MD5
# Usage: python -B mhb_check.py <work dir (wMHB)> <preview-machinery-handover dir> <candidate-machinery-starboard-b dir>
import sys, os, json, hashlib, copy
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W, PRE, BASE = sys.argv[1:4]; j = os.path.join
SP = K.jl(j(W, 'data', 'split.json')); LO = K.jl(j(W, 'data', 'layout.json')); PL = K.jl(j(W, 'data', 'placements.json')); BR = K.jl(j(W, 'data', 'build-report.json'))['files']; SC = K.jl(j(W, 'data', 'states-check.json'))
CS = K.jl(j(W, 'study', 'data', 'check.json')); CP = K.jl(j(PRE, 'data', 'check.json')); PV = LO['renamed']; FP = LO['formalParts']
IC = 'SM_TL26_Interior_Crew'; CART, LAT, STR, SHF, SHR, LNK = FP['cart'], FP['latch'], FP['strips'], FP['shaftFront'], FP['shaftRear'], FP['link']; GROUP = FP['group']; PARTS = [IC] + GROUP; NEWP = [CART, LAT, STR, SHF, SHR, LNK]
MOD = LO['module']['part']; sha = K.sha; PP = np.array(LO['formal']['parkTransform'], float)
# ---------------------------------------------------------------- study rules: the formal geometry must give the chosen study's B result
b, p = CS['versions']['B'], CP['versions']['B']
def canon(x):
    s = json.dumps(x, sort_keys=True, ensure_ascii=False)
    for a, c in PV.items(): s = s.replace(a, c)
    return json.loads(s)
same = {k: canon(b.get(k)) == canon(p.get(k)) for k in sorted(set(b) | set(p))}
vb = CS['verdict']['B']; sw = b['sweep']
st = {'passed': vb['pass'], 'studyPassed': CP['verdict']['B']['pass'], 'equalToStudyB': same, 'differingKeys': sorted(k for k, v in same.items() if not v), 'allowedJoins': vb['allowedJoins'], 'unexpectedJoins': vb['unexpectedJoins'],
      'crossingsWithExisting': b['crossingsWithExisting'], 'minCross2': b['minCross2Cm4New'], 'coplanar': b['coplanar'], 'sweepClean': sw['clean'], 'sweepPhases': {k: v['clean'] for k, v in sw['phases'].items()}, 'bearingsExcepted': sw['bearingsExcepted'],
      'load': b['load'], 'space': b['space'], 'clearances': b['clearances'], 'newTriangles': b['newTriangles'], 'byPart': b['byPart'], 'statesCheck': SC}
okSt = bool(vb['pass'] and CP['verdict']['B']['pass'] and not st['differingKeys'] and not vb['unexpectedJoins'] and not b['coplanar']['pairsAbove1mm2'] and b['minCross2Cm4New'] > 1e-8 and sw['clean'] and all(st['sweepPhases'].values()) and SC['ok']
            and b['load']['path']['centroidInsideAtStop'] and b['load']['path']['centroidInsideAtSeat'] and b['space']['turning']['fits'] and b['space']['deployed']['laneTakesCapsule'])
# ---------------------------------------------------------------- fbx: Interior_Crew over candidate-machinery-starboard-b; six new parts
S = K.Pieces(j(W, 'data', 'pieces.npz')); tri = lambda part: int(sum(S.n[f] - 2 for f in np.flatnonzero(S.part == part)))
RV = {IC: {'droppedPieces': 'none', 'droppedFaces': 0, 'newFaces': SP['parts'][IC]['newFaces'], 'triangles': tri(IC)}}
FB, okF = K.fbx_checks(S, RV, W, lambda part: BASE)
fb = FB[IC]; okF &= (fb['base']['sha256'].startswith('280154ab') and fb['polygonsRemoved'] == 0 and fb['polygonsAdded'] == RV[IC]['newFaces'] and fb['polygonsEqualToBase'] == fb['base']['polygons'] and fb['slot'] == 'MI_TL26_Surface'
                     and fb['uvLayers'] == ['UVMap', 'UV1'] and fb['candidate']['triangles'] == fb['base']['triangles'] + 504 == 26171)
ZN = np.load(j(W, 'data', 'pieces_now.npz')); ZB = set(ZN['zone'].astype(str)[ZN['part'].astype(str) == IC]); fb['newZonesNotOnBasePart'] = sorted(set(S.zone[S.new & (S.part == IC)]) - ZB)
fb['newPieces'] = sorted(set(S.piece[S.new & (S.part == IC)]))
pa, ma, Va = K.read_fbx(j(BASE, 'fbx', IC + '.fbx')); NP = {}
for part in NEWP:
    fc = j(W, 'fbx', part + '.fbx'); pc, mc, Vc = K.read_fbx(fc); idx = np.flatnonzero(S.part == part); Q = np.concatenate([S.pts[S.off[i]:S.off[i + 1]] for i in idx]); ue = Vc * [1, -1, 1]
    dev = float(max(np.abs(ue.min(0) - Q.min(0)).max(), np.abs(ue.max(0) - Q.max(0)).max())); meta = {k: ma[k] == mc[k] for k in ma if k != 'modelName'}
    NP[part] = {'candidate': {'sha256': sha(fc), 'polygons': len(pc), 'triangles': int(sum(len(q) - 2 for q in pc)), 'vertices': int(len(Vc))}, 'scene': {'faces': int(len(idx)), 'triangles': tri(part)}, 'node': mc['modelName'].split(b'\x00')[0].decode(),
                'slot': mc['materialName'].split(b'\x00')[0].decode(), 'uvLayers': mc['uvLayers'], 'metaEqualToInteriorCrewBase': meta, 'boundsDeviationCm': round(dev, 5), 'boundsUECm': [[round(float(v), 2) for v in Q.min(0)], [round(float(v), 2) for v in Q.max(0)]],
                'buildReportTriangles': BR[part]['triangles'], 'studyTriangles': p['byPart'][{c: a for a, c in PV.items()}[part]], 'zones': sorted(set(S.zone[idx])), 'pieces': sorted(set(S.piece[idx]))}
    ok_p = (all(meta.values()) and NP[part]['node'] == part and NP[part]['slot'] == 'MI_TL26_Surface' and mc['uvLayers'] == ['UVMap', 'UV1'] and NP[part]['candidate']['triangles'] == tri(part) == BR[part]['triangles'] == NP[part]['studyTriangles']
            and dev < 0.01 and len(pc) == len(idx))
    NP[part]['ok'] = bool(ok_p); okF &= ok_p
okF &= all(BR[q]['triangles'] == tri(q) for q in PARTS) and sorted(BR) == sorted(PARTS) and sum(tri(q) for q in NEWP) + 504 == b['newTriangles'] == 1500
SM = ('shell', 'liner', 'nozzle', 'port_tube', 'port_collar', 'pad_', 'pedestal', 'cover', 'door', 'sampler', 'canister', 'hub', 'lab_stool', 'helm_seat_pedestal', 'mess_table_leg', 'outer_skin', 'leaf', '_rnd')
NP['smoothKeyPieces'] = sorted({pcn for pcn in set(S.piece[S.new]) if any(pcn.startswith(s) or s in pcn for s in SM)})
# ---------------------------------------------------------------- collision: 15 moving boxes on the cart, handover poses on the 8 module boxes
CB = K.jl(j(BASE, 'data', 'collision-proposal.json')); CATS = ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving'); R2 = lambda v: round(float(v), 2) + 0.0
D = K.Pieces(j(W, 'study', 'data', 'pieces_B.npz')); assert np.array_equal(D.n, S.n) and np.array_equal(D.part, S.part) and np.array_equal(D.piece, S.piece)          # same faces in the same order: docked (study) and parked (formal)
cen = np.array([D.pts[D.off[f]:D.off[f + 1]].mean(0) for f in range(len(D.n))]); XM = -300.0; YM = (LO['B']['camShafts']['frontY'] + LO['lift']['rearShaftY']) / 2
def box(C, m): P = np.concatenate([C.pts[C.off[f]:C.off[f + 1]] for f in np.flatnonzero(m)]); return {'min': [R2(v) for v in P.min(0)], 'max': [R2(v) for v in P.max(0)]}
def xfbox(bx, M):
    P = np.array([[bx[('min', 'max')[a]][0], bx[('min', 'max')[b_]][1], bx[('min', 'max')[c_]][2], 1.0] for a in (0, 1) for b_ in (0, 1) for c_ in (0, 1)]) @ np.asarray(M, float).T
    return {'min': [R2(v) for v in P[:, :3].min(0)], 'max': [R2(v) for v in P[:, :3].max(0)]}
far, lev = cen[:, 0] < XM, cen[:, 0] > XM; dock, ped = cen[:, 1] < YM, cen[:, 1] > YM; pc_ = lambda *names: np.isin(D.piece, names); cart = D.part == CART; strip = (D.part == STR) & pc_('mh_l_strip')
EL = []
for nm, m, note in (('cart_beam_far', (cart & pc_('mh_b_beam_floor', 'mh_b_beam_wall', 'mh_b_beam_end', 'mh_b_keeper_tab') | strip) & far, 'channel beam on the side away from the lever (at the bay: x -350), with its keeper tabs and the lowered wear strip (top 38.0)'),
                    ('cart_beam_lever', (cart & pc_('mh_b_beam_floor', 'mh_b_beam_wall', 'mh_b_beam_end', 'mh_b_keeper_tab') | strip) & lev, 'channel beam on the lever side (at the bay: x -250), with its keeper tabs and the lowered wear strip (top 38.0)'),
                    ('cart_leg_dock_far', cart & pc_('mh_b_post', 'mh_b_stem') & dock & far, 'post + castor stem, dock end, far side'), ('cart_leg_dock_lever', cart & pc_('mh_b_post', 'mh_b_stem') & dock & lev, 'post + castor stem, dock end, lever side'),
                    ('cart_leg_pedal_far', cart & pc_('mh_b_post', 'mh_b_stem') & ped & far, 'post + castor stem, pedal end, far side'), ('cart_leg_pedal_lever', cart & pc_('mh_b_post', 'mh_b_stem') & ped & lev, 'post + castor stem, pedal end, lever side'),
                    ('cart_wheel_dock_far', cart & pc_('mh_b_wheel_rnd') & dock & far, 'castor wheel (r 3.6), dock end, far side'), ('cart_wheel_dock_lever', cart & pc_('mh_b_wheel_rnd') & dock & lev, 'castor wheel (r 3.6), dock end, lever side'),
                    ('cart_wheel_pedal_far', cart & pc_('mh_b_wheel_rnd') & ped & far, 'castor wheel (r 3.6), pedal end, far side'), ('cart_wheel_pedal_lever', cart & pc_('mh_b_wheel_rnd') & ped & lev, 'castor wheel (r 3.6), pedal end, lever side'),
                    ('cart_base_dock_end', cart & pc_('mh_b_base') & dock, 'base tube across the dock end (carries the two cones)'), ('cart_base_pedal_end', cart & pc_('mh_b_base') & ped, 'base tube across the pedal (aisle) end'),
                    ('cart_tie_far', cart & pc_('mh_b_tie') & (cen[:, 0] < -325), 'tie tube between the base tubes, far side'), ('cart_tie_mid', cart & pc_('mh_b_tie') & (np.abs(cen[:, 0] - XM) < 25), 'tie tube between the base tubes, middle (carries the latch plates)'),
                    ('cart_tie_lever', cart & pc_('mh_b_tie') & (cen[:, 0] > -275), 'tie tube between the base tubes, lever side')):
    assert m.any(), nm
    t1 = box(D, m); t0 = box(S, m); t0x = xfbox(t1, PP); devb = float(max(np.abs(np.array(t0['min']) - t0x['min']).max(), np.abs(np.array(t0['max']) - t0x['max']).max()))
    EL.append({'name': nm, 'min': t0['min'], 'max': t0['max'], 'part': CART, 'mechanism': 'service_cart', 'states': {'t0': t0, 't1': t1}, 'note': note, '_faces': int(m.sum()), '_dev': devb})
covered = np.zeros(len(D.n), bool)
for nm, m in (('b', cart & pc_('mh_b_beam_floor', 'mh_b_beam_wall', 'mh_b_beam_end', 'mh_b_keeper_tab', 'mh_b_post', 'mh_b_stem', 'mh_b_wheel_rnd', 'mh_b_base', 'mh_b_tie')), ('s', strip)): covered |= m
boxFaces = sum(e['_faces'] for e in EL); boxDev = max(e['_dev'] for e in EL); MOVE = [{k: v for k, v in e.items() if not k.startswith('_')} for e in EL]
NOBOX = []
for part, pcs, note in ((IC, ['mh_b_socket'], 'two cone sockets on the cabinet face under the sill, 2.8 proud'), (IC, ['mh_b_keeper_bar', 'mh_b_keeper_lug'], 'keeper bar and its lugs on the cabinet face (bay dock)'),
                        (IC, ['mh_b_park_socket'], 'two cone sockets on the end wall (parking dock)'), (IC, ['mh_b_park_keeper_bar', 'mh_b_park_keeper_lug'], 'keeper bar and its lugs on the end wall (parking dock)'),
                        (CART, ['mh_b_cone_rnd'], 'the two locating cones (enter the sockets)'), (CART, ['mh_b_latch_plate', 'mh_b_latch_pin'], 'latch plates and pivot pin under the middle tie'),
                        (LAT, ['mh_b_latch', 'mh_b_pedal'], 'latch arm and pedal (foot-operated; 5 cm beyond the pedal-end base tube)'), (STR, ['mh_l_strip_tab'], 'travel tabs on the wear strips (1.4 above the strips; the tray stops against them)'),
                        (SHF, ['mh_l_shaft', 'mh_l_cam', 'mh_l_crank', 'mh_l_lever', 'mh_l_grip'], 'front cam shaft, cams, crank, lever and grip (hand-operated; the lever stands 10 cm outside the lever-side beam)'),
                        (SHR, ['mh_l_shaft', 'mh_l_cam', 'mh_l_crank'], 'rear cam shaft, cams and crank'), (LNK, ['mh_l_link'], 'crank link')):
    m = (S.part == part) & np.isin(S.piece, pcs); assert m.any(), (part, pcs); bx = box(S, m); NOBOX.append({'part': part, 'pieces': pcs, 'min': bx['min'], 'max': bx['max'], 'note': note, 'box': 'none (graphics)'})
nbf = sum(int(((S.part == x['part']) & np.isin(S.piece, x['pieces'])).sum()) for x in NOBOX); allNew = int(S.new.sum())
TRAVEL, SL = LO['accepted']['travel'], LO['B']['slide']; SEAT = np.eye(4); SEAT[1, 3] = TRAVEL + SL; CHG = []; NEWC = copy.deepcopy(CB)
for x in NEWC['moving']:
    if x.get('mechanism') != 'service_module': continue
    seated = xfbox(x['states']['t0'], SEAT); landed = xfbox(seated, PP)
    x['handover'] = {'mechanism': 'service_module_handover', 'seated': seated, 'landed': landed, 'note': 'seated = t0 moved +%.1f Y on to the docked cart (placements state cart_seated); landed = the seated box carried with the cart to the end-wall dock (state cart_landed, quarter turn)' % (TRAVEL + SL)}
    CHG.append({'name': x['name'], 'added': 'handover', 'seated': seated, 'landed': landed})
MODB = [x for x in NEWC['moving'] if x.get('mechanism') == 'service_module']; OTHER = [x for x in CB['moving'] if x.get('mechanism') != 'service_module']
NEWC['moving'] = NEWC['moving'] + MOVE; NEWC['counts'] = {c: len(NEWC[c]) for c in CATS}; NEWC['counts']['total'] = sum(NEWC['counts'].values())
NEWC['revision'] = ('candidate-machinery-handover-b over candidate-machinery-starboard-b: no fixed box added (dock sockets and keeper bars are graphics); moving: 15 boxes on SM_TL26_ServiceCart, one per element (2 beams with the lowered strips, 4 legs, 4 wheels, '
                    '2 base tubes, 3 ties), mechanism service_cart, t0 parked on the end-wall dock (authored) / t1 docked at the bay; the 8 service_module boxes keep t0 / t1 and get handover.seated / handover.landed; cones, latch, pedal, lever, shafts, cams and link are graphics')
json.dump(NEWC, open(j(W, 'data', 'collision-proposal.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
ovl = lambda a, c: all(min(a['max'][k], c['max'][k]) - max(a['min'][k], c['min'][k]) > 1e-6 for k in range(3))
FIXED = [x for c in CATS[:5] for x in CB[c]]; poses = lambda x: list(x['states'].values()) if x.get('states') else [x]
C0 = [e['states']['t0'] for e in MOVE]; C1 = [e['states']['t1'] for e in MOVE]; M0 = [x['states']['t0'] for x in MODB]; M1 = [x['states']['t1'] for x in MODB]; MS = [x['handover']['seated'] for x in MODB]; ML = [x['handover']['landed'] for x in MODB]
DOORB = {'min': [-204.0, -315.0, 0.0], 'max': [-196.0, -225.0, 230.0]}; ROOM = {'min': [-400.0, -345.0, 0.0], 'max': [-204.0, -195.0, 230.0]}
none = lambda A, Bx: not any(ovl(a, c) for a in A for c in Bx); inside = lambda x, bx: all(x['min'][k] >= bx['min'][k] - 1e-6 and x['max'][k] <= bx['max'][k] + 1e-6 for k in range(3))
hit = lambda A, Bx: sorted({c['name'] for a in A for c in Bx if ovl(a, c)})
rules = {'cartParkedDisjointFromFixed': none(C0, FIXED), 'cartDockedDisjointFromFixed': none(C1, FIXED), 'cartParkedInsideRoom': all(inside(a, ROOM) for a in C0), 'cartDockedInsideRoom': all(inside(a, ROOM) for a in C1),
         'cartDisjointFromOtherMovingAllPoses': none(C0 + C1, [q for x in OTHER for q in poses(x)]), 'cartParkedDisjointFromModuleLatchedAndPulled': none(C0, M0 + M1), 'cartDockedDisjointFromModuleLatched': none(C1, M0),
         'cartDockedDisjointFromModuleAtStop': none(C1, M1), 'cartDockedDisjointFromModuleSeated': none(C1, MS), 'cartParkedDisjointFromModuleLanded': none(C0, ML), 'moduleSeatedDisjointFromFixed': none(MS, FIXED), 'moduleLandedDisjointFromFixed': none(ML, FIXED),
         'moduleLandedInsideRoom': all(inside(a, ROOM) for a in ML), 'moduleHandoverDisjointFromOtherMovingAllPoses': none(MS + ML, [q for x in OTHER for q in poses(x)]), 'noBoxInDoorOpening': none(C0 + C1 + MS + ML, [DOORB]),
         'boxesEqualAuthoredGeometry': boxDev < 0.011, 'everyNewFaceBoxedOrListed': boxFaces + nbf == allNew and boxFaces == int(covered.sum()), 'noFixedBoxAdded': True}
hits = {'cartParkedVsFixed': hit(C0, FIXED), 'cartDockedVsFixed': hit(C1, FIXED), 'moduleSeatedVsFixed': hit(MS, FIXED), 'moduleLandedVsFixed': hit(ML, FIXED)}
mm = lambda A, k, f: f(a[('min', 'max')[f is max]][k] for a in A)
clear = {'cartParkedBoxes': {'x': [mm(C0, 0, min), mm(C0, 0, max)], 'y': [mm(C0, 1, min), mm(C0, 1, max)], 'z': [mm(C0, 2, min), mm(C0, 2, max)]}, 'cartDockedBoxes': {'x': [mm(C1, 0, min), mm(C1, 0, max)], 'y': [mm(C1, 1, min), mm(C1, 1, max)], 'z': [mm(C1, 2, min), mm(C1, 2, max)]},
         'moduleSeatedBoxes': {'y': [mm(MS, 1, min), mm(MS, 1, max)], 'z': [mm(MS, 2, min), mm(MS, 2, max)]}, 'moduleLandedBoxes': {'x': [mm(ML, 0, min), mm(ML, 0, max)], 'y': [mm(ML, 1, min), mm(ML, 1, max)]},
         'beamTopToSeatedTrayCm': R2(min(a['min'][2] for a in MS) - max(a['max'][2] for a in C1)), 'wheelsToDeckCm': R2(mm(C0, 2, min)), 'aisleFreeDockedToStarboardLipCm': R2(-196.0 - mm(C1, 1, max)), 'aisleLengthFreeParkedToDoorCm': R2(-204.0 - mm(C0, 0, max))}
okC = all(v is True for v in rules.values()) and NEWC['counts']['total'] == CB['counts']['total'] + len(MOVE) == 280 and NEWC['counts']['moving'] == CB['counts']['moving'] + 15 and all(NEWC['counts'][c] == CB['counts'][c] for c in CATS[:5]) and len(CHG) == 8
CD = {'schema': 'tl26-collision-diff/1', 'base': 'candidate-machinery-starboard-b/data/collision-proposal.json', 'baseSha256': sha(j(BASE, 'data', 'collision-proposal.json')), 'baseCounts': CB['counts'], 'counts': NEWC['counts'],
      'removed': [], 'added': [], 'addedMoving': MOVE, 'changed': CHG, 'newPiecesWithoutBox': NOBOX, 'rules': rules, 'overlapNames': hits, 'clearances': clear,
      'note': 'the cart is one moving body with 15 element boxes; every box turns with the cart (states t0 parked / t1 docked of mechanism service_cart; in between it rolls freely on the deck). The beam boxes end at the lowered strip tops (38.0); '
              'the seated tray box starts at 38.2. The dock sockets (2.8 proud of the cabinet face, on the end wall), keeper bars, cones, latch, pedal, lever, shafts, cams and link are graphics without box: the cones and the latch nose must enter the docks. '
              'The module boxes are unchanged in t0 / t1; handover.seated and handover.landed give them on the cart. No box reaches the door opening.'}
json.dump(CD, open(j(W, 'data', 'collision-diff.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
# ---------------------------------------------------------------- frames vs the study's B frames
md5 = lambda q: hashlib.md5(open(q, 'rb').read()).hexdigest(); FR = {}
for nm, kind, sn in (('door_parked', 'look', 'door_b_parked'), ('door_seated', 'look', 'door_b'), ('aisle_seated', 'look', 'aisle_b'), ('door_landed', 'look', 'door_b_landed'), ('side_lifted', 'grey', 'side_b')):
    q0, q1 = j(PRE, 'views', 'raw', 'M1_%s_%s_B.png' % (sn, kind)), j(W, 'views', 'raw', 'M1_%s_%s_cand.png' % (nm, kind))
    x0 = np.asarray(Image.open(q0).convert('RGB')).astype(int); x1 = np.asarray(Image.open(q1).convert('RGB')).astype(int); dd = np.abs(x0 - x1).max(2); ys, xs = np.nonzero(dd > 8)
    FR[nm] = {'study': 'preview-machinery-handover/views/raw/M1_%s_%s_B.png' % (sn, kind), 'formal': 'views/raw/M1_%s_%s_cand.png' % (nm, kind), 'maxDiffPerChannel': np.abs(x0 - x1).reshape(-1, 3).max(0).tolist(),
              'pixelsOver8Percent': round(float((dd > 8).mean() * 100), 4), 'over8Box': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None, 'md5Study': md5(q0), 'md5Formal': md5(q1), 'pixelsIdentical': bool(np.abs(x0 - x1).max() == 0), 'fileIdentical': md5(q0) == md5(q1)}
okFr = all(v['pixelsOver8Percent'] < 0.5 for v in FR.values())
EXP = sorted(os.listdir(j(W, 'fbx'))); BL = sorted(os.listdir(j(W, 'blend')))
RES = {'study': st, 'studyOk': okSt, 'split': SP, 'fbx': FB, 'newParts': NP, 'fbxOk': bool(okF), 'exported': EXP, 'blend': BL, 'buildReport': BR, 'collision': CD, 'collisionOk': bool(okC), 'frameCompare': FR, 'framesOk': bool(okFr),
       'mechanisms': [m['id'] for m in PL['mechanisms']], 'states': sorted(PL['states']), 'aliases': PL['aliases']}
RES['allPassed'] = bool(okSt and okF and okC and okFr and EXP == sorted(q + '.fbx' for q in PARTS) and BL == ['TL26_machinery_handover_b.blend'])
json.dump(RES, open(j(W, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('MHB_CHECK', RES['allPassed'], 'study', okSt, st['differingKeys'], 'fbx', okF, 'coll', okC, 'frames', okFr, EXP, BL)
print(IC, json.dumps({k: v for k, v in fb.items() if k != 'metaEqual'}), 'meta', all(fb['metaEqual'].values()))
for q in NEWP: print(q, json.dumps({k: v for k, v in NP[q].items() if k not in ('metaEqualToInteriorCrewBase', 'pieces')}), 'meta', all(NP[q]['metaEqualToInteriorCrewBase'].values()))
print('smooth', NP['smoothKeyPieces']); print('coll', json.dumps(rules), NEWC['counts'], json.dumps(hits), json.dumps(clear), 'boxFaces', boxFaces, 'noBoxFaces', nbf, 'new', allNew, 'dev', boxDev)
for e in MOVE: print(' ', e['name'], e['states']['t0'], e['states']['t1'])
print('frames', json.dumps(FR))
