# ART-SHIP-TL26 TL26-BATCH-03 group 3 (Claude): checks, limited to what this group changes. Exact triangle tests per pose (b2_kit); the pose is sampled.
#  cassette  travel in .. full (28 cm) in 1 cm steps with the slides at half travel: crossings, running gaps of the rails, stop tabs at full travel
#  bars      each hold-down bar 0..100 deg at full travel; a sample lifted out of its nest
#  cup       seated fits, lift off the boss, out through the mouth
#  slide     thin section under the two clips, drawn towards the operator
#  rays from the analyst's eyes, route, collision, mesh rules (authored and placed), raw FBX
# Usage: python s3_check.py <staging-p0 dir> <base pieces.npz> <base dir with fbx/ (group 1)> <work dir>
import sys, os, json, math, collections, copy
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
from b3_common import *
P0, BASE, G1, WORK = sys.argv[1:5]; jl = B.jl; GJ = jl(os.path.join(WORK, 'data', 'group.json')); LAY = jl(os.path.join(P0, 'data', 'layout.json'))
PLJ = jl(os.path.join(WORK, 'data', 'placements.json')); STA = {k: {p: np.array(M) for p, M in v.items()} for k, v in PLJ['states'].items()}
C = B.Pieces(os.path.join(WORK, 'data', 'pieces.npz')); res = collections.OrderedDict(); info = {}
grp = lambda o: C.part[o] + '/' + C.piece[o]
def pm(part, pre=None): m = C.part == part; return m if pre is None else m & np.array([p.startswith(tuple(pre)) for p in C.piece])
def nearest(T, T2, O2, d):
    nb = B._near(T, T2, d + 1.0).any(0); best = (1e9, None)
    for g in sorted({grp(o) for o in O2[nb]}):
        m = nb & np.array([grp(o) == g for o in O2]); dd = B.tri_dist(T, T2[m])
        if dd < best[0]: best = (dd, g)
    return best[1]
# ---------------------------------------------------------------- 11 cassette travel
RACK, RO_ = C.tris(pm(IS, ['archive'])); rail = np.array([C.piece[o].startswith('archive_rail') for o in RO_]); cas = C.part_tris(P_CAS); sld = C.part_tris(P_SLD); bm = C.part_tris(P_BM); bc = C.part_tris(P_BC); sm = C.part_tris(P_SM); sc = C.part_tris(P_SC)
run = C.tris(pm(P_CAS, ['cassette_runner']))[0]; MOV = np.concatenate([cas, bm, bc, sm, sc]); tr = {'crossings': 0, 'cassetteToRackCm': 1e9, 'runnerToSlideCm': 1e9, 'slideToFixedRailCm': 1e9}; worst = None
for t in np.arange(PULL, PULL - CAS_TRAVEL - 0.001, -1.0):
    Tm = MOV + [0, t, 0]; Ts = sld + [0, t / 2, 0]; tr['crossings'] += B.crossings(Tm, RACK) + B.crossings(Ts, RACK) + B.crossings(Tm, Ts)
    if round(PULL - t) % 4 == 0:
        d = B.tri_dist(Tm, RACK[~rail])
        if d < tr['cassetteToRackCm']: tr['cassetteToRackCm'] = d; worst = (Tm, t)
        tr['runnerToSlideCm'] = min(tr['runnerToSlideCm'], B.tri_dist(run + [0, t, 0], Ts)); tr['slideToFixedRailCm'] = min(tr['slideToFixedRailCm'], B.tri_dist(Ts, RACK[rail]))
tr['against'] = nearest(worst[0], RACK[~rail], RO_[~rail], tr['cassetteToRackCm']); tr['atTravelCm'] = float(PULL - worst[1])
for k in ('cassetteToRackCm', 'runnerToSlideCm', 'slideToFixedRailCm'): tr[k] = round(tr[k], 3)
tF = PULL - CAS_TRAVEL; stopF = C.tris(pm(IS, ['archive_rail_stop']))[0]; sst = C.tris(pm(P_SLD, ['slide_stop']))[0] + [0, tF / 2, 0]; rst = C.tris(pm(P_CAS, ['cassette_runner_stop']))[0] + [0, tF, 0]
ROWS1 = GJ['archive']['master']['slotUECm']['rowBottomZ']; tr['stopsAtFullTravelCm'] = {'fixedRailToSlide': round(B.tri_dist(stopF, sst), 3), 'slideToRunner': round(B.tri_dist(sst, rst), 3)}; over = C.tris(pm(IS, ['archive_runner']))[0]
tr['pushedIn'] = {'frontFaceY': round(float((cas + [0, PULL, 0])[:, :, 1].min()), 2), 'neighbourFrontsY': 501.4, 'underTheRunnersOfTheRowAboveCm': round(float(ROWS1 + 27.0 - 1.6 - MOV[:, :, 2].max()), 2)}
tr['method'] = 'cassette with bars and samples from pushed in to the stops (%.0f cm) in 1 cm steps, slides at half the travel; distances every 4 cm' % CAS_TRAVEL; info['cassetteTravel'] = tr
res['11 cassette travel 0..28 cm: crossings 0 against the rack, the rails and the neighbours; the members run with 0.1 cm gaps'] = tr['crossings'] == 0 and tr['cassetteToRackCm'] >= 0.5 and 0.09 <= tr['runnerToSlideCm'] <= 0.11 and 0.09 <= tr['slideToFixedRailCm'] <= 0.11
res['11 end stops: at 28 cm the stop tabs of fixed rail, slide and runner stand 0.1 cm apart (as drawn); pushed in, the front panel is flush with the neighbours'] = all(0.09 <= v <= 0.11 for v in tr['stopsAtFullTravelCm'].values()) and abs(tr['pushedIn']['frontFaceY'] - 501.4 + 0.8) < 1e-6
# ---------------------------------------------------------------- 12 bars and samples at full travel
FULL = STA['archive_full'][P_CAS]; BOP = PLJ['mechanisms']; hy = lambda deg: FULL @ rot_x((0.0, HINGE_Y0 - PULL, HINGE_Z), deg); casF = B.xform(cas, FULL); smF = B.xform(sm, FULL); scF = B.xform(sc, FULL); sldF = B.xform(sld, STA['archive_full'][P_SLD]); bars = {}
for nm, T0, other, own in (('main', bm, bc, smF), ('control', bc, bm, scF)):
    r = {'crossings': 0, 'openToRackCm': None}; obst = np.concatenate([RACK, casF, B.xform(other, FULL), smF, scF])
    for a in np.arange(0.0, abs(BAR_OPEN) + 0.01, 2.0): r['crossings'] += B.crossings(B.xform(T0, hy(-a)), obst)
    To = B.xform(T0, hy(BAR_OPEN)); r['openToRackCm'] = round(B.tri_dist(To, RACK), 2); r['openTopZ'] = round(float(To[:, :, 2].max()), 1); r['closedPressToCoreCm'] = round(B.tri_dist(B.xform(C.tris(pm(P_BM if nm == 'main' else P_BC, ['bar_press']))[0], FULL), own), 3)
    r['eyeToHingePinCm'] = round(B.tri_dist(C.tris(pm(P_BM if nm == 'main' else P_BC, ['bar_eye']))[0], C.tris(pm(P_CAS, ['insert_hinge_pin']))[0]), 3); r['legToCatchCm'] = round(B.tri_dist(C.tris(pm(P_BM if nm == 'main' else P_BC, ['bar_leg', 'bar_tab']))[0], C.tris(pm(P_CAS, ['insert_catch']))[0]), 3); bars[nm] = r
info['bars'] = {'method': 'cassette at full travel; each bar 0..100 deg in 2 deg steps against rack, cassette, the other bar and both samples', **bars}
res['12 hold-down bars: each opens 100 deg at full travel with crossings 0 and clears the rack front; closed, the pad stands on its core'] = all(v['crossings'] == 0 and v['openToRackCm'] >= 1.0 and 0 < v['closedPressToCoreCm'] <= 0.15 and v['eyeToHingePinCm'] > 0 for v in bars.values())
nest = B.xform(C.tris(pm(P_CAS, ['insert_nest_rnd']))[0], FULL); ends = B.xform(C.tris(pm(P_CAS, ['insert_nest_end']))[0], FULL); guide = B.xform(C.tris(pm(P_CAS, ['insert_guide']))[0], FULL); seat = {}; bmo = B.xform(bm, hy(BAR_OPEN)); bco = B.xform(bc, hy(BAR_OPEN))
for nm, T0 in (('main', smF), ('control', scF)):
    r = {'crossingsSeated': B.crossings(T0, casF) + B.crossings(T0, B.xform(bm, FULL)) + B.crossings(T0, B.xform(bc, FULL)), 'toNestCm': round(B.tri_dist(T0, nest), 3), 'toNestEndCm': round(B.tri_dist(T0, ends), 3), 'toGuidesCm': round(B.tri_dist(T0, guide), 3), 'liftCrossings': 0, 'liftNearestCm': 1e9}
    for dz in np.arange(0.0, 14.01, 1.0):
        T = T0 + [0, 0, dz]; obst = np.concatenate([casF, bmo, bco, RACK, sldF]); r['liftCrossings'] += B.crossings(T, obst)
        if dz >= 1.0: r['liftNearestCm'] = min(r['liftNearestCm'], B.tri_dist(T, np.concatenate([bmo, bco, RACK])))
    r['liftNearestCm'] = round(r['liftNearestCm'], 2); seat[nm] = r
info['samplesInCassette'] = {'method': 'seated: sample against cassette and closed bars; lift: straight up 14 cm in 1 cm steps with both bars open, nearest = to the open bars and the rack', **seat, 'fingerRoomAtFractureEndCm': GJ['archive']['insert']['fingerRoomAtFractureEndCm']}
res['12 nests: either sample sits in its nest (0.2 cm all round, 0.4 cm to the end wall) and lifts straight out with its bar open; crossings 0'] = all(v['crossingsSeated'] == 0 and v['liftCrossings'] == 0 and 0.1 <= v['toNestCm'] <= 0.25 and v['toNestEndCm'] >= 0.3 and v['liftNearestCm'] >= 1.0 for v in seat.values())
# ---------------------------------------------------------------- 10 cup
AN, AO = C.tris(pm(IS, ['analyser'])); cup = C.part_tris(P_CUP); seatm = np.array([C.piece[o].startswith('analyser_seat') for o in AO]); N2 = np.array([-20.0, 0.0, 17.0]) / math.hypot(20.0, 17.0)
cu = {'crossingsSeated': B.crossings(cup, AN), 'footToSeatTopCm': round(B.tri_dist(C.tris(pm(P_CUP, ['cup_foot']))[0], C.tris((C.part == IS) & (C.piece == 'analyser_seat_rnd'))[0]), 3), 'skirtToBossCm': round(B.tri_dist(cup, C.tris(pm(IS, ['analyser_seat_boss']))[0]), 3),
      'notchToPinCm': round(B.tri_dist(cup, C.tris(pm(IS, ['analyser_seat_pin']))[0]), 3), 'pathCrossings': 0, 'throughMouthNearestCm': 1e9}
LIFTC = GJ['analyser']['removalLiftCm']
for dz in np.arange(0.0, LIFTC + 0.01, 0.2): cu['pathCrossings'] += B.crossings(cup + [0, 0, dz], AN)
for s_ in np.arange(0.0, 12.01, 0.5):
    T = cup + [0, 0, LIFTC] + s_ * N2; cu['pathCrossings'] += B.crossings(T, AN); d = B.tri_dist(T, AN[~seatm])
    if d < cu['throughMouthNearestCm']: cu['throughMouthNearestCm'] = d; wc = (T, float(s_))
cu['against'] = nearest(wc[0], AN[~seatm], AO[~seatm], cu['throughMouthNearestCm']); cu['atCm'] = wc[1]; cu['throughMouthNearestCm'] = round(cu['throughMouthNearestCm'], 2); cu['clearAboveSeatedCupCm'] = GJ['analyser']['cup']['clearAboveCupCm']
cu['method'] = 'seated; lifted 0.8 cm in 0.2 cm steps; then 12 cm along the normal of the mouth in 0.5 cm steps'; info['cup'] = cu
res['10 cup: sits over the boss with the pin in its notch (clearances > 0), lifts off and leaves through the mouth with crossings 0 and at least 1 cm'] = cu['crossingsSeated'] == 0 and cu['pathCrossings'] == 0 and 0 < cu['footToSeatTopCm'] <= 0.05 and cu['skirtToBossCm'] >= 0.1 and cu['notchToPinCm'] >= 0.1 and cu['throughMouthNearestCm'] >= 1.0
# ---------------------------------------------------------------- 09 thin section
MI, MO = C.tris(pm(IS, ['microscope'])); ts = C.part_tris(P_TS); tips = C.tris(pm(IS, ['microscope_clip_tip']))[0]; stage = C.tris((C.part == IS) & (C.piece == 'microscope_stage_rnd'))[0]
th = {'crossingsSeated': B.crossings(ts, MI), 'slideToStageCm': round(B.tri_dist(ts, stage), 3), 'clipTipsToSlideCm': round(B.tri_dist(ts, tips), 3), 'slideToStopsCm': round(B.tri_dist(ts, C.tris(pm(IS, ['microscope_slide_stop']))[0]), 3), 'sectionToClipsCm': round(B.tri_dist(C.tris(pm(P_TS, ['slide_section']))[0], C.tris(pm(IS, ['microscope_clip']))[0]), 2),
      'sectionToObjectiveCm': round(B.tri_dist(C.tris(pm(P_TS, ['slide_section']))[0], C.tris(pm(IS, ['microscope_objective']))[0]), 2), 'drawCrossings': 0}
for dx in np.arange(0.0, 10.01, 0.5): th['drawCrossings'] += B.crossings(ts - [dx, 0, 0], MI)
P_ = C.tris(pm(IS, ['microscope_clip', 'microscope_slide_stop', 'microscope_stage']))[0].reshape(-1, 3); th['newStaticsInsideP1Envelope'] = bool((P_ >= np.array([350.0, 200.0, 90.0]) - 1e-6).all() and (P_ <= np.array([380.0, 235.0, 124.0]) + 1e-6).all())
th['method'] = 'seated; drawn 10 cm towards the operator (-X) in 0.5 cm steps under the two clip tips'; info['thinSection'] = th
res['09 thin section: lies on the stage under both clip tips, against the two stops; it draws out towards the operator with crossings 0; clips inside the P1 envelope'] = th['crossingsSeated'] == 0 and th['drawCrossings'] == 0 and 0 < th['slideToStageCm'] <= 0.05 and 0 < th['clipTipsToSlideCm'] <= 0.05 and 0 < th['slideToStopsCm'] <= 0.15 and th['newStaticsInsideP1Envelope']
# ---------------------------------------------------------------- rays, route, collision
def first(eye, tgt, xf=None):
    T, O = C.tris(~np.isin(C.part, ('SM_TL26_Glass',)), xf); e = np.array(eye, float); d = np.array(tgt, float) - e; L = np.linalg.norm(d); t, k = B.ray_first(e, d / L, T); return (None, None) if t is None else (grp(O[k]), round(abs(t - L), 2))
cen = lambda part, pre: C.tris(pm(part, pre))[0].reshape(-1, 3).mean(0); E1, E2, E3 = (296.0, 196.0, 162.0), (265.0, 455.0, 162.0), (296.0, 215.0, 162.0); top = lambda Fm, s_: Fm[:3, 3] + s_ * Fm[:3, 0] + np.array([0, 0, R_CORE - 0.08])
RAYS = [('analyst turned round at the bench (296, 196, 162)', E1, cen(P_CAS, ['cassette_label']) - [0, 0.05, 0], P_CAS + '/cassette_label', None), ('analyst turned round at the bench (296, 196, 162)', E1, cen(P_CAS, ['cassette_pull']) + [0, -1.0, 0.3], P_CAS + '/cassette_pull', None),
        ('in front of the rack (265, 455, 162), cassette as authored', E2, top(F_MAIN, 4.2), P_SM + '/core_main', None), ('in front of the rack (265, 455, 162), cassette as authored', E2, top(F_CTRL, 1.0), P_SC + '/core_ctrl', None),
        ('in front of the rack (265, 455, 162), cassette at full travel', E2, (STA['archive_full'][P_BM] @ np.r_[cen(P_BM, ['bar_tab']) + [0, -0.5, 0.35], 1.0])[:3], P_BM + '/bar_tab', STA['archive_full']),
        ('standing to the left of the cassette (222, 452, 150), cassette at full travel', (222.0, 452.0, 150.0), [246.0, 491.0, 101.85], P_SLD + '/slide', STA['archive_full']),
        ('standing at the analysis bench (296, 215, 162)', E3, cen(P_TS, ['slide_section']) + [0, 0, 0.05], P_TS + '/slide_section', None), ('standing at the analysis bench (296, 215, 162)', E3, cen(P_CUP, ['cup_tab']) + [-0.5, 0, 0.2], P_CUP + '/cup_tab', None)]
SG = []
for who, eye, tgt, want, xf in RAYS: g, off = first(eye, tgt, xf); SG.append({'eye': who, 'target': want, 'targetUECm': [round(float(v), 2) for v in tgt], 'firstHit': g, 'offCm': off, 'seen': bool(g is not None and g.startswith(want) and off < 2.5)})
info['sight'] = SG; res['sight: label and pull bar from the bench; both samples, a bar tab and the extended slide from in front of the rack; thin section and cup tab from the bench'] = all(s['seen'] for s in SG)
RT = B.route_margins(C, LAY, ['R1_analyst'], [IS, P_CAS, P_SLD, P_BM, P_BC, P_SM, P_SC, P_TS, P_CUP]); info['routes'] = RT; res['route R1 of the analyst: nothing new comes within 20 cm of the capsule'] = RT['R1_analyst']['marginToCapsuleCm'] >= 20.0
CN = jl(os.path.join(WORK, 'data', 'collision-proposal.json')); CB = jl(os.path.join(G1, 'data', 'collision-proposal.json')); bx = next(b for b in CN['furniture'] if b['name'] == 'archive_racks'); Pc = np.concatenate([cas.reshape(-1, 3), sld.reshape(-1, 3)]); Pf = np.concatenate([casF.reshape(-1, 3), sldF.reshape(-1, 3)])
info['collision'] = {'counts': CN['counts'], 'boxesEqualGroup1': all(CN[k] == CB[k] for k in ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving')), 'archiveBox': bx, 'authoredCassetteInsideBoxInPlan': bool((Pc[:, :2] >= np.array(bx['min'][:2]) - 1e-6).all() and (Pc[:, :2] <= np.array(bx['max'][:2]) + 1e-6).all()),
                     'atFullTravelFrontY': round(float(Pf[:, 1].min()), 1), 'beyondTheBoxAtFullTravelCm': round(float(bx['min'][1] - Pf[:, 1].min()), 1), 'note': 'the box of batch 02 covers the cassette as authored (16 cm out); at full travel it stands further out, as a moving part'}
res['collision: 86 boxes, none changed; the cassette as authored stands inside the archive box of batch 02'] = CN['counts']['total'] == 86 and info['collision']['boxesEqualGroup1'] and info['collision']['authoredCassetteInsideBoxInPlan']
# ---------------------------------------------------------------- mesh, fbx
def placed(state):
    S = copy.copy(C); S.pts = C.pts.copy()
    for f in range(len(C.n)):
        M = STA[state].get(C.part[f])
        if M is not None: S.pts[S.off[f]:S.off[f + 1]] = C.pts[C.off[f]:C.off[f + 1]] @ M[:3, :3].T + M[:3, 3]
    return S
mc, cop = B.mesh_checks(C); info['minCross2Cm4New'] = mc; info['coplanar'] = {'asAuthored': cop}
for stn in ('archive_in', 'archive_full_bars_open', 'cup_at_mouth'): info['coplanar'][stn] = B.mesh_checks(placed(stn))[1]
res['mesh: no new triangle below the UE degenerate limit (|cross|^2 >= 1e-8 cm4)'] = mc >= 1e-8
res['mesh: no coplanar overlap above 1 mm2 between a new triangle and any triangle of the ship - as authored and in three placed states'] = all(v['maxOverlapMm2'] <= 1.0 for v in info['coplanar'].values())
NOFBX = bool(os.environ.get('B3_NOFBX'))                         # geometry-only run while Blender is busy; never used for the packaged check.json
FB, okf = ({}, False) if NOFBX else B.fbx_checks(C, {IS: GJ['reissue'][IS]}, WORK, lambda part: G1); ref = None if NOFBX else B.read_fbx(os.path.join(WORK, 'fbx', IS + '.fbx'))[1]
for p, rv in ({} if NOFBX else GJ['reissue']).items():
    if p == IS: continue
    fc = os.path.join(WORK, 'fbx', p + '.fbx'); pb, mb, Vb = B.read_fbx(fc); idx = np.flatnonzero(C.part == p); Qp = np.concatenate([C.pts[C.off[i]:C.off[i + 1]] for i in idx]); ue = Vb * [1, -1, 1]; dev = float(max(np.abs(ue.min(0) - Qp.min(0)).max(), np.abs(ue.max(0) - Qp.max(0)).max())); tri = int(sum(len(q) - 2 for q in pb))
    meta = {k: (mb[k] == ref[k]) for k in ref if k != 'modelName'}; name_ok = mb['modelName'].split(b'\x00')[0].decode() == p
    FB[p] = {'base': None, 'candidate': {'sha256': B.sha(fc), 'polygons': len(pb), 'triangles': tri}, 'layout': {'newFaces': rv['newFaces'], 'triangles': rv['triangles']}, 'metaEqualToAReissuedPart': meta, 'nodeNameIsPartName': name_ok, 'boundsDeviationCm': round(dev, 5), 'slot': mb['materialName'].split(b'\x00')[0].decode(), 'uvLayers': mb['uvLayers']}
    okf &= all(meta.values()) and name_ok and tri == rv['triangles'] and dev < 0.01
info['fbx'] = FB
res['fbx: %d files - 1 reissued (every polygon outside the dropped pieces equals group 1; the rest of the rack is rebuilt face for face) and %d new (node at the ship origin, slot, UV layers and settings as the reissued part; triangle counts and bounds equal the layout)' % (len(FB), len(FB) - 1)] = okf
res = collections.OrderedDict((k, bool(v)) for k, v in res.items()); rep = {'checks': res, 'passed': int(sum(res.values())), 'total': len(res), 'info': info}
jd = lambda o: json.dumps(o, ensure_ascii=False, default=lambda v: bool(v) if isinstance(v, np.bool_) else (v.decode('latin-1') if isinstance(v, bytes) else float(v)))
json.dump(json.loads(jd(rep)), open(os.path.join(WORK, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for k, v in res.items(): print('PASS' if v else 'FAIL', k)
for k in ('cassetteTravel', 'bars', 'samplesInCassette', 'cup', 'thinSection', 'routes', 'collision'): print(k, jd(info[k]))
print(jd([(s['target'], s['firstHit'], s['offCm'], s['seen']) for s in SG])); print('coplanar', jd({k: (v['maxOverlapMm2'], v['where'], v['pairsAbove1mm2']) for k, v in info['coplanar'].items()})); print(jd({k: (v.get('polygonsEqualToBase'), v.get('rebuiltIdentical'), v['candidate']['triangles']) for k, v in FB.items()}))
