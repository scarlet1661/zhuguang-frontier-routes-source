# TL26 machinery-room service module B, formal (Claude): checks of the four exported parts.
#   study  the study's own rules (mq_check.py, tag B, run on the formal scene -> <work>/check.json, moved to data/check-study-rules.json) must equal the chosen study's B result
#          (preview-machinery-service data/check.json) apart from the part names and run time: same geometry, same verdict
#   fbx    SM_TL26_Interior_Crew against candidate-canopy-inner-frame-a (f6a1257a): base polygons kept by per-corner signature (position, normal, UV0, UV1); 1 removed (the +Y face of
#          machine_port, matched by position), 303 added (mq_face / bay / lip / flanges / mq_b_*); SM_TL26_ServiceModule / ServiceHookL / ServiceHookR new with the Interior_Crew node /
#          slot / UV / export settings; triangles = scene = build report; bounds = scene; HookR = HookL mirrored about x -300
#   coll   candidate-probe-service-b proposal (245): the machine_port box is replaced by five boxes round the bay (same volume minus the bay), the manifold and the two rails get a box
#          each (furniture), the module elements get moving boxes with states t0 (latched) / t1 (pulled); the rest (lip, flanges, bolts, spigots, pins, stops, hooks, small fittings)
#          are graphics without box; no added box reaches the aisle centre line or the door opening -> data/collision-proposal.json + data/collision-diff.json
#   frames formal frames against the study's B frames (same cameras, script, samples): per-channel max difference, share of pixels off by more than 8, MD5
# Usage: python -B mqb_check.py <work dir> <preview-machinery-service dir> <candidate-canopy-inner-frame-a dir> <candidate-probe-service-b dir>
import sys, os, json, hashlib, collections, shutil, copy
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as K
W, PRE, CFA, PSB = sys.argv[1:5]; j = os.path.join
IC, MOD, HOOK_L, HOOK_R = 'SM_TL26_Interior_Crew', 'SM_TL26_ServiceModule', 'SM_TL26_ServiceHookL', 'SM_TL26_ServiceHookR'; HOOKS = [HOOK_L, HOOK_R]; PARTS = [IC, MOD, HOOK_L, HOOK_R]
PV = {'SM_TL26_PV_ServiceModule': MOD, 'SM_TL26_PV_ModuleHookL': HOOK_L, 'SM_TL26_PV_ModuleHookR': HOOK_R}
if os.path.exists(j(W, 'check.json')): shutil.move(j(W, 'check.json'), j(W, 'data', 'check-study-rules.json'))
SP = K.jl(j(W, 'data', 'split.json')); CS = K.jl(j(W, 'data', 'check-study-rules.json')); CP = K.jl(j(PRE, 'data', 'check.json')); BR = K.jl(j(W, 'data', 'build-report.json'))['files']; LO = K.jl(j(W, 'data', 'layout.json'))
sha = K.sha; TRAVEL = float(LO['B']['module']['travel'])
# ---------------------------------------------------------------- study rules: the formal scene must give the chosen study's B result
b, p = CS['versions']['B'], CP['versions']['B']
def canon(x):
    s = json.dumps(x, sort_keys=True, ensure_ascii=False)
    for a, c in PV.items(): s = s.replace(a, c)
    return json.loads(s)
same = {k: canon(b.get(k)) == canon(p.get(k)) for k in sorted(set(b) | set(p))}
st = {'passed': CS['verdict']['B']['pass'], 'studyPassed': CP['verdict']['B']['pass'], 'equalToStudyB': same, 'differingKeys': sorted(k for k, v in same.items() if not v), 'allowedJoins': CS['verdict']['B']['allowedJoins'], 'unexpectedJoins': CS['verdict']['B']['unexpectedJoins'],
      'crossingsWithExisting': b['crossingsWithExisting'], 'minCross2': b['minCross2Cm4New'], 'coplanar': b['coplanar'], 'aisle': b['aisle'], 'mechanism': {k: v for k, v in b['mechanism'].items() if k not in ('releaseSweep', 'pullSweep')},
      'releaseSweepClean': b['mechanism']['releaseSweep']['clean'], 'pullSweepClean': b['mechanism']['pullSweep']['clean'], 'readability': b['readability'], 'reach': b['reach'], 'newTriangles': b['newTriangles'], 'byPart': b['byPart']}
okSt = bool(CS['verdict']['B']['pass'] and not st['differingKeys'] and not st['unexpectedJoins'] and not b['coplanar']['pairsAbove1mm2'] and b['minCross2Cm4New'] > 1e-8 and b['mechanism']['latched']['trapped']
            and st['releaseSweepClean'] and st['pullSweepClean'] and all(c['parted'] and c['latchedCrossings'] == 0 for c in b['mechanism']['couplings'].values()) and b['aisle']['clearWidthPulled'] >= 150.0)
# ---------------------------------------------------------------- fbx: Interior_Crew over candidate-canopy-inner-frame-a
S = K.Pieces(j(W, 'data', 'pieces.npz')); tri = lambda part: int(sum(S.n[f] - 2 for f in np.flatnonzero(S.part == part)))
RV = {IC: {'droppedPieces': 'machine_port: its +Y (aisle-side) face only', 'droppedFaces': 1, 'newFaces': SP['parts'][IC]['newFaces'], 'triangles': tri(IC)}}
FB, okF = K.fbx_checks(S, RV, W, lambda part: CFA)
fb = FB[IC]; okF &= fb['base']['sha256'].startswith('f6a1257a') and fb['polygonsRemoved'] == 1 and fb['polygonsAdded'] == RV[IC]['newFaces'] == 303 and fb['polygonsEqualToBase'] == fb['base']['polygons'] - 1 and fb['slot'] == 'MI_TL26_Surface' and fb['uvLayers'] == ['UVMap', 'UV1']
pa, ma, Va = K.read_fbx(j(CFA, 'fbx', IC + '.fbx')); pc_, mc_, Vc_ = K.read_fbx(j(W, 'fbx', IC + '.fbx')); removed = collections.Counter(K.sig(q) for q in pa) - collections.Counter(K.sig(q) for q in pc_)
r2 = lambda P: tuple(sorted(map(tuple, (np.round(np.asarray(P, float), 2) + 0.0).tolist())))
DV = np.array(SP['droppedFace']['corners'], float); pos_removed = collections.Counter(r2([c[:3] for c in q]) for q in removed.elements()); want = r2(DV * [1, -1, 1])
fb['removedIsMachinePortFace'] = {'removedPolygons': int(sum(removed.values())), 'matchedByPosition': int(pos_removed[want]), 'faceCornersUECm': SP['droppedFace']['corners']}; okF &= pos_removed[want] == 1 == sum(removed.values())
ZB = set(np.load(j(PRE, 'data', 'pieces_now.npz'))['zone'].astype(str)[np.load(j(PRE, 'data', 'pieces_now.npz'))['part'].astype(str) == IC]); fb['newZonesNotOnBasePart'] = sorted(set(S.zone[S.new & (S.part == IC)]) - ZB)
# new parts: node / slot / UV / settings as the Interior_Crew base, triangles and bounds as the scene
NP = {}
for part in [MOD] + HOOKS:
    fc = j(W, 'fbx', part + '.fbx'); pc, mc, Vc = K.read_fbx(fc); idx = np.flatnonzero(S.part == part); Q = np.concatenate([S.pts[S.off[i]:S.off[i + 1]] for i in idx]); ue = Vc * [1, -1, 1]
    dev = float(max(np.abs(ue.min(0) - Q.min(0)).max(), np.abs(ue.max(0) - Q.max(0)).max())); meta = {k: ma[k] == mc[k] for k in ma if k != 'modelName'}
    NP[part] = {'candidate': {'sha256': sha(fc), 'polygons': len(pc), 'triangles': int(sum(len(q) - 2 for q in pc)), 'vertices': int(len(Vc))}, 'scene': {'faces': int(len(idx)), 'triangles': tri(part)}, 'node': mc['modelName'].split(b'\x00')[0].decode(),
                'slot': mc['materialName'].split(b'\x00')[0].decode(), 'uvLayers': mc['uvLayers'], 'metaEqualToInteriorCrewBase': meta, 'boundsDeviationCm': round(dev, 5), 'boundsUECm': [[round(float(v), 2) for v in Q.min(0)], [round(float(v), 2) for v in Q.max(0)]],
                'buildReportTriangles': BR[part]['triangles'], 'zones': sorted(set(S.zone[idx])), 'pieces': sorted(set(S.piece[idx]))}
    ok_p = all(meta.values()) and NP[part]['node'] == part and NP[part]['slot'] == 'MI_TL26_Surface' and mc['uvLayers'] == ['UVMap', 'UV1'] and NP[part]['candidate']['triangles'] == tri(part) == BR[part]['triangles'] and dev < 0.01 and len(pc) == len(idx)
    NP[part]['ok'] = bool(ok_p); okF &= ok_p
QL = np.concatenate([S.pts[S.off[i]:S.off[i + 1]] for i in np.flatnonzero(S.part == HOOK_L)]); QR = np.concatenate([S.pts[S.off[i]:S.off[i + 1]] for i in np.flatnonzero(S.part == HOOK_R)])
XM = -300.0; pset = lambda Q: set(map(tuple, (np.round(Q, 4) + 0.0).tolist()))
NP['rightIsLeftMirrored'] = {'aboutX': XM, 'samePointSet': pset(QR) == pset(QL * [-1, 1, 1] + [2 * XM, 0, 0]), 'plateX': {HOOK_L: [round(float(QL[:, 0].min()), 2), round(float(QL[:, 0].max()), 2)], HOOK_R: [round(float(QR[:, 0].min()), 2), round(float(QR[:, 0].max()), 2)]}}
okF &= NP['rightIsLeftMirrored']['samePointSet'] and all(BR[q]['triangles'] == tri(q) for q in PARTS) and sorted(BR) == sorted(PARTS)
SM = ('shell', 'liner', 'nozzle', 'port_tube', 'port_collar', 'pad_', 'pedestal', 'cover', 'door', 'sampler', 'canister', 'hub', 'lab_stool', 'helm_seat_pedestal', 'mess_table_leg', 'outer_skin', 'leaf', '_rnd')
NP['smoothKeyPieces'] = sorted({pcn for pcn in set(S.piece[S.new]) if any(pcn.startswith(s) or s in pcn for s in SM)})
# ---------------------------------------------------------------- collision: machine_port box split round the bay; manifold + rails; moving module elements
CB = K.jl(j(PSB, 'data', 'collision-proposal.json')); CATS = ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving'); R2 = lambda v: round(float(v), 2)
def clusters(part, piece):
    """axis-aligned boxes of one piece name: faces grouped by touching bounding boxes (a piece name may cover several separate boxes)"""
    idx = np.flatnonzero((S.part == part) & (S.piece == piece)); bb = [(S.pts[S.off[f]:S.off[f + 1]].min(0), S.pts[S.off[f]:S.off[f + 1]].max(0)) for f in idx]; lab = list(range(len(idx)))
    def find(a):
        while lab[a] != a: lab[a] = lab[lab[a]]; a = lab[a]
        return a
    for a in range(len(idx)):
        for c in range(a + 1, len(idx)):
            if all(min(bb[a][1][k], bb[c][1][k]) - max(bb[a][0][k], bb[c][0][k]) >= -1e-6 for k in range(3)): lab[find(a)] = find(c)
    out = {}
    for a in range(len(idx)): out.setdefault(find(a), []).append(a)
    res = []
    for g in out.values(): lo = np.min([bb[a][0] for a in g], 0); hi = np.max([bb[a][1] for a in g], 0); res.append(([R2(v) for v in lo], [R2(v) for v in hi]))
    return sorted(res)
old = [x for x in CB['furniture'] if x['name'] == 'machine_port']; assert len(old) == 1; old = old[0]; o0, o1 = old['min'], old['max']; bay = LO['bay']['opening']; BX0, BX1, BZ0, BZ1 = bay; BYB = -380.0; FY = -345.0
assert o0 == [-390.0, -430.0, -0.6] and o1 == [-215.0, -345.0, 170.0], old
FIX = [('machine_port_rear', [o0[0], o0[1], o0[2]], [o1[0], BYB, o1[2]], 'the block behind the bay back wall (y -430..-380), full length and height'),
       ('machine_port_end_aft', [o0[0], BYB, o0[2]], [BX0, FY, o1[2]], 'the block beside the bay on the end-wall side (x -390..-366)'),
       ('machine_port_end_fore', [BX1, BYB, o0[2]], [o1[0], FY, o1[2]], 'the block beside the bay on the door side (x -234..-215)'),
       ('machine_port_sill', [BX0, BYB, o0[2]], [BX1, FY, BZ0], 'the block under the bay floor (z -0.6..35)'),
       ('machine_port_head', [BX0, BYB, BZ1], [BX1, FY, o1[2]], 'the block over the bay ceiling (z 151..170)')]
vol = lambda a, c: float(np.prod(np.array(c) - np.array(a))); assert abs(sum(vol(a, c) for _, a, c, _ in FIX) - (vol(o0, o1) - (BX1 - BX0) * (FY - BYB) * (BZ1 - BZ0))) < 1e-6
(mlo, mhi), = clusters(IC, 'mq_b_manifold'); rails = clusters(IC, 'mq_b_rail'); assert len(rails) == 2
FIX += [('machine_port_manifold', mlo, mhi, 'fixed manifold block on the bay back wall (two spigots on its front are graphics)')] + [('machine_port_rail_%s' % ('aft' if lo[0] < -300 else 'fore'), lo, hi, 'floor rail the module tray rides on') for lo, hi in rails]
ADD = [{'name': n, 'min': a, 'max': c, 'note': w} for n, a, c, w in FIX]
MOVE = []
def mov(name, lo, hi, note):
    t1 = ([lo[0], R2(lo[1] + TRAVEL), lo[2]], [hi[0], R2(hi[1] + TRAVEL), hi[2]])
    MOVE.append({'name': name, 'min': lo, 'max': hi, 'part': MOD, 'mechanism': 'service_module', 'states': {'t0': {'min': lo, 'max': hi}, 't1': {'min': t1[0], 'max': t1[1]}}, 'note': note})
for pcn, nm, note in (('mq_m_tray', 'service_module_tray', 'tray on the rails'), ('mq_m_front_bar', 'service_module_front_bar', 'front cross bar'), ('mq_m_rear_bar', 'service_module_rear_bar', 'rear cross bar'),
                      ('mq_m_handle', 'service_module_handle', 'pull handle (r 1.8 tube, the grip)'), ('mq_m_casing', 'service_module_pump_casing', 'pump casing (r 11)'), ('mq_m_motor', 'service_module_pump_motor', 'motor (r 9.5)')):
    (lo, hi), = clusters(MOD, pcn); mov(nm, lo, hi, note)
for lo, hi in clusters(MOD, 'mq_m_cheek'): mov('service_module_cheek_%s' % ('aft' if lo[0] < -300 else 'fore'), lo, hi, 'side cheek plate (the hook pivots on its outer face)')
NOBOX = []
for part, pcs, note in ((IC, ['mq_lip'], 'alloy lip round the bay opening, 1.5 cm proud of the face'), (IC, ['mq_flange_supply', 'mq_flange_return', 'mq_flange_bolt', 'mq_b_supply_feed', 'mq_b_return_feed'], 'wall flanges, bolts and feed pipes inside the bay'),
                        (IC, ['mq_b_spigot_supply', 'mq_b_spigot_return'], 'manifold spigots (inside the sockets when latched)'), (IC, ['mq_b_keeper_boss', 'mq_b_keeper_pin', 'mq_b_stop_block'], 'keeper pins with bosses on the bay side walls, stop blocks at the rail fronts'),
                        (MOD, ['mq_m_stop_lug', 'mq_m_handle_post', 'mq_m_foot', 'mq_m_casing_ring', 'mq_m_suction_nozzle', 'mq_m_suction_flange', 'mq_m_coupling_guard', 'mq_m_motor_cap', 'mq_m_terminal_box', 'mq_m_volute_nozzle', 'mq_m_drain_cock'], 'small pump fittings and lugs on the module (inside the tray / casing / motor envelope or under 6 cm)'),
                        (MOD, ['mq_m_socket_supply', 'mq_m_suction_elbow', 'mq_m_suction_run', 'mq_m_riser', 'mq_m_discharge_elbow', 'mq_m_discharge_run', 'mq_m_socket_return'], 'module pipes and socket tubes'),
                        (HOOK_L, ['mq_h_plate', 'mq_h_pin', 'mq_h_grip'], 'left hook: 1.5 cm plate, pivot pin, grip; rides on the module (hinge service_hook_l)'), (HOOK_R, ['mq_h_plate', 'mq_h_pin', 'mq_h_grip'], 'right hook (hinge service_hook_r)')):
    V = np.concatenate([S.pts[S.off[f]:S.off[f + 1]] for f in np.flatnonzero(S.new & (S.part == part) & np.isin(S.piece, pcs))]); NOBOX.append({'part': part, 'pieces': pcs, 'min': [R2(v) for v in V.min(0)], 'max': [R2(v) for v in V.max(0)], 'note': note, 'box': 'none (graphics)'})
NEWC = copy.deepcopy(CB); NEWC['furniture'] = [x for x in NEWC['furniture'] if x['name'] != 'machine_port'] + ADD; NEWC['moving'] = NEWC['moving'] + MOVE
NEWC['counts'] = {c: len(NEWC[c]) for c in CATS}; NEWC['counts']['total'] = sum(NEWC['counts'].values())
NEWC['revision'] = ('candidate-machinery-module-b over candidate-probe-service-b: furniture machine_port replaced by five boxes round the service bay (same volume minus the bay), machine_port_manifold and two rails added; '
                    'moving: eight SM_TL26_ServiceModule elements (mechanism service_module, t0 latched / t1 pulled +Y %.1f); SM_TL26_ServiceHookL / R are moving graphics parts without box' % TRAVEL)
json.dump(NEWC, open(j(W, 'data', 'collision-proposal.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
# rules: the added boxes stay inside the old block + the module's own envelope; nothing reaches the aisle centre line (y -230) or the door opening; the bay volume is free of fixed boxes
ovl = lambda a, b_: all(min(a['max'][k], b_['max'][k]) - max(a['min'][k], b_['min'][k]) > 1e-6 for k in range(3))
BAY = {'min': [BX0, BYB, BZ0], 'max': [BX1, FY, BZ1]}; DOORB = {'min': [-204.0, -315.0, 0.0], 'max': [-196.0, -225.0, 230.0]}
rules = {'fixedBoxesInsideOldBlock': all(x['min'][k] >= o0[k] - 1e-6 and x['max'][k] <= o1[k] + 1e-6 for x in ADD for k in range(3)), 'bayFreeOfFixedBoxes': not any(ovl(x, BAY) for x in ADD[:5]),
         'maxYOfAddedBoxes': max([x['max'][1] for x in ADD] + [x['states']['t1']['max'][1] for x in MOVE]), 'aisleClearAtT1': R2(-115.0 - max(x['states']['t1']['max'][1] for x in MOVE)),
         'noBoxInDoorOpening': not any(ovl(x, DOORB) for x in ADD + MOVE) and not any(ovl({'min': x['states']['t1']['min'], 'max': x['states']['t1']['max']}, DOORB) for x in MOVE),
         'movingBoxesInsideModuleEnvelope': all(x['min'][k] >= NP[MOD]['boundsUECm'][0][k] - 1e-6 and x['max'][k] <= NP[MOD]['boundsUECm'][1][k] + 1e-6 for x in MOVE for k in range(3)),
         'fixedAndMovingDisjointAtT0': not any(ovl(a, m) for a in ADD for m in MOVE), 'fixedAndMovingDisjointAtT1': not any(ovl(a, {'min': m['states']['t1']['min'], 'max': m['states']['t1']['max']}) for a in ADD for m in MOVE)}
okC = all(v is True for k, v in rules.items() if isinstance(v, bool)) and rules['aisleClearAtT1'] >= 150.0 and NEWC['counts']['total'] == 245 - 1 + len(ADD) + len(MOVE)
CD = {'schema': 'tl26-collision-diff/1', 'base': 'candidate-probe-service-b/data/collision-proposal.json', 'baseSha256': sha(j(PSB, 'data', 'collision-proposal.json')), 'baseCounts': CB['counts'], 'counts': NEWC['counts'],
      'removed': [old], 'added': ADD, 'addedMoving': MOVE, 'changed': [], 'newPiecesWithoutBox': NOBOX, 'rules': rules,
      'note': 'the port machine block keeps its collision everywhere except the bay volume (x -366..-234, y -380..-345, z 35..151), which the player reaches into with the hands only; the lip (1.5 proud) and the fittings inside the bay are graphics. '
              'The module is a moving part: its tray, cheeks, bars, handle, casing and motor get boxes that travel +Y %.1f with it (states t0 / t1 of mechanism service_module); the hooks are moving graphics like the probe hooks. No box closes a doorway.' % TRAVEL}
json.dump(CD, open(j(W, 'data', 'collision-diff.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
# ---------------------------------------------------------------- frames vs the study's B frames
md5 = lambda q: hashlib.md5(open(q, 'rb').read()).hexdigest(); FR = {}
for nm in ('door', 'inside', 'close', 'close_pulled'):
    q0, q1 = j(PRE, 'views', 'raw', 'M1_%s_look_B.png' % nm), j(W, 'views', 'raw', 'M1_%s_look_cand.png' % nm)
    x0 = np.asarray(Image.open(q0).convert('RGB')).astype(int); x1 = np.asarray(Image.open(q1).convert('RGB')).astype(int); dd = np.abs(x0 - x1).max(2); ys, xs = np.nonzero(dd > 8)
    FR[nm] = {'study': 'preview-machinery-service/views/raw/M1_%s_look_B.png' % nm, 'formal': 'views/raw/M1_%s_look_cand.png' % nm, 'maxDiffPerChannel': np.abs(x0 - x1).reshape(-1, 3).max(0).tolist(),
              'pixelsOver8Percent': round(float((dd > 8).mean() * 100), 4), 'over8Box': [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None, 'md5Study': md5(q0), 'md5Formal': md5(q1), 'pixelsIdentical': bool(np.abs(x0 - x1).max() == 0), 'fileIdentical': md5(q0) == md5(q1)}
okFr = all(v['pixelsOver8Percent'] < 0.5 for v in FR.values())
EXP = sorted(os.listdir(j(W, 'fbx'))); BL = sorted(os.listdir(j(W, 'blend')))
RES = {'study': st, 'studyOk': okSt, 'split': SP, 'fbx': FB, 'newParts': NP, 'fbxOk': bool(okF), 'exported': EXP, 'blend': BL, 'buildReport': BR, 'collision': CD, 'collisionOk': bool(okC), 'frameCompare': FR, 'framesOk': bool(okFr)}
RES['allPassed'] = bool(okSt and okF and okC and okFr and EXP == sorted(q + '.fbx' for q in PARTS) and BL == ['TL26_machinery_module_b.blend'])
json.dump(RES, open(j(W, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
print('MQB_CHECK', RES['allPassed'], 'study', okSt, st['differingKeys'], 'fbx', okF, 'coll', okC, 'frames', okFr, EXP, BL)
print(IC, json.dumps({k: v for k, v in fb.items() if k != 'metaEqual'}))
for q in [MOD] + HOOKS: print(q, json.dumps({k: v for k, v in NP[q].items() if k not in ('metaEqualToInteriorCrewBase', 'pieces')}), 'meta', all(NP[q]['metaEqualToInteriorCrewBase'].values()))
print('mirror', NP['rightIsLeftMirrored'], 'smooth', NP['smoothKeyPieces']); print('coll', json.dumps(rules), NEWC['counts']); print('frames', json.dumps(FR))
