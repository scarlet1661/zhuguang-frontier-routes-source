# ART-UI-07-HELM-PROJECTION P1 (Claude): as P0 (source/), plus the window space behind the cockpit frame split into glow and stars, so
# the seat view can turn with the ship's heading. Clean backdrops from the MAIN301 official client shots (MAIN300 release, flight274 captures), at
# both 1080p and 720p from their own originals. The installed Slate overlays (tabs, top-right commands, the chase-view readout plate)
# are filled from their surroundings; the cockpit console screen is cleared to its own measured colour so the sample can draw the main
# instrument there. Each output records its source path, the source SHA256 the contract lists, and the regions it changed.
# Usage: python prep_views.py <游戏 root> <out dir>
import sys, os, json, hashlib
import numpy as np
from PIL import Image, ImageDraw
ROOT, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
EV = os.path.join(ROOT, 'Starship-Unreal-Lab', 'Automation', 'Evidence', 'ShippingAcceptance')
RUN = {1080: '20261101-234130-flight274-1080-52e342a7', 720: '20261101-234006-flight274-720-f5a70c1c'}
CONTRACT = json.load(open(os.path.join(ROOT, 'Starship-Unreal-Lab', 'Docs', 'ArtContracts', 'ART-UI-07-helm-projection-main301.json'), encoding='utf-8'))
SHA = {v['path'].replace('\\', '/'): v['sha256'] for v in CONTRACT['views']}
SCREEN = [(428, 802), (1498, 802), (1522, 1080), (385, 1080)]           # console screen inner edge at 1080p
# name: (shot, regions at 1080p, cockpit screen?) - 29-04 is the near-port approach with 远望站 ahead, 29-08 the chase camera
VIEWS = {'seat': ('flight-29-04-on.png', [(0, 0, 516, 92), (1404, 0, 1920, 92)], True),
         'chase': ('flight-29-08-on.png', [(0, 0, 516, 92), (1354, 0, 1920, 92), (528, 868, 1392, 1052)], False)}
# Seat window panes at 1080p, 2 px inside the struts, glare shield and wall. Strut edges fitted on 29-04 (least squares, rms 0.3-1.4 px
# at both sizes): left strut x = .7879y - 195.41 / .7456y - 126.13, right strut x = -.7246y + 2012.15 / -.7680y + 2081.77; shield top
# y 704 (x 303-1615), console bezel x 333-1586 below it, wall top y 766.
PANES = [[(0, 0), (1920, 0), (1920, 124.4), (1500.0, 704), (400.8, 704), (0, 166.5)],
         [(0, 250.6), (357.3, 704), (308, 704), (301, 712), (301, 736), (331, 740), (331, 764), (0, 764)],
         [(1920, 213.3), (1543.1, 704), (1610, 704), (1617, 712), (1617, 736), (1588, 740), (1588, 764), (1920, 764)]]
# boxes holding the world objects in front of the stars: 远望站 with its boom and the left beacon, the beacon right of it, the right beacon
OBJECTS = [(0, 340, 1170, 650), (1225, 495, 1350, 615), (1790, 520, 1920, 650)]
LSTRUT = (lambda y: .7879 * y - 195.41, lambda y: .7456 * y - 126.13)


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


def inpaint(img, mask, src=None):
    """normalised blur at quarter size from the unmasked surroundings (only from src when given), then grain matched to the neighbourhood"""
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
    ring = (gauss(mask.astype(np.float64), 6) > .02) & ~mask
    grain = np.random.default_rng(7).normal(0, max(.6, float(np.std(img[ring] - gauss(img, 2)[ring])) if ring.any() else 1.0), img.shape)
    soft = gauss(mask.astype(np.float64), 3)[..., None]
    return img * (1 - soft) + (big + grain) * soft


def shift_or(a, r):
    out = a.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            out |= np.roll(np.roll(a, dy, 0), dx, 1)
    return out


def components(m):
    """4-connected components of a boolean mask as (area, flat indices)"""
    h, w = m.shape; seen = np.zeros_like(m); out = []
    for start in np.flatnonzero(m):
        if seen.flat[start]:
            continue
        seen.flat[start] = True; stack = [start]; got = []
        while stack:
            p = stack.pop(); got.append(p); y, x = divmod(p, w)
            for q, ok in ((p - w, y > 0), (p + w, y < h - 1), (p - 1, x > 0), (p + 1, x < w - 1)):
                if ok and m.flat[q] and not seen.flat[q]:
                    seen.flat[q] = True; stack.append(q)
        out.append((len(got), np.array(got)))
    return out


def world_layers(img, k):
    """Split the seat's window view into the stars (fixed) and the objects in front of them (远望站, its boom, the beacons), which the
    sample scales with the distance. Objects are what the sky cannot reach from the box borders without crossing a strong edge."""
    h, w = img.shape[:2]; lum = img @ np.array([.2126, .7152, .0722])
    pane = Image.new('L', (w, h)); d = ImageDraw.Draw(pane)
    for poly in PANES:
        d.polygon([(x * k, y * k) for x, y in poly], fill=255)
    pane = np.asarray(pane) > 127; band = pane & ~(~shift_or(~pane, 4))             # the 4 px of each pane next to a strut, shield or wall
    # The sky is black (0-3) except the glow rising behind 远望站 (a cone about x 960, up to 93 at the shield). In the black the sky is
    # what stays at or under 5 (the station's dark undersides read 6-25); inside the cone it is whatever no strong edge closes off.
    gx = np.abs(np.roll(lum, -1, 1) - np.roll(lum, 1, 1)); gy = np.abs(np.roll(lum, -1, 0) - np.roll(lum, 1, 0))
    edge = shift_or(np.maximum(gx, gy) > 8, 1); yy, xx = np.mgrid[0:h, 0:w] / k
    cone = (yy >= 200) & (np.abs(xx - 960) < 230 + .65 * (yy - 200)); sky_ok = np.where(cone, ~edge, lum <= 5)   # glow > 5 measured inside ~60 px of this
    obj = np.zeros((h, w), bool)
    for x0, y0, x1, y1 in [tuple(round(v * k) for v in b) for b in OBJECTS]:
        sub = pane[y0:y1, x0:x1]; passable = sub & sky_ok[y0:y1, x0:x1]; reach = np.zeros_like(passable)
        for side, inner in ((reach[0], y0 > 0), (reach[-1], y1 < h), (reach[:, 0], x0 > 0), (reach[:, -1], x1 < w)):
            side |= inner                               # seed from box borders that are not the image edge
        reach &= passable
        while True:
            grown = reach.copy(); grown[1:] |= reach[:-1]; grown[:-1] |= reach[1:]; grown[:, 1:] |= reach[:, :-1]; grown[:, :-1] |= reach[:, 1:]
            grown &= passable
            if (grown == reach).all():
                break
            reach = grown
        # the frame's own edge blocks the sky along every pane border: keep that band only where an object runs into it
        cand = sub & ~reach; bsub = band[y0:y1, x0:x1]; keep = np.zeros_like(cand)
        for area, idx in components(cand & ~bsub):
            if area >= 60 * k * k:                      # stars stay with the sky
                keep.flat[idx] = True
        obj[y0:y1, x0:x1] |= keep | (cand & bsub & shift_or(keep, 5))
    # the part of 远望站 behind the left strut, filled along each row between the pixels seen on both sides, so nothing opens when it grows
    rgb = img.copy(); hidden = np.zeros((h, w), bool)
    for y in range(round(340 * k), round(650 * k)):
        a, b = int(np.floor(LSTRUT[0](y / k) * k)) - 2, int(np.ceil(LSTRUT[1](y / k) * k)) + 2
        if a > 0 and b < w - 1 and obj[y, a] and obj[y, b]:
            t = np.linspace(0, 1, b - a + 1)[1:-1, None]; rgb[y, a + 1:b] = rgb[y, a] * (1 - t) + rgb[y, b] * t; hidden[y, a + 1:b] = True
    alpha = gauss((obj | hidden).astype(np.float64), 1); rgb[alpha < 1 / 255] = 0          # clear colour where nothing shows, so the PNG stays small
    ring = shift_or(obj, max(2, round(5 * k)))                              # wide enough to take the antialiased rim off the sky as well
    sky = inpaint(img, ring & pane, src=pane & ~ring)
    return sky, np.dstack([np.clip(rgb, 0, 255), np.clip(alpha * 255, 0, 255)]).astype(np.uint8), pane, obj


report = {}
for res, run in RUN.items():
    k = res / 1080
    for name, (shot, rects, seat) in VIEWS.items():
        rel = 'Automation/Evidence/ShippingAcceptance/%s/%s' % (run, shot); src = os.path.join(EV, run, shot); raw = open(src, 'rb').read()
        assert hashlib.sha256(raw).hexdigest() == SHA[rel], 'source differs from the MAIN301 contract: ' + rel
        img = np.asarray(Image.open(src).convert('RGB'), np.float64); h, w = img.shape[:2]; mask = np.zeros((h, w), bool)
        sr = [tuple(round(v * k) for v in r) for r in rects]
        for x0, y0, x1, y1 in sr:
            mask[y0:y1, x0:x1] = True
        out = inpaint(img, mask); info = {'source': rel, 'sourceSha256': SHA[rel], 'size': [w, h], 'filledRects': sr}
        if seat:
            poly = Image.new('L', (w, h)); ImageDraw.Draw(poly).polygon([(round(x * k), round(y * k)) for x, y in SCREEN], fill=255); pm = np.asarray(poly) > 0
            col = np.median(img[round(1040 * k):round(1070 * k), round(1300 * k):round(1460 * k)].reshape(-1, 3), axis=0); out[pm] = col
            info['screenPolygon'] = [[round(x * k), round(y * k)] for x, y in SCREEN]; info['screenColour'] = [int(c) for c in col]
        name_out = '%s-%d.jpg' % (name, res); Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(os.path.join(OUT, name_out), quality=92, subsampling=0)
        report[name_out] = info
        if seat:
            sky, objs, pane, obj = world_layers(out, k)
            Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8)).save(os.path.join(OUT, 'seat-%d-sky.jpg' % res), quality=92, subsampling=0)
            Image.fromarray(objs, 'RGBA').save(os.path.join(OUT, 'seat-%d-obj.png' % res), optimize=True)
            report['seat-%d-sky.jpg' % res] = {'from': name_out, 'objectsFilledFromSky': int(obj.sum())}
            report['seat-%d-obj.png' % res] = {'from': name_out, 'objectBoxes1080': OBJECTS, 'objectPixels': int(obj.sum()), 'panes1080': PANES}
            # P1: the view turns with the ship, so the window needs the space behind the frame too. Struts, glare shield and wall are
            # filled from the panes; the result is split into the smooth glow (shifts with the heading, fades once it is out of view)
            # and the stars on black (repeat sideways, so any heading has a star field).
            band = shift_or(~pane, max(2, round(6 * k))); band[round(780 * k):] = False   # 6 px into the panes, so no strut rim survives the blend
            space = inpaint(sky, band, src=~band); r = max(4, round(24 * k)); glow = gauss(space, r); stars = np.clip(space - glow, 0, 255)
            for nm, im in (('glow', glow), ('stars', stars)):
                Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)).save(os.path.join(OUT, 'seat-%d-%s.jpg' % (res, nm)), quality=92, subsampling=0)
                report['seat-%d-%s.jpg' % (res, nm)] = {'from': 'seat-%d-sky.jpg' % res, 'frameFilledFromPanes': int(band.sum()), 'split': 'box-blur x3 r %d low-pass = glow, remainder = stars' % r}
            # P1: the window objects as separate sprites, so each can sit at its own depth: 远望站 with its boom (box 0), the cross
            # beacon right of it (box 1) and the beacon at the right edge (box 2). The anchor is the box centre of the object pixels.
            for i, (x0, y0, x1, y1) in enumerate(OBJECTS):
                keep = np.zeros((h, w), bool); keep[max(0, round(y0 * k) - 4):round(y1 * k) + 4, max(0, round(x0 * k) - 4):round(x1 * k) + 4] = True
                sprite = objs.copy(); sprite[~keep, 3] = 0; sprite[~keep, :3] = 0
                ys, xs = np.nonzero(sprite[..., 3] > 127)
                Image.fromarray(sprite, 'RGBA').save(os.path.join(OUT, 'seat-%d-obj%d.png' % (res, i)), optimize=True)
                report['seat-%d-obj%d.png' % (res, i)] = {'from': 'seat-%d-obj.png' % res, 'box1080': [x0, y0, x1, y1],
                                                         'centre1080': [round((xs.min() + xs.max()) / 2 / k, 1), round((ys.min() + ys.max()) / 2 / k, 1)]}
json.dump(report, open(os.path.join(OUT, 'views.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('PREP_VIEWS', ', '.join('%s %s' % (k, v.get('size', v.get('objectPixels', ''))) for k, v in report.items()))
