# ART-WORLD-06 candidate-sample-cassette-p0 (Claude): same-camera 720p CPU comparisons on the Counter716 ordinary Shipping frames
# (industrial-hall-entry, industrial-hall-counter; eyes / targets from captures.json, horizontal FOV 76).
# Method of MAIN715 d3_render.py (functions raster / points / irr copied unchanged): the installed lighting is 4 point lights, 60 cd, radius 1000 cm,
# no shadows (WayfarerStationInterior.cpp); a constant term A and per-class linear albedos are fitted on the REAL counter frame over pixels fully
# covered by one class of the installed counters (018 = SM_W06I_CounterHandoff, 019 = SM_W06I_Counter). The rack reuses the same atlas patches,
# so dark = fitted 'dark frame' albedo, trim = fitted 'top steel' albedo. Metal (MI_mat_0003, no counterpart on screen) = an estimate:
# trim albedo x lin(metal effective 0.33) / lin(65/255), plus a broad Blinn-Phong term (power 16, weight 0.6 x metal albedo) for the same four lights. No new shadow
# (the installed lights cast none). Before = the real frame untouched; after = the real frame with the rack composited at 3 x 3 supersampling,
# occluded by counters 018 / 019 and backboard 010; HUD rectangles keep the real pixels.
# Usage: python r3_render.py <fbx out dir with rack_render.npz> <views dir>
import sys, os, json
sys.dont_write_bytecode = True
import numpy as np
from PIL import Image
GA = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Interior\artifacts\gameplay-art\ART-WORLD-06-industrial-port-v1'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import c1_cam as C     # copy of candidate-counter-handoff-slot-p0/source/c1_cam.py
OUTD, VW = sys.argv[1:3]; os.makedirs(VW, exist_ok=True); FOV = 76.0
CAP = r'C:\Users\A\Documents\ChatGPT\游戏\Starship-Unreal-Lab\Automation\Evidence\Counter716\normal\shipping\720'
CAPS = json.load(open(os.path.join(CAP, 'captures.json'), encoding='utf-8'))
def xyz(s): return tuple(float(p.split('=')[1]) for p in s.split())
VIEWS = {os.path.splitext(s['file'])[0]: dict(file=s['file'], eye=xyz(s['eye']), target=xyz(s['target'])) for s in CAPS['samples'] if s['file'] in ('industrial-hall-entry.png', 'industrial-hall-counter.png')}
LIGHTS = np.array([[0, 8750, 105], [0, 9450, 105], [-500, 10520, 245], [500, 10520, 245]], float)
HANDOFF = GA + r'\candidate-counter-handoff-slot-p0\fbx\SM_W06I_CounterHandoff.fbx'
def raster(objs, eye, tgt, ss=3):
    W, H = 1280 * ss, 720 * ss; f, r, u = C.basis(eye, tgt); FO = (640 / np.tan(np.radians(FOV / 2))) * ss
    depth = np.full((H, W), np.inf); oid = np.full((H, W), -1, np.int16); tri = np.full((H, W), -1, np.int32)
    for k, T in enumerate(objs):
        c = T - eye; z = c @ f; ok = (z > 1).all(1); idx = np.flatnonzero(ok); c, z = c[ok], z[ok]
        xy = np.stack([W / 2 + FO * (c @ r) / z, H / 2 - FO * (c @ u) / z], -1)
        lo = np.maximum(0, np.ceil(xy.min(1) - .5).astype(int)); hi = np.minimum([W - 1, H - 1], np.floor(xy.max(1) - .5).astype(int))
        for i in np.flatnonzero((hi >= lo).all(1)):
            x0, y0 = lo[i]; x1, y1 = hi[i] + 1; a, b, cc = xy[i]; uu, vv = b - a, cc - a; det = uu[0] * vv[1] - uu[1] * vv[0]
            if abs(det) < 1e-12: continue
            yy, xx = np.mgrid[y0:y1, x0:x1]; px, py = xx + .5 - a[0], yy + .5 - a[1]
            s = (px * vv[1] - py * vv[0]) / det; t = (uu[0] * py - uu[1] * px) / det; ins = (s >= 0) & (t >= 0) & (s + t <= 1)
            if not ins.any(): continue
            dd = np.where(ins, 1 / ((1 - s - t) / z[i, 0] + s / z[i, 1] + t / z[i, 2]), np.inf); cur = depth[y0:y1, x0:x1]; win = dd < cur
            cur[win] = dd[win]; oid[y0:y1, x0:x1][win] = k; tri[y0:y1, x0:x1][win] = idx[i]
    return depth, oid, tri, (f, r, u, FO, W, H)
def points(depth, cam, eye):
    f, r, u, FO, W, H = cam; yy, xx = np.mgrid[0:H, 0:W]; d = f[None, None] + r[None, None] * ((xx + .5 - W / 2) / FO)[..., None] - u[None, None] * ((yy + .5 - H / 2) / FO)[..., None]
    return eye + d * (depth / (d @ f))[..., None]
def irr(P, N):
    E = np.zeros(P.shape[:-1])
    for L in LIGHTS:
        lv = L - P; dm = np.linalg.norm(lv, axis=-1); l = lv / dm[..., None]; win = np.clip(1 - (dm / 1000) ** 4, 0, 1) ** 2
        E += 60 * np.maximum(0, (N * l).sum(-1)) * win / (dm / 100) ** 2
    return E
def spec(P, N, eye, power=16.0):
    S = np.zeros(P.shape[:-1]); vdir = eye - P; vdir /= np.linalg.norm(vdir, axis=-1)[..., None]
    for L in LIGHTS:
        lv = L - P; dm = np.linalg.norm(lv, axis=-1); l = lv / dm[..., None]; h = l + vdir; h /= np.linalg.norm(h, axis=-1)[..., None]; win = np.clip(1 - (dm / 1000) ** 4, 0, 1) ** 2
        S += 60 * np.maximum(0, (N * h).sum(-1)) ** power * win / (dm / 100) ** 2 * (np.maximum(0, (N * l).sum(-1)) > 0)
    return S
def counter(path, row):
    V, F, d, g = C.readfbx(path); a = lambda nd: C.F_.value(nd.props[0])
    UV = a(g.one('LayerElementUV').one('UV')).reshape(-1, 2); UI = a(g.one('LayerElementUV').one('UVIndex')); uv = UV[UI].reshape(-1, 3, 2).mean(1)
    NN = a(g.one('LayerElementNormal').one('Normals')).reshape(-1, 3); NI = a(g.one('LayerElementNormal').one('NormalsIndex')); n = NN[NI].reshape(-1, 3, 3).mean(1)[:, [1, 0, 2]]
    slot = np.asarray(a(g.one('LayerElementMaterial').one('Materials'))); n /= np.linalg.norm(n, axis=1)[:, None]
    return C.toue(V, row)[F], n, np.where(slot == 0, 1, np.where(uv[:, 0] > 0.5, 0, 2))
CT18 = counter(HANDOFF, C.ROWS['018']); CT19 = counter(C.CTR, C.ROWS['019']); S = C.scene(); BK = S['010']
z = np.load(os.path.join(OUTD, 'rack_render.npz')); RT, RZ, RP, RN = z['T'], z['zone'], z['part'], z['Nc']
RNf = RN.mean(1); RNf /= np.linalg.norm(RNf, axis=1)[:, None]
ss = 3; down = lambda a: a.reshape(720, ss, 1280, ss, *a.shape[2:]).mean((1, 3))
HUD = np.zeros((720, 1280), bool); HUD[10:56, :] = True; HUD[612:696, 410:870] = True
disp = lambda L_: (np.clip(L_, 0, 1) ** (1 / 2.2) * 255).round().astype(np.uint8)
rep = {'views': VIEWS, 'lights': LIGHTS.tolist()}
# ---- fit on the counter frame
vw = VIEWS['industrial-hall-counter']; eye = np.array(vw['eye']); img = np.asarray(Image.open(os.path.join(CAP, vw['file'])).convert('RGB'), float) / 255; LIN = img ** 2.2
depth, oid, tri, cam = raster([CT18[0], CT19[0], BK], eye, vw['target']); P = points(np.where(oid >= 0, depth, 1.0), cam, eye)
N = np.zeros(P.shape); K = np.full(oid.shape, -1)
for k_, ct in ((0, CT18), (1, CT19)): m = oid == k_; N[m] = ct[1][tri[m]]; K[m] = ct[2][tri[m]]
E = np.where(K >= 0, irr(P, N), 0); cov = {c: down((K == c).astype(float)) for c in (0, 1, 2)}; Ed = down(E); best = None
for A in np.linspace(0, 3, 301):
    res = 0; al = {}
    for c in (0, 1, 2):
        m = (cov[c] > 0.999) & ~HUD
        if m.sum() < 30: continue
        x = Ed[m] + A; y = LIN[m]; a_ = (x[:, None] * y).sum(0) / (x ** 2).sum(); al[c] = a_; res += ((x[:, None] * a_ - y) ** 2).sum()
    if best is None or res < best[0]: best = (res, A, al)
res, A, ALB = best; tot = sum(((LIN[(cov[c] > 0.999) & ~HUD] - LIN[(cov[c] > 0.999) & ~HUD].mean(0)) ** 2).sum() for c in ALB)
lin = lambda s: (s / 255.0) ** 2.2
TRIM = np.array([65.0, 65.0, 62.0]); ZALB = {0: ALB[0] * lin(np.array([41.0, 42.0, 43.0])) / lin(TRIM), 1: ALB[0], 2: ALB[0] * (0.33 / lin(TRIM)), 3: ALB[0] * lin(np.array([128.0, 125.0, 115.0])) / lin(TRIM)}
rep['fit'] = dict(A=float(A), r2=float(1 - res / tot), albedoLin={'dark(class2)': ALB[2].tolist(), 'trim(class0)': ALB[0].tolist(), 'ochre(class1)': ALB[1].tolist()}, metalEstimate=ZALB[2].tolist(),
                  pixels={str(c): int(((cov[c] > 0.999) & ~HUD).sum()) for c in ALB})
print('fit', json.dumps(rep['fit']))
# ---- composite per view
for name, vw in VIEWS.items():
    eye = np.array(vw['eye']); img = np.asarray(Image.open(os.path.join(CAP, vw['file'])).convert('RGB'), float) / 255; LIN = img ** 2.2
    depth, oid, tri, cam = raster([CT18[0], CT19[0], BK, RT], eye, vw['target']); hit = oid == 3
    P = points(np.where(hit, depth, 1.0), cam, eye); N = np.zeros(P.shape); N[hit] = RNf[tri[hit]]; Zk = np.full(hit.shape, -1); Zk[hit] = RZ[tri[hit]]
    E = np.where(hit, irr(P, N), 0); Sp = np.where(hit & (Zk == 2), spec(P, N, eye), 0)
    col = np.zeros(hit.shape + (3,))
    for zk, al in ZALB.items(): m = hit & (Zk == zk); col[m] = al[None] * (E[m] + A)[:, None]
    m = hit & (Zk == 2); col[m] += (0.6 * ZALB[2])[None] * Sp[m][:, None]
    big = np.repeat(np.repeat(LIN, ss, 0), ss, 1); out = down(np.where(hit[..., None], col, big)); out[HUD] = LIN[HUD]
    Image.fromarray(disp(LIN)).save(os.path.join(VW, '%s_before_720.png' % name)); Image.fromarray(disp(out)).save(os.path.join(VW, '%s_after_720.png' % name))
    cover = down(hit.astype(float)); parts = {}
    for p in sorted(set(RP.tolist())):
        pm = np.zeros(hit.shape, bool); pm[hit] = RP[tri[hit]] == p; fr = down(pm.astype(float)); mm = fr > 0.5
        ys, xs = np.nonzero(mm); parts[p] = dict(px=int(mm.sum()), bbox=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None)
    dd = np.abs(disp(out).astype(int) - disp(LIN).astype(int)).sum(2); ys, xs = np.nonzero(dd > 0)
    rep[name] = dict(rackPx=int((cover > 0.5).sum()), rackAnyPx=int((cover > 0).sum()), changedPx=int((dd > 0).sum()), changedOutsideRackPx=int(((dd > 0) & (cover == 0)).sum()),
                     bbox=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None, parts=parts)
    np.savez_compressed(os.path.join(VW, '%s_ids.npz' % name), cover=cover.astype(np.float32))
    print(name, json.dumps(rep[name]))
json.dump(rep, open(os.path.join(VW, 'render-report.json'), 'w'), indent=1)
