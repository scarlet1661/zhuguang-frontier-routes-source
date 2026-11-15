# ART-WORLD-07 proposal-p0, backup (Claude, MAIN530): read-only table of the existing greenhouse A / B (opaque, glass, mirrors) three-LOD material
# inheritance and projected detail budget at 720p. Reuses the W02 P1 OBJs (site metres, FBX face order, usemtl = slot) and materials.json; no LOD,
# slot or geometry rewrite. Projected scale = 640 / tan(26 deg) = 1312 px per (metre / metre of distance) for 1280 x 720 at UE horizontal FOV 52.
# Distances: the camera-to-centre distance of each unit in the frames where it is visible (units-visible.json / camera.json).
# Usage: python w07_budget.py <work dir with camera.json and units-visible.json> <out json>
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE)
WORK, OUTF = sys.argv[1], sys.argv[2]; sys.argv = [sys.argv[0], os.path.join(WORK, '_vis_tmp')]
import w07_visibility as V
MAT = json.load(open(os.path.join(V.P1, 'data', 'materials.json'), encoding='utf-8'))['materials']; ASM = {u['unit']: u for u in json.load(open(os.path.join(V.P1, 'data', 'assembly.json'), encoding='utf-8'))['units']}
CAM = json.load(open(os.path.join(WORK, 'camera.json'), encoding='utf-8')); VIS = json.load(open(os.path.join(WORK, 'units-visible.json'), encoding='utf-8'))
PXM = (V.W / 2) / math.tan(math.radians(26))
def obj_slots(p):
    V_, cur, A = [], None, {}
    for l in open(p, encoding='utf-8'):
        if l.startswith('v '): V_.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('usemtl'): cur = l.split()[1]
        elif l.startswith('f '):
            f = [int(x.split('/')[0]) - 1 for x in l.split()[1:]]; P = np.array([V_[i] for i in f])
            a = sum(0.5 * np.linalg.norm(np.cross(P[k] - P[0], P[k + 1] - P[0])) for k in range(1, len(P) - 1)); e = [np.linalg.norm(P[(k + 1) % len(P)] - P[k]) for k in range(len(P))]
            s = A.setdefault(cur, {'areaM2': 0.0, 'faces': 0, 'edges': []}); s['areaM2'] += a; s['faces'] += 1; s['edges'] += e
    return {k: {'areaM2': round(v['areaM2'], 1), 'faces': v['faces'], 'medianEdgeM': round(float(np.median(v['edges'])), 2)} for k, v in A.items()}, np.array(V_)
def dist(eye, centre): return float(np.linalg.norm(np.asarray(centre) - np.asarray(eye)))
FR = {f['id']: f for f in V.KF['frames']}; mb = V.KF['minimumBoomFrames']['meadow']; best = CAM['recommended']
rows = []
for unit in ('GreenhouseA', 'GreenhouseA_Glass', 'GreenhouseA_Mirrors', 'GreenhouseB', 'GreenhouseB_Glass', 'GreenhouseB_Mirrors'):
    u = ASM['SM_W02_Meadow_' + unit]; lods = []
    for L in u['lods']:
        s, Vx = obj_slots(os.path.join(V.P1, *L['obj'].split('/'))); lods.append({'lod': L['lod'], 'triangles': L.get('triangles'), 'slots': s})
    centre = Vx.mean(0) if False else np.mean([np.array(b) for b in (Vx.min(0), Vx.max(0))], 0); size = (Vx.max(0) - Vx.min(0))
    seen = []
    if unit.startswith('GreenhouseA'): seen.append(('named engineering camera (orbit yaw 270, el -20, boom 31 m)', dist(best['eyeSiteM'], centre), best['visiblePixels720p'].get(unit, 0)))
    for fid, f in VIS['frames'].items():
        if unit in f:
            eye = FR[fid]['cameraSiteM'] if fid in FR else (mb['cameraSiteM'] if fid == 'meadow_min_boom' else None)
            if eye is not None: seen.append((fid, dist(eye, centre), f[unit]))
    for name, d, px in seen:
        pass
    slots_same = all(list(l['slots'].keys()) == list(lods[0]['slots'].keys()) for l in lods)
    rows.append({'unit': unit, 'slotsInOrder': u['slots'], 'slotValues': {k: MAT.get(k) for k in u['slots']}, 'sameSlotsAllLods': slots_same, 'sizeM': size.round(1).tolist(),
                 'lods': lods, 'visibleIn': [{'frame': n, 'distanceM': round(d, 1), 'pxPerMetre': round(PXM / d, 2), 'smallestDetailAt2pxM': round(2 * d / PXM, 2), 'visiblePixels720p': px} for n, d, px in seen],
                 'retention': None})
for r in rows:
    if not r['visibleIn']: r['retention'] = 'not visible in any recorded normal frame: no detail budget is spent here until a capture shows it'; continue
    d = min(v['distanceM'] for v in r['visibleIn']); lim = 2 * d / PXM
    keep = {L['lod']: {s: ('kept (median edge %.2f m >= %.2f m)' % (v['medianEdgeM'], lim)) if v['medianEdgeM'] >= lim else ('below 2 px at %.0f m' % d) for s, v in L['slots'].items()} for L in r['lods']}
    r['retention'] = {'nearestRecordedDistanceM': round(d, 1), 'minimumUsefulFeatureM': round(lim, 2), 'perLod': keep,
                      'advice': 'any agricultural cue must read at >= %.1f m feature size (2 px at %.0f m); give it to LOD0-LOD2 alike (slot list is shared), no LOD-only micro detail' % (lim, d)}
json.dump({'scale': 'px per metre = 1312 / distance (1280 x 720, FOV 52 horizontal)', 'rows': rows, 'note': 'historical native frames; read-only; LOD switch distances are engineering-owned and not used'}, open(OUTF, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for r in rows: print(r['unit'], r['sameSlotsAllLods'], r['sizeM'], [(v['frame'][:22], v['distanceM'], v['pxPerMetre'], v['visiblePixels720p']) for v in r['visibleIn']], r['retention'] if isinstance(r['retention'], str) else r['retention']['minimumUsefulFeatureM'])
