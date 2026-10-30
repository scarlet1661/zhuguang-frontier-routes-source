# ART-FLIGHT-01 (Claude): CPU reference renderer for the atmosphere parameter sets in atmosphere.json (numpy, single scattering plus a
# documented multiple-scattering factor). It evaluates exactly the parameters handed to Codex (UE SkyAtmosphere units: km and 1/km) so the
# boards show what the numbers mean; it is NOT an Unreal render and makes no claim about UE's look.
#   density:  rayleigh exp(-h / HR), mie exp(-h / HM), absorption tent max(0, 1 - |h - tip| / halfWidth)
#   extinction = betaR * rhoR + (betaMs + betaMa) * rhoM + betaO * rhoO;  phase: Rayleigh 3/(16 pi)(1 + mu^2), Mie Cornette-Shanks (g)
#   radiance  = sum over the view ray of T(cam, x) * T(x, sun) * (betaR rhoR PR + betaMs rhoM PM) * (1 + multiScatter) * ds  (+ lit ground)
# Views per body: orbital limb, high altitude toward the surface, ground looking up (agri_world); the moon gets the views its candidate needs.
# Usage: python fl_atmo.py <atmosphere.json> <out dir>
import sys, os, json, math
import numpy as np
from PIL import Image

SRC, OUT = sys.argv[1], sys.argv[2]; os.makedirs(OUT, exist_ok=True)
ATM = json.load(open(SRC, encoding='utf-8'))


def ray_sphere(o, d, r):
    """Nearest / farthest intersection distances of rays o + t d with a centred sphere (nan where missed)."""
    b = (o * d).sum(-1); c = (o * o).sum(-1) - r * r; disc = b * b - c
    s = np.sqrt(np.where(disc >= 0, disc, np.nan))
    return -b - s, -b + s


def render(p, cam, look, up, fov_deg, sun_dir, res=(640, 360), steps=48, sun_steps=16, dirs=None):
    Rg = p['bottomRadiusKm']; Rt = Rg + p['atmosphereHeightKm']
    bR = np.array(p['rayleighScatteringPerKm']); HR = p['rayleighScaleHeightKm']
    bMs = np.array(p['mieScatteringPerKm']); bMa = np.array(p['mieAbsorptionPerKm']); HM = p['mieScaleHeightKm']; g = p['mieAnisotropy']
    bO = np.array(p['absorptionPerKm']); tip = p['absorptionTipAltitudeKm']; hw = max(p['absorptionHalfWidthKm'], 1e-6)
    alb = np.array(p['groundAlbedo']); ms = p['multiScatteringFactor']; sunI = p['sunIlluminance']
    W, H = res; cam = np.array(cam, float)
    if dirs is not None:                                                   # explicit view directions (ramps): one column
        D = np.asarray(dirs, float); D = D / np.linalg.norm(D, axis=-1, keepdims=True); W, H = 1, len(D)
    else:
        f = np.array(look, float); f /= np.linalg.norm(f)
        r = np.cross(f, up); r /= np.linalg.norm(r); u = np.cross(r, f)
        tx = math.tan(math.radians(fov_deg) / 2); ty = tx * H / W
        xs = (np.arange(W) + 0.5) / W * 2 - 1; ys = 1 - (np.arange(H) + 0.5) / H * 2
        X, Y = np.meshgrid(xs * tx, ys * ty)
        D = f[None, None] + X[..., None] * r + Y[..., None] * u; D /= np.linalg.norm(D, axis=-1, keepdims=True); D = D.reshape(-1, 3)
    O = np.broadcast_to(cam, D.shape)
    sun = np.array(sun_dir, float); sun /= np.linalg.norm(sun)
    t0, t1 = ray_sphere(O, D, Rt); tg0, _ = ray_sphere(O, D, Rg)
    t0 = np.where(np.isnan(t0), 0, np.maximum(t0, 0)); t1 = np.where(np.isnan(t1), 0, t1)
    hit_ground = ~np.isnan(tg0) & (tg0 > 0)
    tend = np.where(hit_ground, np.minimum(tg0, t1), t1); seg = np.maximum(tend - t0, 0)

    def dens(h):
        return np.exp(-h / HR), np.exp(-h / HM), np.maximum(0, 1 - np.abs(h - tip) / hw)

    def ext(h):
        a, b, c = dens(h)
        return a[..., None] * bR + b[..., None] * (bMs + bMa) + c[..., None] * bO

    mu = D @ sun; PR = 3 / (16 * math.pi) * (1 + mu ** 2)
    PM = 3 / (8 * math.pi) * (1 - g * g) * (1 + mu ** 2) / ((2 + g * g) * np.power(np.maximum(1 + g * g - 2 * g * mu, 1e-6), 1.5))
    L = np.zeros((D.shape[0], 3)); tau = np.zeros((D.shape[0], 3)); ds = seg / steps
    for i in range(steps):
        t = t0 + (i + 0.5) * ds; x = O + D * t[:, None]; h = np.linalg.norm(x, axis=-1) - Rg
        e = ext(h); tau_mid = tau + e * (ds[:, None] * 0.5)
        _, ts = ray_sphere(x, np.broadcast_to(sun, x.shape), Rt); tsg, _ = ray_sphere(x, np.broadcast_to(sun, x.shape), Rg)
        lit = np.isnan(tsg) | (tsg < 0)
        dss = np.where(np.isnan(ts), 0, ts) / sun_steps; taus = np.zeros_like(tau)
        for j in range(sun_steps):
            xs_ = x + sun * ((j + 0.5) * dss)[:, None]; taus += ext(np.linalg.norm(xs_, axis=-1) - Rg) * dss[:, None]
        a, b, _ = dens(h)
        sc = (a[:, None] * bR * PR[:, None] + b[:, None] * bMs * PM[:, None]) * (1 + ms)
        L += np.exp(-tau_mid) * np.exp(-taus) * sc * (lit[:, None] * ds[:, None]) * sunI
        tau = tau + e * ds[:, None]
    gp = O + D * tend[:, None]; n = gp / np.maximum(np.linalg.norm(gp, axis=-1, keepdims=True), 1e-9)
    cosg = np.clip(n @ sun, 0, None)
    _, tsg = ray_sphere(gp + n * 1e-4, np.broadcast_to(sun, gp.shape), Rt); dsg = np.where(np.isnan(tsg), 0, tsg) / sun_steps; tg = np.zeros_like(tau)
    for j in range(sun_steps):
        xs_ = gp + sun * ((j + 0.5) * dsg)[:, None]; tg += ext(np.linalg.norm(xs_, axis=-1) - Rg) * dsg[:, None]
    L += hit_ground[:, None] * np.exp(-tau) * np.exp(-tg) * alb * cosg[:, None] / math.pi * sunI
    space = ~hit_ground & (seg <= 0)
    return L.reshape(H, W, 3), space.reshape(H, W), hit_ground.reshape(H, W)


def tonemap(L, exposure):
    x = 1 - np.exp(-L * exposure)                                          # simple fixed-exposure curve, documented in the README
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(np.clip(x, 0, 1), 1 / 2.4) - 0.055)


meta = {}
for body, p in ATM['bodies'].items():
    for v in p['referenceViews']:
        Rg = p['bottomRadiusKm']; alt = v['altitudeKm']; el = math.radians(v['viewElevationDeg']); se = math.radians(v['sunElevationDeg']); sa = math.radians(v['sunAzimuthDeg'])
        cam = np.array([0.0, 0.0, Rg + alt]); look = np.array([math.cos(el), 0.0, math.sin(el)]); up = np.array([0.0, 0.0, 1.0])
        if abs(look[2]) > 0.999:
            up = np.array([1.0, 0.0, 0.0])
        sun = [math.cos(se) * math.cos(sa), math.cos(se) * math.sin(sa), math.sin(se)]
        L, space, ground = render(p, cam, look, up, v['fovDeg'], sun)
        img = tonemap(L, v['exposure'])
        img[space] = np.array(ATM['spaceBackgroundSRGB']) / 255.0
        name = '%s_%s' % (body, v['id'])
        Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8), 'RGB').save(os.path.join(OUT, name + '.png'))
        meta[name] = {'maxRadiance': float(L.max()), 'skyMeanSRGB': [round(float(c), 4) for c in img[~ground & ~space].mean(0)] if (~ground & ~space).any() else None,
                      'nan': int(np.isnan(L).sum())}
        print('FL_ATMO', name, meta[name], flush=True)
    # ramps (256 x 16, sRGB, same tone curve): ground sky by view elevation -2..90 deg (90 deg from the sun azimuth) and the orbital limb
    # by tangent altitude 0..atmosphere height (ray grazing the sphere at that altitude, seen from the first view's altitude)
    gv = [v for v in p['referenceViews'] if v['id'] == 'ground_up'][0]; Rg = p['bottomRadiusKm']
    se, sa = math.radians(gv['sunElevationDeg']), math.radians(gv['sunAzimuthDeg']); sun = [math.cos(se) * math.cos(sa), math.cos(se) * math.sin(sa), math.sin(se)]
    el = np.radians(np.linspace(-2, 90, 256)); az = sa + math.pi / 2
    dirs = np.stack([np.cos(el) * math.cos(az), np.cos(el) * math.sin(az), np.sin(el)], -1)
    Lg, sp, gr = render(p, [0, 0, Rg + gv['altitudeKm']], None, None, None, sun, dirs=dirs)
    rows = {'skyRampGround': (tonemap(Lg.reshape(-1, 3), gv['exposure']), 'view elevation -2 (left) .. 90 deg (right) at %.3f km, 90 deg from the sun azimuth' % gv['altitudeKm'])}
    ov = [v for v in p['referenceViews'] if v['id'] == 'orbit_limb'][0]; Rc = Rg + ov['altitudeKm']; H_ = p['atmosphereHeightKm']
    ht = np.linspace(0.0, H_, 256); dep = np.arccos(np.clip((Rg + ht) / Rc, -1, 1))
    se, sa = math.radians(ov['sunElevationDeg']), math.radians(ov['sunAzimuthDeg']); sun = [math.cos(se) * math.cos(sa), math.cos(se) * math.sin(sa), math.sin(se)]
    dirs = np.stack([np.cos(dep), np.zeros_like(dep), -np.sin(dep)], -1)
    Ll, sp, gr = render(p, [0, 0, Rc], None, None, None, sun, dirs=dirs)
    Ll = Ll.reshape(-1, 3); Ll[gr.reshape(-1)] = Ll[gr.reshape(-1)]                  # rays at ht 0 graze the ground; kept as rendered
    rows['limbRamp'] = (tonemap(Ll, ov['exposure']), 'tangent altitude 0 (left) .. %.0f km (right), seen from %.0f km' % (H_, ov['altitudeKm']))
    for rn, (vals, desc) in rows.items():
        strip = np.repeat(np.clip(vals, 0, 1)[None], 16, 0)
        fn = 'T_ATM_%s_%s.png' % (body, rn)
        Image.fromarray((strip * 255 + 0.5).astype(np.uint8), 'RGB').save(os.path.join(OUT, fn))
        meta['%s|%s' % (body, rn)] = {'file': fn, 'width': 256, 'height': 16, 'colorSpace': 'sRGB', 'meaning': desc, 'nan': int(np.isnan(vals).sum())}
json.dump(meta, open(os.path.join(OUT, 'atmo-render.json'), 'w', encoding='utf-8'), indent=1)
