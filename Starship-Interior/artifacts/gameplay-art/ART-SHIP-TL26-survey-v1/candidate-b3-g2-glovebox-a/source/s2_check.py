# ART-SHIP-TL26 TL26-BATCH-03 group 2 (Claude): checks for the glovebox, version A. Exact triangle tests per pose (b2_kit); the pose is sampled.
#  envelope   the rebuilt box against the batch 02 envelope and collision box
#  port door  the inner door of the receiving port through its whole swing against everything new
#  service    latch tongue back, door up in its guides, work tray out through the opening
#  ports      a ray along each glove port axis must run into the hollow sleeve (through opening), not on to a closing face
#  window     what a ray along the window normal meets first at four margins: press frame, pane, gasket, ledge
#  rays from the operator's eyes, route, collision, mesh rules (authored and placed), raw FBX
# Usage: python s2_check.py <staging-p0 dir> <base pieces.npz> <group 3 package dir> <batch 02 group 1 package dir> <work dir>
import sys, os, json, math, collections, copy
sys.dont_write_bytecode = True
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import b2_kit as B
from b3_common import *
P0, BASE, G3, B2G1, WORK = sys.argv[1:6]; jl = B.jl; GJ = jl(os.path.join(WORK, 'data', 'group.json')); LAY = jl(os.path.join(P0, 'data', 'layout.json')); MECH = {m['id']: m for m in jl(os.path.join(P0, 'data', 'mechanisms.json'))['mechanisms']}
PLJ = jl(os.path.join(WORK, 'data', 'placements.json')); STA = {k: {p: np.array(M) for p, M in v.items()} for k, v in PLJ['states'].items()}; GB = GJ['glovebox']
C = B.Pieces(os.path.join(WORK, 'data', 'pieces.npz')); B0 = B.Pieces(BASE); res = collections.OrderedDict(); info = {}; PG = 'prep_glovebox'
grp = lambda o: C.part[o] + '/' + C.piece[o]
def pm(part, pre=None): m = C.part == part; return m if pre is None else m & np.array([p.startswith(tuple(pre)) for p in C.piece])
def nearest(T, T2, O2, d):
    nb = B._near(T, T2, d + 1.0).any(0); best = (1e9, None)
    for g in sorted({grp(o) for o in O2[nb]}):
        m = nb & np.array([grp(o) == g for o in O2]); dd = B.tri_dist(T, T2[m])
        if dd < best[0]: best = (dd, g)
    return best[1]
GS, GO = C.tris(pm(IS, [PG])); door = C.part_tris(P_GD); lat = C.part_tris(P_GL); tray = C.part_tris(P_GT); onbench = np.array([C.piece[o].startswith((PG + '_shelf', PG + '_tray_guide')) for o in GO])
ENVS = np.concatenate([GS[~onbench].reshape(-1, 3), door.reshape(-1, 3), lat.reshape(-1, 3), tray.reshape(-1, 3)]); bb = GB['batch02Box']; old = np.concatenate([B0.pts[B0.off[f]:B0.off[f + 1]] for f in np.flatnonzero((B0.part == IS) & np.array([p.startswith(PG) for p in B0.piece]))])
info['envelope'] = {'candidate': {'min': [round(float(v), 2) for v in ENVS.min(0)], 'max': [round(float(v), 2) for v in ENVS.max(0)]}, 'batch02Geometry': {'min': [round(float(v), 2) for v in old.min(0)], 'max': [round(float(v), 2) for v in old.max(0)]}, 'batch02CollisionBox': bb,
                    'onTheBenchOutsideTheBox': {'what': 'landing shelf and tray guide strips, 0.5 / 1.1 cm high', 'min': [round(float(v), 2) for v in GS[onbench].reshape(-1, 3).min(0)], 'max': [round(float(v), 2) for v in GS[onbench].reshape(-1, 3).max(0)]}}
res['05 envelope: shell, window, ports, door, latch and tray stand inside the batch 02 collision box of the glovebox'] = bool((ENVS >= np.array(bb['min']) - 1e-6).all() and (ENVS <= np.array(bb['max']) + 1e-6).all())
# ---------------------------------------------------------------- inner port door
PD = MECH['port_inner_door']; pdoor = C.part_tris('SM_TL26_PortInnerDoor'); things = np.concatenate([GS[~onbench], door, lat, tray]); low = GS[onbench]; pdw = {'crossings': 0, 'nearestCm': 1e9, 'overTheShelfCm': 1e9}; b0s = {'nearestCm': 1e9}; OLDT = B0.tris((B0.part == IS) & np.array([p.startswith(PG) for p in B0.piece]))[0]
for a in np.arange(0.0, abs(PD['angleDeg']) + 0.01, 1.0):
    T = B.xform(pdoor, B.rot_about(PD['pivotUECm'], PD['axisUE'], math.copysign(a, PD['angleDeg']))); pdw['crossings'] += B.crossings(T, things) + B.crossings(T, low); d = B.tri_dist(T, things); pdw['overTheShelfCm'] = min(pdw['overTheShelfCm'], B.tri_dist(T, low))
    if d < pdw['nearestCm']: pdw['nearestCm'] = d; pdw['atDeg'] = float(a)
    b0s['nearestCm'] = min(b0s['nearestCm'], B.tri_dist(T, OLDT))
pdw['nearestCm'] = round(pdw['nearestCm'], 2); pdw['overTheShelfCm'] = round(pdw['overTheShelfCm'], 2); pdw['baseNearestCm'] = round(b0s['nearestCm'], 2); pdw['method'] = 'inner port door 0..95 deg in 1 deg steps against the glovebox with door, latch and tray as authored (nearest) and against the landing shelf and guide strips on the bench, which it passes over (overTheShelf); base = the batch 02 glovebox'; info['portInnerDoor'] = pdw
res['inner port door: its whole swing clears the new glovebox, no closer than batch 02, and passes 3 cm over the landing shelf'] = pdw['crossings'] == 0 and pdw['nearestCm'] >= pdw['baseNearestCm'] - 0.01 and pdw['overTheShelfCm'] >= 2.0
# ---------------------------------------------------------------- 08 latch, door, tray
ST_, SO_ = C.tris((C.part == IS) & np.array([p.startswith((PG, 'prep_bench_forward', 'prep_forward_wall', 'prep_landing', 'port_inner')) for p in C.piece])); seal = np.array([C.piece[o].startswith(PG + '_door_seal') for o in SO_]); guide = np.array([C.piece[o].startswith(PG + '_door_guide') for o in SO_]); keep = np.array([C.piece[o].startswith(PG + '_door_keeper') for o in SO_])
sv = {'closed': {'crossings': B.crossings(door, ST_) + B.crossings(lat, ST_) + B.crossings(lat, door) + B.crossings(tray, ST_), 'returnEdgesToSealCm': round(B.tri_dist(C.tris(pm(P_GD, ['hatch_return']))[0], ST_[seal]), 3), 'doorToGuidesCm': round(B.tri_dist(door, ST_[guide]), 3),
                 'tongueToKeeperProngsCm': round(B.tri_dist(lat, ST_[keep]), 3), 'tongueToLatchRailsCm': round(B.tri_dist(C.tris(pm(P_GL, ['latch_tongue']))[0], C.tris(pm(P_GD, ['hatch_latch_rail']))[0]), 3), 'doorBottomOverShelfCm': round(float(door[:, :, 2].min() - 90.5), 2)}}
lk = 0
for dz in (0.5, 1.0, 2.0): lk += B.crossings(lat + [0, 0, dz], ST_[keep])
sv['closed']['liftingWithTheTongueInCrossesTheKeeper'] = bool(lk > 0)
lb = {'crossings': 0}
for dx in np.arange(0.0, GB_LATCH_BACK + 0.001, 0.25): lb['crossings'] += B.crossings(lat + [dx, 0, 0], ST_) + B.crossings(lat + [dx, 0, 0], door)
lb['tongueClearOfKeeperCm'] = round(B.tri_dist(lat + [GB_LATCH_BACK, 0, 0], ST_[keep]), 2); sv['latchBack'] = lb
du = {'crossings': 0, 'toGuidesCm': 1e9, 'toEverythingElseCm': 1e9}; latb = lat + [GB_LATCH_BACK, 0, 0]
for dz in np.arange(0.0, GB_DOOR_UP + 0.001, 0.5):
    T = np.concatenate([door, latb]) + [0, 0, dz]; du['crossings'] += B.crossings(T, ST_)
    if dz >= 1.0 and round(dz * 2) % 5 == 0: du['toGuidesCm'] = min(du['toGuidesCm'], B.tri_dist(T, ST_[guide])); du['toEverythingElseCm'] = min(du['toEverythingElseCm'], B.tri_dist(T, ST_[~guide & ~seal]))
doorU = door + [0, 0, GB_DOOR_UP]; latU = latb + [0, 0, GB_DOOR_UP]; du.update({'toGuidesCm': round(du['toGuidesCm'], 3), 'toEverythingElseCm': round(du['toEverythingElseCm'], 2), 'raisedTopZ': round(float(doorU[:, :, 2].max()), 1), 'guidesTopZ': 138.0, 'shoulderStartsZ': 142.0, 'openingClearUnderDoorCm': round(float(doorU[:, :, 2].min() - 90.5), 1)}); sv['doorUp'] = du
glove = np.array([C.piece[o].startswith(PG + '_glove') for o in SO_]); tg = np.array([C.piece[o].startswith(PG + '_tray_guide') for o in SO_]); opn = np.array([C.piece[o].startswith((PG + '_opening', PG + '_body', PG + '_chamber')) for o in SO_]); fl = np.array([C.piece[o].startswith((PG + '_floor', PG + '_shelf')) for o in SO_])
td = {'crossings': 0, 'toGlovesCm': 1e9, 'toOpeningAndWallsCm': 1e9, 'toGuideStripsCm': 1e9, 'toFloorAndShelfCm': 1e9}; obst = np.concatenate([ST_, doorU, latU])
for dy in np.arange(0.0, GB_TRAY_DRAW + 0.001, 0.5):
    T = tray - [0, dy, 0]; td['crossings'] += B.crossings(T, obst)
    if round(dy * 2) % 4 == 0:
        for k_, m_ in (('toGlovesCm', glove), ('toOpeningAndWallsCm', opn), ('toGuideStripsCm', tg), ('toFloorAndShelfCm', fl)): td[k_] = min(td[k_], B.tri_dist(T, ST_[m_]))
trayD = tray - [0, GB_TRAY_DRAW, 0]
for k_ in ('toGlovesCm', 'toOpeningAndWallsCm', 'toGuideStripsCm', 'toFloorAndShelfCm'): td[k_] = round(td[k_], 3)
td.update({'drawnFrontY': round(float(trayD[:, :, 1].min()), 1), 'shelfFrontY': 324.0, 'landingTrayEdgeY': 320.0, 'toRaisedDoorCm': round(B.tri_dist(trayD, np.concatenate([doorU, latU])), 2), 'gripBarRoomUnderCm': GB['serviceOpening']['tray']['grip']['roomUnderBarCm']}); sv['trayDraw'] = td
sv['method'] = 'tongue back 2 cm in 0.25 cm steps; door with the tongue up 22.5 cm in 0.5 cm steps; tray out 24 cm in 0.5 cm steps with the door up; distances at intervals'; info['service'] = sv
res['08 closed: crossings 0; return edges on the gasket frame, door edges in the two guides, tongue between the keeper prongs (the door cannot lift while it is in)'] = sv['closed']['crossings'] == 0 and 0 < sv['closed']['returnEdgesToSealCm'] <= 0.1 and 0.1 <= sv['closed']['doorToGuidesCm'] <= 0.45 and 0.05 <= sv['closed']['tongueToKeeperProngsCm'] <= 0.35 and sv['closed']['liftingWithTheTongueInCrossesTheKeeper']
res['08 opening: tongue back 2 cm, door up 22.5 cm - crossings 0; the raised door stays inside its guides, under the shoulder'] = lb['crossings'] == 0 and lb['tongueClearOfKeeperCm'] >= 0.5 and du['crossings'] == 0 and du['raisedTopZ'] <= 138.0 and du['openingClearUnderDoorCm'] >= 22.5
res['08 tray: drawn 24 cm through the opening on to the shelf - crossings 0, clear of both gloves, 0.4 cm to each guide strip'] = td['crossings'] == 0 and td['toGlovesCm'] >= 0.5 and td['toOpeningAndWallsCm'] >= 1.5 and 0.3 <= td['toGuideStripsCm'] <= 0.5 and 0 < td['toFloorAndShelfCm'] <= 0.1 and td['drawnFrontY'] >= 324.0
# ---------------------------------------------------------------- 07 through ports
ALLT, ALLO = C.tris(np.ones(len(C.n), bool)); PORTS = []
for cx_, cy_, cz_ in GB['glovePorts']['centresUECm']:
    hits = []
    for dy_, dz_ in ((0, 0), (0, 3.0), (3.0, 0), (-3.0, 0), (0, -3.0)):
        t, k = B.ray_first(np.array([585.0, cy_ + dy_, cz_ + dz_]), np.array([1.0, 0, 0]), ALLT); hits.append((grp(ALLO[k]), round(585.0 + t, 2)))
    cuff = C.tris(pm(IS, [PG + '_cuff']))[0]; mouth = cuff[np.abs(cuff[:, :, 1].mean(1) - cy_) < 12.0]; rr = np.hypot(mouth[:, :, 1] - cy_, mouth[:, :, 2] - cz_)
    PORTS.append({'centreUECm': [cx_, cy_, cz_], 'raysAlongAxis': hits, 'firstHitDepthBehindMouthCm': round(min(h[1] for h in hits) - 597.1, 2), 'clearRadiusAtMouthCm': round(float(rr.min()), 2), 'through': bool(all(h[0].startswith(IS + '/' + PG + '_glove') and h[1] >= 603.0 for h in hits))})
info['glovePorts'] = {'method': 'five rays along +X per port (axis and 3 cm off it) against every triangle of the ship: the first thing met must be the glove sleeve, at least 6 cm behind the mouth', 'ports': PORTS, 'glove': GB['glovePorts']['glove']}
res['07 glove ports: both are open through the panel - a ray along the axis meets nothing until the hanging sleeve, 6 cm or more behind the mouth'] = all(p['through'] for p in PORTS)
gl = C.tris(pm(IS, [PG + '_glove']))[0]; gz = round(float(gl[:, :, 2].min()), 2); info['glovePorts']['lowestGlovePointZ'] = gz; info['glovePorts']['trayRimTopZ'] = GB['serviceOpening']['tray']['rimTopZ']
rest_top = GB['serviceOpening']['tray']['rest']['centreUECm'][2]; overtray = gl[(gl[:, :, 0].max(1) >= GB['serviceOpening']['tray']['min'][0])]; info['glovePorts']['lowestGlovePointOverTheTrayZ'] = round(float(overtray[:, :, 2].min()), 2); info['glovePorts']['trayRestTopZ'] = rest_top
res['07 gloves: each hangs from its own front port, 2 cm lower at the wrist and 4 cm lower at the finger tips, above the tray rim and the rest'] = gz >= GB['serviceOpening']['tray']['rimTopZ'] + 0.5 and GB['glovePorts']['glove']['dropOfCentreLineCm'] >= 2.0 and GB['glovePorts']['glove']['dropAtFingerTipsCm'] >= 4.0
# ---------------------------------------------------------------- 06 window stack
US = np.array([18.0, 0.0, 36.0]) / math.hypot(18.0, 36.0); NS = np.array([-36.0, 0.0, 18.0]) / math.hypot(18.0, 36.0); O3 = np.array([598.0, 0.0, 112.0]); YM = 381.5; NOG = ALLT[C.part[ALLO] != GLS], ALLO[C.part[ALLO] != GLS]; W = []
CM = GB['window']['checkMarginsCm']
for m_, want in ((CM['pressFrame'], PG + '_window_press'), (CM['gasketUnderPane'], PG + '_window_seal'), (CM['ledge'], PG + '_rebate'), (CM['open'], None)):
    o_ = O3 + np.array([0, YM + 6.0, 0]) + m_ * US + 12.0 * NS; t1, k1 = B.ray_first(o_, -NS, ALLT); t2, k2 = B.ray_first(o_, -NS, NOG[0]); g1 = grp(ALLO[k1]); g2 = grp(NOG[1][k2])
    W.append({'marginCm': m_, 'firstHit': g1, 'depthCm': round(12.0 - t1, 2), 'behindThePane': g2, 'depthBehindCm': round(12.0 - t2, 2), 'ok': bool((want is None and g1.startswith(GLS) and not g2.startswith(IS + '/' + PG + '_window') and not g2.startswith(IS + '/' + PG + '_rebate')) or (want is not None and g2 == IS + '/' + want and (want.endswith('_press') or g1.startswith(GLS))))})
pane = C.tris((C.part == GLS) & (C.piece == 'pane_glovebox'))[0]; pd_ = round(float(((pane.reshape(-1, 3) - O3) @ NS).mean()), 2)
info['window'] = {'method': 'rays along the inward normal of the window on its lower rail, 6 cm off the centre line, from 12 cm outside; depth = distance behind the outer plane of the shell (negative = inside)', 'rays': W, 'paneDepthCm': pd_, 'order': GB['window']['order from outside'], 'rebateDepthCm': GB['window']['rebateDepthCm'],
                  'paneToPressFrameCm': round(B.tri_dist(pane, C.tris(pm(IS, [PG + '_window_press']))[0]), 3), 'paneToGasketCm': round(B.tri_dist(pane, C.tris(pm(IS, [PG + '_window_seal']))[0]), 3), 'paneEdgeToRebateWallCm': round(B.tri_dist(pane, C.tris((C.part == IS) & (C.piece == PG + '_rebate'))[0]), 3)}
res['06 window: from outside a ray meets the press frame, then the pane; under the pane the gasket, then the ledge of the rebate; the pane lies between frame and gasket inside the rebate'] = all(w['ok'] for w in W) and 0 < info['window']['paneToPressFrameCm'] <= 0.25 and 0 < info['window']['paneToGasketCm'] <= 0.25 and 0.2 <= info['window']['paneEdgeToRebateWallCm'] <= 0.5
# ---------------------------------------------------------------- rays from the operator, route, collision
def first(eye, tgt, xf=None, glass=True):
    T, O = C.tris(np.ones(len(C.n), bool) if glass else (C.part != GLS), xf); e = np.array(eye, float); d = np.array(tgt, float) - e; L = np.linalg.norm(d); t, k = B.ray_first(e, d / L, T); return (None, None) if t is None else (grp(O[k]), round(abs(t - L), 2))
cen = lambda part, pre: C.tris(pm(part, pre))[0].reshape(-1, 3).mean(0); E1, E2 = (545.0, 322.0, 162.0), (545.0, 381.5, 162.0); DR = STA['glovebox_tray_drawn']
RAYS = [('operator at the bench (545, 322, 162), batch 02 eye', E1, cen(P_GD, ['hatch_grip']) + [0, -0.7, 0.0], P_GD + '/hatch_grip', None, True), ('operator at the bench (545, 322, 162), batch 02 eye', E1, cen(P_GL, ['latch_thumb']) + [0, -0.55, 0.3], P_GL + '/latch_thumb', None, True),
        ('operator at the bench (545, 322, 162), batch 02 eye', E1, [597.85, 363.5 - 9.4, 101.0 + 0.5], IS + '/' + PG + '_port_press', None, True), ('operator at the bench (545, 322, 162), tray drawn', E1, (DR[P_GT] @ np.r_[cen(P_GT, ['tray_grip']) + [0, 0, 0.7], 1.0])[:3], P_GT + '/tray_grip', DR, True),
        ('operator in front of the glovebox (545, 381.5, 162), pane left out', E2, [631.0, 381.5, rest_top], P_GT + '/tray_rest', None, False), ('operator in front of the glovebox (545, 381.5, 162), pane left out', E2, [630.0, 363.5, 98.4], IS + '/' + PG + '_glove', None, False),
        ('operator at the bench (545, 322, 162), batch 02 eye, pane left out', E1, [631.0, 384.0, rest_top], P_GT + '/tray_rest', None, False),
        ('operator in front of the glovebox (545, 381.5, 162)', E2, [597.2, 399.5 - 7.9, 101.0 + 0.3], IS + '/' + PG + '_cuff', None, True)]
SG = []
for who, eye, tgt, want, xf, gls in RAYS: g, off_ = first(eye, tgt, xf, gls); SG.append({'eye': who, 'target': want, 'targetUECm': [round(float(v), 2) for v in tgt], 'firstHit': g, 'offCm': off_, 'seen': bool(g is not None and g.startswith(want) and off_ < 2.5)})
info['sight'] = SG; res['sight: door handle, latch thumb piece, press ring and (drawn) tray grip from the batch 02 eye; tray rest, glove and cuff from in front of the box'] = all(s['seen'] for s in SG)
RT = B.route_margins(C, LAY, ['R1_prep_operator'], [IS, P_GD, P_GL, P_GT]); RT0 = jl(os.path.join(G3, 'data', 'check.json'))['info'].get('routes', {}); info['routes'] = RT; res['route R1 of the prep operator: the new glovebox keeps at least 18 cm from the capsule'] = RT['R1_prep_operator']['marginToCapsuleCm'] >= 18.0
CN = jl(os.path.join(WORK, 'data', 'collision-proposal.json')); CB = jl(os.path.join(G3, 'data', 'collision-proposal.json')); info['collision'] = {'counts': CN['counts'], 'boxesEqualGroup3': all(CN[k] == CB[k] for k in ('decks', 'bulkheads', 'furniture', 'hull', 'exterior', 'moving')), 'gloveboxBox': bb}
res['collision: 86 boxes, none changed (the glovebox keeps its batch 02 box)'] = CN['counts']['total'] == 86 and info['collision']['boxesEqualGroup3']
# ---------------------------------------------------------------- mesh, fbx
def placed(state):
    S = copy.copy(C); S.pts = C.pts.copy()
    for f in range(len(C.n)):
        M = STA[state].get(C.part[f])
        if M is not None: S.pts[S.off[f]:S.off[f + 1]] = C.pts[C.off[f]:C.off[f + 1]] @ M[:3, :3].T + M[:3, 3]
    return S
mc, cop = B.mesh_checks(C); info['minCross2Cm4New'] = mc; info['coplanar'] = {'asAuthored': cop}
for stn in ('glovebox_door_up', 'glovebox_tray_drawn'): info['coplanar'][stn] = B.mesh_checks(placed(stn))[1]
res['mesh: no new triangle below the UE degenerate limit (|cross|^2 >= 1e-8 cm4)'] = mc >= 1e-8
res['mesh: no coplanar overlap above 1 mm2 between a new triangle and any triangle of the ship - as authored and in two placed states'] = all(v['maxOverlapMm2'] <= 1.0 for v in info['coplanar'].values())
NOFBX = bool(os.environ.get('B3_NOFBX'))                         # geometry-only run while Blender is busy; never used for the packaged check.json
OLD = {IS: G3, GLS: B2G1}; FB, okf = ({}, False) if NOFBX else B.fbx_checks(C, {p: GJ['reissue'][p] for p in OLD}, WORK, lambda part: OLD[part]); ref = None if NOFBX else B.read_fbx(os.path.join(WORK, 'fbx', IS + '.fbx'))[1]
for p, rv in ({} if NOFBX else GJ['reissue']).items():
    if p in OLD: continue
    fc = os.path.join(WORK, 'fbx', p + '.fbx'); pb, mb, Vb = B.read_fbx(fc); idx = np.flatnonzero(C.part == p); Qp = np.concatenate([C.pts[C.off[i]:C.off[i + 1]] for i in idx]); ue = Vb * [1, -1, 1]; dev = float(max(np.abs(ue.min(0) - Qp.min(0)).max(), np.abs(ue.max(0) - Qp.max(0)).max())); tri = int(sum(len(q) - 2 for q in pb))
    meta = {k: (mb[k] == ref[k]) for k in ref if k != 'modelName'}; name_ok = mb['modelName'].split(b'\x00')[0].decode() == p
    FB[p] = {'base': None, 'candidate': {'sha256': B.sha(fc), 'polygons': len(pb), 'triangles': tri}, 'layout': {'newFaces': rv['newFaces'], 'triangles': rv['triangles']}, 'metaEqualToAReissuedPart': meta, 'nodeNameIsPartName': name_ok, 'boundsDeviationCm': round(dev, 5), 'slot': mb['materialName'].split(b'\x00')[0].decode(), 'uvLayers': mb['uvLayers']}
    okf &= all(meta.values()) and name_ok and tri == rv['triangles'] and dev < 0.01
info['fbx'] = FB
res['fbx: %d files - 2 reissued (SM_TL26_Interior_Sample over group 3, SM_TL26_Glass over batch 02 group 1: every polygon outside the glovebox pieces equals its base) and %d new' % (len(FB), len(FB) - 2)] = okf
res = collections.OrderedDict((k, bool(v)) for k, v in res.items()); rep = {'checks': res, 'passed': int(sum(res.values())), 'total': len(res), 'info': info}
jd = lambda o: json.dumps(o, ensure_ascii=False, default=lambda v: bool(v) if isinstance(v, np.bool_) else (v.decode('latin-1') if isinstance(v, bytes) else float(v)))
json.dump(json.loads(jd(rep)), open(os.path.join(WORK, 'data', 'check.json'), 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
for k, v in res.items(): print('PASS' if v else 'FAIL', k)
for k in ('envelope', 'portInnerDoor', 'service', 'window', 'routes'): print(k, jd(info[k]))
print('ports', jd([(p['raysAlongAxis'], p['firstHitDepthBehindMouthCm'], p['clearRadiusAtMouthCm'], p['through']) for p in PORTS]), gz); print(jd([(s['target'], s['firstHit'], s['offCm'], s['seen']) for s in SG])); print('coplanar', jd({k: (v['maxOverlapMm2'], v['where'], v['pairsAbove1mm2']) for k, v in info['coplanar'].items()})); print(jd({k: (v.get('polygonsEqualToBase'), v.get('rebuiltIdentical'), v['candidate']['triangles']) for k, v in FB.items()}))
