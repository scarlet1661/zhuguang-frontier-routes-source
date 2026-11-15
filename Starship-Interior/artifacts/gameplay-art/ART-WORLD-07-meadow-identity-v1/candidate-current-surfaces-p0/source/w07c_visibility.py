# ART-WORLD-07 candidate-current-surfaces-p0 (Claude, MAIN531): the contract visibility gate. Frames meadow_95m_default and meadow_180m_chase
# (HISTORICAL K01 records, 2026-10-31; not current C03 visibility). Scene = every current world/meadow visual part incl. the shared hangar
# (w07c_scene.py, conversion proven to 0.0 cm) + the historical ship as an oriented box of its stowed bounds at the recorded pose (conservative
# occluder). Camera: site m -> site-UE cm = 100 (y, x, z) -> world = + port origin; UE horizontal FOV 52, 1280 x 720, look-at ship + 1 m.
# Method: triangles clipped to the near plane (Sutherland-Hodgman) and the frustum box, then a depth buffer; per pool part: visible pixels,
# exposed faces (>= 1 visible pixel), pixel extent. Usage: python w07c_visibility.py <scene.npz> <scene.json> <out json>
import sys, os, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); GA = os.path.abspath(os.path.join(HERE, '..', '..')); GAME = os.path.abspath(os.path.join(GA, '..', '..', '..'))
NPZ, SJ, OUT = sys.argv[1:4]; Wd, Hd, FOV, NEAR = 1280, 720, 52.0, 10.0
Z = np.load(NPZ, allow_pickle=True); TR, OWN, PORT = Z['tris'], Z['owner'], Z['port']; SC = json.load(open(SJ, encoding='utf-8'))
KF = json.load(open(os.path.join(GA, 'ART-WORLD-02-near-stations-v1', 'staging-p1', 'data', 'keyframes.json'), encoding='utf-8'))
NAT = json.load(open(os.path.join(GAME, *KF['sources']['default']['path'].split('/')), encoding='utf-8-sig')); SB = NAT['shipStowedBoundsUEcm']
POOL = json.load(open(os.path.join(GAME, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'Meadow531', 'current-parts.json'), encoding='utf-8-sig'))['parts']; PP = {p['id']: p for p in POOL}
site2world = lambda s: PORT + 100.0 * np.array([s[1], s[0], s[2]])
def ship_box(site, yaw):
    lo, hi = np.array(SB['min']), np.array(SB['max']); c = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    R = np.array([[math.cos(yaw), -math.sin(yaw), 0], [math.sin(yaw), math.cos(yaw), 0], [0, 0, 1]]); w = site2world(site) + c @ R.T
    q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return np.array([[w[a], w[b], w[c_]] for a, b, c_, d in q for (a, b, c_) in ((a, b, c_), (a, c_, d))])
def render(eye, look, tris, tags):
    f = look - eye; f /= np.linalg.norm(f); r = np.cross([0, 0, 1.0], f); r /= np.linalg.norm(r); u = np.cross(f, r); foc = (Wd / 2) / math.tan(math.radians(FOV / 2))   # UE is left-handed: +Y right of +X
    zb = np.full((Hd, Wd), np.inf); ib = np.full((Hd, Wd), -1, np.int32)
    for ti, t in enumerate(tris):
        C = np.stack([(t - eye) @ r, (t - eye) @ u, (t - eye) @ f], 1); poly = []
        for k in range(3):                                                                   # clip against z >= NEAR
            a, b = C[k], C[(k + 1) % 3]
            if a[2] >= NEAR: poly.append(a)
            if (a[2] >= NEAR) != (b[2] >= NEAR): s = (NEAR - a[2]) / (b[2] - a[2]); poly.append(a + s * (b - a))
        if len(poly) < 3: continue
        P = np.array(poly); px = Wd / 2 + foc * P[:, 0] / P[:, 2]; py = Hd / 2 - foc * P[:, 1] / P[:, 2]
        if px.max() < 0 or px.min() >= Wd or py.max() < 0 or py.min() >= Hd: continue
        for k in range(1, len(P) - 1):
            idx = [0, k, k + 1]; X, Y, Zc = px[idx], py[idx], P[idx, 2]
            x0, x1 = int(max(0, math.floor(X.min()))), int(min(Wd - 1, math.ceil(X.max()))); y0, y1 = int(max(0, math.floor(Y.min()))), int(min(Hd - 1, math.ceil(Y.max())))
            if x0 > x1 or y0 > y1: continue
            xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5); den = (Y[1] - Y[2]) * (X[0] - X[2]) + (X[2] - X[1]) * (Y[0] - Y[2])
            if abs(den) < 1e-12: continue
            l1 = ((Y[1] - Y[2]) * (xs - X[2]) + (X[2] - X[1]) * (ys - Y[2])) / den; l2 = ((Y[2] - Y[0]) * (xs - X[2]) + (X[0] - X[2]) * (ys - Y[2])) / den; l3 = 1 - l1 - l2
            m = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
            if not m.any(): continue
            zz = 1 / (l1 / Zc[0] + l2 / Zc[1] + l3 / Zc[2]); sub = zb[y0:y1 + 1, x0:x1 + 1]; si = ib[y0:y1 + 1, x0:x1 + 1]; w = m & (zz < sub); sub[w] = zz[w]; si[w] = ti
    return ib
FR = {f['id']: f for f in KF['frames']}; RES = {'historical': 'K01 native records 2026-10-31 (MAIN262 default / MAIN263 chase candidate); not current C03 visibility', 'camera': 'UE horizontal FOV 52, 1280 x 720, near 10 cm, look-at ship + 1 m',
                                                'ship': 'oriented box of shipStowedBoundsUEcm at the recorded pose (conservative occluder)', 'frames': {}}
for fid in CT_FRAMES if (CT_FRAMES := ['meadow_95m_default', 'meadow_180m_chase']) else []:
    f = FR[fid]; eye = site2world(f['cameraSiteM']); look = site2world(f['lookAtSiteM']); sb = ship_box(f['shipSiteM'], f['yawRadians'])
    tris = np.concatenate([TR, sb]); tags = np.r_[OWN, ['ship'] * len(sb)]; ib = render(eye, look, tris, tags)
    vis = ib[ib >= 0]; tri_ids, counts = np.unique(vis, return_counts=True); per = {}
    for ti, cnt in zip(tri_ids, counts):
        o = tags[ti]; d = per.setdefault(o, {'px': 0, 'faces': 0}); d['px'] += int(cnt); d['faces'] += 1
    for o, d in per.items():
        ys, xs = np.nonzero(np.isin(ib, np.nonzero(tags == o)[0])); d['extentPx'] = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())]
        if o in PP: d.update({'name': PP[o]['name'], 'eligible': PP[o]['eligibleOpaqueSurface'], 'slots': PP[o]['slots'], 'sourcePath': PP[o]['sourcePath'], 'triangles': PP[o]['triangles']})
        else: d['inPool'] = False
    RES['frames'][fid] = {'eyeWorldCm': eye.round(1).tolist(), 'lookWorldCm': look.round(1).tolist(), 'shipPx': per.get('ship', {}).get('px', 0), 'emptyPx': int((ib < 0).sum()),
                          'parts': dict(sorted(((k, v) for k, v in per.items() if k != 'ship'), key=lambda kv: -kv[1]['px']))}
    np.save(os.path.join(os.path.dirname(OUT), 'ib_%s.npy' % fid), ib)
json.dump(RES, open(OUT, 'w', encoding='utf-8', newline='\n'), indent=1, ensure_ascii=False)
for fid, v in RES['frames'].items():
    print('==', fid, 'ship', v['shipPx'], 'empty', v['emptyPx'])
    for k, d in list(v['parts'].items())[:18]: print('  ', k, d.get('name', '')[:28], d['px'], 'faces', d['faces'], 'ext', d['extentPx'], 'elig', d.get('eligible'), d.get('sourcePath', '')[-50:])
