# ART-WORLD-01-P1 (Claude, MAIN257): compositor of the Qinghe approach slice and the layer previews. Per pixel, in float64 and true scale:
#   far     P0 star field (attitude only) + primary star disc + the other bodies (P0 w01_far with mining_moon / warm_giant; rings OFF unless
#           the experimental layer is requested), body radiance x star colour;
#   mid     agri_world ground shell = sea-level sphere + the Qinghe plateau height map (ray-marched, refined by bisection); hidden where the
#           frozen terrain owns the ground (ownership square); cloud shell at 6 km (P0 cloud map, seen from above or below);
#   near    the Blender layer (frozen pad / Qinghe terrain / buoys / K-01) with its ray-length depth;
#   air     one aerial-perspective table (w01s_atmo, FLIGHT-01 parameters) hazes every layer at its own depth; layers are blended back to
#           front as a * (L(d) + T(d) c) + (1 - a) * behind, so a handoff never changes brightness by itself.
# Metrics per frame (data/slice-composites.json): terrain-owned pixels the near layer does not cover (holes), shell pixels in front of
# terrain (double surface), sky pixels under the ground skyline of their azimuth (horizon gaps), camera height / square / atmosphere,
# ground-solve counts, layer pixel counts.
# One display curve (P0 w01_scene.tonemap, exposure 2.2) + the P0 60 % white balance; CPU concept, not UE.
# Usage: python w01s_comp.py <source dir> <游戏 root> <work dir> <shots | seq | probes | layers> [comma-separated ids [part name]]
#        python w01s_comp.py <source dir> <游戏 root> <work dir> merge <shots | seq>     (joins slice-composites-<mode>-part-*.json)
import sys, os, json, math, hashlib, glob
import numpy as np
from PIL import Image, ImageDraw, ImageFont
SRC, ROOT, WORK, MODE = sys.argv[1:5]
sys.path.insert(0, SRC); sys.dont_write_bytecode = True
import w01_common as C, w01_far as F, w01_scene as SCN, w01s_atmo as A
P0 = os.path.join(ROOT, C.GA + 'ART-WORLD-01-system-foundation-v1/staging-p0')
W, H = 1280, 720; LW, LH = 320, 180
K = C.load_json(ROOT, C.AC, 'ART-WORLD-01-system-layers-main257.json'); SH = json.load(open(os.path.join(WORK, 'data', 'slice-shots.json'), encoding='utf-8'))
QH = json.load(open(os.path.join(WORK, 'data', 'qinghe-handoff.json'), encoding='utf-8')); RULE = QH['rule']
LAY = C.load_json(P0, 'data', 'system-layout.json'); LOC = {l['id']: l for l in LAY['baseline']['snapshot']['locations']}; FR_ = LOC['agri_surface']['frame']
O = np.array(FR_['origin']); RV, UV, BV = (np.array(FR_[k]) for k in ('right', 'up', 'back')); FV = -BV
STAR = np.array(K['fixedEpoch']['primaryStar']['centerMetres']); SUNCOL = np.array(K['fixedEpoch']['primaryStar']['colorLinear'])
ATM = C.load_json(ROOT, C.FLIGHT01, 'atmosphere.json')['bodies']['agri_world']; ATMO = A.Atmo(ATM)
scene = SCN.build(ROOT, P0); AGRI_B = next(b for b in scene['bodies'] if b['id'] == 'agri_world'); AG = np.array(AGRI_B['centre']); R = AGRI_B['radius']
EXT = QH['textures']['height']['extent_m']; HALF, BAND = RULE['squareHalf_m'], RULE['overlapBand_m']
MAPS = {}
for _k, _f in (('loaded', 'T_W01_qinghe_plateau_height.png'), ('unloaded', 'T_W01_qinghe_plateau_height_far.png')):
    _M = np.asarray(Image.open(os.path.join(WORK, 'textures', _f)), float) / 65535.0 * 4000.0; _n = _M.shape[0]
    _NZ = np.where(_M > 0.0); _CC = (np.arange(_n) + 0.5) / _n * 2 * EXT - EXT
    MAPS[_k] = (_M, float(_M.max()) + 2.0,                                 # the plateau never rises above R + HMAX
                float(max(np.abs(_CC[_NZ[0]]).max(), np.abs(_CC[_NZ[1]]).max())) + 2 * EXT / _n)   # half-size of the non-zero box (site metres)


def use_map(terrain_loaded):
    """terrain loaded: tucked shell + ownership mask; not loaded: the far-fill stand-in, no mask"""
    global HMAP, HMAX, EXT_NZ, NM
    HMAP, HMAX, EXT_NZ = MAPS['loaded' if terrain_loaded else 'unloaded']; NM = HMAP.shape[0]


use_map(True)
_R8 = np.asarray(Image.open(os.path.join(WORK, 'textures', 'T_W01_qinghe_region_albedo.png')), float)
REG = np.dstack([F.srgb_to_lin(_R8[..., :3]), _R8[..., 3] / 255.0]); NR = REG.shape[0]   # linear rgb + weight
CLOUD_ALT = 6000.0; CLOUD_OP = SCN.LOOK['agriCloudOpacity']
FONT = 'C:/Windows/Fonts/msyh.ttc'
OUT = os.path.join(WORK, 'frames'); os.makedirs(OUT, exist_ok=True)
sun_s = C.unit(STAR - O)


def hmap(x, y):
    c = (x + EXT) / (2 * EXT) * NM - 0.5; r = (EXT - y) / (2 * EXT) * NM - 0.5; inside = (c >= 0) & (c <= NM - 1) & (r >= 0) & (r <= NM - 1)
    c0 = np.clip(np.floor(c).astype(int), 0, NM - 2); r0 = np.clip(np.floor(r).astype(int), 0, NM - 2); fc = np.clip(c - c0, 0, 1); fr = np.clip(r - r0, 0, 1)
    v = (HMAP[r0, c0] * (1 - fc) + HMAP[r0, c0 + 1] * fc) * (1 - fr) + (HMAP[r0 + 1, c0] * (1 - fc) + HMAP[r0 + 1, c0 + 1] * fc) * fr
    return np.where(inside, v, 0.0)


def site_xy(p):
    v = p - O; return v @ RV, v @ FV


def rays(cam, w, h):
    return F.camera_rays(np.array(cam['rotation']), cam['fovHDeg'], w, h, 1).reshape(-1, 3)


GSTAT = {}


def _slab(p0, dp, ext):
    with np.errstate(divide='ignore', invalid='ignore'):
        ta, tb = (-ext - p0) / dp, (ext - p0) / dp
    inside = abs(p0) <= ext
    return (np.where(dp != 0, np.minimum(ta, tb), np.where(inside, -np.inf, np.inf)),
            np.where(dp != 0, np.maximum(ta, tb), np.where(inside, np.inf, -np.inf)))


def ground(o, d):
    """intersect the plateau shell: returns t (m, inf = miss), site x / y at the hit. Only the ray segment inside both the R + HMAX
    sphere and the non-zero box of the height map can meet the plateau; elsewhere the shell is the plain sea-level sphere."""
    oc = o - AG; b = d @ oc; c0 = oc @ oc
    disc_hi = b * b - (c0 - (R + HMAX) ** 2); disc_sea = b * b - (c0 - R * R); sq = np.sqrt(np.maximum(disc_hi, 0))
    t_in = np.where(disc_hi > 0, np.maximum(-b - sq, 0), np.inf); t_out = np.where(disc_hi > 0, -b + sq, -np.inf)
    t_sea = np.where(disc_sea > 0, -b - np.sqrt(np.maximum(disc_sea, 0)), np.inf); t_sea = np.where(t_sea > 0, t_sea, np.inf)
    x0, y0 = site_xy(o); lx, hx = _slab(x0, d @ RV, EXT_NZ); ly, hy = _slab(y0, d @ FV, EXT_NZ)
    s0 = np.maximum.reduce([t_in, lx, ly, np.zeros(len(d))]); s1 = np.minimum.reduce([t_out, t_sea, hx, hy])
    res = t_sea.copy(); idx = np.where(s1 > s0)[0]; S0, S1 = s0[idx], s1[idx]

    def above(t, ii):
        p = o + d[ii] * t[:, None]; x, y = site_xy(p); return np.linalg.norm(p - AG, axis=1) - (R + hmap(x, y))

    def sphere_t(ii, rad):
        bb = b[ii]; disc = bb * bb - c0 + rad * rad; t = -bb - np.sqrt(np.maximum(disc, 0))
        return np.where((disc >= 0) & (t > 0), t, np.nan)

    # 1) fixed point: intersect the sphere of radius R + h(hit), 8 iterations, then confirm no earlier crossing (ridge occlusion)
    t = S1.copy()
    for _ in range(8):
        p = o + d[idx] * np.nan_to_num(t, nan=0.0)[:, None]; x, y = site_xy(p); t_new = sphere_t(idx, R + hmap(x, y))
        t = np.where(np.isfinite(t_new), t_new, t)
    conv = np.isfinite(t) & (t >= S0 - 1.0) & (t <= S1 + 1.0)
    conv[conv] = np.abs(above(t[conv], idx[conv])) < 1.0
    for k in range(1, 17):
        cc = np.where(conv)[0]
        if not len(cc):
            break
        conv[cc] = above(S0[cc] + (t[cc] - S0[cc]) * (k / 17.0), idx[cc]) > -1.0
    res[idx[conv]] = t[conv]
    # 2) uniform march over the plateau segment (grazing rays at the horizon, occluding ridges) + bisection; no hit -> plain sphere
    jj = np.where(~conv)[0]; jdx = idx[jj]
    if len(jj):
        a0, a1 = S0[jj], S1[jj]; lo = a0.copy(); found = np.zeros(len(jj), bool); tf = np.full(len(jj), np.inf); n = 384
        for k in range(1, n + 1):
            sel = np.where(~found)[0]
            if not len(sel):
                break
            tt = a0[sel] + (a1[sel] - a0[sel]) * (k / n); hit = above(tt, jdx[sel]) <= 0
            tf[sel[hit]] = tt[hit]; found[sel[hit]] = True; lo[sel[~hit]] = tt[~hit]
        ok = np.where(found)[0]; lo_, hi_ = lo[ok], tf[ok]
        for _ in range(14):
            m = (lo_ + hi_) / 2; below = above(m, jdx[ok]) <= 0
            hi_ = np.where(below, m, hi_); lo_ = np.where(below, lo_, m)
        res[jdx[ok]] = hi_
    GSTAT['plateauSegment'] = int(len(idx)); GSTAT['fixedPoint'] = int(conv.sum()); GSTAT['marched'] = int(len(jj))
    p = o + d * np.where(np.isfinite(res), res, 0)[:, None]; x, y = site_xy(p)
    return res, x, y


def region(x, y):
    """regional albedo (linear rgb) and blend weight at site x / y (bilinear, same grid as the height)"""
    c = (x + EXT) / (2 * EXT) * NR - 0.5; r = (EXT - y) / (2 * EXT) * NR - 0.5; ok = (c >= 0) & (c <= NR - 1) & (r >= 0) & (r <= NR - 1)
    c0 = np.clip(np.floor(c).astype(int), 0, NR - 2); r0 = np.clip(np.floor(r).astype(int), 0, NR - 2); fc = np.clip(c - c0, 0, 1)[:, None]; fr = np.clip(r - r0, 0, 1)[:, None]
    v = (REG[r0, c0] * (1 - fc) + REG[r0, c0 + 1] * fc) * (1 - fr) + (REG[r0 + 1, c0] * (1 - fc) + REG[r0 + 1, c0 + 1] * fc) * fr
    return v[:, :3], np.where(ok, v[:, 3], 0.0)


def shell_rgb(p, sky_amb, x, y):
    """planet shell: albedo = lerp(P0 planet albedo x detail, Qinghe regional albedo, w); normal = sphere normal tilted by the height-map
    gradient (central differences over one texel), so the plateau and the relief beyond the terrain edge are shaded like terrain"""
    ns = (p - AG) / np.linalg.norm(p - AG, axis=1, keepdims=True); bn = ns @ np.asarray(AGRI_B['frame']).T
    lon = np.arctan2(-bn[:, 2], bn[:, 0]); lat = np.arcsin(np.clip(bn[:, 1], -1, 1)); alb = F.sample_equirect(AGRI_B['albedo'], lon, lat)
    amul, _ = AGRI_B['detail'](bn); alb = alb * amul[:, None]
    rg, w = region(x, y); alb = alb * (1 - w[:, None]) + rg * w[:, None]
    e = 2 * EXT / NM; gxh = (hmap(x + e, y) - hmap(x - e, y)) / (2 * e); gyh = (hmap(x, y + e) - hmap(x, y - e)) / (2 * e)
    n = ns - gxh[:, None] * RV - gyh[:, None] * FV; n /= np.linalg.norm(n, axis=1, keepdims=True)
    sT = ATMO.sun_T((p - AG) / 1000.0, sun_s); lam = np.clip(n @ sun_s, 0, 1) * (ns @ sun_s > -0.02)
    return alb * (lam[:, None] * SUNCOL * sT + sky_amb / math.pi)


def clouds(o, d, sky_amb):
    """cloud shell at R + 6 km: alpha, colour, depth (m) for the first crossing in front of the camera"""
    oc = o - AG; b = d @ oc; c0 = oc @ oc; rc = R + CLOUD_ALT; disc = b * b - (c0 - rc * rc); sq = np.sqrt(np.maximum(disc, 0))
    t1, t2 = -b - sq, -b + sq; t = np.where(t1 > 0, t1, t2); t = np.where((disc > 0) & (t > 0), t, np.inf)
    p = o + d * np.where(np.isfinite(t), t, 0)[:, None]; n = (p - AG) / np.linalg.norm(p - AG, axis=1, keepdims=True); bn = n @ np.asarray(AGRI_B['frame']).T
    lon = np.arctan2(-bn[:, 2], bn[:, 0]); lat = np.arcsin(np.clip(bn[:, 1], -1, 1))
    _, cm = AGRI_B['detail'](bn); a = np.clip(F.sample_equirect(AGRI_B['clouds'], lon, lat) * cm, 0, 1) * CLOUD_OP * np.isfinite(t)
    sT = ATMO.sun_T((p - AG) / 1000.0, sun_s); lam = np.clip(n @ sun_s, 0, 1)
    col = 0.85 * ((0.45 + 0.55 * lam)[:, None] * SUNCOL * sT + sky_amb / math.pi)
    return a, col, t


SKY = {}; DBG = {}


def sky_ambient():
    if 'v' not in SKY:
        up = C.unit(O - AG); rng = np.random.default_rng(7); v = rng.normal(size=(1500, 3)); v /= np.linalg.norm(v, axis=1, keepdims=True)
        v = np.where((v @ up)[:, None] < 0, v - 2 * (v @ up)[:, None] * up, v)
        dist, L, TT, tend = ATMO.ap_lut((O - AG) / 1000.0, v, sun_s, nb=48); SKY['v'] = (L[:, -1] * (2 * (v @ up))[:, None]).mean(0) * math.pi
    return SKY['v']


def compose(tag, cam, layers=('stars', 'star', 'agri', 'moon', 'giant'), rings=False, near=True, terrain=True):
    """terrain = False: the frozen terrain / facilities are not loaded - the near layer keeps only pixels within 100 m (ship, cockpit)
    and the shell uses the far-fill height without the ownership mask"""
    use_map(terrain)
    o = np.array(cam['position'], float); d = rays(cam, W, H); n_px = len(d)
    bg_scene = dict(scene, bodies=[dict(b, rings=(b.get('rings') if rings else None)) for b in scene['bodies'] if (b['id'] == 'mining_moon' and 'moon' in layers) or
                                    (b['id'] == 'warm_giant' and 'giant' in layers)], starGain=scene['starGain'] if 'stars' in layers else 0.0,
                    band=scene['band'] if 'stars' in layers else None)
    if 'star' not in layers:
        bg_scene['star'] = dict(scene['star'], discRadiance=0.0, glare=0.0)
    bg, lid, bdep = F.render(bg_scene, {'pos': o.tolist(), 'rot': cam['rotation'], 'fov': cam['fovHDeg']}, W, H, ss=1)
    bg = bg.reshape(-1, 3); lid = lid.reshape(-1)
    bg[lid >= 10] *= SUNCOL                                               # bodies lit by the 4000 K star (P0 left them untinted)
    sky_amb = sky_ambient(); cam_km = (o - AG) / 1000.0
    if 'agri' in layers:
        tg, gx, gy = ground(o, d); owned = np.isfinite(tg) & (np.maximum(np.abs(gx), np.abs(gy)) < HALF - BAND) & terrain
        ca, ccol, ct = clouds(o, d, sky_amb)
        dl = rays(cam, LW, LH); dist, Lin, TT, tend = ATMO.ap_lut(cam_km, dl, sun_s)
    else:
        tg = np.full(n_px, np.inf); owned = np.zeros(n_px, bool); gx = gy = np.zeros(n_px); ca = np.zeros(n_px); ccol = np.zeros((n_px, 3)); ct = np.full(n_px, np.inf); dist = None
    p = os.path.join(WORK, 'near', tag + '.npy')
    if near and os.path.isfile(p):
        nr = np.load(p).astype(np.float64).reshape(-1, 4); nd = np.load(os.path.join(WORK, 'near', tag + '_depth.npy')).astype(np.float64).reshape(-1)
    else:
        nr = np.zeros((n_px, 4)); nd = np.zeros(n_px)
    if not terrain:                                                       # unloaded: drop everything farther than the ship / cockpit
        nr = np.where((nd > 100.0)[:, None], 0.0, nr); nd = np.where(nd > 100.0, 0.0, nd)
    an = nr[:, 3]; cn = np.where(an[:, None] > 1e-6, nr[:, :3] / np.maximum(an[:, None], 1e-6), 0)
    # partly covered silhouette pixels whose single depth sample missed (0): take the farthest neighbouring depth, so far terrain edges get
    # the haze of their own distance instead of none
    nd2 = nd.reshape(H, W)
    for _ in range(2):
        miss = (nd2 <= 0) & (an.reshape(H, W) > 1e-6); pp = np.pad(nd2, 1)
        nb = np.max([pp[1 + dy:H + 1 + dy, 1 + dx:W + 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)], axis=0)
        nd2 = np.where(miss & (nb > 0), nb, nd2)
    nd = nd2.reshape(-1); dn = np.where(an > 1e-6, nd, np.inf)
    # pixel -> LUT ray (bilinear in the low-resolution grid) and AP at a depth
    px = np.arange(n_px) % W; py = np.arange(n_px) // W; gxl = (px + 0.5) / W * LW - 0.5; gyl = (py + 0.5) / H * LH - 0.5
    x0 = np.clip(np.floor(gxl).astype(int), 0, LW - 2); y0 = np.clip(np.floor(gyl).astype(int), 0, LH - 2); fx = np.clip(gxl - x0, 0, 1)[:, None]; fy = np.clip(gyl - y0, 0, 1)[:, None]

    def ap(depth_m):
        if dist is None:
            return np.zeros((n_px, 3)), np.ones((n_px, 3))
        dk = np.where(np.isfinite(depth_m), depth_m / 1000.0, 1e9); out_L = 0; out_T = 0
        for ix, iy, wgt in ((x0, y0, (1 - fx) * (1 - fy)), (x0 + 1, y0, fx * (1 - fy)), (x0, y0 + 1, (1 - fx) * fy), (x0 + 1, y0 + 1, fx * fy)):
            l_, t_ = A.Atmo.sample(dist, Lin, TT, iy * LW + ix, dk); out_L = out_L + l_ * wgt; out_T = out_T + t_ * wgt
        return out_L, out_T
    # back layer: ground shell (opaque, unless the frozen terrain owns it) or the sky / space background
    has_g = np.isfinite(tg) & ~owned
    pg = o + d * np.where(np.isfinite(tg), tg, 0)[:, None]; gcol = np.zeros((n_px, 3)); gcol[has_g] = shell_rgb(pg[has_g], sky_amb, gx[has_g], gy[has_g])
    Lb, Tb = ap(np.where(has_g, tg, np.inf)); back = Lb + Tb * np.where(has_g[:, None], gcol, bg)
    hole = owned & (an < 0.5)                                             # terrain-owned ground that the near layer does not cover
    if hole.any():                                                        # fallback: draw the shell there and count it
        gh = shell_rgb(pg[hole], sky_amb, gx[hole], gy[hole]); back[hole] = Lb[hole] + Tb[hole] * gh
    # middle layers sorted by depth: cloud (if in front of the back layer) and near
    cl_ok = ca > 1e-3
    cl_ok &= ct < np.where(has_g | hole, tg, np.inf)
    Lc, Tc = ap(np.where(cl_ok, ct, np.inf)); Ln, Tn = ap(dn)
    cl_rgb = Lc + Tc * ccol; nr_rgb = Ln + Tn * cn
    near_first = dn < np.where(cl_ok, ct, np.inf)
    res = back.copy()
    # far-most of the two first
    far_is_cloud = near_first & cl_ok
    res = np.where(far_is_cloud[:, None], ca[:, None] * cl_rgb + (1 - ca[:, None]) * res, res)
    res = an[:, None] * nr_rgb + (1 - an[:, None]) * res
    near_is_cloud = (~near_first) & cl_ok
    res = np.where(near_is_cloud[:, None], ca[:, None] * cl_rgb + (1 - ca[:, None]) * res, res)
    lin = res.reshape(H, W, 3) / SCN.WHITE_BALANCE
    img = Image.fromarray(F.lin_to_srgb8(F.tonemap(lin, SCN.EXPOSURE)))
    # ---------------------------------------------------------------- metrics
    dn_f = np.where(np.isfinite(dn), dn, 1e18)
    over = has_g & (an >= 0.5) & (tg < dn_f - np.maximum(1.0, 1e-3 * dn_f))  # shell in front of near geometry (double surface)
    terr = an >= 0.5                                                      # the complement of the hole test (an < 0.5)
    ground_near = terr & (dn_f > 100.0)                                   # terrain / pad, not the ship or cockpit
    surf = (ground_near | has_g | hole).reshape(H, W)                     # ground surfaces only (clouds overhead are not a horizon)
    gaps = gap_px = 0; shipmask = (terr & (dn_f <= 100.0)).reshape(H, W)
    if 'agri' in layers:
        # sky BELOW the ground skyline in world terms: bin every pixel by azimuth about the local vertical at the camera (half-pixel bins)
        # and flag sky pixels more than 1.5 pixels under the highest ground pixel of their bin (a rolled camera's image columns are not
        # vertical, so per-column tests would flag the notches of a jagged skyline)
        upc = (o - AG) / np.linalg.norm(o - AG); e1 = np.cross(upc, [0.0, 0.0, 1.0]); e1 = e1 / np.linalg.norm(e1) if np.linalg.norm(e1) > 1e-6 else np.array([1.0, 0, 0])
        e2 = np.cross(upc, e1); el = np.degrees(np.arcsin(np.clip(d @ upc, -1, 1))); az = np.degrees(np.arctan2(d @ e2, d @ e1))
        pix = cam['fovHDeg'] / W; b_ = np.floor((az + 180.0) / (0.5 * pix)).astype(np.int64); nb_ = int(360.0 / (0.5 * pix)) + 2
        g_ = surf.reshape(-1); sky = ~g_ & ~shipmask.reshape(-1)
        top = np.full(nb_, -np.inf); np.maximum.at(top, b_[g_], el[g_])
        gap = sky & (el < top[b_] - 1.5 * pix); gap_px = int(gap.sum()); gaps = int(len(np.unique(b_[gap])))
        DBG['gap'] = gap.reshape(H, W)
    DBG.update(surf=surf, ship=shipmask, has_g=has_g.reshape(H, W), owned=owned.reshape(H, W), an=an.reshape(H, W),
               dn=dn_f.reshape(H, W), tg=tg.reshape(H, W), hole=hole.reshape(H, W), ca=ca.reshape(H, W), ct=ct.reshape(H, W), cl_ok=cl_ok.reshape(H, W),
               Tb=Tb.reshape(H, W, 3), Lb=Lb.reshape(H, W, 3), Tc=Tc.reshape(H, W, 3), back=back.reshape(H, W, 3), res=res.reshape(H, W, 3), gx=gx.reshape(H, W) if 'agri' in layers else None, gy=gy.reshape(H, W) if 'agri' in layers else None)
    cx, cy = site_xy(o); cam_sea = float(np.linalg.norm(o - AG) - R); in_sq = bool(max(abs(cx), abs(cy)) < HALF)
    camera = {'aboveSeaLevel_m': round(cam_sea, 3), 'site_xy_m': [round(float(cx), 3), round(float(cy), 3)], 'inTerrainSquare': in_sq, 'terrainLoaded': bool(terrain),
              'aboveShell_m': None if (in_sq and terrain) else round(cam_sea - float(hmap(np.array([cx]), np.array([cy]))[0]), 3),   # loaded + inside: the terrain owns
              'belowCloudShell': cam_sea < CLOUD_ALT, 'insideAtmosphere': cam_sea < ATMO.Rt * 1000.0 - R}
    m = {'holes': int(hole.sum()), 'shellOverNear': int(over.sum()), 'horizonGapPixels': gap_px, 'horizonGapAzimuthBins': gaps, 'camera': camera, 'groundSolve': dict(GSTAT),
         'pixels': {'near': int(terr.sum()), 'shell': int(has_g.sum()), 'ownedByTerrain': int(owned.sum()), 'cloud': int((ca > 0.5).sum()), 'bodiesOther': int((lid >= 10).sum()),
                    'starDisc': int((lid == 1).sum())}, 'layers': list(layers), 'rings': rings,
         'pixelSha256': hashlib.sha256(np.asarray(img).tobytes()).hexdigest()}
    return img, m


def label(im, lines):
    d = ImageDraw.Draw(im); y = 10
    for i, t in enumerate(lines):
        f = ImageFont.truetype(FONT, 17 if i == 0 else 13); w = d.textlength(t, font=f)
        d.rectangle((10, y, 22 + w, y + f.size + 8), fill=(8, 10, 14)); d.text((16, y + 3), t, font=f, fill=(235, 238, 242) if i == 0 else (165, 172, 182)); y += f.size + 10
    return im


REC = {}
if MODE in ('shots', 'seq'):
    jobs = [(s['id'], s['camera'], s) for s in SH['shots']] if MODE == 'shots' else \
           [('SEQ_%s_%03d' % (v[:3], f_['frame']), f_[v], f_) for v in ('cockpit', 'external') for f_ in SH['sequence']['frames']]
    ONLY = set(sys.argv[5].split(',')) if len(sys.argv) > 5 else None
    for tag, cam, s in jobs:
        if ONLY and tag not in ONLY:
            continue
        img, m = compose(tag, cam)
        if MODE == 'shots':
            label(img, ['%s · %s · %s' % (tag, s['note'], {'cockpit': '座舱第一人称', 'default': '外部默认机位', 'dragged': '外部拖拽机位（非默认，单列）'}[cam.get('label', 'cockpit')]),
                        '海拔 %.0f m · 合成固定位姿（视觉测试输入，非飞行控制）' % s['altitudeAboveSeaLevel_m'], 'CPU 概念：真实比例；大气为 FLIGHT-01 参数的 CPU 估算；非 Unreal / GPU'])
        else:
            label(img, ['进近序列 · %s · 第 %d 帧 · 港上方 %.0f m' % ('座舱' if cam['view'] == 'cockpit' else '外部默认机位', s['frame'], s['altitudeAbovePortOrigin_m']),
                        'CPU 概念；非 Unreal / GPU'])
        img.save(os.path.join(OUT, tag + '.png'), optimize=True); REC[tag] = m
        print('W01S_COMP', tag, {k: m[k] for k in ('holes', 'shellOverNear', 'horizonGapPixels', 'groundSolve')}, flush=True)
    PART = sys.argv[6] if len(sys.argv) > 6 else None                    # a subset run writes its own part file (parallel processes)
    json.dump({'schema': 'world01-slice-composites/1', 'mode': MODE, 'frames': REC},
              open(os.path.join(WORK, 'data', 'slice-composites-%s%s.json' % (MODE, '-part-' + PART if PART else '')), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
elif MODE == 'merge':
    # merge the part files of one mode (argv[5]) into slice-composites-<mode>.json; every job of that mode must be present exactly once
    base = sys.argv[5]; parts = sorted(glob.glob(os.path.join(WORK, 'data', 'slice-composites-%s-part-*.json' % base)))
    want = [s['id'] for s in SH['shots']] if base == 'shots' else ['SEQ_%s_%03d' % (v[:3], f_['frame']) for v in ('cockpit', 'external') for f_ in SH['sequence']['frames']]
    for p in parts:
        fr_ = json.load(open(p, encoding='utf-8'))['frames']
        if set(fr_) & set(REC):
            raise SystemExit('duplicate frames across parts')
        REC.update(fr_)
    if sorted(REC) != sorted(want):
        raise SystemExit('merge incomplete: missing %s' % sorted(set(want) - set(REC))[:6])
    json.dump({'schema': 'world01-slice-composites/1', 'mode': base, 'frames': {k: REC[k] for k in want}, 'mergedFrom': [os.path.basename(p) for p in parts]},
              open(os.path.join(WORK, 'data', 'slice-composites-%s.json' % base), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
elif MODE == 'probes':
    # terrain loaded (tucked shell + ownership mask + frozen terrain) vs NOT loaded (far-fill stand-in, no mask): the visible change at the
    # load / unload moment, measured over the terrain-owned pixels of the loaded frame and over the whole frame
    for s in SH['probes']:
        img_l, m_l = compose(s['id'], s['camera']); own = DBG['owned'].copy()
        chb = np.maximum(np.abs(DBG['gx']), np.abs(DBG['gy'])); luma = np.asarray(img_l, float) @ [0.2126, 0.7152, 0.0722]
        ins, outs = own & (chb > HALF - 1000.0), DBG['has_g'] & (chb > HALF + 200.0) & (chb < HALF + 1200.0)   # 1 km bands either side of the edge
        edge_step = round(float(luma[outs].mean() - luma[ins].mean()), 3) if ins.sum() > 200 and outs.sum() > 200 else None
        img_u, m_u = compose(s['id'], s['camera'], terrain=False)
        a_l, a_u = np.asarray(img_l, float), np.asarray(img_u, float); dlt = np.abs(a_l - a_u).mean(-1)
        pop = {'ownedPixels': int(own.sum()), 'meanAbsSrgb8_owned': round(float(dlt[own].mean()), 3) if own.any() else None,
               'p99AbsSrgb8_owned': round(float(np.percentile(dlt[own], 99)), 3) if own.any() else None, 'meanAbsSrgb8_frame': round(float(dlt.mean()), 3),
               'meanLumaShiftSrgb8_owned': round(float(((a_u - a_l) @ [0.2126, 0.7152, 0.0722])[own].mean()), 3) if own.any() else None,
               'loadedEdgeStepLumaSrgb8': edge_step, 'edgeStepDefinition': 'loaded frame: mean sRGB luma of shell pixels 0.2-1.2 km outside the square minus terrain pixels within 1 km inside'}
        for im, tag_, lab in ((img_l, 'loaded', '冻结地形已加载（壳体内收 + 归属遮罩）'), (img_u, 'unloaded', '地形未加载：远景替身高度（无遮罩）')):
            label(im, ['%s · 交接探针（非玩法机位）· %s' % (s['id'], lab), '港上方 %.0f m · 视线指向港口原点 · FOV 52' % s['altitudeAbovePortOrigin_m'],
                       'CPU 概念；非 Unreal / GPU'])
            im.save(os.path.join(OUT, '%s-%s.png' % (s['id'], tag_)), optimize=True)
        REC[s['id']] = {'loaded': m_l, 'unloaded': m_u, 'pop': pop}
        print('W01S_COMP', s['id'], pop, m_l['holes'], m_l['shellOverNear'], flush=True)
    json.dump({'schema': 'world01-slice-composites/1', 'mode': MODE, 'frames': REC},
              open(os.path.join(WORK, 'data', 'slice-composites-probes.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
elif MODE == 'layers':
    # independently selectable layers, no near layer (no ship): from the OUT pose; true-FOV tiles and labelled magnified inspection tiles
    o = np.array(next(s for s in SH['shots'] if s['id'] == 'OUT-cp')['ship']['position'])
    B = {b['id']: b for b in scene['bodies']}; YUP = np.array([0.0, 1.0, 0.0])

    def look(dv, fov):
        f = C.unit(dv); r = C.unit(np.cross(f, YUP)); u = np.cross(r, f); return {'position': o.tolist(), 'rotation': [r.tolist(), u.tolist(), f.tolist()], 'fovHDeg': fov}

    nad = C.unit(AG - o); hz = C.unit((STAR - o) - ((STAR - o) @ nad) * nad)
    ang = lambda c, r: math.degrees(2 * math.asin(r / np.linalg.norm(np.asarray(c) - o)))
    g_ring = B['warm_giant']['rings']['outer'] if B['warm_giant'].get('rings') else 1.29e8
    tiles = [('LAY-star', ('stars', 'star'), False, look(STAR - o, 52.0), '恒星 + 星野（仅姿态）', 'true FOV 52'),
             ('LAY-agri', ('agri',), False, look(math.cos(math.radians(62)) * nad + math.sin(math.radians(62)) * hz, 52.0), '青禾行星：地表 / 云 / 大气（不含星野）', 'true FOV 52'),
             ('LAY-moon', ('moon',), False, look(np.array(B['mining_moon']['centre']) - o, ang(B['mining_moon']['centre'], B['mining_moon']['radius']) / 0.35),
              '矿业月体（单独层）', 'magnified inspection FOV'),
             ('LAY-giant', ('giant',), False, look(np.array(B['warm_giant']['centre']) - o, 2 * math.degrees(math.atan(g_ring / np.linalg.norm(np.array(B['warm_giant']['centre']) - o))) / 0.75),
              '母巨星，光环关闭（默认）', 'magnified inspection FOV'),
             ('LAY-giant-rings', ('giant',), True, None, '母巨星 + 光环（实验层，默认关闭；环影待审）', 'magnified inspection FOV'),
             ('LAY-all', ('stars', 'star', 'agri', 'moon', 'giant'), False, look(np.array(B['warm_giant']['centre']) - o, 52.0), '全部默认层（光环关）朝向母巨星', 'true FOV 52')]
    tiles[4] = tiles[4][:3] + (tiles[3][3],) + tiles[4][4:]
    prev = None
    for tag, lay, rg, cam, title, fovnote in tiles:
        img, m = compose(tag, cam, layers=lay, rings=rg, near=False)
        a = np.asarray(img, float)
        if tag == 'LAY-giant-rings':
            m['ringPixelsVsRingsOff'] = int((np.abs(a - prev).mean(-1) > 2.0).sum())
        if tag == 'LAY-giant':
            prev = a.copy()
        m['fovHDeg'] = cam['fovHDeg']; m['fovNote'] = fovnote
        m['angularDiameterDeg'] = {k: round(ang(B[k]['centre'], B[k]['radius']), 6) for k in ('mining_moon', 'warm_giant')}
        m['angularDiameterDeg']['agri_world'] = round(ang(AG, R), 4); m['angularDiameterDeg']['primary_star'] = round(ang(STAR, scene['star']['radius']), 6)
        label(img, ['%s · %s' % (tag, title), '%s %.4g° · 位于量子门（港上方 399 km）· 无近景层' % ('真实视场' if fovnote.startswith('true') else '放大检视视场（非玩法视场）', cam['fovHDeg']),
                    'CPU 概念；非 Unreal / GPU'])
        img.save(os.path.join(OUT, tag + '.png'), optimize=True); REC[tag] = m
        print('W01S_COMP', tag, m['pixels'], m.get('ringPixelsVsRingsOff'), flush=True)
    json.dump({'schema': 'world01-slice-composites/1', 'mode': MODE, 'frames': REC},
              open(os.path.join(WORK, 'data', 'slice-composites-layers.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('W01S_COMP_OK', MODE, len(REC), flush=True)
