# ART-UI-07-WINDOW-MOTION (Claude, MAIN306): layers for the window-motion reference, from the MAIN306 yaw run (Helm306/r2
# approach-frames.json: Wayfarer-Preview-306 Shipping, 720p and 1080p, each source checked against the SHA256 the evidence lists).
# Real instants (0 s on the centreline, 1.2 s off it, 3.2 s back on it), seat and chase: the installed tabs and top-right commands are
# filled box by box from their edges; the seat's console screen (the instrument) is cleared to its own colour; the chase plate is left
# for the sample to cover with a blank plate - readings hidden, the game's occlusion kept.
# Between the instants the window is rebuilt from the 0 s seat frame (prep_views.py's method, re-aimed at this frame): the sky (glow and
# stars) and, as separate sprites, 远望站 and the four approach beacons it shows (relay/approach/1 and 2, left and right, at the pixels the
# frame lists); where a beacon stands in front of the station, the station behind it is filled along each row. The chase view keeps
# its hull: one mask (the hull does not move on screen across the three instants) splits each chase frame into hull and background.
# Usage: python prep_window.py <游戏 root> <out dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image, ImageDraw
ROOT, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
LAB = os.path.join(ROOT, 'Starship-Unreal-Lab')
CAP = json.load(open(os.path.join(LAB, 'Automation', 'Evidence', 'Helm306', 'r2', 'approach-frames.json'), encoding='utf-8'))['captures']
SCREEN = [(428, 802), (1498, 802), (1522, 1080), (385, 1080)]
TABS = (28, 20, 510, 80)
COMMANDS = {'seat': [(1416, 20, 1892, 78), (1694, 82, 1892, 140)], 'chase': [(1366, 20, 1892, 78)]}
PANES = [[(0, 0), (1920, 0), (1920, 124.4), (1500.0, 704), (400.8, 704), (0, 166.5)],
         [(0, 250.6), (357.3, 704), (308, 704), (301, 712), (301, 736), (331, 740), (331, 764), (0, 764)],
         [(1920, 213.3), (1543.1, 704), (1610, 704), (1617, 712), (1617, 736), (1588, 740), (1588, 764), (1920, 764)]]
STATION_BOX = (150, 360, 1130, 640)                     # 远望站, its boom and the two beacons in front of it (0 s seat, 1080p)
BEACON_HALF = (46, 46)                                  # a beacon sprite: the cross around its listed pixel (half width, half height)
EVENTS = ['auto', 'off_axis', 'corrected']


def patch(img, x0, y0, x1, y1, rng):
    L, R, T, B = img[y0:y1, x0 - 1], img[y0:y1, x1], img[y0 - 1, x0:x1], img[y1, x0:x1]
    u = ((np.arange(x0, x1) - x0 + 1) / (x1 - x0 + 1))[None, :, None]; t = ((np.arange(y0, y1) - y0 + 1) / (y1 - y0 + 1))[:, None, None]
    H = L[:, None, :] * (1 - u) + R[:, None, :] * u; V = T[None, :, :] * (1 - t) + B[None, :, :] * t
    edge = np.concatenate([L, R, T, B]); grain = rng.normal(0, min(2.5, max(.5, float(np.std(edge - np.median(edge, axis=0))) * .1)), H.shape)
    img[y0:y1, x0:x1] = (H + V) / 2 + grain


def load(cap, ev, view):
    c = CAP[cap]; f = next(f for f in c['frames'] if f['event'] == ev and f['view'] == view)
    rel = '%s/%s' % (c['directory'], f['file']); raw = open(os.path.join(LAB, *rel.split('/')), 'rb').read()
    assert hashlib.sha256(raw).hexdigest() == f['sha256'], 'source differs from approach-frames.json: ' + rel
    return f, rel, np.asarray(Image.open(os.path.join(LAB, *rel.split('/'))).convert('RGB'), np.float64)


def box(a, r):
    for ax in (0, 1):
        p = np.pad(a, [(r + 1, r) if i == ax else (0, 0) for i in range(a.ndim)], mode='edge'); c = np.cumsum(p, axis=ax, dtype=np.float64)
        sl = lambda s, e: tuple(slice(s, e) if i == ax else slice(None) for i in range(a.ndim))
        a = (c[sl(2 * r + 1, None)] - c[sl(0, -2 * r - 1)]) / (2 * r + 1)
    return a


def gauss(a, r):
    for _ in range(3):
        a = box(a, max(1, r))
    return a


def shift_or(a, r):
    out = a.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            out |= np.roll(np.roll(a, dy, 0), dx, 1)
    return out


def inpaint(img, mask, src=None):
    h, w = mask.shape; s = 4; small = np.asarray(Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).resize((w // s, h // s), Image.BILINEAR), np.float64)
    m = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).resize((w // s, h // s), Image.BILINEAR)) > 10; valid = (~m).astype(np.float64)
    if src is not None:
        valid *= np.asarray(Image.fromarray((src * 255).astype(np.uint8)).resize((w // s, h // s), Image.BILINEAR)) > 245
    fill = np.zeros_like(small); done = ~m
    for r in (2, 5, 10, 20, 40, 70, 110):
        num = gauss(small * valid[..., None], r); den = gauss(valid, r); est = num / np.maximum(den, 1e-6)[..., None]
        sel = ~done & (den > .08); fill[sel] = est[sel]; done |= sel
    fill[~done] = small[~done]; fill = gauss(np.where(m[..., None], fill, small), 2)
    big = np.asarray(Image.fromarray(np.clip(fill, 0, 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float64)
    soft = gauss(mask.astype(np.float64), 3)[..., None]
    return img * (1 - soft) + big * soft


def clean(img, view, k, rng):
    boxes = [tuple(int(round(v * k)) for v in b) for b in [TABS] + COMMANDS[view]]
    for b in boxes:
        patch(img, *b, rng)
    info = {'patchedBoxes': boxes}
    if view == 'seat':
        h, w = img.shape[:2]; poly = Image.new('L', (w, h)); ImageDraw.Draw(poly).polygon([(round(x * k), round(y * k)) for x, y in SCREEN], fill=255)
        col = np.median(img[round(1040 * k):round(1070 * k), round(1300 * k):round(1460 * k)].reshape(-1, 3), axis=0); img[np.asarray(poly) > 0] = col
        info['screenPolygon'] = [[round(x * k), round(y * k)] for x, y in SCREEN]
    return info


report = {'frames': {}, 'layers': {}}
for cap in ('yaw1080', 'yaw720'):
    res = 1080 if cap.endswith('1080') else 720; k = res / 1080
    for ev in EVENTS:
        for view in ('seat', 'chase'):
            f, rel, img = load(cap, ev, view); rng = np.random.default_rng(7); info = clean(img, view, k, rng)
            name = 'real-%s-%s-%d.jpg' % (ev, view, res); Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(os.path.join(OUT, name), quality=88, subsampling=0)
            report['frames'][name] = dict(info, source='Starship-Unreal-Lab/' + rel, sourceSha256=f['sha256'], event=ev, view=view, localSeconds=f['localSeconds'], size=[img.shape[1], img.shape[0]])
    # ---- the seat window from the 0 s frame: objects (station + beacons) against the sky, as in prep_views.world_layers ----
    f, rel, img = load(cap, 'auto', 'seat'); clean(img, 'seat', k, np.random.default_rng(7)); h, w = img.shape[:2]; lum = img @ np.array([.2126, .7152, .0722])
    pane = Image.new('L', (w, h)); d = ImageDraw.Draw(pane)
    for poly in PANES:
        d.polygon([(x * k, y * k) for x, y in poly], fill=255)
    pane = np.asarray(pane) > 127
    gx = np.abs(np.roll(lum, -1, 1) - np.roll(lum, 1, 1)); gy = np.abs(np.roll(lum, -1, 0) - np.roll(lum, 1, 0))
    edge = shift_or(np.maximum(gx, gy) > 8, 1); yy, xx = np.mgrid[0:h, 0:w] / k
    cone = (yy >= 200) & (np.abs(xx - 960) < 230 + .65 * (yy - 200)); sky_ok = np.where(cone, ~edge, lum <= 5)
    marks = {m['id'].split('/', 1)[1]: [m['pixel'][0] / k, m['pixel'][1] / k] for m in f['markers'] if m.get('inFront') and m.get('pixel')}   # listed at the capture's own size
    boxes = {'station': STATION_BOX}
    for bid, (px, py) in marks.items():
        if bid.startswith('approach/') and 0 < px < 1920 and 0 < py < 1080:
            boxes[bid] = (px - BEACON_HALF[0], py - BEACON_HALF[1], px + BEACON_HALF[0], py + BEACON_HALF[1])
    obj = np.zeros((h, w), bool)
    for x0, y0, x1, y1 in [tuple(int(round(v * k)) for v in b) for b in boxes.values()]:
        sub = pane[y0:y1, x0:x1]; passable = sub & sky_ok[y0:y1, x0:x1]; reach = np.zeros_like(passable)
        reach[0] = True; reach[-1] = True; reach[:, 0] = True; reach[:, -1] = True; reach &= passable
        while True:
            grown = reach.copy(); grown[1:] |= reach[:-1]; grown[:-1] |= reach[1:]; grown[:, 1:] |= reach[:, :-1]; grown[:, :-1] |= reach[:, 1:]
            grown &= passable
            if (grown == reach).all():
                break
            reach = grown
        obj[y0:y1, x0:x1] |= sub & ~reach & (lum[y0:y1, x0:x1] > 3)
    ring = shift_or(obj, max(2, round(5 * k))); sky = inpaint(img, ring & pane, src=pane & ~ring)
    band = shift_or(~pane, max(2, round(6 * k))); band[round(780 * k):] = False
    space = inpaint(sky, band, src=~band); r = max(4, round(24 * k)); glow = gauss(space, r); stars = np.clip(space - glow, 0, 255)
    for nm, im in (('base', sky), ('glow', glow), ('stars', stars)):
        Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)).save(os.path.join(OUT, 'seat-%s-%d.jpg' % (nm, res)), quality=90, subsampling=0)
    # sprites: each beacon from its own box; the station from the rest, with the beacons in front of it taken out and the station
    # behind them filled along each row between the station pixels on both sides
    # In open sky a beacon is simply the object inside its box. In front of the station it is the dark cross (and its lamp) that stands
    # out of the station face around it: pixels well under or over the face's median, connected to the listed pixel.
    sprites = {}; beacon_area = np.zeros((h, w), bool)
    for name, (x0, y0, x1, y1) in boxes.items():
        if name == 'station':
            continue
        X0, Y0, X1, Y1 = [int(round(v * k)) for v in (x0, y0, x1, y1)]; sub = obj[Y0:Y1, X0:X1]
        border = np.concatenate([sub[0], sub[-1], sub[:, 0], sub[:, -1]])
        if border.mean() > .5:                                                           # the box sits on the station face
            face = lum[Y0:Y1, X0:X1][sub]; med = float(np.median(face)); L = lum[Y0:Y1, X0:X1]
            cand = sub & ((L < .55 * med) | (L > 1.8 * med)); mx, my = int(round(marks[name][0] * k)) - X0, int(round(marks[name][1] * k)) - Y0
            reach = np.zeros_like(cand); r0 = max(3, round(10 * k)); reach[max(0, my - r0):my + r0, max(0, mx - r0):mx + r0] = True; reach &= cand
            while True:
                grown = reach.copy(); grown[1:] |= reach[:-1]; grown[:-1] |= reach[1:]; grown[:, 1:] |= reach[:, :-1]; grown[:, :-1] |= reach[:, 1:]
                grown &= cand
                if (grown == reach).all():
                    break
                reach = grown
            m = np.zeros((h, w), bool); m[Y0:Y1, X0:X1] = shift_or(reach, 1) & sub
        else:
            m = np.zeros((h, w), bool); m[Y0:Y1, X0:X1] = sub
        sprites[name] = m; beacon_area |= m
    # the station: its object pixels without the beacons; under a beacon each row is filled between the station pixels on both sides
    a = np.zeros((h, w), bool); X0, Y0, X1, Y1 = [int(round(v * k)) for v in STATION_BOX]; a[Y0:Y1, X0:X1] = True
    st = a & obj & ~beacon_area; rgb = img.copy(); fill = np.zeros((h, w), bool)
    for y in np.flatnonzero(beacon_area.any(axis=1)):
        for x in np.flatnonzero(beacon_area[y] & a[y]):
            if fill[y, x]:
                continue
            row = st[y]; left = np.flatnonzero(row[:x]); right = np.flatnonzero(row[x:])
            if len(left) and len(right) and x - left.max() < 40 * k and right.min() < 40 * k:
                a_, b_ = left.max(), x + right.min(); t = np.linspace(0, 1, b_ - a_ + 1)[1:-1, None]
                rgb[y, a_ + 1:b_] = rgb[y, a_] * (1 - t) + rgb[y, b_] * t; fill[y, a_ + 1:b_] = True
    # the part of 远望站 behind the left strut (same seat camera as MAIN301 29-04: strut edges x = .7879y - 195.41 / .7456y - 126.13),
    # filled along each row between the pixels seen on both sides, so nothing opens when the view turns
    for y in range(int(round(340 * k)), int(round(650 * k))):
        a_, b_ = int(np.floor((.7879 * y / k - 195.41) * k)) - 2, int(np.ceil((.7456 * y / k - 126.13) * k)) + 2
        if 0 < a_ and b_ < w - 1 and st[y, a_] and st[y, b_]:
            t = np.linspace(0, 1, b_ - a_ + 1)[1:-1, None]; rgb[y, a_ + 1:b_] = rgb[y, a_] * (1 - t) + rgb[y, b_] * t; fill[y, a_ + 1:b_] = True
    # keep the station's own body: pieces cut off by the strut (the far end of the boom, the strut's antialiased rim) would float free
    whole = st | fill; lab = np.zeros(whole.shape, np.int32); n = 0; sizes = [0]
    for y0_ in range(h):
        for x0_ in np.flatnonzero(whole[y0_] & (lab[y0_] == 0)):
            if lab[y0_, x0_]:
                continue
            n += 1; stack = [(y0_, x0_)]; lab[y0_, x0_] = n; cnt = 0
            while stack:
                y_, x_ = stack.pop(); cnt += 1
                for yy_, xx_ in ((y_ - 1, x_), (y_ + 1, x_), (y_, x_ - 1), (y_, x_ + 1)):
                    if 0 <= yy_ < h and 0 <= xx_ < w and whole[yy_, xx_] and not lab[yy_, xx_]:
                        lab[yy_, xx_] = n; stack.append((yy_, xx_))
            sizes.append(cnt)
    sprites['station'] = lab == int(np.argmax(sizes))
    layer = {}
    for name, m in sprites.items():
        alpha = gauss(m.astype(np.float64), 1); src = rgb if name == 'station' else img
        rgba = np.dstack([np.where(alpha[..., None] > 1 / 255, src, 0), alpha * 255]).clip(0, 255).astype(np.uint8)
        ys, xs = np.nonzero(m); key = 'station' if name == 'station' else name.split('/', 1)[1].replace('/', '-')
        Image.fromarray(rgba, 'RGBA').save(os.path.join(OUT, 'seat-%s-%d.png' % (key, res)), optimize=True)
        layer[key] = {'pixels': int(m.sum()), 'bbox1080': [round(xs.min() / k, 1), round(ys.min() / k, 1), round(xs.max() / k, 1), round(ys.max() / k, 1)],
                      'anchor1080': ([round(v, 2) for v in marks['approach/' + key.replace('-', '/')]] if key != 'station' else None), 'filledBehindBeacons': int(fill.sum()) if key == 'station' else 0}
    report['layers'][str(res)] = {'from': 'Starship-Unreal-Lab/' + rel, 'panes1080': PANES, 'sprites': layer}
    # ---- chase: one hull mask (bright, connected to the hull's middle), the same on all three instants ----
    hull = None
    for ev in EVENTS:
        f, rel, img = load(cap, ev, 'chase'); lumc = img @ np.array([.2126, .7152, .0722]); m = lumc > 14
        m[:int(round(110 * k))] = False                                                # the station slice at the very top is background
        seed = (int(round(700 * k)), int(round(900 * k))); reach = np.zeros_like(m); reach[seed[1], seed[0]] = True
        while True:
            grown = reach.copy(); grown[1:] |= reach[:-1]; grown[:-1] |= reach[1:]; grown[:, 1:] |= reach[:, :-1]; grown[:, :-1] |= reach[:, 1:]
            grown &= m
            if (grown == reach).all():
                break
            reach = grown
        hull = reach if hull is None else hull | reach
    # the lit panels alone leave the dark wheels and undersides out: close the silhouette (dilate then erode, 22 px) and take everything
    # the space cannot reach from the top and the sides as hull
    r = max(4, round(22 * k)); closed = box(box(hull.astype(np.float64), r), r) > 1e-6
    closed = box(box((~closed).astype(np.float64), r), r) <= 1e-6
    outside = np.zeros_like(closed); outside[0] = ~closed[0]; outside[:, 0] = ~closed[:, 0]; outside[:, -1] = ~closed[:, -1]
    while True:
        grown = outside.copy(); grown[1:] |= outside[:-1]; grown[:-1] |= outside[1:]; grown[:, 1:] |= outside[:, :-1]; grown[:, :-1] |= outside[:, 1:]
        grown &= ~closed
        if (grown == outside).all():
            break
        outside = grown
    hull = shift_or(~outside, max(1, round(2 * k))); alpha = gauss(hull.astype(np.float64), 1)
    # the hull as a cut-out (from the 0 s frame) and, per instant, the background with the hull taken out (left black: space), so the
    # sample can turn the background with the heading while the hull stays where the chase camera holds it
    f, rel, img = load(cap, 'auto', 'chase'); clean(img, 'chase', k, np.random.default_rng(7))
    Image.fromarray(np.dstack([img * (alpha[..., None] > 1 / 255), alpha * 255]).clip(0, 255).astype(np.uint8), 'RGBA').save(os.path.join(OUT, 'chase-hull-%d.png' % res), optimize=True)
    for ev in EVENTS:
        f, rel, img = load(cap, ev, 'chase'); clean(img, 'chase', k, np.random.default_rng(7)); img[shift_or(hull, max(1, round(3 * k)))] = 0
        Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(os.path.join(OUT, 'chase-bg-%s-%d.jpg' % (ev, res)), quality=88, subsampling=0)
    report['layers'][str(res)]['chaseHullPixels'] = int(hull.sum())
json.dump(report, open(os.path.join(OUT, 'window.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('PREP_WINDOW', len(report['frames']), 'real frames', {r: {k_: v['pixels'] for k_, v in L['sprites'].items()} for r, L in report['layers'].items()})
