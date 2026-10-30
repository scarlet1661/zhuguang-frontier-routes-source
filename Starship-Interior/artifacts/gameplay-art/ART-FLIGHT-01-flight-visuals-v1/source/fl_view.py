# ART-FLIGHT-01 (Claude): CPU view composites and luminance estimate of the quantum effects (numpy rasteriser, additive, no Unreal).
# Cockpit view: pilot eye (725, 0, 187) UE cm, +X, horizontal FOV 76 deg, 16:9; the cockpit structure is the TRANSIT r2 eye-drawn mask
# (interior below y 468 / 720 and two pillars), which stands in for depth occlusion. External view: default orbit eye, FOV 52, the hull
# AABB as an occluding proxy. Materials follow effects.json: emissive x level gain x state curve x texel x tint (linear), additive.
# delta L = relative luminance (0.2126 R + 0.7152 G + 0.0722 B) of the added linear radiance with exposure locked and a linear display -
# an estimate under that stated assumption, not a UE / GPU measurement. Reports mean, P95, centre-ellipse max, masked-interior max,
# per-0.5 s rate of the mean and the WCAG 2.3.1 flash area between consecutive 0.1 s samples, per state and level.
# Usage: python fl_view.py <fl_params.json> <geometry.npz> <textures dir> <out dir>
import sys, os, json, math
import numpy as np
from PIL import Image

PJ, NPZ, TEX, OUT = sys.argv[1:5]; os.makedirs(OUT, exist_ok=True)
P = json.load(open(PJ, encoding='utf-8')); G = np.load(NPZ); SH = P['ship']; Q = P['quantum']; SAF = P['safety']
TX = {n: np.asarray(Image.open(os.path.join(TEX, n + '.png')), dtype=np.float64) / 255.0 for n in
      ('T_FX_SheathFlow', 'T_FX_Streak', 'T_FX_Ring', 'T_FX_Mote', 'T_FX_ExitBurst', 'T_FX_InterruptBurst')}
COL = {k: np.array(v) for k, v in P['colors'].items()}
LUM = np.array([0.2126, 0.7152, 0.0722])


def bl(p_ue):
    return np.array([p_ue[0], -p_ue[1], p_ue[2]], dtype=np.float64)


class Cam:
    def __init__(self, eye, target, fov, W, H):
        self.eye = eye; f = target - eye; self.f = f / np.linalg.norm(f)
        up = np.array([0, 0, 1.0]); r = np.cross(self.f, up); self.r = r / np.linalg.norm(r); self.u = np.cross(self.r, self.f)
        self.tx = math.tan(math.radians(fov) / 2); self.ty = self.tx * H / W; self.W, self.H = W, H

    def to_cam(self, Pw):
        d = Pw - self.eye
        return np.stack([d @ self.r, d @ self.u, d @ self.f], -1)


def sample(tex, u, v, wrap):
    h, w = tex.shape
    if wrap:
        u = u % 1.0; v = v % 1.0
    else:
        u = np.clip(u, 0, 1); v = np.clip(v, 0, 1)
    x = u * w - 0.5; y = v * h - 0.5; x0 = np.floor(x).astype(int); y0 = np.floor(y).astype(int); fx = x - x0; fy = y - y0
    def g(yy, xx):
        if wrap:
            return tex[yy % h, xx % w]
        return tex[np.clip(yy, 0, h - 1), np.clip(xx, 0, w - 1)]
    return (g(y0, x0) * (1 - fx) * (1 - fy) + g(y0, x0 + 1) * fx * (1 - fy) + g(y0 + 1, x0) * (1 - fx) * fy + g(y0 + 1, x0 + 1) * fx * fy)


def clip_near(pc, attrs, near=10.0):
    """Sutherland-Hodgman against z = near for one triangle; returns list of (pc, attrs) triangles."""
    poly = [(pc[i], attrs[i]) for i in range(3)]; out = []
    for i in range(len(poly)):
        (a, aa), (b, ba) = poly[i], poly[(i + 1) % len(poly)]
        ina, inb = a[2] >= near, b[2] >= near
        if ina:
            out.append((a, aa))
        if ina != inb:
            t = (near - a[2]) / (b[2] - a[2]); out.append((a + (b - a) * t, aa + (ba - aa) * t))
    return [(np.array([out[0][0], out[k][0], out[k + 1][0]]), np.array([out[0][1], out[k][1], out[k + 1][1]])) for k in range(1, len(out) - 1)]


def raster(cam, Pw, attrs, shade, acc, depth=None):
    """Additive rasterisation of triangles Pw (n,3,3 world) with per-vertex attrs (n,3,k); shade(attr_interp, pix_xyz_cam) -> rgb."""
    W, H = cam.W, cam.H
    for t in range(len(Pw)):
        pc = cam.to_cam(Pw[t])
        if (pc[:, 2] < 10).all():
            continue
        tris = [(pc, attrs[t])] if (pc[:, 2] >= 10).all() else clip_near(pc, attrs[t])
        for pcc, at in tris:
            sx = (pcc[:, 0] / pcc[:, 2] / cam.tx + 1) * 0.5 * W; sy = (1 - pcc[:, 1] / pcc[:, 2] / cam.ty) * 0.5 * H
            x0, x1 = int(max(0, math.floor(sx.min()))), int(min(W - 1, math.ceil(sx.max()))); y0, y1 = int(max(0, math.floor(sy.min()))), int(min(H - 1, math.ceil(sy.max())))
            if x1 < x0 or y1 < y0:
                continue
            X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            d = (sx[1] - sx[0]) * (sy[2] - sy[0]) - (sx[2] - sx[0]) * (sy[1] - sy[0])
            if abs(d) < 1e-9:
                continue
            l1 = ((X - sx[0]) * (sy[2] - sy[0]) - (sx[2] - sx[0]) * (Y - sy[0])) / d; l2 = ((sx[1] - sx[0]) * (Y - sy[0]) - (X - sx[0]) * (sy[1] - sy[0])) / d; l0 = 1 - l1 - l2
            m = (l0 >= 0) & (l1 >= 0) & (l2 >= 0)
            if not m.any():
                continue
            iz = 1 / pcc[:, 2]; w = l0[m] * iz[0] + l1[m] * iz[1] + l2[m] * iz[2]
            a = (l0[m][:, None] * at[0] * iz[0] + l1[m][:, None] * at[1] * iz[1] + l2[m][:, None] * at[2] * iz[2]) / w[:, None]
            z = 1 / w
            yy, xx = (Y[m] - 0.5).astype(int), (X[m] - 0.5).astype(int)
            rgb = shade(a, z)
            if depth is not None:
                vis = z < depth[yy, xx]; rgb = rgb * vis[:, None]
            np.add.at(acc, (yy, xx), rgb)


def tris_of(name):
    V, T = G[name + '|V'], G[name + '|T']
    return V[T], G[name + '|UV'], G[name + '|C'], G[name + '|N'][T]


def cockpit_mask(W, H):
    s = H / 720.0; yy, xx = np.mgrid[0:H, 0:W] + 0.5
    m = yy >= SAF['cockpitMask720p']['interiorBelowY'] * s
    for (a, b) in SAF['cockpitMask720p']['pillars']:
        ax, ay, bx, by = a[0] * W / 1280, a[1] * s, b[0] * W / 1280, b[1] * s
        t = np.clip(((xx - ax) * (bx - ax) + (yy - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
        m |= np.hypot(xx - (ax + t * (bx - ax)), yy - (ay + t * (by - ay))) <= SAF['cockpitMask720p']['pillarHalfWidthPx'] * s
    return m


def ellipse_mask(W, H):
    c, r = SAF['centreEllipse']['centre'], SAF['centreEllipse']['radii']; yy, xx = np.mgrid[0:H, 0:W] + 0.5
    return ((xx / W - c[0]) / r[0]) ** 2 + ((yy / H - c[1]) / r[1]) ** 2 <= 1


def hull_depth(cam):
    mn, mx = bl(SH['aabbMinUE']), bl(SH['aabbMaxUE']); lo, hi = np.minimum(mn, mx), np.maximum(mn, mx)
    corners = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])])
    quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    depth = np.full((cam.H, cam.W), np.inf); shade = np.zeros((cam.H, cam.W))
    lightd = np.array([0.4, -0.5, 0.75]); lightd /= np.linalg.norm(lightd)
    for q in quads:
        n = np.cross(corners[q[1]] - corners[q[0]], corners[q[2]] - corners[q[0]]); n /= np.linalg.norm(n)
        if n @ (corners[q[0]] - cam.eye) > 0:
            n = -n
        for tri in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
            acc = np.zeros((cam.H, cam.W, 1)); zbuf = np.full((cam.H, cam.W), np.inf)
            Pw = corners[list(tri)][None]
            def sh(a, z, zb=zbuf):
                return np.ones((len(z), 1))
            pc = cam.to_cam(Pw[0]); sx = (pc[:, 0] / pc[:, 2] / cam.tx + 1) * 0.5 * cam.W; sy = (1 - pc[:, 1] / pc[:, 2] / cam.ty) * 0.5 * cam.H
            X, Y = np.meshgrid(np.arange(cam.W) + 0.5, np.arange(cam.H) + 0.5)
            d = (sx[1] - sx[0]) * (sy[2] - sy[0]) - (sx[2] - sx[0]) * (sy[1] - sy[0])
            if abs(d) < 1e-9:
                continue
            l1 = ((X - sx[0]) * (sy[2] - sy[0]) - (sx[2] - sx[0]) * (Y - sy[0])) / d; l2 = ((sx[1] - sx[0]) * (Y - sy[0]) - (X - sx[0]) * (sy[1] - sy[0])) / d; l0 = 1 - l1 - l2
            m = (l0 >= 0) & (l1 >= 0) & (l2 >= 0); iz = 1 / pc[:, 2]; z = 1 / (l0 * iz[0] + l1 * iz[1] + l2 * iz[2])
            upd = m & (z < depth); depth[upd] = z[upd]; shade[upd] = 0.25 + 0.55 * max(0.0, float(n @ lightd))
    return depth, shade


# ------------------------------------------------------------------ effect state -> per-object shading
SHEATH, STREAK, RING, MOTE, BURST = (tris_of(n) for n in ('SM_FX_QuantumSheath', 'SM_FX_CruiseStreaks', 'SM_FX_ChargeRing', 'SM_FX_ChargeMotes', 'SM_FX_BurstCard'))
E = Q['emissive']; MO = Q['motion']; ZC = SH['centreZCm']


def smooth(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t)


def curves(state, p):
    if state == 'charge':
        return {'ring': p ** 1.5, 'motes': smooth(0.1, 0.9, p), 'sheath': 0.35 * p, 'streaks': 0.0}
    if state == 'cruise':
        return {'ring': 0.0, 'motes': 0.0, 'sheath': 1.0, 'streaks': 1.0}
    if state == 'exit':
        return {'ring': 0.0, 'motes': 0.0, 'sheath': (1 - p) ** 2, 'streaks': 1 - p}
    return {'ring': 0.0, 'motes': 0.0, 'sheath': 0.0, 'streaks': 0.0}


def render(cam, state, p, t, level, oneshot=None, ot=0.0, occl=None):
    gain = P['levels'][level]['gain']; acc = np.zeros((cam.H, cam.W, 3)); cv = curves(state, p); tint = COL['quantumLinear']
    if gain <= 0:
        return acc
    low = level == 'low'
    if cv['sheath'] > 0:
        V3, UV, C, N3 = SHEATH; k = E['sheath'] * gain * cv['sheath']
        vt = cam.eye - V3.mean(1); vt /= np.linalg.norm(vt, axis=1, keepdims=True); nt = N3.mean(1); nt /= np.linalg.norm(nt, axis=1, keepdims=True)
        fres = (1 - np.abs((vt * nt).sum(1))) ** Q['sheathFresnelPower']           # per-triangle edge term: faces seen head-on fade
        attrs = np.concatenate([UV, C[..., 2:3] * fres[:, None, None], N3], -1)
        def sh(a, z):
            tx = sample(TX['T_FX_SheathFlow'], a[:, 0] * 3.0, a[:, 1] * 2.0 - MO['sheathScrollPerS'] * t, True)
            return (tx * a[:, 2])[:, None] * k * tint
        raster(cam, V3, attrs, sh, acc, occl)
    if cv['streaks'] > 0:
        V3, UV, C, _ = STREAK; span = MO['streakSpanCm']; x0, x1 = Q['geometry']['frontXCm'], Q['geometry']['tailXCm']
        keep = np.ones(len(V3), bool) if not low else (C[:, 0, 1] < 0.5)
        V3 = V3[keep].copy(); UV = UV[keep]; C = C[keep]
        shift = ((t * MO['streakSpeedCmS'] / span + C[:, 0, 0]) % 1.0) * span
        cx = V3[:, :, 0].mean(1); nx = cx - shift; nx = np.where(nx < x1, nx + span, nx)
        V3[:, :, 0] += (nx - cx)[:, None]
        edge = np.array([smooth(x1, x1 + 600, c) * (1 - smooth(x0 - 300, x0, c)) for c in nx])
        k = E['streaks'] * gain * cv['streaks']; attrs = np.concatenate([UV, np.repeat(edge[:, None, None], 3, 1)], -1)
        def sh(a, z):
            return (sample(TX['T_FX_Streak'], a[:, 0], a[:, 1], False) * a[:, 2])[:, None] * k * tint
        raster(cam, V3, attrs, sh, acc, occl)
    if cv['ring'] > 0:
        V3, UV, C, _ = RING; s = 1.25 - 0.25 * p; c = np.array([Q['geometry']['ringXCm'], 0, Q['geometry']['effectCentreZCm']])
        V3 = c + (V3 - c) * np.array([1, s, s]); k = E['ring'] * gain * cv['ring']
        def sh(a, z):
            return sample(TX['T_FX_Ring'], a[:, 0], a[:, 1], False)[:, None] * k * COL['chargeCoreLinear']
        raster(cam, V3, UV, sh, acc, occl)
    if cv['motes'] > 0:
        V3, UV, C, _ = MOTE; keep = np.ones(len(V3), bool) if not low else (C[:, 0, 1] < 0.5)
        V3, UV, C = V3[keep], UV[keep], C[keep]; tw = 0.6 + 0.4 * np.sin(2 * math.pi * (t * 1.5 + C[:, 0, 0]))
        k = E['motes'] * gain * cv['motes']; attrs = np.concatenate([UV, np.repeat(tw[:, None, None], 3, 1)], -1)
        def sh(a, z):
            return (sample(TX['T_FX_Mote'], a[:, 0], a[:, 1], False) * a[:, 2])[:, None] * k * tint
        raster(cam, V3, attrs, sh, acc, occl)
    if oneshot:
        o = Q['states']['oneShots'][oneshot]; tex = TX[o['texture']]; fr = min(15, int(ot * o['fps'])); r_, c_ = divmod(fr, 4)
        k = (E['interrupt'] if oneshot == 'Interrupted' else E['burst']) * o['gain'] * gain; col = COL[o['tint']]
        V3, UV, C, _ = BURST
        ctr = V3.reshape(-1, 3).mean(0); vd = cam.eye - ctr; vd /= np.linalg.norm(vd)
        if abs(vd[0]) < 0.97:                                                # external views: the card faces the camera (billboard about its centre)
            rt = np.cross([0, 0, 1.0], vd); rt /= np.linalg.norm(rt); upv = np.cross(vd, rt); hs_ = Q['geometry']['burstCardHalfCm']
            quad = np.array([ctr - rt * hs_ + upv * hs_, ctr + rt * hs_ + upv * hs_, ctr + rt * hs_ - upv * hs_, ctr - rt * hs_ - upv * hs_])
            V3 = np.array([quad[[0, 1, 2]], quad[[0, 2, 3]]]); UV = np.array([[(0, 0), (1, 0), (1, 1)], [(0, 0), (1, 1), (0, 1)]], float)
        def sh(a, z):
            return sample(tex, (c_ + a[:, 0]) / 4.0, (r_ + a[:, 1]) / 4.0, False)[:, None] * k * col
        raster(cam, V3, UV, sh, acc, occl)
    return acc


# ------------------------------------------------------------------ statistics (cockpit, half resolution) and board frames
W, H = 640, 360
cockpit = Cam(bl(SH['pilotEyeUE']), bl(SH['pilotEyeUE']) + np.array([1000.0, 0, 0]), SH['cockpitFovDeg'], W, H)
CM = cockpit_mask(W, H); EM = ellipse_mask(W, H)


def stats(acc):
    dl = acc @ LUM; dl[CM] = 0.0
    return dl, {'mean': float(dl.mean()), 'p95': float(np.percentile(dl, 95)), 'ellipseMax': float(dl[EM].max()), 'maskedInteriorMax': 0.0,
                'rawInteriorMax': float((acc @ LUM)[CM].max())}


TIMELINES = {'charge': [('charge', i / 80.0, i / 10.0, None, 0) for i in range(81)],
             'cruise': [('cruise', 0.0, i / 10.0, None, 0) for i in range(21)],
             'exit': [('exit', i / 40.0, i / 10.0, None, 0) for i in range(41)],
             'CruiseStarted': [('cruise', 0.0, i / 10.0, 'CruiseStarted', i / 10.0) for i in range(9)],
             'ExitCompleted': [('none', 0.0, i / 10.0, 'ExitCompleted', i / 10.0) for i in range(11)],
             'Interrupted': [('none', 0.0, i / 20.0, 'Interrupted', i / 20.0) for i in range(11)]}
REPORT = {'assumption': 'linear display, exposure locked, additive emissive; r2 cockpit mask stands in for depth occlusion; 640x360 sampling',
          'targets': SAF['targets'], 'levels': {}}
for level in ('standard', 'low'):
    LR = {}
    for name, tl in TIMELINES.items():
        means, p95s, ell, prev, flash = [], [], 0.0, None, 0.0
        for (st, p, t, os_, ot) in tl:
            dl, s = stats(render(cockpit, st, p, t, level, os_, ot))
            means.append(s['mean']); p95s.append(s['p95']); ell = max(ell, s['ellipseMax'])
            if prev is not None:
                flash = max(flash, float((np.abs(dl - prev) >= 0.1).mean()))
            prev = dl
        dtv = tl[1][2] - tl[0][2]; lag = max(1, int(round(0.5 / dtv)))
        rate = max([abs(means[i + lag] - means[i]) for i in range(len(means) - lag)] or [0.0])
        LR[name] = {'samples': len(tl), 'stepS': dtv, 'meanMax': round(max(means), 5), 'meanAvg': round(float(np.mean(means)), 5), 'p95Max': round(max(p95s), 5),
                    'ellipseMax': round(ell, 6), 'rateOfMeanPer0_5s': round(rate, 5), 'flashAreaFractionMax': round(flash, 5)}
        print('FL_VIEW', level, name, LR[name], flush=True)
    REPORT['levels'][level] = LR
T_ = SAF['targets']; S_ = REPORT['levels']['standard']
REPORT['verdict'] = {'chargeMean': S_['charge']['meanMax'] <= T_['chargeMean'], 'cruiseMean': S_['cruise']['meanMax'] <= T_['cruiseMean'],
                     'cruiseP95': S_['cruise']['p95Max'] <= T_['cruiseP95'], 'exitCompletedPeakMean': S_['ExitCompleted']['meanMax'] <= T_['exitCompletedPeakMean'],
                     'interruptedPeakMean': S_['Interrupted']['meanMax'] <= T_['interruptedPeakMean'],
                     'rate': all(v['rateOfMeanPer0_5s'] <= T_['rateOfMeanPer0_5s'] for lv in REPORT['levels'].values() for v in lv.values()),
                     'centreEllipseZero': all(v['ellipseMax'] == 0.0 for lv in REPORT['levels'].values() for v in lv.values()),
                     'noFlash': all(v['flashAreaFractionMax'] < 0.25 for lv in REPORT['levels'].values() for v in lv.values())}
json.dump(REPORT, open(os.path.join(OUT, 'luminance.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('FL_VIEW_VERDICT', REPORT['verdict'], flush=True)
# board frames (full 1280 x 720): cockpit and external, standard level
W2, H2 = 1280, 720
ck = Cam(bl(SH['pilotEyeUE']), bl(SH['pilotEyeUE']) + np.array([1000.0, 0, 0]), SH['cockpitFovDeg'], W2, H2)
ex = Cam(bl(SH['externalEyeUE']), bl(SH['externalTargetUE']), SH['externalFovDeg'], W2, H2)
CM2 = cockpit_mask(W2, H2); hd, hs = hull_depth(ex)
rng = np.random.default_rng(7); stars = np.zeros((H2, W2)); idx = rng.integers(0, H2 * W2, 900); stars.flat[idx] = rng.uniform(0.15, 0.6, 900)
BG = np.array(P['atmosphere']['spaceBackgroundSRGB']) / 255.0


def to_srgb(x):
    x = np.clip(x, 0, 1); return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def lin(c):
    c = np.asarray(c, float); return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


FRAMES = [('charge_p50', 'charge', 0.5, 4.0, None, 0), ('charge_p100', 'charge', 1.0, 8.0, None, 0), ('cruise', 'cruise', 0.0, 1.3, None, 0),
          ('exit_p50', 'exit', 0.5, 2.0, None, 0), ('exit_completed', 'none', 0.0, 0.0, 'ExitCompleted', 0.25), ('interrupted', 'none', 0.0, 0.0, 'Interrupted', 0.12)]
for nm, st, p, t, os_, ot in FRAMES:
    a = render(ck, st, p, t, 'standard', os_, ot); a[CM2] = 0
    base = np.broadcast_to(lin(BG), (H2, W2, 3)) + stars[..., None] * 0.5; base = base.copy(); base[CM2] = lin([0.10, 0.11, 0.12])
    Image.fromarray((to_srgb(base + a) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, 'cockpit_%s.png' % nm))
    b = render(ex, st, p, t, 'standard', os_, ot, occl=hd)
    base = np.broadcast_to(lin(BG), (H2, W2, 3)) + stars[..., None] * 0.5; base = base.copy(); hm = np.isfinite(hd)
    base[hm] = (hs[hm][:, None] * np.array([0.42, 0.45, 0.47])) ** 2.2
    Image.fromarray((to_srgb(base + b) * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, 'external_%s.png' % nm))
    print('FL_VIEW_FRAME', nm, flush=True)
