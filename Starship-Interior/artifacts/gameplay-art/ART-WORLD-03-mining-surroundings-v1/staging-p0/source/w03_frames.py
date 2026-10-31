# ART-WORLD-03 P0 (Claude): the four CPU keyframes (2 groups x first / third person) and the 2 labelled diagnostic views.
# No native mine_surface approach camera exists (the World / FlightPath evidence covers interplanetary legs only), so every pose is
# synthetic and labelled: the ship sits on the contract polyline of the r3 port snapshot (gate (0, -300, 120) -> above the pad
# (0, 0, 120) -> pad), nose +y (UE +X), level. Cockpit eye at the K-01 windshield (UE ship-local (8.2, 0, 2.0) m; the W02 P0 eye
# (7.25, 0, 1.87) looks into the console bridge at any downward glance), HFOV 76, with a stated downward glance; third person = a route
# chase behind the ship (MAIN263 style, candidate, not the installed default), HFOV 52, ship in the lower half, sight line 9 deg down.
# Usage: python w03_frames.py <source dir> <游戏 root> <work dir>
import sys, os, json, math
SRC, ROOT, WORK = sys.argv[1:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w03_kit as K
K.check_pins(ROOT, ['portSnapshot'])
snap = json.load(open(os.path.join(ROOT, K.PINS['portSnapshot'][0]), encoding='utf-8'))
mine = next(p for p in snap['places'] if p['id'] == 'mine_surface'); poly = mine['automaticDeparturePolylineBlenderM']
assert poly[1] == [0, 0, 120] and poly[2] == [0, -300, 120], poly
EYE = (0.0, 8.2, 2.0)                                      # B frame ship-local (UE ship-local (8.2, 0, 2.0)); windshield 7.99 - 9.08 m


def cockpit(ship, pitch):
    e = [ship[0] + EYE[0], ship[1] + EYE[1], ship[2] + EYE[2]]; p = math.radians(pitch)
    return e, [e[0], e[1] + 100 * math.cos(p), e[2] - 100 * math.sin(p)]


frames = []
for gid, ship, label, pitch, boom in (('A_approach', [0.0, -200.0, 120.0], '进近：合同航线水平段，距坪中心 200 m，高 120 m', 12.0, (40.0, 12.0)),
                                     ('B_landing', [0.0, 0.0, 25.0], '落坪：坪上方垂直下降段，离坪约 25 m', 10.0, (40.0, 12.0))):
    e, t = cockpit(ship, pitch)
    frames.append({'id': gid + '_1st', 'group': gid, 'view': 'first-person (cockpit)', 'label': label, 'shipB': ship, 'yawRad': 0.0, 'cameraB': e, 'targetB': t,
                   'hfovDeg': 76.0, 'glanceDownDeg': pitch, 'note': 'synthetic: windshield eye, nose level, glance %.0f deg down (assumed, 待 Codex 原生复核)' % pitch})
    c = [ship[0], ship[1] - boom[0], ship[2] + boom[1]]; p = math.radians(9.0)
    frames.append({'id': gid + '_3rd', 'group': gid, 'view': 'third-person (route chase)', 'label': label, 'shipB': ship, 'yawRad': 0.0, 'cameraB': c,
                   'targetB': [c[0], c[1] + 100 * math.cos(p), c[2] - 100 * math.sin(p)], 'hfovDeg': 52.0, 'glanceDownDeg': 9.0,
                   'note': 'synthetic: chase %.0f m behind, %.0f m up, sight line 9 deg down along the route (MAIN263 candidate style, not the installed default; 待 Codex)' % boom})
diag = [{'id': 'D1_plan', 'kind': 'orthographic plan', 'centreB': [0.0, 0.0, 0.0], 'orthoWidthM': 1460.0, 'label': '诊断：平面（±730 m）'},
        {'id': 'D2_overview', 'kind': 'perspective', 'cameraB': [-760.0, -980.0, 560.0], 'targetB': [-20.0, 260.0, 0.0], 'hfovDeg': 62.0, 'label': '诊断：西南高空总览'}]
out = {'frame': 'mine_surface AGP005B Blender frame (m)', 'polylineB': poly[:3], 'keyframes': frames, 'diagnostics': diag,
       'source': {'path': K.PINS['portSnapshot'][0], 'sha256': K.PINS['portSnapshot'][1]}, 'aspect': [16, 9]}
os.makedirs(os.path.join(WORK, 'data'), exist_ok=True)
json.dump(out, open(os.path.join(WORK, 'data', 'keyframes.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
for f in frames:
    print(f['id'], 'ship', f['shipB'], 'cam', [round(x, 2) for x in f['cameraB']])
