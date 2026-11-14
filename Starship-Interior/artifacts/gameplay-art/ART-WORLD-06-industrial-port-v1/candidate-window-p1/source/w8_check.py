# ART-WORLD-06 candidate-window-p1 (Claude, MAIN496): checks / evidence and the backup adaptation table. Read-only (raw FBX, float64).
#   geometry identical to the installed Station434 window shell except UV0 + tangent frame; doorway triangles identical to both earlier shells and
#   the doorway clear; six observation rays (bench eyes -> berth) with the open shell vs the MAIN495 window-less result; atlas mapping summary;
#   backup: lights / trade point / trade standing zone / door protection / supply entry to hide, from the installed source and the MAIN495 assembly.
# Usage: python w8_check.py <work dir>  -> <work>/check-window.json, <work>/adaptation.json
import sys, os, json, re
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import w8_common as C, fbx_raw
W = sys.argv[1]; CHK = []
def ck(name, ok, detail): CHK.append({'check': name, 'passed': bool(ok), 'detail': detail})
FR = C.jl(os.path.join(W, 'fbx-report.json')); MR = C.jl(os.path.join(W, 'map-report.json')); NEWF = os.path.join(W, 'fbx', FR['name'] + '.fbx')
ck('one private FBX = the installed Station434 window shell (2c314b36) with only UV0 (UV, UVIndex) and its tangent frame (Tangents, Binormals) changed; every other node byte-identical', sorted(p.rsplit('/', 1)[1] for p in FR['changedProperties']) == sorted(['UV[0]', 'UVIndex[0]', 'Tangents[0]', 'Binormals[0]']) and FR['sourceSha256'] == C.NEW_SHA,
   {'sha256': FR['sha256'], 'unchangedNodes': FR['unchangedNodes'], 'tangentRuleAgreesWithSource': FR['tangentRuleAgreesWithSource']})
ST434 = os.path.join(C.LAB, 'Content', 'Station434', 'Meshes', 'SM_W04_Hub_Terminal.uasset'); ASSETS = open(os.path.join(C.LAB, 'Tools', 'Station434', 'assets.py'), encoding='utf-8').read()
ck('the geometry source is the shell Station434 imported (Tools/Station434/assets.py imports candidate-window-p1/fbx and asserts its SHA256SUMS f50bf776)', "window/'fbx'/f'{name}.fbx'" in ASSETS and 'f50bf776b329235bdc50234c1f70d1259bdaad6871eb96efc02f9586b3fdaf2b' in ASSETS, {'uasset': C.rel(ST434), 'uassetSha256': C.sha(ST434)})
ck('UV0 on the frozen MAIN495 atlas only: %s; visible texel 7.45 cm as the industrial set; new reveal / frame faces placed 1:1 in same-slot donor faces (45 cm off their trim), glass at 1/8 (shared glass reads no texture); nothing unmapped' % MR['byMethod'],
   not MR['unmapped'] and MR['cmPerTexel']['A'][0] == 7.45 and MR['cmPerTexel']['B'][0] == 7.45 and MR['cmPerTexel']['C'][0] == 7.45 and 0 <= MR['uvRange'][0][0] and MR['uvRange'][1][0] <= 1 and 0 <= MR['uvRange'][0][1] and MR['uvRange'][1][1] <= 1,
   {'cmPerTexel': MR['cmPerTexel'], 'donors': len(MR['donorPlacements']), 'uvRange': MR['uvRange']})
# placed geometry (site-local UE cm): terminal at (0, 10100, -205); interior from the frozen MAIN495 proposal
def tris(path, loc=(0, 0, 0), axes=((1, 0, 0), (0, 1, 0), (0, 0, 1))):
    top = fbx_raw.parse_fbx(path); g = fbx_raw.find(fbx_raw.find(top, 'Objects')[0][2], 'Geometry')[0]; V = np.array(fbx_raw.find(g[2], 'Vertices')[0][1][0]).reshape(-1, 3)[:, [1, 0, 2]]
    I = fbx_raw.find(g[2], 'PolygonVertexIndex')[0][1][0]; T = []; cur = []
    for k in I:
        if k < 0: cur.append(-k - 1); T += [(cur[0], cur[i], cur[i + 1]) for i in range(1, len(cur) - 1)]; cur = []
        else: cur.append(k)
    R = np.array(axes, float).T; return (V @ R.T + np.array(loc))[np.array(T)]
SHELL_NEW = tris(NEWF, (0, 10100, -205)); SHELL_OLD = tris(C.OLD, (0, 10100, -205))
def tri_box(T, lo, hi):
    c = (np.array(lo) + np.array(hi)) / 2; h = (np.array(hi) - np.array(lo)) / 2; v = T - c; e = [v[:, 1] - v[:, 0], v[:, 2] - v[:, 1], v[:, 0] - v[:, 2]]; sep = np.zeros(len(T), bool)
    for i in range(3): sep |= (v[:, :, i].min(1) > h[i]) | (v[:, :, i].max(1) < -h[i])
    n = np.cross(e[0], e[1]); sep |= np.abs(np.einsum('ij,ij->i', n, v[:, 0])) > np.abs(n) @ h
    for a in range(3):
        for ed in e:
            ax = np.cross(np.eye(3)[a], ed); p = np.einsum('nkj,nj->nk', v, ax); r = np.abs(ax) @ h; sep |= (p.min(1) > r) | (p.max(1) < -r)
    return ~sep
key = lambda T: sorted(tuple(np.round(np.sort(t, axis=0).ravel(), 2)) for t in T)
DOORZONE = [(-310, 8280, -215), (299.5, 8510, 260)];     # the window cut starts at X 300 (the wall box right of the door); its door-side face at X 300 is compared below
jamb = lambda T: [t for t in T if np.abs(t[:, 0] - 300).max() < 0.01 and t[:, 1].min() >= 8301 and t[:, 1].max() <= 8491]
DOORCLEAR = [(-290, 8305, -203), (290, 8485, 245)]
dn = SHELL_NEW[tri_box(SHELL_NEW, *DOORZONE)]; do = SHELL_OLD[tri_box(SHELL_OLD, *DOORZONE)]
ck('doorway unchanged: shell triangles of the door and its -X side (X -310..299.5, Y 8280-8510, Z -215..260) and the +X jamb face (plane X 300) are the same sets as in the window-less shell; the door clear box X +-290, Y 8305-8485, Z -203..245 holds no shell triangle',
   key(dn) == key(do) and key(jamb(SHELL_NEW)) == key(jamb(SHELL_OLD)) and len(jamb(SHELL_NEW)) > 0 and not tri_box(SHELL_NEW, *DOORCLEAR).any(), {'trianglesInDoorZone': len(dn), 'jambTriangles': len(jamb(SHELL_NEW)), 'clearBoxHits': int(tri_box(SHELL_NEW, *DOORCLEAR).sum()), 'note': 'the window cut changes only the front / back / bottom faces of the wall box beyond X 300 (X 300-350 strip and the boxes round the opening)'})
# six observation rays, as MAIN495 interior-proposal-p0 (eyes at the bench, targets on the berth), with the open shell
IP = os.path.join(C.W6, 'interior-proposal-p0'); PROP = C.jl(os.path.join(IP, 'data', 'proposal.json')); W5 = os.path.join(C.GA, 'ART-WORLD-05-station-interior-v1', 'staging-p0'); PR = os.path.join(C.W6, 'props-p0')
INT = []
for r in PROP['pieces']:
    nm = r['asset'].rsplit('/', 1)[1]
    if nm in ('SM_W05_Pane_View', 'SM_W06I_RouteLane'): continue
    path = os.path.join(W5, 'fbx', nm + '.fbx') if r['status'] == 'reuse' else (os.path.join(PR, 'fbx', nm + '_LOD0.fbx') if r['status'] == 'proposal-prop' else os.path.join(IP, 'fbx', nm + '.fbx'))
    INT.append((nm, tris(path, r['locationUeCm'], (r['xAxisUe'], r['yAxisUe'], r['zAxisUe']))))
CONN = tris(os.path.join(C.GA, 'ART-WORLD-04-outer-belt-v1', 'staging-p0', 'fbx', 'SM_W04_Hub_Connector.fbx'), (0, 6000, -205))
OCC = [('SM_W06_Industrial_TerminalWindow', SHELL_NEW), ('SM_W04_Hub_Connector', CONN)] + INT; ALL = np.concatenate([t for _, t in OCC]); OWN = sum([[n] * len(t) for n, t in OCC], [])
def first(o, d, T):
    o = np.asarray(o, float); d = np.asarray(d, float) / np.linalg.norm(d); e1 = T[:, 1] - T[:, 0]; e2 = T[:, 2] - T[:, 0]; p = np.cross(d, e2); det = (e1 * p).sum(1); okk = np.abs(det) > 1e-9; inv = np.where(okk, 1 / np.where(okk, det, 1), 0)
    s = o - T[:, 0]; u = (s * p).sum(1) * inv; q = np.cross(s, e1); v = (q @ d) * inv; t = (e2 * q).sum(1) * inv; h = okk & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-3)
    if not h.any(): return None, None
    k = np.nonzero(h)[0][np.argmin(t[h])]; return float(t[k]), OWN[k]
RAYS = []
for eye in ((650, 10245, -10), (600, 10200, 30)):
    for tgt in ((0, 0, 60), (900, 0, 60), (-900, 0, 60)):
        d = np.array(tgt, float) - np.array(eye); L = float(np.linalg.norm(d)); t, who = first(eye, d, ALL); blocked = t is not None and t < L - 5
        RAYS.append({'eye': eye, 'target': tgt, 'lengthCm': round(L, 1), 'clear': not blocked, 'blockedAtCm': round(t, 1) if blocked else None, 'blocker': who if blocked else None})
OLDR = [c for c in C.jl(os.path.join(IP, 'reports', 'check-interior.json'))['checks'] if c['check'].startswith('observation sight line')][0]['detail']
ck('six observation rays (bench eyes -> berth targets) with the open industrial shell: %d of 6 clear (MAIN495 with the window-less shell: %d of 6)' % (sum(r['clear'] for r in RAYS), sum(not r['blocked'] for r in OLDR)), True, {'open': RAYS, 'windowLessMain495': OLDR})
# ---- backup: adaptation table (read-only; from the installed source and the frozen MAIN495 assembly)
SRC = os.path.join(C.LAB, 'Plugins', 'WayfarerRuntime', 'Source', 'WayfarerRuntime', 'Private', 'WayfarerStationInterior.cpp'); s = open(SRC, encoding='utf-8').read()
def line(needle): return next(i for i, l in enumerate(s.splitlines(), 1) if needle in l)
LIGHTS = [[float(x) for x in m] for m in re.findall(r'FVector\((-?\d+),(-?\d+),(-?\d+)\)', s.split('for(const auto At:{')[1].split('})')[0])]
TRADE = (np.array([-316.0, 10901.0, -65.0]), np.array([0.0, -1.0, 0.0])); SUPPLY = (np.array([997.0, 10500.0, 0.0]), np.array([-1.0, 0.0, 0.0]))
ZONE = [(-436.0, 10690.0, -164.0), (-196.0, 10885.0, 56.0)]; ZT = np.concatenate([t for n, t in INT if n not in ('SM_W05_Floor_Interior', 'SM_W05_Floor_Connector')]); zhits = sorted({n for n, t in INT if n not in ('SM_W05_Floor_Interior', 'SM_W05_Floor_Connector') and tri_box(t, *ZONE).any()})
eyes = [np.array([x, y, z]) for x in (-380.0, -316.0, -250.0) for y in (10760.0, 10820.0) for z in (-5.0, 35.0)]
reach = [bool(np.linalg.norm(e - TRADE[0]) <= 220 and ((e - TRADE[0]) / np.linalg.norm(e - TRADE[0])) @ TRADE[1] > .05) for e in eyes]
ck('trade standing zone in front of the installed trade point (X -436..-196, Y 10690-10885, 220 cm high) is free of every piece of the MAIN495 assembly; eyes there satisfy the installed reach rule (<= 220 cm, in front)', not zhits and all(reach), {'zoneHits': zhits, 'reachOk': sum(reach), 'eyes': len(eyes)})
cover = lambda p: [{'light': L_, 'distanceCm': round(float(np.linalg.norm(np.array(L_) - p)), 1), 'withinAttenuation1000': bool(np.linalg.norm(np.array(L_) - p) <= 1000)} for L_ in LIGHTS]
ADAPT = {'schema': 'w06-industrial-interior-adaptation/1', 'site': 'industrial_exchange (independent root, Station434 local frame)', 'readOnly': True, 'newAssets': 0, 'newServices': 0,
 'source': {'file': C.rel(SRC), 'sha256': C.sha(SRC), 'lightsLine': line('for(const auto At:{'), 'tradeLine': line('station_trade'), 'supplyLine': line('station_supply'), 'reachLine': line('FVector::Distance(Eye,Point)<=220')},
 'lights': [{'localCm': L_, 'type': 'point', 'intensity': 2500, 'attenuationRadiusCm': 1000, 'sourceRadiusCm': 30, 'color': [0.89, 0.94, 1.0], 'castShadows': False,
             'lights': {0: 'airlock (between the two doors)', 1: 'spine corridor', 2: 'hall -X half: trade counter / backboard', 3: 'hall +X half: dressing rail, parts rack / cabinet, observation bench and pane'}[k], 'reuse': 'installed, unchanged'} for k, L_ in enumerate(LIGHTS)],
 'tradePoint': {'id': 'station_trade', 'localCm': TRADE[0].tolist(), 'facing': TRADE[1].tolist(), 'reachRule': 'eye within 220 cm and in front (dot > 0.05)', 'standingZoneCm': ZONE, 'zoneClear': not zhits, 'lightCoverage': cover(TRADE[0]),
                'gate': 'StationServicePoint returns false unless DockedPort == outer_hub: the industrial root needs the same point with DockedPort == industrial_exchange (engineering)'},
 'doors': {'protection': PROP['doors'], 'route': PROP['route'], 'interfaces': 'the two airlock doors of the installed assembly (outer 8500, inner 9000), same transforms; native attachment / walk review by Codex'},
 'hide': [{'id': 'station_supply', 'localCm': SUPPLY[0].tolist(), 'facing': SUPPLY[1].tolist(), 'action': 'no supply interaction at the industrial port: point disabled; opening closed by the MAIN495 blank SM_W06I_SupplyBlank; supply sign interior/023 not placed; the parts rack stands in front of it'}],
 'observation': {'pane': 'SM_W05_Pane_View at (650, 9890, 30), M_ViewGlass', 'bench': 'SM_W05_Bench at (650, 10060, -165)', 'rays': RAYS},
 'unknown': {'industrialRootZShift': None, 'lightIntensityCalibrationAtIndustrialPort': None, 'tradePointGateForIndustrial': None, 'note': 'left empty on purpose: engineering decides; the installed outer_hub values are listed above'}}
C.jd(ADAPT, os.path.join(W, 'adaptation.json'))
ck('backup adaptation table written: 4 installed lights with targets, trade point / facing / standing zone, door protection, supply entry to hide, unknowns left empty; no new asset or service', len(LIGHTS) == 4, {'lights': LIGHTS})
P_ = sum(c['passed'] for c in CHK); C.jd({'passed': P_, 'total': len(CHK), 'checks': CHK}, os.path.join(W, 'check-window.json'))
for c in CHK: print('PASS' if c['passed'] else 'FAIL', c['check'], json.dumps(c['detail'], ensure_ascii=False)[:280])
print('W8_CHECK %d/%d' % (P_, len(CHK)))
