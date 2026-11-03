# ART-COMBAT-08 (Claude): unannotated player frames of the rendezvous beacons, 720p and 1080p, from sim.json (rv_sim.py), beacons.json and
# the renders (rv_render.py). Seat frames rebuild the window of the real seat captures the way ART-COMBAT-06 dp_compose.py does (the helpers
# below are copied from it unchanged: window mask, star looks, drill card, threat mark, console figures) and lay the beacon render into the
# sky only; chase frames lay the render over the same star field. Numbers, sources and checks go to data/compose.json and rv-check.json.
# Usage: python rv_compose.py <游戏 root> <work dir>
import sys, os, json, math, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT, W = sys.argv[1:3]
SIM = json.load(open(os.path.join(W, 'data', 'sim.json'), encoding='utf-8')); BEA = json.load(open(os.path.join(W, 'data', 'beacons.json'), encoding='utf-8'))
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC')
sys.path.insert(0, os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-COMBAT-01-visual-integration-v1', 'source-p1')); sys.dont_write_bytecode = True
import c01_common as C
EV = 'Automation/Evidence/ShippingAcceptance/'
SIZES = {
    '1080': {'size': (1920, 1080), 's': 1.0, 'base': EV + '20261102-201920-playable273-encounter1080-2978f7fc/intercept-escaping.png', 'run': 'MAIN317 r5',
             'f': 1228.74441, 'vp': (960.0, 540.0), 'skyBottom': 704, 'L': ((0.7895863916694212, -196.49562488158034), (0.7448949043779399, -125.66709153961227)),
             'R': ((-0.7244665147055425, 2012.0148357680014), (-0.7684669359603447, 2082.229845239859)), 'tabs': (22, 14, 508, 82), 'oldCard': (795, 571, 1125, 646),
             'residue': (1425, 377, 1497, 405), 'digits': (435, 922, 610, 1011), 'bar': (731, 909, 931, 922),
             'installed': {'limited': EV + '20261103-120013-playable273-patch1080-767e3c72/patch-limited.png', 'enter': EV + '20261103-120013-playable273-patch1080-767e3c72/patch-arrival.png'}},
    '720': {'size': (1280, 720), 's': 2 / 3, 'base': EV + '20261102-212726-playable273-encounter720-a9dd0822/intercept-escaping.png', 'run': 'MAIN318 r3',
            'f': 819.1629399999999, 'vp': (640.0, 360.0), 'skyBottom': 469, 'L': ((0.7891645251299896, -130.6921870598976), (0.7452451786288832, -83.99945017493543)),
            'R': ((-0.7243656710783338, 1341.1027835015218), (-0.7686451450826188, 1387.626371696682)), 'tabs': (14, 10, 344, 56), 'oldCard': (530, 380, 750, 431),
            'digits': (290, 614, 406, 674), 'bar': (487, 606, 621, 614),
            'installed': {'limited': EV + '20261103-120131-playable273-patch720-f7840875/patch-limited.png', 'enter': EV + '20261103-120131-playable273-patch720-f7840875/patch-arrival.png'}}}
INK = {'Bg': (0x08, 0x14, 0x1A), 'Rule': (0x24, 0x40, 0x4A), 'Dim': (0x5E, 0x77, 0x7C), 'Main': (0xE8, 0xEF, 0xEC), 'Sub': (0xA9, 0xBC, 0xBA), 'Teal': (0x5E, 0xD3, 0xC5),
       'Warn': (0xFF, 0x9A, 0x4D), 'Error': (0xFF, 0x62, 0x5A)}
CARD = {'bottom': 708, 'height': 138, 'bg': (12, 25, 31), 'edge': (44, 64, 70), 'title': (236, 240, 240), 'teal': (86, 198, 185), 'ink': (11, 26, 31), 'dark': (17, 40, 46),
        'chamfer': 12, 'btnChamfer': 6, 'pad': 22, 'gap': 12, 'btnPad': 22}
BRK = {'rgb': (240, 78, 44), 'label': (214, 216, 218), 'labelPx1080': 21}
STAGE_TEXT = {'EnRoute': '轮机员前往检修台', 'Permission': '轮机员到岗 · 等待授权', 'Isolating': '隔离左推进', 'Isolated': '左推进已隔离', 'Bypassing': '接通应急旁路', 'Limited': '左推进限功运行'}
RESULT_TEXT = {'Patrol': '已进入巡逻区', 'MissedGate': '错过接应区', 'Intercepted': '已被截住'}
MOMENTS = ['far', 'near', 'enter']; VARS = ['A', 'B', 'C']
font = lambda w, px: ImageFont.truetype(os.path.join(FONTS, 'HarmonyOS_Sans_SC_%s.ttf' % w), max(6, int(round(px))))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
run, info, BUTTONS = {}, {}, {}


def check(k, ok, val=None):
    run[k] = bool(ok); info[k] = val


def samp(t):
    return min(SIM['samples']['A'], key=lambda s: abs(s['t'] - t))


def hud_state(s):
    """the installed drill HUD (WayfarerClientHUD.cpp 659-676, 730-740): status line and the offered decision commands"""
    if s['result'] != 'Pursuing': return RESULT_TEXT[s['result']], []
    status = STAGE_TEXT.get(s['stage']) or ('左推进受损 · 已配平' if s['balanced'] else '左推进受损')
    cmds = ['恢复双机全推' if s['balanced'] else '配平推力']
    if s['stage'] == 'Standby': cmds.append('派轮机员抢修')
    if s['stage'] == 'Permission': cmds.append('领用抢修包')
    if s['stage'] == 'Isolated': cmds.append('接通旁路')
    if s['stage'] != 'Limited': cmds.append('接手检修台')
    return status, cmds


def outputs(s):
    av = min(s['port'], s['stbd']) if s['balanced'] else None
    return {'portCap': s['port'], 'stbdCap': s['stbd'], 'port': av if av is not None else s['port'], 'stbd': av if av is not None else s['stbd']}


def limit(s):
    a = outputs(s)['port'] if s['balanced'] else (s['port'] + s['stbd']) / 2
    return 120.0 * (2 / 3 + a / 3)


# ---------------------------------------------------------------- copied from ART-COMBAT-06 dp_compose.py (unchanged)
def sky_mask(g):
    Wd, Ht = g['size']; yy, xx = np.mgrid[0:Ht, 0:Wd].astype(float); m = yy < g['skyBottom']
    for side in ('L', 'R'):
        (a1, b1), (a2, b2) = g[side]; xa, xb = a1 * yy + b1, a2 * yy + b2; lo, hi = np.minimum(xa, xb), np.maximum(xa, xb)
        m &= ~((xx >= lo - 1.5) & (xx <= hi + 1.5))
    x0, y0, x1, y1 = g['tabs']; m[y0:y1, x0:x1] = False
    return m


def real_stars(A, bg, sky, g):
    res = (A - bg).max(axis=2); pk = (res > 7) & sky
    lab = np.asarray(Image.fromarray((pk * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))) > 0
    far = sky.copy(); x0, y0, x1, y1 = g['oldCard']; far[y0 - 6:y1 + 6, x0 - 6:x1 + 6] = False
    peak = far & (res > 25) & (res >= np.asarray(Image.fromarray(np.clip(res, 0, 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))))
    ys, xs = np.nonzero(peak); P = np.stack([xs, ys], 1); keep = [i for i in range(len(P)) if (np.abs(P - P[i]).max(axis=1) <= 12).sum() <= 2]
    return [(A - bg)[ys[i], xs[i]].clip(0, 255) for i in keep], lab


def splat(E, x, y, c, sig):
    x0, y0 = int(x) - 3, int(y) - 3; yy, xx = np.mgrid[y0:y0 + 7, x0:x0 + 7]
    E[y0:y0 + 7, x0:x0 + 7] += np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * sig * sig))[..., None] * np.asarray(c)[None, None, :]


def rotm(yaw, pitch=0.0):
    cy, sy, cp, sp = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)), math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    return np.array([[cy, -sy, 0], [sy, cy, 0], [0, 0, 1.0]]) @ np.array([[cp, 0, -sp], [0, 1.0, 0], [sp, 0, cp]])


def seat_stars(g, R, dirs, looks, sky):
    Wd, Ht = g['size']; E = np.zeros((Ht, Wd, 3)); n = 0
    for d, c in zip(dirs, looks):
        q = R.T @ d
        if q[0] <= 0.05: continue
        x, y = g['vp'][0] + g['f'] * q[1] / q[0], g['vp'][1] - g['f'] * q[2] / q[0]
        if not (4 <= x < Wd - 4 and 4 <= y < Ht - 4) or not sky[int(y), int(x)]: continue
        splat(E, x, y, c, 0.6 * max(0.8, g['s'])); n += 1
    return E, n


def chase_space(size, cam, R, dirs, looks):
    Wd, Ht = size; E = np.full((Ht, Wd, 3), [5.0, 6.0, 8.0]); f, r_, u = C.basis(cam); fx = (Wd / 2) / math.tan(math.radians(cam['fovHDeg']) / 2)
    for d, c in zip(dirs, looks):
        q = R.T @ d; z = q @ f
        if z <= 0.05: continue
        x, y = Wd / 2 + (q @ r_) / z * fx, Ht / 2 - (q @ u) / z * fx
        if 4 <= x < Wd - 4 and 4 <= y < Ht - 4: splat(E, x, y, c, 0.6 * max(0.8, Wd / 1920))
    return np.clip(E, 0, 255)


def text_img(txt, w, px, SS_=4):
    f = font(w, px * SS_); bb = f.getbbox(txt); im = Image.new('L', (bb[2] - bb[0] + 4 * SS_, bb[3] - bb[1] + 4 * SS_), 0)
    ImageDraw.Draw(im).text((2 * SS_ - bb[0], 2 * SS_ - bb[1]), txt, fill=255, font=f); return im, SS_


def paste_alpha(A, al, col, X0, Y0):
    h, wdt = al.shape[:2]; Y1, X1 = min(A.shape[0], Y0 + h), min(A.shape[1], X0 + wdt); ys, xs = max(0, -Y0), max(0, -X0)
    A[Y0 + ys:Y1, X0 + xs:X1] = A[Y0 + ys:Y1, X0 + xs:X1] * (1 - al[ys:Y1 - Y0, xs:X1 - X0]) + np.array(col, float) * al[ys:Y1 - Y0, xs:X1 - X0]
    return (X0, Y0, X1, Y1)


def paste_text(A, txt, w, px, col, x, y, anchor='lt', shear=0.0):
    im, SS_ = text_img(txt, w, px)
    if shear:
        pad = int(abs(shear) * im.size[1]) + 2; big = Image.new('L', (im.size[0] + pad, im.size[1]), 0); big.paste(im, (pad if shear > 0 else 0, 0))
        im = big.transform(big.size, Image.AFFINE, (1, shear, -shear * im.size[1], 0, 1, 0), resample=Image.BICUBIC)
    wd, ht = im.size[0] / SS_, im.size[1] / SS_
    ox = x - (wd / 2 if anchor[0] == 'm' else (wd if anchor[0] == 'r' else 0)) - 2; oy = y - (ht / 2 if anchor[1] == 'm' else 0) - 2
    X0, Y0 = int(math.floor(ox)), int(math.floor(oy)); fx, fy = ox - X0, oy - Y0
    big = Image.new('L', (int(math.ceil(wd + 2)) * SS_, int(math.ceil(ht + 2)) * SS_), 0); big.paste(im, (int(round(fx * SS_)), int(round(fy * SS_))))
    al = np.asarray(big.resize((big.size[0] // SS_, big.size[1] // SS_), Image.BOX), float)[..., None] / 255
    return paste_alpha(A, al, col, X0, Y0)


def poly(A, pts, col, SS_=4, outline=None, width=1.0):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]; x0, y0 = int(min(xs)) - 4, int(min(ys)) - 4; x1, y1 = int(max(xs)) + 5, int(max(ys)) + 5
    im = Image.new('L', ((x1 - x0) * SS_, (y1 - y0) * SS_), 0); dr = ImageDraw.Draw(im); P = [((x - x0) * SS_, (y - y0) * SS_) for x, y in pts]
    if outline is None: dr.polygon(P, fill=255)
    else: dr.line(P + [P[0]], fill=255, width=max(1, int(round(width * SS_))), joint='curve')
    al = np.asarray(im.resize((x1 - x0, y1 - y0), Image.BOX), float)[..., None] / 255
    paste_alpha(A, al, col if outline is None else outline, x0, y0)


def chamfer(x0, y0, x1, y1, c):
    return [(x0 + c, y0), (x1, y0), (x1, y1 - c), (x1 - c, y1), (x0, y1), (x0, y0 + c)]


def card(A, s, status, cmds):
    Cd = CARD; f = font('Regular', 22 * s); widths = [f.getbbox(t)[2] - f.getbbox(t)[0] + 2 * Cd['btnPad'] * s for t in cmds]
    inner = max(sum(widths) + Cd['gap'] * s * max(0, len(cmds) - 1), font('Medium', 28 * s).getbbox(status)[2] + 0.0, 300 * s)
    x0 = 960 * s - inner / 2 - Cd['pad'] * s; x1 = 960 * s + inner / 2 + Cd['pad'] * s; y1 = Cd['bottom'] * s; y0 = y1 - Cd['height'] * s
    poly(A, chamfer(x0, y0, x1, y1, Cd['chamfer'] * s), Cd['bg']); poly(A, chamfer(x0, y0, x1, y1, Cd['chamfer'] * s), None, outline=Cd['edge'], width=1.0 * s)
    if not cmds:
        paste_text(A, status, 'Medium', 30 * s, Cd['title'], 960 * s, (y0 + y1) / 2, 'mm'); return (x0, y0, x1, y1)
    paste_text(A, status, 'Medium', 28 * s, Cd['title'], x0 + Cd['pad'] * s, y0 + 27 * s)
    by0, by1 = y0 + 66 * s, y0 + 111 * s; bx = x0 + Cd['pad'] * s; BUTTONS.clear()
    for t, w in zip(cmds, widths):
        BUTTONS[t] = [bx / s, by0 / s, (bx + w) / s, by1 / s]
        b = chamfer(bx, by0, bx + w, by1, Cd['btnChamfer'] * s); primary = t in ('派轮机员抢修', '领用抢修包', '接通旁路')
        if primary: poly(A, b, Cd['teal']); col = Cd['ink']
        else: poly(A, b, Cd['dark']); poly(A, b, None, outline=Cd['teal'], width=2 * s); col = Cd['teal']
        paste_text(A, t, 'Regular', 22 * s, col, bx + w / 2, (by0 + by1) / 2, 'mm'); bx += w + Cd['gap'] * s
    return (x0, y0, x1, y1)


def behind_arrow(A, s, x, y, lines):
    w, h, t = 15 * s, 13 * s, 4 * s
    poly(A, [(x - w, y - h), (x, y), (x + w, y - h), (x + w, y - h + t), (x, y + t), (x - w, y - h + t)], BRK['rgb'])
    return [paste_text(A, ln, 'Regular', BRK['labelPx1080'] * s, BRK['label'], x + 34 * s, y - 34 * s + i * 21 * s) for i, ln in enumerate(lines)]


def fit_digits(capture, g):
    x0, y0, x1, y1 = g['digits']; L = capture.mean(axis=2); tgt = L[y0 - 6:y1 + 7, x0 - 6:x1 + 7] > 150; best = None
    for px in np.arange(0.95, 1.30, 0.025) * (y1 - y0):
        for sh in (0.10, 0.13, 0.16, 0.19, 0.22):
            A = np.zeros(tgt.shape + (3,)); paste_text(A, '120', 'Regular', px, (255, 255, 255), 0, 0, shear=sh)
            m = A[..., 0] > 150; ys, xs = np.nonzero(m)
            if not len(ys): continue
            dx, dy = 6 - xs.min(), 6 - ys.min(); B_ = np.zeros_like(m); yy, xx = ys + dy, xs + dx; ok = (yy < m.shape[0]) & (xx < m.shape[1]); B_[yy[ok], xx[ok]] = True
            iou = (B_ & tgt).sum() / max(1, (B_ | tgt).sum())
            if best is None or iou > best[0]: best = (iou, px, sh)
    return {'iou': best[0], 'px': best[1], 'shear': best[2], 'ox': x0, 'oy': y0}


def erase(A, box):
    x0, y0, x1, y1 = box; l, r = A[y0:y1, x0 - 1], A[y0:y1, x1]; w = (np.arange(x0, x1) - (x0 - 1)) / (x1 - x0 + 1)
    A[y0:y1, x0:x1] = l[:, None] * (1 - w[None, :, None]) + r[:, None] * w[None, :, None]


def console(A, s, g, fit, speed, lim, out):
    x0, y0, x1, y1 = g['digits']; erase(A, (x0 - 4, y0 - 4, x1 + 6, y1 + 5))
    tmp = np.zeros((int(fit['px'] * 2), int(fit['px'] * 4), 3)); paste_text(tmp, '%.0f' % speed, 'Regular', fit['px'], (255, 255, 255), 0, 0, shear=fit['shear'])
    m = tmp[..., 0]; ys, xs = np.nonzero(m > 1); al = (m[ys.min():ys.max() + 1, xs.min():xs.max() + 1] / 255.0)[..., None]
    paste_alpha(A, al, INK['Main'], fit['ox'], fit['oy'])
    bx0, by0, bx1, by1 = g['bar']; A[by0:by1 + 1, bx0:bx1 + 1] = INK['Rule']; A[by0:by1 + 1, bx0:int(round(bx0 + (bx1 - bx0) * min(1.0, speed / 180.0)))] = INK['Main']
    k = (bx1 - bx0) / 188.0; cx = lambda X: bx0 + (X - 300) * k; cy = lambda Y: by0 + (Y - 98) * k * 1.04; sh = fit['shear']; touched = [(x0 - 4, y0 - 4, x1 + 6, y1 + 5), (bx0, by0, bx1 + 1, by1 + 1)]
    if lim < 180: touched.append(paste_text(A, '上限 %.0f' % lim, 'Regular', 26 * 0.75 * k * 1.33, INK['Warn'], cx(300), cy(136), 'lm', shear=sh))
    for i, (lab, side) in enumerate((('左推', 'port'), ('右推', 'stbd'))):
        Y = cy(178 + 34 * i); cap = out[side + 'Cap']; val = out[side]; dmg = cap < 1.0 - 1e-9
        touched.append(paste_text(A, lab, 'Regular', 23 * 0.75 * k * 1.33, INK['Warn'] if dmg else INK['Sub'], cx(300), Y, 'lm', shear=sh))
        X0, X1 = int(round(cx(356))), int(round(cx(428))); hh = max(2, int(round(5 * k))); Y0, Y1 = int(round(Y - hh)), int(round(Y + hh))
        A[Y0:Y1, X0:X1] = INK['Rule']
        if dmg: A[Y0:Y1, int(round(X0 + (X1 - X0) * cap)):X1] = np.array(INK['Error']) * 0.45 + np.array(INK['Bg']) * 0.55
        if val > 0: A[Y0:Y1, X0:int(round(X0 + (X1 - X0) * val))] = INK['Warn'] if dmg else INK['Main']
        touched.append((X0, Y0, X1, Y1))
        touched.append(paste_text(A, '%.0f%%' % (100 * val), 'Regular', 23 * 0.75 * k * 1.33, INK['Warn'] if dmg else INK['Main'], cx(488), Y, 'rm', shear=sh))
    return touched


# ---------------------------------------------------------------- beacon layer
def layer(path):
    """Cycles film_transparent RGBA: opaque surfaces keep straight alpha, additive lamps and halos keep their light at alpha 0"""
    R1 = np.asarray(Image.open(path).convert('RGBA')).astype(float); al = R1[..., 3:] / 255
    return np.where(al > 0, R1[..., :3] * al, R1[..., :3]), al


# ================================================================= compose
os.makedirs(os.path.join(W, 'player'), exist_ok=True)
OUT = {'generator': 'rv_compose.py', 'images': {}, 'sizes': {}}
CH = BEA['cameras']['chase']
for r, g in SIZES.items():
    s = g['s']; path = os.path.join(LAB, *g['base'].split('/')); capture = np.asarray(Image.open(path).convert('RGB')).astype(float); base = capture.copy()
    if 'residue' in g:
        x0, y0, x1, y1 = g['residue']; wts = (np.arange(x0, x1) - (x0 - 1)) / (x1 - x0 + 1)
        base[y0:y1, x0:x1] = capture[y0:y1, x0 - 1][:, None] * (1 - wts[None, :, None]) + capture[y0:y1, x1][:, None] * wts[None, :, None]
    sky = sky_mask(g); bg = np.asarray(Image.fromarray(base.astype(np.uint8)).filter(ImageFilter.MedianFilter(9))).astype(float)
    looks, starmask = real_stars(base, bg, sky, g); clean = base.copy(); kill = starmask & sky; clean[kill] = bg[kill]
    if r == '1080':
        probe = np.random.default_rng(1).normal(size=(20000, 3)); probe /= np.linalg.norm(probe, axis=1)[:, None]
        fx = [(q[0] > 0.05) and abs(1228.74 * q[1] / q[0]) < 956 and abs(1228.74 * q[2] / q[0]) < 536 and sky[int(540 - 1228.74 * q[2] / q[0]), int(960 + 1228.74 * q[1] / q[0])] for q in probe]
        NSTAR = int(round(len(looks) / max(1e-3, np.mean(fx)))); LOOKS = looks
    rng = np.random.default_rng(318); dirs = rng.normal(size=(NSTAR, 3)); dirs /= np.linalg.norm(dirs, axis=1)[:, None]; lk = [LOOKS[i % len(LOOKS)] for i in range(NSTAR)]
    fit = fit_digits(capture, g)
    OUT['sizes'][r] = {'seatBase': g['base'], 'seatBaseSha256': sha(path), 'run': g['run'], 'digitFit': fit, 'stars': NSTAR}
    for key in MOMENTS:
        fr0 = BEA['frames']['seat-%s-A-%s.png' % (key, r)]; sm = samp(fr0['t']); R = rotm(sm['yaw'], sm['pitch']); status, cmds = hud_state(sm); out = outputs(sm); lim = limit(sm)
        gp = R.T @ (np.array(sm['rp']) - np.array(sm['hp'])) * 100.0; rng_m = sm['range']; opening = float((np.array(sm['hv']) - np.array(sm['rv'])) @ ((np.array(sm['hp']) - np.array(sm['rp'])) / rng_m))
        lines = ['%.1f km' % (rng_m / 1000.0), '%s %.0f m/s' % ('拉开' if opening >= 0 else '逼近', abs(opening))]
        E, nstars = seat_stars(g, R, dirs, lk, sky); window = 255 - (255 - clean) * (255 - np.clip(E * sky[..., None], 0, 255)) / 255
        space = chase_space(g['size'], CH, R, dirs, lk)
        for var in VARS:
            # ---------------- seat: beacons only in the sky, then the drill card, the console figures and the threat mark (as ART-COMBAT-06)
            fr = BEA['frames']['seat-%s-%s-%s.png' % (key, var, r)]; prem, al = layer(os.path.join(W, 'renders', 'seat-%s-%s-%s.png' % (key, var, r)))
            m = sky[..., None]; A = window * (1 - al * m) + prem * m
            cb = card(A, s, status, cmds); touched = console(A, s, g, fit, sm['speed'], lim, out)
            xy, z = C.project(C.cam_seated(), gp, g['size']); gx, gy = xy[0]
            brg = abs(math.degrees(math.atan2(gp[1], gp[0]))); mk = ('behind', max(1290.0, 1240 + 600 * math.sin(math.radians(brg))) * s, g['skyBottom'] - 40 * s)
            assert not (z[0] > 0 and 0 <= gx < g['size'][0] and 0 <= gy < g['skyBottom']), 'the interceptor is astern in every frame'
            boxes = behind_arrow(A, s, mk[1], mk[2], lines)
            img = np.clip(np.round(A), 0, 255).astype(np.uint8); name = 'seat-%s-%s-%s.png' % (key, var, r); Image.fromarray(img).save(os.path.join(W, 'player', name))
            vis = []
            for L in fr['lamps']:
                x, y = L['lampPx'][:2]; inside = 0 <= x < g['size'][0] and 0 <= y < g['size'][1]
                vis.append({'side': L['side'], 'xy': [x, y], 'inFrame': inside, 'inSky': bool(inside and sky[int(y), int(x)]),
                            'underCard': bool(inside and cb[0] <= x <= cb[2] and cb[1] <= y <= cb[3]), 'lod': L['lod'], 'farPx': L['farPx'], 'intensity': L['shownIntensity']})
            OUT['images'][name] = {'view': 'seat', 'moment': key, 'variant': var, 'size': r, 't': sm['t'], 'zoneM': fr['zoneDistanceM'], 'status': status, 'commands': cmds,
                                   'speed': sm['speed'], 'card': list(cb), 'marker': [mk[0], float(mk[1]), float(mk[2])], 'labels': lines, 'lamps': vis, 'stars': nstars}
            # ---------------- chase: the render over the same star field (no drill panel; the installed panel sits top left, see rv_sheets.py)
            fr = BEA['frames']['chase-%s-%s-%s.png' % (key, var, r)]; prem, al = layer(os.path.join(W, 'renders', 'chase-%s-%s-%s.png' % (key, var, r)))
            A = prem + space * (1 - al); img = np.clip(np.round(A), 0, 255).astype(np.uint8); name = 'chase-%s-%s-%s.png' % (key, var, r)
            Image.fromarray(img).save(os.path.join(W, 'player', name))
            vis = [{'side': L['side'], 'xy': L['lampPx'][:2], 'inFrame': 0 <= L['lampPx'][0] < g['size'][0] and 0 <= L['lampPx'][1] < g['size'][1], 'lod': L['lod'],
                    'farPx': L['farPx'], 'intensity': L['shownIntensity']} for L in fr['lamps']]
            OUT['images'][name] = {'view': 'chase', 'moment': key, 'variant': var, 'size': r, 't': sm['t'], 'zoneM': fr['zoneDistanceM'], 'lamps': vis, 'ship': fr['ship']}
        print(r, key, sm['t'], status, cmds, 'speed %.1f' % sm['speed'], 'zone %.0f m' % fr['zoneDistanceM'])

# ================================================================= installed drill camera (evidence: where the zone falls in the real captures)
INST = BEA['installedCamera']; OUT['installed'] = {}
for r, g in SIZES.items():
    for key, rel in g['installed'].items():
        t = SIM['shipping']['limited'] if key == 'limited' else SIM['shipping']['arrival']; sm = samp(t); R = rotm(sm['yaw'], sm['pitch'])
        cam = {'eyeUe': (R.T @ np.array(INST['eyeInertialCm'])).tolist(), 'lookUe': (R.T @ np.array(INST['focusInertialCm'])).tolist(), 'fovHDeg': INST['fovHDeg']}
        zone = R.T @ (np.array(SIM['gate']['centre']) - np.array(sm['hp'])) * 100.0
        pts = {'centre': zone, 'left': zone + [0, -3800.0, 276.0], 'right': zone + [0, 3800.0, 276.0]}
        xy, z = C.project(cam, np.array(list(pts.values())), g['size'])
        f_, r_, u_ = C.basis(cam); d = zone - cam['eyeUe']; off = math.degrees(math.atan2(d @ r_, d @ f_))
        OUT['installed']['%s-%s' % (key, r)] = {'capture': rel, 'sha256': sha(os.path.join(LAB, *rel.split('/'))), 't': sm['t'], 'zoneM': float(np.linalg.norm(zone) / 100.0),
                                               'px': {k: [float(a), float(b)] for k, (a, b) in zip(pts, xy)}, 'zoneYawFromAxisDeg': off, 'halfFovDeg': INST['fovHDeg'] / 2}
# zone bearing from the installed camera's axis over the whole approach (1080)
track = []
for sm in SIM['samples']['A'][::25]:
    R = rotm(sm['yaw'], sm['pitch']); cam = {'eyeUe': (R.T @ np.array(INST['eyeInertialCm'])).tolist(), 'lookUe': (R.T @ np.array(INST['focusInertialCm'])).tolist(), 'fovHDeg': 64.0}
    zone = R.T @ (np.array(SIM['gate']['centre']) - np.array(sm['hp'])) * 100.0; xy, z = C.project(cam, np.array([zone + [0, -3800.0, 276.0], zone + [0, 3800.0, 276.0]]), (1920, 1080))
    track.append({'t': sm['t'], 'zoneM': float(np.linalg.norm(zone) / 100.0), 'leftX': float(xy[0][0]), 'rightX': float(xy[1][0])})
OUT['installedTrack'] = track
first = next((p for p in track if 0 <= p['rightX'] < 1920), None); OUT['installedFirstInFrame'] = first

# ================================================================= hooks (engineering fields; board rv-04 reads 'table')
V = BEA['variants']; RH = BEA['rhythm']
HOOKS = {'schema': 'ART-COMBAT-08 rendezvous-beacons/1', 'recommended': 'C',
         'zone': {'centre': 'Field.Patrol', 'radius': 'Field.PatrolRadius', 'drill': {'patch': [4600.0, 0.0, 0.0], 'limp / escort': [2180.0, 0.0, 0.0], 'radiusM': 38.0},
                  'trigger': 'PointDistToSegment(Patrol, previous hauler, hauler) <= PatrolRadius -> Result Patrol (WayfarerPursuit.cpp 297-300, unchanged)'},
         'references': [{'id': 'range/patrol/0/left', 'offsetTimesR': [0, -1, 0], 'installed': True}, {'id': 'range/patrol/0/right', 'offsetTimesR': [0, 1, 0], 'installed': True},
                        {'id': 'range/patrol/0/top', 'offsetTimesR': [0, 0, 1], 'installed': False}],
         'frame': 'drill inertial metres (+X start heading, +Y right, +Z up); FromShipCm = Attitude.UnrotateVector((World - Hauler) x 100) as installed',
         'mesh': 'SM_MK_NavBuoy_LOD0 / LOD1 and SM_MK_BuoyFarCard (ART-FLIGHT-01 staging-p1, unchanged); upright in the inertial frame as installed',
         'tint': {'A': [list(l[2]) for l in V['A']['lamps']], 'C': [1.0, 1.0, 1.0], 'appliesTo': 'every material of the buoy (lamp, band, far sprite) - the installed Tint parameter'},
         'rhythm': {'installed': RH['installed'], 'proposal': {**RH['occulting'], 'clock': 'P.Elapsed (drill clock, as installed)', 'sync': 'all refuge lamps in step, no per-slot offset'}},
         'farCard': {'installedMinPx': V['A']['farMinPx'], 'proposalMinPx': V['C']['farMinPx'], 'maxPx': BEA['lod']['farMaxPx'], 'formula': 'clamp(400 / cm-per-px, min, 14) px, refuge refs only'},
         'lod': BEA['lod'],
         'states': [{'state': 'guide', 'when': 'Run.TwinDrive.IsSet() && Field.Patrol.IsSet() && Run.Result == Pursuing', 'lamps': 'occulting: 0 for the first 0.3 s of every 1.2 s, else 6'},
                    {'state': 'entered', 'when': 'Run.Result == Patrol', 'lamps': 'steady 6 - set explicitly: the drill clock stops at the result, so the installed lamps freeze in whatever phase they had'},
                    {'state': 'missed', 'when': 'Run.Result == MissedGate', 'lamps': 'steady 1 (base), no rhythm'},
                    {'state': 'paused / other results', 'when': 'P.Paused, Intercepted, LostContact', 'lamps': 'hold (clock frozen, as installed)'}],
         'slots': 'PlaceBuoys drives 6 slots (lane gates at or behind the ship in 0..3, refuge pair in 4..5); the top lamp needs a 7th slot, or slots 0 / 1 (the lane gate 300-600 m behind the ship, never in view)',
         'camera': {'installedDrill': BEA['installedCamera'], 'installedZoneOffAxisDeg': None,
                    'candidateChase': {'eyeHeadingFrameM': [-40.0, 0.0, 11.0], 'pitchDeg': -9.0, 'fovHDeg': 64.0, 'when': 'patrol approach (TwinDrive profiles)'}},
         'seat': 'the drill has no seat view; seat frames show the ART-COMBAT-01 seat camera on the same track'}
inst = OUT['installed']['limited-1080']; HOOKS['camera']['installedZoneOffAxisDeg'] = inst['zoneYawFromAxisDeg']; HOOKS['camera']['installedFirstLampInFrame'] = first
HOOKS['table'] = [('接应区', 'Field.Patrol 中心，半径 Field.PatrolRadius（现装 38 m），判定不变'),
                  ('灯位（提案 C）', '左 (0, −R, 0) · 右 (0, +R, 0) · 顶 (0, 0, +R)；id range/patrol/0/left|right|top（top 为新增）'),
                  ('网格', 'SM_MK_NavBuoy_LOD0 / LOD1 + SM_MK_BuoyFarCard 原件，竖立于惯性系（同现装）'),
                  ('颜色', 'Tint (1, 1, 1)：灯、色带、远景光晕统一白光（现装左琥珀 / 右青绿）'),
                  ('节奏', '演练时钟 P.Elapsed；周期 1.2 s，前 0.3 s 为 0，其余 6；三灯同步、无槽位错相'),
                  ('远景卡', '屏幕尺寸 clamp(400 / 每像素厘米, 6, 14) px（现装下限 3 px），只用于接应参考点'),
                  ('引导态', 'TwinDrive 且 Field.Patrol 已设且 Result == Pursuing：长亮短灭'),
                  ('进入态', 'Result == Patrol：常亮 6（须显式设置；演练时钟在结果处停止，现装灯会定格在当时相位）'),
                  ('错过态', 'Result == MissedGate：常亮 1，无节奏'),
                  ('暂停 / 其他结果', '保持（时钟停止，同现装）'),
                  ('槽位', 'PlaceBuoys 现有 6 槽（0–3 航道、4–5 接应）；顶灯需第 7 槽，或占 0 / 1 槽（船后 300–600 m 的航道门，画面外）'),
                  ('追尾机位（提案）', '接应段：船后 40 m、上 11 m，沿航向，下俯 9°，64°；现装外视让接应区偏离视轴 %.0f°（半视角 32°）' % abs(inst['zoneYawFromAxisDeg']))]
json.dump(HOOKS, open(os.path.join(W, 'data', 'rendezvous-beacons.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)

# ================================================================= checks
I = OUT['images']; im = lambda v, k, var, r='1080': I['%s-%s-%s-%s.png' % (v, k, var, r)]
check('trajectory = Shipping (A enters at the measured arrival, limited speed)', abs(SIM['summary']['A']['end'] - SIM['shipping']['arrival']) < 1e-6 and
      abs(SIM['shippingCheck']['limitedSpeed'] - SIM['shipping']['speeds'][2]) < 1e-6, [SIM['summary']['A']['end'], SIM['shipping']['arrival']])
check('the enter frames are the Patrol result', all(im(v, 'enter', var)['t'] == SIM['summary']['A']['end'] for v in ('seat', 'chase') for var in VARS))
for k in ('far', 'near'):
    check('seat %s: every lamp is in the sky, clear of the card' % k, all(L['inSky'] and not L['underCard'] for var in VARS for r in SIZES for L in im('seat', k, var, r)['lamps']))
    check('chase %s: every lamp in frame' % k, all(L['inFrame'] for var in VARS for r in SIZES for L in im('chase', k, var, r)['lamps']))
check('seat enter: no lamp in the window (beside the ship)', not any(L['inSky'] for var in VARS for L in im('seat', 'enter', var)['lamps']),
      [L['xy'] for L in im('seat', 'enter', 'C')['lamps']])
check('installed camera: the zone is outside the frame on the approach', OUT['installed']['limited-1080']['px']['right'][0] < 0 and OUT['installed']['limited-1080']['px']['left'][0] < 0,
      OUT['installed']['limited-1080'])
check('installed camera at the arrival: the right lamp lands where patch-arrival.png shows it (1040, ~292)',
      abs(OUT['installed']['enter-1080']['px']['right'][0] - 1040) < 6 and abs(OUT['installed']['enter-1080']['px']['right'][1] - 292) < 8, OUT['installed']['enter-1080']['px']['right'])
check('far lamps use the far card at the variant minimum size', all(L['lod'] == 'far' and L['farPx'] == BEA['variants'][var]['farMinPx'] for var in VARS for r in SIZES
                                                                   for v in ('seat', 'chase') for L in im(v, 'far', var, r)['lamps']))
check('stills on the common phase: A dark (base 1), B / C lit (6)', all(L['intensity'] == (1.0 if var == 'A' else 6.0) for v in ('seat', 'chase') for k in MOMENTS for var in VARS
                                                                      for L in im(v, k, var)['lamps']))
for r in SIZES:
    check('digit fit %s' % r, OUT['sizes'][r]['digitFit']['iou'] > 0.6, OUT['sizes'][r]['digitFit']['iou'])
res = {'checks': len(run), 'passed': all(run.values()), 'run': run, 'info': info}
json.dump(OUT, open(os.path.join(W, 'data', 'compose.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
json.dump(res, open(os.path.join(W, 'rv-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
print('RV_COMPOSE checks', len(run), 'passed', res['passed'], [k for k, v in run.items() if not v], 'installed first in frame', first)
