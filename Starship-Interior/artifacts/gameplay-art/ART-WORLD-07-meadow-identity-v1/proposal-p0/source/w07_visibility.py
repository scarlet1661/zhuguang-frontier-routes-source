# ART-WORLD-07 proposal-p0 (Claude, MAIN530): read-only visibility projection of the existing meadow GreenhouseA group (opaque drum + spokes,
# glass, mirrors) at the HISTORICAL native camera records - the W02 P1 keyframes (MAIN262 / MAIN263, 2026-10-31) and the full 50 Hz MAIN262 arrival
# sweep - before any render. Site frame (station165, metres): x right, y outbound, z up; UE cm = 100 (site.y, site.x, site.z) (assembly
# siteToUnrealCm; axis witnesses checked). Cameras: UE horizontal FOV 52, 1280 x 720, look-at = ship + (0, 0, 1 m). Occluders = every other W02
# meadow P1 unit (LOD0 OBJ, site m); the installed station core (componentsAtBerth wparts) is NOT modelled - noted as a limit.
# These are historical records, not current Shipping frames. Usage: python w07_visibility.py <out dir>
import sys, os, json, math, hashlib, glob
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..')); LAB = os.path.join(GAME, 'Starship-Unreal-Lab')
OUT = sys.argv[1]; sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); W, H, FOV = 1280, 720, 52.0
CON = os.path.join(LAB, 'Docs', 'ArtContracts', 'ART-WORLD-07-meadow-identity-main530.json'); CON_SHA = 'f3a01840441904f76eba9f333cc23be22f2f86aaa16295eeedc2cd6e0127c8b8'; assert sha(CON) == CON_SHA
CT = json.load(open(CON, encoding='utf-8'))
for s in CT['inputs']: assert sha(os.path.join(GAME, *s['path'].split('/'))) == s['sha256'], s['path']
P1 = os.path.join(GA, 'ART-WORLD-02-near-stations-v1', 'staging-p1'); KF = json.load(open(os.path.join(P1, 'data', 'keyframes.json'), encoding='utf-8'))
NATP = os.path.join(GAME, *KF['sources']['default']['path'].split('/')); assert sha(NATP) == KF['sources']['default']['sha256']; NAT = json.loads(open(NATP, 'rb').read().decode('utf-8-sig'))
def obj(p):
    V, F = [], []
    for l in open(p, encoding='utf-8'):
        if l.startswith('v '): V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('f '): F.append([int(x.split('/')[0]) - 1 for x in l.split()[1:]])
    V = np.array(V); T = np.array([[f[0], f[k], f[k + 1]] for f in F for k in range(1, len(f) - 1)]); return V[T]
TARGET = {n: obj(os.path.join(P1, 'obj', 'SM_W02_Meadow_%s_LOD0.obj' % n)) for n in ('GreenhouseA', 'GreenhouseA_Glass', 'GreenhouseA_Mirrors')}
OCC = np.concatenate([obj(p) for p in sorted(glob.glob(os.path.join(P1, 'obj', 'SM_W02_Meadow_*_LOD0.obj'))) if not os.path.basename(p).startswith('SM_W02_Meadow_GreenhouseA')])
def cam(eye, look):
    f = np.asarray(look, float) - eye; f /= np.linalg.norm(f); r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r); u = np.cross(r, f); foc = (W / 2) / math.tan(math.radians(FOV / 2))
    def p(X): d = X - eye; z = d @ f; return np.stack([W / 2 + foc * (d @ r) / z, H / 2 - foc * (d @ u) / z], -1), z
    return p
def zbuffer(proj, tris, tag, zb, idb):
    P2, Z = proj(tris.reshape(-1, 3)); P2 = P2.reshape(-1, 3, 2); Z = Z.reshape(-1, 3)
    for t in range(len(tris)):
        if (Z[t] <= 0.5).any(): continue
        p = P2[t]; x0, y0 = np.floor(p.min(0)).astype(int); x1, y1 = np.ceil(p.max(0)).astype(int); x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W - 1), min(y1, H - 1)
        if x0 > x1 or y0 > y1: continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5); (ax, ay), (bx, by), (cx, cy) = p; den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-12: continue
        l1 = ((by - cy) * (xs - cx) + (cx - bx) * (ys - cy)) / den; l2 = ((cy - ay) * (xs - cx) + (ax - cx) * (ys - cy)) / den; l3 = 1 - l1 - l2; m = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
        if not m.any(): continue
        zz = 1 / (l1 / Z[t, 0] + l2 / Z[t, 1] + l3 / Z[t, 2]); sub = zb[y0:y1 + 1, x0:x1 + 1]; si = idb[y0:y1 + 1, x0:x1 + 1]; w = m & (zz < sub); sub[w] = zz[w]; si[w] = tag
def quick(eye, look):
    proj = cam(np.asarray(eye, float), look); allv = np.concatenate([t.reshape(-1, 3) for t in TARGET.values()]); P2, Z = proj(allv); inf = (Z > 0.5) & (P2[:, 0] >= 0) & (P2[:, 0] < W) & (P2[:, 1] >= 0) & (P2[:, 1] < H)
    c = allv.mean(0) - eye; f = np.asarray(look, float) - eye; ang = math.degrees(math.acos(np.clip(c @ f / np.linalg.norm(c) / np.linalg.norm(f), -1, 1)))
    return float(inf.mean()), round(ang, 1), round(float(np.linalg.norm(c)), 1)
def full(eye, look):
    eye = np.asarray(eye, float); proj = cam(eye, look); zb = np.full((H, W), np.inf); idb = np.zeros((H, W), np.int8)
    zbuffer(proj, OCC, 9, zb, idb)
    for k, (n, T) in enumerate(TARGET.items()): zbuffer(proj, T, k + 1, zb, idb)
    return {n: int((idb == k + 1).sum()) for k, n in enumerate(TARGET)}
RES = {'contract': CON_SHA, 'frame': 'station165 site metres; UE cm = 100 (site.y, site.x, site.z)', 'camera': 'UE horizontal FOV 52, 1280 x 720, look-at ship + 1 m', 'historical': 'W02 P1 keyframes (MAIN262 / MAIN263 native records, 2026-10-31) and the MAIN262 50 Hz arrival sweep; NOT current Shipping frames',
       'targetBoundsSiteM': {n: [T.reshape(-1, 3).min(0).round(2).tolist(), T.reshape(-1, 3).max(0).round(2).tolist()] for n, T in TARGET.items()}, 'keyframes': {}, 'sweep': {}}
for f in [f for f in KF['frames'] if f['station'] == 'meadow'] + [dict(KF['minimumBoomFrames']['meadow'], id='meadow_min_boom', lookAtSiteM=list(np.add(KF['minimumBoomFrames']['meadow']['shipSiteM'], [0, 0, 1])))]:
    q = quick(f['cameraSiteM'], f['lookAtSiteM']); RES['keyframes'][f['id']] = {'cameraSiteM': np.round(f['cameraSiteM'], 2).tolist(), 'lookAtSiteM': np.round(f['lookAtSiteM'], 2).tolist(), 'targetVerticesInFrame': round(q[0], 3), 'centreOffAxisDeg': q[1], 'distanceM': q[2],
                                                'halfFovHDeg': FOV / 2, 'visiblePixels720p': full(f['cameraSiteM'], f['lookAtSiteM']) if q[0] > 0 else {n: 0 for n in TARGET}}
st = [s for s in NAT['stations'] if s['id'] == 'meadow'][0]; best = []
for i, fr in enumerate(st['arrivalFrames']):
    c = fr['cameraSiteUEcm']; eye = [c[1] / 100, c[0] / 100, c[2] / 100]; sp = fr['positionUEcm']; look = [sp[1] / 100, sp[0] / 100, sp[2] / 100 + 1]
    q = quick(eye, look); best.append((q[0], i, fr['time'], eye, look, q[1], q[2]))
inview = [b for b in best if b[0] > 0]
RES['sweep'] = {'frames': len(best), 'framesWithAnyTargetVertexInView': len(inview), 'minCentreOffAxisDeg': min(b[5] for b in best), 'atFrame': min(best, key=lambda b: b[5])[1]}
if inview:
    top = max(inview, key=lambda b: b[0]); RES['sweep']['best'] = {'index': top[1], 'timeS': top[2], 'eyeSiteM': np.round(top[3], 2).tolist(), 'lookSiteM': np.round(top[4], 2).tolist(), 'targetVerticesInFrame': round(top[0], 3), 'visiblePixels720p': full(top[3], top[4])}
os.makedirs(OUT, exist_ok=True); json.dump(RES, open(os.path.join(OUT, 'visibility.json'), 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for k, v in RES['keyframes'].items(): print(k, v['targetVerticesInFrame'], v['centreOffAxisDeg'], v['distanceM'], v['visiblePixels720p'])
print('SWEEP', {k: v for k, v in RES['sweep'].items()})
