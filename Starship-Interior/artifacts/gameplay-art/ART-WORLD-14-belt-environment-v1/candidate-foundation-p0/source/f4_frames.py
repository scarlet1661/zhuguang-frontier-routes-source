# ART-WORLD-14 candidate-foundation-p0 (Claude, MAIN574): native camera bases and the approach ship pose for the CPU pairs, read from Codex's
# Foundation574/camera-suitability.json (siteEyeCm, siteForward: used verbatim) and actual-views.json (world camera location / rotation, siteRoot).
# - worldToSite: the rotation that takes shipping-world axes into the site frame, solved (Kabsch) from three recorded pairs: cockpit forward,
#   exterior forward and the cockpit->exterior eye offset; residuals are asserted < 1e-5 and written out.
# - Full camera basis: forward = siteForward; up = worldToSite * (UE rotator up, roll 0) for the approach (berth siteRoot is identity), then
#   orthogonalised against forward. Right = cross(up, forward) in UE (left-handed). Nothing is turned, moved or re-aimed.
# - shipSiteCm: the ship root (world origin in the receipt) in the site frame = cockpit site eye - R * cockpit world eye; it lies on the +X incoming chord
#   (y = z = 0) at about 1965 m with the nose along R * (+X), i.e. pointing away from the site. Used only to place the reference ship box rigidly.
# - The emitted eye / forward / right / up / FOV are then taken VERBATIM from Codex's Foundation574/native-camera-basis.json (N574-02); the derivation above must
#   agree (eye < 0.01 cm, axes < 1e-9) or the script aborts.
# - The seated cockpit frame is NOT emitted: camera-suitability.json marks it "orientation evidence only" (the whole envelope is behind the camera).
# Usage: python f4_frames.py <out dir>
import sys, os, json, math
import numpy as np
OUT = sys.argv[1]; HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.abspath(os.path.join(HERE, '..', '..', '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
CT = json.load(open(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-mother-rock-main574.json'), encoding='utf-8-sig'))
AVP = [s['path'] for s in CT['sources'] if s['path'].endswith('actual-views.json')][0]; SUP = os.path.join(os.path.dirname(AVP), 'camera-suitability.json')
SUIT = json.load(open(SUP, encoding='utf-8-sig'))
RAW = {v['image']['path'].rsplit(chr(92), 1)[1][:-10]: v for v in json.load(open(AVP, encoding='utf-8-sig'))['cameras'] if v['height'] == 720}
V = {v['image']['path'].rsplit(chr(92), 1)[1][:-10]: v for v in SUIT['views'] if v['height'] == 720}
P3 = lambda s: np.array([float(x.split('=')[1]) for x in s.split()])
def basis(rot):                                                       # UE rotator (P, Y, R) -> forward, up
    p, y, r = (math.radians(a) for a in rot); assert abs(r) < 1e-9, rot
    return np.array([math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p)]), np.array([-math.sin(p) * math.cos(y), -math.sin(p) * math.sin(y), math.cos(p)])
ck, ex, bz = RAW['approach-cockpit'], RAW['approach-exterior'], RAW['berth-exterior']
wck, wex = P3(ck['camera']), P3(ex['camera']); sck, sex = np.array(V['approach-cockpit']['siteEyeCm']), np.array(V['approach-exterior']['siteEyeCm'])
W = np.array([basis(P3(ck['rotation']))[0], basis(P3(ex['rotation']))[0], (wex - wck) / np.linalg.norm(wex - wck)])
S = np.array([V['approach-cockpit']['siteForward'], V['approach-exterior']['siteForward'], (sex - sck) / np.linalg.norm(sex - sck)])
U, _, Vt = np.linalg.svd(W.T @ S); D = np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]); R = Vt.T @ D @ U.T
res = [float(np.linalg.norm(R @ w - s)) for w, s in zip(W, S)]; assert max(res) < 1e-5, res
ship = sck - R @ wck; chk = float(np.linalg.norm(sex - (ship + R @ wex))); assert chk < 0.01, chk
assert bz['siteRoot'].split('|')[1].replace('-', '') in ('0.000000,0.000000,0.000000',), bz['siteRoot']   # berth site root = identity rotation
def view(vid, Rw, rule, shipcm):
    f = np.array(V[vid]['siteForward'], float); f /= np.linalg.norm(f); u = Rw @ basis(P3(RAW[vid]['rotation']))[1]
    du = abs(float(f @ u)); u = u - f * (f @ u); u /= np.linalg.norm(u)
    return {'eyeUeCm': V[vid]['siteEyeCm'], 'forward': f.tolist(), 'up': u.tolist(), 'right': np.cross(u, f).tolist(), 'upForwardDotBeforeOrtho': du, 'fovH': RAW[vid]['fov'],
            'rule': rule, 'shipSiteCm': shipcm, 'image': V[vid]['image'], 'use': V[vid]['use']}
VIEWS = {'approach-exterior': view('approach-exterior', R, 'native exterior orbit on the +X approach, eye / forward verbatim from camera-suitability.json, up = R * rotator up', ship.tolist()),
         'berth-exterior': view('berth-exterior', np.eye(3), 'native berth orbit, eye / forward verbatim from camera-suitability.json, up = rotator up (identity site root)', None)}
NBP = os.path.join(os.path.dirname(AVP), 'native-camera-basis.json'); NB = {v['image']['path'].rsplit(chr(92), 1)[1][:-10]: v for v in json.load(open(NBP, encoding='utf-8-sig'))['views'] if v['height'] == 720}
for k, v in VIEWS.items():                                            # Codex's full native basis is used VERBATIM; the derivation above is the cross-check
    n = NB[k]; agree = {'eyeCm': float(np.abs(np.array(v['eyeUeCm']) - n['eyeSiteCm']).max()), 'forward': float(np.abs(np.array(v['forward']) - n['forwardSite']).max()),
                        'up': float(np.abs(np.array(v['up']) - n['upSite']).max()), 'right': float(np.abs(np.array(v['right']) - n['rightSite']).max())}
    assert agree['eyeCm'] < 0.01 and max(agree['forward'], agree['up'], agree['right']) < 1e-9 and v['fovH'] == n['horizontalFov'], (k, agree)
    v.update({'eyeUeCm': n['eyeSiteCm'], 'forward': n['forwardSite'], 'up': n['upSite'], 'right': n['rightSite'], 'fovH': n['horizontalFov'], 'basisSource': NBP, 'derivationAgreement': agree})
os.makedirs(OUT, exist_ok=True)
json.dump({'source': {'cameraSuitability': SUP, 'actualViews': AVP, 'nativeCameraBasis': NBP}, 'worldToSite': R.tolist(), 'kabschResiduals': res, 'exteriorEyeCheckCm': chk, 'shipSiteCm': ship.tolist(),
           'shipNoseSite': (R @ np.array([1.0, 0, 0])).tolist(), 'views': VIEWS,
           'notRendered': {'approach-cockpit': V['approach-cockpit']['use'] + ' (angle to site centre %.1f deg)' % V['approach-cockpit']['angleToSiteCentreDeg']}},
          open(os.path.join(OUT, 'ship-frame.json'), 'w', encoding='utf-8', newline='\n'), indent=1)
print('F4_FRAMES ship', ship.round(1), 'res %.1e chk %.1e' % (max(res), chk), {k: round(v['upForwardDotBeforeOrtho'], 6) for k, v in VIEWS.items()})
