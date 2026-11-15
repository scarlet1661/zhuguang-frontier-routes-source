# ART-FLIGHT-03 candidate-p0, backup (Claude, MAIN528): minimal C03 exterior framing recommendation from the three recorded Route527 exterior
# cameras and the current installed hull envelope. Read-only; no runtime change. The orbit rig (WayfarerCharacter.cpp UpdateOrbit): camera =
# Center + Direction x Distance looking at Center, Center = vessel seat root transform of (0, 0, 100), Distance 3100 (Character.h), FOV 52,
# collision sweep sphere 22 from Center (the vessel itself is ignored). Vessel root at world (0, 0, 98.5) (the cockpit camera and the 3100 cm
# orbit radius both reproduce it, see projection.json). For each view the recorded direction is kept; candidates change ONLY the distance, or ONLY
# the target centre (to the hull envelope centre), or both, and are scored by the projected hull bounds (5 % margin target on every side).
# Usage: python f03_framing.py <out dir>
import sys, os, json, math, hashlib
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
OUT = sys.argv[1]; GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
CT = json.load(open(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-FLIGHT-03-quantum-boundary-main528.json'), encoding='utf-8')); SRC = {os.path.basename(s['path']): s['path'] for s in CT['sources']}
REC = json.loads(open(SRC['phase-108.json'], 'rb').read().decode('utf-16')); SAMPLES = [s for s in REC['presentationMetrics']['samples'] if s['external']]
SHIP = os.path.join(GA, 'ART-SHIP-C03-playable-v1'); W, H, MARGIN = 1920, 1080, 0.05; ROOT = np.array([0, 0, 98.5]); CENTER_LOCAL = np.array([0, 0, 100.0]); D0 = 3100.0
HULLS = [os.path.join(SHIP, 'candidate-p20-exterior-finish', 'fbx', 'SM_C03_Hull.fbx'), os.path.join(SHIP, 'candidate-p18-hull-nozzles-r1', 'fbx', 'SM_C03_Hull.fbx')]
HULL = [p for p in HULLS if os.path.exists(p)][0]
def verts(p):
    doc = K.read(p); g = [n for n in doc['top'] if n.name == 'Objects'][0].one('Geometry'); return K.value(g.one('Vertices').props[0]).reshape(-1, 3) * [1, -1, 1]
V = verts(HULL); lo, hi = V.min(0), V.max(0); HC = (lo + hi) / 2                              # hull envelope (ship cm, UE axes)
Vw = V + ROOT
def pv(s): return {kv.split('=')[0]: float(kv.split('=')[1]) for kv in s.split()}
def project(eye, look, fov):
    f = look - eye; f /= np.linalg.norm(f); Y = math.atan2(f[1], f[0]); P = math.asin(np.clip(f[2], -1, 1))
    right = np.array([-math.sin(Y), math.cos(Y), 0.0]); up = np.array([-math.sin(P) * math.cos(Y), -math.sin(P) * math.sin(Y), math.cos(P)]); foc = (W / 2) / math.tan(math.radians(fov) / 2)
    d = Vw - eye; z = d @ f; x = W / 2 + foc * (d @ right) / z; y = H / 2 - foc * (d @ up) / z
    return np.array([x.min(), y.min(), x.max(), y.max()]), z.min()
def fits(b): return bool(b[0] >= MARGIN * W and b[1] >= MARGIN * H and b[2] <= (1 - MARGIN) * W and b[3] <= (1 - MARGIN) * H)
def crop(b): return {'leftPx': round(float(min(0, b[0])), 1), 'topPx': round(float(min(0, b[1])), 1), 'rightPx': round(float(max(0, b[2] - W)), 1), 'bottomPx': round(float(max(0, b[3] - H)), 1)}
C0 = ROOT + CENTER_LOCAL; C1 = ROOT + np.array([HC[0], HC[1], CENTER_LOCAL[2]])                  # target-centre candidate: hull envelope centre in X / Y, rig height kept
views, need = [], {'distanceOnly': 0.0, 'centreAndDistance': 0.0}
for s in SAMPLES:
    c = pv(s['camera']); eye = np.array([c['X'], c['Y'], c['Z']]); r = pv(s['rotation']); Dm = float(np.linalg.norm(eye - C0)); u = (eye - C0) / Dm
    b0, _ = project(eye, C0, s['fov']); row = {'file': s['file'], 'phase': s['phase'], 'fov': s['fov'], 'recordedDistanceCm': round(Dm, 2), 'recordedDirection': np.round(u, 5).tolist(), 'recordedRotation': s['rotation'],
                                                 'currentBoundsPx': np.round(b0, 1).tolist(), 'currentCropPx': crop(b0), 'currentFits5pct': fits(b0)}
    for key, C in (('distanceOnly', C0), ('centreAndDistance', C1)):
        D = D0
        while D < 16000 and not fits(project(C + u * D, C, s['fov'])[0]): D += 10
        row[key] = {'minDistanceCm': D, 'boundsPx': np.round(project(C + u * D, C, s['fov'])[0], 1).tolist()}; need[key] = max(need[key], D)
    bc, _ = project(C1 + u * D0, C1, s['fov']); row['centreOnly3100'] = {'boundsPx': np.round(bc, 1).tolist(), 'cropPx': crop(bc), 'fits5pct': fits(bc)}
    views.append(row)
rec = {'distanceOnly': need['distanceOnly'], 'centreAndDistance': need['centreAndDistance']}
choice = 'distanceOnly'                                                                      # one parameter, sweep start (centre) unchanged; centre + distance kept as the alternative
ALT = 'centreAndDistance'
final = []
for row, s in zip(views, SAMPLES):
    C = C1 if choice == 'centreAndDistance' else C0; u = np.array(row['recordedDirection']); b, _ = project(C + u * rec[choice], C, s['fov']); final.append({'file': row['file'], 'boundsPx': np.round(b, 1).tolist(), 'fits5pct': fits(b)})
RES = {'schema': 'f03-c03-framing/1', 'hull': {'fbx': os.path.relpath(HULL, GAME).replace(os.sep, '/'), 'sha256': sha(HULL), 'envelopeShipCm': [lo.round(2).tolist(), hi.round(2).tolist()], 'envelopeCentreShipCm': HC.round(2).tolist(), 'lengthCm': round(float(hi[0] - lo[0]), 1)},
       'rig': {'source': 'WayfarerCharacter.cpp UpdateOrbit 103-141; WayfarerCharacter.h 51-53 (Distance 3100, OrbitArm 3100); zoom clamp 2200-16000 (ZoomOrbit 80)', 'centreWorld': C0.tolist(), 'fov': 52, 'vesselRootWorld': ROOT.tolist()},
       'margin': '5 % of the frame on every side', 'views': views, 'minimumDistanceCm': rec,
       'recommendation': {'change': 'C03 only: default orbit distance %d cm instead of 3100 (one value; centre, FOV 52, orbit / drag and the collision sweep start unchanged; the ship reads %.0f %% smaller than now)' % (rec[choice], 100 * (1 - D0 / rec[choice])),
                          'whyNotCentreOnly': 'moving only the target to the hull envelope centre (X %.1f) at 3100 cm still crops one side by up to %.0f px' % (HC[0], max(max(v['centreOnly3100']['cropPx']['rightPx'], -v['centreOnly3100']['cropPx']['leftPx']) for v in views)),
                          'alternative': 'centre to the hull envelope centre (ship X %.1f, Y %.1f, rig Z 100) plus %d cm: the ship stays larger, but it changes two values and moves the collision sweep start into the hull centre' % (HC[0], HC[1], rec[ALT]),
                          'boundsAtTheThreeRecordedDirections': final, 'preserved': ['FOV 52', 'player drag / orbit and zoom (the zoom clamp 2200-16000 still applies)', 'collision sweep from the centre, sphere 22, vessel ignored', 'K01 defaults (per-vessel value)', 'vessel silhouette']},
       'limitations': ['three recorded directions only (one per phase); other orbit directions are not scored', 'hull mesh only (no gear, doors, plumes, lights); flight gear assumed retracted inside the envelope', 'bounds use every hull vertex, so thin parts count fully',
                       'the berth look offset / FOV extra near stations (UpdateOrbit 124-139) is not modelled; the three frames are far from a berth', 'no runtime change; a larger distance also moves the collision sweep end, which may pull in sooner near obstacles']}
ORIG = json.load(open(SRC['originals-for-claude.json'], encoding='utf-8')); qe = [i for i in ORIG['images'] if i['state'] == 'quantum-exterior'][0]; assert sha(qe['path']) == qe['sha256']
a = np.asarray(Image.open(qe['path']).convert('RGB')).astype(int); best = (9999, 0)                 # camera-model check: the navy nose tip in the recorded frame
for y in range(380, 601, 2):
    r = a[y]; m = (r[:, 2] > r[:, 0] + 12) & (r.mean(1) < 90) & (r.mean(1) > 15); xs = np.nonzero(m[150:700])[0]
    for x in xs:
        if m[150 + x:150 + x + 12].all():
            if 150 + x < best[0]: best = (150 + int(x), y)
            break
qv = [v for v in views if v['file'] == 'quantum-exterior.png'][0]
RES['cameraModelCheck'] = {'frame': 'quantum-exterior.png', 'measuredNoseLeftmostPx': list(best), 'projectedHullLeftPx': qv['currentBoundsPx'][0], 'errorPx': round(abs(best[0] - qv['currentBoundsPx'][0]), 1),
                           'meaning': 'the recorded camera + vessel root (0, 0, 98.5) + UE horizontal FOV reproduce the hull position in the frame to a few pixels'}
os.makedirs(OUT, exist_ok=True); json.dump(RES, open(os.path.join(OUT, 'framing.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
print('HULL', RES['hull']); print('NEED', rec, 'choice', choice)
for v in views: print(v['file'], 'D', v['recordedDistanceCm'], 'cur', v['currentBoundsPx'], v['currentCropPx'], 'centreOnly', v['centreOnly3100']['fits5pct'], v['centreOnly3100']['cropPx'], 'dOnly', v['distanceOnly']['minDistanceCm'], 'c+d', v['centreAndDistance']['minDistanceCm'])
print('FINAL', final)
