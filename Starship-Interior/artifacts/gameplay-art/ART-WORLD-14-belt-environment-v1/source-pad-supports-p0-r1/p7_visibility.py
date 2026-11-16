# ART-WORLD-14 candidate-pad-supports-p0 (Claude, MAIN577 stage 3): full-scene occlusion of the new bases at the two MAIN576 r3 ordinary cameras (Surface577/views.json,
# eye / forward / right / up / FOV verbatim). Samples = every vertex and triangle centre of both bases, nudged 0.5 cm toward the eye; occluders = the installed MAIN576
# mother rock (frozen FBX, both sides), every installed scene row (MAIN563 m1 scene, reference ship / pad boxes excluded), the runtime pad box and the bases themselves.
# Decides whether the conditional berth-wide pair is rendered (contract: only if changed geometry is actually visible). Finite samples, not continuous visibility.
# Usage: python p7_visibility.py <m1 dir> <p7 build dir> <out json>
import sys, os, json, math, hashlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.dont_write_bytecode = True; sys.path.insert(0, HERE); import k6_fbxio as K
M1, BD, OUTJ = sys.argv[1:4]
GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); jl = lambda p: json.load(open(p, encoding='utf-8-sig')); rel = lambda p: os.path.relpath(p, GAME).replace(os.sep, '/')
CT = jl(os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-14-pad-supports-main577.json')); SRC = {os.path.basename(s['path']): s for s in CT['sources']}
for k in ('views.json', 'SM_W14_MotherRock.fbx', 'runtime-pad.json'): assert sha(SRC[k]['path']) == SRC[k]['sha256'], k
VJ = jl(SRC['views.json']['path']); PADB = np.array(jl(os.path.join(BD, 'build-report.json')).get('padBoxUsedCm') or jl(SRC['runtime-pad.json']['path'])['boundsCm'], float)   # r1: the measured pad box
geom = lambda doc: [x for x in [nd for nd in doc['top'] if nd.name == 'Objects'][0].kids if x.name == 'Geometry'][0]; arr = lambda nd: K.value(nd.props[0])
g0 = geom(K.read(SRC['SM_W14_MotherRock.fbx']['path'])); VR = arr(g0.one('Vertices')).reshape(-1, 3); PVI = arr(g0.one('PolygonVertexIndex')); IDX = PVI.copy(); IDX[2::3] = -IDX[2::3] - 1
ROCK = VR[:, [1, 0, 2]][IDX.reshape(-1, 3)]
sys.path.insert(0, os.path.join(GA, 'ART-WORLD-14-belt-environment-v1', 'source-backup-p0')); import b4_gaps as G
SCN, ROWS, GEO = G.load(M1)
PN = np.load(os.path.join(BD, 'candidate-render.npz')); T = PN['tris']
OT = np.concatenate([ROCK] + [g for k, g in GEO.items() if not k.startswith('REF_')] + [T]).astype(float)
v0, e1, e2 = OT[:, 0], OT[:, 1] - OT[:, 0], OT[:, 2] - OT[:, 0]
def occluded(e, p):
    d = p - e; L = np.linalg.norm(d); d = d / L
    with np.errstate(divide='ignore', invalid='ignore'):
        t1 = (PADB[0] - e) / d; t2 = (PADB[1] - e) / d
    tn = np.nanmax(np.minimum(t1, t2)); tf = np.nanmin(np.maximum(t1, t2))
    if tn <= tf and tf > 0 and tn < L - 5: return 'pad'
    pp = np.cross(d, e2); det = (e1 * pp).sum(1); ok = np.abs(det) > 1e-9; inv = np.where(ok, 1 / np.where(ok, det, 1), 0); s = e - v0; u = (s * pp).sum(1) * inv
    q = np.cross(s, e1); v = (q * d).sum(1) * inv; t = (e2 * q).sum(1) * inv
    return 'scene' if np.any(ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0) & (t < L - 5)) else ''
P = np.unique(np.concatenate([T.mean(1), T.reshape(-1, 3)]).round(1), axis=0); REP = {'schema': 'p7-visibility/1', 'samples': int(len(P)), 'views': {}}
for vv in VJ['views']:
    if vv['height'] != 720: continue
    e = np.array(vv['siteEyeCm']); f, r, u = (np.array(vv[k]) for k in ('siteForward', 'siteRight', 'siteUp')); fx = 640 / math.tan(math.radians(vv['horizontalFov']) / 2)
    Q = P + (e - P) * (0.5 / np.linalg.norm(e - P, axis=1))[:, None]; who = np.array([occluded(e, q) for q in Q])
    vis = P[who == '']; d = vis - e; z = d @ f; sx = 640 + fx * (d @ r) / z; sy = 360 - fx * (d @ u) / z; on = (sx >= 0) & (sx < 1280) & (sy >= 0) & (sy < 720)
    REP['views'][vv['name'][:-len('-after.png')]] = {'image': rel(vv['image']['path']), 'unoccluded': int(on.sum()), 'occludedByPad': int((who == 'pad').sum()), 'occludedByScene': int((who == 'scene').sum()),
                                                     'screenBox720': [round(float(sx[on].min()), 1), round(float(sy[on].min()), 1), round(float(sx[on].max()), 1), round(float(sy[on].max()), 1)] if on.any() else None}
REP['decision'] = {'near-exterior': 'render the delivery pair' if REP['views']['near-exterior']['unoccluded'] else 'nothing visible: no-benefit stop',
                   'berth-wide': 'not rendered: no sample visible (contract conditional view)' if REP['views']['berth-wide']['unoccluded'] == 0 else 'visible: render'}
REP['limitations'] = 'finite vertex / centre samples; nearest occluder test only, no shadow, mip or anti-aliasing; the ship is not an occluder here (its approach pose is in the CPU render)'
json.dump(REP, open(OUTJ, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False); print('P7_VIS', {k: (v['unoccluded'], v['occludedByPad'], v['occludedByScene'], v['screenBox720']) for k, v in REP['views'].items()})
