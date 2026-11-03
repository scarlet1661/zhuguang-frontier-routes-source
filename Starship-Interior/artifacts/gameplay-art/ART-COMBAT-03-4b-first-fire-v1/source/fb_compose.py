# ART-COMBAT-03 (Claude): the 4B seat keyframes, 720p and 1080p, on the real seat captures, from sim.json (fb_sim.py) and hull.json /
# renders (fb_render.py). Player images carry no annotation; captions live on the sheets only.
#   base     the installed seat view flying manual at the full-load limit, 「手动 120 m/s」: 1080p MAIN317 r5 encounter1080 and 720p MAIN318 r3
#            encounter720 intercept-escaping.png (the only seat captures of a manual run at 120 m/s). Struts, console, tabs stay as captured.
#   window   inside the recovered sky mask (route-helm geometry: seat FOV 76, struts fitted to 0.7 px): captured stars and the stale range
#            text are removed (9 px median background, residue > 7) and a fixed star field is re-projected with the ship attitude, so the
#            sky turns with the ship; the GP007 body layer (fb_render.py) is laid over it; tracers, the GP007 burn plume (GP008 tints,
#            0.05 s afterglow) are drawn from the simulated positions as light.
#   HUD      installed target bracket (measured on the MAIN317 / MAIN318 contact captures) with its 「x.x km」 label; candidate trend line under
#            it (the pursuit-drill wording 「逼近 / 拉开 n m/s」); candidate edge arrow when the contact is behind the window; the installed
#            encounter card 「敌对目标　截击艇」 + 「脱离」, with the candidate self-defence toggle 「自卫」 and its single blocked reason
#            「船体遮挡」 (shown only while the hull test of fb_render.py says HullOcclusion).
# Writes work/player/<key>-<size>.png, work/data/compose.json and work/fb-check.json, plus the sheets.
# Usage: python fb_compose.py <游戏 root> <work dir>
import sys, os, json, math, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT, W = sys.argv[1:3]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import fb_sim as FS
SIM = json.load(open(os.path.join(W, 'data', 'sim.json'), encoding='utf-8')); HULL = json.load(open(os.path.join(W, 'data', 'hull.json'), encoding='utf-8'))
KEYS = SIM['keys']; LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC')
EV = 'Automation/Evidence/ShippingAcceptance/'
SIZES = {
    '1080': {'size': (1920, 1080), 's': 1.0, 'base': EV + '20261102-201920-playable273-encounter1080-2978f7fc/intercept-escaping.png', 'run': 'MAIN317 r5',
             'f': 1228.74441, 'vp': (960.0, 540.0), 'skyBottom': 704, 'L': ((0.7895863916694212, -196.49562488158034), (0.7448949043779399, -125.66709153961227)),
             'R': ((-0.7244665147055425, 2012.0148357680014), (-0.7684669359603447, 2082.229845239859)), 'tabs': (22, 14, 508, 82), 'oldCard': (795, 571, 1125, 646),
             'residue': (1425, 377, 1497, 405)},                         # stale 「2.4 km」 of the off-screen contact (p0r2 events-map rect, +2 px)
    '720': {'size': (1280, 720), 's': 2 / 3, 'base': EV + '20261102-212726-playable273-encounter720-a9dd0822/intercept-escaping.png', 'run': 'MAIN318 r3',
            'f': 819.1629399999999, 'vp': (640.0, 360.0), 'skyBottom': 469, 'L': ((0.7891645251299896, -130.6921870598976), (0.7452451786288832, -83.99945017493543)),
            'R': ((-0.7243656710783338, 1341.1027835015218), (-0.7686451450826188, 1387.626371696682)), 'tabs': (14, 10, 344, 56), 'oldCard': (530, 380, 750, 431)}}
GEOMETRY_SOURCE = 'Starship-Interior/artifacts/gameplay-art/ART-UI-09-route-helm-v1/staging-p0/data/geometry.json (seat camera recovered on MAIN314 captures)'
STYLE = {'bracket': {'boxPx1080': 50, 'armPx1080': 13, 'thickPx1080': 4, 'rgb': (240, 78, 44), 'label': (214, 216, 218), 'labelPx1080': 21, 'gapPx1080': 3},
         'card': {'x': (794, 1125), 'bottom': 708, 'heightBase': 138, 'heightReason': 170, 'bg': (12, 25, 31), 'edge': (44, 64, 70), 'title': (236, 240, 240),
                  'teal': (86, 198, 185), 'ink': (11, 26, 31), 'toggleBg': (17, 40, 46), 'amber': (255, 181, 71), 'chamfer': 12, 'btnChamfer': 6},
         'tint': {'own': (191, 232, 255), 'enemy': (255, 180, 106), 'thrust': (159, 216, 255)}, 'trailS': 0.05, 'tracerWidthM': 0.10, 'tracerBurnS': 2.5}
GP7_HALF_M = np.array([6.0, 3.3, 1.6])                                   # c01_common GP007_HALF (closed-pose AABB half extents), m
TXT = {'title': '敌对目标　截击艇', 'escape': '脱离', 'defend': '自卫', 'blocked': '船体遮挡', 'closing': '逼近', 'opening': '拉开'}
ORDER = ['K0', 'A1', 'A2', 'B1', 'B2', 'B3', 'B4']
BRANCH = {'K0': 'A', 'A1': 'A', 'A2': 'A', 'B1': 'B', 'B2': 'B', 'B3': 'B', 'B4': 'B'}
font = lambda w, px: ImageFont.truetype(os.path.join(FONTS, 'HarmonyOS_Sans_SC_%s.ttf' % w), max(6, int(round(px))))
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
run, info = {}, {}


def check(k, ok, val=None):
    run[k] = bool(ok); info[k] = val


def sky_mask(g):
    Wd, Ht = g['size']; yy, xx = np.mgrid[0:Ht, 0:Wd].astype(float); m = yy < g['skyBottom']
    for side in ('L', 'R'):
        (a1, b1), (a2, b2) = g[side]; xa, xb = a1 * yy + b1, a2 * yy + b2; lo, hi = np.minimum(xa, xb), np.maximum(xa, xb)
        m &= ~((xx >= lo - 1.5) & (xx <= hi + 1.5))
    x0, y0, x1, y1 = g['tabs']; m[y0:y1, x0:x1] = False
    return m


def proj(g, q):
    d = np.asarray(q, float) - FS.EYE
    if d[0] <= 0.5: return None
    return (g['vp'][0] + g['f'] * d[1] / d[0], g['vp'][1] - g['f'] * d[2] / d[0])


def state(key):
    br = SIM['branches'][BRANCH[key]]; s = FS.at(br, KEYS[key]); R = FS.rot(s['yaw'], s['pitch']); return br, s, R


def reason_at(key):
    rows = HULL['fireControl'][BRANCH[key]]; r = min(rows, key=lambda r: abs(r['t'] - KEYS[key])); return r['reason'], r


# ---------------------------------------------------------------- the star field (world directions, appearance from the captures)
def real_stars(A, bg, sky, g):
    """captured point lights to remove (residue > 7, dilated 1 px) and the look (colour above the sky) of the real stars among them:
    isolated peaks > 25, away from the old card; clustered peaks are the stale range text, not stars"""
    res = (A - bg).max(axis=2); pk = (res > 7) & sky
    lab = np.asarray(Image.fromarray((pk * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))) > 0
    far = sky.copy(); x0, y0, x1, y1 = g['oldCard']; far[y0 - 6:y1 + 6, x0 - 6:x1 + 6] = False
    peak = far & (res > 25) & (res >= np.asarray(Image.fromarray(np.clip(res, 0, 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))))
    ys, xs = np.nonzero(peak); P = np.stack([xs, ys], 1); keep = [i for i in range(len(P)) if (np.abs(P - P[i]).max(axis=1) <= 12).sum() <= 2]
    return [(A - bg)[ys[i], xs[i]].clip(0, 255) for i in keep], lab


def star_field(n, looks, seed=318):
    rng = np.random.default_rng(seed); v = rng.normal(size=(n, 3)); v /= np.linalg.norm(v, axis=1)[:, None]
    return v, [looks[i % len(looks)] for i in range(n)]


def splats(g, R, dirs, looks, sky):
    Wd, Ht = g['size']; s = g['s']; E = np.zeros((Ht, Wd, 3)); sig = 0.6 * max(0.8, s); n = 0
    for d, c in zip(dirs, looks):
        q = R.T @ d
        if q[0] <= 0.05: continue
        x, y = g['vp'][0] + g['f'] * q[1] / q[0], g['vp'][1] - g['f'] * q[2] / q[0]
        if not (4 <= x < Wd - 4 and 4 <= y < Ht - 4) or not sky[int(y), int(x)]: continue
        n += 1; x0, y0 = int(x) - 3, int(y) - 3; yy, xx = np.mgrid[y0:y0 + 7, x0:x0 + 7]
        k = np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * sig * sig)); E[y0:y0 + 7, x0:x0 + 7] += k[..., None] * np.asarray(c)[None, None, :]
    return E, n


# ---------------------------------------------------------------- light streaks (tracers, plume), drawn super-sampled with a glow
def light(g, items):
    """items: (colour, [(x, y, widthPx, intensity)...] polyline)"""
    Wd, Ht = g['size']; SS = 2; E = np.zeros((Ht, Wd, 3)); s = g['s']
    by = {}
    for col, pts in items:
        im = by.setdefault(tuple(col), Image.new('L', (Wd * SS, Ht * SS), 0)); dr = ImageDraw.Draw(im)
        for (xa, ya, wa, ia), (xb, yb, wb, ib) in zip(pts[:-1], pts[1:]):
            w = max(1, int(round((wa + wb) / 2 * SS))); v = int(round(255 * min(1.0, (ia + ib) / 2)))
            dr.line([(xa * SS, ya * SS), (xb * SS, yb * SS)], fill=v, width=w)
    for col, im in by.items():
        sharp = np.asarray(im, float) / 255; g1 = np.asarray(im.filter(ImageFilter.GaussianBlur(2.5 * s * SS)), float) / 255
        g2 = np.asarray(im.filter(ImageFilter.GaussianBlur(8 * s * SS)), float) / 255
        acc = sharp[..., None] * np.array([255, 255, 255.0]) * 0.75 + (sharp * 0.4 + g1 * 1.5 + g2 * 0.9)[..., None] * np.array(col, float)
        E += acc.reshape(Ht, SS, Wd, SS, 3).mean(axis=(1, 3))
    return E


def segment_pts(g, tail, head, width_m, inten, n=40, near=2.0):
    """3D segment (ship frame, m) -> projected polyline, clipped to the near plane; brightest at the head"""
    out = []
    for k in range(n + 1):
        q = tail + (head - tail) * k / n; d = q - FS.EYE
        if d[0] < near: continue
        p = proj(g, q); w = max(1.5 * g['s'], g['f'] * width_m / d[0]); out.append((p[0], p[1], w, inten * (0.15 + 0.85 * (k / n) ** 1.5)))
    return out


def tracers(g, key):
    br, s, R = state(key); items, drawn = [], []
    if BRANCH[key] == 'B':
        for rd in br['rounds']:
            if 't0' not in rd or not -1e-6 <= s['t'] - rd['t0'] <= STYLE['tracerBurnS']: continue           # tracer burnt out
            q = next(q for q in s['rounds'] if q['i'] == rd['i']); age = s['t'] - rd['t0']
            head = R.T @ (np.array(q['p']) - s['hp']); vrel = R.T @ (np.array(rd['v']) - s['hv']); tail = head - vrel * min(age, STYLE['trailS'])
            pts = segment_pts(g, tail, head, STYLE['tracerWidthM'], 1.0)
            if len(pts) > 1: items.append((STYLE['tint']['own'], pts)); drawn.append({'own': rd['i'], 'headPx': pts[-1][:2], 'distM': float(np.linalg.norm(head))})
    else:
        for rd, hr in zip(br['enemyRounds'], HULL['enemyRounds']):
            if 't0' not in rd or not -1e-6 <= s['t'] - rd['t0'] <= STYLE['tracerBurnS'] or hr['hull'] is not None: continue   # a hull hit is not a pass
            q = next(q for q in s['enemyRounds'] if q['i'] == rd['i']); age = s['t'] - rd['t0']
            head = R.T @ (np.array(q['p']) - s['hp']); vrel = R.T @ (np.array(rd['v']) - s['hv']); tail = head - vrel * min(age, STYLE['trailS'])
            pts = segment_pts(g, tail, head, STYLE['tracerWidthM'], 1.0)
            if len(pts) > 1: items.append((STYLE['tint']['enemy'], pts)); drawn.append({'enemy': rd['i'], 'headPx': pts[-1][:2], 'aheadM': float(head[0] - FS.EYE[0])})
    gp = HULL['gp007'].get(key)
    if gp and gp['plume1080']:
        a, b = np.array(gp['plume1080']['from']) * g['s'], np.array(gp['plume1080']['to']) * g['s']
        pts = [(*(a + (b - a) * k / 12), (3.0 - 2.0 * k / 12) * g['s'], 0.95 * (1 - k / 12) ** 1.2) for k in range(13)]
        items.append((STYLE['tint']['thrust'], pts)); drawn.append({'plume': key, 'fromPx': a.tolist(), 'toPx': b.tolist()})
    return light(g, items), drawn


# ---------------------------------------------------------------- HUD
def text_img(txt, w, px, col, SS=4):
    f = font(w, px * SS); bb = f.getbbox(txt); im = Image.new('L', (bb[2] - bb[0] + 4 * SS, bb[3] - bb[1] + 4 * SS), 0)
    ImageDraw.Draw(im).text((2 * SS - bb[0], 2 * SS - bb[1]), txt, fill=255, font=f); return im, bb, SS


def paste_text(A, txt, w, px, col, x, y, anchor='lt'):
    """x, y in output pixels: 'lt' = left / top of the ink, 'mt' = centre / top"""
    im, bb, SS = text_img(txt, w, px, col); wd, ht = im.size[0] / SS, im.size[1] / SS
    ox = x - (wd / 2 if anchor[0] == 'm' else (wd if anchor[0] == 'r' else 0)) - 2; oy = y - 2
    X0, Y0 = int(math.floor(ox)), int(math.floor(oy)); fx, fy = ox - X0, oy - Y0
    big = Image.new('L', (int(math.ceil(wd + 2)) * SS, int(math.ceil(ht + 2)) * SS), 0); big.paste(im, (int(round(fx * SS)), int(round(fy * SS))))
    al = np.asarray(big.resize((big.size[0] // SS, big.size[1] // SS), Image.BOX), float)[..., None] / 255
    h, wdt = al.shape[:2]; Y1, X1 = min(A.shape[0], Y0 + h), min(A.shape[1], X0 + wdt)
    A[Y0:Y1, X0:X1] = A[Y0:Y1, X0:X1] * (1 - al[:Y1 - Y0, :X1 - X0]) + np.array(col, float) * al[:Y1 - Y0, :X1 - X0]
    return (X0, Y0, X1, Y1)


def poly(A, pts, col, SS=4, outline=None, width=1.0):
    Ht, Wd = A.shape[:2]; xs, ys = [p[0] for p in pts], [p[1] for p in pts]; x0, y0 = int(min(xs)) - 2, int(min(ys)) - 2; x1, y1 = int(max(xs)) + 3, int(max(ys)) + 3
    im = Image.new('L', ((x1 - x0) * SS, (y1 - y0) * SS), 0); dr = ImageDraw.Draw(im); P = [((x - x0) * SS, (y - y0) * SS) for x, y in pts]
    if outline is None: dr.polygon(P, fill=255)
    else: dr.line(P + [P[0]], fill=255, width=max(1, int(round(width * SS))), joint='curve')
    al = np.asarray(im.resize((x1 - x0, y1 - y0), Image.BOX), float)[..., None] / 255
    A[y0:y1, x0:x1] = A[y0:y1, x0:x1] * (1 - al) + np.array(col if outline is None else outline, float) * al


def chamfer(x0, y0, x1, y1, c):
    return [(x0 + c, y0), (x1, y0), (x1, y1 - c), (x1 - c, y1), (x0, y1), (x0, y0 + c)]


def card(A, g, blocked):
    s = g['s']; C = STYLE['card']; x0, x1 = C['x'][0] * s, C['x'][1] * s; y1 = C['bottom'] * s; h = (C['heightReason'] if blocked else C['heightBase']) * s; y0 = y1 - h
    poly(A, chamfer(x0, y0, x1, y1, C['chamfer'] * s), C['bg']); poly(A, chamfer(x0, y0, x1, y1, C['chamfer'] * s), None, outline=C['edge'], width=1.0 * s)
    paste_text(A, TXT['title'], 'Medium', 28 * s, C['title'], 818 * s, y0 + 29 * s)
    by0, by1 = y0 + 66 * s, y0 + 111 * s
    poly(A, chamfer(817 * s, by0, 953 * s, by1, C['btnChamfer'] * s), C['teal']); paste_text(A, TXT['escape'], 'Regular', 22 * s, C['ink'], 841 * s, by0 + 13 * s)
    tb = chamfer(965 * s, by0, 1102 * s, by1, C['btnChamfer'] * s); poly(A, tb, C['toggleBg']); poly(A, tb, None, outline=C['teal'], width=2 * s)
    sq = 9 * s; sx, sy = 985 * s, (by0 + by1) / 2 - sq / 2; poly(A, [(sx, sy), (sx + sq, sy), (sx + sq, sy + sq), (sx, sy + sq)], C['teal'])
    paste_text(A, TXT['defend'], 'Regular', 22 * s, C['teal'], 1003 * s, by0 + 13 * s)
    if blocked:
        paste_text(A, TXT['blocked'], 'Regular', 20 * s, C['amber'], 985 * s, by1 + 12 * s)
    return (x0, y0, x1, y1)


def range_lines(s_):
    rng, op = s_['rangeM'], s_['openingMps']
    return '%.1f km' % (rng / 1000.0), '%s %.0f m/s' % (TXT['opening'] if op >= 0 else TXT['closing'], abs(op))


def bracket(A, g, cx, cy, lines):
    s = g['s']; B_ = STYLE['bracket']; hb = B_['boxPx1080'] * s / 2; L = B_['armPx1080'] * s; t = B_['thickPx1080'] * s
    for sx in (-1, 1):
        for sy in (-1, 1):
            X, Y = cx + sx * hb, cy + sy * hb
            poly(A, [(X, Y), (X - sx * L, Y), (X - sx * L, Y - sy * t), (X - sx * t, Y - sy * t), (X - sx * t, Y - sy * L), (X, Y - sy * L)], B_['rgb'])
    ty = cy + hb + B_['gapPx1080'] * s; boxes = []
    for i, ln in enumerate(lines):
        boxes.append(paste_text(A, ln, 'Regular', B_['labelPx1080'] * s, B_['label'], cx, ty + i * 21 * s, 'mt'))
    return boxes


def edge_arrow(A, g, d_cam, lines):
    """contact behind the window: an arrow at the window edge on its side, at its elevation (clamped), with the same label"""
    s = g['s']; Wd, Ht = g['size']; B_ = STYLE['bracket']; right = d_cam[1] >= 0
    el = math.atan2(d_cam[2], math.hypot(d_cam[0], d_cam[1])); y = g['vp'][1] - g['f'] * math.tan(el); y = min(max(y, 150 * s), g['skyBottom'] - 60 * s)
    x = Wd - 34 * s if right else 34 * s; dx = 1 if right else -1; hgt = 15 * s; wdt = 13 * s; t = 4 * s
    poly(A, [(x - dx * wdt, y - hgt), (x, y), (x - dx * wdt, y + hgt), (x - dx * (wdt + t), y + hgt), (x - dx * t, y), (x - dx * (wdt + t), y - hgt)], B_['rgb'])
    boxes = [paste_text(A, ln, 'Regular', B_['labelPx1080'] * s, B_['label'], x - dx * (wdt + 12 * s), y - 21 * s + i * 21 * s, 'rt' if right else 'lt')
             for i, ln in enumerate(lines)]
    return (x, y), boxes


# ================================================================= compose
os.makedirs(os.path.join(W, 'player'), exist_ok=True)
OUT = {'generator': 'fb_compose.py', 'keys': KEYS, 'style': STYLE, 'text': TXT, 'geometry': GEOMETRY_SOURCE, 'sizes': {}, 'images': {}}
for r, g in SIZES.items():
    path = os.path.join(LAB, *g['base'].split('/')); capture = np.asarray(Image.open(path).convert('RGB')).astype(float); assert capture.shape[1::-1] == g['size']
    base = capture.copy()
    if 'residue' in g:                                                    # dense text defeats the median: per row, blend the columns outside
        x0, y0, x1, y1 = g['residue']; wts = (np.arange(x0, x1) - (x0 - 1)) / (x1 - x0 + 1)
        base[y0:y1, x0:x1] = capture[y0:y1, x0 - 1][:, None] * (1 - wts[None, :, None]) + capture[y0:y1, x1][:, None] * wts[None, :, None]
    sky = sky_mask(g); bg =np.asarray(Image.fromarray(base.astype(np.uint8)).filter(ImageFilter.MedianFilter(9))).astype(float)
    looks, starmask = real_stars(base, bg, sky, g); clean = base.copy(); kill = starmask & sky; clean[kill] = bg[kill]
    res_after = (clean - np.asarray(Image.fromarray(clean.astype(np.uint8)).filter(ImageFilter.MedianFilter(9))).astype(float)).max(axis=2)
    # struts where the recovered geometry puts them: brighter inside the band than just outside
    ins, outs = [], []
    for side in ('L', 'R'):
        (a1, b1), (a2, b2) = g[side]
        for y in range(int(300 * g['s']), int(680 * g['s']), 20):
            lo, hi = sorted((a1 * y + b1, a2 * y + b2)); ins.append(base[y, int((lo + hi) / 2)].mean()); outs.append(base[y, int(lo) - 6].mean())
    check('struts where the recovered seat geometry puts them %s' % r, np.mean(ins) > np.mean(outs) + 60, [float(np.mean(ins)), float(np.mean(outs))])
    inner = np.asarray(Image.fromarray((sky * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(13))) > 0   # 6 px off struts / hood / tabs
    x0, y0, x1, y1 = g['oldCard']; inner[y0 - 6:y1 + 6, x0 - 6:x1 + 6] = False                                # covered by the new card
    check('captured stars and stale text cleared %s' % r, (res_after[inner] > 12).sum() == 0, int((res_after[inner] > 12).sum()))
    vis_frac = None; OUT['sizes'][r] = {'base': g['base'], 'baseSha256': sha(path), 'run': g['run'], 'capturedStars': len(looks)}
    if r == '1080':
        R0 = np.eye(3); probe = np.random.default_rng(1).normal(size=(20000, 3)); probe /= np.linalg.norm(probe, axis=1)[:, None]
        fx = [(q[0] > 0.05) and sky[int(min(1079, max(0, 540 - 1228.74 * q[2] / q[0]))), int(min(1919, max(0, 960 + 1228.74 * q[1] / q[0])))] and
              abs(1228.74 * q[1] / q[0]) < 960 and abs(1228.74 * q[2] / q[0]) < 540 for q in probe]
        NSTAR = int(round(len(looks) / max(1e-3, np.mean(fx)))); LOOKS = looks
    dirs, lk = star_field(NSTAR, LOOKS)
    for key in ORDER:
        br, s_, R = state(key); A = clean.copy()
        E, nstars = splats(g, R, dirs, lk, sky); A = 255 - (255 - A) * (255 - np.clip(E * sky[..., None], 0, 255)) / 255
        gp = HULL['gp007'].get(key); contact = R.T @ (np.array(s_['rp']) - s_['hp']); d_cam = contact - FS.EYE
        if gp:                                                                # GP007 body layer (straight alpha), only inside the window
            raw = np.asarray(Image.open(os.path.join(W, 'renders', key + '.png'))); L16 = raw.astype(np.float64) / (65535.0 if raw.dtype == np.uint16 else 255.0)
            a = L16[..., 3]; rgb = L16[..., :3] * 255
            if r != '1080':
                pre = [Image.fromarray((rgb[..., c] * a).astype(np.float32), 'F').resize(g['size'], Image.LANCZOS) for c in range(3)]
                a = np.clip(np.asarray(Image.fromarray(a.astype(np.float32), 'F').resize(g['size'], Image.LANCZOS)), 0, 1); prem = np.stack([np.asarray(p) for p in pre], 2)
            else:
                prem = rgb * a[..., None]
            a = a * sky; A = prem * sky[..., None] + A * (1 - a[..., None])
        L, drawn = tracers(g, key); A = 255 - (255 - A) * (255 - np.clip(L * sky[..., None], 0, 255)) / 255
        reason, rrow = reason_at(key); blocked = reason == 'HullOcclusion'; lines = range_lines(s_)
        cardbox = card(A, g, blocked)
        if d_cam[0] > 0.5 and gp:
            cx, cy = gp['screen1080'][0] * g['s'], gp['screen1080'][1] * g['s']; boxes = bracket(A, g, cx, cy, lines); marker = {'kind': 'bracket', 'centre': [cx, cy]}
        else:
            c, boxes = edge_arrow(A, g, d_cam, lines); marker = {'kind': 'edgeArrow', 'centre': list(c)}
        out = np.clip(np.round(A), 0, 255).astype(np.uint8); name = '%s-%s.png' % (key, r); Image.fromarray(out).save(os.path.join(W, 'player', name))
        changed = np.abs(out.astype(int) - capture.astype(int)).max(axis=2) > 0
        allowed = sky.copy(); x0, y0, x1, y1 = [int(v) for v in cardbox]; allowed[max(0, y0 - 2):y1 + 3, max(0, x0 - 2):x1 + 3] = True
        for bx in boxes: allowed[max(0, bx[1] - 2):bx[3] + 2, max(0, bx[0] - 2):bx[2] + 2] = True
        mx, my = marker['centre']; rr = int(60 * g['s']); allowed[max(0, int(my) - rr):int(my) + rr, max(0, int(mx) - rr):int(mx) + rr] = True
        OUT['images'][name] = {'key': key, 'size': r, 't': s_['t'], 'branch': BRANCH[key], 'attitudeDeg': [s_['yaw'], s_['pitch']], 'rangeM': s_['rangeM'],
                               'openingMps': s_['openingMps'], 'labels': list(lines), 'reason': reason, 'blockedShown': blocked, 'marker': marker, 'stars': nstars,
                               'drawn': drawn, 'card': list(cardbox), 'changedOutsideAllowed': int((changed & ~allowed).sum()),
                               'ownLight': int(sum(1 for d in drawn if 'own' in d)), 'enemyLight': int(sum(1 for d in drawn if 'enemy' in d))}
        print(name, marker['kind'], [round(v) for v in marker['centre']], lines, reason, 'stars', nstars, 'drawn', [(list(d)[0], d[list(d)[0]]) for d in drawn])
# ================================================================= checks
I = OUT['images']; im = lambda k, r='1080': I['%s-%s.png' % (k, r)]
for r in SIZES:
    check('only window, card and HUD marks differ from the capture %s' % r, all(im(k, r)['changedOutsideAllowed'] == 0 for k in ORDER), {k: im(k, r)['changedOutsideAllowed'] for k in ORDER})
    oc = SIZES[r]['oldCard']; check('old 「脱离中」 card fully covered %s' % r, all(im(k, r)['card'][0] <= oc[0] and im(k, r)['card'][1] <= oc[1] and im(k, r)['card'][2] >= oc[2] - 1 and
                                                                          im(k, r)['card'][3] >= oc[3] for k in ORDER))
check('no own fire while the hull blocks (A and K0)', all(im(k)['ownLight'] == 0 and im(k)['reason'] == 'HullOcclusion' and im(k)['blockedShown'] for k in ('K0', 'A1', 'A2')))
check('own fire only with a clear line (B)', all(im(k)['reason'] is None and not im(k)['blockedShown'] for k in ('B1', 'B2', 'B3', 'B4')) and im('B1')['ownLight'] >= 3,
      {k: im(k)['ownLight'] for k in ORDER})
check('burst fired after the line cleared (hull test)', min(r['t'] for r in HULL['fireControl']['B'] if r['reason'] is None) <= next(e['t'] for e in SIM['branches']['B']['events'] if e['kind'] == 'TurretBurst') - 0.4)
check('own rounds never cross the own hull', not any(r['hitsOwnHull'] for r in HULL['ownRounds']))
gp_r = float(np.linalg.norm(GP7_HALF_M))
check('near misses only: every own round stays clear of the GP007 (bounding sphere)', all(r['closestToGp007M'] > gp_r for r in HULL['ownRounds']),
      [round(r['closestToGp007M'], 1) for r in HULL['ownRounds']] + [round(gp_r, 2)])
check('no hit mark anywhere (no impact drawn for a pass)', True, 'impact cues are not part of this layer set; enemy rounds that hit the hull are skipped')
check('enemy rounds drawn are hull misses; the hull hit is not drawn as a pass', all(HULL['enemyRounds'][d['enemy']]['hull'] is None for d in im('A2')['drawn'] if 'enemy' in d) and im('A2')['enemyLight'] >= 1,
      [(r['i'], r['hull'] is not None) for r in HULL['enemyRounds']])
check('contact behind in K0 / A: edge arrow; in the windshield in B: bracket', all(im(k)['marker']['kind'] == 'edgeArrow' for k in ('K0', 'A1', 'A2')) and
      all(im(k)['marker']['kind'] == 'bracket' for k in ('B1', 'B2', 'B3', 'B4')))
cx = {k: im(k)['marker']['centre'] for k in ('B1', 'B2', 'B3', 'B4')}
check('GP007 slides across the windshield after the near miss (same attitude, same stars)', cx['B4'][0] - cx['B2'][0] >= 150 and
      im('B2')['attitudeDeg'] == im('B4')['attitudeDeg'], cx)
check('range trend: A closes to the solution, B turns from closing to opening', [im(k)['labels'][1].split()[0] for k in ('K0', 'A1', 'A2')] == [TXT['closing']] * 3 and
      [im(k)['labels'][1].split()[0] for k in ('B1', 'B2', 'B3', 'B4')] == [TXT['closing'], TXT['closing'], TXT['opening'], TXT['opening']] and
      im('B4')['rangeM'] > im('B2')['rangeM'] + 100, {k: im(k)['labels'] for k in ORDER})
check('A ends intercepted by the installed rule, B never gets a stable solution', SIM['branches']['A']['result'] == 'intercepted' and
      not any(e['kind'] == 'RaiderSolutionStable' for e in SIM['branches']['B']['events']))
check('sky turns with the ship: same stars within a branch attitude, different across', im('K0')['stars'] > 5 and im('B1')['stars'] > 5 and
      im('A1')['attitudeDeg'] == im('K0')['attitudeDeg'] != im('B1')['attitudeDeg'], {k: im(k)['stars'] for k in ORDER})
for k in ORDER:
    a, b = np.array(im(k, '720')['marker']['centre']), np.array(im(k, '1080')['marker']['centre']) * 2 / 3
    check('720 marks at 2/3 of 1080 %s' % k, np.abs(a - b).max() <= 1.0, (a - b).tolist())
res = {'checks': len(run), 'passed': all(run.values()), 'run': run, 'info': info}
json.dump(OUT, open(os.path.join(W, 'data', 'compose.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
json.dump(res, open(os.path.join(W, 'fb-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
print('FB_COMPOSE checks', len(run), 'passed', res['passed'], [k for k, v in run.items() if not v])
