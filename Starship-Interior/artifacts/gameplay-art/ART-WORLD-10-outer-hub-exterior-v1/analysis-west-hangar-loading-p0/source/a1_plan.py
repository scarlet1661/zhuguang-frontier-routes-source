# MAIN651 北辰 west neighbour hangar: in-hangar loading plan (plan analysis only, nothing modelled).
# Inputs (read only): P0 layout.json (hangar walls / bridge), P1 a3_gallery.py facts (door panel y 63-67), P1 ship-fit-r1.json, Hangar646/operations.json,
# C03 bindings.json (hull outline via candidate-yard-markings-p0 c03-footprint.json, cargo tracks, airlock marker), SourceData/runtime-cargo-bindings.json
# (rover chassis + payload bounds), WayfarerCargo.cpp (K01 default rig path).  Site UE metres: x = docked-ship forward (+x = back wall), +y = north wall.
# One shared hand-over zone in the SE corner (beside both noses, outside both entry sweeps); per ship a loaded trip, an empty return and a crew walk
# from the short bridge; every pose sampled every 5 cm against walls, hull, mechanisms and the other pallets.  Usage: python a1_plan.py <out dir>
import os, sys, json, math, hashlib
import numpy as np
OUT = sys.argv[1]; os.makedirs(OUT, exist_ok=True)
GAME = r'C:\Users\A\Documents\ChatGPT\游戏'; GA = os.path.join(GAME, 'Starship-Interior', 'artifacts', 'gameplay-art'); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8'))
SRC = {'p0Layout': os.path.join(GA, 'ART-WORLD-10-outer-hub-exterior-v1', 'candidate-neighbour-hangar-p0', 'data', 'layout.json'),
       'p1ShipFit': os.path.join(GA, 'ART-WORLD-10-outer-hub-exterior-v1', 'candidate-neighbour-hangar-berthside-p1', 'data', 'ship-fit-r1.json'),
       'p1Gallery': os.path.join(GA, 'ART-WORLD-10-outer-hub-exterior-v1', 'candidate-neighbour-hangar-berthside-p1', 'data', 'gallery.json'),
       'operations': os.path.join(LAB, 'Automation', 'Evidence', 'Hangar646', 'operations.json'),
       'c03Footprint': os.path.join(GA, 'ART-LAYOUT-634-port-berths', 'candidate-yard-markings-p0', 'data', 'c03-footprint.json'),
       'c03Bindings': os.path.join(LAB, 'Content', 'Vessels', 'C03', 'bindings.json'),
       'cargoBindings': os.path.join(LAB, 'SourceData', 'runtime-cargo-bindings.json'),
       'cargoCpp': os.path.join(LAB, 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private', 'WayfarerCargo.cpp')}
L0, FIT, OPS, FP, CB, RB = jl(SRC['p0Layout']), jl(SRC['p1ShipFit']), jl(SRC['operations']), jl(SRC['c03Footprint']), jl(SRC['c03Bindings']), jl(SRC['cargoBindings'])
CPP = open(SRC['cargoCpp'], encoding='utf-8').read()
assert 'FVector3f(28,-1.635f,0),FVector3f(6.44f,-1.635f,0),FVector3f(6.44f,0,0)' in CPP and 'Receive(25.5f+2*(Slot/2),-1.635f,Slot%2==0?1.85f:-1.85f)' in CPP
# ---------------------------------------------------------------- hangar (P0 candidate, not installed)
XI0, XI1, YI0, YI1 = L0['dimensions']['inner']; assert (XI0, XI1, YI0, YI1) == (-149.0, -112.0, 50.0, 70.0)
PANEL_X = XI1 - 0.05                                   # light inner panel on the back wall, proud 5 cm, y 51..69, z deck+1..+9 (above the loaded-rover top)
DOOR_Y = (63.0, 67.0)                                  # MAIN646 door panel (outside face of the back wall); the P0 wall itself is solid there
BRIDGE = (-111.0, -104.0, 62.3, 67.7)                  # clear deck between the parapets
def rect(x0, x1, y0, y1): return np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], float)
WALLS = {'南墙 y 50': rect(-149.0, -111.0, 49.0, 50.0), '北墙 y 70': rect(-149.0, -111.0, 70.0, 71.0),
         '后墙内饰板 x −112.05（门南段）': rect(PANEL_X, -111.0, 50.0, DOOR_Y[0]), '后墙内饰板 x −112.05（门北段）': rect(PANEL_X, -111.0, DOOR_Y[1], 70.0)}
WALL_DOOR = {'后墙 x −112（门洞段，P0 为实墙）': rect(PANEL_X, -111.0, DOOR_Y[0], DOOR_Y[1])}
# ---------------------------------------------------------------- rover / payload (runtime-cargo-bindings.json, UE cm in the rover frame: X = ship forward, Y = right)
def gb(prefix):
    ms = [m for m in RB['models'] if m['sourcePath'].startswith(prefix)]; lo = np.min([m['boundsMin'] for m in ms], 0); hi = np.max([m['boundsMax'] for m in ms], 0); return lo / 100.0, hi / 100.0
RLO, RHI = gb('CargoRover/PoweredChassis'); RHX, RHY = float(RHI[0]), float(RHI[1]); assert abs(RLO[0] + RHX) < 1e-6 and abs(RLO[1] + RHY) < 1e-6      # 0.6225 x 0.74
PLO, PHI = gb('PayloadPrototypes/supplies_4_secured'); PHX, PHY, PH = float(PHI[0]), float(PHI[1]), float(PHI[2] - PLO[2])                        # 0.54 x 0.59, 1.324 tall
FLO, FHI = gb('CargoRover/ForkCarriage'); LOAD_TOP = float(FHI[2]) + PH                                                                            # ~1.46 m
CREW_R = 0.32
# ---------------------------------------------------------------- ships (parked poses from P0 ship-fit.json / operations.json, yaw 0, nose +x)
C03O = np.array([-126.0, 60.0]); K01O = np.array([-124.678, 60.0])
c03_hull = np.array(FP['parkedHullOutlineSiteM']) + C03O
c03_parts = {k: np.array(v['outline']) + C03O for k, v in FP['loadingPartsSiteM'].items()}
kb = FIT['K01 红隼']['geometry']['boardingFullOpenShipLocalM']; ks = OPS['k01']['boarding']['sampledShipLocalM']
K01_HULL = rect(-137.108, -114.0, 53.58, 66.42)                                         # SURFACE_HULL bounds (no outline on disk): conservative
K01_BOARD = rect(K01O[0] + min(kb[0][0], ks[0][0]), K01O[0] + max(kb[1][0], ks[1][0]), K01O[1] + min(kb[0][1], ks[0][1]), K01O[1] + max(kb[1][1], ks[1][1]))
mk = CB['scene']['markers']; C03_AIR = C03O + np.array(mk['airlock_outside']['position'][:2]) / 100.0          # crew point at the stair foot
C03_LIFT_G = C03O + np.array(mk['cargo_lift_ground']['position'][:2]) / 100.0                                   # (-133.6, 54.0)
K01_RAMP = K01O + np.array([0.0, 6.44])                                                                          # rover ground point of the boarding lift (P1)
K01_CREW = np.array([K01O[0], K01_BOARD[2, 1] + 0.35])
old_c03_recv = [C03O + np.array(r['keys'][0]['roverCm'][:2]) / 100.0 for r in CB['routes']['routes']]
old_c03_park = C03O + np.array([k for k in CB['routes']['routes'][0]['keys'] if k['time'] == 0][0]['roverCm'][:2]) / 100.0
old_k01_recv = [K01O + np.array([(1.85 if s % 2 == 0 else -1.85), 25.5 + 2 * (s // 2)]) for s in range(5)]; old_k01_park = K01O + np.array([0.0, 28.0])
# ---------------------------------------------------------------- the shared hand-over zone (SE corner, south of both hulls, east of the C03 lift)
M_W, M_P = 0.30, 0.17                                                                   # wall margin, rover-to-pallet margin; the rest goes to the K01 hull
ROW_Y = YI0 + M_W + RHY; LANE_Y = ROW_Y + PHY + M_P + RHY
assert K01_HULL[0, 1] - (LANE_Y + RHY) > 0.29
PITCH = 1.40; SLOT_X = [-115.4 - PITCH * k for k in range(5)]
NOSE_X = round((-114.0 + PANEL_X) / 2, 3)                                               # centre of the 1.95 m strip between the K01 nose box and the back-wall panel
NORTH_Y = 68.6; C03_LANE_Y = 51.6; JOG_X = -123.0
C03_PARK = np.array([C03_LIFT_G[0], C03_LANE_Y]); K01_PARK = np.array([K01O[0], NORTH_Y])
ZONE = rect(SLOT_X[-1] - RHX - 0.2, SLOT_X[0] + RHX + 0.2, YI0, LANE_Y + RHY)
def c03_go(s): x = SLOT_X[s]; return [(x, ROW_Y), (x, LANE_Y), (JOG_X, LANE_Y), (JOG_X, C03_LANE_Y), tuple(C03_PARK), tuple(C03_LIFT_G)]
def k01_go(s): x = SLOT_X[s]; return [(x, ROW_Y), (x, LANE_Y), (NOSE_X, LANE_Y), (NOSE_X, NORTH_Y), tuple(K01_PARK), tuple(K01_RAMP)]
CREW_START = (-106.0, 65.0)
def crew(goal): return [CREW_START, (XI1 + 0.0, 65.0), (-113.0, 65.0), (-113.0, 68.8), (goal[0], 68.8), tuple(goal)]
# ---------------------------------------------------------------- polygon clearance
def seg_d(p, a, b):
    ab = b - a; t = np.clip(np.dot(p - a, ab) / max(np.dot(ab, ab), 1e-12), 0, 1); return float(np.linalg.norm(p - (a + t * ab)))
def inside(p, P):
    c = False; n = len(P)
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < (b[0] - a[0]) * (p[1] - a[1]) / (b[1] - a[1]) + a[0]: c = not c
    return c
def cross(a, b, c, d):
    o = lambda p, q, r: np.sign((q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0]))
    return o(a, b, c) * o(a, b, d) < 0 and o(c, d, a) * o(c, d, b) < 0
def pdist(A, B):
    if any(inside(p, B) for p in A) or any(inside(p, A) for p in B): return 0.0
    for i in range(len(A)):
        for j in range(len(B)):
            if cross(A[i], A[(i + 1) % len(A)], B[j], B[(j + 1) % len(B)]): return 0.0
    return min(min(seg_d(p, B[j], B[(j + 1) % len(B)]) for p in A for j in range(len(B))), min(seg_d(p, A[j], A[(j + 1) % len(A)]) for p in B for j in range(len(A))))
def cdist(c, B):                                                                         # capsule (circle) centre to polygon, minus radius
    if inside(c, B): return -CREW_R
    return min(seg_d(c, B[j], B[(j + 1) % len(B)]) for j in range(len(B))) - CREW_R
def sample(path, step=0.05):
    P = [np.array(p, float) for p in path]; out = []
    for k in range(len(P) - 1):
        n = max(1, int(math.ceil(np.linalg.norm(P[k + 1] - P[k]) / step)))
        out += [(k, P[k] + (P[k + 1] - P[k]) * t / n) for t in range(n + (k == len(P) - 2))]
    return out
rbox = lambda c: rect(c[0] - RHX, c[0] + RHX, c[1] - RHY, c[1] + RHY)
pbox = lambda x: rect(x - PHX, x + PHX, ROW_Y - PHY, ROW_Y + PHY)
def check(path, obst, kind, skip_last=(), skip_first=()):
    best = {}; per = []
    for k, c in sample(path):
        seg_best = (1e9, None)
        for name, P in obst.items():
            if (k == len(path) - 2 and name in skip_last) or (k == 0 and name in skip_first): continue
            d = pdist(rbox(c), P) if kind == 'rover' else cdist(c, P)
            if d < seg_best[0]: seg_best = (d, name)
            if d < best.get(name, (1e9,))[0]: best[name] = (d, [round(float(c[0]), 2), round(float(c[1]), 2)])
        per.append((k, seg_best))
    segs = []
    for k in range(len(path) - 1):
        v = [s for kk, s in per if kk == k]; m = min(v, key=lambda s: s[0]); segs.append({'from': [round(path[k][0], 3), round(path[k][1], 3)], 'to': [round(path[k + 1][0], 3), round(path[k + 1][1], 3)], 'lengthM': round(math.dist(path[k], path[k + 1]), 2), 'minClearM': round(m[0], 2), 'limitedBy': m[1]})
    mn = min(best.items(), key=lambda kv: kv[1][0])
    return {'path': [[round(p[0], 3), round(p[1], 3)] for p in path], 'lengthM': round(sum(math.dist(path[k], path[k + 1]) for k in range(len(path) - 1)), 1), 'minClearM': round(mn[1][0], 2), 'limitedBy': mn[0], 'at': mn[1][1], 'segments': segs,
            'perObject': {n: round(v[0], 2) for n, v in sorted(best.items(), key=lambda kv: kv[1][0])}}
def pallets(except_slot, n): return {'货位 %d 货盘' % j: pbox(SLOT_X[j]) for j in range(n) if j != except_slot}
C03_OBS = dict(WALLS, **WALL_DOOR, **{'雪鸮船壳（实测轮廓）': c03_hull}, **{'雪鸮 ' + k.replace('SM_C03_', ''): v for k, v in c03_parts.items() if not k.startswith('SM_C03_CargoDoor')})
K01_OBS = dict(WALLS, **WALL_DOOR, **{'红隼船壳（SURFACE_HULL 包围盒）': K01_HULL, '红隼登船机构（全开）': K01_BOARD})
LIFT = [k for k in C03_OBS if 'CargoLift' in k] + ['雪鸮船壳（实测轮廓）']            # last leg = onto the lift platform (inside the hull outline by design)
R = {'C03': {'loaded': [], 'empty': []}, 'K01': {'loaded': [], 'empty': []}}
for s in range(4):
    g = c03_go(s); o = dict(C03_OBS, **pallets(s, 4)); R['C03']['loaded'].append(check(g, o, 'rover', skip_last=LIFT)); R['C03']['empty'].append(check(g[::-1], o, 'rover', skip_first=LIFT))
K01_ENTRY = ['红隼登船机构（全开）', '红隼船壳（SURFACE_HULL 包围盒）']                 # last leg = the default rig's own P0 -> P1 entry onto the boarding lift
for s in range(5):
    g = k01_go(s); o = dict(K01_OBS, **pallets(s, 5)); R['K01']['loaded'].append(check(g, o, 'rover', skip_last=K01_ENTRY)); R['K01']['empty'].append(check(g[::-1], o, 'rover', skip_first=K01_ENTRY))
crew_obs_c = dict(WALLS, **{'雪鸮船壳（实测轮廓）': c03_hull}, **{'雪鸮 ' + k.replace('SM_C03_', ''): v for k, v in c03_parts.items() if 'Stair' in k}, **pallets(-1, 4))
crew_obs_k = dict(WALLS, **{'红隼船壳（SURFACE_HULL 包围盒）': K01_HULL, '红隼登船机构（全开）': K01_BOARD}, **pallets(-1, 5))
CREW = {'C03': check(crew(C03_AIR), crew_obs_c, 'crew', skip_last=['雪鸮 AirlockStair_Lower', '雪鸮 AirlockStair']), 'K01': check(crew(K01_CREW), crew_obs_k, 'crew', skip_last=['红隼登船机构（全开）'])}
# ---------------------------------------------------------------- poses: receive points, parks, interfaces
def pose(c, obst): d = {n: round(pdist(rbox(c), P), 2) for n, P in obst.items()}; n = min(d, key=d.get); return {'minClearM': d[n], 'limitedBy': n}
c03_local = lambda p: [round((p[0] - C03O[0]) * 100, 1), round((p[1] - C03O[1]) * 100, 1)]
k01_unity = lambda p: [round(p[1] - K01O[1], 3), -1.635, round(p[0] - K01O[0], 3)]
POINTS = []
for s in range(4): p = (SLOT_X[s], ROW_Y); POINTS.append(dict(ship='雪鸮 C03', what='新收货点 %d' % s, siteM=[round(p[0], 3), round(p[1], 3)], shipLocalCm=c03_local(p), **pose(p, dict(C03_OBS, **pallets(s, 4))), old=[round(float(v), 2) for v in old_c03_recv[s]]))
p = tuple(C03_PARK); POINTS.append(dict(ship='雪鸮 C03', what='搬运车待命点（t = 0，翻板展开前）', siteM=[round(p[0], 3), round(p[1], 3)], shipLocalCm=c03_local(p), **pose(p, C03_OBS), old=[round(float(v), 2) for v in old_c03_park]))
for s in range(5): p = (SLOT_X[s], ROW_Y); POINTS.append(dict(ship='红隼 K01', what='新收货点 %d' % s, siteM=[round(p[0], 3), round(p[1], 3)], unityShipM=k01_unity(p), **pose(p, dict(K01_OBS, **pallets(s, 5))), old=[round(float(v), 2) for v in old_k01_recv[s]]))
p = tuple(K01_PARK); POINTS.append(dict(ship='红隼 K01', what='搬运车归位点', siteM=[round(p[0], 3), round(p[1], 3)], unityShipM=k01_unity(p), **pose(p, K01_OBS), old=[round(float(v), 2) for v in old_k01_park]))
lift_plat = c03_parts['SM_C03_CargoLift_Platform']; on_lift = rbox(C03_LIFT_G)
IFACE = {'C03 货梯平台': {'platformSiteM': [float(lift_plat[:, 0].min()), float(lift_plat[:, 0].max()), float(lift_plat[:, 1].min()), float(lift_plat[:, 1].max())], 'roverSpareEachSideXM': round(float((lift_plat[:, 0].max() - lift_plat[:, 0].min()) / 2 - RHX), 2), 'roverSpareEachSideYM': round(float((lift_plat[:, 1].max() - lift_plat[:, 1].min()) / 2 - RHY), 2)},
         'K01 登船机构': {'roverGroundPointSiteM': [round(float(K01_RAMP[0]), 3), round(float(K01_RAMP[1]), 3)], 'entersAlong': '-y (as the default rig P0 -> P1)', 'boardingBoxSiteM': [round(float(K01_BOARD[0, 0]), 3), round(float(K01_BOARD[1, 0]), 3), round(float(K01_BOARD[0, 1]), 3), round(float(K01_BOARD[2, 1]), 3)]}}
def worst(lst): w = min(lst, key=lambda r: r['minClearM']); return {'minClearM': w['minClearM'], 'limitedBy': w['limitedBy'], 'at': w['at']}
RES = {'task': 'MAIN651 北辰西邻库库内装卸平面（平面分析，不改模型 / 碰撞 / 停泊 / 运营）', 'verdict': 'shared hand-over zone fits inside the hangar for both ships (time-shared: only one ship fits the hangar at a time)',
       'conditions': ['back wall x -112 is solid in the P0 candidate: the MAIN646 door panel (y 63-67) must become a real 4 x 4 m opening for crew and cargo from the short bridge',
                      'K01 uses the default hard-coded rig (park right 28 m, receive right 25.5-29.5 m): the new points need a K01 custom cargo track like C03',
                      'C03 bindings routes: receive keys and the t = 0 key move to the new points (ship-local cm in the table)'],
       'rover': {'chassisM': [round(2 * RHX, 3), round(2 * RHY, 3)], 'note': 'body never yaws (PoseRover sets position + tilt only; wheels steer) -> corner sweep = the box itself', 'payloadM': [round(2 * PHX, 2), round(2 * PHY, 2), round(PH, 2)], 'loadedTopAboveFloorM': round(LOAD_TOP, 2)},
       'zone': {'siteM': [round(float(ZONE[0, 0]), 2), round(float(ZONE[1, 0]), 2), round(float(ZONE[0, 1]), 2), round(float(ZONE[2, 1]), 2)], 'rowY': round(ROW_Y, 3), 'laneY': round(LANE_Y, 3), 'slotX': SLOT_X, 'pitchM': PITCH, 'margins': {'wall': M_W, 'roverToPallet': M_P}},
       'points': POINTS, 'interfaces': IFACE,
       'routes': {'C03': {'loadedWorst': worst(R['C03']['loaded']), 'emptyWorst': worst(R['C03']['empty']), 'loaded': R['C03']['loaded'], 'empty': R['C03']['empty']}, 'K01': {'loadedWorst': worst(R['K01']['loaded']), 'emptyWorst': worst(R['K01']['empty']), 'loaded': R['K01']['loaded'], 'empty': R['K01']['empty']}},
       'crew': CREW, 'entrySweepClearM': {'zoneToK01HullBox': round(float(K01_HULL[0, 1] - ZONE[2, 1]), 2), 'palletsToK01HullBox': round(float(K01_HULL[0, 1] - (ROW_Y + PHY)), 2)},
       'missing': ['K01 hull outline (only SURFACE_HULL bounds on disk: box used, real nose likely narrower)', 'motion sweeps of the C03 lift flap and the K01 boarding mechanism (end states only)',
                   'rover speed / required running clearance (no rule on disk: geometric margins only)', 'payload sitting height on the forks (top estimated from fork carriage + 4-unit payload)',
                   'station-side delivery of pallets to the zone (not modelled)', 'real door opening in the back wall (P0 has a solid wall + door panel)'],
       'sources': {k: {'path': os.path.relpath(v, GAME).replace(os.sep, '/'), 'sha256': sha(v)} for k, v in SRC.items()},
       'geometry': {'hangarInner': [XI0, XI1, YI0, YI1], 'panelX': PANEL_X, 'doorY': DOOR_Y, 'bridge': BRIDGE, 'c03Origin': C03O.tolist(), 'k01Origin': K01O.tolist(), 'k01HullBox': K01_HULL.tolist(), 'k01BoardBox': K01_BOARD.tolist(), 'c03Air': C03_AIR.tolist(), 'k01Crew': K01_CREW.tolist(), 'c03LiftGround': C03_LIFT_G.tolist(), 'k01Ramp': K01_RAMP.tolist()}}
json.dump(RES, open(os.path.join(OUT, 'loading-plan.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
np.savez(os.path.join(OUT, 'geom.npz'), c03_hull=c03_hull, **{'c03p_' + k: v for k, v in c03_parts.items()})
print(json.dumps({'rover': RES['rover'], 'zone': RES['zone'], 'C03': [RES['routes']['C03']['loadedWorst'], RES['routes']['C03']['emptyWorst']], 'K01': [RES['routes']['K01']['loadedWorst'], RES['routes']['K01']['emptyWorst']],
                  'crew': {k: (v['minClearM'], v['limitedBy'], v['lengthM']) for k, v in CREW.items()}, 'points': [(p['what'], p['siteM'], p['minClearM'], p['limitedBy']) for p in POINTS], 'iface': IFACE}, ensure_ascii=False, indent=0))
