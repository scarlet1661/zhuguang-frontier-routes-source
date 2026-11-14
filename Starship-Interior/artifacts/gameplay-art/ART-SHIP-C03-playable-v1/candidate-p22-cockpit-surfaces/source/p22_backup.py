# ART-SHIP-C03 MAIN516 backup (Claude): build backup/liner-scope.json from the ray summary (p22_liner_scope.py) and the gap aperture.
# Read-only study: no geometry, texture or render is produced. Usage: python p22_backup.py <liner work dir> <out dir>
import sys, os, json
import numpy as np
WORK, OUT = sys.argv[1], sys.argv[2]
S = json.load(open(os.path.join(WORK, 'out', 'liner-rays-summary.json'), encoding='utf-8')); R = json.load(open(os.path.join(WORK, 'liner-rays.json'), encoding='utf-8'))
AP = {}
for vn, v in R.items():
    E = np.array(v['eye'], float); P = np.array([[r[9], r[10], r[11]] for r in v['rows'] if r[2] == 'Hull' and r[6] == 1 and not (830 <= r[9] <= 1000 and r[11] > 135 and r[5] == 'mat_0000')]); AP[vn] = {'rays': len(P)}
    for X in (935.0, 960.0, 984.0):
        t = (X - E[0]) / (P[:, 0] - E[0]); ok = (t > 0) & (t < 1); Q = E + t[ok, None] * (P[ok] - E)
        AP[vn]['crossingX%d' % X] = {'yCm': [round(float(Q[:, 1].min()), 1), round(float(Q[:, 1].max()), 1)], 'zCmP5P95': np.percentile(Q[:, 2], [5, 95]).round(1).tolist()}
K = lambda vn, c: S['views'][vn]['classes'].get(c, {})
doc = {'schema': 'c03-main516-liner-scope/1', 'task': 'MAIN516 backup: read-only windshield liner / front wall visibility and material boundary study', 'author': 'Claude',
       'inputs': {'geometry': 'installed P17 SM_C03_Interior (19090ea9), P18r1 hull, staging-p0 glass, P8 deck, P16 cooling', 'liner': 'candidate-p5-window-liner (inner_liner + windshield_reveal strips, slot mat_0028, P8 atlas)',
                  'frames': {vn: S['views'][vn]['image'] for vn in S['views']}, 'cameras': {vn: {'eye': S['views'][vn]['eye'], 'target': S['views'][vn]['target'], 'fov': 76} for vn in S['views']},
                  'cameraNote': S['cameraNote'], 'method': S['method']},
       'visible': {vn: S['views'][vn]['classes'] for vn in S['views']},
       'ownership': {'inner_liner / windshield_reveal': 'SM_C03_Interior slot mat_0028, P8 atlas islands (P5 strips); not in the P22 islands',
                     'windowFrame (hull brow / mullion)': 'SM_C03_Hull slot mat_0000, exterior atlas', 'hullInsideUnlined': 'SM_C03_Hull slots mat_0028 / mat_0000 seen from the back (inside of the skin), exterior atlas',
                     'screens': 'SM_C03_Interior slot mat_0003 (shared MI_mat_0003, protected)'},
       'findings': {
           'geometricGap': {'class': 'hullInsideUnlined', 'seatedShare': K('seated', 'hullInsideUnlined').get('share'), 'approachShare': K('approach', 'hullInsideUnlined').get('share'), 'backFaceShare': 1.0,
                            'evidence': 'every ray of the class meets the hull skin from behind; in the game frames those pixels are %.1f x (seated) and %.1f x (approach) brighter than the hull paint they would sample, i.e. the single-sided skin is culled and the hangar outside shows through' % (K('seated', 'hullInsideUnlined')['lightingRatio'], K('approach', 'hullInsideUnlined')['lightingRatio']),
                            'where': 'the nose cavity ahead of the console and below the window sill (seated hits X %s, approach hits X %s); the opening is the slot between the console top (Z 162) and the windshield reveal / liner bottom (Z ~190-195)' % (K('seated', 'hullInsideUnlined')['ueBox'], K('approach', 'hullInsideUnlined')['ueBox']),
                            'aperture': AP, 'knownSince': 'P5 visibility.json counted the same rays as "bare hull inside elsewhere in the nose (not this task)" (2482 rays, 7.7 % at yaw 0)'},
           'lighting': {'classes': ['liner (cockpit)', 'windshieldReveal'], 'evidence': 'liner albedo luminance %.3f / %.3f but game luminance %.3f / %.3f (ratio %.2f / %.2f seated / approach); reveal ratio %.2f / %.2f. The surfaces exist, face the camera and have a normal light-grey albedo: they are dark because little light reaches them. Not fixed by texture; lighting is protected in this task.' % (
                            K('seated', 'liner (cockpit)')['albedoLumaMean'], K('approach', 'liner (cockpit)')['albedoLumaMean'], K('seated', 'liner (cockpit)')['gameLumaMean'], K('approach', 'liner (cockpit)')['gameLumaMean'], K('seated', 'liner (cockpit)')['lightingRatio'], K('approach', 'liner (cockpit)')['lightingRatio'], K('seated', 'windshieldReveal')['lightingRatio'], K('approach', 'windshieldReveal')['lightingRatio'])},
           'textureMonotony': {'evidence': 'liner samples %s / %s distinct 8 px texel bins (seated / approach) and the reveal %s / %s; at the game luminance above (< 0.035) texture variation cannot be seen, so monotony is not the limiting factor.' % (K('seated', 'liner (cockpit)')['distinctTexelBins8px'], K('approach', 'liner (cockpit)')['distinctTexelBins8px'], K('seated', 'windshieldReveal')['distinctTexelBins8px'], K('approach', 'windshieldReveal')['distinctTexelBins8px'])}},
       'proposal': {'one bounded next patch': 'close the nose cavity ahead of the cockpit: one vertical forward closure wall on SM_C03_Interior just in front of the console, from the flight-deck top to the bottom of the windshield reveal / liner strip, across the cockpit width. A sloped strip from the console top alone is NOT enough: the approach rays also pass beside the console ends (|Y| 130-280) and cross X 960-984 down to Z 60-80, because the flight deck ends at X 930 and the cavity below and ahead of it is open.',
                    'boundsUECm': {'x': [933.5, 940.0], 'z': [100.0, 195.0], 'y': 'between the existing liner / hull inner side at that X (about |Y| <= 285); the rays to close cross X 935 at Y -150..272 (approach) and |Y| <= 60 (seated)', 'top': 'at or below the reveal / liner bottom at each Y, so no glass is covered'},
                    'slotAndUV': 'existing Interior slot mat_0028 with a P8 / P22 private-atlas swatch (no new slot, no new texture)', 'estimatedTriangles': 'tens (a sloped strip plus side closures)',
                    'protected': ['three screen planes and their P17 supports (support 0 reaches X 932.6, Z 160-206: the panel starts at X 933)', 'console (P22 surfaces) and seat', 'glass, windshield reveal and liner strips (P5)', 'hull brow / mullion and hull skin', 'the seated sight line through the glass: the panel stays below the reveal bottom at every Y', 'lights / exposure, the pilot camera and ingress'],
                    'expectedGain': 'removes the see-through to the hangar beside and behind the central screen (7.8 % of the seated frame) and the bright area over the console in the approach frame (7.7 %)', 'status': 'proposal only - no mesh built, no render made'},
       'annotatedFrame': 'backup/liner-seated-annotated.png (Detail511 720p seated-after frame with the class overlay; annotation only, not a player image)',
       'flags': {'installed': False, 'unrealVerified': False, 'gpuVerified': False}}
os.makedirs(OUT, exist_ok=True); json.dump(doc, open(os.path.join(OUT, 'liner-scope.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print('BACKUP_OK', json.dumps(AP))
