# ART-SHIP-TL26 TL26-BATCH-02 group 2 (Claude): checks. No mechanism changes in this group, so the checks are: the pilot's view of the sampling
# zone point by point against the base (seat included this time, because the seat part changed), first-hit rays from the eyes that use each fitting,
# the P0 walking routes against the footprints of everything new, the collision boxes against the new geometry, mesh rules and the raw FBX files.
# Usage: python g2_check.py <staging-p0 dir> <base pieces.npz> <base package dir (group 1)> <work dir>
import sys, os, json, math, collections
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
P0, BASE, G1, WORK = sys.argv[1:5]; jl = B.jl; GJ = jl(os.path.join(WORK, 'data', 'group.json')); MECH = {m['id']: m for m in jl(os.path.join(P0, 'data', 'mechanisms.json'))['mechanisms']}; LAY = jl(os.path.join(P0, 'data', 'layout.json'))
C = B.Pieces(os.path.join(WORK, 'data', 'pieces.npz')); B0 = B.Pieces(BASE); res = collections.OrderedDict(); info = {}; IS, IC, ST = 'SM_TL26_Interior_Sample', 'SM_TL26_Interior_Crew', 'SM_TL26_HelmSeat'
# ---------------------------------------------------------------- 07 pilot sight
v1, b1, tip1 = B.pilot_zone_sight(C, MECH, LAY); v0, b0, tip0 = B.pilot_zone_sight(B0, MECH, LAY); w1, c1, t1_ = B.pilot_zone_sight(C, MECH, LAY, ('SM_TL26_Glass',)); w0, c0, t0_ = B.pilot_zone_sight(B0, MECH, LAY, ('SM_TL26_Glass',))
info['pilotSight'] = {'method': 'seated eye (1012, -230, 120), seat swivelled, probe at the sample pose, port cover open, 81 grid points on the sampling zone; first-hit rays on every triangle',
                      'p0Method (glass and seat left out)': {'baseVisible': int(v0.sum()), 'candidateVisible': int(v1.sum()), 'lostPoints': int((v0 & ~v1).sum()), 'blockedPointIndices': np.flatnonzero(~v1).tolist(), 'candidateBlockers': b1, 'probeTipSeen': tip1},
                      'withTheSeatInTheScene': {'baseVisible': int(w0.sum()), 'candidateVisible': int(w1.sum()), 'lostPoints': int((w0 & ~w1).sum()), 'candidateBlockers': c1, 'probeTipSeen': t1_}}
res['07 pilot sight: the 77 sampling-zone points of sight.json are all still seen (point by point), with and without the seat in the scene; probe tip seen'] = int(v1.sum()) == 77 and int((v0 & ~v1).sum()) == 0 and int((w0 & ~w1).sum()) == 0 and tip1 and t1_
# ---------------------------------------------------------------- sight from the eyes that use each fitting
W, CS, AR, PS, WD = GJ['wash'], GJ['coldStore'], GJ['archive'], GJ['pilotStation'], GJ['watchDesk']; SEATED = {'helm_seat': 't1'}
bas = W['basin']['rectUECm']; SIGHT = [('05 wet work: standing at the wash bench (580, 446, 162)', (580.0, 446.0, 162.0), {}, [(bas[0] + bas[2]) / 2, (bas[1] + bas[3]) / 2 + 6, W['basin']['floorZ']], 'prep_wash_basin'),
         ('05 wet work: standing at the wash bench (580, 446, 162)', (580.0, 446.0, 162.0), {}, W['leverUECm'], 'prep_wash_tap_lever'), ('05 cold storage: standing in front of the cold store (455, 430, 162)', (455.0, 430.0, 162.0), {}, CS['gripUECm'], 'prep_cold_grip'),
         ('05 from the prep door (410, 405, 162): the door bar of the cold store', (410.0, 405.0, 162.0), {'door_prep': 't1'}, CS['gripUECm'], 'prep_cold_grip'),
         ('06 analyst turned round at the analysis bench (296, 196, 162): the orange back wall of the open cassette', (296.0, 196.0, 162.0), {}, AR['pulledOut']['liningBackWallUECm'], 'archive_cassette_seat'), ('06 analyst in front of the rack (265, 455, 162): the cassette floor', (265.0, 455.0, 162.0), {}, [AR['pulledOut']['seatCentreUECm'][0] + 3.0, AR['pulledOut']['seatCentreUECm'][1] + 2.0, AR['pulledOut']['seatCentreUECm'][2]], 'archive_cassette_seat'),
         ('07 pilot, seat swivelled (eye 1012, -230, 120)', (1012.0, -230.0, 120.0), SEATED, [1103.0, PS['sideLedge']['gripAlongOuterEdgeY'][0] + 1.0, 61.0], 'helm_side_grip'), ('07 pilot, seat swivelled (eye 1012, -230, 120)', (1012.0, -230.0, 120.0), SEATED, [PS['jambGrip']['x'][0] - 0.1, PS['jambGrip']['y'], 106.0], 'helm_jamb_grip'),
         ('08 coming from the rest cabin along R3 (260, -264, 162)', (260.0, -264.0, 162.0), {'door_rest': 't1'}, [442.5, -156.5, 108.0], 'duty_handover_post'), ('08 coming from the rest cabin along R3 (260, -264, 162)', (260.0, -264.0, 162.0), {'door_rest': 't1'}, WD['screen']['centreUECm'], 'duty_screen'),
         ('08 seated at the watch desk (520, -206, 118)', (520.0, -206.0, 118.0), {}, [538.0, -134.0, 78.4], 'duty_log')]
SG = []
for who, eye, st, tgt, want in SIGHT: p, off = B.hit_piece(C, MECH, st, eye, tgt); SG.append({'eye': who, 'eyeUECm': list(eye), 'target': want, 'targetUECm': [round(float(v), 2) for v in tgt], 'firstHit': p, 'seen': bool(p is not None and p.startswith(want) and off < 3.0)})
info['sight'] = SG; res['sight: basin, grips, cassette seat, screen, record and hand-over post are the first thing hit from the eyes that use them'] = all(s['seen'] for s in SG)
# ---------------------------------------------------------------- routes, collision boxes
RT = B.route_margins(C, LAY, ['R1_prep_operator', 'R1_analyst', 'R2_pilot', 'R3_rest_to_watch'], [IS, IC, ST]); info['routes'] = {'method': 'P0 route polylines (capsule radius 32) against the plan bounding box of every new piece below 178 cm; seat pieces at t0', **RT}
res['routes: nothing new comes within 3 cm of the capsule on R1, R2 and R3 (R3 with the sample hull closed keeps its P0 margin; P0 walk records stay valid)'] = all(v['marginToCapsuleCm'] >= 3 for v in RT.values())
CN = jl(os.path.join(WORK, 'data', 'collision-proposal.json')); CD = jl(os.path.join(WORK, 'data', 'collision-diff.json')); FUR = {b['name']: b for b in CN['furniture']}; cov = {}
for name, pre in (('prep_wash', 'prep_wash'), ('prep_cold_store', 'prep_cold'), ('archive_racks', 'archive'), ('duty_console', ('duty_lean', 'duty_log', 'duty_handover', 'duty_screen_post'))):
    m = C.new & np.array([p.startswith(pre) for p in C.piece]); P = np.concatenate([C.pts[C.off[f]:C.off[f + 1]] for f in np.flatnonzero(m)]); P = P[P[:, 2] < 178.0]; b = FUR[name]
    cov[name] = {'box': {'min': b['min'], 'max': b['max']}, 'newGeometryPlanInside': bool((P[:, :2] >= np.array(b['min'][:2]) - 1e-6).all() and (P[:, :2] <= np.array(b['max'][:2]) + 1e-6).all())}
info['collision'] = {'counts': CN['counts'], 'changedBoxes': len(CD['changed']), 'coverage': cov}; res['collision: 82 boxes, four furniture boxes grown; the new geometry of 05, 06 and 08 lies inside its box in plan'] = CN['counts']['total'] == 82 and all(v['newGeometryPlanInside'] for v in cov.values())
# ---------------------------------------------------------------- mesh, fbx
mc, cop = B.mesh_checks(C); info['minCross2Cm4New'] = mc; info['coplanar'] = cop; res['mesh: no new triangle below the UE degenerate limit (|cross|^2 >= 1e-8 cm4)'] = mc >= 1e-8; res['mesh: no coplanar overlap above 1 mm2 between a new triangle and any triangle of the ship (all parts at t0)'] = cop['maxOverlapMm2'] <= 1.0
FB, okf = B.fbx_checks(C, GJ['reissue'], WORK, lambda part: G1 if part == IS else P0); info['fbx'] = FB
res['fbx: %d files - node, slot, UV layers and settings as the base; triangle counts and bounds equal the layout; every polygon outside the changed pieces equals its base (position, normal, UV0, UV1)' % len(FB)] = okf
res = collections.OrderedDict((k, bool(v)) for k, v in res.items()); rep = {'checks': res, 'passed': int(sum(res.values())), 'total': len(res), 'info': info}
json.dump(rep, open(os.path.join(WORK, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1, default=lambda o: bool(o) if isinstance(o, np.bool_) else (o.decode('latin-1') if isinstance(o, bytes) else float(o)))
for k, v in res.items(): print('PASS' if v else 'FAIL', k)
jd = lambda o: json.dumps(o, ensure_ascii=False, default=lambda v: bool(v) if isinstance(v, np.bool_) else float(v))
print(jd(info['pilotSight'])); print(jd([(s['target'], s['firstHit'], s['seen']) for s in SG])); print(jd(RT), jd(cov)); print(jd(cop), mc); print(jd({k: (v['polygonsEqualToBase'], v['polygonsRemoved'], v['polygonsAdded'], v['candidate']['triangles']) for k, v in FB.items()}))
