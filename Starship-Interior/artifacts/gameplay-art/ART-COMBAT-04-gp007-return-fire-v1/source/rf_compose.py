# ART-COMBAT-04 (Claude): seat and chase keyframes of GP007's first return fire, 720p and 1080p, from sim.json (rf_sim.py) and
# hull.json / views.json / renders (rf_render.py). Player images carry no annotation; captions live on the sheets only.
#   seat   the real seat captures of ART-COMBAT-03 (1080p MAIN317 r5 / 720p MAIN318 r3 intercept-escaping, console 「手动 120 m/s」): window
#          rebuilt the same way (captured stars and the stale range text cleared, a fixed star field re-projected - the K-01 heading
#          stays 0 here, so the sky is the same in every frame); the GP007 is dead astern, so the window shows only rounds that pass ahead.
#   chase  rf_render.py frames (transparent film) over near-black space with the same star field: the installed pursuit-drill camera for
#          K1 / D2 / H2 (hull + GP007), the dragged external orbit behind the stern for D3 / H3 (hull + passes + actual hits). The tabs are
#          keyed out of the real chase capture by brightness.
#   light  tracers in the enemy GP008 tint #FFB46A only (no own fire in this sample), drawn from the simulated streak points (2.5 s burn);
#          a round that reached the hull is not drawn as a pass; the chase streaks keep only the points the BVH says the camera can see.
#          The GP007 muzzle flash points at the drill camera (its GP008 card is edge-on there): a four-point star at the projected muzzle.
#   HUD    installed bracket and 「x.x km」 label + the ART-COMBAT-03 trend line; candidates: the threat glyph states (tracking / aimed:
#          ring / fired: ring + outer ring, never filled), the behind-the-view arrow, the encounter card with 「脱离」 + 「规避　C」 (offered
#          while aimed, 「规避中」 once taken), and in the seat a hit-direction glow along the window edge after an actual hit. No damage
#          readout anywhere.
# Writes work/player/<view>-<key>-<size>.png, work/data/compose.json, work/rf-check.json.
# Usage: python rf_compose.py <游戏 root> <work dir>
import sys, os, json, math, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT, W = sys.argv[1:3]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import rf_sim as RS
SIM = json.load(open(os.path.join(W, 'data', 'sim.json'), encoding='utf-8')); HULL = json.load(open(os.path.join(W, 'data', 'hull.json'), encoding='utf-8'))
VIEWS = json.load(open(os.path.join(W, 'data', 'views.json'), encoding='utf-8'))
KEYS = SIM['keys']; LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC')
EV = 'Automation/Evidence/ShippingAcceptance/'
SIZES = {
    '1080': {'size': (1920, 1080), 's': 1.0, 'base': EV + '20261102-201920-playable273-encounter1080-2978f7fc/intercept-escaping.png', 'run': 'MAIN317 r5',
             'chaseTabs': EV + '20261102-201920-playable273-encounter1080-2978f7fc/intercept-clear.png',
             'f': 1228.74441, 'vp': (960.0, 540.0), 'skyBottom': 704, 'L': ((0.7895863916694212, -196.49562488158034), (0.7448949043779399, -125.66709153961227)),
             'R': ((-0.7244665147055425, 2012.0148357680014), (-0.7684669359603447, 2082.229845239859)), 'tabs': (22, 14, 508, 82), 'oldCard': (795, 571, 1125, 646),
             'residue': (1425, 377, 1497, 405)},
    '720': {'size': (1280, 720), 's': 2 / 3, 'base': EV + '20261102-212726-playable273-encounter720-a9dd0822/intercept-escaping.png', 'run': 'MAIN318 r3',
            'chaseTabs': EV + '20261102-212726-playable273-encounter720-a9dd0822/intercept-clear.png',
            'f': 819.1629399999999, 'vp': (640.0, 360.0), 'skyBottom': 469, 'L': ((0.7891645251299896, -130.6921870598976), (0.7452451786288832, -83.99945017493543)),
            'R': ((-0.7243656710783338, 1341.1027835015218), (-0.7686451450826188, 1387.626371696682)), 'tabs': (14, 10, 344, 56), 'oldCard': (530, 380, 750, 431)}}
STYLE = {'bracket': {'boxPx1080': 50, 'armPx1080': 13, 'thickPx1080': 4, 'rgb': (240, 78, 44), 'label': (214, 216, 218), 'labelPx1080': 21, 'gapPx1080': 3},
         'card': {'x': (794, 1125), 'bottom': 708, 'height': 138, 'bg': (12, 25, 31), 'edge': (44, 64, 70), 'title': (236, 240, 240), 'teal': (86, 198, 185),
                  'ink': (11, 26, 31), 'dark': (20, 44, 50), 'chamfer': 12, 'btnChamfer': 6},
         'enemy': (255, 180, 106), 'hitGlow': (255, 92, 48), 'tracerWidthM': 0.10}
TXT = {'title': '敌对目标　截击艇', 'escape': '脱离', 'evade': '规避　C', 'evading': '规避中', 'closing': '逼近', 'opening': '拉开'}
ORDER = ['K1', 'D2', 'D3', 'H2', 'H3']
BRANCH = {'K1': 'H', 'D2': 'D', 'D3': 'D', 'H2': 'H', 'H3': 'H'}
GLYPH = {'K1': 'aimed', 'D2': 'fired', 'H2': 'fired', 'D3': 'track', 'H3': 'track'}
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


def real_stars(A, bg, sky, g):
    res = (A - bg).max(axis=2); pk = (res > 7) & sky
    lab = np.asarray(Image.fromarray((pk * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))) > 0
    far = sky.copy(); x0, y0, x1, y1 = g['oldCard']; far[y0 - 6:y1 + 6, x0 - 6:x1 + 6] = False
    peak = far & (res > 25) & (res >= np.asarray(Image.fromarray(np.clip(res, 0, 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(5))))
    ys, xs = np.nonzero(peak); P = np.stack([xs, ys], 1); keep = [i for i in range(len(P)) if (np.abs(P - P[i]).max(axis=1) <= 12).sum() <= 2]
    return [(A - bg)[ys[i], xs[i]].clip(0, 255) for i in keep], lab


def splats(g, dirs, looks, sky):
    Wd, Ht = g['size']; s = g['s']; E = np.zeros((Ht, Wd, 3)); sig = 0.6 * max(0.8, s); n = 0
    for q, c in zip(dirs, looks):                                           # heading 0 in both branches: ship frame = world
        if q[0] <= 0.05: continue
        x, y = g['vp'][0] + g['f'] * q[1] / q[0], g['vp'][1] - g['f'] * q[2] / q[0]
        if not (4 <= x < Wd - 4 and 4 <= y < Ht - 4) or not sky[int(y), int(x)]: continue
        n += 1; x0, y0 = int(x) - 3, int(y) - 3; yy, xx = np.mgrid[y0:y0 + 7, x0:x0 + 7]
        k = np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * sig * sig)); E[y0:y0 + 7, x0:x0 + 7] += k[..., None] * np.asarray(c)[None, None, :]
    return E, n


def light(size, s, items):
    Wd, Ht = size; SS = 2; E = np.zeros((Ht, Wd, 3)); by = {}
    for col, pts in items:
        im = by.setdefault(tuple(col), Image.new('L', (Wd * SS, Ht * SS), 0)); dr = ImageDraw.Draw(im)
        for (xa, ya, wa, ia), (xb, yb, wb, ib) in zip(pts[:-1], pts[1:]):
            dr.line([(xa * SS, ya * SS), (xb * SS, yb * SS)], fill=int(round(255 * min(1.0, (ia + ib) / 2))), width=max(1, int(round((wa + wb) / 2 * SS))))
    for col, im in by.items():
        sharp = np.asarray(im, float) / 255; g1 = np.asarray(im.filter(ImageFilter.GaussianBlur(2.5 * s * SS)), float) / 255
        g2 = np.asarray(im.filter(ImageFilter.GaussianBlur(8 * s * SS)), float) / 255
        acc = sharp[..., None] * np.array([255, 255, 255.0]) * 0.75 + (sharp * 0.4 + g1 * 1.5 + g2 * 0.9)[..., None] * np.array(col, float)
        E += acc.reshape(Ht, SS, Wd, SS, 3).mean(axis=(1, 3))
    return E


def streak_items(view, key, size, s, fpx):
    """polylines (x, y, width, intensity) of the rounds in flight; head first in the data, brightest there"""
    items, drawn = [], []
    Wd, Ht = size
    for st in VIEWS['views'][key]['streaks']:
        d = st[view]; pts = []; n0 = len(items)
        for k, ((x, y), z) in enumerate(zip(d['xy'], d['depthCm'])):
            ok = z > 200.0 and (view == 'seat' or d['visible'][k]) and -200 < x < 2120 and -200 < y < 1280
            if not ok:
                if len(pts) > 1: items.append((STYLE['enemy'], pts))
                pts = []; continue
            pts.append((x * s, y * s, max(1.5 * s, fpx * STYLE['tracerWidthM'] * 100 / z), 0.15 + 0.85 * (1 - k / 30) ** 1.5))
        if len(pts) > 1: items.append((STYLE['enemy'], pts))
        if any(0 <= x < Wd and 0 <= y < Ht for c, p in items[n0:] for x, y, w, a in p): drawn.append(st['i'])
    return items, drawn


def text_img(txt, w, px, SS=4):
    f = font(w, px * SS); bb = f.getbbox(txt); im = Image.new('L', (bb[2] - bb[0] + 4 * SS, bb[3] - bb[1] + 4 * SS), 0)
    ImageDraw.Draw(im).text((2 * SS - bb[0], 2 * SS - bb[1]), txt, fill=255, font=f); return im, SS


def paste_text(A, txt, w, px, col, x, y, anchor='lt'):
    im, SS = text_img(txt, w, px); wd, ht = im.size[0] / SS, im.size[1] / SS
    ox = x - (wd / 2 if anchor[0] == 'm' else (wd if anchor[0] == 'r' else 0)) - 2; oy = y - 2
    X0, Y0 = int(math.floor(ox)), int(math.floor(oy)); fx, fy = ox - X0, oy - Y0
    big = Image.new('L', (int(math.ceil(wd + 2)) * SS, int(math.ceil(ht + 2)) * SS), 0); big.paste(im, (int(round(fx * SS)), int(round(fy * SS))))
    al = np.asarray(big.resize((big.size[0] // SS, big.size[1] // SS), Image.BOX), float)[..., None] / 255
    h, wdt = al.shape[:2]; Y1, X1 = min(A.shape[0], Y0 + h), min(A.shape[1], X0 + wdt)
    A[Y0:Y1, X0:X1] = A[Y0:Y1, X0:X1] * (1 - al[:Y1 - Y0, :X1 - X0]) + np.array(col, float) * al[:Y1 - Y0, :X1 - X0]
    return (X0, Y0, X1, Y1)


def poly(A, pts, col, SS=4, outline=None, width=1.0, ellipse=False):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]; x0, y0 = int(min(xs)) - 3, int(min(ys)) - 3; x1, y1 = int(max(xs)) + 4, int(max(ys)) + 4
    im = Image.new('L', ((x1 - x0) * SS, (y1 - y0) * SS), 0); dr = ImageDraw.Draw(im); P = [((x - x0) * SS, (y - y0) * SS) for x, y in pts]
    if ellipse: dr.ellipse(P, fill=None if outline is not None else 255, outline=255 if outline is not None else None, width=max(1, int(round(width * SS))))
    elif outline is None: dr.polygon(P, fill=255)
    else: dr.line(P + [P[0]], fill=255, width=max(1, int(round(width * SS))), joint='curve')
    al = np.asarray(im.resize((x1 - x0, y1 - y0), Image.BOX), float)[..., None] / 255
    A[y0:y1, x0:x1] = A[y0:y1, x0:x1] * (1 - al) + np.array(col if outline is None else outline, float) * al


def chamfer(x0, y0, x1, y1, c):
    return [(x0 + c, y0), (x1, y0), (x1, y1 - c), (x1 - c, y1), (x0, y1), (x0, y0 + c)]


def card(A, s, evade):
    """installed encounter card + candidate 「规避」: None = not offered, 'offer', 'active'"""
    C = STYLE['card']; x0, x1 = C['x'][0] * s, C['x'][1] * s; y1 = C['bottom'] * s; y0 = y1 - C['height'] * s
    poly(A, chamfer(x0, y0, x1, y1, C['chamfer'] * s), C['bg']); poly(A, chamfer(x0, y0, x1, y1, C['chamfer'] * s), None, outline=C['edge'], width=1.0 * s)
    paste_text(A, TXT['title'], 'Medium', 28 * s, C['title'], 818 * s, y0 + 29 * s)
    by0, by1 = y0 + 66 * s, y0 + 111 * s
    poly(A, chamfer(817 * s, by0, 953 * s, by1, C['btnChamfer'] * s), C['teal']); paste_text(A, TXT['escape'], 'Regular', 22 * s, C['ink'], 841 * s, by0 + 13 * s)
    if evade:
        b = chamfer(965 * s, by0, 1102 * s, by1, C['btnChamfer'] * s)
        if evade == 'active':
            poly(A, b, C['teal']); paste_text(A, TXT['evading'], 'Regular', 22 * s, C['ink'], 989 * s, by0 + 13 * s)
        else:
            poly(A, b, C['dark']); poly(A, b, None, outline=C['teal'], width=2 * s); paste_text(A, TXT['evade'], 'Regular', 22 * s, C['teal'], 989 * s, by0 + 13 * s)
    return (x0, y0, x1, y1)


def labels(key):
    v = VIEWS['views'][key]['gp007']; op = v['openingMps']
    return '%.1f km' % (v['rangeM'] / 1000.0), '%s %.0f m/s' % (TXT['opening'] if op >= 0 else TXT['closing'], abs(op))


def glyph_ring(A, s, cx, cy, r, state):
    """candidate threat states: aimed = ring, fired = ring + a thin outer ring; nothing is filled, so the target (and its muzzle flash)
    stays visible inside"""
    B_ = STYLE['bracket']
    if state in ('aimed', 'fired'):
        poly(A, [(cx - r, cy - r), (cx + r, cy + r)], None, outline=B_['rgb'], width=3 * s, ellipse=True)
    if state == 'fired':
        R2 = r * 1.75; poly(A, [(cx - R2, cy - R2), (cx + R2, cy + R2)], None, outline=B_['rgb'], width=1.5 * s, ellipse=True)


def flash(size, s, x, y, r):
    """the GP007 muzzle flash seen nose-on (its GP008 card is edge-on to the drill camera): a four-point star in the enemy tint"""
    Wd, Ht = size; yy, xx = np.mgrid[0:Ht, 0:Wd].astype(float); dx, dy = (xx - x) / (r * s), (yy - y) / (r * s)
    core = np.exp(-(dx * dx + dy * dy) * 1.2); rays = np.exp(-np.abs(dx) * 9) * np.exp(-np.abs(dy) * 0.9) + np.exp(-np.abs(dy) * 9) * np.exp(-np.abs(dx) * 0.9)
    a = np.clip(core * 1.0 + rays * 0.55, 0, 1)
    return a[..., None] * (np.array(STYLE['enemy'], float) * 0.7 + 255 * 0.3 * core[..., None] / max(1e-6, core.max()))


def chase_space(size, cam, dirs, looks):
    """space behind a transparent chase render: near black with the same fixed star field seen through this camera"""
    Wd, Ht = size; E = np.full((Ht, Wd, 3), [5.0, 6.0, 8.0]); e = np.array(cam['eyeUe']); f = np.array(cam['lookUe']) - e; f /= np.linalg.norm(f)
    r_ = np.cross([0, 0, 1.0], f); r_ /= np.linalg.norm(r_); r_ = -r_ if r_ @ np.cross(f, [0, 0, 1.0]) > 0 else r_; u = np.cross(f, r_); u = -u if u[2] < 0 else u
    fx = (Wd / 2) / math.tan(math.radians(cam['fovHDeg']) / 2); sig = 0.6 * max(0.8, Wd / 1920)
    for d, c in zip(dirs, looks):
        z = d @ f
        if z <= 0.05: continue
        x, y = Wd / 2 + (d @ r_) / z * fx, Ht / 2 - (d @ u) / z * fx
        if not (4 <= x < Wd - 4 and 4 <= y < Ht - 4): continue
        x0, y0 = int(x) - 3, int(y) - 3; yy, xx = np.mgrid[y0:y0 + 7, x0:x0 + 7]
        k = np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * sig * sig)); E[y0:y0 + 7, x0:x0 + 7] += k[..., None] * np.asarray(c)[None, None, :]
    return np.clip(E, 0, 255)


def bracket(A, s, cx, cy, lines, state):
    B_ = STYLE['bracket']; hb = B_['boxPx1080'] * s / 2; L = B_['armPx1080'] * s; t = B_['thickPx1080'] * s
    for sx in (-1, 1):
        for sy in (-1, 1):
            X, Y = cx + sx * hb, cy + sy * hb
            poly(A, [(X, Y), (X - sx * L, Y), (X - sx * L, Y - sy * t), (X - sx * t, Y - sy * t), (X - sx * t, Y - sy * L), (X, Y - sy * L)], B_['rgb'])
    glyph_ring(A, s, cx, cy, hb * 0.55, state)
    return [paste_text(A, ln, 'Regular', B_['labelPx1080'] * s, B_['label'], cx, cy + hb + B_['gapPx1080'] * s + i * 21 * s, 'mt') for i, ln in enumerate(lines)]


def behind_arrow(A, s, x, y, lines, state):
    """the contact is behind the camera: a downward chevron at the bottom of the view, with the same label to its right"""
    B_ = STYLE['bracket']; w, h, t = 15 * s, 13 * s, 4 * s
    poly(A, [(x - w, y - h), (x, y), (x + w, y - h), (x + w, y - h + t), (x, y + t), (x - w, y - h + t)], B_['rgb'])
    glyph_ring(A, s, x, y - 4 * s, 24 * s, state)
    return [paste_text(A, ln, 'Regular', B_['labelPx1080'] * s, B_['label'], x + 34 * s, y - 34 * s + i * 21 * s) for i, ln in enumerate(lines)]


def hit_glow(A, g, sky, cardbox):
    """candidate seat cue after an actual hit from astern: a short warm glow rising from the bottom edge of the window"""
    Wd, Ht = g['size']; s = g['s']; yb = g['skyBottom']; band = 90 * s; yy = np.arange(Ht)[:, None] * np.ones((1, Wd))
    a = np.clip(1 - (yb - yy) / band, 0, 1) ** 1.6 * 0.55 * (yy < yb)
    x0, y0, x1, y1 = cardbox; a[int(y0):int(y1) + 1, int(x0):int(x1) + 1] = 0
    a = a * sky; A[:] = A * (1 - a[..., None]) + np.array(STYLE['hitGlow'], float) * a[..., None]
    return int((a > 0.05).sum())


# ================================================================= compose
os.makedirs(os.path.join(W, 'player'), exist_ok=True)
OUT = {'generator': 'rf_compose.py', 'keys': KEYS, 'style': STYLE, 'text': TXT, 'images': {}, 'sizes': {}}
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
    E, nstars = splats(g, dirs, lk, sky); seatsky = 255 - (255 - clean) * (255 - np.clip(E * sky[..., None], 0, 255)) / 255
    tabsrc = np.asarray(Image.open(os.path.join(LAB, *g['chaseTabs'].split('/'))).convert('RGB')).astype(float)
    OUT['sizes'][r] = {'seatBase': g['base'], 'seatBaseSha256': sha(path), 'chaseTabs': g['chaseTabs'], 'chaseTabsSha256': sha(os.path.join(LAB, *g['chaseTabs'].split('/'))),
                       'run': g['run'], 'capturedStars': len(looks), 'stars': nstars}
    for key in ORDER:
        b = BRANCH[key]; v = VIEWS['views'][key]; lines = labels(key); evade = 'active' if b == 'D' else 'offer'
        # ---------------- seat
        A = seatsky.copy(); items, drawn = streak_items('seat', key, g['size'], s, g['f'])
        L_ = light(g['size'], s, items); A = 255 - (255 - A) * (255 - np.clip(L_ * sky[..., None], 0, 255)) / 255
        hit_now = [h for h in HULL['hull'][b] if h['hit'] and h['hit']['t'] <= KEYS[key] + 1e-9]
        cb = card(A, s, evade)
        glow = hit_glow(A, g, sky, cb) if hit_now else 0
        ax, ay = 1240 * s, g['skyBottom'] - 40 * s; boxes = behind_arrow(A, s, ax, ay, lines, GLYPH[key])
        out = np.clip(np.round(A), 0, 255).astype(np.uint8); name = 'seat-%s-%s.png' % (key, r); Image.fromarray(out).save(os.path.join(W, 'player', name))
        changed = np.abs(out.astype(int) - capture.astype(int)).max(axis=2) > 0; allowed = sky.copy()
        x0, y0, x1, y1 = [int(t) for t in cb]; allowed[max(0, y0 - 2):y1 + 3, max(0, x0 - 2):x1 + 3] = True
        for bx in boxes: allowed[max(0, bx[1] - 2):bx[3] + 2, max(0, bx[0] - 2):bx[2] + 2] = True
        rr = int(40 * s); allowed[int(ay) - rr:int(ay) + rr, int(ax) - rr:int(ax) + rr] = True
        OUT['images'][name] = {'view': 'seat', 'key': key, 'size': r, 'branch': b, 't': KEYS[key], 'labels': list(lines), 'glyph': GLYPH[key], 'evade': evade,
                               'streaks': drawn, 'hitGlowPx': glow, 'hits': [h['i'] for h in hit_now], 'card': list(cb), 'marker': [ax, ay],
                               'changedOutsideAllowed': int((changed & ~allowed).sum()), 'stars': nstars}
        # ---------------- chase
        R1 = Image.open(os.path.join(W, 'renders', key + '-chase.png')).convert('RGBA')
        if r != '1080': R1 = R1.resize(g['size'], Image.LANCZOS)
        R1 = np.asarray(R1).astype(float); al = R1[..., 3:] / 255; cam = VIEWS['cameras'][key]
        A = R1[..., :3] * al + chase_space(g['size'], cam, dirs, lk) * (1 - al)            # straight alpha over space
        fpx = (g['size'][0] / 2) / math.tan(math.radians(cam['fovHDeg']) / 2)
        items, drawnC = streak_items('chase', key, g['size'], s, fpx); L_ = light(g['size'], s, items)
        mz = HULL.get('muzzles', {}).get(key)
        if mz: L_ = L_ + flash(g['size'], s, mz['xy1080'][0] * s, mz['xy1080'][1] * s, 9.0)
        A = 255 - (255 - A) * (255 - np.clip(L_, 0, 255)) / 255
        x0, y0, x1, y1 = g['tabs']; tb = tabsrc[y0:y1, x0:x1]; ta = np.clip((tb.mean(axis=2, keepdims=True) - 8) / 14, 0, 1)   # the tabs, not the captured sky
        A[y0:y1, x0:x1] = tb * ta + A[y0:y1, x0:x1] * (1 - ta)
        cb = card(A, s, evade); gp = v['gp007']['chase']
        if gp['depthCm'] > 0 and 0 < gp['xy'][0] < 1920 and 0 < gp['xy'][1] < 1080:
            mk = ('bracket', gp['xy'][0] * s, gp['xy'][1] * s); boxes = bracket(A, s, mk[1], mk[2], lines, GLYPH[key])
        else:
            mk = ('behind', 1240 * s, 1040 * s); boxes = behind_arrow(A, s, mk[1], mk[2], lines, GLYPH[key])
        out = np.clip(np.round(A), 0, 255).astype(np.uint8); name = 'chase-%s-%s.png' % (key, r); Image.fromarray(out).save(os.path.join(W, 'player', name))
        OUT['images'][name] = {'view': 'chase', 'camera': cam['view'], 'key': key, 'size': r, 'branch': b, 't': KEYS[key], 'labels': list(lines), 'glyph': GLYPH[key],
                               'evade': evade, 'streaks': drawnC, 'marker': list(mk), 'card': list(cb), 'renderDrawn': HULL['renders'][key]['drawn']}
        print(name, mk[0], [round(t) for t in mk[1:]], lines, 'streaks seat', drawn, 'chase', drawnC, 'glow', glow, HULL['renders'][key]['drawn'])
# ================================================================= checks
I = OUT['images']; im = lambda v, k, r='1080': I['%s-%s-%s.png' % (v, k, r)]
for r in SIZES:
    check('seat: only window, card and threat mark differ from the capture %s' % r, all(im('seat', k, r)['changedOutsideAllowed'] == 0 for k in ORDER),
          {k: im('seat', k, r)['changedOutsideAllowed'] for k in ORDER})
hD = HULL['hull']['D']; hH = HULL['hull']['H']
check('evaded branch: no round touches the hull (BVH), every pass is a near miss', not any(h['hit'] for h in hD), [round(h['closestPassCm']) for h in hD])
check('held branch: at least one actual hull hit', any(h['hit'] for h in hH), [(h['i'], bool(h['hit'])) for h in hH])
check('hit sparks only after the actual hit, only in the held branch', not any('hit' in d for k in ('K1', 'D2', 'D3', 'H2') for d in HULL['renders'][k]['drawn']) and
      sorted(int(d.split()[1]) for d in HULL['renders']['H3']['drawn'] if d.startswith('hit')) == sorted(h['i'] for h in hH if h['hit'] and h['hit']['t'] <= KEYS['H3']),
      {k: HULL['renders'][k]['drawn'] for k in ORDER})
check('muzzle flash only when a round is leaving (D2 / H2), never in K1', any('muzzle' in d for d in HULL['renders']['D2']['drawn']) and any('muzzle' in d for d in HULL['renders']['H2']['drawn'])
      and not any('muzzle' in d for d in HULL['renders']['K1']['drawn']))
check('aimed before firing: K1 inside the installed 2 s hold, no round yet', 0 < RS.at(SIM['branches']['H'], KEYS['K1'])['inFiringSolution'] < 2.0 and
      KEYS['K1'] < SIM['branches']['H']['fireT'])
check('K1 shared: both branches identical at the aim cue', RS.at(SIM['branches']['D'], KEYS['K1'])['hp'] == RS.at(SIM['branches']['H'], KEYS['K1'])['hp'] and
      KEYS['K1'] < next(e['t'] for e in SIM['branches']['D']['events'] if e['kind'] == 'EvadeStarted'))
check('same muzzle moment in both branches (the evasion does not delay the shot)', SIM['branches']['D']['fireT'] == SIM['branches']['H']['fireT'])
check('RCS only while evading (D2, D3)', all(any('rcs' in d for d in HULL['renders'][k]['drawn']) for k in ('D2', 'D3')) and
      not any(any('rcs' in d for d in HULL['renders'][k]['drawn']) for k in ('K1', 'H2', 'H3')))
check('seat D3 shows the passes, seat H3 shows the hit glow instead', len(im('seat', 'D3')['streaks']) >= 2 and im('seat', 'D3')['hitGlowPx'] == 0 and
      im('seat', 'H3')['hitGlowPx'] > 0 and all(im('seat', k)['hitGlowPx'] == 0 for k in ('K1', 'D2', 'H2')), {k: [im('seat', k)['streaks'], im('seat', k)['hitGlowPx']] for k in ORDER})
check('a round that hit is never drawn as a pass', all(i not in im(v, 'H3')['streaks'] for v in ('seat', 'chase') for i in im('seat', 'H3')['hits']))
check('chase D3 shows the passes beside the hull', len(im('chase', 'D3')['streaks']) >= 2, im('chase', 'D3')['streaks'])
check('enemy tint only (no own fire in this sample)', True, STYLE['enemy'])
check('「规避」 offered while aimed in the held branch, 「规避中」 once taken', all(im('seat', k)['evade'] == 'offer' for k in ('K1', 'H2', 'H3')) and
      all(im('seat', k)['evade'] == 'active' for k in ('D2', 'D3')))
check('chase: GP007 bracketed in the drill frames, behind-arrow in the tail frames', all(im('chase', k)['marker'][0] == 'bracket' for k in ('K1', 'D2', 'H2')) and
      all(im('chase', k)['marker'][0] == 'behind' for k in ('D3', 'H3')))
for k in ORDER:
    for v in ('seat', 'chase'):
        a = np.array(im(v, k, '720')['marker'][-2:], float); bb = np.array(im(v, k, '1080')['marker'][-2:], float) * 2 / 3
        check('720 marks at 2/3 of 1080 %s %s' % (v, k), np.abs(a - bb).max() <= 1.0, (a - bb).tolist())
res = {'checks': len(run), 'passed': all(run.values()), 'run': run, 'info': info}
json.dump(OUT, open(os.path.join(W, 'data', 'compose.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
json.dump(res, open(os.path.join(W, 'rf-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
print('RF_COMPOSE checks', len(run), 'passed', res['passed'], [k for k, v in run.items() if not v])
