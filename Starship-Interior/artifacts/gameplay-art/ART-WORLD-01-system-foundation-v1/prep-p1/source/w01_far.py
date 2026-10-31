# ART-WORLD-01-P0 (Claude): CPU far / mid layer renderer in TRUE scale and float64 - no preview scaling is needed for these layers because
# every ray is intersected analytically with the real spheres (system metres, the camera position subtracted in float64 first):
#   far   star-field catalogue (attitude only) + galactic band glow;
#   star  primary star disc (limb darkening) + small glare;
#   mid   bodies by true distance (far to near): albedo map in the body frame, Lambert from the star, night lights, cloud layer, limb /
#         twilight halo from the FLIGHT-01 limb ramp (agri_world) or the airless dust ramp (mining_moon), and the proposed parent body.
# Returns linear RGB plus per-pixel layer ids and distances, so near layers (port proxies, ship) composite in front by true depth.
# CPU concept only: single-scattering-like ramps, no Unreal SkyAtmosphere, no GPU.
import math
import numpy as np
from PIL import Image


def srgb_to_lin(a):
    a = np.asarray(a, float) / 255.0
    return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def lin_to_srgb8(x):
    x = np.clip(x, 0, 1)
    return (np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(x, 1 / 2.4) - 0.055) * 255 + 0.5).astype(np.uint8)


def tonemap(x, exposure):
    """the one display curve used for every composite (far numpy + near Blender linear): exposure, then a soft shoulder"""
    y = np.asarray(x, float) * exposure
    return np.where(y < 0.8, y, 0.8 + 0.2 * (1 - np.exp(-(y - 0.8) / 0.2)))


def load_map(path, lin=True):
    a = np.asarray(Image.open(path).convert('RGB' if lin else 'L'), float)
    return srgb_to_lin(a) if lin else a / 255.0


def sample_equirect(tex, lon, lat):
    h, w = tex.shape[:2]
    x = (lon + np.pi) / (2 * np.pi) * w - 0.5; y = (np.pi / 2 - lat) / np.pi * h - 0.5
    x0 = np.floor(x).astype(int); y0 = np.clip(np.floor(y).astype(int), 0, h - 1); fx = x - x0; fy = np.clip(y - np.floor(y), 0, 1)
    y1 = np.clip(y0 + 1, 0, h - 1); x1 = (x0 + 1) % w; x0 = x0 % w
    if tex.ndim == 3:
        fx, fy = fx[..., None], fy[..., None]
    return (tex[y0, x0] * (1 - fx) + tex[y0, x1] * fx) * (1 - fy) + (tex[y1, x0] * (1 - fx) + tex[y1, x1] * fx) * fy


def sample_ramp(ramp, u):
    """256 x 16 FLIGHT-01 ramp (row 8), u in 0..1 along x"""
    row = ramp[ramp.shape[0] // 2]; x = np.clip(u, 0, 1) * (row.shape[0] - 1); i = np.floor(x).astype(int); f = (x - i)[..., None]
    j = np.clip(i + 1, 0, row.shape[0] - 1)
    return row[i] * (1 - f) + row[j] * f


def camera_rays(rot, fov_h_deg, w, h, ss=1):
    """rot rows: right, up, forward (system axes). Returns (h*ss, w*ss, 3) unit rays"""
    tx = math.tan(math.radians(fov_h_deg) / 2); ty = tx * h / w
    xs = ((np.arange(w * ss) + 0.5) / (w * ss) * 2 - 1) * tx; ys = (1 - (np.arange(h * ss) + 0.5) / (h * ss) * 2) * ty
    X, Y = np.meshgrid(xs, ys)
    d = X[..., None] * rot[0] + Y[..., None] * rot[1] + rot[2]
    return d / np.linalg.norm(d, axis=-1, keepdims=True)


def project(rot, fov_h_deg, w, h, dirs):
    """unit directions -> pixel coords (x, y) and a front mask"""
    c = np.asarray(dirs) @ rot.T; tx = math.tan(math.radians(fov_h_deg) / 2); ty = tx * h / w
    front = c[..., 2] > 1e-6; z = np.where(front, c[..., 2], 1.0)
    return (c[..., 0] / z / tx + 1) / 2 * w, (1 - c[..., 1] / z / ty) / 2 * h, front


def splat_stars(img, rot, fov_h_deg, cat, gain):
    h, w = img.shape[:2]
    d = np.array([s['d'] for s in cat]); m = np.array([s['m'] for s in cat]); col = np.array([s['rgb'] for s in cat])
    x, y, front = project(rot, fov_h_deg, w, h, d)
    pix_deg = fov_h_deg / w
    for xi, yi, fr, mi, ci in zip(x, y, front, m, col):
        if not fr or xi < -4 or yi < -4 or xi > w + 4 or yi > h + 4:
            continue
        f = 10 ** (-0.4 * (mi - 1.0)) * gain; s = max(0.55, 0.5 + 0.3 * min(3.0, f ** 0.25)) * max(1.0, 0.03 / pix_deg)
        x0, x1, y0, y1 = max(0, int(xi - 3 * s)), min(w, int(xi + 3 * s) + 2), max(0, int(yi - 3 * s)), min(h, int(yi + 3 * s) + 2)
        if x0 >= x1 or y0 >= y1:
            continue
        yy, xx = np.mgrid[y0:y1, x0:x1]
        if yy.size:
            g = np.exp(-0.5 * (((xx + 0.5 - xi) / s) ** 2 + ((yy + 0.5 - yi) / s) ** 2)) * f / (2 * math.pi * s * s) * 2.2
            img[yy, xx] += g[..., None] * ci


def sphere_hit(o, d, c, r):
    """o: camera (float64 system); d: rays; returns t (nan = miss) and the closest-approach distance of each ray to the centre"""
    oc = o - c; b = d @ oc; cc = oc @ oc - r * r; disc = b * b - cc
    tca = -b; closest = np.sqrt(np.maximum(oc @ oc - tca * tca, 0))
    t = np.where(disc >= 0, -b - np.sqrt(np.maximum(disc, 0)), np.nan)
    t = np.where(t > 0, t, np.nan)
    return t, closest, tca


def render(scene, cam, w, h, ss=2):
    """scene: dict(star={pos, radius, rgb, limb}, bodies=[{id, centre, radius, frame(3x3 rows x,y=north,z), albedo, clouds?, night?, atmo?}],
    stars=catalogue, band={pole, sigma, gain}); cam: {pos, rot, fov}. Returns linear rgb (h, w, 3), layer id map, depth map (metres)"""
    o = np.asarray(cam['pos'], float); rot = np.asarray(cam['rot'], float); fov = cam['fov']
    d = camera_rays(rot, fov, w, h, ss); H_, W_ = d.shape[:2]
    img = np.zeros((H_, W_, 3)); lid = np.zeros((H_, W_), np.int16); depth = np.full((H_, W_), np.inf)
    band = scene.get('band')
    if band:
        bl = np.degrees(np.arcsin(np.clip(d @ np.asarray(band['pole']), -1, 1)))
        img += (band['gain'] * np.exp(-0.5 * (bl / band['sigma']) ** 2))[..., None] * np.array([0.85, 0.88, 1.0])
    star_img = np.zeros((h, w, 3)); splat_stars(star_img, rot, fov, scene['stars'], scene.get('starGain', 1.0))
    img += np.repeat(np.repeat(star_img, ss, 0), ss, 1)
    st = scene['star']; sp = np.asarray(st['pos'], float) - o; sd = np.linalg.norm(sp); su = sp / sd
    ang_r = math.asin(min(1.0, st['radius'] / sd)); cosang = np.clip(d @ su, -1, 1); ang = np.arccos(cosang)
    disc = ang < ang_r
    mu = np.sqrt(np.clip(1 - (ang / ang_r) ** 2, 0, 1))
    img += (disc * (1 - st['limb'] * (1 - mu)) * st['discRadiance'])[..., None] * np.asarray(st['rgb'])
    glare = st['glare'] * np.exp(-np.maximum(ang - ang_r, 0) / math.radians(st['glareDeg']))
    img += glare[..., None] * np.asarray(st['rgb']); lid[disc] = 1; depth[disc] = sd
    for i, b in enumerate(sorted(scene['bodies'], key=lambda b: -np.linalg.norm(np.asarray(b['centre']) - o))):
        c = np.asarray(b['centre'], float); r = b['radius']; t, closest, tca = sphere_hit(o, d, c, r)
        hit = ~np.isnan(t)
        sun_b = np.asarray(st['pos'], float) - c; sun_b /= np.linalg.norm(sun_b)
        irr = b.get('irradiance', st['irradiance'])
        ring = b.get('rings')
        if ring is not None:                                             # ring plane behind the planet first (far half), front half after the disc
            pole = np.asarray(ring['pole'], float); den = d @ pole
            with np.errstate(divide='ignore', invalid='ignore'):
                tr = ((c - o) @ pole) / den
            rp = o + d * np.where(np.isfinite(tr), tr, 0)[..., None]; rr = np.linalg.norm(rp - c, axis=-1)
            on = np.isfinite(tr) & (tr > 0) & (rr >= ring['inner']) & (rr <= ring['outer'])
            u = (rr - ring['inner']) / (ring['outer'] - ring['inner'])
            dens = np.clip(0.55 + 0.35 * np.sin(u * 37.0) * np.sin(u * 11.0 + 1.3) - 0.5 * np.exp(-((u - 0.62) / 0.03) ** 2), 0, 1) * ring['opacity']
            # planet shadow on the ring: ring point -> sun ray blocked by the planet
            v = rp - c; bsh = v @ sun_b; shadow = (bsh < 0) & (np.linalg.norm(v - bsh[..., None] * sun_b, axis=-1) < r)
            rcol = np.asarray(ring['rgb']) * irr / math.pi * 0.6 * (~shadow)[..., None]
            behind = on & (~hit | (tr > np.where(hit, t, np.inf)))
            img[behind] = img[behind] * (1 - dens[behind])[..., None] + rcol[behind] * dens[behind][..., None]
            front = on & hit & (tr < np.where(hit, t, np.inf))
        else:
            front = None
        a = b.get('atmo')
        if a is not None:                                                # limb / twilight halo for rays passing within the atmosphere
            hgt = closest - r; halo = (~hit) & (hgt < a['height']) & (tca > 0)
            if halo.any():
                pt = o + d[halo] * tca[halo][..., None]; n = (pt - c) / np.linalg.norm(pt - c, axis=-1, keepdims=True)
                day = np.clip((n @ sun_b + a['twilight']) / (a['twilight'] + 0.25), 0, 1) ** 1.5
                col = sample_ramp(a['limbRamp'], hgt[halo] / a['height']) * a['limbGain'] * day[..., None]
                img[halo] = img[halo] * (1 - np.clip(a['opacity'] * (1 - hgt[halo] / a['height']), 0, 1))[..., None] + col
        if not hit.any():
            continue
        p = o + d[hit] * t[hit][..., None]; n = (p - c) / r
        bn = n @ np.asarray(b['frame']).T                                # body frame coordinates (x prime meridian, y north)
        lon = np.arctan2(-bn[..., 2], bn[..., 0]); lat = np.arcsin(np.clip(bn[..., 1], -1, 1))
        alb = sample_equirect(b['albedo'], lon, lat)
        cmul = 1.0
        if b.get('detail') is not None:                                  # render-time high-frequency detail in body coordinates
            amul, cmul = b['detail'](bn); alb = alb * amul[..., None]
        lam = np.clip(n @ sun_b, 0, 1)
        if ring is not None:                                             # ring shadow on the planet (sun ray from the surface crosses the ring)
            pole = np.asarray(ring['pole'], float); dn = sun_b @ pole
            if abs(dn) > 1e-6:
                ts = ((c - p) @ pole) / dn; q = p + ts[..., None] * sun_b; qr = np.linalg.norm(q - c, axis=-1)
                lam = lam * np.where((ts > 0) & (qr >= ring['inner']) & (qr <= ring['outer']), 1 - 0.55 * ring['opacity'], 1.0)
        col = alb * lam[..., None] * irr / math.pi
        if b.get('clouds') is not None:
            cl = np.clip(sample_equirect(b['clouds'], lon, lat) * cmul, 0, 1)[..., None] * b['cloudOpacity']
            col = col * (1 - cl) + cl * lam[..., None] * irr / math.pi * 0.85
        if b.get('night') is not None:
            nightf = np.clip(-(n @ sun_b) * 6, 0, 1)
            col = col + (sample_equirect(b['night'], lon, lat) * nightf * b['nightGain'])[..., None] * np.array([1.0, 0.72, 0.38])
        if a is not None:                                                # aerial perspective toward the limb colour
            mu_v = np.clip(-(d[hit] * n).sum(-1), 0.02, 1); air = 1 - np.exp(-a['tau'] / mu_v)
            day = np.clip((n @ sun_b + a['twilight']) / (a['twilight'] + 0.25), 0, 1)
            col = col * (1 - air[..., None] * 0.6) + sample_ramp(a['limbRamp'], np.zeros(len(mu_v))) * (air * day * a['surfaceGain'])[..., None]
        img[hit] = col; lid[hit] = 10 + b['index']; depth[hit] = t[hit]
        if front is not None and front.any():
            img[front] = img[front] * (1 - dens[front])[..., None] + rcol[front] * dens[front][..., None]
    if ss > 1:
        img = img.reshape(h, ss, w, ss, 3).mean((1, 3))
        lid = lid.reshape(h, ss, w, ss)[:, 0, :, 0]; depth = depth.reshape(h, ss, w, ss).min((1, 3))
    return img, lid, depth
