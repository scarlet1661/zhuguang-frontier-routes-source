# ART-COMBAT-05 (Claude): seat and third-person keyframes of "tail shield or T2 arc", 720p and 1080p, from sim.json (sh_sim.py) and
# hull.json / views.json / renders (sh_render.py). Player images carry no annotation; captions live on the sheets only.
#   seat   the real seat captures of ART-COMBAT-03 / -04 (console 「手动 120 m/s」), window rebuilt the same way; the fixed star field turns
#          with the heading (0 in S, the installed 22 deg slip in T). Nothing is lit inside the window for a hit (MAIN321: no shield
#          light through the bulkhead): the seat shows hits only on the main instrument - candidate widget on the empty part of the left
#          console panel: K-01 outline, the 40 deg tail-shield arc (its fill is the charge), the GP007 bearing, and after an actual hit a
#          mark at the hit bearing (cyan on the arc for the shield, amber-red off the arc for armour). No damage text.
#   third  sh_render.py frames (transparent) over near-black space: the installed pursuit-drill camera for K1 / S2 / T2, one dragged
#          external orbit on the starboard quarter for S3 / T3. Tabs keyed out of the real chase capture.
#   light  enemy tracers #FFB46A, own (T2) tracers #BFE8FF (GP008 tints - the T2 rounds must not share the enemy colour); a round that met
#          the shield or the hull is not drawn past that point; third-person streaks keep only BVH-visible points. The GP007 muzzle flash
#          (edge-on GP008 card at the drill camera) is a four-point star at the projected muzzle.
#   HUD    installed bracket + 「x.x km」 + the ART-COMBAT-03 trend line; candidate threat states (aimed ring / fired double ring), the
#          behind-the-view arrow; the encounter card 「敌对目标　截击艇」 + 「脱离」 + the self-defence toggle 「自卫」 (off: the stern stays on
#          the GP007; on: the installed slip opens the T2 arc).
# Writes work/player/<view>-<key>-<size>.png, work/data/compose.json, work/sh-check.json.
# Usage: python sh_compose.py <游戏 root> <work dir>
import sys, os, json, math, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT, W = sys.argv[1:3]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import sh_sim as SS
SIM = json.load(open(os.path.join(W, 'data', 'sim.json'), encoding='utf-8')); HULL = json.load(open(os.path.join(W, 'data', 'hull.json'), encoding='utf-8'))
VIEWS = json.load(open(os.path.join(W, 'data', 'views.json'), encoding='utf-8'))
KEYS = SIM['keys']; BR = SIM['branches']; LAB = os.path.join(ROOT, 'Starship-Unreal-Lab'); FONTS = os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'freight-art-v132', 'fonts', 'HarmonyOS_Sans_SC')
PROBE = json.load(open(os.path.join(ROOT, 'Starship-Interior', 'artifacts', 'gameplay-art', 'ART-COMBAT-03-4b-first-fire-v1', 'staging-p0', 'data', 'probe.json'), encoding='utf-8'))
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
                  'ink': (11, 26, 31), 'dark': (17, 40, 46), 'grey': (120, 138, 142), 'chamfer': 12, 'btnChamfer': 6},
         'enemy': (255, 180, 106), 'own': (191, 232, 255), 'tracerWidthM': 0.10,
         'widget': {'c1080': (842, 995), 'r1080': 44, 'shield': (107, 219, 255), 'shieldDim': (36, 74, 88), 'armour': (255, 120, 64), 'hull': (150, 190, 196),
                    'threat': (240, 78, 44), 'chargeFull': 30, 'chargeAfterHit': 16}}
TXT = {'title': '敌对目标　截击艇', 'escape': '脱离', 'defend': '自卫', 'closing': '逼近', 'opening': '拉开'}
ORDER = ['K1', 'S2', 'S3', 'T2', 'T3']
BRANCH = {'K1': 'S', 'S2': 'S', 'S3': 'S', 'T2': 'T', 'T3': 'T'}
GLYPH = {'K1': 'aimed', 'S2': 'fired', 'T2': 'fired', 'S3': 'track', 'T3': 'track'}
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


def splat(E, x, y, c, sig):
    x0, y0 = int(x) - 3, int(y) - 3; yy, xx = np.mgrid[y0:y0 + 7, x0:x0 + 7]
    E[y0:y0 + 7, x0:x0 + 7] += np.exp(-((xx - x) ** 2 + (yy - y) ** 2) / (2 * sig * sig))[..., None] * np.asarray(c)[None, None, :]


def seat_stars(g, yaw, dirs, looks, sky):
    Wd, Ht = g['size']; E = np.zeros((Ht, Wd, 3)); R = SS.rot(yaw); n = 0
    for d, c in zip(dirs, looks):
        q = R.T @ d
        if q[0] <= 0.05: continue
        x, y = g['vp'][0] + g['f'] * q[1] / q[0], g['vp'][1] - g['f'] * q[2] / q[0]
        if not (4 <= x < Wd - 4 and 4 <= y < Ht - 4) or not sky[int(y), int(x)]: continue
        splat(E, x, y, c, 0.6 * max(0.8, g['s'])); n += 1
    return E, n


def chase_space(size, cam, yaw, dirs, looks):
    Wd, Ht = size; E = np.full((Ht, Wd, 3), [5.0, 6.0, 8.0]); e = np.array(cam['eyeUe']); f = np.array(cam['lookUe']) - e; f /= np.linalg.norm(f)
    r_ = np.cross([0, 0, 1.0], f); r_ /= np.linalg.norm(r_); r_ = -r_ if r_ @ np.cross(f, [0, 0, 1.0]) > 0 else r_; u = np.cross(f, r_); u = -u if u[2] < 0 else u
    fx = (Wd / 2) / math.tan(math.radians(cam['fovHDeg']) / 2); R = SS.rot(yaw)
    for d, c in zip(dirs, looks):
        q = R.T @ d; z = q @ f                                                 # cameras live in the ship frame
        if z <= 0.05: continue
        x, y = Wd / 2 + (q @ r_) / z * fx, Ht / 2 - (q @ u) / z * fx
        if 4 <= x < Wd - 4 and 4 <= y < Ht - 4: splat(E, x, y, c, 0.6 * max(0.8, Wd / 1920))
    return np.clip(E, 0, 255)


def light(size, s, items):
    Wd, Ht = size; SS_ = 2; E = np.zeros((Ht, Wd, 3)); by = {}
    for col, pts in items:
        im = by.setdefault(tuple(col), Image.new('L', (Wd * SS_, Ht * SS_), 0)); dr = ImageDraw.Draw(im)
        for (xa, ya, wa, ia), (xb, yb, wb, ib) in zip(pts[:-1], pts[1:]):
            dr.line([(xa * SS_, ya * SS_), (xb * SS_, yb * SS_)], fill=int(round(255 * min(1.0, (ia + ib) / 2))), width=max(1, int(round((wa + wb) / 2 * SS_))))
    for col, im in by.items():
        sharp = np.asarray(im, float) / 255; g1 = np.asarray(im.filter(ImageFilter.GaussianBlur(2.5 * s * SS_)), float) / 255
        g2 = np.asarray(im.filter(ImageFilter.GaussianBlur(8 * s * SS_)), float) / 255
        acc = sharp[..., None] * np.array([255, 255, 255.0]) * 0.75 + (sharp * 0.4 + g1 * 1.5 + g2 * 0.9)[..., None] * np.array(col, float)
        E += acc.reshape(Ht, SS_, Wd, SS_, 3).mean(axis=(1, 3))
    return E


def streak_items(view, key, size, s, fpx):
    Wd, Ht = size; items, drawn = [], []
    for st in VIEWS['views'][key]['streaks']:
        d = st[view]; pts = []; n0 = len(items); col = STYLE['enemy'] if st['side'] == 'enemy' else STYLE['own']
        for k, ((x, y), z) in enumerate(zip(d['xy'], d['depthCm'])):
            ok = z > 200.0 and (view == 'seat' or d['visible'][k]) and -200 < x < 2120 and -200 < y < 1280
            if not ok:
                if len(pts) > 1: items.append((col, pts))
                pts = []; continue
            pts.append((x * s, y * s, max(1.5 * s, fpx * STYLE['tracerWidthM'] * 100 / z), 0.15 + 0.85 * (1 - k / 30) ** 1.5))
        if len(pts) > 1: items.append((col, pts))
        if any(0 <= x < Wd and 0 <= y < Ht for c, p in items[n0:] for x, y, w, a in p): drawn.append('%s %d' % (st['side'], st['i']))
    return items, drawn


def flash(size, s, x, y, r):
    Wd, Ht = size; yy, xx = np.mgrid[0:Ht, 0:Wd].astype(float); dx, dy = (xx - x) / (r * s), (yy - y) / (r * s)
    core = np.exp(-(dx * dx + dy * dy) * 1.2); rays = np.exp(-np.abs(dx) * 9) * np.exp(-np.abs(dy) * 0.9) + np.exp(-np.abs(dy) * 9) * np.exp(-np.abs(dx) * 0.9)
    a = np.clip(core + rays * 0.55, 0, 1)
    return a[..., None] * (np.array(STYLE['enemy'], float) * 0.7 + 255 * 0.3 * core[..., None] / max(1e-6, core.max()))


def text_img(txt, w, px, SS_=4):
    f = font(w, px * SS_); bb = f.getbbox(txt); im = Image.new('L', (bb[2] - bb[0] + 4 * SS_, bb[3] - bb[1] + 4 * SS_), 0)
    ImageDraw.Draw(im).text((2 * SS_ - bb[0], 2 * SS_ - bb[1]), txt, fill=255, font=f); return im, SS_


def paste_text(A, txt, w, px, col, x, y, anchor='lt'):
    im, SS_ = text_img(txt, w, px); wd, ht = im.size[0] / SS_, im.size[1] / SS_
    ox = x - (wd / 2 if anchor[0] == 'm' else (wd if anchor[0] == 'r' else 0)) - 2; oy = y - 2
    X0, Y0 = int(math.floor(ox)), int(math.floor(oy)); fx, fy = ox - X0, oy - Y0
    big = Image.new('L', (int(math.ceil(wd + 2)) * SS_, int(math.ceil(ht + 2)) * SS_), 0); big.paste(im, (int(round(fx * SS_)), int(round(fy * SS_))))
    al = np.asarray(big.resize((big.size[0] // SS_, big.size[1] // SS_), Image.BOX), float)[..., None] / 255
    h, wdt = al.shape[:2]; Y1, X1 = min(A.shape[0], Y0 + h), min(A.shape[1], X0 + wdt)
    A[Y0:Y1, X0:X1] = A[Y0:Y1, X0:X1] * (1 - al[:Y1 - Y0, :X1 - X0]) + np.array(col, float) * al[:Y1 - Y0, :X1 - X0]
    return (X0, Y0, X1, Y1)


def poly(A, pts, col, SS_=4, outline=None, width=1.0, ellipse=False, arc=None):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]; x0, y0 = int(min(xs)) - 4, int(min(ys)) - 4; x1, y1 = int(max(xs)) + 5, int(max(ys)) + 5
    im = Image.new('L', ((x1 - x0) * SS_, (y1 - y0) * SS_), 0); dr = ImageDraw.Draw(im); P = [((x - x0) * SS_, (y - y0) * SS_) for x, y in pts]
    if arc is not None: dr.arc(P, arc[0], arc[1], fill=255, width=max(1, int(round(width * SS_))))
    elif ellipse: dr.ellipse(P, fill=None if outline is not None else 255, outline=255 if outline is not None else None, width=max(1, int(round(width * SS_))))
    elif outline is None: dr.polygon(P, fill=255)
    else: dr.line(P + [P[0]], fill=255, width=max(1, int(round(width * SS_))), joint='curve')
    al = np.asarray(im.resize((x1 - x0, y1 - y0), Image.BOX), float)[..., None] / 255
    A[y0:y1, x0:x1] = A[y0:y1, x0:x1] * (1 - al) + np.array(col if outline is None else outline, float) * al


def chamfer(x0, y0, x1, y1, c):
    return [(x0 + c, y0), (x1, y0), (x1, y1 - c), (x1 - c, y1), (x0, y1), (x0, y0 + c)]


def card(A, s, defend_on):
    C = STYLE['card']; x0, x1 = C['x'][0] * s, C['x'][1] * s; y1 = C['bottom'] * s; y0 = y1 - C['height'] * s
    poly(A, chamfer(x0, y0, x1, y1, C['chamfer'] * s), C['bg']); poly(A, chamfer(x0, y0, x1, y1, C['chamfer'] * s), None, outline=C['edge'], width=1.0 * s)
    paste_text(A, TXT['title'], 'Medium', 28 * s, C['title'], 818 * s, y0 + 29 * s)
    by0, by1 = y0 + 66 * s, y0 + 111 * s
    poly(A, chamfer(817 * s, by0, 953 * s, by1, C['btnChamfer'] * s), C['teal']); paste_text(A, TXT['escape'], 'Regular', 22 * s, C['ink'], 841 * s, by0 + 13 * s)
    b = chamfer(965 * s, by0, 1102 * s, by1, C['btnChamfer'] * s); col = C['teal'] if defend_on else C['grey']
    poly(A, b, C['dark']); poly(A, b, None, outline=col, width=2 * s)
    sq = 9 * s; sx, sy = 985 * s, (by0 + by1) / 2 - sq / 2
    if defend_on: poly(A, [(sx, sy), (sx + sq, sy), (sx + sq, sy + sq), (sx, sy + sq)], col)
    else: poly(A, [(sx, sy), (sx + sq, sy), (sx + sq, sy + sq), (sx, sy + sq)], None, outline=col, width=1.5 * s)
    paste_text(A, TXT['defend'], 'Regular', 22 * s, col, 1003 * s, by0 + 13 * s)
    return (x0, y0, x1, y1)


def labels(key):
    v = VIEWS['views'][key]['gp007']; op = v['openingMps']
    return '%.1f km' % (v['rangeM'] / 1000.0), '%s %.0f m/s' % (TXT['opening'] if op >= 0 else TXT['closing'], abs(op))


def glyph_ring(A, s, cx, cy, r, state):
    B_ = STYLE['bracket']
    if state in ('aimed', 'fired'): poly(A, [(cx - r, cy - r), (cx + r, cy + r)], None, outline=B_['rgb'], width=3 * s, ellipse=True)
    if state == 'fired':
        R2 = r * 1.75; poly(A, [(cx - R2, cy - R2), (cx + R2, cy + R2)], None, outline=B_['rgb'], width=1.5 * s, ellipse=True)


def bracket(A, s, cx, cy, lines, state):
    B_ = STYLE['bracket']; hb = B_['boxPx1080'] * s / 2; L = B_['armPx1080'] * s; t = B_['thickPx1080'] * s
    for sx in (-1, 1):
        for sy in (-1, 1):
            X, Y = cx + sx * hb, cy + sy * hb
            poly(A, [(X, Y), (X - sx * L, Y), (X - sx * L, Y - sy * t), (X - sx * t, Y - sy * t), (X - sx * t, Y - sy * L), (X, Y - sy * L)], B_['rgb'])
    glyph_ring(A, s, cx, cy, hb * 0.55, state)
    return [paste_text(A, ln, 'Regular', B_['labelPx1080'] * s, B_['label'], cx, cy + hb + B_['gapPx1080'] * s + i * 21 * s, 'mt') for i, ln in enumerate(lines)]


def behind_arrow(A, s, x, y, lines, state):
    B_ = STYLE['bracket']; w, h, t = 15 * s, 13 * s, 4 * s
    poly(A, [(x - w, y - h), (x, y), (x + w, y - h), (x + w, y - h + t), (x, y + t), (x - w, y - h + t)], B_['rgb'])
    glyph_ring(A, s, x, y - 4 * s, 24 * s, state)
    return [paste_text(A, ln, 'Regular', B_['labelPx1080'] * s, B_['label'], x + 34 * s, y - 34 * s + i * 21 * s) for i, ln in enumerate(lines)]


HULL_OUTLINE = [(p['x'] / 100, p['halfY'] / 100) for p in PROBE['profile']]


def widget(A, s, threat_bearing, hit):
    """candidate main-instrument widget (nose up; bearings in the ship frame, + starboard = right): hull outline, the tail-shield arc
    +-40 deg about the stern (bright part = charge), the GP007 bearing tick on the ring, and after an actual hit a mark at its bearing"""
    Wg = STYLE['widget']; cx, cy = Wg['c1080'][0] * s, Wg['c1080'][1] * s; r = Wg['r1080'] * s; k = r * 0.9 / 12.4
    pts = [(cx + y * k, cy - x * k) for x, y in HULL_OUTLINE] + [(cx - y * k, cy - x * k) for x, y in HULL_OUTLINE[::-1]]
    poly(A, pts, None, outline=Wg['hull'], width=1.4 * s)
    half = SIM['proposals']['SH']['halfAngleDeg']; box = [(cx - r, cy - r), (cx + r, cy + r)]
    # PIL arc angles: 0 = east (+x screen = starboard), clockwise; the stern is south = 90
    charge = Wg['chargeAfterHit'] if hit and hit[0] == 'shield' else Wg['chargeFull']; frac = charge / Wg['chargeFull']
    poly(A, box, None, outline=Wg['shieldDim'], width=5 * s, arc=(90 - half, 90 + half))
    poly(A, box, None, outline=Wg['shield'], width=5 * s, arc=(90 - half * frac, 90 + half * frac))
    def at(bearing, rr):
        a = math.radians(bearing); return cx + rr * math.sin(a), cy - rr * math.cos(a)
    tx, ty = at(threat_bearing, r + 9 * s); bx_, by_ = at(threat_bearing, r + 2 * s); nx = (tx - bx_) / max(1e-6, math.hypot(tx - bx_, ty - by_)); ny = (ty - by_) / max(1e-6, math.hypot(tx - bx_, ty - by_))
    poly(A, [(bx_, by_), (tx - ny * 5 * s, ty + nx * 5 * s), (tx + ny * 5 * s, ty - nx * 5 * s)], Wg['threat'])
    if hit:
        kind, bearing = hit; col = Wg['shield'] if kind == 'shield' else Wg['armour']; rr = r if kind == 'shield' else r * 0.62
        hx, hy = at(bearing, rr); poly(A, [(hx - 6 * s, hy - 6 * s), (hx + 6 * s, hy + 6 * s)], col, ellipse=True)
        poly(A, [(hx - 10 * s, hy - 10 * s), (hx + 10 * s, hy + 10 * s)], None, outline=col, width=1.5 * s, ellipse=True)
    return (int(cx - r - 16 * s), int(cy - r - 16 * s), int(cx + r + 16 * s), int(cy + r + 16 * s))


def hit_at(key):
    """the actual event at this frame for the widget: shield interception or hull hit, never before it happened"""
    b = BRANCH[key]; t = KEYS[key]
    for h in HULL['hits'][b]:
        if h['shieldStops'] and h['shield']['t'] <= t + 1e-9: p = np.array(h['shield']['pointShipM']); return ('shield', math.degrees(math.atan2(p[1], p[0])))
        if h['hit'] and h['hit']['t'] <= t + 1e-9: p = np.array(h['hit']['pointUe']); return ('armour', math.degrees(math.atan2(p[1], p[0])))
    return None


# ================================================================= compose
os.makedirs(os.path.join(W, 'player'), exist_ok=True)
OUT = {'generator': 'sh_compose.py', 'keys': KEYS, 'style': STYLE, 'text': TXT, 'images': {}, 'sizes': {}}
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
    tabsrc = np.asarray(Image.open(os.path.join(LAB, *g['chaseTabs'].split('/'))).convert('RGB')).astype(float)
    OUT['sizes'][r] = {'seatBase': g['base'], 'seatBaseSha256': sha(path), 'chaseTabs': g['chaseTabs'], 'chaseTabsSha256': sha(os.path.join(LAB, *g['chaseTabs'].split('/'))), 'run': g['run']}
    for key in ORDER:
        b = BRANCH[key]; v = VIEWS['views'][key]; lines = labels(key); s_ = SS.at(BR[b], KEYS[key]); on = bool(s_['permit']); hit = hit_at(key)
        # ---------------- seat
        E, nstars = seat_stars(g, v['yaw'], dirs, lk, sky); A = 255 - (255 - clean) * (255 - np.clip(E * sky[..., None], 0, 255)) / 255
        items, drawn = streak_items('seat', key, g['size'], s, g['f']); L_ = light(g['size'], s, items)
        A = 255 - (255 - A) * (255 - np.clip(L_ * sky[..., None], 0, 255)) / 255
        cb = card(A, s, on); wb = widget(A, s, v['gp007']['bearingDeg'], hit)
        brg = abs(v['gp007']['bearingDeg']); ax = (1240 + 600 * math.sin(math.radians(brg))) * s; ay = g['skyBottom'] - 40 * s
        boxes = behind_arrow(A, s, ax, ay, lines, GLYPH[key])
        out = np.clip(np.round(A), 0, 255).astype(np.uint8); name = 'seat-%s-%s.png' % (key, r); Image.fromarray(out).save(os.path.join(W, 'player', name))
        changed = np.abs(out.astype(int) - capture.astype(int)).max(axis=2) > 0; allowed = sky.copy()
        for bx in [cb, wb] + boxes: x0, y0, x1, y1 = [int(t) for t in bx]; allowed[max(0, y0 - 2):y1 + 3, max(0, x0 - 2):x1 + 3] = True
        rr = int(40 * s); allowed[int(ay) - rr:int(ay) + rr, int(ax) - rr:int(ax) + rr] = True
        win_cyan = int(((out.astype(int)[..., 2] - out.astype(int)[..., 0] > 60) & (out.astype(int)[..., 2] > 150) & sky).sum())
        OUT['images'][name] = {'view': 'seat', 'key': key, 'size': r, 'branch': b, 't': KEYS[key], 'yaw': v['yaw'], 'labels': list(lines), 'glyph': GLYPH[key], 'defend': on,
                               'streaks': drawn, 'widgetHit': hit, 'card': list(cb), 'widget': list(wb), 'marker': [ax, ay], 'stars': nstars, 'windowCyanPx': win_cyan,
                               'changedOutsideAllowed': int((changed & ~allowed).sum())}
        # ---------------- third person
        # Blender writes straight alpha but keeps the light of emissive cards where alpha is 0 (cards over empty space): rebuild the
        # premultiplied colour (rgb * a, or rgb itself where a = 0) so that light is not dropped or left only where it overlaps the hull
        R1 = np.asarray(Image.open(os.path.join(W, 'renders', key + '-chase.png')).convert('RGBA')).astype(float); al = R1[..., 3:] / 255
        prem = np.where(al > 0, R1[..., :3] * al, R1[..., :3])
        if r != '1080':
            prem = np.asarray(Image.fromarray(np.clip(prem, 0, 255).astype(np.uint8)).resize(g['size'], Image.LANCZOS)).astype(float)
            al = np.asarray(Image.fromarray((al[..., 0] * 255).astype(np.uint8)).resize(g['size'], Image.LANCZOS)).astype(float)[..., None] / 255
        cam = VIEWS['cameras'][key]; A = prem + chase_space(g['size'], cam, v['yaw'], dirs, lk) * (1 - al)
        fpx = (g['size'][0] / 2) / math.tan(math.radians(cam['fovHDeg']) / 2)
        items, drawnC = streak_items('chase', key, g['size'], s, fpx); L_ = light(g['size'], s, items)
        mz = HULL.get('muzzles', {}).get(key)
        if mz: L_ = L_ + flash(g['size'], s, mz['xy1080'][0] * s, mz['xy1080'][1] * s, 9.0)
        A = 255 - (255 - A) * (255 - np.clip(L_, 0, 255)) / 255
        x0, y0, x1, y1 = g['tabs']; tb = tabsrc[y0:y1, x0:x1]; ta = np.clip((tb.mean(axis=2, keepdims=True) - 8) / 14, 0, 1); A[y0:y1, x0:x1] = tb * ta + A[y0:y1, x0:x1] * (1 - ta)
        cb = card(A, s, on); gp = v['gp007']['chase']
        if gp['depthCm'] > 0 and 0 < gp['xy'][0] < 1920 and 0 < gp['xy'][1] < 1080:
            mk = ('bracket', gp['xy'][0] * s, gp['xy'][1] * s); boxes = bracket(A, s, mk[1], mk[2], lines, GLYPH[key])
        else:
            mk = ('behind', 1240 * s, 1040 * s); boxes = behind_arrow(A, s, mk[1], mk[2], lines, GLYPH[key])
        out = np.clip(np.round(A), 0, 255).astype(np.uint8); name = 'third-%s-%s.png' % (key, r); Image.fromarray(out).save(os.path.join(W, 'player', name))
        OUT['images'][name] = {'view': 'third', 'camera': cam['view'], 'key': key, 'size': r, 'branch': b, 't': KEYS[key], 'labels': list(lines), 'glyph': GLYPH[key], 'defend': on,
                               'streaks': drawnC, 'marker': list(mk), 'card': list(cb), 'renderDrawn': HULL['renders'][key]['drawn']}
        print(name, mk[0], [round(t) for t in mk[1:]], lines, 'seat', drawn, 'third', drawnC, 'hit', hit, HULL['renders'][key]['drawn'])
# ================================================================= checks
I = OUT['images']; im = lambda v, k, r='1080': I['%s-%s-%s.png' % (v, k, r)]
for r in SIZES:
    check('seat: only window, card, threat mark and the instrument widget differ from the capture %s' % r, all(im('seat', k, r)['changedOutsideAllowed'] == 0 for k in ORDER),
          {k: im('seat', k, r)['changedOutsideAllowed'] for k in ORDER})
    check('seat: no shield light inside the window %s (MAIN321: the hit adds no cyan to the window, same heading compared)' % r,
          im('seat', 'S3', r)['windowCyanPx'] <= im('seat', 'K1', r)['windowCyanPx'] and im('seat', 'T3', r)['windowCyanPx'] <= im('seat', 'T2', r)['windowCyanPx'],
          {k: im('seat', k, r)['windowCyanPx'] for k in ORDER})
hS, hT = HULL['hits']['S'], HULL['hits']['T']
check('same round, same start: the sim asserts it; both branches fire at the same moment', BR['S']['fireT'] == BR['T']['fireT'] and BR['S']['solutionT'] == BR['T']['solutionT'])
check('S: the shield stops the first round off the hull (BVH clearance)', hS[0]['shieldStops'] and not hS[0]['hit'] and hS[0]['shieldPointClearOfHullCm'] > 100,
      [hS[0]['shield'], hS[0]['shieldPointClearOfHullCm']])
check('T: the same round leaves the 40 deg zone and hits the hull', not hT[0]['shieldStops'] and hT[0]['shield']['offAxisDeg'] > SIM['proposals']['SH']['halfAngleDeg'] and bool(hT[0]['hit']),
      [hT[0]['shield'], hT[0]['hit']])
check('shield light only in S, only after the interception; sparks only in T, only after the hit', not any(d.startswith('shield') for k in ('K1', 'S2', 'T2', 'T3') for d in HULL['renders'][k]['drawn'])
      and any(d.startswith('shield') for d in HULL['renders']['S3']['drawn']) and not any(d.startswith('hit') for k in ('K1', 'S2', 'S3', 'T2') for d in HULL['renders'][k]['drawn'])
      and any(d.startswith('hit') for d in HULL['renders']['T3']['drawn']), {k: HULL['renders'][k]['drawn'] for k in ORDER})
check('sparks on the face the round met (normal against the incoming)', all(np.dot(h['hit']['normalUe'], h['hit']['dirUe']) < 0 for h in hT if h['hit']),
      [(h['i'], round(float(np.dot(h['hit']['normalUe'], h['hit']['dirUe'])), 2)) for h in hT if h['hit']])
check('no damage before the hit: the instrument mark appears only at S3 / T3', all(im('seat', k)['widgetHit'] is None for k in ('K1', 'S2', 'T2')) and
      im('seat', 'S3')['widgetHit'][0] == 'shield' and im('seat', 'T3')['widgetHit'][0] == 'armour')
check('slip and self-defence only in T after the permit; K1 shared', all(not im('seat', k)['defend'] and im('seat', k)['yaw'] == 0 for k in ('K1', 'S2', 'S3')) and
      all(im('seat', k)['defend'] and abs(im('seat', k)['yaw'] - SIM['slip']['yawDeg']) < 0.01 for k in ('T2', 'T3')))
check('own T2 fire only in T (muzzle flash at T3), never in S; own streaks in the own tint', not any('own' in d for k in ('K1', 'S2', 'S3') for d in im('third', k)['streaks'] + HULL['renders'][k]['drawn'])
      and any(d.startswith('own muzzle') for d in HULL['renders']['T3']['drawn']), {k: [im('third', k)['streaks'], HULL['renders'][k]['drawn']] for k in ORDER})
for k in ORDER:
    for v in ('seat', 'third'):
        a = np.array(im(v, k, '720')['marker'][-2:], float); bb = np.array(im(v, k, '1080')['marker'][-2:], float) * 2 / 3
        check('720 marks at 2/3 of 1080 %s %s' % (v, k), np.abs(a - bb).max() <= 1.0, (a - bb).tolist())
res = {'checks': len(run), 'passed': all(run.values()), 'run': run, 'info': info}
json.dump(OUT, open(os.path.join(W, 'data', 'compose.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
json.dump(res, open(os.path.join(W, 'sh-check.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=float)
print('SH_COMPOSE checks', len(run), 'passed', res['passed'], [k for k, v in run.items() if not v])
