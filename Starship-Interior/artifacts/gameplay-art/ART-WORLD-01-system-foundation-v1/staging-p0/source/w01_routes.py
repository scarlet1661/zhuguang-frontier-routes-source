# ART-WORLD-01-P0 (Claude): data/routes.json - the current runtime route plan re-implemented read-only from WayfarerStellar.cpp (Plan /
# SegmentClear / Hub: quantum gates, body exclusion = radius + 300 km, 20 km around every location origin, detour through the body hub
# centre + (0, 2.5 R + 1000 km, 0)), for all 20 ordered pairs, cross-checked against Codex's route-preview evidence lengths. Used for
# route drawing, the parent-body clearance test and the shot timeline; it changes nothing in the runtime.
# Usage: python w01_routes.py <source dir> <游戏 root> <work dir>
import sys, os, json, math
import numpy as np
SRC, ROOT, WORK = sys.argv[1:4]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w01_common as C
SNAP = C.snapshot(ROOT)
STELLAR = 'Starship-Unreal-Lab/Plugins/WayfarerRuntime/Source/WayfarerRuntime/Private/WayfarerStellar.cpp'
EVID = 'Starship-Unreal-Lab/Automation/Evidence/FlightVisuals237-20261030/runtime-20261030-113435-73e0f06f/route-preview-verification.json'
EXCL, LOC_KEEP = 300000.0, 20000.0
BODIES = {b['id']: (np.array(b['centerMetres']), b['radiusMetres']) for b in SNAP['bodies']}
LOCS = {l['id']: l for l in SNAP['locations']}


def clear(a, b):
    d = b - a; n = d @ d
    for c, r in BODIES.values():
        t = np.clip((c - a) @ d / n, 0, 1) if n > 0 else 0.0
        if np.linalg.norm(a + d * t - c) < r + EXCL:
            return False
    for l in LOCS.values():
        o = np.array(l['frame']['origin']); t = np.clip((o - a) @ d / n, 0, 1) if n > 0 else 0.0
        if np.linalg.norm(a + d * t - o) < LOC_KEEP:
            return False
    return True


def hub(body):
    c, r = BODIES[body]
    return c + np.array([0.0, r * 2.5 + 1000000.0, 0.0])


routes = []
for o in LOCS:
    for d_ in LOCS:
        if o == d_:
            continue
        A, B = LOCS[o], LOCS[d_]; pts = [np.array(A['quantumGateMetres'])]; via = []
        if not clear(np.array(A['quantumGateMetres']), np.array(B['quantumGateMetres'])):
            if A['bodyId']:
                pts.append(hub(A['bodyId'])); via.append(A['bodyId'] + ' hub')
            if B['bodyId'] and B['bodyId'] != A['bodyId']:
                pts.append(hub(B['bodyId'])); via.append(B['bodyId'] + ' hub')
        pts.append(np.array(B['quantumGateMetres']))
        valid = all(clear(pts[j - 1], pts[j]) for j in range(1, len(pts)))
        L = sum(float(np.linalg.norm(pts[j] - pts[j - 1])) for j in range(1, len(pts)))
        cruise = min(90.0, max(30.0, 30 + 12 * math.log10(1 + L / 2.0e7))) if valid else None
        routes.append({'origin': o, 'destination': d_, 'valid': valid, 'via': via, 'points': [p.tolist() for p in pts], 'fromGate': pts[0].tolist(),
                       'toGate': pts[-1].tolist(), 'lengthMetres': L, 'cruiseSeconds': cruise})
ev_path = os.path.join(ROOT, EVID); ev_cmp = None
if os.path.isfile(ev_path):
    ev = json.load(open(ev_path, encoding='utf-8'))
    q = {(x['data']['origin'], x['data']['destination']): x['data'] for x in ev['examples'] if x['data'].get('valid')}
    diffs = {'%s>%s' % (r['origin'], r['destination']): abs(r['lengthMetres'] - q[(r['origin'], r['destination'])]['quantumMetres'])
             for r in routes if (r['origin'], r['destination']) in q}
    cdiff = max(abs(r['cruiseSeconds'] - q[(r['origin'], r['destination'])]['cruiseSeconds']) for r in routes if (r['origin'], r['destination']) in q)
    ev_cmp = {'path': EVID, 'sha256': C.sha(ev_path), 'routesCompared': len(diffs), 'maxLengthDiffMetres': max(diffs.values()), 'maxCruiseDiffSeconds': cdiff,
              'legsMatch': all(len(r['points']) - 1 == q[(r['origin'], r['destination'])]['quantumLegs'] for r in routes if (r['origin'], r['destination']) in q)}
    print('evidence', ev_cmp, flush=True)
json.dump({'schema': 'world01-routes/1', 'source': {'path': STELLAR, 'sha256': C.sha(os.path.join(ROOT, STELLAR)), 'snapshotPin': SNAP['sourceSnapshot'].get(STELLAR)},
           'rules': {'bodyExclusionMetres': 'radius + %g' % EXCL, 'locationKeepOutMetres': LOC_KEEP, 'hub': 'centre + (0, 2.5 R + 1000 km, 0)',
                     'cruiseSeconds': 'clamp(30 + 12 log10(1 + L / 20000 km), 30, 90) - runtime candidate, not physics'},
           'evidence': ev_cmp, 'routes': routes}, open(os.path.join(WORK, 'data', 'routes.json'), 'w', encoding='utf-8'), indent=1)
for r in routes:
    print('%-13s > %-13s %s %12.1f km %5.1f s %s' % (r['origin'], r['destination'], 'ok' if r['valid'] else 'INVALID', r['lengthMetres'] / 1e3, r['cruiseSeconds'] or 0, r['via']))
